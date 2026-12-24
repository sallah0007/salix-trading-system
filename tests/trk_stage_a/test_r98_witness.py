"""R98 item 9 (witness; SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; Option B stays settled: simulation only, no real historical provenance appointed, no cross-process conditional publication). Re-pinning the identical witness after a revoke restores COMPLETE_VERIFIED ONLY as an explicit SIMULATION RE-PIN: it is characterised as such and is never fresh real provenance. Unbound and stale pins hold on resume and cold reconstruction."""
import copy, unittest
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC
from .test_r97_witness import W, read, pinned, IMG, ENT, R94
from .test_r96_decision import dkey
class Repin(unittest.TestCase):
    def test_1_a_repin_of_the_identical_witness_after_a_revoke_restores_completion_only_as_a_characterised_simulation_repin(self):
        w = W(); src = pinned(w); self.assertEqual(src.characterise(w), "SIMULATION_PIN"); self.assertEqual(read(w, src)["status"], "COMPLETE_VERIFIED")
        src.revoke(w.source_id); self.assertEqual(src.characterise(w), "NOT_CURRENTLY_PINNED"); r = read(w, src); self.assertEqual(r["status"], "INCOMPLETE"); self.assertIn("WITNESS_REVOKED", str(r))
        src.pin(w); self.assertEqual(read(w, src)["status"], "COMPLETE_VERIFIED"); self.assertEqual(src.characterise(w), "SIMULATION_REPIN_AFTER_REVOKE")      # restored, and labelled for what it is
        self.assertNotEqual(src.characterise(w), "SIMULATION_PIN"); self.assertEqual([e[0] for e in src._events], ["PIN", "REPIN_AFTER_REVOKE"])      # never indistinguishable from a first pin; no real source is claimed
    def test_2_an_unpinned_source_is_never_characterised_as_provenance(self):
        self.assertEqual(REC.WitnessSource().characterise(W()), "NOT_CURRENTLY_PINNED")
class Holds(unittest.TestCase):
    def test_3_resume_and_cold_reconstruction_without_the_pinned_source_hold_and_with_it_verify(self):
        w = W(); src = pinned(w); fed = F.Feed.compose(copy.deepcopy(IMG), historical=w, witness_source=src); self.assertEqual(fed.read()["status"], "COMPLETE_VERIFIED")
        cold = F.Feed.compose(copy.deepcopy(fed.images()), historical=w); r = cold.read(); self.assertEqual(r["status"], "INCOMPLETE"); self.assertIn("SOURCE_UNBOUND", str(r))      # a cold reopen does not carry the source across: nothing is cached
        warm = F.Feed.compose(copy.deepcopy(fed.images()), historical=w, witness_source=src); self.assertEqual(warm.read()["status"], "COMPLETE_VERIFIED")
        nowit = F.Feed.compose(copy.deepcopy(fed.images()), witness_source=src); self.assertEqual(nowit.read()["status"], "INCOMPLETE")      # a source without the witness verifies nothing
    def test_4_a_stale_pin_conflicts_on_resume_even_though_the_old_witness_once_verified(self):
        w = W(); src = pinned(w); self.assertEqual(read(w, src)["status"], "COMPLETE_VERIFIED"); k = dkey(IMG); src.pin(W(ent={k: ("R94", "0" * 64)}))
        r = read(w, src); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("WITNESS_STALE", str(r)); self.assertEqual(src.characterise(w), "NOT_CURRENTLY_PINNED")
    def test_5_the_check_can_fail_a_source_that_ignores_revocation_would_complete_so_the_hold_is_the_sources(self):
        w = W(); src = pinned(w); src.revoke(w.source_id); keep = REC.WitnessSource.verify; REC.WitnessSource.verify = lambda self, x: None      # DELIBERATE BREAK
        try: broken = read(w, src)["status"]
        finally: REC.WitnessSource.verify = keep
        self.assertEqual(broken, "COMPLETE_VERIFIED"); self.assertEqual(read(w, src)["status"], "INCOMPLETE")
if __name__ == "__main__": unittest.main()
