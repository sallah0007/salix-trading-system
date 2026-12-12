"""R57 (Manager review of 44992a51): SHADOW publication engineering, ML V1.16 s18/s31.B/s32.A/s32.C. SYNTHETIC in-memory doubles only; the governed resolver, generation identity bytes, durable store/provider, scheduler and any lease/takeover rule are NOT supplied and NOT claimed.
(1) The model that may run must be structurally bound to the EVENT-TIME generation the historical resolution names (opaque supplied references). (2) ONE shared per-event CAS claim/decision gate excludes the opposite disposition across publication and non-publication. A passing test is not acceptance."""
import json, threading, unittest
from stage_a.errors import Refusal
from stage_a.ml.shadow_ledger import ShadowLedger
from stage_a.ml.shadow_publication import ShadowPublisher, ResolvedModel
from stage_a.ml.shadow_event_gate import ObjectStoreEventGate
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r50_shadow_publication import BM, Rig, SCHED, GEN, ELIG_OK, SYN_NS, Sink, TermStore

G = lambda t: json.dumps(["k", t])           # the gate key = the logical slot
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def peer(a, wid, fenced=(), verdicts=None, gen=GEN):
    """Another worker with its OWN fresh ledger over the SAME sink / terminal store / gate."""
    n = Rig(fenced=fenced, verdicts=verdicts); n.sink, n.term, n.gate = a.sink, a.term, a.gate
    n.p = ShadowPublisher(n.l, schedule=SCHED, fence=lambda k, t: t in n.fenced, event_id=lambda k, t: "E-%s-%s" % (k, t), model_resolver=BM(gen, n.model), sink=n.sink, historical_eligibility=ELIG_OK, terminal_store=n.term, event_gate=n.gate, worker_id=wid); n.p.declare_schedule(); return n
def effects(r): return (r.calls, r.sink.commits, r.term.commits)

