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
        self.assertEqual(code(Z.check_wire_declaration, T.PB, [4, 13, 15], None, m_other), "CAND_MANIFEST_PROGRAM_DIFFERS_FROM_BYTES")            # a manifest of ANOTHER program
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

def _p(nodes, out, fits=(), ins=("x", "y")): return Z.encode_program({"inputs": list(ins), "nodes": nodes, "output": out, "fit_refs": list(fits)})
XY = [IN("nx", "x"), IN("ny", "y")]
PA = _p(XY + [{"id": "o", "op": "add", "args": ["nx", "ny"]}], "o")                                          # x+y
PB2 = _p(XY + [{"id": "a", "op": "add", "args": ["nx", "ny"]}, {"id": "o", "op": "add", "args": ["a", "nx"]}], "o")      # (x+y)+x
SUB_XY = _p(XY + [{"id": "o", "op": "sub", "args": ["nx", "ny"]}], "o"); SUB_YX = _p(XY + [{"id": "o", "op": "sub", "args": ["ny", "nx"]}], "o")
CEIL1 = dict(X.SYN_CEIL, MAX_OPCODE_COUNT_PER_PROGRAM=1)
def man(pb): return Z.to_manifest(Z.decode_program(pb), T.META)
def cert(m, pb, wire, ceil=CEIL1, mapping="d"):
    return Z.certify_candidate_strict(m, T.decl(m), "ceil-syn-1", ceil, ("SCALAR_CLOSED_FORM_RATIO",), wire, pb, dict(Z.OPCODES) if mapping == "d" else mapping)
DIFF = "CAND_MANIFEST_PROGRAM_DIFFERS_FROM_BYTES"

class SameProgram(unittest.TestCase):
    """R78-1: the strict certifier binds the FULL canonical program to every measurement."""
    def test_a_manifest_of_one_program_with_the_bytes_of_another_refuses_in_both_directions_even_at_equal_operator_sets_and_counts(self):
        self.assertEqual(cert(man(PA), PA, [1])["MAX_OPCODE_COUNT_PER_PROGRAM"], 1)                         # valid twin: A with A
        self.assertEqual(code(cert, man(PB2), PB2, [1]), "CAND_CEILING_MAX_OPCODE_COUNT_PER_PROGRAM_EXCEEDED")      # B with its own manifest refuses on the ceiling
        self.assertEqual(code(cert, man(PA), PB2, [1]), DIFF)                                                 # A's manifest + B's bytes: no longer a count of 1
        self.assertEqual(code(cert, man(PB2), PA, [1], dict(X.SYN_CEIL)), DIFF)                              # the other direction
    def test_same_size_programs_with_different_operands_constants_output_or_fit_refs_refuse(self):
        self.assertEqual((len(SUB_XY), len(SUB_YX)), (len(SUB_XY), len(SUB_XY)))
        self.assertEqual(code(cert, man(SUB_XY), SUB_YX, [2], dict(X.SYN_CEIL)), DIFF); self.assertEqual(code(cert, man(SUB_YX), SUB_XY, [2], dict(X.SYN_CEIL)), DIFF)       # x-y vs y-x
        for pb, wire in ((SUB_XY, [2]), (SUB_YX, [2])): self.assertEqual(cert(man(pb), pb, wire, dict(X.SYN_CEIL))["MAX_OPCODE_COUNT_PER_PROGRAM"], 1)                       # each with its own manifest
        c1 = _p([IN("nx", "x"), CN, {"id": "o", "op": "add", "args": ["nx", "c0"]}], "o", ins=("x",)); c2 = _p([IN("nx", "x"), {"id": "c0", "op": "const", "value": "3ff0000000000000"}, {"id": "o", "op": "add", "args": ["nx", "c0"]}], "o", ins=("x",))
        self.assertEqual(code(cert, man(c1), c2, [1], dict(X.SYN_CEIL)), DIFF)                              # same shape, different constant
        o1 = _p(XY + [{"id": "a", "op": "add", "args": ["nx", "ny"]}, {"id": "o", "op": "sub", "args": ["a", "nx"]}], "o"); o2 = _p(XY + [{"id": "a", "op": "add", "args": ["nx", "ny"]}, {"id": "p", "op": "sub", "args": ["a", "nx"]}], "p")
        self.assertEqual(code(cert, man(o1), o2, [1, 2], dict(X.SYN_CEIL)), DIFF)                           # same operators, different output node id
        f1 = _p(XY + [{"id": "o", "op": "add", "args": ["nx", "ny"]}], "o", [{"generation": 1, "ref_hash": "11" * 32}]); f2 = _p(XY + [{"id": "o", "op": "add", "args": ["nx", "ny"]}], "o", [{"generation": 1, "ref_hash": "22" * 32}])
        self.assertEqual(code(cert, man(f1), f2, [1], dict(X.SYN_CEIL)), DIFF); self.assertEqual(cert(man(f1), f1, [1], dict(X.SYN_CEIL))["MAX_OPCODE_COUNT_PER_PROGRAM"], 1)
    def test_integrated_strict_adapter_distinct_outputs_for_the_same_size_twins_and_no_evaluation_after_a_mismatch(self):
        ser = {"x": [2.0], "y": [3.0]}
        for pb, want in ((SUB_XY, [-1.0]), (SUB_YX, [1.0])):
            m = man(pb); r = A.run_candidate_program_strict(pb, T.META, ser, T.decl(m), "ceil-syn-1", X.SYN_CEIL, ("SCALAR_CLOSED_FORM_RATIO",), [2], dict(Z.OPCODES)); self.assertEqual(r["values"], want)
        calls = []; orig = EV.evaluate; EV.evaluate = lambda *a, **k: calls.append(1) or orig(*a, **k)
        try:
            self.assertEqual(code(Z.certify_candidate_strict, man(SUB_XY), T.decl(man(SUB_XY)), "ceil-syn-1", X.SYN_CEIL, ("SCALAR_CLOSED_FORM_RATIO",), [2], SUB_YX, dict(Z.OPCODES)), DIFF); self.assertEqual(calls, [])
        finally: EV.evaluate = orig
    def test_the_non_strict_checker_with_a_manifest_binds_the_same_way_and_the_extraction_is_independent_of_the_manifest(self):
        self.assertEqual(code(Z.check_wire_declaration, PB2, [1], None, man(PA)), DIFF); self.assertEqual(Z.check_wire_declaration(PB2, [1], None, man(PB2)), [1])

