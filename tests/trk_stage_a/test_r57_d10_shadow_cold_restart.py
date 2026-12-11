"""R57 D10/B23/TR-14: COLD RESTART of the generic ShadowPublisher over the supplied slots. The ledger is in-memory by design (no source defines a durable ledger layout); the sink is the durable witness. SYNTHETIC schedule/event-id/fence/model/sink: no governed scheduler, event identity, fence source or provider is defined or implied.
Pins what a restart can and cannot recover so a reader never treats an absent terminal as 'never decided'."""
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
    def test_KNOWN_BOUNDARY_a_model_abstention_is_ledger_only_so_a_restart_re_asks_the_supplied_model(self):
        # The abstention terminal lives only in the in-memory ledger. A durable ledger layout is NOT defined by any reviewed source, so the restart re-consults the supplied model. This test records the boundary
        # (it is NOT a requirement): an ML-function-owned durable ledger or a deterministic model contract is needed before an abstention can be called restart-stable.
        a = Rig(verdicts={"t4": ("ABSTAIN", "low confidence")}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")
        b = cold(a, verdicts={"t4": ("PUBLISH", {"p": "t4"})}); self.assertEqual(b.p.trigger("k", "t4"), "PUBLISHED"); self.assertEqual(b.calls, ["t4"])
    def test_a_slot_not_in_the_supplied_schedule_stays_held_after_restart(self):
        a = Rig(); a.p.declare_schedule(); b = Rig(sched=[]); b.sink = a.sink
        from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as c: b.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")
if __name__ == "__main__": unittest.main()
