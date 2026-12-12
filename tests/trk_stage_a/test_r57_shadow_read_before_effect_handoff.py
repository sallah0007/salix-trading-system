"""R57 (Manager exact-head witness): the READ-BEFORE-EFFECT handoff. A writer is parked just before its durable effect (sink commit for PUBLISHED, terminal-store commit for MODEL_ABSTAINED / LIFECYCLE_FENCED); a second caller over the already-bound key reads NO evidence and is parked; the writer
commits, decides and records; the second caller resumes holding the EARLIER empty observation, finds the shared decision visible, and must perform bounded READ-ONLY re-evidence (strict recovery checks, current original key) instead of refusing SHADOW_EVENT_DECISION_NOT_EVIDENCED.
SYNTHETIC parked-thread witnesses over in-memory thread-UNSAFE doubles (constrained by the schedule); not provider concurrency, not restart qualification."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.ml.shadow_ledger import ShadowLedger
from stage_a.ml.shadow_publication import ShadowPublisher, _gid
from .test_r50_shadow_publication import Rig, BM, SCHED, ELIG_OK, GEN
from .test_r57_shadow_stale_provisional_recovery import second_publisher
from .test_r57_shadow_concurrent_boundary import T
from .test_r57_shadow_published_recovery_concurrency import attempt

PAY = {"p": "t4"}
CASES = {"PUBLISHED": dict(verdict=("PUBLISH", PAY), fenced=False, effect="sink", expected_detail=""),
         "MODEL_ABSTAINED": dict(verdict=("ABSTAIN", "low"), fenced=False, effect="term", expected_detail="low"),
         "LIFECYCLE_FENCED": dict(verdict=("PUBLISH", PAY), fenced=True, effect="term", expected_detail="")}


class Handoff:
    def __init__(self, outcome, fresh, eid_fn=None, rec_eid_fn=None):
        c = self.c = CASES[outcome]; self.outcome = outcome
        self.a = a = Rig(fenced={"t4"} if c["fenced"] else (), verdicts={"t4": c["verdict"]}, eid=eid_fn); a.p.declare_schedule()
        self.at_effect = threading.Event(); self.w_go = threading.Event(); self.empty_read = threading.Event(); self.r_go = threading.Event()
        eff_obj = a.sink if c["effect"] == "sink" else a.term; real_commit = eff_obj.commit
        def commit(*args):
            if threading.current_thread().name == "w1": self.at_effect.set(); self.w_go.wait(T)
            return real_commit(*args)
        eff_obj.commit = commit
        read_obj = a.sink if c["effect"] == "sink" else a.term; real_rb = read_obj.readback; self.parked = []
        def rb(eid):
            got = real_rb(eid)
            if threading.current_thread().name == "rec" and got is None and not self.parked: self.parked.append(eid); self.empty_read.set(); self.r_go.wait(T)
            return got
        read_obj.readback = rb
        self.ledger = ShadowLedger() if fresh else a.l
        if rec_eid_fn is None: self.rp, self.rcalls = second_publisher(a, {"t4": ("PUBLISH", {"p": "MUST-NOT-RUN"})}, ledger=self.ledger)
        else:
            calls = self.rcalls = []; self.rp = ShadowPublisher(self.ledger, schedule=SCHED, fence=lambda k, t: t in a.fenced, event_id=rec_eid_fn, model_resolver=BM(GEN, lambda s: calls.append(s[1]) or ("PUBLISH", {"p": "MUST-NOT-RUN"})), sink=a.sink, historical_eligibility=ELIG_OK, terminal_store=a.term, event_gate=a.gate, worker_id="W2")
        if fresh: self.rp.declare_schedule()
        self.box = {}
    def run(self, between=None):
        w = threading.Thread(target=lambda: self.box.__setitem__("w1", attempt(self.a.p.trigger, "k", "t4")), name="w1", daemon=True); w.start(); assert self.at_effect.wait(T)      # writer: bound, claimed, model ran, parked BEFORE its durable effect
        r = threading.Thread(target=lambda: self.box.__setitem__("rec", attempt(self.rp.trigger, "k", "t4")), name="rec", daemon=True); r.start(); assert self.empty_read.wait(T)     # second caller: evidence read returned None, parked with that observation
        self.w_go.set(); w.join(T)                                                                                                                                                 # writer commits, decides, records
        if between: between(self)
        self.r_go.set(); r.join(T); return self


class ReadBeforeEffect(unittest.TestCase):
    def test_second_caller_re_evidences_and_agrees_for_every_outcome_on_the_same_and_a_fresh_ledger(self):
        for outcome in CASES:
            for fresh in (False, True):
                with self.subTest(outcome=outcome, fresh=fresh):
                    h = Handoff(outcome, fresh).run(); a = h.a; row = ("E-k-t4", outcome, h.c["expected_detail"])
                    self.assertEqual((h.box["w1"], h.box["rec"]), (outcome, outcome))                                                 # old code: Refusal SHADOW_EVENT_DECISION_NOT_EVIDENCED (agreed only on a later retry)
                    self.assertEqual((a.sink.commits, a.term.commits), (["E-k-t4"], []) if outcome == "PUBLISHED" else ([], ["E-k-t4"]))   # exactly ONE durable effect
                    self.assertEqual((h.rcalls, a.calls), ([], [] if outcome == "LIFECYCLE_FENCED" else ["t4"]))                       # no recovery model call
                    for led in {id(a.l): a.l, id(h.ledger): h.ledger}.values():
                        self.assertEqual(led.slot_state("k", "t4"), ("TERMINAL", row)); self.assertEqual(led.counters("k")[outcome], 1)
                    self.assertEqual(a.gate.read(_gid("k", "t4")).get("decision"), outcome)
                    for p in (a.p, h.rp): self.assertEqual(p.trigger("k", "t4"), outcome)                                              # a later retry agrees and adds nothing
                    self.assertEqual((len(a.sink.commits), len(a.term.commits)), (1, 0) if outcome == "PUBLISHED" else (0, 1))

    def test_absent_throughout_is_still_not_evidenced_and_never_recomputed(self):
        for outcome in ("PUBLISHED", "MODEL_ABSTAINED"):
            with self.subTest(outcome=outcome):
                def erase(h): h.a.sink.store.clear(); h.a.term.store.clear()                                                         # the decision stands, but NO evidence is readable on re-read
                h = Handoff(outcome, True).run(erase)
                self.assertIsInstance(h.box["rec"], Refusal); self.assertEqual(h.box["rec"].code, "SHADOW_EVENT_DECISION_NOT_EVIDENCED")
                self.assertEqual((h.rcalls, h.ledger.slot_state("k", "t4")), ([], ("PENDING", None)))                                  # not trusted on the decision string alone: nothing recorded, nothing recomputed

    def test_conflicting_malformed_or_unreadable_evidence_on_re_read_fails_closed(self):
        def other_slot(h): h.a.gate.record_slot = lambda e: "k#other"
        cases = (("PUBLISHED", lambda h: h.a.term.store.__setitem__("E-k-t4", ("MODEL_ABSTAINED", "x")), "SHADOW_TERMINAL_CONFLICT"),                       # a different disposition is durable
                 ("MODEL_ABSTAINED", lambda h: h.a.sink.store.__setitem__("E-k-t4", PAY), "SHADOW_TERMINAL_CONFLICT"),                                     # a PUBLISHED record exists beside the abstention
                 ("PUBLISHED", other_slot, "SHADOW_EVENT_ID_CONFLICT"),
                 ("MODEL_ABSTAINED", lambda h: h.a.term.store.__setitem__("E-k-t4", ("MODEL_ABSTAINED", 7)), "SHADOW_TERMINAL_STORE_MALFORMED"),
                 ("PUBLISHED", lambda h: setattr(h.a.sink, "unreadable", True), "SHADOW_PUBLICATION_OUTCOME_UNKNOWN"),
                 ("MODEL_ABSTAINED", lambda h: h.a.term.store.__setitem__("E-k-t4", ("MODEL_ABSTAINED", "different detail")), "SHADOW_TERMINAL_IMMUTABLE"))           # same ledger: the writer's local row differs from the durable detail
        for outcome, tamper, code in cases:
            for fresh in (False, True):
                if code == "SHADOW_TERMINAL_IMMUTABLE" and fresh: continue
                with self.subTest(outcome=outcome, code=code, fresh=fresh):
                    if code == "SHADOW_TERMINAL_CONFLICT" and not fresh: code = "SHADOW_TERMINAL_IMMUTABLE"                              # same ledger: the writer's local row is compared FIRST and already differs from the tampered durable disposition (still a fail-closed refusal)
                    h = Handoff(outcome, fresh).run(tamper); r = h.box["rec"]
                    self.assertIsInstance(r, Refusal); self.assertEqual(r.code, code); self.assertEqual(h.rcalls, [])
                    self.assertEqual(len(h.a.sink.commits) + len(h.a.term.commits), 1)                                                  # the refused re-evidence wrote nothing

    def test_a_record_identity_advanced_by_a_clean_handoff_uses_the_newly_read_original_key_not_the_stale_derived_one(self):
        a = Rig(verdicts={"t4": RuntimeError("clean pre-effect failure")}, eid=lambda k, t: "E2-%s-%s" % (k, t)); a.p.declare_schedule()
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")                                                                  # a clean pre-effect exit: the claim is RELEASED undecided
        a.v["t4"] = ("PUBLISH", PAY); parked = []; empty = threading.Event(); go = threading.Event(); real_rb = a.sink.readback; rcalls = []
        def rb(eid):
            got = real_rb(eid)
            if threading.current_thread().name == "rec" and got is None and not parked: parked.append(eid); empty.set(); go.wait(T)
            return got
        a.sink.readback = rb
        rp = ShadowPublisher(a.l, schedule=SCHED, fence=lambda k, t: False, event_id=lambda k, t: "E1-%s-%s" % (k, t), model_resolver=BM(GEN, lambda s: rcalls.append(s[1]) or ("PUBLISH", {"p": "NO"})), sink=a.sink, historical_eligibility=ELIG_OK, terminal_store=a.term, event_gate=a.gate, worker_id="W2")
        box = {}; r = threading.Thread(target=lambda: box.__setitem__("rec", attempt(rp.trigger, "k", "t4")), name="rec", daemon=True); r.start(); self.assertTrue(empty.wait(T))   # the second caller sees the RELEASED slot as unbound: stale DERIVED key E1, no evidence
        self.assertEqual(a.p.trigger("k", "t4"), "PUBLISHED")                                                                         # meanwhile a clean takeover publishes under ITS key E2 (record identity advanced)
        go.set(); r.join(T)
        self.assertEqual(parked, ["E1-k-t4"]); self.assertEqual(box["rec"], "PUBLISHED")
        self.assertEqual((a.sink.commits, rcalls, a.l.slot_state("k", "t4")), (["E2-k-t4"], [], ("TERMINAL", ("E2-k-t4", "PUBLISHED", ""))))   # adopted under the newly read original key; the stale one is never written or recorded


class LedgerBookkeeping(unittest.TestCase):
    @staticmethod
    def coherent(l):
        marks = {(k, v) for k, v in l._provisional.items()}; idx = {(s[:2], e) for e, s in l._ids.items() if s[2] == "PROVISIONAL"}
        return marks == {(s, e) for s, e in idx} and set(l._prov_attempt) == set(l._provisional)

    def test_finalising_over_a_marker_with_a_different_event_id_keeps_the_local_index_coherent_and_the_old_id_bound(self):
        l = ShadowLedger(); l.expect("k", "t1"); l.expect("k", "t2"); l.provisional_abstain("k", "t1", "P", "A1"); self.assertTrue(self.coherent(l))
        self.assertEqual(l.record("k", "t1", "F", "LIFECYCLE_FENCED", "", "A1"), "RECORDED")                                         # a fence may carry another event id than the marker
        self.assertEqual((l._provisional, l._prov_attempt, l._ids["P"], l._ids["F"]), ({}, {}, ("k", "t1", "SUPERSEDED"), ("k", "t1", "LIFECYCLE_FENCED")))   # old code left ("k","t1","PROVISIONAL") with NO marker
        self.assertTrue(self.coherent(l))
        with self.assertRaises(Refusal) as e: l.provisional_abstain("k", "t2", "P", "A2")
        self.assertEqual(e.exception.code, "SHADOW_EVENT_ID_CONFLICT")                                                                # R47: an id once offered for a slot stays bound to it
        self.assertEqual(l.coverage("k"), (0, 2)); self.assertEqual(l.counters("k")["LIFECYCLE_FENCED"], 1)

    def test_finalising_with_the_same_event_id_leaves_one_terminal_entry(self):
        l = ShadowLedger(); l.expect("k", "t1"); l.provisional_abstain("k", "t1", "P", "A1"); l.record("k", "t1", "P", "MODEL_ABSTAINED", "low", "A1")
        self.assertEqual((l._ids, l._provisional, l._prov_attempt), ({"P": ("k", "t1", "MODEL_ABSTAINED")}, {}, {})); self.assertTrue(self.coherent(l))

    def test_every_public_ledger_operation_is_inside_the_critical_section_and_the_ledger_never_touches_the_shared_gate(self):
        import inspect, stage_a.ml.shadow_ledger as m
        for n, f in inspect.getmembers(ShadowLedger, inspect.isfunction):
            if not n.startswith("_"): self.assertTrue(hasattr(f, "__wrapped__"), n)                                                  # a decorator mix-up (one occurred during development) would silently unlock a method
        self.assertNotIn("shadow_event_gate", inspect.getsource(m)); self.assertFalse(hasattr(ShadowLedger(), "_gate"))                          # durable reverse bindings live in the shared gate; the ledger holds only local state
