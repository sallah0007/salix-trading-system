"""R57 closure-map caller screen (13 Dec amendment). Pins: (1) no vacuous success: an input set with no graph module is never REACHED; the real A07-1 (out-of-graph tool) and A07-2 (documents plus the candidate tool) are typed
as such; (2) the screen's reach equals the independent import-graph helper used by the integration ledger; (3) regeneration parity of the committed CSV; (4) the counts the register states equal the CSV; (5) the
production-binding fact the screen depends on (non-test code constructs TrackerPipeline once, in simulation, and never Composition). SYNTHETIC; a static screen is evidence about call sites, never about invocation."""
import ast, csv, importlib.util, json, pathlib, re, subprocess, sys, unittest, collections
ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("cm13", str(ROOT / "tools" / "r57_closure_map.py")); CM = importlib.util.module_from_spec(spec); spec.loader.exec_module(CM)      # R58: no argv or cwd side effect: the tool anchors every path at its own repository root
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
    def test_every_generated_markdown_row_is_in_the_committed_closure_map_document(self):
        md = (ROOT / "docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.md").read_text(); rows = [l for l in CM.md_table(CM.main(write=False)).splitlines() if l.startswith("| ") and not l.startswith("| Row") and not l.startswith("|---")]
        self.assertEqual(len(rows), 62)
        for l in rows: self.assertIn(l, md, l[:40])
    def test_register_counts_equal_the_csv(self):
        reg = (ROOT / "docs/closeout/TRK-STAGE-A-APPROVAL-AND-CURRENTNESS.md").read_text()
        for col in ("graph_reach_13dec", "caller_class_13dec"):
            for val, n in collections.Counter(r[col] for r in ROWS.values()).items(): self.assertIn("%s %d" % (val, n), reg, (col, val, n))
    def test_receipts_have_no_recorded_failure_and_every_collected_pointer_has_at_least_one_passed_test(self):
        rc = json.load(open(ROOT / "tools/r57_row_receipts_13dec.json"))
        self.assertEqual(sum(v["failed"] for v in rc["files"].values()), 0)
        for r in ROWS.values():
            for t in [x for x in r["test_files_at_head"].split(";") if x]:
                if "mutation_sweep" in t or t.endswith("sweep_harness.py") or not t.endswith(".py"): self.assertIn("NOT_A_COLLECTED_TEST_FILE", r["test_receipt_13dec"], t)
                else:
                    self.assertIn(t, rc["files"], t); self.assertGreaterEqual(rc["files"][t]["passed"], 1, "a zero-passed file is not evidence: " + t)       # presence alone is not a receipt
    def test_the_symbol_trace_csv_is_the_generator_output_and_ties_every_owning_path_to_its_rows(self):
        import tools.r57_symbol_trace  # noqa: F401  (import must work without any cwd or argv assumption)
        sym = list(csv.DictReader(open(ROOT / "docs/closeout/TRK-STAGE-A-R57-SYMBOL-TRACE.csv"))); paths = {x for r in ROWS.values() for x in r["code_paths_at_head"].split(";") if x and x.startswith(("stage_a/", "tracker_component/"))}
        self.assertTrue({s["owning_path"] for s in sym} <= paths and {s["owning_path"] for s in sym}); self.assertTrue(all(s["rows"] for s in sym))
        for r in ROWS.values(): self.assertTrue(r["symbol_trace_13dec"] and r["named_symbols_13dec"], r["row"])
    def test_a_module_that_is_merely_referenced_is_not_labelled_disconnected_and_firm_negatives_come_from_named_symbols(self):
        self.assertNotIn("DISCONNECTED", {r["caller_class_13dec"] for r in ROWS.values() if r["inspection_basis_13dec"] != "HAND_INSPECTED_13DEC"})
        # core.accept_finding: no call of the name in any non-test file.  core.admit_observation: since R86 the ONLY non-test callers are the opt-in
        # isolated SIM candidate modules (sim_assembly + its vendored synthetic fixtures); never a production caller (partition proved in the construction-site test)
        self.assertEqual(ROWS["B22"]["caller_class_13dec"], "NAMED_SYMBOLS_NO_NON_TEST_CALLER"); self.assertIn("0 non-test caller file(s)", ROWS["B22"]["named_symbols_13dec"])
        self.assertEqual(ROWS["B01"]["caller_class_13dec"], "RUNTIME_ENTRY_CALL_SITE_PARTIAL"); self.assertIn("3 non-test caller file(s) (sim_assembly.py,fx_r24_core.py,fx_r80_s0_observation_composition.py)", ROWS["B01"]["named_symbols_13dec"])
        self.assertEqual(ROWS["B01"]["inspection_basis_13dec"], "AST_SCREEN_PLUS_SYMBOL_TRACE_13DEC")
    def test_no_row_says_untyped_and_the_A07_2_wiring_is_typed(self):
        for k, r in ROWS.items(): self.assertNotIn("untyped", r["remaining_work_13dec"].lower(), k); self.assertNotIn("MIXED_OR_UNTYPED", r["remaining_work_13dec"], k)
        self.assertIn("proposal-only candidate tool", ROWS["A07-2"]["remaining_work_13dec"])
    def test_TR13_names_the_desk_registration_correlation_and_H3_paths(self):
        cp, tf = ROWS["TR-13"]["code_paths_at_head"], ROWS["TR-13"]["test_files_at_head"]
        for p in ("stage_a/fw/outcome_desk.py", "stage_a/gateway/h1_record.py", "stage_a/gateway/outcome_series.py", "stage_a/gateway/binding_registry.py", "stage_a/gateway/exact_content.py"): self.assertIn(p, cp)
        for t in ("test_r58_exact_content_pins.py", "test_r28_h3.py", "test_r55_h1_binding_immutable.py"): self.assertIn(t, tf)
        self.assertEqual(ROWS["TR-13"]["caller_class_13dec"], "INJECTED_UNBOUND")

