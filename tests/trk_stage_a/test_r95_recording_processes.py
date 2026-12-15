"""R95 S2 P4 (SIM; CODER_AUTHORED_EXECUTION; every id/time/value is a SYNTHETIC test parameter; the file adapter is a flock-serialised Linux TEST adapter: no fsync, no exactly-once or durability claim). Extends the R93 spawned-process matrix to the R94 write sequence: ALL 12 writes (inserts AND compare-and-sets, measured: a child cut after write 13 never fires) x {before, after, lost-acknowledgement} x both writer orders, with fresh handles (each retry is a new spawned process), two retry rounds, then the THREE-writer scenario. Invariants after every case: exactly three claims, exactly one durable value, the decision settled C, no live R/K reservation, no loser claim, no conflicting output, no stranded false success."""
import json, tempfile, unittest
from tests.trk_stage_a import r93_proc as P
CONFLICT, CONTENDED = "SIM_RECORDING_DERIVED_CONFLICT_HELD", "SIM_RECORDING_APPROVAL_CONTENDED_HELD"
def d(): return tempfile.mkdtemp(prefix="r95-")
def won(r): return isinstance(r, str) and r.startswith("(")
class Matrix(unittest.TestCase):
    def case(self, first, n, mode):
        other = "B" if first == "A" else "A"; p = d(); r1 = P.run(p, first, cuts={first: (n, mode)}, order=first); r2 = P.run(p, other, order=other); mid = P.snapshot(p); r3 = P.run(p, first, order=first); r4 = P.run(p, other, order=other); return r1, r2, mid, r3, r4, P.snapshot(p)
    def test_1_every_write_before_after_and_lost_ack_in_both_orders_ends_with_one_value_three_claims_a_settled_decision_and_no_orphans(self):
        seen = {"winner_first": 0, "winner_other": 0}
        for first in ("A", "B"):
            other = "B" if first == "A" else "A"
            for n in range(1, 13):
                for mode in ("before", "after", "lost"):
                    r1, r2, mid, r3, r4, fin = self.case(first, n, mode); key = (first, n, mode, r1, r2, mid, r3, r4, fin)
                    self.assertEqual((fin["claims"], len(fin["values"]), fin["dec"]), (3, 1, ["C"]), key); self.assertNotIn("R", fin["res"], key); self.assertNotIn("K", fin["res"], key)
                    self.assertLessEqual(mid["claims"], 3, key); self.assertEqual(len(set(fin["values"])), 1, key)
                    for r, who in ((r2.get(other), other), (r3.get(first), first), (r4.get(other), other)):
                        self.assertTrue(r is None or won(r) or r in (repr(CONFLICT), repr(CONTENDED)) or r == "EXIT", (who, r, key))      # a typed outcome only: never a different success
                    winners = [x for x in (r1.get(first), r2.get(other), r3.get(first), r4.get(other)) if won(x)]
                    self.assertTrue(winners and len({w for w in winners}) == 1, key)      # every reported success is the SAME (value, time): no stranded false success of another value
                    seen["winner_first" if fin["values"][0] == (113.0 if first == "A" else 993.0) else "winner_other"] += 1
        self.assertGreater(seen["winner_first"], 0); self.assertGreater(seen["winner_other"], 0)      # both outcomes genuinely occur across the matrix
class Three(unittest.TestCase):
    """A (113.0) is cut right after the decision is written at R (write 3); then B (993.0, its own ids) and C (113.0, A's EXACT approval ids: an exact retry of A) race, both held at their FIRST CLAIM; either may go first"""
    def run3(self, first):
        p = d(); P.run(p, "A", cuts={"A": (3, "after")}, order="A"); mid0 = P.snapshot(p)
        r = P.run(p, "BC", order=first, gate_at=("sim-recording/audit/",), who={"C": "A"}); mid = P.snapshot(p)
        r2 = P.run(p, "A", order="A"); r3 = P.run(p, "B", order="B"); return mid0, r, mid, r2, r3, P.snapshot(p)
    def test_2_two_orders_no_loser_claims_no_conflicting_output_and_no_stranded_false_success(self):
        for first in ("B", "C"):
            mid0, r, mid, r2, r3, fin = self.run3(first); key = (first, mid0, r, mid, r2, r3, fin)
            self.assertEqual(mid0["dec"], ["R"], key); self.assertEqual(mid0["claims"], 0, key)
            self.assertEqual((fin["claims"], len(fin["values"]), fin["dec"]), (3, 1, ["C"]), key); self.assertNotIn("R", fin["res"], key); self.assertNotIn("K", fin["res"], key); self.assertLessEqual(mid["claims"], 3, key)
            wins = [x for x in list(r.values()) + [r2.get("A"), r3.get("B")] if won(x)]; self.assertTrue(wins and len(set(wins)) == 1, key)
            for x in list(r.values()) + [r2.get("A"), r3.get("B")]: self.assertTrue(x is None or won(x) or x in (repr(CONFLICT), repr(CONTENDED), "EXIT"), (x, key))
class Removal(unittest.TestCase):
    def test_3_the_deliberate_removal_of_the_decision_violates_the_matrix_invariants(self):
        p = d(); P.run(p, "A", cuts={"A": (5, "after")}, order="A", mut="NO_DECISION"); P.run(p, "B", order="B", mut="NO_DECISION"); P.run(p, "A", order="A", mut="NO_DECISION"); s = P.snapshot(p)
        self.assertNotEqual((s["claims"], len(s["values"]), s["dec"]), (3, 1, ["C"]), s)      # without the decision the same sequence leaves orphan claims / no settled decision: the matrix invariants can fail
if __name__ == "__main__": unittest.main()
