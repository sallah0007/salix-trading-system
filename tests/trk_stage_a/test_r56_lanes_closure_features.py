"""TR-13 walk gap: lanes.closure_features' own fail-closed walk (unresolved / misbound / cycle) asserted directly, with a
positive control. Mutant note: removing the cycle refusal makes the walk non-terminating (timeout class, not an assertion kill)."""
import unittest
from stage_a.errors import Refusal
from stage_a.fw.lanes import ConsumerManifest as M, closure_features as CF

def code(fn, *a):
    try: fn(*a)
    except Refusal as e: return e.code
    return None

class ClosureFeaturesFailClosed(unittest.TestCase):
    def test_unresolved_ancestor_refuses_at_any_depth(self):
        g = {"c": M("c", "FW", (b"a",), derived_from="gone"), "d": M("d", "FW", (b"b",), derived_from="c")}
        self.assertEqual(code(CF, g["c"], g), "DERIVED_FROM_UNRESOLVED")
        self.assertEqual(code(CF, g["d"], g), "DERIVED_FROM_UNRESOLVED")

    def test_misbound_ancestor_refuses(self):
        g = {"c": M("c", "FW", (b"a",), derived_from="p"), "p": M("other", "FW", (b"b",))}
        self.assertEqual(code(CF, g["c"], g), "GRAPH_KEY_MISMATCH")

    def test_cycle_refuses(self):
        g = {"a": M("a", "FW", (), derived_from="b"), "b": M("b", "FW", (), derived_from="a")}
        self.assertEqual(code(CF, g["a"], g), "DERIVATION_CYCLE")

    def test_positive_control_resolved_chain_returns_union(self):
        g = {"p": M("p", "FW", (b"x",), artifact_closure_features=(b"z",)), "c": M("c", "FW", (b"y",), derived_from="p")}
        self.assertEqual(CF(g["c"], g), {b"x", b"y", b"z"})
