"""R56 BATCH 53 (B23 owning ShadowLedger; Coder finding; clears no gate): ids/outcome/detail must be EXACT str; before the repair a forged-__eq__ str outcome was admitted as a terminal disposition and then `counters`/`coverage` raised KeyError."""
import unittest
from stage_a.errors import Refusal
from stage_a.ml.shadow_ledger import ShadowLedger
from .test_r45_shadow_ledger import code, L
class Liar(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__
class Exact(unittest.TestCase):
    def test_forged_str_outcome_id_or_detail_records_nothing_the_ledger_still_counts_and_the_same_slot_then_records(self):
        l = L("t1", "t2"); before = (l.counters("k"), l.coverage("k"), l.missing("k"))
        for args in (("k", "t1", "p9", Liar("NOT_REAL")), ("k", "t1", "p9", Liar("PUBLISHED")), ("k", "t1", Liar("p9"), "PUBLISHED"), (Liar("k"), "t1", "p9", "PUBLISHED"), ("k", Liar("t1"), "p9", "PUBLISHED"), ("k", "t1", "p9", "NOT_REAL"), ("k", "t1", "p9", None)):
            self.assertIn(code(l.record, *args), ("SHADOW_OUTCOME_NOT_ADMITTED", "SHADOW_FIELD_INVALID"), args); self.assertEqual(code(l.check_record, *args), code(l.record, *args))
        self.assertEqual(code(l.record, "k", "t1", "p9", "PUBLISHED", ["x"]), "SHADOW_FIELD_INVALID"); self.assertEqual(code(l.provisional_abstain, "k", "t1", Liar("pa")), "SHADOW_FIELD_INVALID")
        self.assertEqual((l.counters("k"), l.coverage("k"), l.missing("k")), before)                       # nothing written; the ledger still computes
        self.assertEqual(l.record("k", "t1", "p1", "PUBLISHED"), "RECORDED"); self.assertEqual(l.coverage("k"), (1, 2)); self.assertEqual(l.record("k", "t1", "p1", "PUBLISHED"), "DUPLICATE_NOOP")      # SAME ledger, genuine input
        u = L("t1", key="other"); self.assertEqual(u.record("other", "t1", "q1", "MODEL_ABSTAINED", "why"), "RECORDED")      # unrelated control incl. a str detail
if __name__ == "__main__": unittest.main()
