"""R84 item 6 (SIM; CODER_AUTHORED_EXECUTION): (a) structure consistency of fixed vector/matrix operands, (b) golden-corpus assurance is separate from supplied-test PASS, (c) corpus identity/dict-order determinism, (d) the Manager's d1110577 determinant bytes reproduced and reconciled with the R82/R83 control, (e) the structure failure branch. No governed certificate, class or digest changes."""
import struct, unittest
from stage_a.errors import Refusal
from stage_a.composer.expression import sqe_opset as O, typed_shapes as TS
from stage_a.candidate_s3a import scalar as Z, structure as S, sim_golden as G
from stage_a.tracker import typed_program_runtime as TR
from . import test_r70_candidate_adapter as T70
from .test_r76_wire_declaration import IN
from .test_r82_structure_intent import det_prog, NAMES

CEIL = dict(MAX_VECTOR_LENGTH=8, MAX_REDUCTION_LENGTH=8, MAX_MATRIX_ROWS=8, MAX_MATRIX_COLS=8, MAX_BRANCH_COUNT=8)
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class Short(list):
    def __iter__(self): return iter(self[:1])
class Long(list):
    def __len__(self): return 99
class Shape(unittest.TestCase):
    def test_1_inconsistent_containers_are_refused_before_any_computation(self):
        x = Short([2., 3.]); y = [5., 7.]
        for f in (lambda: O.fixed_sum(x, 2, CEIL), lambda: O.fixed_dot(x, y, 2, CEIL), lambda: O.fixed_dot(y, x, 2, CEIL), lambda: O.vector_elementwise("ADD", x, y, 2, CEIL), lambda: O.vector_elementwise("ADD", y, x, 2, CEIL)): self.assertEqual(code(f), "SHAPE_CONTAINER_NOT_EXACT")
        self.assertEqual(code(O.matrix_elementwise, "ADD", [Short([1., 2.])], [[3., 4.]], (1, 2), CEIL), "SHAPE_CONTAINER_NOT_EXACT"); self.assertEqual(code(O.matrix_elementwise, "ADD", Short([[1., 2.]]), [[3., 4.]], (1, 2), CEIL), "SHAPE_CONTAINER_NOT_EXACT")
        self.assertEqual(code(O.fixed_sum, Long([1., 2.]), 2, CEIL), "SHAPE_CONTAINER_NOT_EXACT")
    def test_2_valid_callers_are_unchanged_lists_tuples_and_wrong_lengths_still_mismatch(self):
        self.assertEqual(O.fixed_sum([2., 3.], 2, CEIL), 5.0); self.assertEqual(O.fixed_sum((2., 3.), 2, CEIL), 5.0); self.assertEqual(O.fixed_dot([2., 3.], (5., 7.), 2, CEIL), 31.0)
        self.assertEqual(O.vector_elementwise("ADD", [2., 3.], [5., 7.], 2, CEIL), (7.0, 10.0)); self.assertEqual(O.matrix_elementwise("ADD", [[1., 2.]], ((3., 4.),), (1, 2), CEIL), ((4.0, 6.0),))
        self.assertEqual(code(O.fixed_sum, [1.], 2, CEIL), "SHAPE_MISMATCH"); self.assertEqual(code(O.vector_elementwise, "ADD", [1.], [1., 2.], 2, CEIL), "SHAPE_MISMATCH"); self.assertEqual(code(O.matrix_elementwise, "ADD", [[1.]], [[1., 2.]], (1, 2), CEIL), "SHAPE_MISMATCH")
    def test_3_typed_intake_refuses_inconsistent_vector_and_matrix_data_and_keeps_valid_ones(self):
        self.assertEqual(code(TS.Typed, "FIXED_VECTOR_BINARY64", (2,), Short([2., 3.])), "SHAPE_MISMATCH"); self.assertEqual(code(TS.Typed, "FIXED_MATRIX_BINARY64", (1, 2), [Short([2., 3.])]), "SHAPE_MISMATCH")
        self.assertEqual(code(TS.Typed, "FIXED_MATRIX_BINARY64", (1, 2), Short([[2., 3.]])), "SHAPE_MISMATCH")
        self.assertEqual(TS.Typed("FIXED_VECTOR_BINARY64", (2,), [2., 3.]).data, (2.0, 3.0)); self.assertEqual(TS.Typed("FIXED_MATRIX_BINARY64", (1, 2), ((2., 3.),)).data, ((2.0, 3.0),))
        self.assertEqual(TS.fixed_sum(TS.Typed("FIXED_VECTOR_BINARY64", (2,), [2., 3.])).data, 5.0)

