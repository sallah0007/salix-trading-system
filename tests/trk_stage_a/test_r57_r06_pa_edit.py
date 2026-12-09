"""A07-2: the Owner-signs (P-A) V03 edit tool, through its real command-line entry (`main`, plus one subprocess run). Synthetic fixtures only (no governed text); the real-bytes test runs only when R06_ORIGINAL and R06_CASES point at the originals. Each protection is shown able to fail by a deliberate mutant."""
import hashlib, importlib.util, io, json, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock
TOOL = pathlib.Path(__file__).resolve().parents[2] / "tools" / "r57_r06_pa_edit.py"
spec = importlib.util.spec_from_file_location("pa", str(TOOL)); PA = importlib.util.module_from_spec(spec); spec.loader.exec_module(PA)
RULE = {"rule_id": "X", "predicate_all_of": [{"id": "V01", "require": "alpha"}, {"id": "V02", "require": "beta"}, {"id": "V03", "require": "three roles; neither author."}]}
RAW = json.dumps(RULE, indent=1).encode("utf-8"); PUB = (len(RAW), hashlib.sha256(RAW).hexdigest())
def case(i, n, path, op): return {"id": i, "name": n, "expected_verdict": "REFUSE", "mutation_parameters": {"logical_path": path, "operation_or_sequence": op}}
CASES = {"cases": [case("V240-P12-08", "SELF_AWARD", "/eligibility/assessor_actor_id", "set candidate-author-id"), case("V240-P12-09", "SHARED_ACCOUNT", "/eligibility/independence_evidence", "delete accepted separation evidence"), case("V240-P12-37", "ASSESSOR_IS_RETURN_AUTHOR", "/eligibility/assessor_actor_id", "set relied-return-author-id")]}
CB = json.dumps(CASES).encode(); CH = hashlib.sha256(CB).hexdigest()
class Edit(unittest.TestCase):
    def test_only_v03_changes_and_bytes_elsewhere_identical(self):
        new, rep = PA.edit(RAW, PUB); self.assertEqual(rep["changed_json_paths"], ["/predicate_all_of[2]/require"])
        a, b = RAW.decode(), new.decode(); i = a.index('author."') + len('author.'); self.assertEqual(b[:i], a[:i]); self.assertEqual(b[i + len(PA.ADDITION):], a[i:]); self.assertEqual(b[i:i + len(PA.ADDITION)], PA.ADDITION)
        self.assertEqual(rep["added_bytes"], len(PA.ADDITION)); self.assertEqual(rep["output_sha256"], hashlib.sha256(new).hexdigest())
    def test_refuses_non_published_bytes_own_output_and_missing_or_duplicate_v03(self):
        with self.assertRaises(PA.Refusal): PA.edit(RAW + b" ", PUB)
        new, _ = PA.edit(RAW, PUB)
        with self.assertRaises(PA.Refusal): PA.edit(new, (len(new), hashlib.sha256(new).hexdigest()))
        for rule in ({"predicate_all_of": [{"id": "V01", "require": "a"}]}, {"predicate_all_of": [{"id": "V03", "require": "a"}, {"id": "V03", "require": "b"}]}):
            raw = json.dumps(rule).encode()
            with self.assertRaises(PA.Refusal): PA.edit(raw, (len(raw), hashlib.sha256(raw).hexdigest()))
    def test_diff_check(self): self.assertEqual(PA._diff(RULE, dict(RULE, rule_id="Y")), ["/rule_id"]); self.assertEqual(PA._diff(RULE, RULE), [])