from stage_a.schema.encoding import Ref
from stage_a.candidate_s3a import artifact_binding as AB
SER = {"x": [2.0], "y": [3.0]}; OPSET = "OPSET-SYN-1"; CEIL2 = dict(X.SYN_CEIL, MAX_OPCODE_COUNT_PER_PROGRAM=2)
def ref_for(tid, h=None): return Ref("PROGRAM_REF_SYN", tid, b"v1", h if h is not None else bytes([len(tid)]) * 32)
def art(ref, pb, **kw):
    d = dict(ref_type=ref.ref_type, target_id=ref.target_id, target_version=ref.target_version, identity=ref.target_hash, program_bytes=pb, current=True, revoked=False, ceiling_ref="ceil-syn-1", ceiling_values=dict(CEIL2), operator_set_version=OPSET); d.update(kw)
    return AB.ResolvedProgramArtifact(**d)
RA, RB = ref_for(b"prog-syn-1"), ref_for(b"prog-syn-2", b"\x02" * 32)
def decl_of(pb, name): return dict(T.decl(man(pb)), PROGRAM_REF=name)
def bound(pb, ref=RA, resolver="d", wire=None, ceil=CEIL2, name=None, opset=OPSET, decl=None, mapping="d"):
    wire = [1] if wire is None else wire; name = name or ref.target_id.decode()
    if resolver == "d": resolver = lambda r, _a=art(ref, pb): _a
    return A.run_candidate_program_bound(pb, T.META, SER, decl or decl_of(pb, name), "ceil-syn-1", ceil, ("SCALAR_CLOSED_FORM_RATIO",), wire, dict(Z.OPCODES) if mapping == "d" else mapping, ref, opset, resolver)

