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


# ---- R57 handoff boundary: the shared release is observable BEFORE the old attempt's local cleanup runs -----------------------------------------------------------------------------------------------------
from stage_a.ml.shadow_publication import ShadowPublisher
from stage_a.ml.shadow_ledger import ShadowLedger
from .test_r50_shadow_publication import BM, SCHED, ELIG_OK, GEN


def second_publisher(a, verdicts, wid="W2", ledger=None):
    """A NEW caller over the SAME gate/sink/terminal store and (by default) the SAME ledger object: models another worker/attempt that finds the slot released."""
    calls = []
    def model(slot): calls.append(slot[1]); return verdicts[slot[1]]
    p = ShadowPublisher(ledger or a.l, schedule=SCHED, fence=lambda k, t: t in a.fenced, event_id=lambda k, t: "E-%s-%s" % (k, t), model_resolver=BM(GEN, model), sink=a.sink, historical_eligibility=ELIG_OK, terminal_store=a.term, event_gate=a.gate, worker_id=wid)
    return p, calls


def park_after_release(a, hook):
    """Wrap the shared gate's release: the REAL release takes effect, then `hook()` runs (the old worker is 'parked' before it returns to its local cleanup)."""
    real = a.gate.release; fired = []
    def rel(gid, tok):
        real(gid, tok)
        if not fired: fired.append(1); hook()
    a.gate.release = rel


class HandoffBoundary(unittest.TestCase):
    def rig(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); a.p.declare_schedule(); flaky_fence(a, 2); return a

    def test_a_new_caller_on_the_same_ledger_publishes_once_between_the_release_and_the_old_cleanup(self):
        a = self.rig(); out = {}
        def new_caller():
            p, calls = second_publisher(a, {"t4": ("PUBLISH", {"p": "t4"})}); out["r"] = p.trigger("k", "t4"); out["calls"] = calls
        park_after_release(a, new_caller)
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")                                                    # the old worker resumes and re-raises its own failure
        self.assertEqual((out["r"], a.sink.commits, a.l.coverage("k")), ("PUBLISHED", ["E-k-t4"], (1, 4)))                # old code: SHADOW_PUBLISHED_AFTER_PROVISIONAL_ABSTENTION_NOT_DEFINED on the stale marker
        self.assertEqual(a.l.counters("k")["PUBLISHED"], 1)                                                               # the old cleanup neither double-counted nor removed the terminal

    def test_the_same_scenario_over_a_fresh_ledger_agrees(self):
        a = self.rig(); out = {}
        def new_caller():
            p, calls = second_publisher(a, {"t4": ("PUBLISH", {"p": "t4"})}, ledger=ShadowLedger()); p.declare_schedule(); out["r"] = p.trigger("k", "t4")
        park_after_release(a, new_caller)
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")
        self.assertEqual((out["r"], a.sink.commits), ("PUBLISHED", ["E-k-t4"]))

    def test_old_cleanup_never_removes_a_newer_attempts_marker_even_for_the_same_event_id_and_with_a_terminal_effect_pending(self):
        a = self.rig(); seen = {}
        def new_caller():
            p, calls = second_publisher(a, {"t4": ("ABSTAIN", "again")})
            def hang(eid, out, detail): seen["marker_at_effect"] = a.l._provisional.get(("k", "t4")); raise RuntimeError("terminal store down")      # the NEW attempt is inside its terminal effect
            a.term.commit = hang; a.term.readback = lambda e: None
            with self.assertRaises(RuntimeError): p.trigger("k", "t4")
        park_after_release(a, new_caller)
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")
        self.assertEqual(seen["marker_at_effect"], "E-k-t4"); self.assertEqual(a.l._provisional.get(("k", "t4")), "E-k-t4")      # old code: the old cleanup deleted the new attempt's marker
        self.assertIsNotNone(a.l._prov_attempt.get(("k", "t4")))                                                            # still the NEW attempt's token, not the old one's

    def test_failed_release_keeps_everything_and_a_clean_release_with_no_race_still_cleans(self):
        a = self.rig(); a.gate.release = lambda gid, tok: (_ for _ in ()).throw(RuntimeError("gate down"))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")
        self.assertIn(("k", "t4"), a.l._provisional)                                                                        # failed release: fail closed, marker kept (the claim stays held)
        b = self.rig()
        with self.assertRaises(RuntimeError): b.p.trigger("k", "t4")
        self.assertNotIn(("k", "t4"), b.l._provisional); self.assertEqual(b.l._prov_attempt, {})                          # clean release, no handoff: cleaned, no residue

    def test_ledger_rules_unchanged_without_an_attempt_and_adoption_of_landed_evidence_outranks_a_stale_marker(self):
        l = ShadowLedger(); l.expect("k", "t1"); l.provisional_abstain("k", "t1", "E1")
        with self.assertRaises(Refusal) as c: l.check_record("k", "t1", "E1", "PUBLISHED")
        self.assertEqual(c.exception.code, "SHADOW_PUBLISHED_AFTER_PROVISIONAL_ABSTENTION_NOT_DEFINED")                   # a marker with no attempt is conservative, as before
        l.provisional_abstain("k", "t1", "E1", "A1")
        with self.assertRaises(Refusal): l.check_record("k", "t1", "E1", "PUBLISHED", "", "A1")                          # the SAME attempt can never publish after its own provisional abstention
        self.assertEqual(l.check_record("k", "t1", "E1", "PUBLISHED", "", "A2"), "WRITE")                                  # another attempt: the marker is stale
        from stage_a.ml.shadow_ledger import ADOPT
        self.assertEqual(l.record("k", "t1", "E1", "PUBLISHED", "", ADOPT), "RECORDED"); self.assertEqual((l.coverage("k"), l._prov_attempt), ((1, 1), {}))
        self.assertFalse(l.discard_provisional("k", "t1", "E1", "A1"))                                                   # a terminal is never touched by cleanup

    def test_replacing_a_stale_marker_with_a_different_event_id_frees_the_old_id_binding(self):
        l = ShadowLedger(); l.expect("k", "t1"); l.expect("k", "t2"); l.provisional_abstain("k", "t1", "E1", "A1")
        l.provisional_abstain("k", "t1", "E2", "A2")                                                                     # A1 is stale: replaced, E1 no longer bound to the slot
        self.assertEqual(l.provisional_abstain("k", "t2", "E1", "A3"), "PROVISIONAL")                                    # E1 is free again (with the marker kept, E1 stays bound to (k,t1) and this is SHADOW_EVENT_ID_CONFLICT)
        with self.assertRaises(Refusal) as c: l.provisional_abstain("k", "t2", "E2", "A3")
        self.assertEqual(c.exception.code, "SHADOW_EVENT_ID_CONFLICT")                                                    # E2 is still bound to its own slot

    def test_landed_publication_evidence_is_adopted_over_a_stale_marker_left_by_an_attempt_whose_release_failed(self):
        a = self.rig(); a.gate.release = lambda gid, tok: (_ for _ in ()).throw(RuntimeError("gate down"))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")
        self.assertIn(("k", "t4"), a.l._provisional)                                                                        # stale marker, claim still ACTIVE with its original key
        a.sink.store["E-k-t4"] = {"p": "t4"}                                                                                # durable publication evidence lands (another attempt's effect)
        flaky_fence(a, 99); self.assertEqual(a.p.trigger("k", "t4"), "PUBLISHED")                                          # durable evidence outranks the local non-durable marker (same as a fresh ledger would)
        self.assertEqual((a.l.coverage("k"), a.l._prov_attempt, a.sink.commits), ((1, 4), {}, []))                          # adopted, no second commit
