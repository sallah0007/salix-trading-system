"""A07 Step 2 register guard (independent finding on 19d64fbf): the new 100-row register must carry the ORIGINAL R55 fields unshortened, keyed by row and unit, against the archived byte-identical R55 comparison; intentional new interpretations live in separate columns. Documentary check only; no award, no qualification."""
import csv, hashlib, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2] / "docs" / "a07"
MAP = {"unit_id": "unit_id", "original_R55_class": "coder_class", "original_R55_controlling": "coder_controlling_paragraphs", "original_missing_input": "missing_input", "source_owner_role": "source_owner_role"}
INTERPRETED = {7, 11, 12, 15, 16, 18, 19, 20, 21, 36, 38, 39, 44, 51, 60, 95, 96, 97, 98, 100}      # master column carries a Manager/Coder interpretation here
def load(p, enc): return list(csv.DictReader(open(p, encoding=enc, newline="")))
class Register(unittest.TestCase):
    def setUp(self): self.a = {r["n"]: r for r in load(ROOT / "archive" / "V232_26S_R55_CODER_SEMANTIC_COMPARISON_ALL100.csv", "utf-8-sig")}; self.r = load(ROOT / "A07_R57_ALL100_V116_ANCHOR_REGISTER.csv", "utf-8")
    def test_a_hundred_rows_and_every_original_field_is_the_full_archived_value(self):
        self.assertEqual((len(self.r), len(self.a)), (100, 100))
        for r in self.r:
            for k, v in MAP.items(): self.assertEqual(r[k], self.a[r["n"]][v], (r["n"], k))
    def test_unchanged_master_anchor_column_is_the_full_original_and_row_1_keeps_p404(self):
        for r in self.r:
            if int(r["n"]) not in INTERPRETED: self.assertEqual(r["master_anchor_p1_459"], self.a[r["n"]]["coder_controlling_paragraphs"], r["n"])
        r1 = self.r[0]; self.assertIn("p404", r1["original_R55_controlling"]); self.assertIn("p404", r1["master_anchor_p1_459"])
    def test_awards_stay_none_and_unqualified_and_the_archive_is_byte_identical_to_the_original(self):
        self.assertTrue(all(r["award"] == "NONE" and r["qualified"] == "false" for r in self.r))
        sums = dict(l.split()[::-1] for l in (ROOT / "archive" / "SHA256SUMS").read_text().splitlines() if l.strip())
        for name, h in sums.items(): self.assertEqual(hashlib.sha256((ROOT / "archive" / name).read_bytes()).hexdigest(), h, name)
        self.assertEqual((ROOT / "archive" / "V232_26S_R55_CODER_SEMANTIC_COMPARISON_ALL100.csv").read_bytes(), (ROOT / "V232_26S_R55_CODER_SEMANTIC_COMPARISON_ALL100.csv").read_bytes())
