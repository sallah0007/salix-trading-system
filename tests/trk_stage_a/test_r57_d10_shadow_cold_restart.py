"""R57 D10/B23/TR-14 CHARACTERIZATION: FRESH `ShadowLedger`/`ShadowPublisher` OBJECTS over RETAINED TEST STATE. This is NOT a process cold restart and NOT durable-provider or recovery qualification: `cold()` assigns `n.sink = old.sink`, and the imported `Sink` (test_r50_shadow_publication) is an in-memory dict. The ledger is in-memory by design; no reviewed source defines a durable ledger layout, scheduler, PREDICTION_EVENT_ID derivation or fence source, so every slot here is a SYNTHETIC supplied fixture.
A passing characterization test is NOT acceptance of the behaviour. See docs/closeout/TRK-STAGE-A-R57-SOURCE-VERIFICATION.md: the abstention-then-publication result below conflicts with the one-immutable-terminal-per-logical-event duty (ML V1.16 s18 and s32.C) and is recorded as a counterexample, not a requirement."""
import unittest
from stage_a.ml.shadow_ledger import ShadowLedger
from stage_a.ml.shadow_publication import ShadowPublisher
from .test_r50_shadow_publication import Rig, Sink, SCHED

def cold(old, fenced=(), verdicts=None):
    """A brand-new ledger + publisher over the SAME durable sink (a process restart); the model/fence are fresh supplied objects."""
    n = Rig(fenced=fenced, verdicts=verdicts); n.sink = old.sink
    n.p = ShadowPublisher(n.l, schedule=SCHED, fence=lambda k, t: t in n.fenced, event_id=lambda k, t: "E-%s-%s" % (k, t), model=n.model, sink=n.sink); n.p.declare_schedule(); return n

class ColdRestart(unittest.TestCase):
    def test_published_events_are_recovered_from_the_sink_with_no_model_or_second_commit(self):
        a = Rig(); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED")
        b = cold(a); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((b.calls, a.sink.commits), ([], ["E-k-t1"])); self.assertEqual(b.l.coverage("k"), (1, 4))
    def test_a_fence_is_re_derived_from_the_supplied_fence_source_with_no_model_or_sink_effect(self):
        a = Rig(fenced={"t2"}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t2"), "LIFECYCLE_FENCED")
        b = cold(a, fenced={"t2"}); self.assertEqual(b.p.trigger("k", "t2"), "LIFECYCLE_FENCED"); self.assertEqual((b.calls, a.sink.commits), ([], []))
    def test_a_fence_that_is_unreadable_after_restart_is_held_not_treated_as_not_fenced(self):
        a = Rig(fenced={"t2"}); a.p.declare_schedule(); a.p.trigger("k", "t2")
        b = cold(a); b.p._fence = lambda k, t: (_ for _ in ()).throw(RuntimeError("fence source down"))
        with self.assertRaises(RuntimeError): b.p.trigger("k", "t2")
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
    def test_COUNTEREXAMPLE_a_model_abstention_is_ledger_only_so_fresh_objects_re_ask_the_supplied_model_and_may_publish(self):
        # COUNTEREXAMPLE, NOT A REQUIREMENT: the abstention terminal lives only in the in-memory ledger, so fresh objects re-consult the supplied model and a changed verdict publishes. ML V1.16 s32.C requires every attempt to reconcile to ONE final terminal disposition and s18 makes shadow records immutable;
        # restart-stability therefore needs an ML-function-owned durable ledger (layout undefined in the reviewed sources) and s31.B historical-generation resolution. Nothing here implements or accepts that.
        a = Rig(verdicts={"t4": ("ABSTAIN", "low confidence")}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")
        b = cold(a, verdicts={"t4": ("PUBLISH", {"p": "t4"})}); self.assertEqual(b.p.trigger("k", "t4"), "PUBLISHED"); self.assertEqual(b.calls, ["t4"])
    def test_a_slot_not_in_the_supplied_schedule_stays_held_after_restart(self):
        a = Rig(); a.p.declare_schedule(); b = Rig(sched=[]); b.sink = a.sink
        from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as c: b.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")
if __name__ == "__main__": unittest.main()