class Bound(unittest.TestCase):
    """R78-2: PROGRAM_REF / ceiling / operator-set binding to the actual canonical bytes (candidate only)."""
    def test_the_manager_scenario_unbound_strict_accepts_both_programs_under_one_declaration_and_the_bound_path_distinguishes_them(self):
        for pb, want in ((PA, [5.0]), (PB2, [7.0])):
            r = A.run_candidate_program_strict(pb, T.META, SER, decl_of(pb, "prog-syn-1"), "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES)); self.assertEqual(r["values"], want)          # wire equality alone does not bind PROGRAM_REF
        r = bound(PA, RA); self.assertEqual(r["values"], [5.0]); r = bound(PB2, RB); self.assertEqual(r["values"], [7.0])                                  # each with its OWN pinned artifact
        self.assertEqual(code(bound, PB2, RA, resolver=lambda ref: art(RA, PA)), "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED")                                   # B's bytes under A's ref: refuses
        self.assertEqual(code(bound, PA, RB, resolver=lambda ref: art(RB, PB2)), "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED")
    def test_positive_result_labels_and_honest_unbound_source_values(self):
        r = bound(PA); self.assertEqual((r["certification_path"], r["labels"], r["wire_declaration"]), ("STRICT_CANDIDATE_BOUND_ARTIFACT", ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"), "VERIFIED_AGAINST_BYTES"))
        self.assertEqual((r["artifact_binding"]["hash_rule"], r["artifact_binding"]["operator_set_to_mapping"], r["artifact_binding"]["identity"]), ("UNBOUND_SOURCE_VALUE", "UNBOUND_SOURCE_VALUE", RA.target_hash.hex()))
    def test_missing_foreign_stale_revoked_and_changed_inputs_each_refuse_with_their_own_code(self):
        cases = (("no resolver", dict(resolver=None), "CAND_BOUND_RESOLVER_MISSING"), ("resolver answers None", dict(resolver=lambda r: None), "CAND_BOUND_RESOLVED_MALFORMED"),
                 ("resolver raises", dict(resolver=lambda r: 1 / 0), "CAND_BOUND_RESOLVER_RAISED"),
                 ("foreign id", dict(resolver=lambda r: art(RA, PA, target_id=b"other")), "CAND_BOUND_RESOLVED_REF_MISMATCH"), ("foreign version", dict(resolver=lambda r: art(RA, PA, target_version=b"v2")), "CAND_BOUND_RESOLVED_REF_MISMATCH"),
                 ("foreign type", dict(resolver=lambda r: art(RA, PA, ref_type="OTHER")), "CAND_BOUND_RESOLVED_REF_MISMATCH"), ("stale", dict(resolver=lambda r: art(RA, PA, current=False)), "CAND_BOUND_ARTIFACT_NOT_CURRENT"),
                 ("revoked", dict(resolver=lambda r: art(RA, PA, revoked=True)), "CAND_BOUND_ARTIFACT_REVOKED"), ("changed identity", dict(resolver=lambda r: art(RA, PA, identity=b"\x09" * 32)), "CAND_BOUND_HASH_MISMATCH"),
                 ("changed bytes", dict(resolver=lambda r: art(RA, PB2)), "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED"), ("ceiling ref", dict(resolver=lambda r: art(RA, PA, ceiling_ref="other")), "CAND_BOUND_CEILING_REF_DIFFERS"),
                 ("ceiling values", dict(resolver=lambda r: art(RA, PA, ceiling_values=dict(CEIL2, MAX_BRANCH_COUNT=99))), "CAND_BOUND_CEILING_VALUES_DIFFER"), ("operator set", dict(resolver=lambda r: art(RA, PA, operator_set_version="OTHER")), "CAND_BOUND_OPERATOR_SET_VERSION_DIFFERS"),
                 ("supplied operator set absent", dict(opset=""), "CAND_BOUND_OPERATOR_SET_VERSION_REQUIRED"), ("decl names another ref", dict(name="prog-syn-9"), "CAND_BOUND_DECLARATION_PROGRAM_REF_DIFFERS"))
        for label, kw, c in cases: self.assertEqual(code(bound, PA, **kw), c, label)
    def test_exact_typed_comparisons(self):
        for label, r, c in (("str id", Ref("T", "prog-syn-1", b"v1", b"\x0a" * 32), "CAND_BOUND_PROGRAM_REF_INVALID"), ("empty version", Ref("T", b"prog-syn-1", b"", b"\x0a" * 32), "CAND_BOUND_PROGRAM_REF_INVALID"),
                            ("unpinned", Ref("T", b"prog-syn-1", b"v1", None), "CAND_BOUND_PROGRAM_REF_NOT_PINNED"), ("short hash", Ref("T", b"prog-syn-1", b"v1", b"\x0a" * 31), "CAND_BOUND_PROGRAM_REF_NOT_PINNED"), ("not a Ref", ("T", b"prog-syn-1"), "CAND_BOUND_PROGRAM_REF_INVALID")):
            self.assertEqual(code(bound, PA, r, resolver=lambda x: art(RA, PA), name="prog-syn-1"), c, label)
        for label, kw in (("bool ceiling value", dict(ceiling_values=dict(CEIL2, MAX_BRANCH_COUNT=True))), ("float ceiling value", dict(ceiling_values=dict(CEIL2, MAX_BRANCH_COUNT=1.0))), ("current as int", dict(current=1)), ("revoked as int", dict(revoked=0)), ("identity as str", dict(identity="aa" * 32)), ("opset as bytes", dict(operator_set_version=b"x"))):
            self.assertEqual(code(bound, PA, resolver=lambda r, kw=kw: art(RA, PA, **kw)), "CAND_BOUND_RESOLVED_MALFORMED", label)
        self.assertEqual(code(bound, PA, resolver=lambda r: art(RA, PA, ceiling_values=dict(CEIL2, MAX_BRANCH_COUNT=int(CEIL2["MAX_BRANCH_COUNT"])))), None)              # control: an exact int is accepted
    def test_currentness_is_asked_again_at_use_and_nothing_evaluates_after_any_refusal(self):
        calls, evals, orig = [], [], EV.evaluate
        def flip(ref):
            calls.append(1); return art(RA, PA) if len(calls) == 1 else art(RA, PA, current=False)
        EV.evaluate = lambda *a, **k: evals.append(1) or orig(*a, **k)
        try:
            self.assertEqual(code(bound, PA, resolver=flip), "CAND_BOUND_ARTIFACT_NOT_CURRENT"); self.assertEqual((len(calls), evals), (2, []))                       # revoked/stale between binding and use
            calls.clear(); self.assertEqual(code(bound, PA, resolver=lambda r: (calls.append(1), art(RA, PA, program_bytes=PA) if len(calls) == 1 else art(RA, PA, program_bytes=PB2))[1]), "CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE"); self.assertEqual(evals, [])
            self.assertEqual(code(bound, PB2, RA, resolver=lambda r: art(RA, PA)), "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED"); self.assertEqual(evals, [])
            self.assertEqual(code(bound, PA, wire=[2]), "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA"); self.assertEqual(evals, [])
            bound(PA); self.assertEqual(evals, [1])                                                                                                                     # control: the hook fires on the positive path
        finally: EV.evaluate = orig
    def test_legacy_routes_never_consult_a_resolver_and_stay_unbound_and_the_checks_remain_separate(self):
        seen = []
        r1 = A.run_candidate_program(PA, T.META, SER, decl_of(PA, "prog-syn-1"), "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",)); r2 = A.run_candidate_program_strict(PA, T.META, SER, decl_of(PA, "prog-syn-1"), "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES))
        self.assertNotIn("artifact_binding", r1); self.assertNotIn("artifact_binding", r2); self.assertEqual(r1["wire_declaration"], "NOT_SUPPLIED"); self.assertEqual(r2["certification_path"], "STRICT_CANDIDATE_WIRE_DECLARATION")
        self.assertEqual(code(bound, PA, wire=[]), "CAND_WIRE_DECLARATION_EMPTY_FOR_OPERATORS")                                                                            # the byte-derived check still applies on the bound path
        self.assertEqual(code(bound, PA, decl=dict(decl_of(PA, "prog-syn-1"), OPCODE_SET_USED=["add"])), "OPCODE_SET_USED_DIFFERS_FROM_PROGRAM")                           # and the Composer-internal names stay separate
        self.assertEqual(code(bound, PA, ceil=dict(CEIL2, MAX_OPCODE_COUNT_PER_PROGRAM=0), resolver=lambda r: art(RA, PA, ceiling_values=dict(CEIL2, MAX_OPCODE_COUNT_PER_PROGRAM=0))), "CAND_CEILING_MAX_OPCODE_COUNT_PER_PROGRAM_EXCEEDED")