class Cli(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.p = pathlib.Path(self.d.name)
        self.src = self.p / "orig.json"; self.src.write_bytes(RAW); self.cases = self.p / "cases.json"; self.cases.write_bytes(CB)
    def tearDown(self): self.d.cleanup()
    def run_main(self, *argv, cases_hash=CH):
        out = io.StringIO(); err = io.StringIO()
        with mock.patch("sys.stderr", err): rc = PA.main([str(a) for a in argv], published=PUB, cases_hash=cases_hash, stdout=out)
        return rc, out.getvalue(), err.getvalue()
    def snap(self): return {f.name: f.read_bytes() for f in self.p.iterdir() if f.is_file() and not f.is_symlink()}, sorted(f.name for f in self.p.iterdir())
    def refused(self, *argv, **kw):
        before = self.snap(); rc, out, err = self.run_main(*argv, **kw)
        self.assertEqual(rc, 2); self.assertEqual(out, ""); self.assertIn("REFUSED", err); self.assertEqual(self.snap(), before)      # nonzero, nothing printed as a result, NO file changed
    def test_success_writes_fresh_file_exclusively_and_second_run_refuses(self):
        o = self.p / "cand.json"; rc, out, _ = self.run_main(self.src, "--out", o, "--cases", self.cases); self.assertEqual(rc, 0)
        rep = json.loads(out); self.assertEqual(o.read_bytes(), PA.edit(RAW, PUB)[0]); self.assertEqual(rep["output_sha256"], hashlib.sha256(o.read_bytes()).hexdigest()); self.assertTrue(rep["p_a_text_retains_original_V03_sentences"])
        self.assertEqual(self.src.read_bytes(), RAW); self.refused(self.src, "--out", o)
    def test_out_equal_to_source_is_refused_and_source_untouched(self): self.refused(self.src, "--out", self.src)
    def test_out_equal_to_cases_or_other_existing_file_is_refused(self):
        self.refused(self.src, "--out", self.cases, "--cases", self.cases); e = self.p / "existing.json"; e.write_bytes(b"keep"); self.refused(self.src, "--out", e)
    def test_symlink_alias_of_source_or_cases_or_dangling_is_refused(self):
        for tgt, nm in ((self.src, "ls1"), (self.cases, "ls2"), (self.p / "nowhere", "ls3")): os.symlink(tgt, self.p / nm)
        for nm in ("ls1", "ls2", "ls3"): self.refused(self.src, "--out", self.p / nm, "--cases", self.cases)
        self.assertFalse((self.p / "nowhere").exists())
    def test_hard_link_alias_of_source_is_refused(self): os.link(self.src, self.p / "hl"); self.refused(self.src, "--out", self.p / "hl")
    def test_case_table_with_one_appended_space_is_refused_nonzero_with_no_output_and_no_file(self):
        self.cases.write_bytes(CB + b" "); self.refused(self.src, "--out", self.p / "cand.json", "--cases", self.cases); self.assertFalse((self.p / "cand.json").exists())
    def test_all_inputs_validated_before_writing(self):
        o = self.p / "cand.json"; self.refused(self.src, "--out", o, "--cases", self.p / "missing.json"); self.assertFalse(o.exists())
        bad = self.p / "bad.json"; bad.write_bytes(b"not json"); self.refused(self.src, "--out", o, "--cases", bad, cases_hash=hashlib.sha256(b"not json").hexdigest()); self.assertFalse(o.exists())
        self.src.write_bytes(RAW + b" "); self.refused(self.src, "--out", o); self.assertFalse(o.exists())
    def test_bad_arguments_refused(self):
        for a in ((), ("--out", "x"), (str(self.src), "--bogus", "x"), (str(self.src), "--out"), (str(self.src), "--out", "a", "--out", "b")): self.refused(*a)
    def test_missing_output_parent_refused(self): self.refused(self.src, "--out", self.p / "nodir" / "c.json")
    def test_concurrent_output_created_before_publication_is_never_replaced_and_scratch_is_removed(self):
        o = self.p / "cand.json"; real = os.link
        def racing(src, dst, *a, **k):
            if str(dst) == str(o): open(dst, "wb").write(b"theirs")      # another process publishes between validation and our link
            return real(src, dst, *a, **k)
        with mock.patch.object(PA.os, "link", racing): rc, out, err = self.run_main(self.src, "--out", o)
        self.assertEqual((rc, out), (2, "")); self.assertEqual(o.read_bytes(), b"theirs"); self.assertEqual(sorted(f.name for f in self.p.iterdir()), ["cand.json", "cases.json", "orig.json"])      # no leftover scratch, nothing else touched
    def test_write_failure_midway_leaves_no_final_file_and_a_retry_succeeds(self):
        o = self.p / "cand.json"; real = os.write; calls = {"n": 0}
        def failing(fd, data):
            calls["n"] += 1
            if calls["n"] == 1: return real(fd, bytes(data[:7]))      # short write, then
            raise OSError(28, "No space left on device")
        with mock.patch.object(PA.os, "write", failing): rc, out, err = self.run_main(self.src, "--out", o)
        self.assertEqual((rc, out), (2, "")); self.assertIn("write failed", err); self.assertFalse(o.exists()); self.assertEqual(sorted(f.name for f in self.p.iterdir()), ["cases.json", "orig.json"])
        rc, out, _ = self.run_main(self.src, "--out", o); self.assertEqual(rc, 0); self.assertEqual(o.read_bytes(), PA.edit(RAW, PUB)[0])      # the retry is not blocked by a partial file
    def test_short_writes_that_make_progress_are_completed(self):
        o = self.p / "cand.json"; real = os.write
        def trickle(fd, data): return real(fd, bytes(data[:5]))
        with mock.patch.object(PA.os, "write", trickle): rc, out, err = self.run_main(self.src, "--out", o)
        self.assertEqual(rc, 0); self.assertEqual(o.read_bytes(), PA.edit(RAW, PUB)[0])
    def test_zero_progress_write_refuses_without_hanging(self):
        o = self.p / "cand.json"
        with mock.patch.object(PA.os, "write", lambda fd, data: 0): rc, out, err = self.run_main(self.src, "--out", o)
        self.assertEqual(rc, 2); self.assertFalse(o.exists()); self.assertEqual(sorted(f.name for f in self.p.iterdir()), ["cases.json", "orig.json"])
    def test_real_file_size_limit_leaves_no_partial_candidate_and_retry_works(self):
        import resource
        big = json.dumps({"predicate_all_of": [{"id": "V03", "require": "x" * 1500}]}).encode(); bpub = (len(big), hashlib.sha256(big).hexdigest()); src = self.p / "big.json"; src.write_bytes(big); o = self.p / "cand.json"
        soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE); resource.setrlimit(resource.RLIMIT_FSIZE, (1024, hard))
        try:
            err = io.StringIO()
            with mock.patch("sys.stderr", err): rc = PA.main([str(src), "--out", str(o)], published=bpub, stdout=io.StringIO())
        finally: resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))
        self.assertEqual(rc, 2); self.assertFalse(o.exists()); self.assertEqual([f.name for f in self.p.iterdir() if f.name.startswith(".")], [])
        self.assertEqual(PA.main([str(src), "--out", str(o)], published=bpub, stdout=io.StringIO()), 0); self.assertEqual(o.read_bytes(), PA.edit(big, bpub)[0])
    def test_pre_existing_scratch_name_of_another_process_is_not_removed(self):
        o = self.p / "cand.json"; other = self.p / ".other.tmp"; other.write_bytes(b"theirs"); self.assertEqual(self.run_main(self.src, "--out", o)[0], 0); self.assertEqual(other.read_bytes(), b"theirs")
    def test_subprocess_nonpublished_input_exits_nonzero_and_writes_nothing(self):
        o = self.p / "cand.json"; r = subprocess.run([sys.executable, "-I", str(TOOL), str(self.src), "--out", str(o)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2); self.assertIn("REFUSED", r.stderr); self.assertFalse(o.exists()); self.assertEqual(self.src.read_bytes(), RAW)
class Model(unittest.TestCase):
    O, C, R = "OWNER", "CLAUDE", "CODEX"
    def test_baseline_passes_and_actual_case_derived_negatives_refuse(self):
        for ev in (PA.v03_original, PA.v03_owner_signs):
            r = list(PA.run_cases(CASES, ev).values()); self.assertEqual(r[0], "PASS"); self.assertEqual(r[1:], ["REFUSE"] * 3)
    def test_missing_blank_or_non_identity_actors_refuse(self):
        for ev in (PA.v03_original, PA.v03_owner_signs):
            for c, r, a in ((None, "CODEX", "OWNER"), ("CLAUDE", None, "OWNER"), ("", "CODEX", "OWNER"), ("CLAUDE", "  ", "OWNER"), (1, "CODEX", "OWNER"), ("CLAUDE", ["CODEX"], "OWNER"), ("CLAUDE", "CODEX", None)): self.assertEqual(ev(c, r, a, True), "REFUSE", (c, r, a))
    def test_overlap_between_any_actors_refuses_including_candidate_equals_return_author(self):
        for ev in (PA.v03_original, PA.v03_owner_signs):
            self.assertEqual(ev("CLAUDE", "CLAUDE", "OWNER", True), "REFUSE"); self.assertEqual(ev("OWNER", "CODEX", "OWNER", True), "REFUSE"); self.assertEqual(ev("CLAUDE", "OWNER", "OWNER", True), "REFUSE")
    def test_missing_or_non_boolean_proof_refuses(self):
        for ev in (PA.v03_original, PA.v03_owner_signs):
            for p in (None, "yes", 1, 0, [], False): self.assertEqual(ev("CLAUDE", "CODEX", "OWNER", p), "REFUSE", p)
    def test_owner_signs_refuses_every_non_owner_assessor_and_original_refuses_codex(self):
        for a in ("CLAUDE", "CODEX", "SOMEONE"): self.assertEqual(PA.v03_owner_signs("CLAUDE", "CODEX", a, True), "REFUSE")
        self.assertEqual(PA.v03_original("CLAUDE", "CODEX", "CODEX", True), "REFUSE"); self.assertEqual(PA.v03_original("CLAUDE", "CODEX", "SOMEONE", True), "PASS")
        self.assertEqual(PA.v03_owner_signs("CLAUDE", "CODEX", "OWNER", True), "PASS")      # explicit True is appropriate only for the positive synthetic fixture
    def test_omitting_the_proof_argument_refuses_in_both_predicates(self):
        for ev in (PA.v03_original, PA.v03_owner_signs): self.assertEqual(ev("CLAUDE", "CODEX", "OWNER"), "REFUSE"); self.assertEqual(ev("CLAUDE", "CODEX", "OWNER", None), "REFUSE"); self.assertEqual(ev(candidate_author="CLAUDE", return_author="CODEX", assessor="OWNER"), "REFUSE")
        import inspect
        for ev in (PA.v03_original, PA.v03_owner_signs): self.assertIsNone(inspect.signature(ev).parameters["separation_evidence"].default)
    def test_unknown_mutation_shape_or_wrong_expected_verdict_is_refused(self):
        bad = json.loads(json.dumps(CASES)); bad["cases"][0]["mutation_parameters"]["operation_or_sequence"] = "other"
        with self.assertRaises(PA.Refusal): PA.run_cases(bad)
        bad = json.loads(json.dumps(CASES)); bad["cases"][2]["expected_verdict"] = "PASS"
        with self.assertRaises(PA.Refusal): PA.run_cases(bad)
    def test_mutants_are_caught_by_the_actual_cases(self):
        def no_return_excl(c, r, a, s=True): return "PASS" if (a != c and s is True and PA._ident(a)) else "REFUSE"
        def no_cand_excl(c, r, a, s=True): return "PASS" if (a != r and s is True) else "REFUSE"
        def no_evidence(c, r, a, s=True): return "PASS" if len({c, r, a}) == 3 else "REFUSE"
        for mut, tag in ((no_return_excl, "P12-37"), (no_cand_excl, "P12-08"), (no_evidence, "P12-09")): self.assertEqual([v for k, v in PA.run_cases(CASES, mut).items() if tag in k], ["PASS"], tag)
        def accepts_equal_authors(c, r, a, s=True): return "PASS" if (a == "OWNER" and s is True) else "REFUSE"      # drops distinctness and identity checks
        self.assertEqual(accepts_equal_authors(None, None, "OWNER"), "PASS"); self.assertEqual(PA.v03_owner_signs(None, None, "OWNER", True), "REFUSE")
@unittest.skipUnless(os.environ.get("R06_ORIGINAL") and os.environ.get("R06_CASES"), "set R06_ORIGINAL and R06_CASES to the original V240 files")
class RealBytes(unittest.TestCase):
    def test_real_original_and_case_table(self):
        d = tempfile.mkdtemp(); o = os.path.join(d, "c.json"); out = io.StringIO()
        self.assertEqual(PA.main([os.environ["R06_ORIGINAL"], "--out", o, "--cases", os.environ["R06_CASES"]], stdout=out), 0)
        rep = json.loads(out.getvalue()); self.assertEqual((rep["input_bytes"], rep["output_bytes"]), (13903, 14262)); self.assertEqual(rep["output_sha256"], "9ddc2f17d2a0c0f90dbd8ff27ec30acd4b600db18efffa0454b96c0898d39267")
        self.assertEqual(rep["changed_json_paths"], ["/predicate_all_of[2]/require"]); self.assertEqual(list(rep["model_owner_signs_V03"].values()), ["PASS", "REFUSE", "REFUSE", "REFUSE"]); self.assertTrue(rep["p_a_text_retains_original_V03_sentences"])
        raw = open(os.environ["R06_CASES"], "rb").read(); tmp = os.path.join(d, "spaced.json"); open(tmp, "wb").write(raw + b" ")
        self.assertEqual(PA.main([os.environ["R06_ORIGINAL"], "--cases", tmp], stdout=io.StringIO()), 2)
if __name__ == "__main__": unittest.main()
