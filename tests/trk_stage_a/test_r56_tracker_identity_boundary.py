"""R56: E-03 decision clause (Build Plan, Drive 1CVUUPJ4...): the existing tracker_identity package is preserved and imported by Stage A adapters; tracker_identity does NOT import stage_a.
Checks: (1) static AST over EVERY tracker_identity module (module-level and function-level imports, plus importlib/__import__ string use); (2) runtime: a fresh interpreter importing tracker_identity loads no stage_a module;
(3) the adapters named in the tree really import it; (4) synthetic violations prove the checker can fail. Import-level only; it does not prove behaviour of the preserved package is unchanged (the existing tests/test_* identity suites do that)."""
import ast, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
def refs_stage_a(src):
    bad = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import): bad += [a.name for a in n.names if a.name.split(".")[0] == "stage_a"]
        elif isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "stage_a": bad.append(n.module)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.split(".")[0] == "stage_a" and "." in n.value: bad.append("STR:" + n.value)     # importlib.import_module("stage_a....")
    return bad
class Boundary(unittest.TestCase):
    def test_no_tracker_identity_module_references_stage_a(self):
        mods = sorted((ROOT / "tracker_identity").glob("*.py")); self.assertGreaterEqual(len(mods), 14)
        for p in mods: self.assertEqual(refs_stage_a(p.read_text()), [], p.name)
    def test_runtime_import_loads_no_stage_a(self):
        r = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import tracker_identity; print(sorted(m for m in sys.modules if m.split('.')[0]=='stage_a'))" % str(ROOT)], capture_output=True, text=True, cwd=str(ROOT)); self.assertEqual((r.returncode, r.stdout.strip()), (0, "[]"), r.stderr[-300:])
    def test_stage_a_adapters_import_the_preserved_package(self):
        for rel in ("stage_a/tracker/quant_intake_adapter.py", "stage_a/tracker/pipeline.py", "stage_a/tracker/terminal_identity.py"):
            self.assertTrue(any(isinstance(n, (ast.Import, ast.ImportFrom)) and ((getattr(n, "module", None) or "").split(".")[0] == "tracker_identity" or any(a.name.split(".")[0] == "tracker_identity" for a in n.names)) for n in ast.walk(ast.parse((ROOT / rel).read_text()))), rel)
    def test_the_checker_can_fail(self):
        for src in ("import stage_a.errors", "from stage_a.tracker import x", "def f():\n    from stage_a import y", "import importlib\nimportlib.import_module('stage_a.errors')"): self.assertTrue(refs_stage_a(src), src)
        self.assertEqual(refs_stage_a("import json\nfrom .store import x"), [])