def vec(i, cat, op="ADD", a=None, b=2.0): a = float(i + 1) if a is None else a; return {"id": "V%d" % i, "category": cat, "inputs": {"op": op, "a": a, "b": b}, "expect": ("OK", struct.pack(">d", a + b))}
CATS = ("boundary", "signed_zero", "subnormal", "overflow", "domain_failure")
def corpus(spread=True): return [vec(i, CATS[i % 5], a=(float(i + 1) if spread else 2.0)) for i in range(7)]
def impl_a(inp): return struct.pack(">d", inp["a"] + inp["b"])
def impl_b(inp):
    r = inp["a"] + inp["b"]; return struct.pack(">d", r)
def mut_sub(inp): return struct.pack(">d", inp["a"] - inp["b"])
def mut_mul(inp): return struct.pack(">d", inp["a"] * inp["b"])
class Golden(unittest.TestCase):
    def test_4_baseline_a_replaced_corpus_with_the_same_labels_still_passes_the_gate_and_the_new_assurance_holds_it(self):
        orig = corpus(); replaced = [dict(v, inputs=dict(v["inputs"], a=float(i + 1) + 0.5), expect=("OK", struct.pack(">d", float(i + 1) + 0.5 + 2.0))) for i, v in enumerate(orig)]
        self.assertEqual([v["id"] for v in orig], [v["id"] for v in replaced]); self.assertEqual(TR.golden_vector_gate(orig, impl_a, impl_b)[0], TR.PASS); self.assertEqual(TR.golden_vector_gate(replaced, impl_a, impl_b)[0], TR.PASS)       # REPRODUCED (historical): both PASS
        e1, e2 = TR.golden_corpus_evidence(orig, impl_a, impl_b), TR.golden_corpus_evidence(replaced, impl_a, impl_b); self.assertEqual((e1["gate_status"], e2["gate_status"]), (TR.PASS, TR.PASS)); self.assertNotEqual(e1["corpus_identity"], e2["corpus_identity"])
        want = e1["corpus_identity"]; a = G.assurance(orig, impl_a, impl_b, expected_identity=want, mutants=(mut_sub, mut_mul)); self.assertTrue(a["assured"], a["reasons"]); self.assertIn("NOT_THE_GOVERNED_CERTIFICATE", a["labels"])
        b = G.assurance(replaced, impl_a, impl_b, expected_identity=want, mutants=(mut_sub, mut_mul)); self.assertEqual((b["assured"], b["reasons"]), (False, ("CORPUS_IDENTITY_DIFFERS_FROM_EXPECTED",)))
    def test_5_without_an_independent_identity_or_a_mutant_the_supplied_pass_is_not_assurance(self):
        c = corpus(); ident = TR.golden_corpus_evidence(c, impl_a, impl_b)["corpus_identity"]
        self.assertEqual(G.assurance(c, impl_a, impl_b, mutants=(mut_sub,))["reasons"], ("EXPECTED_CORPUS_IDENTITY_NOT_SUPPLIED",)); self.assertEqual(G.assurance(c, impl_a, impl_b, expected_identity=ident)["reasons"], ("NO_SEMANTIC_MUTANTS_SUPPLIED",))
        self.assertEqual(G.assurance(c, impl_a, impl_b, expected_identity=ident, mutants=[])["reasons"], ("NO_SEMANTIC_MUTANTS_SUPPLIED",)); self.assertEqual(G.assurance(c, impl_a, impl_b, expected_identity=ident, mutants=mut_sub)["reasons"], ("NO_SEMANTIC_MUTANTS_SUPPLIED",))
    def test_6_a_corpus_that_a_wrong_implementation_also_passes_has_no_semantic_coverage(self):
        weak = corpus(spread=False); ident = TR.golden_corpus_evidence(weak, impl_a, impl_b)["corpus_identity"]                                                              # every case is ADD(2, 2): MUL(2,2) == ADD(2,2)
        self.assertEqual(TR.golden_vector_gate(weak, mut_mul, impl_b)[0], TR.PASS)                                                                                            # the wrong implementation PASSES the weak corpus
        r = G.assurance(weak, impl_a, impl_b, expected_identity=ident, mutants=(mut_sub, mut_mul)); self.assertFalse(r["assured"]); self.assertTrue(any(w.startswith("MUTANT_SURVIVED:1") for w in r["reasons"])); self.assertTrue(any(w.startswith("CATEGORIES_SHARE_ONE_EXAMPLE") for w in r["reasons"]))
        good = corpus(); gi = TR.golden_corpus_evidence(good, impl_a, impl_b)["corpus_identity"]; self.assertTrue(G.assurance(good, impl_a, impl_b, expected_identity=gi, mutants=(mut_sub, mut_mul))["assured"])
    def test_7_gate_failure_and_missing_categories_hold_the_assurance(self):
        c = corpus(); ident = TR.golden_corpus_evidence(c, impl_a, impl_b)["corpus_identity"]; bad = lambda inp: struct.pack(">d", 0.0)
        self.assertTrue(G.assurance(c, bad, impl_b, expected_identity=ident, mutants=(mut_sub,))["reasons"][0].startswith("GATE_NOT_PASS")); self.assertTrue(G.assurance(c[:3], impl_a, impl_b, expected_identity=ident, mutants=(mut_sub,))["reasons"][0].startswith("GATE_NOT_PASS:HELD"))
