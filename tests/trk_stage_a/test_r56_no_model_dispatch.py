"""R56 (Parent V1.2 p587-588 / p466-469): shared Tracker/Gateway/FW/ML code must not dispatch on MODEL_PROFILE_ID or a model name; the Tracker asks whether the output matches the frozen manifest, never 'is this GARCH/EWMA/Kalman'. Static AST scan of every stage_a module: `model_profile_id` may appear only in the three files that ENCODE/HASH the manifest field (no branch on its value), and no identifier or string constant may name a model family. The scanner is itself falsified below on synthetic dispatch code. Scope: a CURATED STATIC NAMING CHECK only. The three encoder files are EXEMPT from model_profile_id inspection entirely (a synthetic `if m.model_profile_id == 'x'` inside an allowed encoder passes), and it cannot see dispatch through computed names. It is a Coder constraint, NOT a semantic proof of Parent p587 no-dispatch and NOT a source norm banning all names. Clears no gate."""
import ast, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2] / "stage_a"
ENCODERS = {"schema/objects.py", "schema/independent.py", "tracker/typed_manifest_store.py"}
FAMILIES = {"garch", "ewma", "kalman"}
def _tokens(s): return {t.lower() for t in re.findall(r"[A-Za-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", str(s)))}
def scan(src, rel):
    bad = []; tree = ast.parse(src)
    for n in ast.walk(tree):
        names = []
        if isinstance(n, ast.Name): names.append(n.id)
        elif isinstance(n, ast.Attribute): names.append(n.attr)
        elif isinstance(n, ast.arg): names.append(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)): names.append(n.name)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 80 and not n.value.startswith(" "): names.append(n.value)
        for x in names:
            if x.lower() in ("model_profile_id",) and rel not in ENCODERS: bad.append((rel, getattr(n, "lineno", 0), "model_profile_id outside the encoders"))
            if _tokens(x) & FAMILIES: bad.append((rel, getattr(n, "lineno", 0), "model family named: " + x))
    return bad
class NoModelDispatch(unittest.TestCase):
    def test_no_shared_module_names_a_model_family_or_reads_model_profile_id_outside_the_encoders(self):
        bad = []
        for p in sorted(ROOT.rglob("*.py")): bad += scan(p.read_text(), str(p.relative_to(ROOT)))
        self.assertEqual(bad, [])
    def test_the_scanner_can_fail(self):
        self.assertTrue(scan("def f(m):\n    if m.model_profile_id == 'x': return 1\n", "tracker/core.py"))
        self.assertTrue(scan("def garch_step(x): return x\n", "tracker/core.py")); self.assertTrue(scan("K = 'EWMA'\n", "gateway/x.py")); self.assertTrue(scan("class KalmanFilter: pass\n", "ml/x.py"))
        self.assertEqual(scan("x = m.model_profile_id\n", "schema/objects.py"), []); self.assertEqual(scan("class FeatureViewManifest: pass\n", "ml/x.py"), [])      # camel-case word boundary: 'ViewManifest' is not 'ewma'
