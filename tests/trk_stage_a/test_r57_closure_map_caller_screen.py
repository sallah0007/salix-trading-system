"""R57 closure-map caller screen (13 Dec amendment). Pins: (1) no vacuous success: an input set with no graph module is never REACHED; the real A07-1 (out-of-graph tool) and A07-2 (documents plus the candidate tool) are typed
as such; (2) the screen's reach equals the independent import-graph helper used by the integration ledger; (3) regeneration parity of the committed CSV; (4) the counts the register states equal the CSV; (5) the
production-binding fact the screen depends on (non-test code constructs TrackerPipeline once, in simulation, and never Composition). SYNTHETIC; a static screen is evidence about call sites, never about invocation."""
import ast, csv, importlib.util, json, pathlib, re, subprocess, sys, unittest, collections
ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("cm13", str(ROOT / "tools" / "r57_closure_map.py")); CM = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(CM)
import os; os.chdir(ROOT)
FILES = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=ROOT).stdout.split("\n")
REACHED, MOD_OF, KIND = CM.screen(FILES)
CSV = ROOT / "docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv"
ROWS = {r["row"]: r for r in csv.DictReader(open(CSV))}

class NoVacuousSuccess(unittest.TestCase):
    def rs(self, paths, unres=()): return CM.row_screen(list(paths), list(unres), REACHED, MOD_OF, KIND)
    def test_no_input_is_NO_PATH_and_no_evidence_not_reached(self):
        self.assertEqual(self.rs([])[:3], ("NO_PATH", "NO_GRAPH_MODULE", "NO_EVIDENCE"))
    def test_documents_only_tools_only_mixed_and_unresolved_only_are_distinguished_and_never_REACHED(self):
        self.assertEqual(self.rs(["docs/a.md"])[:3], ("DOCUMENT", "NO_GRAPH_MODULE", "DOCUMENTARY_ONLY"))
        self.assertEqual(self.rs(["tools/x.py"])[:3], ("OUT_OF_GRAPH_TOOL", "NO_GRAPH_MODULE", "OUT_OF_GRAPH_ONLY"))
        self.assertEqual(self.rs(["docs/a.md", "tools/x.py"])[:3], ("DOCUMENT+OUT_OF_GRAPH_TOOL", "NO_GRAPH_MODULE", "MIXED_NO_GRAPH_MODULE:DOCUMENT+OUT_OF_GRAPH_TOOL"))
        pk, rch, cls, _ = self.rs([], ["gateway/dependency_resolution.py"])
        self.assertEqual((pk, rch), ("UNRESOLVED", "NO_GRAPH_MODULE")); self.assertTrue(cls.startswith("MIXED_NO_GRAPH_MODULE"))
        for paths in ([], ["docs/a.md"], ["tools/x.py"]): self.assertNotEqual(self.rs(paths)[1], "REACHED")
    def test_graph_modules_are_typed_reached_partial_and_not_reached(self):
        entry, never = "stage_a/tracker/pipeline.py", "stage_a/tracker/duplicate_advisory.py"
        self.assertIn(MOD_OF[entry], REACHED); self.assertNotIn(MOD_OF[never], REACHED)          # controls with a known answer in each direction
        self.assertEqual(self.rs([entry])[1], "REACHED"); self.assertEqual(self.rs([never])[1], "NOT_REACHED"); self.assertEqual(self.rs([entry, never])[1], "PARTIAL")
        self.assertEqual(self.rs([entry, "tools/x.py"])[0], "GRAPH_MODULE+OUT_OF_GRAPH_TOOL")          # a tool next to a graph module does not hide or replace it
    def test_the_real_A07_rows(self):
        a1, a2 = ROWS["A07-1"], ROWS["A07-2"]
        self.assertEqual((a1["path_kind_13dec"], a1["graph_reach_13dec"], a1["caller_class_13dec"]), ("OUT_OF_GRAPH_TOOL", "NO_GRAPH_MODULE", "OUT_OF_GRAPH_ONLY"))
        self.assertEqual((a2["path_kind_13dec"], a2["graph_reach_13dec"]), ("DOCUMENT+OUT_OF_GRAPH_TOOL", "NO_GRAPH_MODULE")); self.assertNotEqual(a2["graph_reach_13dec"], "REACHED")
        self.assertIn("tools/r57_r06_pa_edit.py", a2["code_paths_at_head"]); self.assertIn("tests/trk_stage_a/test_r57_r06_pa_edit.py", a2["test_files_at_head"])
        self.assertIn("LIMITS", a2["caller_evidence_13dec"]); self.assertIn("1 skipped", a2["test_receipt_13dec"])          # the real-bytes skip is stated, not hidden
    def test_every_row_has_a_typed_value_in_every_new_column(self):
        for k, r in ROWS.items():
            for c in ("path_kind_13dec", "graph_reach_13dec", "caller_screen_13dec", "caller_class_13dec", "caller_evidence_13dec", "inspection_basis_13dec", "test_receipt_13dec", "remaining_work_13dec", "lanes_13dec"): self.assertTrue(r[c], (k, c))
            self.assertFalse(r["caller_class_13dec"].startswith("MIXED_OR_UNTYPED"), k)
            if r["graph_reach_13dec"] == "REACHED": self.assertEqual(r["path_kind_13dec"].count("GRAPH_MODULE") >= 1, True, k)

