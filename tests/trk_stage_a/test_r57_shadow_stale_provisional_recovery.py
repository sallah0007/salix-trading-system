"""R57 follow-up (Manager finding 2): a stale LOCAL provisional-abstention marker after a clean pre-effect exit. SYNTHETIC doubles over retained in-memory test state; NOT a durable provider, NOT a process restart, no schedule/event-id/fence binding is assumed.
Scenario: the model ABSTAINs (provisional marker written to the ORIGINAL ledger only), then the second fence read raises BEFORE any terminal or sink write. The publisher exits cleanly (claim released, nothing durable). Before the fix the
original process's NEXT attempt (a PUBLISH verdict) was refused SHADOW_PUBLISHED_AFTER_PROVISIONAL_ABSTENTION_NOT_DEFINED by the stale marker, while a FRESH ledger over the same durable gate/stores accepted it: three views disagreed.
The source (ML shadow-live evidence contract p325-p329, cited by role) makes a provisional abstention non-terminal and says retries do not count; it never defines PUBLISHED after a provisional abstention for one live decision, and nothing durable here records one."""
import unittest
from stage_a.errors import Refusal
from .test_r50_shadow_publication import Rig
from .test_r57_d10_shadow_cold_restart import cold


def flaky_fence(rig, fail_on_call):
    n = [0]
    def fence(k, t):
        n[0] += 1
        if n[0] == fail_on_call: raise RuntimeError("fence source down")
        return t in rig.fenced
    rig.p._fence = fence; return n


class StaleProvisional(unittest.TestCase):
    def setUp(self):
        self.a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); self.a.p.declare_schedule(); flaky_fence(self.a, 2)       # call 1: pre-model probe, call 2: the re-probe after the provisional abstention
        with self.assertRaises(RuntimeError): self.a.p.trigger("k", "t4")
        self.assertEqual((self.a.sink.commits, self.a.term.commits, self.a.l.coverage("k")), ([], [], (0, 4)))        # nothing durable, no terminal
        self.a.v["t4"] = ("PUBLISH", {"p": "t4"})                                                                      # the next model run decides PUBLISH

    def test_same_process_next_attempt_agrees_with_a_fresh_worker_and_a_cold_restart(self):
        b = cold(self.a, verdicts={"t4": ("PUBLISH", {"p": "t4"})}); self.assertEqual(b.p.trigger("k", "t4"), "PUBLISHED")       # fresh ledger over the same durable gate/stores (the reference behaviour)
        a2 = Rig(verdicts={"t4": ("PUBLISH", {"p": "t4"})}); a2.p.declare_schedule(); self.assertEqual(a2.p.trigger("k", "t4"), "PUBLISHED")
        c = Rig(verdicts={"t4": ("ABSTAIN", "low")}); c.p.declare_schedule(); flaky_fence(c, 2)
        with self.assertRaises(RuntimeError): c.p.trigger("k", "t4")
        c.v["t4"] = ("PUBLISH", {"p": "t4"}); self.assertEqual(c.p.trigger("k", "t4"), "PUBLISHED")                    # old code: SHADOW_PUBLISHED_AFTER_PROVISIONAL_ABSTENTION_NOT_DEFINED
        self.assertEqual((c.sink.commits, c.l.coverage("k")), (["E-k-t4"], (1, 4)))

    def test_a_genuine_fence_on_the_next_attempt_still_wins_and_the_original_key_is_reused(self):
        self.a.fenced.add("t4"); flaky_fence(self.a, 99); self.assertEqual(self.a.p.trigger("k", "t4"), "LIFECYCLE_FENCED")
        self.assertEqual((self.a.sink.commits, self.a.term.commits[-1] if self.a.term.commits else None), ([], "E-k-t4"))

    def test_an_abstain_on_the_next_attempt_still_finalises_once_and_a_published_after_provisional_in_ONE_attempt_stays_refused(self):
        self.a.v["t4"] = ("ABSTAIN", "low"); flaky_fence(self.a, 99); self.assertEqual(self.a.p.trigger("k", "t4"), "MODEL_ABSTAINED"); self.assertEqual(self.a.l.coverage("k"), (0, 4))
        self.a.l.provisional_abstain("k", "t3", "E-k-t3")
        with self.assertRaises(Refusal) as c: self.a.l.check_record("k", "t3", "E-k-t3", "PUBLISHED")
        self.assertEqual(c.exception.code, "SHADOW_PUBLISHED_AFTER_PROVISIONAL_ABSTENTION_NOT_DEFINED")                # the ledger rule itself is unchanged

    def test_a_release_that_fails_keeps_the_marker_and_the_claim_held_fail_closed(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); a.p.declare_schedule(); flaky_fence(a, 2); a.gate.release = lambda gid, tok: (_ for _ in ()).throw(RuntimeError("gate down"))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")
        a.v["t4"] = ("PUBLISH", {"p": "t4"}); flaky_fence(a, 99)
        with self.assertRaises(Refusal) as c: a.p.trigger("k", "t4")
        self.assertEqual(c.exception.code, "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual(a.sink.commits, [])         # the held claim, not the marker, is what blocks: nothing is guessed

    def test_a_terminal_commit_attempt_never_clears_the_marker_or_releases(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); a.p.declare_schedule(); a.term.commit = lambda e, o, d: (_ for _ in ()).throw(RuntimeError("store down")); a.term.readback = lambda e: None
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")
        self.assertIn(("k", "t4"), a.l._provisional)                                                                    # an attempted terminal effect keeps the provisional marker (absence is not finality)


if __name__ == "__main__": unittest.main()
