"""R56: E-03 'MODULE OWNERSHIP CLARIFICATION' (Build Plan, Drive 1CVUUPJ4...; cited by section name, no copy): the Tracker verifier modules must not import Composer evaluator/canonical-encoding/hash-composition modules, materializer implementations, or the shared storage byte_primitives. Static AST check over the real tree plus synthetic violations proving the checker can fail. Import-level independence only: it does NOT prove semantic independence of the verifier's logic."""
import ast, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]; VER = ROOT / "stage_a" / "tracker" / "verification"
ALLOWED_OUTSIDE = {"stage_a.errors"}
def absolute_imports(src, pkg="stage_a.tracker.verification"):
    out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import): out += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            base = n.module or ""
            if n.level: parts = pkg.split(".")[: len(pkg.split(".")) - (n.level - 1)]; base = ".".join(parts + ([base] if base else []))
            out.append(base); out += [base + "." + a.name for a in n.names]      # `from x import y` may import submodule x.y
    return out
def violations(src):
    bad = []
    for i in absolute_imports(src):
        if i.startswith("stage_a") and not i.startswith("stage_a.tracker.verification") and not any(i == a or i.startswith(a + ".") for a in ALLOWED_OUTSIDE): bad.append(i)
        elif i.startswith(("stage_a.composer", "stage_a.tracker.materialization", "stage_a.storage")): bad.append(i)
    return sorted(set(bad))
class Independence(unittest.TestCase):
    def test_real_verifier_modules_import_nothing_from_composer_materializer_or_storage(self):
        mods = sorted(VER.glob("*.py")); self.assertGreaterEqual(len(mods), 7)
        for p in mods: self.assertEqual(violations(p.read_text()), [], p.name)
    def test_the_checker_can_fail(self):
        for src in ("from stage_a.composer.expression import evaluator", "from ...composer.expression.hashing import x", "import stage_a.storage.byte_primitives", "from ..materialization import stateful_materializer", "from ...storage.byte_primitives import canonical_bytes", "from ...gateway import contracts"):
            self.assertTrue(violations(src), src)
        self.assertEqual(violations("from ...errors import Refusal\nfrom .independent_hashing import _h\nimport hashlib"), [])
