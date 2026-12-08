"""A07-2: the Owner-signs (P-A) V03 edit tool. Synthetic fixture only (no governed text). Each protection is shown able to fail by a deliberate mutant."""
import hashlib, importlib.util, json, pathlib, unittest
spec = importlib.util.spec_from_file_location("pa", str(pathlib.Path(__file__).resolve().parents[2] / "tools" / "r57_r06_pa_edit.py")); PA = importlib.util.module_from_spec(spec); spec.loader.exec_module(PA)
RULE = {"rule_id": "X", "predicate_all_of": [{"id": "V01", "require": "alpha"}, {"id": "V02", "require": "beta"}, {"id": "V03", "require": "three roles; neither author."}]}
RAW = json.dumps(RULE, indent=1).encode("utf-8")
PUB = (len(RAW), hashlib.sha256(RAW).hexdigest())
CASES = {"cases": [{"id": "V240-P12-08", "name": "SELF_AWARD", "expected_verdict": "REFUSE"}, {"id": "V240-P12-09", "name": "SHARED_ACCOUNT", "expected_verdict": "REFUSE"}, {"id": "V240-P12-37", "name": "ASSESSOR_IS_RETURN_AUTHOR", "expected_verdict": "REFUSE"}]}
class Edit(unittest.TestCase):
    def test_only_v03_changes_and_bytes_elsewhere_identical(self):
        new, rep = PA.edit(RAW, PUB); self.assertEqual(rep["changed_json_paths"], ["/predicate_all_of[2]/require"])
        a, b = RAW.decode(), new.decode(); i = a.index('author."') + len('author.'); self.assertEqual(b[:i], a[:i]); self.assertEqual(b[i + len(PA.ADDITION):], a[i:]); self.assertEqual(b[i:i + len(PA.ADDITION)], PA.ADDITION)      # prefix and suffix byte-identical, only the insertion differs
        self.assertEqual(rep["output_bytes"], len(new)); self.assertEqual(rep["added_bytes"], len(PA.ADDITION)); self.assertEqual(rep["output_sha256"], hashlib.sha256(new).hexdigest()); self.assertNotEqual(rep["output_sha256"], rep["input_sha256"])
    def test_refuses_non_published_bytes(self):
        with self.assertRaises(PA.Refusal): PA.edit(RAW + b" ", PUB)
    def test_refuses_own_output_and_double_application(self):
        new, _ = PA.edit(RAW, PUB); with_pub = (len(new), hashlib.sha256(new).hexdigest())
        with self.assertRaises(PA.Refusal): PA.edit(new, with_pub)
    def test_refuses_missing_or_duplicate_v03(self):
        for rule in ({"predicate_all_of": [{"id": "V01", "require": "a"}]}, {"predicate_all_of": [{"id": "V03", "require": "a"}, {"id": "V03", "require": "b"}]}):
            raw = json.dumps(rule).encode(); 
            with self.assertRaises(PA.Refusal): PA.edit(raw, (len(raw), hashlib.sha256(raw).hexdigest()))
    def test_diff_check_detects_a_second_changed_path(self):
        self.assertEqual(PA._diff(RULE, dict(RULE, rule_id="Y")), ["/rule_id"])        # the guard that would catch a stray edit elsewhere
        self.assertEqual(PA._diff(RULE, RULE), [])
class Model(unittest.TestCase):
    def test_owner_signs_keeps_negatives_and_passes_baseline(self):
        r = PA.run_cases(CASES); vals = list(r.values()); self.assertEqual(vals[0], "PASS"); self.assertEqual(vals[1:], ["REFUSE"] * 3)
    def test_original_v03_with_r02_roles_refuses_codex_assessor(self): self.assertEqual(PA.v03_original("CLAUDE", "CODEX", "CODEX"), "REFUSE")
    def test_owner_signs_refuses_every_non_owner_assessor(self):
        for a in ("CLAUDE", "CODEX", "SOMEONE"): self.assertEqual(PA.v03_owner_signs("CLAUDE", "CODEX", a), "REFUSE")
    def test_mutant_without_return_author_exclusion_fails_case_37(self):
        def mutant(c, r, a, s=True): return "PASS" if (s and a != c) else "REFUSE"      # drops the relied-return-author exclusion (the P-B direction)
        got = PA.run_cases(CASES, mutant); self.assertEqual([v for k, v in got.items() if "P12-37" in k], ["PASS"])        # expected REFUSE: the case catches it
    def test_mutant_without_candidate_author_exclusion_fails_case_08(self):
        def mutant(c, r, a, s=True): return "PASS" if (s and a != r) else "REFUSE"
        self.assertEqual([v for k, v in PA.run_cases(CASES, mutant).items() if "P12-08" in k], ["PASS"])
    def test_mutant_without_separation_evidence_fails_case_09(self):
        def mutant(c, r, a, s=True): return "PASS" if a not in (c, r) else "REFUSE"
        self.assertEqual([v for k, v in PA.run_cases(CASES, mutant).items() if "P12-09" in k], ["PASS"])
if __name__ == "__main__": unittest.main()
