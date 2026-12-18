"""R98 item 9: the saved INSTRUMENTED R95 matrix (`tools/r98_matrix.py` -> `tools/evidence/r98_recording_matrix.json`, CODER_AUTHORED_EXECUTION; regenerate with `python tools/r98_matrix.py`). The 12 calls (11 effective) x before/after/lost x both orders are SEQUENTIAL spawned processes: this file asserts the recorded accounting and invariants and that NO simultaneity is claimed. The live matrix remains `test_r95_recording_processes`; this test does not re-run it."""
import json, os, unittest
P = os.path.join("tools", "evidence", "r98_recording_matrix.json")
class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.d = json.load(open(P)); cls.c = cls.d["cases"]
    def test_1_the_matrix_is_complete_and_claims_no_simultaneity(self):
        self.assertIs(self.d["simultaneity_claimed"], False); self.assertIn("SEQUENTIAL", self.d["scenario"]); self.assertEqual(len(self.c), 2 * 12 * 3); self.assertEqual({(x["first"], x["n"], x["mode"]) for x in self.c}, {(a, n, m) for a in "AB" for n in range(1, 13) for m in ("before", "after", "lost")})
    def test_2_every_cut_was_hit_and_the_accounting_matches_the_r95_rules(self):
        for x in self.c:
            key = (x["first"], x["n"], x["mode"]); self.assertEqual(x["cut_hit"], [x["n"], x["mode"]], key); self.assertEqual(x["durable"], False if (x["mode"] == "before" or x["n"] == 8) else True, key); self.assertEqual(x["first_exit"], 0 if x["mode"] == "lost" else 7, key)      # call 8 is the repeated audit insert that returns False
            (self.assertEqual(x["calls"], x["n"], key) if x["mode"] != "lost" else self.assertGreaterEqual(x["calls"], x["n"], key))
    def test_3_every_case_ends_with_one_value_three_claims_and_the_settled_decision_and_the_resulting_decisions_are_recorded(self):
        vals = set()
        for x in self.c:
            f = x["final"]; key = (x["first"], x["n"], x["mode"]); self.assertEqual((f["claims"], len(f["values"]), f["dec"]), (3, 1, ["C"]), key); self.assertNotIn("R", f["res"], key); self.assertNotIn("K", f["res"], key); self.assertLessEqual(x["after_step2"]["claims"], 3, key); vals.add((x["first"], f["values"][0]))
        self.assertEqual(len({v for _, v in vals}), 2)      # both outcomes (113.0 and 993.0) genuinely occur across the matrix
    def test_4_the_check_can_fail_a_corrupted_record_violates_the_invariant(self):
        bad = json.loads(json.dumps(self.c[0])); bad["final"]["dec"] = ["R"]; self.assertNotEqual((bad["final"]["claims"], len(bad["final"]["values"]), bad["final"]["dec"]), (3, 1, ["C"]))
if __name__ == "__main__": unittest.main()
