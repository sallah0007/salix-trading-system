import ast, os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def imports(pkg):
    out = set()
    for dp, _, fs in os.walk(os.path.join(ROOT, pkg)):
        for f in fs:
            if f.endswith(".py"):
                with open(os.path.join(dp, f)) as fh:
                    for n in ast.walk(ast.parse(fh.read())):
                        if isinstance(n, ast.Import):
                            out.update(a.name.split(".")[0] for a in n.names)
                        elif isinstance(n, ast.ImportFrom) and n.level == 0:
                            out.add((n.module or "").split(".")[0])
    return out

def dynamic_imports(src):
    """Names of dynamic-import calls (`__import__`, `importlib.import_module`, `import_module`) in source text: the static import scan above cannot see them. R56 D9 control."""
    out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call):
            f = n.func; nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if nm in ("__import__", "import_module"): out.append(nm)
    return out
def lower_layer_dynamic_imports():
    found = []
    for pkg in ("tracker_identity", "tracker_component"):
        for dp, _, fs in os.walk(os.path.join(ROOT, pkg)):
            for f in fs:
                if f.endswith(".py"):
                    with open(os.path.join(dp, f)) as fh: found += [(f, x) for x in dynamic_imports(fh.read())]
    return found

class DependencyDirection(unittest.TestCase):
    def test_the_dynamic_import_detector_can_fail_and_the_lower_layers_make_no_dynamic_import_calls(self):
        self.assertEqual(dynamic_imports("import importlib\nimportlib.import_module('stage_a')"), ["import_module"]); self.assertEqual(dynamic_imports("__import__('stage_a')"), ["__import__"]); self.assertEqual(dynamic_imports("x = 1"), [])
        self.assertEqual(lower_layer_dynamic_imports(), [])      # bounded static scan of these two packages only; stage_a's own supplied-spec `importlib.import_module` (ops/worker_child, separated_row_handlers) is a disclosed runtime-profile loader, not scanned for direction
    def test_baseline_and_component_layers_never_import_stage_a(self):
        for pkg in ("tracker_identity", "tracker_component"):
            self.assertNotIn("stage_a", imports(pkg), pkg)
    def test_stage_a_depends_only_on_tracker_layers_and_stdlib(self):
        allowed_third = {"tracker_identity", "tracker_component", "stage_a"}
        import sys
        for m in imports("stage_a"):
            if m and m not in allowed_third:
                self.assertIn(m, sys.stdlib_module_names, "non-stdlib dependency %s" % m)
    def test_stage_a_does_not_reference_salix_ai_or_engine(self):
        for dp, _, fs in os.walk(os.path.join(ROOT, "stage_a")):
            for f in fs:
                if f.endswith(".py"):
                    with open(os.path.join(dp, f)) as fh:
                        t = fh.read().lower()
                    for bad in ("salix_ai", "salix-ai", "gateway_client", "requests", "urllib"):
                        self.assertNotIn(bad, t, "%s mentions %s" % (f, bad))

if __name__ == "__main__":
    unittest.main()
