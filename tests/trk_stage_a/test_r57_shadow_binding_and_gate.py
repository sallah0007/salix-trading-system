"""R57 (Manager review of 44992a51): SHADOW publication engineering, ML V1.16 s18/s31.B/s32.A/s32.C. SYNTHETIC in-memory doubles only; the governed resolver, generation identity bytes, durable store/provider, scheduler and any lease/takeover rule are NOT supplied and NOT claimed.
(1) The model that may run must be structurally bound to the EVENT-TIME generation the historical resolution names (opaque supplied references). (2) ONE shared per-event CAS claim/decision gate excludes the opposite disposition across publication and non-publication. A passing test is not acceptance."""
import json, threading, unittest
from stage_a.errors import Refusal
from stage_a.ml.shadow_ledger import ShadowLedger
from stage_a.ml.shadow_publication import ShadowPublisher, BoundModel
from stage_a.ml.shadow_event_gate import ObjectStoreEventGate
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r50_shadow_publication import Rig, SCHED, GEN, ELIG_OK

G = lambda t: json.dumps(["k", t])           # the gate key = the logical slot
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def peer(a, wid, fenced=(), verdicts=None, gen=GEN):
    """Another worker with its OWN fresh ledger over the SAME sink / terminal store / gate."""
    n = Rig(fenced=fenced, verdicts=verdicts); n.sink, n.term, n.gate = a.sink, a.term, a.gate
    n.p = ShadowPublisher(n.l, schedule=SCHED, fence=lambda k, t: t in n.fenced, event_id=lambda k, t: "E-%s-%s" % (k, t), model=BoundModel(gen, n.model), sink=n.sink, historical_eligibility=ELIG_OK, terminal_store=n.term, event_gate=n.gate, worker_id=wid); n.p.declare_schedule(); return n
def effects(r): return (r.calls, r.sink.commits, r.term.commits)