class GenerationBinding(unittest.TestCase):
    def test_a_current_but_different_model_never_runs_and_the_bound_model_does(self):
        r = Rig(); r.p.declare_schedule(); r.p._mres = BM("GEN-CURRENT-2", r.model)          # resolver names the EVENT-TIME generation; this model is today's
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION")
        self.assertEqual((effects(r), r.l.coverage("k"), r.gate._decision(G("t1"))), (([], [], []), (0, 4), None))
        r.p._mres = BM(GEN, r.model); self.assertEqual(r.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(r.calls, ["t1"])        # positive control
    def test_the_resolution_boundary_is_asked_for_exactly_the_event_time_reference_and_a_label_alone_is_not_accepted(self):
        asked = []
        r = Rig(); r.p.declare_schedule(); r.p._mres = lambda ref: asked.append(ref) or ResolvedModel(ref, r.model)
        self.assertEqual(r.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(asked, [GEN])                                        # the publisher passes the resolved reference; the model never names itself
        fn = lambda s: r.calls.append("RAN") or ("PUBLISH", {}); fn.generation_ref = GEN                                              # a bare CURRENT-generation callable with a COPIED historical label
        for n, res in (("bare callable with copied label", lambda ref: fn), ("other label", lambda ref: ResolvedModel("GEN-CURRENT-2", r.model)), ("none", lambda ref: None), ("tuple", lambda ref: (GEN, r.model))):
            r = Rig(); r.p.declare_schedule(); r.p._mres = res; self.assertEqual(code(r.p.trigger, "k", "t2"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION", n); self.assertEqual((effects(r), r.l.coverage("k")), (([], [], []), (0, 4)), n)
        r = Rig(); r.p.declare_schedule(); r.p._mres = lambda ref: (_ for _ in ()).throw(RuntimeError("resolver down")); self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_MODEL_RESOLUTION_FAILED"); self.assertEqual(effects(r), ([], [], []))
        r = Rig(); r.p.declare_schedule(); r.p._hist = lambda k, t, e: ("PASS", "PASS", "GEN-OTHER"); self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION"); self.assertEqual(effects(r), ([], [], []))   # resolver echoes GEN, event-time is GEN-OTHER
        rm = ResolvedModel(GEN, lambda s: 1)
        for attempt in (lambda: setattr(rm, "generation_ref", "X"), lambda: setattr(rm, "run", print), lambda: delattr(rm, "generation_ref")): self.assertEqual(code(attempt), "SHADOW_MODEL_BINDING_IMMUTABLE")
        for bad in ("", 7, None): self.assertEqual(code(ResolvedModel, bad, lambda s: 1), "SHADOW_MODEL_BINDING_INVALID")
        self.assertEqual(code(ResolvedModel, GEN, 5), "SHADOW_MODEL_BINDING_INVALID")
    def test_KNOWN_LIMIT_a_current_model_returned_under_the_historical_label_is_not_detectable_here(self):
        # PRECISE GUARANTEE: the publisher selects the model ONLY through the supplied resolution boundary and only for the resolved event-time reference. It cannot prove that the callable behind an echoed label is that generation's model: provider provenance is unqualified and stays a source/provider dependency.
        r = Rig(); r.p.declare_schedule(); current_model = r.model; r.p._mres = lambda ref: ResolvedModel(ref, current_model)
        self.assertEqual(r.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(r.calls, ["t1"])
    def test_redelivery_recovers_an_issued_outcome_without_recomputing_even_if_the_current_generation_changed(self):
        a = Rig(verdicts={"t2": ("ABSTAIN", "x")}); a.p.declare_schedule(); self.assertEqual((a.p.trigger("k", "t1"), a.p.trigger("k", "t2")), ("PUBLISHED", "MODEL_ABSTAINED"))
        b = peer(a, "W1", gen="GEN-CURRENT-2"); b.p._hist = lambda k, t, e: ("STALE", "REVOKED", "GEN-CURRENT-2")                 # everything about the present is now wrong or different
        self.assertEqual((b.p.trigger("k", "t1"), b.p.trigger("k", "t2")), ("PUBLISHED", "MODEL_ABSTAINED")); self.assertEqual((b.calls, a.sink.commits, a.term.commits), ([], ["E-k-t1"], ["E-k-t2"]))
    def test_after_redelivery_of_a_clean_failure_the_different_current_model_cannot_run_and_the_historical_one_can(self):
        a = Rig(); a.p.declare_schedule(); a.p._mres = BM(GEN, lambda s: (_ for _ in ()).throw(RuntimeError("boom")))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t1")                                                                # model failed: no effect, claim released, no terminal
        b = peer(a, "W1", gen="GEN-CURRENT-2"); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION"); self.assertEqual((b.calls, a.sink.commits), ([], []))
        c = peer(a, "W1"); self.assertEqual(c.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(c.calls, ["t1"])
    def test_worker_B_read_absence_then_A_publishes_B_cannot_land_an_opposite_terminal(self):
        a = Rig(); a.p.declare_schedule(); b = peer(a, "W2", fenced={"t1"})                                                         # B would FENCE
        real = b.sink.readback; hit = []
        def rb(eid):
            v = real(eid)
            if not hit: hit.append(1); a.p.trigger("k", "t1")                                                                     # A completes between B's absence read and B's claim
            return v
        b.sink.readback = rb
        self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((b.calls, a.term.commits, a.term.store, b.l.fenced("k")), ([], [], {}, []))          # R57: the decision became visible after B's empty read: B re-evidences read-only and AGREES (it used to refuse SHADOW_EVENT_DECISION_NOT_EVIDENCED and agree only on a later retry); no model, no opposite terminal
        b.sink.readback = real; self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.sink.commits, a.term.commits, b.calls), (["E-k-t1"], [], []))
    def test_worker_B_read_absence_then_A_fences_B_cannot_publish(self):
        a = Rig(fenced={"t1"}); a.p.declare_schedule(); b = peer(a, "W2"); real = b.term.readback; hit = []
        def rb(eid):
            v = real(eid)
            if not hit: hit.append(1); a.p.trigger("k", "t1")
            return v
        b.term.readback = rb
        self.assertEqual(b.p.trigger("k", "t1"), "LIFECYCLE_FENCED"); self.assertEqual((b.calls, a.sink.commits, a.sink.store), ([], [], {}))          # R57: re-evidence of the durable fence; no publication, no model
        b.term.readback = real; self.assertEqual(b.p.trigger("k", "t1"), "LIFECYCLE_FENCED"); self.assertEqual((a.sink.commits, b.calls), ([], []))
    def test_a_clean_failure_releases_the_claim_but_an_unknown_one_blocks_everyone_fail_closed(self):
        a = Rig(); a.p.declare_schedule(); a.p._mres = BM(GEN, lambda s: (_ for _ in ()).throw(RuntimeError("boom")))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t1")
        b = peer(a, "W2", fenced={"t1"}); self.assertEqual(b.p.trigger("k", "t1"), "LIFECYCLE_FENCED")                              # nothing was in flight: released, B legitimately decides
        a2 = Rig(); a2.p.declare_schedule(); a2.sink.fail_before = {"E-k-t1"}; orig = a2.sink.readback; n = [0]
        def rb(eid):
            n[0] += 1
            if n[0] >= 2: raise RuntimeError("readback down")
            return orig(eid)
        a2.sink.readback = rb; self.assertEqual(code(a2.p.trigger, "k", "t1"), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN")                    # commit failed, readback down: NOT confirmed absent
        a2.sink.readback = orig; b2 = peer(a2, "W2", fenced={"t1"}); self.assertEqual(code(b2.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((b2.calls, a2.sink.commits, a2.term.commits), ([], ["E-k-t1"], []))
        a3 = peer(a2, "W1"); self.assertEqual(code(a3.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((a3.calls, a2.sink.commits, a2.term.commits), ([], ["E-k-t1"], []))       # even the SAME worker id on a fresh instance: an unknown/abandoned attempt stays held
    def test_unknown_publication_outcome_prevents_an_opposite_terminal_and_every_reader_converges_on_the_landed_effect(self):
        a = Rig(); a.sink.fail_after = {"E-k-t1"}; a.p.declare_schedule(); orig = a.sink.readback; n = [0]
        def rb(eid):
            n[0] += 1
            if n[0] >= 2: raise RuntimeError("readback down")
            return orig(eid)
        a.sink.readback = rb; self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN")        # landed, outcome unknown, nothing decided
        b = peer(a, "W2", fenced={"t1"}); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN")      # sink still unreadable for B too: neither published nor fenced
        a.sink.readback = orig; self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED")                                              # evidence landed: B adopts the SAME disposition, never fences
        self.assertEqual((b.calls, a.term.commits, a.term.store, b.l.fenced("k"), a.sink.commits, a.gate._decision(G("t1"))), ([], [], {}, [], ["E-k-t1"], "PUBLISHED")); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.calls, a.sink.commits), (["t1"], ["E-k-t1"]))
    def test_a_decision_write_failure_after_the_effect_keeps_the_evidence_and_any_retry_adopts_it_without_a_second_effect(self):
        r = Rig(); r.p.declare_schedule(); real = r.gate.decide; r.gate.decide = lambda *x: (_ for _ in ()).throw(RuntimeError("gate down"))
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_UNKNOWN"); self.assertEqual((r.sink.store, r.l.coverage("k")), ({"E-k-t1": {"p": "t1"}}, (0, 4)))
        b = peer(r, "W2", fenced={"t1"}); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((b.calls, b.term.commits), ([], []))     # the landed publication wins over B's fence
        r.gate.decide = real; self.assertEqual(r.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((r.calls, r.sink.commits), (["t1"], ["E-k-t1"]))
        r2 = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r2.p.declare_schedule(); r2.gate.decide = lambda *x: (_ for _ in ()).throw(RuntimeError("gate down"))
        self.assertEqual(code(r2.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_UNKNOWN"); b2 = peer(r2, "W2", verdicts={"t1": ("PUBLISH", {"p": 1})}); self.assertEqual(b2.p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((b2.calls, r2.sink.commits), ([], []))
    def test_a_down_or_malformed_gate_stops_everything_before_any_effect_and_an_absent_gate_or_worker_is_held(self):
        for bad in (lambda e, o: (_ for _ in ()).throw(RuntimeError("down")), lambda e, o: "W1", lambda e, o: ("W1", "NOT_A_DISPOSITION"), lambda e, o: ("", None)):
            r = Rig(); r.p.declare_schedule(); r.gate.claim = bad; self.assertIn(code(r.p.trigger, "k", "t1"), ("SHADOW_EVENT_CLAIM_UNKNOWN", "SHADOW_EVENT_GATE_MALFORMED")); self.assertEqual((effects(r), r.l.coverage("k")), (([], [], []), (0, 4)))
        r = Rig(); r.p.declare_schedule(); r.p._gate = None; self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_GATE_HELD"); r.p._gate = r.gate; r.p._wid = None; self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_WORKER_ID_HELD"); self.assertEqual(effects(r), ([], [], []))
        self.assertEqual(code(ShadowPublisher, ShadowLedger(), event_gate=object()), "SHADOW_EVENT_GATE_INTERFACE_INVALID"); self.assertEqual(code(ShadowPublisher, ShadowLedger(), worker_id=""), "SHADOW_WORKER_ID_INVALID")
    def test_a_decision_without_readable_evidence_or_against_the_evidence_is_refused_and_never_recomputed(self):
        a = Rig(); a.p.declare_schedule(); a.gate.claim(G("t1"), "W1", "E-k-t1"); a.gate.bind_record("E-k-t1", G("t1")); a.gate.decide(G("t1"), "W1", "PUBLISHED")              # decided PUBLISHED but the sink holds nothing
        self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_NOT_EVIDENCED"); self.assertEqual((effects(a), a.l.coverage("k")), (([], [], []), (0, 4)))
        b = Rig(); b.p.declare_schedule(); b.gate.claim(G("t1"), "W1", "E-k-t1"); b.gate.bind_record("E-k-t1", G("t1")); b.gate.decide(G("t1"), "W1", "LIFECYCLE_FENCED"); b.sink.store["E-k-t1"] = {"p": 1}
        self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_TERMINAL_CONFLICT"); self.assertEqual((b.calls, b.sink.commits, b.l.coverage("k")), ([], [], (0, 4)))
        c = Rig(); c.p.declare_schedule(); c.gate.claim(G("t1"), "W1", "E-k-t1"); c.gate.bind_record("E-k-t1", G("t1")); c.gate.decide(G("t1"), "W1", "MODEL_ABSTAINED"); c.term.store["E-k-t1"] = ("LIFECYCLE_FENCED", "")
        self.assertEqual(code(c.p.trigger, "k", "t1"), "SHADOW_TERMINAL_CONFLICT"); self.assertEqual((c.calls, c.sink.commits), ([], []))
    def test_same_worker_id_overlap_cannot_authorize_an_opposite_effect_manager_recipe(self):
        a = Rig(); a.p.declare_schedule(); out = {}; b = peer(a, "W1", fenced={"t1"})                                              # B reuses A's worker id
        def cb(slot):
            out["b"] = code(b.p.trigger, "k", "t1")                                                                                 # B runs while A is still inside its model callback
            return ("PUBLISH", {"p": "t1"})
        a.p._mres = BM(GEN, cb); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED")
        self.assertEqual(out["b"], "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((a.term.commits, a.term.store, a.sink.commits, b.l.fenced("k"), a.gate._decision(G("t1"))), ([], {}, ["E-k-t1"], [], "PUBLISHED"))
    def test_two_simultaneous_invocations_of_the_SAME_publisher_object_cannot_both_proceed(self):
        a = Rig(); a.p.declare_schedule(); out = {}
        def cb(slot):
            if "inner" not in out: out["inner"] = code(a.p.trigger, "k", "t1")                                                      # re-entrant call on the same object
            return ("PUBLISH", {"p": "t1"})
        a.p._mres = BM(GEN, cb); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(out["inner"], "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual(a.sink.commits, ["E-k-t1"])
        a = Rig(fenced={"t1"}); a.p.declare_schedule(); out = {}
        def cb2(slot):
            a.fenced.discard("t1"); out["inner"] = code(a.p.trigger, "k", "t1"); return ("PUBLISH", {"p": "t1"})
        a.p._fence = lambda k, t: False; a.p._mres = BM(GEN, cb2); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((out["inner"], a.term.commits), ("SHADOW_EVENT_OWNED_ELSEWHERE", []))
    def test_a_repeated_owner_across_fresh_instances_recovers_evidence_but_never_resumes_an_unevidenced_attempt(self):
        a = Rig(); a.p.declare_schedule(); a.sink.fail_before = {"E-k-t1"}; orig = a.sink.readback; n = [0]
        def rb(eid):
            n[0] += 1
            if n[0] >= 2: raise RuntimeError("readback down")
            return orig(eid)
        a.sink.readback = rb; self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN"); a.sink.readback = orig
        for wid in ("W1", "W1", "W2"):                                                                                              # restarts under the same id and a different id: held, no effect
            f = peer(a, wid, fenced={"t1"}); self.assertEqual(code(f.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((f.calls, a.sink.commits, a.term.commits, a.term.store), ([], ["E-k-t1"], [], {}))
        a.sink.store["E-k-t1"] = {"p": "t1"}; g = peer(a, "W1"); self.assertEqual(g.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((g.calls, a.gate._decision(G("t1"))), ([], "PUBLISHED"))   # evidence appears: legitimate readback recovery
    def test_an_interrupt_after_an_attempted_effect_never_releases_the_claim(self):
        r = Rig(); r.p.declare_schedule(); r.gate.decide = lambda *x: (_ for _ in ()).throw(KeyboardInterrupt())                   # effect landed, then the process is interrupted before the decision
        with self.assertRaises(KeyboardInterrupt): r.p.trigger("k", "t1")
        owner, dec, acq = r.gate.claim(G("t1"), "X#1", "E-k-t1"); self.assertFalse(acq); self.assertNotEqual(owner, "X#1"); self.assertIsNone(dec); self.assertEqual(r.sink.commits, ["E-k-t1"])
    def test_a_release_is_owner_only_undecided_only_and_a_released_claim_has_one_cas_winner(self):
        g = ObjectStoreEventGate(InMemoryObjectStore()); self.assertEqual(g.claim("e", "A#1", "K1"), ("A#1", None, True)); self.assertEqual(code(g.release, "e", "A#2"), "SHADOW_GATE_NOT_OWNER"); g.release("e", "A#1")
        self.assertEqual(code(g.decide, "e", "A#1", "PUBLISHED"), "SHADOW_GATE_NOT_OWNER"); self.assertEqual(g.claim("e", "B#1", "K2"), ("B#1", None, True)); self.assertEqual(g.claim("e", "C#1", "K3"), ("B#1", None, False))
        self.assertEqual(g.read("e")["key"], "K2")                                                                                  # a released attempt's key is replaced by the new acquirer's
        g.decide("e", "B#1", "PUBLISHED"); self.assertEqual(code(g.release, "e", "B#1"), "SHADOW_GATE_ALREADY_DECIDED"); self.assertEqual(g.adopt("e", "LIFECYCLE_FENCED", "K9"), "PUBLISHED"); self.assertEqual(g.read("e")["key"], "K2")      # existing decision never rewritten
    def test_the_real_gate_is_create_if_absent_owner_only_and_never_replaces_a_decision(self):
        g = ObjectStoreEventGate(InMemoryObjectStore()); self.assertEqual(g.claim("e", "A", "K"), ("A", None, True)); self.assertEqual(g.claim("e", "B", "K"), ("A", None, False)); self.assertEqual(g.claim("e", "A", "K"), ("A", None, False))   # a REPLAYED active owner token is not an acquisition
        self.assertEqual(code(g.decide, "e", "B", "LIFECYCLE_FENCED"), "SHADOW_GATE_NOT_OWNER"); self.assertEqual(code(g.decide, "nope", "A", "PUBLISHED"), "SHADOW_GATE_NOT_OWNER"); self.assertEqual(code(g.decide, "e", "A", "BOGUS"), "SHADOW_GATE_DISPOSITION_INVALID")
        self.assertEqual(g.decide("e", "A", "PUBLISHED"), "PUBLISHED"); self.assertEqual(g.decide("e", "A", "MODEL_ABSTAINED"), "PUBLISHED"); self.assertEqual(g.claim("e", "B", "K"), ("A", "PUBLISHED", False))
    def test_generation_binding_is_persisted_once_owner_only_and_legacy_records_are_never_rewritten(self):
        g = ObjectStoreEventGate(InMemoryObjectStore()); g.claim("e", "A", "K"); g.bind_generation("e", "A", "GEN1"); g.bind_generation("e", "A", "GEN1"); self.assertEqual(code(g.bind_generation, "e", "A", "GEN2"), "SHADOW_GATE_GENERATION_MISMATCH"); self.assertEqual(code(g.bind_generation, "e", "B", "GEN1"), "SHADOW_GATE_NOT_OWNER")
        self.assertEqual((g.read("e")["key"], g.read("e")["gen"]), ("K", "GEN1")); g.decide("e", "A", "PUBLISHED"); self.assertEqual(g.read("e")["gen"], "GEN1")
        store = InMemoryObjectStore(); store.put_if_absent("shadow_gate/decision/" + json.dumps("L"), json.dumps({"o": "OLD", "d": "MODEL_ABSTAINED"}).encode()); g2 = ObjectStoreEventGate(store)       # a legacy decision with NO key
        self.assertEqual(g2.read("L")["key"], None); self.assertEqual(g2.adopt("L", "PUBLISHED", "K"), "MODEL_ABSTAINED"); self.assertEqual(g2.read("L")["key"], None)
    def test_a_constant_or_repeated_attempt_label_cannot_cause_a_second_acquisition(self):
        for mk in ("same publisher", "fresh instance same worker"):
            a = Rig(); a.p.declare_schedule(); a.p._aid = lambda: "CONST"; out = {}
            if mk == "same publisher": peerp = a
            else: peerp = peer(a, "W1", fenced={"t1"}); peerp.p._aid = lambda: "CONST"
            def cb(slot, peerp=peerp):
                out["x"] = code(peerp.p.trigger, "k", "t1"); return ("PUBLISH", {"p": "t1"})
            a.p._mres = BM(GEN, cb); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(out["x"], "SHADOW_EVENT_OWNED_ELSEWHERE", mk); self.assertEqual((a.sink.commits, a.term.commits), (["E-k-t1"], []), mk)
        r = Rig(); r.p.declare_schedule(); real = r.gate.claim; r.gate.claim = lambda g, o, k: (real(g, o, k)[0], None, False)               # a gate that echoes the owner without an acquisition receipt
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual(effects(r), ([], [], []))
        r.gate.claim = lambda g, o, k: (o, None); self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_GATE_MALFORMED")
    def test_PENDING_WRITE_sink_channel_an_absent_readback_after_a_commit_exception_is_not_final_noncommit(self):
        a = Rig(); a.p.declare_schedule(); real = a.sink.commit; late = []
        def commit(eid, payload): late.append((eid, payload)); raise RuntimeError("transport timeout")                                # the write is still in flight
        a.sink.commit = commit
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t1")                                                                   # readback absent, original exception, claim HELD
        for b in (peer(a, "W2", fenced={"t1"}), peer(a, "W1", fenced={"t1"})):                                                         # the next worker must NOT record a fence/abstention
            self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((a.term.commits, a.term.store, b.l.fenced("k")), ([], {}, []))
        self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE")                                               # even the same publisher object
        real(*late[0])                                                                                                               # the pending write LANDS late
        b = peer(a, "W2", fenced={"t1"}); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.term.commits, b.l.fenced("k"), a.gate._decision(G("t1"))), ([], [], "PUBLISHED"))
    def test_PENDING_WRITE_terminal_channel_an_absent_readback_after_a_commit_exception_is_not_final_noncommit(self):
        a = Rig(verdicts={"t1": ("ABSTAIN", "x")}); a.p.declare_schedule(); real = a.term.commit; late = []
        def commit(eid, out, d): late.append((eid, out, d)); raise RuntimeError("transport timeout")
        a.term.commit = commit
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t1")
        b = peer(a, "W2", verdicts={"t1": ("PUBLISH", {"p": 1})}); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((b.calls, a.sink.commits, a.sink.store), ([], [], {}))      # no publication while the abstention may still land
        real(*late[0]); self.assertEqual(peer(a, "W2", verdicts={"t1": ("PUBLISH", {"p": 1})}).p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((a.sink.commits, a.gate._decision(G("t1"))), ([], "MODEL_ABSTAINED"))
    def test_a_Refusal_from_an_effect_port_is_not_proof_of_final_noncommit_on_either_channel(self):
        for code_ in ("SINK_PRE_WRITE_DENIAL", "SOMETHING_UNFAMILIAR"):
            a = Rig(); a.p.declare_schedule(); real = a.sink.commit; late = []
            def commit(eid, payload, code_=code_): late.append((eid, payload)); raise Refusal(eid, code=code_)                    # enqueues a late write, then raises a typed Refusal
            a.sink.commit = commit
            self.assertEqual(code(a.p.trigger, "k", "t1"), code_)
            for b in (peer(a, "W2", fenced={"t1"}), peer(a, "W1", fenced={"t1"})): self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((a.term.commits, a.term.store, b.l.fenced("k")), ([], {}, []))
            self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE")
            real(*late[0]); self.assertEqual(peer(a, "W2", fenced={"t1"}).p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.term.commits, a.gate._decision(G("t1"))), ([], "PUBLISHED"))
        a = Rig(verdicts={"t1": ("ABSTAIN", "x")}); a.p.declare_schedule(); realt = a.term.commit; late = []
        def tcommit(eid, out, d): late.append((eid, out, d)); raise Refusal(eid, code="TERM_UNFAMILIAR")
        a.term.commit = tcommit; self.assertEqual(code(a.p.trigger, "k", "t1"), "TERM_UNFAMILIAR")
        b = peer(a, "W2", verdicts={"t1": ("PUBLISH", {"p": 1})}); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((b.calls, a.sink.commits, a.sink.store), ([], [], {}))
        realt(*late[0]); self.assertEqual(peer(a, "W2", verdicts={"t1": ("PUBLISH", {"p": 1})}).p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((a.sink.commits, a.gate._decision(G("t1"))), ([], "MODEL_ABSTAINED"))
    def test_a_write_that_lands_and_then_raises_Refusal_is_adopted_without_recompute_on_both_channels(self):
        a = Rig(); a.p.declare_schedule(); real = a.sink.commit
        def commit(eid, payload): real(eid, payload); raise Refusal(eid, code="LANDED_THEN_REFUSED")
        a.sink.commit = commit; self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.calls, a.gate._decision(G("t1")), a.sink.store), (["t1"], "PUBLISHED", {"E-k-t1": {"p": "t1"}}))     # readback finds the landed record: recorded, one model call
        b = Rig(verdicts={"t1": ("ABSTAIN", "x")}); b.p.declare_schedule(); realt = b.term.commit
        def tcommit(eid, out, d): realt(eid, out, d); raise Refusal(eid, code="LANDED_THEN_REFUSED")
        b.term.commit = tcommit; self.assertEqual(b.p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((b.calls, b.gate._decision(G("t1"))), (["t1"], "MODEL_ABSTAINED"))
    def test_publisher_controlled_pre_effect_denials_still_release(self):
        r = Rig(); r.p.declare_schedule(); r.l.seal("k"); self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_RETROACTIVE_BACKFILL_PROHIBITED")                   # ledger refusal before any effect
        self.assertEqual(r.gate.read(G("t1"))["state"], "RELEASED")
        r2 = Rig(); r2.p.declare_schedule(); r2.p._hist = lambda k, t, e: ("PASS", "UNKNOWN", GEN); self.assertEqual(code(r2.p.trigger, "k", "t1"), "SHADOW_HISTORICAL_ELIGIBILITY_NOT_AUTHORITATIVE_HELD"); self.assertEqual(r2.gate.read(G("t1"))["state"], "RELEASED")
    def test_missing_ambiguous_or_malformed_original_key_records_are_held_and_never_guessed_from_a_new_id(self):
        def legacy(r, claim=None, decision=None):                                                                                   # write raw legacy/odd records straight into the gate store
            st = r.gate._s
            if claim is not None: st.put_if_absent("shadow_gate/claim/" + json.dumps(G("t1")), json.dumps(claim).encode())
            if decision is not None: st.put_if_absent("shadow_gate/decision/" + json.dumps(G("t1")), json.dumps(decision).encode())
        cases = (("legacy decision, no key, no claim", None, {"o": "OLD", "d": "PUBLISHED"}, "SHADOW_EVENT_ORIGINAL_KEY_MISSING_HELD"),
                 ("legacy decision, no key, claim has key", {"o": "OLD#1", "s": "ACTIVE", "k": "E-k-t1", "g": None}, {"o": "OLD", "d": "PUBLISHED"}, "SHADOW_EVENT_ORIGINAL_KEY_MISSING_HELD"),
                 ("ACTIVE claim, no key", {"o": "OLD#1", "s": "ACTIVE"}, None, "SHADOW_EVENT_ORIGINAL_KEY_MISSING_HELD"),
                 ("claim/decision keys disagree", {"o": "OLD#1", "s": "ACTIVE", "k": "E-k-t1", "g": None}, {"o": "OLD#1", "d": "PUBLISHED", "k": "E-OTHER"}, "SHADOW_EVENT_KEY_DISAGREEMENT_HELD"),
                 ("empty key", {"o": "OLD#1", "s": "ACTIVE", "k": "", "g": None}, None, "SHADOW_EVENT_GATE_MALFORMED"),
                 ("non-str key", {"o": "OLD#1", "s": "ACTIVE", "k": 7, "g": None}, None, "SHADOW_EVENT_GATE_MALFORMED"),
                 ("unknown state", {"o": "OLD#1", "s": "WEIRD", "k": "E-k-t1", "g": None}, None, "SHADOW_EVENT_GATE_MALFORMED"),
                 ("unknown disposition", {"o": "OLD#1", "s": "ACTIVE", "k": "E-k-t1", "g": None}, {"o": "OLD#1", "d": "BOGUS", "k": "E-k-t1"}, "SHADOW_EVENT_GATE_MALFORMED"))
        for name, claim, decision, want in cases:
            for disp, place in (("PUBLISHED", "sink"), ("MODEL_ABSTAINED", "term")):
                a = Rig(); a.p.declare_schedule(); legacy(a, claim, dict(decision, d=disp) if decision and decision.get("d") == "PUBLISHED" else decision)
                before = (a.gate._s.get("shadow_gate/claim/" + json.dumps(G("t1"))), a.gate._s.get("shadow_gate/decision/" + json.dumps(G("t1"))))
                b = peer(a, "W2"); b.p._eid = lambda k, t: "E-NEW-%s-%s" % (k, t)                                                    # a NEW id pointing at an UNRELATED same-disposition record
                if place == "sink": a.sink.store["E-NEW-k-t1"] = {"p": "UNRELATED"}
                else: a.term.store["E-NEW-k-t1"] = ("MODEL_ABSTAINED", "unrelated")
                self.assertEqual(code(b.p.trigger, "k", "t1"), want, name); self.assertEqual((b.calls, b.l.coverage("k"), b.l.fenced("k"), a.sink.commits, a.term.commits), ([], (0, 4), [], [], []), name)
                self.assertEqual((a.gate._s.get("shadow_gate/claim/" + json.dumps(G("t1"))), a.gate._s.get("shadow_gate/decision/" + json.dumps(G("t1")))), before, name)   # no legacy record mutated
    def test_unclaimed_or_released_evidence_is_not_adopted_by_guess(self):
        a = Rig(); a.p.declare_schedule(); a.sink.store["E-k-t1"] = {"p": "t1"}                                                      # evidence with NO gate record at all
        self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD"); self.assertEqual((a.calls, a.l.coverage("k"), a.gate.read(G("t1"))), ([], (0, 4), None))
        b = Rig(); b.p.declare_schedule(); b.term.store["E-k-t1"] = ("LIFECYCLE_FENCED", ""); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD"); self.assertEqual((b.l.fenced("k"), b.gate.read(G("t1"))), ([], None))
        c = Rig(); c.p.declare_schedule(); c.p._mres = BM(GEN, lambda s: (_ for _ in ()).throw(RuntimeError("boom")))
        with self.assertRaises(RuntimeError): c.p.trigger("k", "t1")                                                                 # released clean failure
        c.sink.store["E-k-t1"] = {"p": "late"}; self.assertEqual(code(peer(c, "W1").p.trigger, "k", "t1"), "SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD")      # evidence after a RELEASE is anomalous: held
    def test_recovery_reads_the_logical_slot_first_and_never_asks_the_current_id_provider(self):
        asked = []
        def provider_down(k, t): asked.append((k, t)); raise RuntimeError("id provider unavailable")
        a = Rig(); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); b = peer(a, "W2"); b.p._eid = provider_down
        self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((asked, b.calls, a.sink.commits), ([], [], ["E-k-t1"]))
        a2 = Rig(verdicts={"t1": ("ABSTAIN", "x")}); a2.p.declare_schedule(); a2.p.trigger("k", "t1"); c = peer(a2, "W2", fenced={"t1"}, verdicts={"t1": ("PUBLISH", {"p": 1})}); c.p._eid = provider_down
        self.assertEqual(c.p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((asked, c.calls, a2.sink.commits), ([], [], []))
        a3 = Rig(); a3.p.declare_schedule(); a3.sink.fail_before = {"E-k-t1"}; orig = a3.sink.readback; n = [0]
        def rb(eid):
            n[0] += 1
            if n[0] >= 2: raise RuntimeError("down")
            return orig(eid)
        a3.sink.readback = rb; self.assertEqual(code(a3.p.trigger, "k", "t1"), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN"); a3.sink.readback = orig         # undecided unknown attempt
        d = peer(a3, "W2"); d.p._eid = provider_down; self.assertEqual(code(d.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((asked, d.calls), ([], []))       # still held; provider never consulted
        e = Rig(); e.p.declare_schedule(); e.p._eid = provider_down                                                                    # fresh path legitimately needs it: provider failure is a clean refusal, no effect
        with self.assertRaises(RuntimeError): e.p.trigger("k", "t1")
        self.assertEqual((e.calls, e.sink.commits, e.gate.read(G("t1"))), ([], [], None))
    def test_a_later_supplied_record_id_recovers_the_original_effect_by_the_persisted_key_and_never_recomputes(self):
        a = Rig(); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.gate.read(G("t1"))["key"], a.gate.read(G("t1"))["gen"]), ("E-k-t1", GEN))   # key persisted BEFORE the effect, generation once eligible
        b = peer(a, "W2"); b.p._eid = lambda k, t: "E-GEN2-%s-%s" % (k, t); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((b.calls, a.sink.commits, b.l.coverage("k")), ([], ["E-k-t1"], (1, 4)))
        a2 = Rig(verdicts={"t1": ("ABSTAIN", "x")}); a2.p.declare_schedule(); a2.p.trigger("k", "t1"); c = peer(a2, "W2", fenced={"t1"}, verdicts={"t1": ("PUBLISH", {"p": 1})}); c.p._eid = lambda k, t: "E-GEN2-%s-%s" % (k, t)
        self.assertEqual(c.p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((c.calls, a2.sink.commits, a2.term.commits), ([], [], ["E-k-t1"]))
        a3 = Rig(); a3.p.declare_schedule(); a3.gate.claim(G("t1"), "OLD#1", "E-k-t1"); a3.gate.decide(G("t1"), "OLD#1", "PUBLISHED")                    # decided, evidence absent under BOTH ids: held, never recomputed
        d = peer(a3, "W2"); d.p._eid = lambda k, t: "E-GEN2-%s-%s" % (k, t); self.assertEqual(code(d.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_NOT_EVIDENCED"); self.assertEqual((d.calls, a3.sink.commits), ([], []))
        a4 = Rig(); a4.p.declare_schedule(); a4.p._mres = BM(GEN, lambda s: (_ for _ in ()).throw(RuntimeError("boom")))
        with self.assertRaises(RuntimeError): a4.p.trigger("k", "t1")                                                                   # clean pre-effect failure released: a new id is simply a new attempt
        e = peer(a4, "W2"); e.p._eid = lambda k, t: "E-GEN2-%s-%s" % (k, t); self.assertEqual(e.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(a4.sink.commits, ["E-GEN2-k-t1"]); self.assertEqual(a4.gate.read(G("t1"))["key"], "E-GEN2-k-t1")
    def test_concurrent_workers_with_opposite_intents_yield_exactly_one_disposition_and_one_effect(self):
        for rnd in range(25):
            a = Rig(); a.p.declare_schedule(); outs = []; bar = threading.Barrier(4)
            ws = [a] + [peer(a, "W%d" % i, fenced={"t1"} if i % 2 else (), verdicts={"t1": ("ABSTAIN", "x")} if i == 2 else None) for i in (2, 3, 4)]
            ws[0].p._wid = "W1"
            def run(w):
                bar.wait()
                try: outs.append(w.p.trigger("k", "t1"))
                except Refusal as e: outs.append(e.code)
            ts = [threading.Thread(target=run, args=(w,)) for w in ws]; [t.start() for t in ts]; [t.join() for t in ts]
            decided = a.gate._decision(G("t1")); won = [o for o in outs if o in ("PUBLISHED", "MODEL_ABSTAINED", "LIFECYCLE_FENCED")]
            self.assertTrue(all(o == decided for o in won), (outs, decided)); self.assertLessEqual(len(a.sink.commits) + len(a.term.commits), 1)
            self.assertEqual(len(a.sink.store) + len(a.term.store), 1 if decided else len(a.sink.store) + len(a.term.store)); self.assertFalse(a.sink.store and a.term.store)
            self.assertTrue(set(o for o in outs if o not in won) <= {"SHADOW_EVENT_OWNED_ELSEWHERE", "SHADOW_EVENT_DECISION_NOT_EVIDENCED"}, outs)

SHARED = lambda k, t: "E-SHARED"                                           # a SUPPLIED id provider that (wrongly) returns ONE opaque record id for DIFFERENT slots: a code-path witness, not a claim about any real provider
def overlap(a, b, a_slot, b_slot):
    """Deterministic overlap: B completes its sink readback EMPTY, then A runs to completion, then B resumes with a STALE (empty) view of BOTH stores: no evidence is visible to B, only the shared conditional authority can stop it."""
    orig_s, orig_t = a.sink.readback, a.term.readback; st = {"armed": True, "stale": False}
    def sink_rb(eid):
        r = orig_s(eid)
        if st["armed"] and r is None: st["armed"] = False; a.p.trigger("k", a_slot); st["stale"] = True
        return None if st["stale"] else r
    a.sink.readback = sink_rb; a.term.readback = lambda eid: None if st["stale"] else orig_t(eid)
    try: return code(b.p.trigger, "k", b_slot)
    finally: a.sink.readback, a.term.readback = orig_s, orig_t

class CrossSlotRecordId(unittest.TestCase):
    def _two(self, a_v=None, b_v=None):
        a = Rig(verdicts=a_v); a.p.declare_schedule(); a.p._eid = SHARED
        b = peer(a, "W2", verdicts=b_v); b.p._eid = SHARED; return a, b
    def test_same_id_for_two_slots_publish_vs_abstain_second_worker_has_no_model_sink_or_terminal_effect(self):
        for first_pub in (True, False):
            va = {"t1": ("PUBLISH", {"p": 1})} if first_pub else {"t1": ("ABSTAIN", "x")}; vb = {"t2": ("ABSTAIN", "y")} if first_pub else {"t2": ("PUBLISH", {"p": 2})}
            a, b = self._two(va, vb)
            self.assertEqual(overlap(a, b, "t1", "t2"), "SHADOW_EVENT_ID_CONFLICT")
            self.assertEqual((b.calls, b.l.coverage("k"), b.l.fenced("k")), ([], (0, 4), []))                                        # the loser: no model call, nothing recorded in its ledger
            self.assertEqual((a.calls, a.gate._decision(G("t1")), a.gate._decision(G("t2"))), (["t1"], "PUBLISHED" if first_pub else "MODEL_ABSTAINED", None))
            self.assertEqual((a.sink.commits, list(a.sink.store)) if first_pub else (a.term.commits, list(a.term.store)), (["E-SHARED"], ["E-SHARED"]))   # exactly ONE effect for the id, the winner's
            self.assertEqual((a.term.commits, list(a.term.store)) if first_pub else (a.sink.commits, list(a.sink.store)), ([], []))   # no opposite effect under the same record id
            self.assertEqual(a.gate.read(G("t2"))["state"], "RELEASED")                                                              # clean pre-effect refusal
    def test_same_id_same_payload_is_not_counted_as_two_slots(self):
        a, b = self._two({"t1": ("PUBLISH", {"p": "same"})}, {"t2": ("PUBLISH", {"p": "same"})})
        self.assertEqual(overlap(a, b, "t1", "t2"), "SHADOW_EVENT_ID_CONFLICT"); self.assertEqual((a.sink.commits, b.l.coverage("k"), a.l.coverage("k")), (["E-SHARED"], (0, 4), (1, 4)))
        for w in (b, peer(a, "W3")):                                                                                                  # retries, including a third fresh-ledger worker: still refused, evidence never adopted by the wrong slot
            w.p._eid = SHARED; self.assertEqual(code(w.p.trigger, "k", "t2"), "SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD"); self.assertEqual((w.l.coverage("k"), a.gate._decision(G("t2"))), ((0, 4), None))
        self.assertEqual(a.sink.commits, ["E-SHARED"])
    def test_restart_and_readback_adopt_only_for_the_bound_slot(self):
        a, b = self._two(); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED")
        self.assertEqual(code(b.p.trigger, "k", "t2"), "SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD"); self.assertEqual((b.calls, a.gate._decision(G("t2"))), ([], None))
        c = peer(a, "W3"); c.p._eid = SHARED; self.assertEqual(c.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((c.calls, a.sink.commits), ([], ["E-SHARED"]))   # same-slot restart still recovers with no model/sink effect
        d = peer(a, "W4"); d.p._eid = lambda k, t: (_ for _ in ()).throw(RuntimeError("id provider down")); self.assertEqual(d.p.trigger("k", "t1"), "PUBLISHED")           # same-slot persisted-key recovery without the provider
    def test_a_stale_claim_of_another_slot_cannot_adopt_the_evidence(self):
        a, b = self._two(); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED")                                                   # t1 bound E-SHARED and published
        b.gate.claim(G("t2"), "OLD#1", "E-SHARED")                                                                                  # t2 holds a crashed ACTIVE claim carrying the SAME key (claimed before binding existed / provider bug)
        self.assertEqual(code(b.p.trigger, "k", "t2"), "SHADOW_EVENT_ID_CONFLICT"); self.assertEqual((b.calls, b.l.coverage("k"), a.gate._decision(G("t2"))), ([], (0, 4), None))
    def test_missing_or_inconsistent_binding_holds_and_creates_nothing(self):
        for dispo, place in (("PUBLISHED", "sink"), ("MODEL_ABSTAINED", "term")):
            a = Rig(); a.p.declare_schedule()
            a.gate.claim(G("t1"), "OLD#1", "E-k-t1"); a.gate.decide(G("t1"), "OLD#1", dispo)                                          # legacy: claim+decision, NO record binding
            (a.sink.store if place == "sink" else a.term.store)["E-k-t1"] = {"p": 1} if place == "sink" else ("MODEL_ABSTAINED", "x")
            b = peer(a, "W2"); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_ID_BINDING_MISSING_HELD"); self.assertEqual((b.calls, b.l.coverage("k"), a.gate.record_slot("E-k-t1")), ([], (0, 4), None))   # held; the publisher never creates the binding on recovery
        a = Rig(); a.p.declare_schedule(); a.gate.claim(G("t1"), "OLD#1", "E-k-t1"); a.gate.decide(G("t1"), "OLD#1", "PUBLISHED"); a.gate._s.put_if_absent("shadow_gate/record/" + json.dumps("E-k-t1"), b"not json")
        a.sink.store["E-k-t1"] = {"p": 1}; self.assertRaises(Exception, peer(a, "W2").p.trigger, "k", "t1")                      # a malformed binding never adopts
        a = Rig(); a.p.declare_schedule(); a.gate.claim(G("t1"), "OLD#1", "E-k-t1"); a.gate.decide(G("t1"), "OLD#1", "PUBLISHED"); a.gate.bind_record("E-k-t1", G("t3")); a.sink.store["E-k-t1"] = {"p": 1}
        self.assertEqual(code(peer(a, "W2").p.trigger, "k", "t1"), "SHADOW_EVENT_ID_CONFLICT")                                       # inconsistent binding: another slot owns the id
    def test_an_unreadable_binding_authority_is_a_clean_pre_effect_refusal(self):
        a = Rig(); a.p.declare_schedule(); a.gate.bind_record = lambda rid, slot: (_ for _ in ()).throw(RuntimeError("down"))
        self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_EVENT_ID_BINDING_UNKNOWN"); self.assertEqual((effects(a), a.gate.read(G("t1"))["state"]), (([], [], []), "RELEASED"))
    def test_distinct_ids_control_both_slots_proceed(self):
        a = Rig(); a.p.declare_schedule(); b = peer(a, "W2"); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(b.p.trigger("k", "t2"), "PUBLISHED")
        self.assertEqual((a.sink.commits, a.gate.record_slot("E-k-t1"), a.gate.record_slot("E-k-t2")), (["E-k-t1", "E-k-t2"], G("t1"), G("t2")))
    def test_the_binding_is_create_only_and_never_replaced(self):
        g = ObjectStoreEventGate(InMemoryObjectStore()); g.qualify_isolated("SYN-NS"); self.assertEqual(g.bind_record("r", "S1"), "S1"); self.assertEqual(g.bind_record("r", "S2"), "S1"); self.assertEqual(g.record_slot("r"), "S1"); self.assertIsNone(g.record_slot("other"))


class LegacyMixedHistory(unittest.TestCase):
    """SYNTHETIC. Pre-existing (legacy) history has NO record-to-slot binding; an EMPTY read cannot prove an id is fresh across old effects. Without an attested isolated binding namespace every fresh effect path is HELD before any claim/binding/model/effect. No migration, freshness proof, adoption of unbound legacy evidence or takeover is invented; the binding owner is the function that provisions the sink/terminal namespace with the gate (Platform/ML), and it must attest isolation or reconcile a complete prior binding set."""
    def _legacy(self):
        a = Rig(); a.gate = ObjectStoreEventGate(InMemoryObjectStore()); a.p._gate = a.gate                                          # NO qualification marker: the gate was never attested isolated
        a.gate.claim(G("t1"), "OLD#1", "E-SHARED"); a.gate.decide(G("t1"), "OLD#1", "PUBLISHED"); a.sink.store["E-SHARED"] = {"p": "legacy"}; a.sink.commits.append("E-SHARED")   # slot A: legitimate older claim/decision/effect, unbound
        return a
    def _snap(self, a): return (sorted(a.gate._s.list_prefix("shadow_gate/")), dict(a.sink.store), dict(a.term.store), list(a.sink.commits), list(a.term.commits))
    def test_mixed_history_with_stale_empty_reads_is_refused_before_any_claim_binding_or_effect(self):
        a = self._legacy(); b = peer(a, "W2", verdicts={"t2": ("ABSTAIN", "y")}); b.p._eid = SHARED; before = self._snap(a)
        sink_rb, term_rb = a.sink.readback, a.term.readback; a.sink.readback = lambda eid: None; a.term.readback = lambda eid: None                    # stale-empty views of the old effect
        self.assertEqual(code(b.p.trigger, "k", "t2"), "SHADOW_EVENT_ID_NAMESPACE_UNQUALIFIED_HELD")
        self.assertEqual((self._snap(a), b.calls, b.l.coverage("k"), a.gate.record_slot("E-SHARED")), (before, [], (0, 4), None))   # no new gate record (no claim, no reverse entry), no model call, no losing effect, the original decision and publication intact
        self.assertEqual((a.gate._decision(G("t1")), a.sink.store["E-SHARED"]), ("PUBLISHED", {"p": "legacy"}))
        c = peer(a, "W3", verdicts={"t2": ("PUBLISH", {"p": 2})}); c.p._eid = SHARED                                                         # opposite effect, same id
        self.assertEqual(code(c.p.trigger, "k", "t2"), "SHADOW_EVENT_ID_NAMESPACE_UNQUALIFIED_HELD"); self.assertEqual(self._snap(a), before)
        a.sink.readback, a.term.readback = sink_rb, term_rb; self.assertEqual(code(c.p.trigger, "k", "t2"), "SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD"); self.assertEqual(self._snap(a), before)        # once the old effect is VISIBLE it is held as unbound evidence, never adopted
    def test_the_attestation_itself_is_refused_over_existing_unbound_history_and_is_create_only(self):
        a = self._legacy(); self.assertEqual(code(a.gate.qualify_isolated, "SYN-NS"), "SHADOW_GATE_NAMESPACE_NOT_EMPTY"); self.assertIsNone(a.gate.namespace_ref())
        g = ObjectStoreEventGate(InMemoryObjectStore()); self.assertEqual(g.qualify_isolated("SYN-NS"), "SYN-NS"); self.assertEqual(g.qualify_isolated("SYN-NS"), "SYN-NS"); self.assertEqual(code(g.qualify_isolated, "OTHER"), "SHADOW_GATE_NAMESPACE_MISMATCH")
        self.assertEqual(code(ObjectStoreEventGate(InMemoryObjectStore()).bind_record, "r", "S"), "SHADOW_GATE_NAMESPACE_UNQUALIFIED")                  # the binding authority itself fails closed
        g.claim("e", "A#1", "K"); h = ObjectStoreEventGate(InMemoryObjectStore()); h.claim("e", "A#1", "K"); self.assertEqual(code(h.qualify_isolated, "SYN-NS"), "SHADOW_GATE_NAMESPACE_NOT_EMPTY")
    def test_visible_legacy_effects_stay_held_never_adopted_and_never_bound_on_recovery(self):
        a = self._legacy(); b = peer(a, "W2"); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_ID_BINDING_MISSING_HELD")   # visible, unbound legacy evidence is held, never adopted
        self.assertEqual((b.calls, b.l.coverage("k")), ([], (0, 4)))
    def test_unreadable_namespace_authority_is_held_and_a_properly_qualified_synthetic_control_proceeds(self):
        a = Rig(); a.p.declare_schedule(); a.gate.namespace_ref = lambda: (_ for _ in ()).throw(RuntimeError("down")); self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_EVENT_ID_BINDING_UNKNOWN"); self.assertEqual((effects(a), a.gate.read(G("t1"))), (([], [], []), None))
        c = Rig(); c.p.declare_schedule(); self.assertEqual(c.gate.namespace_ref(), "SYNTHETIC-ISOLATED-NAMESPACE-TEST-ONLY"); self.assertEqual(c.p.trigger("k", "t1"), "PUBLISHED")     # SYNTHETIC attested control: the fresh path works


class ChannelScope(unittest.TestCase):
    """SYNTHETIC. What CODE checks: the gate is attested QUALIFIED for an opaque ref and BOTH effect channels present that same ref (presence + equality, before any claim/binding/model/effect). What code CANNOT check: that a channel's presented ref is truthful. A copied label is not physical provenance."""
    def _mixed(self, sink=None, term=None, gate_from=None):
        A = Rig(); B = Rig(); B.sink.store["E-SHARED"] = {"p": "old"}; B.sink.commits.append("E-SHARED"); B.sink.ns = "NS-B"; B.term.ns = "NS-B"                    # stores B carry an OLDER unbound effect X and their own namespace
        sink = {"A": A.sink, "B": B.sink}[sink or "B"]; term = {"A": A.term, "B": B.term}[term or "B"]
        p = ShadowPublisher(A.l, schedule=SCHED, fence=lambda k, t: False, event_id=SHARED, model_resolver=BM(GEN, A.model), sink=sink, historical_eligibility=ELIG_OK, terminal_store=term, event_gate=A.gate, worker_id="W9"); p.declare_schedule()
        B.sink.readback = lambda e: None; B.term.readback = lambda e: None                                                                                   # stale-empty reads of the old effect
        return A, B, p
    def _snap(self, A, B): return (sorted(A.gate._s.list_prefix("shadow_gate/")), dict(A.sink.store), dict(B.sink.store), dict(A.term.store), dict(B.term.store), list(A.sink.commits), list(B.sink.commits), list(A.term.commits), list(B.term.commits))
    def test_sink_only_terminal_only_and_pair_substitution_are_held_before_any_claim_binding_or_effect(self):
        for sink, term in (("B", "A"), ("A", "B"), ("B", "B")):
            A, B, p = self._mixed(sink, term); before = self._snap(A, B)
            self.assertEqual(code(p.trigger, "k", "t2"), "SHADOW_EVENT_CHANNEL_NAMESPACE_MISMATCH_HELD", (sink, term)); self.assertEqual((self._snap(A, B), A.calls, B.calls, A.gate.record_slot("E-SHARED")), (before, [], [], None))
    def test_an_absent_or_failing_attestation_accessor_is_held(self):
        for which in ("sink", "term"):
            A = Rig(); A.p.declare_schedule(); before = sorted(A.gate._s.list_prefix("shadow_gate/"))
            class Bare:
                def __init__(self, inner): self._i = inner
                def commit(self, *a): return self._i.commit(*a)
                def readback(self, *a): return self._i.readback(*a)
            class Boom(Bare):
                def attested_namespace(self): raise RuntimeError("down")
            for wrap, want in ((Bare, "SHADOW_EVENT_CHANNEL_NAMESPACE_UNATTESTED_HELD"), (Boom, "SHADOW_EVENT_ID_BINDING_UNKNOWN")):
                if which == "sink": A.p._sink = wrap(A.sink)
                else: A.p._term = wrap(A.term)
                self.assertEqual(code(A.p.trigger, "k", "t1"), want); self.assertEqual((sorted(A.gate._s.list_prefix("shadow_gate/")), effects(A)), (before, ([], [], [])))
                A.p._sink, A.p._term = A.sink, A.term
    def test_matching_synthetic_control_publishes_and_restarts_with_the_persisted_key(self):
        A = Rig(); A.p.declare_schedule(); self.assertEqual(A.p.trigger("k", "t1"), "PUBLISHED"); b = peer(A, "W2"); b.p._eid = lambda k, t: (_ for _ in ()).throw(RuntimeError("id provider down")); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((b.calls, A.sink.commits), ([], ["E-k-t1"]))
    def test_LIMIT_a_copied_label_is_a_provider_assertion_not_provenance(self):
        A, B, p = self._mixed("B", "B"); B.sink.ns = B.term.ns = SYN_NS                                                                                       # stores B simply REPEAT the attested label
        with self.assertRaises(RuntimeError): p.trigger("k", "t2")                                                                                       # it passes every label check and REACHES the commit on the older store (the double then refuses the different payload): code compares labels only; truthfulness is the binding owner's attestation (see qualify_isolated)

class HookStore(InMemoryObjectStore):
    def __init__(self): super().__init__(); self.after_marker = None; self.before_match = None; self.lie = False
    def put_if_absent(self, k, d):
        r = super().put_if_absent(k, d)
        if r and k.endswith("/namespace") and self.after_marker: h, self.after_marker = self.after_marker, None; h()
        return r
    def put_if_match(self, k, d, e):
        if self.before_match: h, self.before_match = self.before_match, None; h()
        return super().put_if_match(k, d, e)
    def list_prefix(self, pre):
        self.lists = getattr(self, "lists", 0) + 1
        if getattr(self, "fail_on_list", None) == self.lists: raise RuntimeError("listing failed")
        if getattr(self, "on_list", None) and self.on_list[0] == self.lists: h = self.on_list[1]; self.on_list = None; h()
        return [] if self.lie else super().list_prefix(pre)

class QualificationWindow(unittest.TestCase):
    """qualify_isolated is a marker-first PROTOCOL over the existing CAS port, not an atomic emptiness proof."""
    def _pub(self, g):
        r = Rig(); r.gate = g; r.p._gate = g; r.p.declare_schedule(); return r
    def test_a_claim_inserted_after_the_marker_and_before_the_listing_is_seen_and_the_namespace_is_never_qualified(self):
        st = HookStore(); g = ObjectStoreEventGate(st); st.after_marker = lambda: g.claim("e", "L#1", "K")
        self.assertEqual(code(g.qualify_isolated, SYN_NS), "SHADOW_GATE_NAMESPACE_NOT_EMPTY"); self.assertIsNone(g.namespace_ref()); self.assertEqual(json.loads(st.get("shadow_gate/namespace")[0])["st"], "REJECTED"); self.assertEqual(code(g.qualify_isolated, SYN_NS), "SHADOW_GATE_NAMESPACE_NOT_EMPTY")   # REJECTED (never transiently QUALIFIED) by the FIRST listing
        r = self._pub(g); self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_ID_NAMESPACE_UNQUALIFIED_HELD"); self.assertEqual(effects(r), ([], [], []))
    def test_a_claim_inserted_between_the_first_listing_and_the_qualifying_write_is_caught_by_the_second_listing_and_revoked(self):
        st = HookStore(); g = ObjectStoreEventGate(st); st.before_match = lambda: g.claim("e", "L#1", "K")
        self.assertEqual(code(g.qualify_isolated, SYN_NS), "SHADOW_GATE_NAMESPACE_NOT_EMPTY"); self.assertIsNone(g.namespace_ref()); self.assertEqual(json.loads(st.get("shadow_gate/namespace")[0])["st"], "REVOKED")
        r = self._pub(g); self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_ID_NAMESPACE_UNQUALIFIED_HELD"); self.assertEqual(effects(r), ([], [], []))
    def test_a_crashed_PENDING_marker_is_unqualified_and_resumes_only_with_the_same_ref(self):
        st = HookStore(); g = ObjectStoreEventGate(st); st.put_if_absent("shadow_gate/namespace", json.dumps({"ref": SYN_NS, "st": "PENDING"}).encode())
        self.assertIsNone(g.namespace_ref()); self.assertEqual(code(g.qualify_isolated, "OTHER"), "SHADOW_GATE_NAMESPACE_MISMATCH"); self.assertEqual(g.qualify_isolated(SYN_NS), SYN_NS); self.assertEqual(g.namespace_ref(), SYN_NS)
        st2 = HookStore(); st2.put_if_absent("shadow_gate/namespace", json.dumps({"ref": SYN_NS}).encode()); g2 = ObjectStoreEventGate(st2); self.assertIsNone(g2.namespace_ref()); self.assertEqual(code(g2.qualify_isolated, SYN_NS), "SHADOW_GATE_NAMESPACE_NOT_EMPTY")   # a legacy-format marker is never promoted
    def test_LIMIT_a_stale_or_partial_listing_and_a_post_qualification_foreign_writer_are_not_detectable_prerequisites(self):
        st = HookStore(); g = ObjectStoreEventGate(st); g.claim("e", "L#1", "K"); st.lie = True                                                              # the port LIES (empty listing over real history)
        self.assertEqual(g.qualify_isolated(SYN_NS), SYN_NS)                                                                                                  # code cannot tell: an authoritative complete listing is an explicit prerequisite, not a runtime proof
        st2 = HookStore(); g2 = ObjectStoreEventGate(st2); g2.qualify_isolated(SYN_NS); g2.claim("e", "L#1", "K"); self.assertEqual(g2.namespace_ref(), SYN_NS)     # a writer violating quiescence AFTER qualification is not detected either
    def test_a_clean_quiescent_qualification_succeeds_and_is_idempotent(self):
        g = ObjectStoreEventGate(HookStore()); self.assertEqual(g.qualify_isolated(SYN_NS), SYN_NS); self.assertEqual(g.qualify_isolated(SYN_NS), SYN_NS); self.assertEqual(g.namespace_ref(), SYN_NS)


class RecoveryChannelScope(unittest.TestCase):
    """SYNTHETIC. Recovery (evidence found BEFORE the fresh path) must adopt only from the channels of the namespace the id was BOUND under; no outcome is rewritten and today's lifecycle is not consulted."""
    EV = {"p": "B-unrelated"}
    def _orig(self, landed=None):
        A = Rig(); A.p.declare_schedule(); A.gate.claim(G("t1"), "OLD#1", "E-k-t1"); A.gate.bind_record("E-k-t1", G("t1"))                       # the ORIGINAL attempt: ACTIVE claim + reverse binding under namespace A
        if landed == "sink": A.sink.store["E-k-t1"] = {"p": "t1"}
        if landed == "term": A.term.store["E-k-t1"] = ("MODEL_ABSTAINED", "orig")
        return A
    def _b(self, which):
        sk, tm = Sink(), TermStore(); sk.ns = tm.ns = "NS-B"
        if which in ("sink", "pair"): sk.store["E-k-t1"] = dict(self.EV)
        if which in ("term", "pair"): tm.store["E-k-t1"] = ("MODEL_ABSTAINED", "b")
        return sk, tm
    def _restart(self, A, sink, term, provider_down=True):
        calls = []; l = ShadowLedger()
        down = lambda k, t: (_ for _ in ()).throw(RuntimeError("id provider down"))
        p = ShadowPublisher(l, schedule=SCHED, fence=lambda k, t: False, event_id=down if provider_down else (lambda k, t: "E-%s-%s" % (k, t)), model_resolver=BM(GEN, lambda sl: calls.append(sl) or ("PUBLISH", {"p": 9})), sink=sink, historical_eligibility=ELIG_OK, terminal_store=term, event_gate=A.gate, worker_id="W2"); p.declare_schedule()
        return p, l, calls
    def _held(self, A, p, l, calls, want):
        before = (sorted(A.gate._s.list_prefix("shadow_gate/")), A.gate._decision(G("t1")))
        self.assertEqual(code(p.trigger, "k", "t1"), want); self.assertEqual((l.coverage("k"), l.fenced("k"), calls, A.gate._decision(G("t1")), sorted(A.gate._s.list_prefix("shadow_gate/"))), ((0, 4), [], [], before[1], before[0]))
    def test_sink_only_terminal_only_and_pair_substitution_on_recovery_are_refused_without_decision_ledger_or_effect(self):
        for which, (sink_from, term_from) in (("sink", ("B", "A")), ("term", ("A", "B")), ("pair", ("B", "B"))):
            A = self._orig(); b_sink, b_term = self._b(which)
            p, l, calls = self._restart(A, b_sink if sink_from == "B" else A.sink, b_term if term_from == "B" else A.term)
            self._held(A, p, l, calls, "SHADOW_EVENT_CHANNEL_NAMESPACE_MISMATCH_HELD"); self.assertEqual(([c for c in b_sink.commits], [c for c in b_term.commits], A.sink.commits, A.term.commits), ([], [], [], []))
    def test_absent_or_failing_accessors_on_recovery_are_held(self):
        class Bare:
            def __init__(self, i): self._i = i
            def commit(self, *a): return self._i.commit(*a)
            def readback(self, *a): return self._i.readback(*a)
        class Boom(Bare):
            def attested_namespace(self): raise RuntimeError("down")
        for wrap, want in ((Bare, "SHADOW_EVENT_CHANNEL_NAMESPACE_UNATTESTED_HELD"), (Boom, "SHADOW_EVENT_ID_BINDING_UNKNOWN")):
            for which in ("sink", "term"):
                A = self._orig("sink" if which == "sink" else "term"); p, l, calls = self._restart(A, wrap(A.sink) if which == "sink" else A.sink, wrap(A.term) if which == "term" else A.term); self._held(A, p, l, calls, want)
    def test_matching_namespace_recovery_adopts_with_the_current_id_provider_down_for_publication_and_abstention(self):
        A = self._orig("sink"); p, l, calls = self._restart(A, A.sink, A.term); self.assertEqual(p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((calls, A.gate._decision(G("t1")), l.coverage("k")), ([], "PUBLISHED", (1, 4)))
        A = self._orig("term"); p, l, calls = self._restart(A, A.sink, A.term); self.assertEqual(p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((calls, A.gate._decision(G("t1")), A.sink.commits, A.term.commits), ([], "MODEL_ABSTAINED", [], []))
    def test_binding_without_recorded_namespace_or_a_gate_no_longer_qualified_holds_recovery(self):
        A = Rig(); A.p.declare_schedule(); A.gate.claim(G("t1"), "OLD#1", "E-k-t1"); A.gate._s.put_if_absent("shadow_gate/record/" + json.dumps("E-k-t1"), json.dumps({"s": G("t1")}).encode()); A.sink.store["E-k-t1"] = {"p": "t1"}   # binding with NO namespace provenance
        p, l, calls = self._restart(A, A.sink, A.term); self._held(A, p, l, calls, "SHADOW_EVENT_ID_NAMESPACE_PROVENANCE_UNAVAILABLE_HELD")
        B = self._orig("sink"); k = "shadow_gate/namespace"; B.gate._s.put_if_match(k, json.dumps({"ref": SYN_NS, "st": "REVOKED"}).encode(), B.gate._s.get(k)[1])
        p, l, calls = self._restart(B, B.sink, B.term); self._held(B, p, l, calls, "SHADOW_EVENT_CHANNEL_NAMESPACE_MISMATCH_HELD")                           # the gate is no longer attested for the binding's namespace: held, nothing rewritten

class QualificationInterruption(unittest.TestCase):
    """The namespace is advertised (QUALIFIED) only AFTER the final listing returned clean; any earlier crash/exception leaves it unusable and a repeat call resumes."""
    def _state(self, st): return json.loads(st.get("shadow_gate/namespace")[0])["st"]
    def test_an_exception_in_the_second_listing_leaves_LISTED_unusable_and_a_repeat_call_resumes(self):
        st = HookStore(); g = ObjectStoreEventGate(st); st.fail_on_list = 2
        with self.assertRaises(RuntimeError): g.qualify_isolated(SYN_NS)
        self.assertEqual((self._state(st), g.namespace_ref()), ("LISTED", None))                                                                         # unfinished validation is NOT advertised
        r = Rig(); r.gate = g; r.p._gate = g; r.p.declare_schedule(); self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_ID_NAMESPACE_UNQUALIFIED_HELD"); self.assertEqual(effects(r), ([], [], []))
        st.fail_on_list = 3
        with self.assertRaises(RuntimeError): g.qualify_isolated(SYN_NS)                                                                                   # repeat call: the resumed final listing fails again
        self.assertEqual((self._state(st), g.namespace_ref()), ("LISTED", None)); st.fail_on_list = None
        self.assertEqual(g.qualify_isolated(SYN_NS), SYN_NS); self.assertEqual((self._state(st), g.namespace_ref()), ("QUALIFIED", SYN_NS))
    def test_a_record_that_appears_while_LISTED_revokes_on_resume(self):
        st = HookStore(); g = ObjectStoreEventGate(st); st.fail_on_list = 2
        with self.assertRaises(RuntimeError): g.qualify_isolated(SYN_NS)
        g.claim("e", "L#1", "K"); self.assertEqual(code(g.qualify_isolated, SYN_NS), "SHADOW_GATE_NAMESPACE_NOT_EMPTY"); self.assertEqual((self._state(st), g.namespace_ref()), ("REVOKED", None))
    def test_LISTED_is_never_usable_by_the_gate_binding_authority(self):
        st = HookStore(); g = ObjectStoreEventGate(st); st.fail_on_list = 2
        with self.assertRaises(RuntimeError): g.qualify_isolated(SYN_NS)
        self.assertEqual(code(g.bind_record, "r", "S"), "SHADOW_GATE_NAMESPACE_UNQUALIFIED")

if __name__ == "__main__": unittest.main()
