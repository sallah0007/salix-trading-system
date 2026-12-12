"""Checks the vector-to-test manifest against the specification table and against the real test files (every named test must exist), and the A4 wording corrections."""
import ast, os, re, unittest
from tests.trk_stage_a import r57_registry_candidate_vector_manifest as M

HERE = os.path.dirname(__file__); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SPEC = os.path.join(ROOT, "docs", "closeout", "TRK-STAGE-A-R57-REGISTRY-CONTRACT-CANDIDATE.md")
MAP_MD = os.path.join(ROOT, "docs", "closeout", "TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.md")

def spec_ids():
    t = open(SPEC, encoding="utf-8").read(); sec = t[t.index("## 12."):t.index("## 13.")]
    return re.findall(r"^\| ((?:V|W|X|Y|F)-\d+[a-d]?) \|", sec, re.M)

def defined_tests(fname):
    tree = ast.parse(open(os.path.join(HERE, fname), encoding="utf-8").read()); out = set()
    for n in tree.body:
        if isinstance(n, ast.FunctionDef): out.add((None, n.name))
        if isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, ast.FunctionDef): out.add((n.name, m.name))
    return out

def exists(ref):
    parts = ref.split("::"); f = parts[0]; cls, name = (None, parts[1]) if len(parts) == 2 else (parts[1], parts[2])
    return os.path.exists(os.path.join(HERE, f)) and (cls, name) in defined_tests(f)

class Manifest(unittest.TestCase):
    def test_manifest_covers_exactly_the_86_spec_vectors(self):
        ids = spec_ids(); self.assertEqual(len(ids), 86); self.assertEqual(len(set(ids)), 86); self.assertEqual(sorted(ids), sorted(M.M))
        by = {p: sum(1 for i in ids if i.startswith(p)) for p in "VWXYF"}; self.assertEqual(by, {"V": 20, "W": 13, "X": 14, "Y": 33, "F": 6})
    def test_every_named_test_exists(self):
        for vid, (status, refs, held) in M.M.items():
            for ref in refs: self.assertTrue(exists(ref), (vid, ref))
        for k, ref in M.A_CONTROLS.items(): self.assertTrue(exists(ref), (k, ref))
    def test_statuses_are_consistent_with_their_evidence(self):
        for vid, (status, refs, held) in M.M.items():
            self.assertIn(status, (M.NEW, M.LEG, M.PART, M.HELD), vid)
            if status in (M.NEW, M.LEG): self.assertTrue(refs and held is None, vid)
            if status == M.PART: self.assertTrue(refs and held and len(held) > 20, vid)                        # the held remainder must be named, precisely
            if status == M.HELD: self.assertTrue(not refs and held and len(held) > 20, vid)
    def test_the_checker_can_fail(self):
        self.assertFalse(exists("test_r57_registry_candidate_codec.py::Primitives::test_this_does_not_exist")); self.assertFalse(exists("no_such_file.py::x")); self.assertNotIn("V-99", spec_ids())
    def test_counts_are_computed_not_asserted_by_hand(self):
        c = {}
        for s, _, _ in M.M.values(): c[s] = c.get(s, 0) + 1
        self.assertEqual(sum(c.values()), 86); self.assertEqual(c, EXPECTED_COUNTS)
    def test_new_status_never_names_a_held_dependency(self):
        for vid, (status, refs, held) in M.M.items():
            if status == M.NEW: self.assertIsNone(held, vid)

EXPECTED_COUNTS = {"EXECUTED_NEW": 38, "EXECUTED_LEGACY": 8, "PARTIAL": 20, "HELD": 20}                                # computed from the manifest at authoring time; changing a status must change this on purpose

class SweepExpectations(unittest.TestCase):
    def test_every_mutation_names_intended_tests_that_exist(self):
        import importlib; sw = importlib.import_module("tests.trk_stage_a.mutation_sweep_r57_registry_candidate")
        names = set()
        for f in sw.TESTS: names |= {n for _, n in defined_tests(f)}
        self.assertGreaterEqual(len(sw.M), 68)
        for name, path, old, new, expected in sw.M:
            self.assertTrue(expected, name); self.assertNotEqual(old, new, name)
            for e in expected: self.assertTrue(any(e in n for n in names), (name, e))
    def test_the_sweep_classifier_can_fail(self):
        import importlib; sw = importlib.import_module("tests.trk_stage_a.mutation_sweep_r57_registry_candidate")
        self.assertEqual(sw.classify(["test_a"], 0, [], []), "SURVIVED")
        self.assertEqual(sw.classify(["test_a"], 2, [], []), "INFRA")                      # collection/internal error is not a catch
        self.assertEqual(sw.classify(["test_a"], 1, ["f.py::C::test_other"], ["ERROR x"]), "INFRA")
        self.assertEqual(sw.classify(["test_a"], 1, ["f.py::C::test_other"], []), "CAUGHT_OTHER")
        self.assertEqual(sw.classify(["test_a"], 1, ["f.py::C::test_a_x"], []), "CAUGHT_INTENDED")

class SpecAndMapWording(unittest.TestCase):
    def test_closure_map_labels_and_pointer(self):
        spec = open(SPEC, encoding="utf-8").read(); mp = open(MAP_MD, encoding="utf-8").read()
        self.assertNotRegex(spec, r"TRACKER-CLOSURE-MAP\.md`, section 8\b"); self.assertRegex(spec, r"TRACKER-CLOSURE-MAP\.md`, section 9\b")
        self.assertNotIn("code-complete", mp.lower())
        self.assertIn("PORTS_ONLY", mp); self.assertRegex(mp, r"ports and synthetic doubles")
    def test_spec_states_fork_before_stale_and_no_ancestry_claim(self):
        spec = open(SPEC, encoding="utf-8").read()
        for needle in ("before choosing STALE", "neither establishes ancestry", "BASIS_FORK", "Hash recomputation is **not** authentication", "canonical content-request bytes"): self.assertIn(needle, spec, needle)
        self.assertNotIn("canonical_request_bytes", spec)

if __name__ == "__main__": unittest.main()
