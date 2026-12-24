"""R119 item 5 (P4; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 0d7d13fd: `Feed._recheck_receipts` re-resolved only the planned H1 STEP bars, so the OPTIONAL AUXILIARY H4 observation P4 (legitimate, independent of the H1 steps, present in the facts table) was never matched against its independent receipt: with a P4 receipt whose contract version, raw digest or replacement contract differed, `_receipt_match('P4', ...)` answered DIFFERS when called directly, yet both feeds (fw, ml) completed COMPLETE_VERIFIED. WHY MISSED: the receipts table of every earlier test named only the plan steps, and an earlier attempt to refuse ANY stored bar outside the plan gave a false positive on the clean run (P4 is legitimate), so the repair was withdrawn. FIX: P4 is compared against its receipt ONLY when the independent receipts table names it (presence is bound to the original authority, not to the fixture): a clean P4 receipt still completes; an absent P4 receipt is the unchanged legacy path (NOT closed: a Manager decision whether P4 must be receipted)."""
import unittest
from stage_a.storage.byte_primitives import domain_hash
from stage_a.candidate_s3a import sim_assembly as A
from .test_r108_receipts import receipts, strict2, code, run, CONTRACTS
def with_p4(**k):
    r = receipts(); r["P4"] = dict({"contract": ("SRC-C1", "v1"), "raw_digest": domain_hash("TRK/RAW", A.payload(1.0, 1.0, ""))}, **k); return r
MISMATCH = {"version": dict(contract=("SRC-C1", "v2")), "digest": dict(raw_digest="0" * 64), "replacement": dict(contract=("SRC-C2", "v1"))}
class P4(unittest.TestCase):
    def test_1_a_clean_p4_receipt_completes_on_both_routes(self):
        for kind in ("fw", "ml"):
            f = strict2(kind, with_p4()); self.assertIsNone(code(run, f, kind), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
    def test_2_each_p4_receipt_mismatch_is_held_before_any_dependent_effect_on_both_routes(self):
        n = 0
        for kind in ("fw", "ml"):
            for name, ch in MISMATCH.items():
                f = strict2(kind, with_p4(**ch)); c = code(run, f, kind)
                self.assertTrue(type(c) is str and c.startswith("SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:DIFFERS"), (kind, name, c)); self.assertEqual(f.values, [], (kind, name, "no derived value")); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED"); n += 1
        self.assertEqual(n, 6)
    def test_3_the_receipts_without_p4_no_longer_complete_the_legacy_path_is_closed_by_r120(self):
        for kind in ("fw", "ml"):
            f = strict2(kind, receipts(p4=False)); c = code(run, f, kind); self.assertTrue(type(c) is str and c.startswith("SIM_FEED_P4_DECLARED_WITHOUT_AN_INDEPENDENT_RECEIPT_HELD_BEFORE_"), (kind, c))      # R119 asserted COMPLETE_VERIFIED here and named the path legacy-not-closed; R120 (Manager SIM decision) closes it (old oracle in git at 6f45bb4f)
if __name__ == "__main__": unittest.main()