class Semantics(unittest.TestCase):
    def test_reach_equals_the_independent_import_graph_helper(self):
        from tests.trk_stage_a.integration_reach import reachable
        self.assertEqual({m for m in REACHED if m.startswith("stage_a")}, reachable(CM.ENTRY_MODULES))
    def test_the_committed_csv_is_the_generator_output_for_every_column(self):
        out = CM.main(write=False)
        self.assertEqual([o["row"] for o in out], list(ROWS)); self.assertEqual(len(out), 62); self.assertEqual(len(set(ROWS)), 62)
        for o in out: self.assertEqual({k: str(v) for k, v in o.items()}, ROWS[o["row"]], o["row"])
    def test_register_counts_equal_the_csv(self):
        reg = (ROOT / "docs/closeout/TRK-STAGE-A-APPROVAL-AND-CURRENTNESS.md").read_text()
        for col in ("graph_reach_13dec", "caller_class_13dec"):
            for val, n in collections.Counter(r[col] for r in ROWS.values()).items(): self.assertIn("%s %d" % (val, n), reg, (col, val, n))
    def test_receipts_have_no_recorded_failure_and_every_collected_pointer_is_covered(self):
        rc = json.load(open(ROOT / "tools/r57_row_receipts_13dec.json"))
        self.assertEqual(sum(v["failed"] for v in rc["files"].values()), 0)
        for r in ROWS.values():
            for t in [x for x in r["test_files_at_head"].split(";") if x]:
                if "mutation_sweep" in t or t.endswith("sweep_harness.py") or not t.endswith(".py"): self.assertIn("NOT_A_COLLECTED_TEST_FILE", r["test_receipt_13dec"], t)
                else: self.assertIn(t, rc["files"], t)

class ProductionBinding(unittest.TestCase):
    def test_non_test_code_constructs_the_pipeline_once_in_simulation_and_never_the_composition(self):
        found = {"TrackerPipeline": [], "Composition": []}
        for f in FILES:
            if not f.endswith(".py") or f.startswith("tests/"): continue
            for n in ast.walk(ast.parse(open(ROOT / f).read())):
                if isinstance(n, ast.Call):
                    nm = n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "")
                    if nm in found and not f.endswith(("tracker/pipeline.py", "tracker/composition.py")): found[nm].append((f, any(k.arg == "simulation" and getattr(k.value, "value", None) is True for k in n.keywords)))
        self.assertEqual(found["Composition"], [])
        self.assertEqual(found["TrackerPipeline"], [("stage_a/ops/separated_handlers.py", True)])
if __name__ == "__main__": unittest.main()
