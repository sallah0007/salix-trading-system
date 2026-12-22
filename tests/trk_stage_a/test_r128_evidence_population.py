"""R128 item 5 (CODER_AUTHORED_EXECUTION; evidence tooling; `qualified` False). Reproduced on 1adc85a9 (TB74 and own reruns): in a CONSISTENT disposable subset (rebuilt receipt + junit + collect that omit the R126 news and wire tests, or the single backup test) `verify_candidate` accepted the receipt, because the required list named only 8 files and the generic `verify` named none. Root cause: the expected population was never derived independently; every check compared the evidence to itself. Prior blind spot: the R127 test removed one file from a fixed list, never a file outside that list, and never rebuilt a consistent subset. Repair: `expected_population()` re-collects the selected tests from the real tree; `verify_candidate`, `verify-full` and the default CLI verifier require receipt, collect file and junit identities to equal it, and `build` refuses a collect file that differs."""
import os, shutil, tempfile, unittest, xml.etree.ElementTree as ET, sys, subprocess, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import r70_candidate_receipt as RC
def junit_for(ids, path):
    root = ET.Element("testsuites"); ts = ET.SubElement(root, "testsuite", tests=str(len(ids)), failures="0", errors="0", skipped="0")
    for i in ids:
        parts = i.split("::"); mod = parts[0][:-3].replace("/", "."); cls = ".".join([mod] + parts[1:-1]); ET.SubElement(ts, "testcase", classname=cls, name=parts[-1])
    ET.ElementTree(root).write(path)
class Population(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(); cls.full = RC.expected_population()
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.d, ignore_errors=True)
    def evidence(self, ids, name):
        j, c = os.path.join(self.d, name + ".xml"), os.path.join(self.d, name + ".txt"); junit_for(ids, j); open(c, "w").write("\n".join(ids) + "\n"); r = RC.build("1" * 40, j, c); return r, j, c
    def probs(self, r, j, c, **k): return RC.verify_with_limits(r, j, c, git=False, **k)[0]
    def test_1_the_complete_consistent_population_has_no_population_problem(self):
        r, j, c = self.evidence(self.full, "full"); self.assertEqual([p for p in self.probs(r, j, c, exact=True) if "population" in p or "collect file" in p], [])
    def test_2_a_consistent_subset_without_the_news_and_wire_tests_or_the_backup_test_is_refused_exactly_and_passed_without_the_check(self):
        for name, drop in (("news", lambda i: "test_r126_news_scenario" in i or "test_r126_wire" in i), ("backup", lambda i: i.endswith("::test_8_a_backup_carries_the_digest_and_two_fresh_processes_agree") or "test_8_" in i and "tick_journal" in i)):
            ids = [i for i in self.full if not drop(i)]; self.assertLess(len(ids), len(self.full), name); r, j, c = self.evidence(ids, name)
            self.assertEqual([p for p in self.probs(r, j, c) if "population" in p or "collect file" in p], [], name + ": the old generic path accepted the subset (the blind spot)")
            got = self.probs(r, j, c, exact=True); self.assertTrue(any(p.startswith("receipt population differs from the independently collected") for p in got), (name, got)); self.assertTrue(any(p.startswith("collect file differs from the independently collected") for p in got), (name, got))
    def test_3_an_extra_identity_or_a_junit_that_differs_from_the_collection_is_refused(self):
        r, j, c = self.evidence(self.full + ["tests/trk_stage_a/test_r999_ghost.py::Ghost::test_1"], "extra"); self.assertTrue(any("independently collected" in p for p in self.probs(r, j, c, exact=True)))
    def test_4_the_build_command_refuses_a_collect_file_that_is_not_the_independent_population(self):
        ids = self.full[:-3]; j, c = os.path.join(self.d, "b.xml"), os.path.join(self.d, "b.txt"); junit_for(ids, j); open(c, "w").write("\n".join(ids) + "\n")
        p = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "tools/r70_candidate_receipt.py"), "build", "1" * 40, j, c], cwd=ROOT, capture_output=True, text=True); self.assertEqual(p.returncode, 1); self.assertIn("independently collected", p.stdout)
    def test_5_the_required_file_list_names_the_r128_and_news_files(self):
        for f in ("tests/trk_stage_a/test_r126_news_scenario.py", "tests/trk_stage_a/test_r128_storage.py", "tests/trk_stage_a/test_r128_reproof_binding.py"): self.assertIn(f, RC.REQUIRED_TEST_FILES)
if __name__ == "__main__": unittest.main()
