"""R56 BATCH 46 (MLCore p276-p281): the holdout state ledger. Candidate/unadmitted; automatic consumption trigger and cross-program exposure (p281) HELD; nothing here clears a gate."""
import unittest
from stage_a.errors import Refusal
from stage_a.ml.holdout_ledger import HoldoutLedger, UNTOUCHED, EXPOSED, CONSUMED
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
class Holdout(unittest.TestCase):
    def test_states_progress_only_forward_and_each_refusal_leaves_the_log_unchanged(self):
        L = HoldoutLedger(); self.assertEqual(L.register("H1"), UNTOUCHED); self.assertEqual(L.state("H1"), UNTOUCHED)
        for bad in ("", "  ", None, 5): self.assertEqual(code(L.register, bad), "HOLDOUT_ID_INVALID")
        self.assertEqual(code(L.register, "H1"), "HOLDOUT_ALREADY_REGISTERED")
        n = len(L.log()); self.assertEqual(code(L.consume, "H1", "r"), "HOLDOUT_CONSUME_REQUIRES_EXPOSED"); self.assertEqual(code(L.consume, "nope", "r"), "HOLDOUT_UNKNOWN"); self.assertEqual(L.state("H1"), UNTOUCHED); self.assertEqual(len(L.log()), n)      # UNTOUCHED cannot jump to CONSUMED
        self.assertEqual(L.record_exposure("H1", "SHAP_REVIEW", "ev1"), EXPOSED); self.assertEqual(L.record_exposure("H1", "residual_inspection", "ev2"), EXPOSED)      # kinds are opaque labels; a second exposure is recorded, state stays
        for a in (("H1", "", "e"), ("H1", "k", " "), ("H1", None, "e")): self.assertEqual(code(L.record_exposure, *a), "HOLDOUT_EXPOSURE_INPUT_INVALID")
        self.assertEqual(code(L.record_exposure, "nope", "k", "e"), "HOLDOUT_UNKNOWN")
        self.assertEqual(code(L.consume, "H1", ""), "HOLDOUT_CONSUME_INPUT_INVALID"); self.assertEqual(L.state("H1"), EXPOSED)
        self.assertEqual(L.consume("H1", "r"), CONSUMED); self.assertEqual(code(L.consume, "H1", "r"), "HOLDOUT_CONSUME_REQUIRES_EXPOSED"); self.assertEqual(code(L.record_exposure, "H1", "k", "e"), "HOLDOUT_CONSUMED")      # no way back
        self.assertEqual([e[0] for e in L.log()], ["REGISTERED", "EXPOSED", "EXPOSED", "CONSUMED"])
    def test_redesign_influence_makes_the_redesigned_generation_exploratory_for_that_holdout_only_and_a_fresh_holdout_is_clean(self):
        L = HoldoutLedger(); L.register("H1"); L.register("H2")
        self.assertEqual(code(L.record_redesign_influence, "H1", "G2", "e"), "HOLDOUT_REDESIGN_WITHOUT_RECORDED_EXPOSURE"); self.assertEqual(code(L.record_redesign_influence, "zz", "G2", "e"), "HOLDOUT_UNKNOWN")
        self.assertEqual(L.confirmatory_blockers("H1", "G2"), []); self.assertEqual(L.confirmatory_blockers("zz", "G2"), ["HOLDOUT_UNKNOWN"])                      # nothing recorded: clean (not a certificate)
        L.record_exposure("H1", "k", "e"); self.assertEqual(code(L.record_redesign_influence, "H1", "", "e"), "HOLDOUT_REDESIGN_INPUT_INVALID")
        self.assertTrue(L.record_redesign_influence("H1", "G2", "e")); self.assertEqual(L.confirmatory_blockers("H1", "G2"), ["GENERATION_EXPLORATORY_FOR_THIS_HOLDOUT"])
        self.assertEqual(L.confirmatory_blockers("H1", "G1"), []); self.assertEqual(L.confirmatory_blockers("H1", "G3"), [])                                  # only the REDESIGNED generation is exploratory
        self.assertEqual(L.confirmatory_blockers("H2", "G2"), [])                                                                                            # a NEW untouched holdout is the fresh confirmatory basis for G2
        L.consume("H1", "r"); self.assertEqual(L.confirmatory_blockers("H1", "G1"), ["HOLDOUT_CONSUMED"]); self.assertEqual(L.confirmatory_blockers("H1", "G2"), ["HOLDOUT_CONSUMED", "GENERATION_EXPLORATORY_FOR_THIS_HOLDOUT"])
if __name__ == "__main__": unittest.main()
