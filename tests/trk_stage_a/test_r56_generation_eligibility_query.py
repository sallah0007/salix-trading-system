"""R56 BATCH 53 (A07 rows 11/12; MLCore p299/p302 owning GenerationRegistry; Coder finding; clears no gate): malformed eligibility queries refuse instead of crashing or reading a bool as timestamp 1; revoked never eligible and no backward walk are shown at the owner."""
import unittest
from stage_a.errors import Refusal
from .test_r29_generation_lifecycle import reg, man, ev, code
class Liar(str):
    def __eq__(s, o): return True
    __hash__ = str.__hash__
class Query(unittest.TestCase):
    def test_malformed_queries_refuse_and_the_same_registry_still_answers_genuine_ones(self):
        r = reg("G1", "G2"); e0 = r.epoch
        for bad in (["G1"], None, "", 5, {"a": 1}): self.assertEqual(code(r.eligible, bad), "ML_ELIGIBILITY_QUERY_MALFORMED", bad); self.assertEqual(code(r.read_class, bad), "ML_ELIGIBILITY_QUERY_MALFORMED", bad)
        for ts in (True, 1.5, float("nan"), -1, "10"): self.assertEqual(code(r.eligible, "G1", ts), "ML_ELIGIBILITY_QUERY_MALFORMED", ts); self.assertEqual(code(r.read_class, "G1", ts), "ML_ELIGIBILITY_QUERY_MALFORMED", ts)
        self.assertEqual(r.epoch, e0); self.assertTrue(r.eligible("G1")); self.assertTrue(r.eligible("G1", 10)); self.assertFalse(r.eligible("G1", 9)); self.assertFalse(r.eligible("NOPE")); self.assertEqual(r.read_class("G2")["class"], "SERVING_ELIGIBLE")
    def test_revoked_hash_valid_generation_is_never_eligible_and_there_is_no_backward_fallback_while_the_other_generation_stays(self):
        r = reg("G1", "G2"); r.append_lifecycle("G2", "REVOKED", 20, "bad", "AUTH")
        self.assertFalse(r.eligible("G2")); self.assertEqual(code(r.snapshot, "q1", ev(), "G2", 30), "ML_GENERATION_NOT_SERVING_ELIGIBLE")           # hash-valid, complete, but REVOKED
        self.assertEqual(r.read_class("G2")["class"], "FORENSIC_ONLY"); self.assertEqual(code(r.snapshot, "q2", ev(), "G9", 30), "ML_GENERATION_NOT_SERVING_ELIGIBLE")    # nothing is selected for the caller: no walk to G1
        self.assertEqual(r.issued_snapshot("q1"), None); self.assertIsNotNone(r.snapshot("q3", ev(), "G1", 30))                                           # unaffected G1 serves
if __name__ == "__main__": unittest.main()
