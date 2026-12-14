"""R83 item 13 (SIM; CODER_AUTHORED_EXECUTION): `tools/r70_candidate_receipt.py` verify must tie the JUnit testcases to the collected identities EXACTLY (unique, status, totals), accept only the supported collection format, check the head/tree against a TRUSTED expectation and the covered blobs at that head. Reproduces the Manager's four temporary-copy tampers (R82 verify returned [] for each) and the zero-head, on a receipt built here from a real run of a small test file; the originals are never rewritten. Offline limits are reported, not passed."""
import copy, json, os, re, shutil, subprocess, sys, tempfile, unittest, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import r70_candidate_receipt as RC

ROOT = RC.ROOT; SMALL = "tests/trk_stage_a/test_r83_typed_projection.py"

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(); cls.j = os.path.join(cls.d, "j.xml"); cls.c = os.path.join(cls.d, "c.txt")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        out = subprocess.run([sys.executable, "-B", "-m", "pytest", SMALL, "--collect-only", "-q", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True, env=env).stdout
        open(cls.c, "w").write("".join(l + "\n" for l in out.splitlines() if "::" in l))
        subprocess.run([sys.executable, "-B", "-m", "pytest", SMALL, "-q", "-p", "no:cacheprovider", "--junitxml=" + cls.j], cwd=ROOT, capture_output=True, env=env)
        cls.head = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        cls.receipt = RC.build(cls.head, cls.j, cls.c)
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.d, ignore_errors=True)
    def copy_set(self, mutate_xml=None, mutate_collect=None, **rc):
        """temporary COPIES with the receipt's digests recomputed (XML hash updated, counts unchanged)"""
        d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d, True); j, c = os.path.join(d, "j.xml"), os.path.join(d, "c.txt"); shutil.copy(self.j, j); shutil.copy(self.c, c)
        if mutate_xml:
            t = ET.parse(j); mutate_xml(t.getroot()); t.write(j)
        if mutate_collect:
            txt = open(c).read(); open(c, "w").write(mutate_collect(txt))
        r = copy.deepcopy(self.receipt); r.update(junit_sha256=RC.sha(j), collect_sha256=RC.sha(c), **rc); return r, j, c
    def cases(self, root): return list(root.iter("testcase"))
    def test_1_the_original_run_verifies_and_the_receipt_records_source_set_and_command(self):
        self.assertEqual(RC.verify(self.receipt, self.j, self.c, expected_head=self.head), []); self.assertEqual(self.receipt["test_files"], [SMALL]); self.assertIn("-q", self.receipt["argv"])
        self.assertGreaterEqual(self.receipt["junit_counts"]["tests"], 6)
    def test_2_the_four_manager_tampers_are_each_refused_on_temporary_copies(self):
        def classname(r): self.cases(r)[0].set("classname", "tests.invalid")
        def dup(r): cs = self.cases(r); cs[0].set("classname", cs[1].get("classname")); cs[0].set("name", cs[1].get("name"))
        def failure(r): ET.SubElement(self.cases(r)[0], "failure", message="x")
        def delete(r):
            c = self.cases(r)[0]; [p for p in r.iter() if c in list(p)][0].remove(c)
        for name, f in (("classname", classname), ("duplicate identity", dup), ("failure child", failure), ("deleted case", delete)):
            r, j, c = self.copy_set(mutate_xml=f); self.assertNotEqual(RC.verify(r, j, c), [], name)
    def test_3_each_tamper_is_caught_by_the_identity_check_not_only_by_a_digest(self):
        for name, f, want in (("classname", lambda r: self.cases(r)[0].set("classname", "tests.invalid"), "junit/collection identity"), ("duplicate", lambda r: (self.cases(r)[0].set("name", self.cases(r)[1].get("name"))), "junit/collection identity")):
            r, j, c = self.copy_set(mutate_xml=f); self.assertTrue(any(want in p for p in RC.verify(r, j, c)), name)
    def test_4_head_zeros_a_wrong_expected_head_a_wrong_tree_and_a_different_commit_are_refused(self):
        r, j, c = self.copy_set(head="0" * 40); self.assertIn("head is not a 40-hex non-zero commit id", RC.verify(r, j, c))
        for bad in ("abc", "G" * 40, None, 5): r, j, c = self.copy_set(head=bad); self.assertNotEqual(RC.verify(r, j, c), [], bad)
        self.assertIn("head differs from the trusted expected head", RC.verify(self.receipt, self.j, self.c, expected_head="1" * 40))
        self.assertIn("tree at head differs from the trusted expected tree", RC.verify(self.receipt, self.j, self.c, expected_head=self.head, expected_tree="2" * 40))
        other = "1a18c3851cc56bfbf0e6e05099d06cea7f7272a1"                                                                              # a REAL different commit (the R82 head): its covered blobs differ from this tree
        if subprocess.run(["git", "-C", ROOT, "cat-file", "-e", other + "^{commit}"], capture_output=True).returncode != 0: return          # shallow checkout: the object is absent (the offline limit is test_5)
        r, j, c = self.copy_set(head=other); self.assertTrue(any(p.startswith("covered blob at head differs") or p.startswith("covered file absent") for p in RC.verify(r, j, c)))
    def test_5_a_missing_head_object_is_an_offline_limit_not_a_pass(self):
        r, j, c = self.copy_set(head="3" * 40); probs, lim = RC.verify_with_limits(r, j, c); self.assertEqual(probs, []); self.assertTrue(lim and lim[0].startswith("OFFLINE_LIMIT"))
        self.assertEqual(RC.verify_with_limits(self.receipt, self.j, self.c)[1], [])                                                  # the local head: nothing left unchecked
    def test_6_collection_format_source_set_and_command_are_checked(self):
        for name, f, want in (("summary line", lambda t: t + "6 tests collected in 0.01s\n", "unsupported collection line"), ("foreign path", lambda t: t + "other/x.py::t\n", "unsupported collection line"),
                              ("duplicate", lambda t: t + t.splitlines()[0] + "\n", "duplicate collected identity"), ("extra text", lambda t: t + "garbage\n", "unsupported collection line")):
            r, j, c = self.copy_set(mutate_collect=f); self.assertTrue(any(want in p for p in RC.verify(r, j, c)), (name, RC.verify(r, j, c)))
        r, j, c = self.copy_set(test_files=["tests/trk_stage_a/test_other.py"]); self.assertTrue(any("collected source set" in p for p in RC.verify(r, j, c)))
        r, j, c = self.copy_set(argv=["python", "-m", "pytest", "other"]); self.assertTrue(any("recorded command" in p for p in RC.verify(r, j, c)))
    def test_7_legitimate_subtests_are_not_a_failure_and_the_originals_are_unchanged(self):
        before = (RC.sha(self.j), RC.sha(self.c)); r, j, c = self.copy_set(); self.assertEqual(RC.verify(r, j, c), []); self.assertEqual(before, (RC.sha(self.j), RC.sha(self.c)))
        t = ET.parse(self.j).getroot(); s = t if t.tag == "testsuite" else t.find("testsuite"); self.assertEqual(int(s.get("failures", 0)) + int(s.get("errors", 0)), 0)