class ProductionBinding(unittest.TestCase):
    """Pins ONLY what PRODUCTION_BINDING asserts, by AST over every tracked non-test .py file (stage_a, tracker_component, tools, anything outside tests/), resolving import aliases and module attributes:
    (1) `Composition` is never constructed; (2) `TrackerPipeline` is constructed exactly once, with EXACTLY the keywords store/claims/journals/clock/events/simulation=True (so no optional port, in particular no classification_source, is ever bound);
    (3) the instance is used only through `_accept` (`run`, `accept_and_publish` and every other method are never called on it); (4) no non-test code reaches either class by getattr/importlib/__import__ string dispatch."""
    CLASSES = {"TrackerPipeline": "stage_a.tracker.pipeline", "Composition": "stage_a.tracker.composition"}
    @classmethod
    def sites(cls, files=None, read=lambda f: open(ROOT / f).read()):
        out = {k: [] for k in cls.CLASSES}; dyn = []
        for f in (FILES if files is None else files):
            if not f.endswith(".py") or f.startswith("tests/"): continue
            t = ast.parse(read(f)); names, mods = {}, {}
            for n in ast.walk(t):
                if isinstance(n, ast.ImportFrom) and n.module is not None:
                    for a in n.names:
                        if a.name in cls.CLASSES: names[a.asname or a.name] = a.name
                        if a.name in ("composition", "pipeline"): mods[a.asname or a.name] = a.name
                elif isinstance(n, ast.Import):
                    for a in n.names:
                        if a.name.endswith((".composition", ".pipeline")): mods[a.asname or a.name.split(".")[0]] = a.name.rsplit(".", 1)[1]
            for n in ast.walk(t):
                if isinstance(n, ast.Call):
                    fn = n.func; hit = None
                    if isinstance(fn, ast.Name) and (fn.id in names): hit = names[fn.id]
                    elif isinstance(fn, ast.Name) and fn.id in cls.CLASSES: hit = fn.id
                    elif isinstance(fn, ast.Attribute) and fn.attr in cls.CLASSES: hit = fn.attr
                    if hit and not f.endswith(("tracker/pipeline.py", "tracker/composition.py")): out[hit].append((f, sorted(k.arg or "**" for k in n.keywords), len(n.args), next((getattr(k.value, "value", None) for k in n.keywords if k.arg == "simulation"), None)))
                    if isinstance(fn, ast.Name) and fn.id in ("getattr", "__import__", "import_module") or isinstance(fn, ast.Attribute) and fn.attr == "import_module":
                        if any(isinstance(a, ast.Constant) and isinstance(a.value, str) and any(x in a.value for x in ("TrackerPipeline", "Composition", "tracker.pipeline", "tracker.composition")) for a in n.args): dyn.append(f)
        return out, dyn
    def test_composition_is_never_constructed_and_the_pipeline_once_with_exactly_the_stated_keywords(self):
        out, dyn = self.sites()
        cand = lambda rows: [r for r in rows if r[0].startswith("stage_a/candidate_s3a/")]; prod = lambda rows: [r for r in rows if not r[0].startswith("stage_a/candidate_s3a/")]
        self.assertEqual(prod(out["Composition"]), []); self.assertEqual(dyn, [])                                                                          # PRODUCTION code (every module outside the isolated candidate package) never constructs a Composition
        self.assertEqual(prod(out["TrackerPipeline"]), [("stage_a/ops/separated_handlers.py", ["claims", "clock", "events", "journals", "simulation", "store"], 0, True)])
        self.assertEqual([r[0] for r in cand(out["Composition"])], ["stage_a/candidate_s3a/sim_assembly.py", "stage_a/candidate_s3a/sim_feed.py", "stage_a/candidate_s3a/sim_ml_feed.py"])        # R95 (2026-12-16): the separate opt-in ML-only SIM Feed is a third construction site of the same kind (isolated candidate package, synthetic, imported by no default module). R86: the other construction sites are the two opt-in SIM assemblies (isolated candidate package; no default module imports them; synthetic)
        self.assertEqual([r[0] for r in cand(out["TrackerPipeline"])], ["stage_a/candidate_s3a/sim_fixtures/fx_fixtures.py"])                              # the vendored SYNTHETIC rig
    def test_the_constructed_pipeline_is_only_driven_through_accept(self):
        t = ast.parse(open(ROOT / "stage_a/ops/separated_handlers.py").read()); fn = next(n for n in ast.walk(t) if isinstance(n, ast.FunctionDef) and any(isinstance(c, ast.Call) and getattr(c.func, "id", "") == "TrackerPipeline" for c in ast.walk(n)))
        var = next(a.targets[0].id for a in ast.walk(fn) if isinstance(a, ast.Assign) and isinstance(a.value, ast.Call) and getattr(a.value.func, "id", "") == "TrackerPipeline")
        used = {c.func.attr for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name) and c.func.value.id == var}
        self.assertEqual(used, {"_accept"})
    def test_the_detector_can_fail_aliased_attribute_extra_keyword_and_dynamic_constructions_are_seen(self):
        src = {"stage_a/x.py": "from ..tracker.composition import Composition as C\nC(gateway=1)\n", "stage_a/y.py": "from stage_a.tracker import composition as cm\ncm.Composition()\n",
               "stage_a/z.py": "from ..tracker.pipeline import TrackerPipeline as TP\nTP(store=1, simulation=True, classification_source=2)\n", "stage_a/w.py": "import importlib\nimportlib.import_module('stage_a.tracker.composition')\ngetattr(m, 'Composition')\n"}
        out, dyn = self.sites(list(src), read=lambda f: src[f])
        self.assertEqual([x[0] for x in out["Composition"]], ["stage_a/x.py", "stage_a/y.py"]); self.assertIn("classification_source", out["TrackerPipeline"][0][1]); self.assertEqual(sorted(set(dyn)), ["stage_a/w.py"])
if __name__ == "__main__": unittest.main()
