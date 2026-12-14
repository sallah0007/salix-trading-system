"""R63: the decision packet is consistent with the closure map and the committed view equals the generated one. Controls prove the checker can fail."""
import copy, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import r63_decision_packet as P
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R63-DECISION-PACKET.md"
class T(unittest.TestCase):
    def test_packet_consistent_with_map(self): self.assertEqual(P.check(), [])
    def test_committed_doc_equals_generated(self): self.assertEqual(DOC.read_text(), P.render())
    def test_every_row_accounted_exactly(self):
        rows = {r["row"] for r in P.load()}; got = {x for g in P.GROUPS for x in g["rows"]} | set(P.NO_INPUT)
        self.assertEqual(rows, got)
    def test_missing_row_is_detected(self):
        g = tuple(dict(x, rows=tuple(r for r in x["rows"] if r != "B05")) for x in P.GROUPS)
        self.assertEqual(P.check(groups=g), [])  # B05 is NO_INPUT, not grouped: removal must not matter
        g2 = tuple(dict(x, rows=tuple(r for r in x["rows"] if r != "D8")) for x in P.GROUPS)
        self.assertIn("ROW_NOT_ACCOUNTED D8", P.check(groups=g2))
    def test_unknown_row_and_wrong_kind_detected(self):
        g = (dict(P.GROUPS[0], rows=P.GROUPS[0]["rows"] + ("ZZ9",)),) + P.GROUPS[1:]
        self.assertTrue(any(p.startswith("UNKNOWN_ROW ZZ9") for p in P.check(groups=g)))
        g = tuple(dict(x, kind="MANAGER") if x["id"] == "DG-16" else x for x in P.GROUPS)
        self.assertTrue(any(p.startswith("LANE_NOT_COVERED B22") for p in P.check(groups=g)))
    def test_no_input_row_grouped_is_detected(self):
        g = (dict(P.GROUPS[0], rows=P.GROUPS[0]["rows"] + ("B05",)),) + P.GROUPS[1:]
        self.assertIn("NO_INPUT_ROW_ALSO_GROUPED B05", P.check(groups=g))
if __name__ == "__main__": unittest.main()
