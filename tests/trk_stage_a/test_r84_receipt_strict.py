"""R84 item 7 (SIM; CODER_AUTHORED_EXECUTION): the candidate receipt verifier gains a STRICT path whose every expectation comes from OUTSIDE the receipt (`verify_strict`). Reproduced on the legacy path: a receipt with `test_files` popped and `argv=['wrong']`, a changed skip with refreshed counts/digest, a consistently reduced population and an offline missing Git object are all accepted/dropped by `verify`; the strict path refuses or marks INCOMPLETE (exit 3). Historical receipts stay readable through the explicit legacy functions."""
import copy, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import r70_candidate_receipt as RC
from . import test_r83_candidate_receipt_verifier as V83
SMALL, ROOT = V83.SMALL, V83.ROOT

class Strict(V83.T):
    """reuses the R83 fixture (one real small run, receipt built at HEAD); the inherited R83 tests are nulled"""
for _n in [n for n in dir(Strict) if n.startswith("test_")]: setattr(Strict, _n, None)
del _n

class S(unittest.TestCase):
    @classmethod
    def setUpClass(cls): Strict.setUpClass(); cls.B = Strict("setUp")
    @classmethod
    def tearDownClass(cls): Strict.tearDownClass()
    def expected(self, **o):
        b = self.B; coll, _ = RC.parse_collect(b.c); e = dict(head=b.head, tree=subprocess.run(["git", "-C", ROOT, "rev-parse", b.head + "^{tree}"], capture_output=True, text=True).stdout.strip(), test_files=[SMALL], argv=b.receipt["argv"],
                                                             skips=RC.skipped_identities(b.j), population_sha256=RC.population_digest(coll), tests=len(coll)); e.update(o); return e
    def run_strict(self, r, j, c, **o): return RC.verify_strict(r, j, c, expected=self.expected(**o))
    def sets(self, **k): return self.B.copy_set(**k)
    def test_1_positive_control_verifies_with_exit_zero_and_every_expectation_is_external(self):
        b = self.B; res = self.run_strict(b.receipt, b.j, b.c); self.assertEqual((res["status"], res["problems"], res["limits"], res["exit"]), (RC.VERIFIED, [], [], 0))
        for k in ("head", "tree", "test_files", "argv", "skips", "population_sha256", "tests"):
            o = self.expected(); del o[k]; self.assertEqual(RC.verify_strict(b.receipt, b.j, b.c, expected=o)["status"], RC.FAILED, k)                                  # an absent expectation never defaults to the receipt's own value
        self.assertEqual(RC.verify_strict(b.receipt, b.j, b.c, expected=None)["status"], RC.FAILED)
    def test_2_popped_test_files_and_wrong_argv_pass_the_legacy_verifier_but_not_the_strict_one(self):
        b = self.B; r = copy.deepcopy(b.receipt); r.pop("test_files"); r["argv"] = ["wrong"]
        legacy = RC.verify(dict(r, argv=b.receipt["argv"]), b.j, b.c, expected_head=b.head); self.assertEqual(legacy, [])                                              # REPRODUCED: the legacy path skips the source-set/command checks when `test_files` is absent
        self.assertEqual(RC.verify(r, b.j, b.c, expected_head=b.head), [])                                                                                             # ... even with argv=['wrong']
        res = self.run_strict(r, b.j, b.c); self.assertEqual(res["status"], RC.FAILED); self.assertTrue(any("lacks required strict keys" in p for p in res["problems"]), res["problems"])
        r2 = copy.deepcopy(b.receipt); r2["argv"] = ["wrong"]; res2 = self.run_strict(r2, b.j, b.c); self.assertEqual(res2["status"], RC.FAILED); self.assertTrue(any("command" in p for p in res2["problems"]))
    def test_3_a_changed_skip_with_refreshed_counts_and_digest_is_refused_by_the_expected_skip_identity(self):
        b = self.B
        def skip(root):
            tc = b.cases(root)[0]; ET.SubElement(tc, "skipped", message="x"); suite = root if root.tag == "testsuite" else root.find("testsuite"); suite.set("skipped", str(int(suite.get("skipped", 0)) + 1))
        r, j, c = self.sets(mutate_xml=skip); r["junit_counts"] = RC.counts(j); legacy = RC.verify(r, j, c, expected_head=b.head)
        res = self.run_strict(r, j, c); self.assertEqual(res["status"], RC.FAILED); self.assertTrue(any("skipped identities differ" in p for p in res["problems"]), (legacy, res["problems"]))
    def test_4_a_consistently_reduced_population_is_refused_by_the_expected_population(self):
        b = self.B; coll = open(b.c).read().splitlines(); dropped = coll[0]; name = dropped.split("::")[-1]
        def drop_xml(root):
            for p in root.iter():
                for ch in list(p):
                    if ch.tag == "testcase" and ch.get("name") == name: p.remove(ch)
            suite = root if root.tag == "testsuite" else root.find("testsuite"); suite.set("tests", str(int(suite.get("tests")) - 1))
        r, j, c = self.sets(mutate_xml=drop_xml, mutate_collect=lambda t: "".join(l + "\n" for l in t.splitlines() if l != dropped))
        r["junit_counts"] = RC.counts(j); r["collected"] = sorted(RC.parse_collect(c)[0])
        legacy = RC.verify(r, j, c, expected_head=b.head); res = self.run_strict(r, j, c); self.assertEqual(res["status"], RC.FAILED); self.assertTrue(any("population" in p for p in res["problems"]), (legacy, res["problems"]))
    def test_5_offline_missing_git_object_is_incomplete_with_exit_three_never_verified(self):
        b = self.B; absent = "ab" * 20; r, j, c = self.sets(head=absent); res = RC.verify_strict(r, j, c, expected=self.expected(head=absent, tree="cd" * 20))
        self.assertEqual((res["status"], res["exit"]), (RC.INCOMPLETE, 3)); self.assertTrue(any(l.startswith("OFFLINE_LIMIT") for l in res["limits"]))
        self.assertEqual(RC.verify(r, j, c, expected_head=absent), []); self.assertEqual(RC.verify_with_limits(r, j, c, expected_head=absent)[1], res["limits"])                    # the legacy list-returning verify DROPS the limit (reproduced); the strict path and the explicit CLI do not
        self.assertEqual(RC.EXIT, {RC.VERIFIED: 0, RC.FAILED: 1, RC.INCOMPLETE: 3})
    def test_5b_the_expected_source_set_and_command_are_independent_of_a_self_consistent_receipt(self):
        b = self.B; res = self.run_strict(b.receipt, b.j, b.c, test_files=["tests/trk_stage_a/test_r83_other.py"]); self.assertEqual(res["status"], RC.FAILED); self.assertTrue(any("source set" in p for p in res["problems"]), res["problems"])
        res = self.run_strict(b.receipt, b.j, b.c, argv=["python", "-m", "pytest"]); self.assertEqual(res["status"], RC.FAILED); self.assertTrue(any("EXPECTED command" in p for p in res["problems"]), res["problems"])
    def test_6_cli_exit_status_distinguishes_verified_failed_and_offline(self):
        b = self.B; d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d, True)
        def cli(r, e):
            rp, ep = os.path.join(d, "r.json"), os.path.join(d, "e.json"); json.dump(r, open(rp, "w")); json.dump(e, open(ep, "w")); return subprocess.run([sys.executable, "-B", os.path.join(ROOT, "tools/r70_candidate_receipt.py"), "verify-strict", rp, b.j, b.c, ep], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(cli(b.receipt, self.expected()).returncode, 0); bad = copy.deepcopy(b.receipt); bad["argv"] = ["x"]; self.assertEqual(cli(bad, self.expected()).returncode, 1)
        absent = "ab" * 20; r, j, c = self.sets(head=absent); rp = os.path.join(d, "r2.json"); json.dump(r, open(rp, "w")); ep = os.path.join(d, "e2.json"); json.dump(self.expected(head=absent, tree="cd" * 20), open(ep, "w"))
        self.assertEqual(subprocess.run([sys.executable, "-B", os.path.join(ROOT, "tools/r70_candidate_receipt.py"), "verify-strict", rp, j, c, ep], capture_output=True, text=True, cwd=ROOT).returncode, 3)
    def test_7_historical_receipts_stay_readable_only_through_the_explicit_legacy_functions(self):
        old = os.path.join(ROOT, "tools/evidence/r83_candidate_receipt.json")
        if not os.path.exists(old): self.skipTest("historical receipt absent")
        r = json.load(open(old)); self.assertIn("test_files", r)                                                                                                       # R83 format: has the keys, is read by verify_with_limits explicitly (not re-verified here: its head is a past commit)
        legacy_fmt = {k: v for k, v in r.items() if k not in ("test_files", "argv")}; res = RC.verify_strict(legacy_fmt, self.B.j, self.B.c, expected=self.expected())
        self.assertEqual(res["status"], RC.FAILED); self.assertTrue(any("historical format is not accepted" in p for p in res["problems"]))
if __name__ == "__main__": unittest.main()
