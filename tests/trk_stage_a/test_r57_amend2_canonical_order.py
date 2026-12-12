"""R57 amendment 2, item 5: the independent verifier enforces the EXISTING canonical array orders of a STORED manifest (inputs and declarations sorted, nodes by id, fit_refs by generation) and preserves semantic operand order. No new grammar. Candidate/SIM only."""
import copy, unittest
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker.verification.independent_traversal import stored_structure_violations
from .test_r57_composer_verifier_profiles import minimal, store_and_verify, H64

def two_inputs():
    m = minimal(); m["inputs"] = ["x", "y"]; m["nodes"] = [{"id": "a", "op": "input", "name": "x"}, {"id": "b", "op": "input", "name": "y"}, {"id": "c", "op": "sub", "args": ["a", "b"]}]; m["declared_opcodes"] = ["input", "sub"]; m["declared_capabilities"] = ["ARITH_BINARY64", "INPUT_SERIES"]; return m
def checks(r): return {c[0] for c in r.checks if not c[1]}

class Order(unittest.TestCase):
    def fails(self, m, name):
        r = store_and_verify(m); self.assertNotEqual(r.status, "PASS", name); self.assertIn("stored_structure_valid", checks(r), name); return stored_structure_violations(m)
    def test_canonical_control_and_producer_normalized_form_pass(self):
        for m in (minimal(), two_inputs(), Manifest.from_dict(two_inputs()).data): self.assertEqual(store_and_verify(copy.deepcopy(m)).status, "PASS"); self.assertEqual(stored_structure_violations(m), [])
    def test_reversed_nodes_are_refused_though_the_producer_would_normalize_them(self):
        m = minimal(); m["nodes"].reverse(); self.assertEqual(Manifest.from_dict(copy.deepcopy(m)).data, Manifest.from_dict(minimal()).data); self.assertEqual(self.fails(m, "nodes"), ["NODES_NOT_CANONICAL_ORDER"])
    def test_fit_generation_2_prepended_before_1_is_refused(self):
        m = minimal(); m["fit_refs"].insert(0, {"generation": 2, "ref_hash": "b" * 64}); self.assertEqual(Manifest.from_dict(copy.deepcopy(m)).data["fit_refs"][0]["generation"], 1); self.assertEqual(self.fails(m, "fit"), ["FIT_REFS_NOT_CANONICAL_ORDER"])
        ok = minimal(); ok["fit_refs"].append({"generation": 2, "ref_hash": "b" * 64}); self.assertEqual(stored_structure_violations(ok), [])           # control: the same two refs in canonical order
    def test_inputs_and_declarations_out_of_order_are_refused(self):
        m = two_inputs(); m["inputs"].reverse(); self.assertEqual(self.fails(m, "inputs"), ["INPUTS_NOT_CANONICAL_ORDER"])
        m = minimal(); m["declared_opcodes"].reverse(); self.assertEqual(self.fails(m, "opcodes"), ["DECLARATION_NOT_CANONICAL_ORDER:declared_opcodes"])
        m = minimal(); m["declared_capabilities"].reverse(); self.assertEqual(self.fails(m, "caps"), ["DECLARATION_NOT_CANONICAL_ORDER:declared_capabilities"])
    def test_semantic_operand_order_is_preserved_and_never_sorted(self):
        m = two_inputs(); m["nodes"][2]["args"] = ["b", "a"]; self.assertEqual(stored_structure_violations(m), []); r = store_and_verify(m); self.assertEqual(r.status, "PASS")                  # sub(b, a) is a different VALID program, not a non-canonical one
        self.assertNotEqual(store_and_verify(two_inputs()).result_hash, r.result_hash)
    def test_combined_disorder_reports_each_defect_and_malformed_lists_never_raise(self):
        m = two_inputs(); m["inputs"].reverse(); m["nodes"].reverse(); self.assertEqual(sorted(stored_structure_violations(m)), ["INPUTS_NOT_CANONICAL_ORDER", "NODES_NOT_CANONICAL_ORDER"])
        for bad in ({"inputs": [3, "x"], "nodes": [None, {"id": 5}], "fit_refs": [None], "declared_opcodes": [1, "a"]},): self.assertIsInstance(stored_structure_violations(dict(minimal(), **bad)), list)
if __name__ == "__main__": unittest.main()
