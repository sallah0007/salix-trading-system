"""R115 item 6 (CODER_AUTHORED_EXECUTION; `qualified` False): the 62-row reconciliation tool derives, per row, whether the named code and test paths are tracked files, which tracked tests text-scan to a row that names none, and why a row with no code or no test has none. It DECIDES nothing; a gap is reported, never counted as covered."""
import csv, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools"))
import r115_row_reconcile as RR
def row(**k): d = {c: "" for c in ("row", "finish_trace_disposition", "implemented_candidate_subparts_present", "code_paths_at_head", "test_files_at_head", "unresolved_symbol_files", "hold_source_decision", "hold_operational_qualification", "hold_manager_act", "hold_owner_appointment")}; d.update(k); return d
class Pure(unittest.TestCase):
    FILES = {"stage_a/x/mod_a.py", "tests/t_a.py", "tests/t_b.py", "stage_a/y/mod_c.py"}
    def rd(self, p): return {"tests/t_a.py": "import mod_a", "tests/t_b.py": "x = 1"}[p]
    def one(self, **k): return RR.reconcile([row(row="R", **k)], self.FILES, self.rd)[0]
    def test_1_each_disposition(self):
        self.assertEqual(self.one(code_paths_at_head="stage_a/x/mod_a.py", test_files_at_head="tests/t_a.py")["disposition"], "CODE_AND_TESTS")
        x = self.one(code_paths_at_head="stage_a/x/mod_a.py"); self.assertEqual((x["disposition"], x["scanned_tests"], x["scanned_examples"]), ("CODE_WITH_TEXT_SCAN_TESTS", 1, "tests/t_a.py"))
        self.assertEqual(self.one(code_paths_at_head="stage_a/y/mod_c.py")["disposition"], "CODE_NO_TEST_FOUND")
        self.assertEqual(self.one(test_files_at_head="tests/t_a.py")["disposition"], "NO_CODE_TESTS_ONLY"); self.assertEqual(self.one()["disposition"], "NO_CODE_NO_TEST")
    def test_2_a_pointer_to_a_file_that_is_not_tracked_is_broken(self):
        self.assertEqual(self.one(code_paths_at_head="stage_a/x/gone.py", test_files_at_head="tests/t_a.py")["disposition"], "BROKEN_POINTER"); self.assertEqual(self.one(code_paths_at_head="stage_a/x/mod_a.py", test_files_at_head="tests/gone.py")["missing_tests"], "tests/gone.py")
    def test_3_an_unresolved_symbol_file_is_resolved_only_by_a_tracked_file_of_that_stem(self):
        self.assertEqual(self.one(unresolved_symbol_files="gateway/zzz.py")["unresolved"], "gateway/zzz.py=>NO_TRACKED_FILE"); self.assertEqual(self.one(unresolved_symbol_files="gateway/mod_c.py")["unresolved"], "gateway/mod_c.py=>stage_a/y/mod_c.py")
    def test_4_holds_are_read_from_the_row(self):
        self.assertEqual(self.one(hold_source_decision="Y", hold_manager_act="Y")["holds"], "SM"); self.assertEqual(self.one()["holds"], "-")
class Repo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(csv.DictReader(open(RR.MAP))); cls.res = {x["row"]: x for x in RR.reconcile(cls.rows, RR.tracked(), lambda p: (RR.ROOT / p).read_text(errors="replace"))}
    def test_5_all_62_rows_are_reconciled_individually_and_none_has_a_broken_pointer(self):
        self.assertEqual(len(self.res), 62); self.assertEqual(len({r["row"] for r in self.rows}), 62); self.assertEqual([k for k, x in self.res.items() if x["disposition"] == "BROKEN_POINTER"], [])
    def test_6_the_rows_with_no_test_and_the_rows_with_no_code_are_exactly_these(self):
        no_test = sorted(k for k, x in self.res.items() if x["tests"] == 0); no_code = sorted(k for k, x in self.res.items() if x["code"] == 0)
        self.assertEqual(no_test, ["A07-3", "A07-4", "B24", "D12", "D3"]); self.assertEqual(no_code, ["A07-3", "A07-4", "B24", "D12", "D17", "D18", "D5", "D7", "D9"])
        self.assertEqual((self.res["D3"]["disposition"], self.res["D3"]["scanned_tests"] > 0), ("CODE_WITH_TEXT_SCAN_TESTS", True), "D3 names code but no test; tracked tests import it (text scan, not a verification claim)")
    def test_7_the_one_unresolved_symbol_file_is_tr10_and_it_is_not_a_tracked_file(self):
        self.assertEqual({k: x["unresolved"] for k, x in self.res.items() if x["unresolved"] != "-"}, {"TR-10": "gateway/dependency_resolution.py=>NO_TRACKED_FILE"})