class Determinism(unittest.TestCase):
    def test_8_a_huge_integer_keeps_its_digest_and_earlier_identities_are_unchanged(self):
        big = [{"id": 10 ** 4500, "category": "boundary", "inputs": {"a": 1.0}, "expect": ("OK", b"x")}]; ev = TR.golden_corpus_evidence(big, impl_a, impl_b); self.assertIsNotNone(ev["corpus_identity"])           # BASELINE: None (the decimal digit limit)
        self.assertEqual(TR._typed_bytes(7), b"I7;"); self.assertEqual(TR._typed_bytes(-5), b"I-5;"); self.assertEqual(TR._typed_bytes(10 ** 4500)[:2], b"IX"); self.assertNotEqual(TR._typed_bytes(10 ** 4500), TR._typed_bytes(10 ** 4500 + 1))
    def test_9_dict_insertion_order_is_invisible_to_the_implementation_for_one_corpus_identity(self):
        seen = {"A": [], "B": []}
        def wa(inp): seen["A"].append(tuple(inp)); return struct.pack(">d", inp["a"] + inp["b"])
        def wb(inp): seen["B"].append(tuple(inp)); return struct.pack(">d", inp["b"] + inp["a"])
        v1 = corpus(); v2 = [dict(v, inputs={k: v["inputs"][k] for k in reversed(list(v["inputs"]))}) for v in v1]; self.assertNotEqual([tuple(v["inputs"]) for v in v1], [tuple(v["inputs"]) for v in v2])
        e1 = TR.golden_corpus_evidence(v1, wa, wb); first = (list(seen["A"]), list(seen["B"])); seen["A"].clear(); seen["B"].clear(); e2 = TR.golden_corpus_evidence(v2, wa, wb); self.assertEqual((e1["gate_status"], e1["corpus_identity"]), (e2["gate_status"], e2["corpus_identity"])); self.assertEqual(e1["gate_status"], TR.PASS)
        self.assertEqual(first, (seen["A"], seen["B"])); self.assertEqual(set(seen["A"]), {("a", "b", "op")})                                                                           # the callbacks observe ONE canonical key order whatever the insertion order
class Structure(unittest.TestCase):
    def test_10_the_manager_determinant_bytes_reproduce_and_the_difference_from_the_r82_control_is_the_node_ids(self):
        names = ["m11", "m12", "m21", "m22"]; nodes = [IN(n, n) for n in names] + [{"id": "left", "op": "mul", "args": ["m11", "m22"]}, {"id": "right", "op": "mul", "args": ["m12", "m21"]}, {"id": "det", "op": "sub", "args": ["left", "right"]}]
        pb = Z.encode_program({"inputs": names, "nodes": nodes, "output": "det", "fit_refs": []})
        import hashlib; self.assertEqual((len(pb), hashlib.sha256(pb).hexdigest(), Z.program_digest_of_bytes(pb)[1]), (236, "d901b004a3fda45dc2cec168e29209b282f688484f2caaa145aa886e68fd8543", "d1110577fd3865623e8197d177336e00f7f454c5666f61778785a59f359b307f"))
        r = S.probe_determinant(pb, T70.META); self.assertEqual((r["determinant_like"], r["assignment"]), (True, {"m11": 0, "m12": 1, "m21": 2, "m22": 3}))
        ctl = det_prog(); self.assertEqual((len(ctl), Z.program_digest_of_bytes(ctl)[1][:8]), (210, "b1fa1149")); self.assertEqual(NAMES, tuple(names))                         # same four input NAMES, different NODE ids (i0..i3, a, b, o): different bytes, different digest, same structure
        self.assertNotEqual(Z.program_digest_of_bytes(ctl)[1], Z.program_digest_of_bytes(pb)[1]); self.assertTrue(S.probe_determinant(ctl, T70.META)["determinant_like"])
    def test_11_the_sub_manifest_failure_branch_has_no_inducing_input_found_in_this_battery(self):
        base = Z.decode_program(det_prog()); tried = 0
        for fr in ([], [{"generation": 1, "ref_hash": "01" * 32}], [{"generation": 1, "ref_hash": "01" * 32}, {"generation": 2, "ref_hash": "02" * 32}]):
            q = dict(base); q["fit_refs"] = fr; r = S.probe_determinant(Z.encode_program(q), T70.META); self.assertTrue(r["determinant_like"]); tried += 1                     # fit refs are dropped from the pruned sub-manifest without failing
        self.assertEqual(tried, 3)                                                                                                                                                  # branch `CAND_STRUCTURE_ANALYSIS_FAILED_HELD` for sub-manifest/evaluation errors: NOT reached by any program the whole-program validation admits (disclosed: a surviving mutation)
if __name__ == "__main__": unittest.main()
