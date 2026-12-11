"""R57 D10/B23/TR-14 CHARACTERIZATION: FRESH `ShadowLedger`/`ShadowPublisher` OBJECTS over RETAINED TEST STATE. This is NOT a process cold restart and NOT durable-provider or recovery qualification: `cold()` assigns `n.sink = old.sink`, and the imported `Sink` (test_r50_shadow_publication) is an in-memory dict. The ledger is in-memory by design; no reviewed source defines a durable ledger layout, scheduler, PREDICTION_EVENT_ID derivation or fence source, so every slot here is a SYNTHETIC supplied fixture.
A passing test is NOT acceptance. Generic ports now fail closed on missing historical eligibility (ML V1.16 s31.B/s32.A) and persist non-PUBLISHED terminals (s18/s32.C) through SUPPLIED synthetic doubles; the governed resolver, durable store/layout, scheduler and PREDICTION_EVENT_ID derivation are still NOT supplied. See docs/closeout/TRK-STAGE-A-R57-SOURCE-VERIFICATION.md."""
import unittest
from stage_a.ml.shadow_ledger import ShadowLedger
from stage_a.ml.shadow_publication import ShadowPublisher
from stage_a.errors import Refusal
from .test_r50_shadow_publication import Rig, Sink, SCHED, ELIG_OK, TermStore

def cold(old, fenced=(), verdicts=None):
    """A brand-new ledger + publisher over the SAME durable sink (a process restart); the model/fence are fresh supplied objects."""
    n = Rig(fenced=fenced, verdicts=verdicts); n.sink = old.sink; n.term = old.term
    n.p = ShadowPublisher(n.l, schedule=SCHED, fence=lambda k, t: t in n.fenced, event_id=lambda k, t: "E-%s-%s" % (k, t), model=n.model, sink=n.sink, historical_eligibility=ELIG_OK, terminal_store=n.term); n.p.declare_schedule(); return n

