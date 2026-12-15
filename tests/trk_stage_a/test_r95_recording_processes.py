"""R95 S2 P4 (SIM; CODER_AUTHORED_EXECUTION; every id/time/value is a SYNTHETIC test parameter; the file adapter is a flock-serialised Linux TEST adapter: no fsync, no exactly-once or durability claim). Extends the R93 spawned-process matrix to the R94 write sequence: ALL 12 writes (inserts AND compare-and-sets, measured: a child cut after write 13 never fires) x {before, after, lost-acknowledgement} x both writer orders, with fresh handles (each retry is a new spawned process), two retry rounds, then the THREE-writer scenario. Invariants after every case: exactly three claims, exactly one durable value, the decision settled C, no live R/K reservation, no loser claim, no conflicting output, no stranded false success."""
import json, tempfile, unittest
from tests.trk_stage_a import r93_proc as P
CONFLICT, CONTENDED = "SIM_RECORDING_DERIVED_CONFLICT_HELD", "SIM_RECORDING_APPROVAL_CONTENDED_HELD"
def d(): return tempfile.mkdtemp(prefix="r95-")
def won(r): return isinstance(r, str) and r.startswith("(")
class Matrix(unittest.TestCase):
    def case(self, first, n, mode):
        other = "B" if first == "A" else "A"; p = d(); x1 = P.run2(p, first, cuts={first: (n, mode)}, order=first); r1 = x1["results"]; self.ev1 = x1; r2 = P.run(p, other, order=other); mid = P.snapshot(p); r3 = P.run(p, first, order=first); r4 = P.run(p, other, order=other); return r1, r2, mid, r3, r4, P.snapshot(p)      # R96: the first run keeps its EVENT LOG, exit codes and results (self.ev1)
    def test_1_every_write_before_after_and_lost_ack_in_both_orders_ends_with_one_value_three_claims_a_settled_decision_and_no_orphans(self):
        seen = {"winner_first": 0, "winner_other": 0}
        for first in ("A", "B"):
            other = "B" if first == "A" else "A"
            for n in range(1, 13):
                for mode in ("before", "after", "lost"):
                    r1, r2, mid, r3, r4, fin = self.case(first, n, mode); key = (first, n, mode, r1, r2, mid, r3, r4, fin); e1 = self.ev1["events"][first]; x1 = self.ev1["exit"][first]
                    # R96 ACCOUNTING: the exact cut was HIT (n-th counted call, the requested mode), its durability outcome is recorded (call 8 repeats an audit insert that returns False: 'after' it is NOT a new durable write), the child result / exit code agree, and no result is missing
                    self.assertEqual(e1.get("cut_hit"), [n, mode], key); self.assertEqual(e1.get("durable"), False if (mode == "before" or n == 8) else True, key); (self.assertEqual(e1.get("calls"), n, key) if mode != "lost" else self.assertGreaterEqual(e1.get("calls"), n, key))      # a lost ack is typed and the child CONTINUES (it may make later calls: release / settle); an exit stops at the n-th call
                    self.assertEqual(x1, 0 if mode == "lost" else 7, key); self.assertEqual(r1[first], "EXIT" if mode != "lost" else r1[first], key); self.assertNotIn("TIMEOUT", r1[first] if isinstance(r1[first], str) else "", key); self.assertFalse(str(r1[first]).startswith("NO_RESULT"), key)
                    self.assertEqual((fin["claims"], len(fin["values"]), fin["dec"]), (3, 1, ["C"]), key); self.assertNotIn("R", fin["res"], key); self.assertNotIn("K", fin["res"], key)
                    self.assertLessEqual(mid["claims"], 3, key); self.assertEqual(len(set(fin["values"])), 1, key)
                    for r, who in ((r2.get(other), other), (r3.get(first), first), (r4.get(other), other)):
                        self.assertTrue(r is None or won(r) or r in (repr(CONFLICT), repr(CONTENDED)) or r == "EXIT", (who, r, key))      # a typed outcome only: never a different success
                    winners = [x for x in (r1.get(first), r2.get(other), r3.get(first), r4.get(other)) if won(x)]
                    self.assertTrue(winners and len({w for w in winners}) == 1, key)      # every reported success is the SAME (value, time): no stranded false success of another value
                    seen["winner_first" if fin["values"][0] == (113.0 if first == "A" else 993.0) else "winner_other"] += 1
        self.assertGreater(seen["winner_first"], 0); self.assertGreater(seen["winner_other"], 0)      # both outcomes genuinely occur across the matrix
