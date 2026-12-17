"""R112 (MR09/MR13 timing and recall conflict; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): Trading Bot 74 reproduced two R111 defects at f38ea1f7 on FW and ML: (1) as of 180 a future cycle [181] became USED (or UNEXPECTED_POST_STOP_DELIVERY) from SUPPLIED future evidence; (2) two different decisions at the same decision and effective instants were chosen by insertion order. Here a future cycle is withheld, a planned stop is a separate state, a same-instant disagreement is an explicit conflict unless a VALID supersession is proven, and the other recipient is unaffected."""
import unittest
from . import test_r109_schedule as S
N, P, code = S.N, S.P, S.code
FULL = lambda c: {"dispatched": set(c), "acknowledged": set(c), "received": set(c), "used": set(c)}
EMPTY = {"dispatched": set(), "acknowledged": set(), "received": set(), "used": set()}
class _Base(unittest.TestCase):
    reg = S.Recall.reg; ev = S.Recall.ev      # the existing R109 fixture builders, shared (not subclassed, so the R109 tests are not re-run)
class RecallTiming(_Base):
    def test_a_future_cycle_is_withheld_even_when_evidence_is_supplied_both_sides(self):
        for side in ("FW", "ML"):
            r = self.reg(); self.assertEqual(r.account(side, "MN1_MEAN12", 180, [181], EMPTY), {181: "NOT_DUE"})
            self.assertEqual(r.account(side, "MN1_MEAN12", 180, [181], FULL([181])), {181: "NOT_DUE"}, "supplied future outcomes are never read: " + side)
            r.append("S1", **self.ev(side=side)); self.assertEqual(r.account(side, "MN1_MEAN12", 180, [181], FULL([181])), {181: "NOT_DUE_PLANNED_STOP"}, "a planned change is separate from a delivery after a stop")
            self.assertEqual(r.account(side, "MN1_MEAN12", 180, [181], EMPTY), {181: "NOT_DUE_PLANNED_STOP"})
    def test_b_the_legitimate_retrospective_results_as_of_182_are_unchanged(self):
        r = self.reg(); self.assertEqual(r.account("FW", "MN1_MEAN12", 182, [181], FULL([181])), {181: "USED"})
        r.append("S1", **self.ev()); self.assertEqual(r.account("FW", "MN1_MEAN12", 182, [181], FULL([181])), {181: "UNEXPECTED_POST_STOP_DELIVERY"}); self.assertEqual(r.account("FW", "MN1_MEAN12", 182, [181], EMPTY), {181: "ENDED"})
        self.assertEqual(r.account("ML", "MN1_MEAN12", 182, [181], FULL([181])), {181: "USED"}, "the other recipient is unaffected")
    def test_c_a_stop_decided_after_the_as_of_instant_is_invisible(self):
        r = self.reg(); r.append("S1", **self.ev(decided_at=190)); self.assertEqual(r.account("FW", "MN1_MEAN12", 182, [181], FULL([181])), {181: "USED"}, "decided at 190, unknown as of 182")
class RecallConflict(_Base):
    def two(self, order):
        r = self.reg(); a = ("A1", self.ev(reason="no value", after_version="v2")); b = ("A2", self.ev(reason="accuracy", after_version="v3"))
        for rid, e in (order and (b, a) or (a, b)): r.append(rid, **e)
        return r
    def test_d_a_same_instant_disagreement_is_an_explicit_conflict_in_both_orders(self):
        for order in (False, True):
            r = self.two(order); self.assertEqual(code(r.recall_for, "FW", "MN1_MEAN12", 200), P + "RECALL_DECISIONS_CONFLICT_HELD", order)
            self.assertEqual(r.account("FW", "MN1_MEAN12", 200, [181], FULL([181])), {181: "UNRESOLVED_CONFLICTING_RECALL_DECISIONS"}, order)
            self.assertIsNone(r.recall_for("ML", "MN1_MEAN12", 200), "the other recipient has no event"); self.assertEqual(r.account("ML", "MN1_MEAN12", 200, [181], FULL([181])), {181: "USED"})
    def test_e_a_valid_supersession_resolves_it_in_both_orders_and_an_invalid_one_is_held(self):
        for first in ("no value", "accuracy"):
            r = self.reg(); r.append("A1", **self.ev(reason=first)); r.append("A2", supersedes="A1", **self.ev(reason="accuracy" if first == "no value" else "no value", after_version="v3", parent_ids=("A1",)))      # R113 dated edit: a supersession must list the superseded decision as a parent
            self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 200)["id"], "A2"); self.assertEqual(r.account("FW", "MN1_MEAN12", 200, [181], EMPTY), {181: "ENDED"})
        r = self.reg(); r.append("A1", **self.ev())
        for bad in ("missing", "A1"): self.assertEqual(code(r.append, "B" + bad, supersedes=bad, **self.ev(side="ML")), P + "RECALL_SUPERSESSION_INVALID_HELD", "foreign side or unknown id: " + bad)
        self.assertEqual(code(r.append, "late", supersedes="A1", **self.ev(decided_at=0)), P + "RECALL_SUPERSESSION_INVALID_HELD", "cannot supersede a LATER decision")
    def test_f_identical_decisions_and_distinct_instants_are_not_conflicts(self):
        r = self.reg(); r.append("A1", **self.ev()); r.append("A2", **self.ev()); self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 200)["reason"], "r")
        r = self.reg(); r.append("A1", **self.ev(reason="no value")); r.append("A2", **self.ev(reason="accuracy", decided_at=2)); self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 200)["reason"], "accuracy", "the later DECISION supersedes by time, in either insertion order")
if __name__ == "__main__": unittest.main()
