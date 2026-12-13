"""R57 D16 (settlement certification metadata) and B08 (advisory exact duplicate report). Synthetic values only; no settlement value is defined by the code."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway.settlement_certification import SettlementCertification as C, check_certified_settlement as chk
from stage_a.tracker.duplicate_advisory import exact_definition_duplicates as dup, SEMANTIC_SIMILARITY
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
OK = C(10, 5, "TEST_UNIT", "TEST_CLOCK", "cert-1", "ev-1")
class D16(unittest.TestCase):
    def test_certified_delay_returns_due_time(self): self.assertEqual(chk(100, OK, 110, expected_unit="TEST_UNIT", expected_clock_domain="TEST_CLOCK"), 110)
    def test_missing_or_foreign_certification_refused(self):
        for bad in (None, (10, 5), object()): self.assertEqual(code(chk, 100, bad, 110, expected_unit="TEST_UNIT", expected_clock_domain="TEST_CLOCK"), "SETTLEMENT_CERTIFICATION_MISSING")
    def test_each_missing_metadata_field_refused(self):
        for k in ("unit", "clock_domain", "certifier_ref", "evidence_ref"):
            for v in ("", "  ", None, 3): self.assertEqual(code(chk, 100, C(10, 5, **{**dict(unit="TEST_UNIT", clock_domain="TEST_CLOCK", certifier_ref="c", evidence_ref="e"), k: v}), 110, expected_unit="TEST_UNIT", expected_clock_domain="TEST_CLOCK"), "SETTLEMENT_CERTIFICATION_INCOMPLETE", (k, v))
    def test_basis_mismatch_and_missing_expected_basis(self):
        self.assertEqual(code(chk, 100, OK, 110, expected_unit="OTHER", expected_clock_domain="TEST_CLOCK"), "SETTLEMENT_CERTIFICATION_BASIS_MISMATCH")
        self.assertEqual(code(chk, 100, OK, 110, expected_unit="TEST_UNIT", expected_clock_domain="OTHER"), "SETTLEMENT_CERTIFICATION_BASIS_MISMATCH")
        self.assertEqual(code(chk, 100, OK, 110, expected_unit="", expected_clock_domain="TEST_CLOCK"), "SETTLEMENT_EXPECTED_BASIS_MISSING")
    def test_existing_v038_rules_still_apply_through_the_certified_path(self):
        self.assertEqual(code(chk, 100, C(4, 5, "TEST_UNIT", "TEST_CLOCK", "c", "e"), 200, expected_unit="TEST_UNIT", expected_clock_domain="TEST_CLOCK"), "SETTLEMENT_DELAY_TOO_SMALL")
        self.assertEqual(code(chk, 100, OK, 109, expected_unit="TEST_UNIT", expected_clock_domain="TEST_CLOCK"), "RESOLUTION_BEFORE_SETTLEMENT")
        self.assertEqual(code(chk, 100, C(True, 5, "TEST_UNIT", "TEST_CLOCK", "c", "e"), 200, expected_unit="TEST_UNIT", expected_clock_domain="TEST_CLOCK"), "SETTLEMENT_INPUT_MALFORMED")
class B08(unittest.TestCase):
    def test_groups_only_distinct_subjects_sharing_a_hash(self):
        g = dup([("S2", "h1"), ("S1", "h1"), ("S3", "h2"), ("S1", "h1")])        # a repeated pair is the same subject, not a duplicate
        self.assertEqual(len(g), 1); self.assertEqual(g[0].subject_keys, ("S1", "S2")); self.assertFalse(g[0].authoritative)
    def test_no_duplicates_is_empty_and_input_is_validated(self):
        self.assertEqual(dup([("S1", "h1"), ("S2", "h2")]), ())
        for bad in ([("S1",)], [("S1", 2)], [["S1", "h"]], [("", "h")]): self.assertEqual(code(dup, bad), "DUPLICATE_ADVISORY_INPUT_MALFORMED")
    def test_semantic_similarity_is_declared_absent(self): self.assertEqual(SEMANTIC_SIMILARITY, "NOT_IMPLEMENTED_ADVISORY_ONLY")
if __name__ == "__main__": unittest.main()