class Three(unittest.TestCase):
    """R96: A (113.0) is cut `after` write n; then B (993.0, its own ids) and C (113.0, A's EXACT approval ids: an exact retry of A) run, gated at ONE key. The R95 version claimed both were held at their FIRST CLAIM and either might go first; the Manager's diagnostic (and the event log here) show that at the audit gate only ONE of them ever arrives (the other is refused CONTENDED before it, a legitimate prior refusal) so the 'order' was never exercised there. The schedules below prove ACTUAL ARRIVALS from the event log: (a) the DECISION gate (n = 1, 2): both arrive, the barrier releases (`OK`), and the chosen first writer WINS in both orders; (b) the AUDIT gate: exactly one arrives (BrokenBarrierError recorded, not swallowed) and the other is CONTENDED by the claims, handled separately; (c) n = 3: the decision of A already exists, nobody reaches the decision gate."""
    GATES = {"decision": ("sim-recording/decision/",), "audit": ("sim-recording/audit/",)}
    def run3(self, first, n, gate):
        p = d(); a = P.run2(p, "A", cuts={"A": (n, "after")}, order="A"); mid0 = P.snapshot(p)
        x = P.run2(p, "BC", order=first, gate_at=self.GATES[gate], who={"C": "A"}, timeout=90); mid = P.snapshot(p)
        r2 = P.run(p, "A", order="A"); r3 = P.run(p, "B", order="B"); return a, mid0, x, mid, r2, r3, P.snapshot(p)
    def common(self, first, n, gate, a, mid0, x, mid, r2, r3, fin):
        key = (first, n, gate, a["results"], mid0, x, mid, r2, r3, fin); r = x["results"]
        self.assertEqual(a["events"]["A"].get("cut_hit"), [n, "after"], key); self.assertEqual(a["exit"]["A"], 7, key)      # the cut was actually hit
        self.assertEqual(x["exit"], {"B": 0, "C": 0}, key); self.assertTrue(all(not str(v).startswith(("NO_RESULT", "TIMEOUT")) for v in r.values()), key)      # every child ran to the end with exactly one typed result
        self.assertEqual((fin["claims"], len(fin["values"]), fin["dec"]), (3, 1, ["C"]), key); self.assertNotIn("R", fin["res"], key); self.assertNotIn("K", fin["res"], key); self.assertLessEqual(mid["claims"], 3, key)
        wins = [v for v in list(r.values()) + [r2.get("A"), r3.get("B")] if won(v)]; self.assertTrue(wins and len(set(wins)) == 1, key)      # one value/time, no stranded false success
        for v in list(r.values()) + [r2.get("A"), r3.get("B")]: self.assertTrue(v is None or won(v) or v in (repr(CONFLICT), repr(CONTENDED), "EXIT"), (v, key))
        return key
    def test_2_the_decision_gate_both_writers_actually_arrive_and_the_chosen_first_writer_wins_in_both_orders(self):
        for n in (1, 2):
            for first in ("B", "C"):
                a, mid0, x, mid, r2, r3, fin = self.run3(first, n, "decision"); key = self.common(first, n, "decision", a, mid0, x, mid, r2, r3, fin)
                self.assertEqual({j: e.get("barrier") for j, e in x["events"].items() if "gate_key" in e}, {"B": "OK", "C": "OK"}, key)      # BOTH arrived and the barrier released: a real race
                other = "C" if first == "B" else "B"; self.assertTrue(won(x["results"][first]), key); self.assertEqual(x["results"][other], repr(CONFLICT), key)      # order proven by the outcome, not assumed
                self.assertEqual(x["events"][other].get("done_wait"), "OK", key); self.assertEqual(fin["values"], [993.0 if first == "B" else 113.0], key)
    def test_3_the_audit_gate_only_one_writer_arrives_the_other_is_contended_by_the_claims_first_and_this_is_recorded_not_swallowed(self):
        for n in (1, 2, 3):
            for first in ("B", "C"):
                a, mid0, x, mid, r2, r3, fin = self.run3(first, n, "audit"); key = self.common(first, n, "audit", a, mid0, x, mid, r2, r3, fin)
                arr = {j: e for j, e in x["events"].items() if "gate_key" in e}; self.assertEqual(len(arr), 1, key); (who, ev), = arr.items()
                self.assertEqual(ev["barrier"], "BrokenBarrierError", key)      # the barrier could not release: the OTHER writer never arrived; that is DATA here, not a swallowed error
                loser = "C" if who == "B" else "B"; self.assertEqual(x["results"][loser], repr(CONTENDED), key)      # the legitimate prior refusal, handled separately
    def test_4_after_the_decision_exists_nobody_reaches_the_decision_gate_so_the_order_is_uncontrolled_and_only_the_invariants_are_asserted(self):
        for first in ("B", "C"):
            a, mid0, x, mid, r2, r3, fin = self.run3(first, 3, "decision"); key = self.common(first, 3, "decision", a, mid0, x, mid, r2, r3, fin)
            self.assertEqual([j for j, e in x["events"].items() if "gate_key" in e], [], key); self.assertEqual(mid0["dec"], ["R"], key); self.assertEqual(mid0["claims"], 0, key); self.assertEqual(sum(1 for v in x["results"].values() if won(v)), 1, key)      # exactly ONE of B / C wins; WHICH one is NOT controlled here (no gate is reached, so the schedule order is not enforced: reported, never claimed)
