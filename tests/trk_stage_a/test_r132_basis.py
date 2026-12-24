"""R132 item 4 (part; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the structured empty basis `{"basis": 64 hex, "range": [lo, hi]}` of 64 ZEROES (or any degenerate repeated pattern) is a placeholder, not evidence. REPRODUCED on d1e6622c: a zero basis with range 10..12 was accepted and a feed completed with an empty Gold window. A real SHA-256 digest passes. NOT built: the independent source-owned inventory that would PROVE emptiness (named in the return)."""
import unittest
from .test_r131_requirement import trial, J, BOTH, H64, held
class Basis(unittest.TestCase):
    def test_1_zero_repeated_and_low_entropy_bases_are_held_on_both_routes_and_a_real_digest_completes(self):
        for k in BOTH:
            for b in ("0" * 64, "a" * 64, "ab" * 32, "0123" * 16, "0123456" * 9 + "0"):
                o = trial(k, J(), ticks={"P1": [], "P2": []}, bkw=dict(proven_empty={"XAUUSD": {"basis": b, "range": [10, 12]}})); self.assertEqual(o["bind"], "SIM_FEED_TICK_PROVEN_EMPTY_EVIDENCE_HELD", (k, b)); held(self, o, k, b)
            o = trial(k, J(), ticks={"P1": [], "P2": []}, bkw=dict(proven_empty={"XAUUSD": {"basis": H64, "range": [10, 12]}})); self.assertEqual((o["bind"], o["status"]), (None, "COMPLETE_VERIFIED"), k)
if __name__ == "__main__": unittest.main()