class ColdRestart(unittest.TestCase):
    def test_published_events_are_recovered_from_the_sink_with_no_model_or_second_commit(self):
        a = Rig(); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED")
        b = cold(a); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((b.calls, a.sink.commits), ([], ["E-k-t1"])); self.assertEqual(b.l.coverage("k"), (1, 4))
    def test_a_fence_is_re_derived_from_the_supplied_fence_source_with_no_model_or_sink_effect(self):
        a = Rig(fenced={"t2"}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t2"), "LIFECYCLE_FENCED")
        b = cold(a, fenced={"t2"}); self.assertEqual(b.p.trigger("k", "t2"), "LIFECYCLE_FENCED"); self.assertEqual((b.calls, a.sink.commits), ([], []))
    def test_a_stored_fence_terminal_wins_after_restart_and_an_unreadable_fence_source_holds_a_fresh_slot(self):
        a = Rig(fenced={"t2"}); a.p.declare_schedule(); a.p.trigger("k", "t2")
        b = cold(a); b.p._fence = lambda k, t: (_ for _ in ()).throw(RuntimeError("fence source down"))
        self.assertEqual(b.p.trigger("k", "t2"), "LIFECYCLE_FENCED"); self.assertEqual((b.calls, a.sink.commits), ([], []))      # the stored terminal is read first; the fence source is not re-consulted
        with self.assertRaises(RuntimeError): b.p.trigger("k", "t3")                                                           # a slot with no terminal: an unreadable fence is never "not fenced"
        self.assertEqual((b.calls, a.sink.commits), ([], []))
    def test_unknown_commit_across_a_restart_resolves_from_readback_to_one_published_event(self):
        a = Rig(); a.sink.fail_after = {"E-k-t3"}; a.p.declare_schedule(); real = a.sink.commit
        def commit_then_go_dark(eid, payload):
            try: real(eid, payload)
            finally: a.sink.unreadable = True      # the write landed, the outcome is unknown and the sink cannot be read back
        a.sink.commit = commit_then_go_dark
        from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as c: a.p.trigger("k", "t3")
        self.assertEqual(c.exception.code, "SHADOW_PUBLICATION_OUTCOME_UNKNOWN"); self.assertEqual(a.l.coverage("k"), (0, 4))      # neither published nor never-published
        a.sink.unreadable = False; b = cold(a); self.assertEqual(b.p.trigger("k", "t3"), "PUBLISHED"); self.assertEqual((b.calls, a.sink.commits), ([], ["E-k-t3"]))
    def test_a_model_abstention_survives_fresh_objects_when_a_terminal_store_is_supplied_and_the_model_is_not_re_asked(self):
        # ML V1.16 s18/s32.C: ONE immutable terminal per logical event. The earlier characterization (abstention -> publication on fresh objects) was a COUNTEREXAMPLE; the generic publisher now commits the terminal to a SUPPLIED idempotent store first.
        # SYNTHETIC in-memory store over retained test state: not a durable provider, not recovery qualification; the governed durable store/layout is still not supplied.
        a = Rig(verdicts={"t4": ("ABSTAIN", "low confidence")}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")
        b = cold(a, verdicts={"t4": ("PUBLISH", {"p": "t4"})}); self.assertEqual(b.p.trigger("k", "t4"), "MODEL_ABSTAINED"); self.assertEqual((b.calls, a.sink.commits, b.l.coverage("k")), ([], [], (0, 4)))
    def test_without_a_terminal_store_an_abstention_or_fence_is_refused_not_recorded_in_memory_only(self):
        for kw in ({"verdicts": {"t1": ("ABSTAIN", "x")}}, {"fenced": {"t1"}}):
            r = Rig(**kw); r.p._term = None; r.p.declare_schedule()
            with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
            self.assertEqual(c.exception.code, "SHADOW_TERMINAL_STORE_HELD"); self.assertEqual((r.l.coverage("k"), r.l.fenced("k")), ((0, 4), []))
    def test_historical_eligibility_must_be_proven_before_the_model_is_called_and_a_miss_records_no_terminal(self):
        class S(str): pass
        bad = {"absent": None, "fresh only": ("PASS", "FAIL"), "slice only": ("FAIL", "PASS"), "short": ("PASS",), "bare str": "PASS", "list": ["PASS", "PASS"], "subclass": (S("PASS"), "PASS"), "unknown": ("PASS", "UNKNOWN")}
        for n, v in bad.items():
            r = Rig(); r.p.declare_schedule(); r.p._hist = (lambda k, t, e, v=v: v)
            with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
            self.assertEqual(c.exception.code, "SHADOW_HISTORICAL_ELIGIBILITY_NOT_AUTHORITATIVE_HELD", n); self.assertEqual((r.calls, r.sink.commits, r.term.commits, r.l.coverage("k")), ([], [], [], (0, 4)), n)
        r = Rig(); r.p.declare_schedule(); r.p._hist = lambda k, t, e: (_ for _ in ()).throw(RuntimeError("ledger down"))
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_HISTORICAL_ELIGIBILITY_NOT_AUTHORITATIVE_HELD"); self.assertEqual(r.calls, [])
        r = Rig(); r.p.declare_schedule(); r.p._hist = None
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_HISTORICAL_ELIGIBILITY_HELD"); self.assertEqual(r.calls, [])
    def test_a_stored_terminal_and_a_published_event_for_the_same_id_is_a_two_terminal_conflict(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "x")}); a.p.declare_schedule(); a.p.trigger("k", "t4"); a.sink.store["E-k-t4"] = {"p": "t4"}; b = cold(a)
        with self.assertRaises(Refusal) as c: b.p.trigger("k", "t4")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_CONFLICT"); self.assertEqual(b.l.coverage("k"), (0, 4))
    def test_an_unreadable_or_malformed_terminal_store_is_unknown_not_no_terminal(self):
        a = Rig(); a.p.declare_schedule(); a.term.readback = lambda e: (_ for _ in ()).throw(RuntimeError("down"))
        with self.assertRaises(Refusal) as c: a.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_OUTCOME_UNKNOWN"); self.assertEqual((a.calls, a.sink.commits), ([], []))
        a.term.readback = lambda e: ("PUBLISHED", "x")
        with self.assertRaises(Refusal) as c: a.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_STORE_MALFORMED")
    def test_a_slot_not_in_the_supplied_schedule_stays_held_after_restart(self):
        a = Rig(); a.p.declare_schedule(); b = Rig(sched=[]); b.sink = a.sink
        from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as c: b.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")
if __name__ == "__main__": unittest.main()