class Accounting(unittest.TestCase):
    def test_5_an_uncut_run_is_twelve_calls_eleven_effective_writes_and_the_repeated_audit_insert_is_call_eight(self):
        for mode in ("before", "after", "lost"):
            p = d(); x = P.run2(p, "A", cuts={"A": (20, mode)}, order="A"); e = x["events"]["A"]; self.assertEqual((e["calls"], e["effective"], x["exit"]["A"]), (12, 11, 0), (mode, e)); self.assertNotIn("cut_hit", e)      # a cut beyond the last call is never hit
        p = d(); x = P.run2(p, "A", cuts={"A": (8, "after")}, order="A"); e = x["events"]["A"]; self.assertEqual((e["cut_hit"], e["durable"], e["effective"], e["last_returned"]), ([8, "after"], False, 7, False))      # call 8 returned False: a cut 'after' it is not a new durable write
    def test_6_a_barrier_that_cannot_release_is_a_recorded_outcome_never_swallowed(self):
        old = P.GATE_TIMEOUT; P.GATE_TIMEOUT = 2
        try:
            p = d(); x = P.run2(p, "AB", order="A", gate_at=("sim-recording/nonexistent-key/",), timeout=60)      # nobody ever reaches the gate: no arrival is invented
            self.assertTrue(all("gate_key" not in e for e in x["events"].values()), x); self.assertEqual(x["exit"], {"A": 0, "B": 0})
        finally: P.GATE_TIMEOUT = old
class Removal(unittest.TestCase):
    def test_3_the_deliberate_removal_of_the_decision_violates_the_matrix_invariants(self):
        p = d(); P.run(p, "A", cuts={"A": (5, "after")}, order="A", mut="NO_DECISION"); P.run(p, "B", order="B", mut="NO_DECISION"); P.run(p, "A", order="A", mut="NO_DECISION"); s = P.snapshot(p)
        self.assertNotEqual((s["claims"], len(s["values"]), s["dec"]), (3, 1, ["C"]), s)      # without the decision the same sequence leaves orphan claims / no settled decision: the matrix invariants can fail
if __name__ == "__main__": unittest.main()
