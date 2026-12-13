"""R57 closure map: every code/test pointer in the machine-readable companion exists at HEAD, the inventory equals the 62-row queue, and no pointer column is truncated.

Pointer existence only: it says nothing about whether a pointed test passes or qualifies anything (CI is not a status promotion). CODER_AUTHORED_EXECUTION.
"""
import csv
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CSV = ROOT / "docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv"
QUEUE = ROOT / "docs/closeout/TRK-STAGE-A-R57-COMPONENT-QUEUE-62.csv"
POINTER_COLUMNS = ("code_paths_at_head", "test_files_at_head")


def tracked():
    return set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n"))


def check(rows, files, queue_ids):
    """Return a list of defects; empty means the map is consistent."""
    bad = []
    if [r["row"] for r in rows] != queue_ids:
        bad.append("inventory differs from the queue rows")
    for r in rows:
        for col in POINTER_COLUMNS:
            for p in filter(None, r[col].split(";")):
                if p not in files:
                    bad.append("%s %s: %s not at HEAD" % (r["row"], col, p))
        for col, v in r.items():
            if col in ("queue_current_status_8Dec_history", "queue_status_history"):
                continue   # historical queue text is preserved verbatim, including its own wording
            if "..." in v or "…" in v:
                bad.append("%s %s contains an ellipsis" % (r["row"], col))
        if r["implemented_candidate_subparts_present"] not in ("YES", "PORTS_ONLY", "CANDIDATE_ONLY", "UNPOINTED", "NONE"):
            bad.append("%s bad class" % r["row"])
    return bad


class Pointers(unittest.TestCase):
    def setUp(self):
        self.rows = list(csv.DictReader(open(CSV)))
        self.files = tracked()
        self.ids = [r["row"] for r in list(csv.DictReader(open(QUEUE)))[:62]]

    def test_the_map_is_consistent_at_head(self):
        self.assertEqual(len(self.rows), 62)
        self.assertEqual(check(self.rows, self.files, self.ids), [])

    def test_csv_equals_its_generator(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("r57_closure_map", ROOT / "tools/r57_closure_map.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        import os
        cwd = os.getcwd(); os.chdir(ROOT)
        try:
            fresh = mod.main(write=False)
        finally:
            os.chdir(cwd)
        self.assertEqual([dict(r) for r in self.rows], [{k: v for k, v in r.items()} for r in fresh])

    def test_the_checker_can_fail(self):
        # negative controls: a missing file, a dropped row and an ellipsis are each detected
        bad = [dict(r) for r in self.rows]; bad[0] = dict(bad[0], code_paths_at_head="stage_a/not_a_file.py")
        self.assertTrue(any("not at HEAD" in d for d in check(bad, self.files, self.ids)))
        self.assertTrue(any("inventory" in d for d in check(self.rows[1:], self.files, self.ids)))
        bad = [dict(r) for r in self.rows]; bad[1] = dict(bad[1], missing_input_or_decision_summary="supply the layout ...")
        self.assertTrue(any("ellipsis" in d for d in check(bad, self.files, self.ids)))

    def test_rows_the_previous_map_got_wrong_now_point_at_their_evidence(self):
        by = {r["row"]: r for r in self.rows}
        self.assertIn("tests/trk_stage_a/test_r57_b04_admission_battery.py", by["B04"]["test_files_at_head"])
        self.assertIn("stage_a/tracker/duplicate_advisory.py", by["B08"]["code_paths_at_head"])
        self.assertIn("stage_a/gateway/settlement_certification.py", by["D16"]["code_paths_at_head"])
        self.assertIn("tests/trk_stage_a/test_r57_d16_gateway_certified.py", by["D16"]["test_files_at_head"])
        self.assertIn("stage_a/tracker/request_classification_source.py", by["TR-06"]["code_paths_at_head"])
        self.assertIn("stage_a/gateway/v038.py", by["D11"]["code_paths_at_head"])
        self.assertEqual(by["D12'"]["hold_source_decision"], "Y")   # the undefined new-request trigger stays a source hold


if __name__ == "__main__":
    unittest.main()