class GenerationBinding(unittest.TestCase):
    def test_a_current_but_different_model_never_runs_and_the_bound_model_does(self):
        r = Rig(); r.p.declare_schedule(); r.p._model = BoundModel("GEN-CURRENT-2", r.model)          # resolver names the EVENT-TIME generation; this model is today's
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION")
        self.assertEqual((effects(r), r.l.coverage("k"), r.gate._decision(G("t1"))), (([], [], []), (0, 4), None))
        r.p._model = BoundModel(GEN, r.model); self.assertEqual(r.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(r.calls, ["t1"])        # positive control
    def test_an_unbound_callable_and_a_resolver_naming_another_generation_refuse_before_the_model(self):
        r = Rig(); r.p.declare_schedule(); r.p._model = lambda s: r.calls.append(1) or ("PUBLISH", {})
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION"); self.assertEqual(r.calls, [])
        r = Rig(); r.p.declare_schedule(); r.p._hist = lambda k, t, e: ("PASS", "PASS", "GEN-OTHER")
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION"); self.assertEqual(effects(r), ([], [], []))
        for bad in (("", ), (7,), (None,)):
            self.assertEqual(code(BoundModel, bad[0], lambda s: 1), "SHADOW_MODEL_BINDING_INVALID")
        self.assertEqual(code(BoundModel, GEN, 5), "SHADOW_MODEL_BINDING_INVALID")
    def test_redelivery_recovers_an_issued_outcome_without_recomputing_even_if_the_current_generation_changed(self):
        a = Rig(verdicts={"t2": ("ABSTAIN", "x")}); a.p.declare_schedule(); self.assertEqual((a.p.trigger("k", "t1"), a.p.trigger("k", "t2")), ("PUBLISHED", "MODEL_ABSTAINED"))
        b = peer(a, "W1", gen="GEN-CURRENT-2"); b.p._hist = lambda k, t, e: ("STALE", "REVOKED", "GEN-CURRENT-2")                 # everything about the present is now wrong or different
        self.assertEqual((b.p.trigger("k", "t1"), b.p.trigger("k", "t2")), ("PUBLISHED", "MODEL_ABSTAINED")); self.assertEqual((b.calls, a.sink.commits, a.term.commits), ([], ["E-k-t1"], ["E-k-t2"]))
    def test_after_redelivery_of_an_undecided_slot_the_different_current_model_cannot_run_and_the_historical_one_can(self):
        a = Rig(); a.p.declare_schedule(); a.p._model = BoundModel(GEN, lambda s: (_ for _ in ()).throw(RuntimeError("boom")))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t1")                                                                # no terminal
        b = peer(a, "W1", gen="GEN-CURRENT-2"); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION"); self.assertEqual((b.calls, a.sink.commits), ([], []))
        c = peer(a, "W1"); self.assertEqual(c.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(c.calls, ["t1"])

class EventGate(unittest.TestCase):
    def test_worker_B_read_absence_then_A_publishes_B_cannot_land_an_opposite_terminal(self):
        a = Rig(); a.p.declare_schedule(); b = peer(a, "W2", fenced={"t1"})                                                         # B would FENCE
        real = b.sink.readback; hit = []
        def rb(eid):
            v = real(eid)
            if not hit: hit.append(1); a.p.trigger("k", "t1")                                                                     # A completes between B's absence read and B's claim
            return v
        b.sink.readback = rb
        self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_NOT_EVIDENCED"); self.assertEqual((b.calls, a.term.commits, a.term.store, b.l.fenced("k")), ([], [], {}, []))
        b.sink.readback = real; self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.sink.commits, a.term.commits, b.calls), (["E-k-t1"], [], []))
    def test_worker_B_read_absence_then_A_fences_B_cannot_publish(self):
        a = Rig(fenced={"t1"}); a.p.declare_schedule(); b = peer(a, "W2"); real = b.term.readback; hit = []
        def rb(eid):
            v = real(eid)
            if not hit: hit.append(1); a.p.trigger("k", "t1")
            return v
        b.term.readback = rb
        self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_NOT_EVIDENCED"); self.assertEqual((b.calls, a.sink.commits, a.sink.store), ([], [], {}))
        b.term.readback = real; self.assertEqual(b.p.trigger("k", "t1"), "LIFECYCLE_FENCED"); self.assertEqual((a.sink.commits, b.calls), ([], []))
    def test_an_undecided_owner_blocks_every_other_worker_fail_closed_and_the_owner_resumes(self):
        a = Rig(); a.p.declare_schedule(); a.p._model = BoundModel(GEN, lambda s: (_ for _ in ()).throw(RuntimeError("boom")))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t1")
        b = peer(a, "W2", fenced={"t1"}); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((effects(b), a.sink.store, a.term.store), (([], [], []), {}, {}))
        a.p._model = BoundModel(GEN, a.model); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.sink.commits, a.term.commits), (["E-k-t1"], []))
    def test_unknown_publication_outcome_prevents_an_opposite_terminal_and_is_resolved_by_the_owner(self):
        a = Rig(); a.sink.fail_after = {"E-k-t1"}; a.p.declare_schedule(); orig = a.sink.readback; n = [0]
        def rb(eid):
            n[0] += 1
            if n[0] >= 2: raise RuntimeError("readback down")
            return orig(eid)
        a.sink.readback = rb; self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN")        # landed, outcome unknown, nothing decided
        b = peer(a, "W2", fenced={"t1"}); self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN")      # sink still unreadable for B too: neither published nor fenced
        a.sink.readback = orig; self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE")            # B sees the landed payload, never fences
        self.assertEqual((b.calls, a.term.commits, a.term.store, b.l.fenced("k"), a.sink.commits), ([], [], {}, [], ["E-k-t1"]))
        self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((a.gate._decision(G("t1")), a.calls, a.sink.commits), ("PUBLISHED", ["t1"], ["E-k-t1"]))
        self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED")
    def test_a_decision_write_failure_after_the_effect_keeps_the_evidence_and_the_retry_adopts_it_without_a_second_effect(self):
        r = Rig(); r.p.declare_schedule(); real = r.gate.decide; r.gate.decide = lambda *x: (_ for _ in ()).throw(RuntimeError("gate down"))
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_UNKNOWN"); self.assertEqual((r.sink.store, r.l.coverage("k")), ({"E-k-t1": {"p": "t1"}}, (0, 4)))
        b = peer(r, "W2", fenced={"t1"}); b.gate.decide = r.gate.decide; self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual(b.term.commits, [])
        r.gate.decide = real; self.assertEqual(r.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((r.calls, r.sink.commits), (["t1"], ["E-k-t1"]))
        r2 = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r2.p.declare_schedule(); real2 = r2.gate.decide; r2.gate.decide = lambda *x: (_ for _ in ()).throw(RuntimeError("gate down"))
        self.assertEqual(code(r2.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_UNKNOWN"); b2 = peer(r2, "W2", verdicts={"t1": ("PUBLISH", {"p": 1})}); self.assertEqual(code(b2.p.trigger, "k", "t1"), "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((b2.calls, r2.sink.commits), ([], []))
        r2.gate.decide = real2; self.assertEqual(r2.p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((r2.calls, r2.term.commits), (["t1"], ["E-k-t1"]))
    def test_a_down_or_malformed_gate_stops_everything_before_any_effect_and_an_absent_gate_or_worker_is_held(self):
        for bad in (lambda e, o: (_ for _ in ()).throw(RuntimeError("down")), lambda e, o: "W1", lambda e, o: ("W1", "NOT_A_DISPOSITION"), lambda e, o: ("", None)):
            r = Rig(); r.p.declare_schedule(); r.gate.claim = bad; self.assertIn(code(r.p.trigger, "k", "t1"), ("SHADOW_EVENT_CLAIM_UNKNOWN", "SHADOW_EVENT_GATE_MALFORMED")); self.assertEqual((effects(r), r.l.coverage("k")), (([], [], []), (0, 4)))
        r = Rig(); r.p.declare_schedule(); r.p._gate = None; self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_EVENT_GATE_HELD"); r.p._gate = r.gate; r.p._wid = None; self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_WORKER_ID_HELD"); self.assertEqual(effects(r), ([], [], []))
        self.assertEqual(code(ShadowPublisher, ShadowLedger(), event_gate=object()), "SHADOW_EVENT_GATE_INTERFACE_INVALID"); self.assertEqual(code(ShadowPublisher, ShadowLedger(), worker_id=""), "SHADOW_WORKER_ID_INVALID")
    def test_a_decision_without_readable_evidence_or_against_the_evidence_is_refused_and_never_recomputed(self):
        a = Rig(); a.p.declare_schedule(); a.gate.claim(G("t1"), "W1"); a.gate.decide(G("t1"), "W1", "PUBLISHED")              # decided PUBLISHED but the sink holds nothing
        self.assertEqual(code(a.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_NOT_EVIDENCED"); self.assertEqual((effects(a), a.l.coverage("k")), (([], [], []), (0, 4)))
        b = Rig(); b.p.declare_schedule(); b.gate.claim(G("t1"), "W1"); b.gate.decide(G("t1"), "W1", "LIFECYCLE_FENCED"); b.sink.store["E-k-t1"] = {"p": 1}
        self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_TERMINAL_CONFLICT"); self.assertEqual((b.calls, b.sink.commits, b.l.coverage("k")), ([], [], (0, 4)))
        c = Rig(); c.p.declare_schedule(); c.gate.claim(G("t1"), "W1"); c.gate.decide(G("t1"), "W1", "MODEL_ABSTAINED"); c.term.store["E-k-t1"] = ("LIFECYCLE_FENCED", "")
        self.assertEqual(code(c.p.trigger, "k", "t1"), "SHADOW_TERMINAL_CONFLICT"); self.assertEqual((c.calls, c.sink.commits), ([], []))
    def test_a_generation_dependent_event_id_cannot_open_a_second_decision_for_the_same_logical_event(self):
        a = Rig(verdicts={"t1": ("ABSTAIN", "x")}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t1"), "MODEL_ABSTAINED")      # record id derived under generation 1
        b = peer(a, "W2"); b.p._eid = lambda k, t: "E-GEN2-%s-%s" % (k, t)                                                         # same slot, record id now differs (s28.D carries GENERATION_ID)
        self.assertEqual(code(b.p.trigger, "k", "t1"), "SHADOW_EVENT_DECISION_NOT_EVIDENCED"); self.assertEqual((b.calls, a.sink.commits, a.sink.store), ([], [], {}))
    def test_the_real_gate_is_create_if_absent_owner_only_and_never_replaces_a_decision(self):
        g = ObjectStoreEventGate(InMemoryObjectStore()); self.assertEqual(g.claim("e", "A"), ("A", None)); self.assertEqual(g.claim("e", "B"), ("A", None)); self.assertEqual(g.claim("e", "A"), ("A", None))
        self.assertEqual(code(g.decide, "e", "B", "LIFECYCLE_FENCED"), "SHADOW_GATE_NOT_OWNER"); self.assertEqual(code(g.decide, "nope", "A", "PUBLISHED"), "SHADOW_GATE_NOT_OWNER"); self.assertEqual(code(g.decide, "e", "A", "BOGUS"), "SHADOW_GATE_DISPOSITION_INVALID")
        self.assertEqual(g.decide("e", "A", "PUBLISHED"), "PUBLISHED"); self.assertEqual(g.decide("e", "A", "MODEL_ABSTAINED"), "PUBLISHED"); self.assertEqual(g.claim("e", "B"), ("A", "PUBLISHED"))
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
if __name__ == "__main__": unittest.main()
