"""R76 track 2: INDEPENDENT candidate wire-declaration check (stage_a/candidate_s3a/scalar.check_wire_declaration + certify/run wiring). Distinct from the Composer-internal enum-name checks (which include input/const).
CANDIDATE ONLY: unadopted, unqualified; no governed code is invented (CAND_WIRE_* are candidate codes). SIM fixtures; CODER_AUTHORED_EXECUTION."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import scalar as Z, adapter as A
from stage_a.composer.expression import evaluator as EV
from . import test_r70_candidate_adapter as T, r70_fixtures as X

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def prog(nodes, out, ins=("x", "y")): return Z.encode_program({"inputs": list(ins), "nodes": nodes, "output": out, "fit_refs": []})
IN = lambda i, n: {"id": i, "op": "input", "name": n}
CN = {"id": "c0", "op": "const", "value": "0000000000000000"}
def run(pb=None, wire=None, mapping=None, series=None, **kw):
    pb = pb or T.PB; m = Z.to_manifest(Z.decode_program(pb), T.META)
    return A.run_candidate_program(pb, T.META, series or {"x": [0.0, 2.0, -1.0], "y": [1.0, 4.0, 3.0]}, kw.get("decl", T.decl(m)), "ceil-syn-1", X.SYN_CEIL, ("SCALAR_CLOSED_FORM_RATIO",), wire, mapping)

class Wire(unittest.TestCase):
    def test_bytes_extraction_excludes_input_and_constant_and_the_existing_program_reads_4_13_15(self):
        self.assertEqual(Z.wire_operator_codes(T.PB), [4, 13, 15])
        m = Z.to_manifest(Z.decode_program(T.PB), T.META); self.assertEqual(m.data["declared_opcodes"], ["const", "div", "gt", "input", "select"])      # the Composer-internal names DO include the leaves: two different declarations
    def test_positive_path_verified_and_both_checks_ran(self):
        r = run(wire=[4, 13, 15]); self.assertEqual((r["values"], r["wire_declaration"]), ([0.0, 2.0, 0.0], "VERIFIED_AGAINST_BYTES"))
        self.assertEqual(run()["wire_declaration"], "NOT_SUPPLIED")                                    # default behaviour unchanged and visibly unverified
        self.assertEqual(r["labels"], ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"))
    def test_composer_internal_names_cannot_stand_in_for_the_wire_declaration_and_vice_versa(self):
        self.assertEqual(code(run, wire=[1, 4, 13, 15]), "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA")          # extra code
        self.assertEqual(code(run, wire=[4, 13]), "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA")               # missing code
        m = Z.to_manifest(Z.decode_program(T.PB), T.META)
        self.assertEqual(code(run, wire=[4, 13, 15], decl=dict(T.decl(m), OPCODE_SET_USED=["div", "gt", "select"])), "OPCODE_SET_USED_DIFFERS_FROM_PROGRAM")      # the wire check passing does not excuse the internal one
    def test_malformed_declarations_each_refuse_with_their_own_code(self):
        for w, c in (([4, 4, 13, 15], "CAND_WIRE_DECLARATION_DUPLICATE"), ([15, 13, 4], "CAND_WIRE_DECLARATION_NOT_ASCENDING"), ([4, 13, True], "CAND_WIRE_DECLARATION_NOT_INT_LIST"), ((4, 13, 15), "CAND_WIRE_DECLARATION_NOT_INT_LIST"),
                     (["div", "gt", "select"], "CAND_WIRE_DECLARATION_NOT_INT_LIST"), ([4, 13, 16], "CAND_WIRE_DECLARED_CODE_UNSUPPORTED"), ([4, 13, 99], "CAND_WIRE_DECLARED_CODE_UNSUPPORTED"), ([], "CAND_WIRE_DECLARATION_EMPTY_FOR_OPERATORS")):
            self.assertEqual(code(run, wire=w), c, w)
        self.assertEqual(code(run, wire=[4.0, 13, 15]), "CAND_WIRE_DECLARATION_NOT_INT_LIST")
    def test_repeated_and_nested_operators_collapse_to_a_set_and_leaf_only_needs_the_empty_set(self):
        nest = prog([IN("nx", "x"), IN("ny", "y"), {"id": "a", "op": "add", "args": ["nx", "ny"]}, {"id": "b", "op": "add", "args": ["a", "a"]}, {"id": "o", "op": "add", "args": ["b", "nx"]}], "o")
        self.assertEqual(Z.wire_operator_codes(nest), [1]); self.assertEqual(run(nest, wire=[1])["values"], [2 * (x + y) + x for x, y in zip([0.0, 2.0, -1.0], [1.0, 4.0, 3.0])])
        self.assertEqual(code(run, nest, [1, 1]), "CAND_WIRE_DECLARATION_DUPLICATE")
        leaf = prog([IN("nx", "x")], "nx", ("x",)); self.assertEqual(Z.wire_operator_codes(leaf), [])
        LEAF = "CAND_WIRE_LEAF_ONLY_CERTIFICATION_REFUSED_SOURCE_AMENDMENT_REQUIRED"             # R77-M1: extraction succeeds, certification refuses (retained OPCODE_SET_USED cardinality [1..N])
        for w in ([], [1], [4]): self.assertEqual(code(Z.check_wire_declaration, leaf, w), LEAF, w)
        self.assertEqual(code(Z.check_wire_declaration, nest, []), "CAND_WIRE_DECLARATION_EMPTY_FOR_OPERATORS")      # nonempty program requires a nonempty declaration
        self.assertEqual(Z.check_wire_declaration(nest, [1]), [1])                                          # operator positive case
        const_only = prog([CN], "c0", ()); self.assertEqual(Z.wire_operator_codes(const_only), []); self.assertEqual(code(Z.check_wire_declaration, const_only, []), LEAF)
    def test_unsupported_operators_in_the_bytes_refuse_before_any_declaration_is_compared(self):
        b = bytearray(T.PB); i = b.index(bytes([0, 4]), 20)
        bad = bytes(b[:i]) + bytes([0, 17]) + bytes(b[i + 2:]); self.assertEqual(code(Z.wire_operator_codes, bad), None)      # the extractor reports what the bytes carry
        self.assertEqual(code(run, bad, [13, 15, 17]), "CAND_PROGRAM_OPCODE_S3B_REFUSED")                    # the decoder refuses assigned S-3b codes first: nothing evaluates
        self.assertEqual(code(Z.check_wire_declaration, bad, [13, 15, 17]), "CAND_PROGRAM_OPCODE_UNKNOWN")
        self.assertEqual(code(Z.wire_operator_codes, T.PB + b"\x00"), "CAND_TRAILING_BYTES"); self.assertEqual(code(Z.wire_operator_codes, T.PB[:-3]), "CAND_TRUNCATED")
    def test_supplied_mapping_is_bound_and_must_agree_with_the_decoder(self):
        good = dict(Z.OPCODES); self.assertEqual(run(wire=[4, 13, 15], mapping=good)["wire_declaration"], "VERIFIED_AGAINST_BYTES")
        self.assertEqual(code(run, wire=[4, 13, 15], mapping={**good, 3: "div", 4: "mul"}), "CAND_WIRE_MAPPING_DISAGREES_WITH_DECODER")
        self.assertEqual(code(run, wire=[4, 13, 15], mapping={4: "div", 13: "gt"}), "CAND_WIRE_MAPPING_DISAGREES_WITH_DECODER")
        for bad in ({}, {True: "div"}, {4: 5}, {4: "div", 5: "div"}, [(4, "div")]): self.assertEqual(code(run, wire=[4, 13, 15], mapping=bad), "CAND_WIRE_MAPPING_INVALID", bad)
    def test_the_supplied_declaration_and_mapping_are_snapshotted_and_no_evaluation_follows_a_refusal(self):
        class Evil(list):
            n = 0
            def __iter__(self): Evil.n += 1; return iter([4, 13, 15] if Evil.n == 1 else [])
        self.assertEqual(code(run, wire=Evil([4, 13, 15])), "CAND_WIRE_DECLARATION_NOT_INT_LIST")          # a list subclass is not a plain declaration
        w = [4, 13, 15]; r = run(wire=w); w.append(1); self.assertEqual(r["wire_declaration"], "VERIFIED_AGAINST_BYTES")
        calls = []; orig = EV.evaluate
        EV.evaluate = lambda *a, **k: calls.append(1) or orig(*a, **k)
        try:
            self.assertEqual(code(run, wire=[4, 13]), "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA"); self.assertEqual(calls, [])
            run(wire=[4, 13, 15]); self.assertEqual(calls, [1])                                              # control: the evaluator hook does fire on the positive path
        finally: EV.evaluate = orig
    def test_one_frozen_program_binds_manifest_bytes_and_wire(self):
        other = prog([IN("nx", "x"), IN("ny", "y"), {"id": "o", "op": "add", "args": ["nx", "ny"]}], "o"); m_other = Z.to_manifest(Z.decode_program(other), T.META)
        self.assertEqual(code(Z.check_wire_declaration, T.PB, [4, 13, 15], None, m_other), "CAND_WIRE_BYTES_DIFFER_FROM_MANIFEST")            # a manifest of ANOTHER program
        self.assertEqual(code(Z.certify_candidate, Z.to_manifest(Z.decode_program(T.PB), T.META), T.decl(Z.to_manifest(Z.decode_program(T.PB), T.META)), "ceil-syn-1", X.SYN_CEIL, ("SCALAR_CLOSED_FORM_RATIO",), [4, 13, 15]), "CAND_WIRE_PROGRAM_BYTES_REQUIRED")

class Strict(unittest.TestCase):
    """R77-M2: the strict entry point cannot omit the declaration or the mapping; the prototype route is unchanged."""
    M = dict(Z.OPCODES)
    def strict(self, pb=None, wire=(4, 13, 15), mapping="d", series=None, decl=None, accept=("SCALAR_CLOSED_FORM_RATIO",)):
        pb = pb or T.PB; m = Z.to_manifest(Z.decode_program(pb), T.META)
        return A.run_candidate_program_strict(pb, T.META, series or {"x": [0.0, 2.0, -1.0], "y": [1.0, 4.0, 3.0]}, decl or T.decl(m), "ceil-syn-1", X.SYN_CEIL, accept, None if wire is None else list(wire), dict(self.M) if mapping == "d" else mapping)
    def test_positive_evaluation_reports_the_strict_path_and_unqualified_labels(self):
        r = self.strict(); self.assertEqual((r["values"], r["wire_declaration"], r["certification_path"]), ([0.0, 2.0, 0.0], "VERIFIED_AGAINST_BYTES", "STRICT_CANDIDATE_WIRE_DECLARATION")); self.assertEqual(r["labels"], ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"))
    def test_absent_declaration_or_mapping_refuses_and_nothing_is_derived_from_the_bytes(self):
        self.assertEqual(code(self.strict, wire=None), "CAND_STRICT_WIRE_DECLARATION_REQUIRED"); self.assertEqual(code(self.strict, mapping=None), "CAND_STRICT_MAPPING_REQUIRED")
        self.assertEqual(code(self.strict, wire=[]), "CAND_WIRE_DECLARATION_EMPTY_FOR_OPERATORS")      # an empty list is not "derive it"
        with self.assertRaises(TypeError): A.run_candidate_program_strict(T.PB, T.META, {}, {}, "c", X.SYN_CEIL, ("X",), [4, 13, 15])            # no default exists for the mapping
        self.assertEqual(run()["wire_declaration"], "NOT_SUPPLIED"); self.assertNotIn("certification_path", run())                           # the prototype route is unchanged and visibly not strict
    def test_malformed_declarations_and_mapping_mismatch_refuse_with_the_same_codes_as_the_checker(self):
        for w, c in (([4, 4, 13, 15], "CAND_WIRE_DECLARATION_DUPLICATE"), ([15, 13, 4], "CAND_WIRE_DECLARATION_NOT_ASCENDING"), ([4, 13, True], "CAND_WIRE_DECLARATION_NOT_INT_LIST"), ([4, 13], "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA"), ([1, 4, 13, 15], "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA"), ([4, 13, 99], "CAND_WIRE_DECLARED_CODE_UNSUPPORTED")):
            self.assertEqual(code(self.strict, wire=w), c, w)
        self.assertEqual(code(self.strict, mapping={**self.M, 3: "div", 4: "mul"}), "CAND_WIRE_MAPPING_DISAGREES_WITH_DECODER"); self.assertEqual(code(self.strict, mapping={}), "CAND_WIRE_MAPPING_INVALID")
    def test_composer_internal_names_stay_a_separate_check_and_leaf_only_refuses_before_evaluation(self):
        m = Z.to_manifest(Z.decode_program(T.PB), T.META)
        self.assertEqual(code(self.strict, decl=dict(T.decl(m), OPCODE_SET_USED=["div", "gt", "select"])), "OPCODE_SET_USED_DIFFERS_FROM_PROGRAM")
        leaf = prog([IN("nx", "x")], "nx", ("x",)); lm = Z.to_manifest(Z.decode_program(leaf), T.META); calls = []; orig = EV.evaluate
        EV.evaluate = lambda *a, **k: calls.append(1) or orig(*a, **k)
        try:
            self.assertEqual(code(self.strict, pb=leaf, wire=[1], series={"x": [1.0]}, decl=T.decl(lm)), "CAND_WIRE_LEAF_ONLY_CERTIFICATION_REFUSED_SOURCE_AMENDMENT_REQUIRED"); self.assertEqual(calls, [])
            self.assertEqual(code(self.strict, wire=[4, 13]), "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA"); self.assertEqual(calls, [])
            self.strict(); self.assertEqual(calls, [1])                                                          # control: the hook fires on the positive path
        finally: EV.evaluate = orig
        self.assertEqual(code(self.strict, accept=None), "CAPABILITY_CLASS_COMPATIBILITY_UNSETTLED")           # the compatibility gate still decides; no class acceptance is invented
    def test_one_frozen_program_and_snapshotted_inputs(self):
        w, mp = [4, 13, 15], dict(self.M); r = A.run_candidate_program_strict(T.PB, T.META, {"x": [0.0, 2.0, -1.0], "y": [1.0, 4.0, 3.0]}, T.decl(Z.to_manifest(Z.decode_program(T.PB), T.META)), "ceil-syn-1", X.SYN_CEIL, ("SCALAR_CLOSED_FORM_RATIO",), w, mp)
        w.append(1); mp.clear(); self.assertEqual(r["wire_declaration"], "VERIFIED_AGAINST_BYTES")
        self.assertEqual(code(self.strict, pb=bytearray(T.PB)), "CAND_INPUT_NOT_BYTES")
