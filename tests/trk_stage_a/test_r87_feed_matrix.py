"""R87 part 5 (PARTIAL, disclosed): alternate pinned synthetic inputs through the assembled Feed, read back COLD from detached images. Equal outputs from different observations keep DISTINCT provenance; a sum-different pair (10,1),(20,1) -> 11, 21 and FW 32. Items of the brief's matrix that need an explicit-input refactor of the Assembly (hardwired always-supplied P4, fixed operation/return ids, approvals) are NOT covered here: see the R87 document."""
import struct, unittest
from stage_a.candidate_s3a import sim_feed as F
BITS = lambda x: struct.pack(">d", x).hex()
def cold(f):
    g = F.Feed.compose(f.images()); r = g.read(); return r
class T(unittest.TestCase):
    def run_feed(self, steps):
        f = F.Feed.new(steps); f.run(); return f, f.report(), cold(f)
    def test_1_equal_valued_alternates_differ_in_provenance_after_a_cold_open(self):
        base = F.Feed.new(); base.run(); rb = base.report(); cb = cold(base)
        alt = (("P1", 100.0, 13.0, 8, 20), ("P2", 989.0, 4.0, 10, 21)); f, ra, ca = self.run_feed(alt)
        self.assertEqual(ra["values"], [113.0, 993.0]); self.assertEqual(rb["values"], [113.0, 993.0]); self.assertEqual(ra["fw"]["bits"], BITS(1106.0)); self.assertEqual(ra["fw"]["bits"], rb["fw"]["bits"])
        self.assertNotEqual(ra["roles"]["core"]["sha256"], rb["roles"]["core"]["sha256"]); self.assertNotEqual(ra["roles"]["ledger"]["sha256"], rb["roles"]["ledger"]["sha256"])
        self.assertEqual((ca["status"], cb["status"]), ("COMPLETE_VERIFIED", "COMPLETE_VERIFIED"))
        self.assertNotEqual(ca["fields"], cb["fields"])                                       # the cold-read evidence carries the different provenance, not only equal bits
    def test_2_a_different_sum_pair_gives_different_values_and_bits(self):
        f, r, c = self.run_feed((("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21)))
        self.assertEqual(r["values"], [11.0, 21.0]); self.assertEqual(r["fw"]["bits"], BITS(32.0)); self.assertEqual(c["status"], "COMPLETE_VERIFIED")
    def test_3_the_cold_read_of_each_alternate_survives_a_second_open(self):
        for steps in ((("P1", 100.0, 13.0, 8, 20), ("P2", 989.0, 4.0, 10, 21)), (("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21))):
            f, r, c1 = self.run_feed(steps); self.assertEqual(c1["fields"], cold(f)["fields"])
