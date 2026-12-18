"""R83 item 10 (SIM; CODER_AUTHORED_EXECUTION): static structure checks on every REACHABLE subexpression. Reproduces the Manager's `det + z` extension that R82 accepted (NO_PROHIBITED_STRUCTURE_FOUND at five inputs), then requires the prohibited/held/accepted verdicts on the equivalent rewrites and the genuine non-matrix control. Independent oracle: 2*7 - 3*5 = -1 written as a literal. Class LABELS are not evidence; no class is adopted; absence is not proven."""
import unittest
from stage_a.candidate_s3a import scalar as Z, structure as S
from stage_a.composer.expression import evaluator as EV
from . import test_r70_candidate_adapter as T70
from .test_r76_wire_declaration import prog, IN
from .test_r82_structure_intent import det_prog, NAMES, CELLS, OTHER, ev, code

CONTROL = "b1fa1149872923687f36b7881286658d03d6c4ddf823c17cf92ac608e1b4db67"       # R82 direct det_prog (the new reproducible control; the old d1110577... bytes are NOT claimed)
EXTENDED = "004352c4abe876caaaa8bd10e97fd9426e2ed7565220b62218283e74354df97f"      # R83 `det + z` (Manager's construction)
H, P, F = "CAND_STRUCTURE_AMBIGUOUS_GENERIC_EXTENSION_HELD", "CAND_PROHIBITED_DETERMINANT_EMULATION", "CAND_STRUCTURE_ANALYSIS_FAILED_HELD"
def extended(form="direct", wrap=None):
    p = Z.decode_program(det_prog(form)); p["inputs"] = list(p["inputs"]) + ["z"]; p["nodes"] = list(p["nodes"]) + [IN("z", "z")]
    last = p["output"]
    if wrap == "double_neg": p["nodes"] += [{"id": "n1", "op": "neg", "args": [last]}, {"id": "n2", "op": "neg", "args": ["n1"]}]; last = "n2"
    p["nodes"].append({"id": "p", "op": "add", "args": [last, "z"]}); p["output"] = "p"; return Z.encode_program(p)
def roles(z="CROSS_PRODUCT_TERM", **o): return dict(CELLS, z=z, **o)

class T(unittest.TestCase):
    def test_1_the_control_and_the_extension_digests_reproduce_and_the_extension_really_adds_z(self):
        self.assertEqual(Z.program_digest_of_bytes(det_prog())[1], CONTROL); pb = extended(); self.assertEqual(Z.program_digest_of_bytes(pb)[1], EXTENDED)
        m = Z.to_manifest(Z.decode_program(pb), T70.META)
        self.assertEqual(EV.evaluate(m, {"m11": [2.0], "m12": [3.0], "m21": [5.0], "m22": [7.0], "z": [0.0]}), [-1.0])           # 2*7 - 3*5 + 0, a literal
        self.assertEqual(EV.evaluate(m, {"m11": [2.0], "m12": [3.0], "m21": [5.0], "m22": [7.0], "z": [4.0]}), [3.0])
        self.assertEqual(len(S.probe_determinant(pb, T70.META)["inputs"]), 5)                                                     # R82's top-level arity test (!= 4) is what let it through
    def test_2_the_extension_with_the_original_matrix_roles_is_now_refused_and_the_subexpression_is_reported(self):
        pb = extended(); f = S.probe_determinant(pb, T70.META); self.assertTrue(f["determinant_like"]); self.assertEqual(f["assignment"], {"m11": 0, "m12": 1, "m21": 2, "m22": 3}); self.assertEqual(f["node"], "o")
        self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, roles())), P)
    def test_3_equivalent_rewrites_and_wrappers_are_also_refused(self):
        for form, wrap in (("commuted_neg", None), ("direct", "double_neg"), ("commuted_neg", "double_neg")):
            pb = extended(form, wrap); self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, roles())), P, (form, wrap))
    def test_4_ambiguity_is_held_and_the_genuine_same_graph_non_matrix_control_is_accepted(self):
        pb = extended(); self.assertEqual(code(S.check_structure_intent, pb, T70.META, None), H)
        self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, roles(m11="CROSS_PRODUCT_TERM"))), H)                  # a matrix role missing on one cell
        self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, roles(m12="MATRIX_M21", m21="MATRIX_M12"))), H)       # cells in a layout the graph does not compute
        ok = S.check_structure_intent(pb, T70.META, ev(pb, {n: "CROSS_PRODUCT_TERM" for n in NAMES + ("z",)})); self.assertEqual((ok["verdict"], ok["limit"]), ("ACCEPTED_ON_SELF_ASSERTED_ROLE_EVIDENCE", "ROLE_EVIDENCE_IS_SELF_ASSERTED_NOT_VERIFIED"))
    def test_5_a_five_input_program_without_a_determinant_subexpression_finds_nothing_and_says_it_is_not_a_proof(self):
        p = Z.decode_program(det_prog("permanent")); p["inputs"] = list(p["inputs"]) + ["z"]; p["nodes"] = list(p["nodes"]) + [IN("z", "z"), {"id": "p", "op": "add", "args": ["o", "z"]}]; p["output"] = "p"; pb = Z.encode_program(p)
        r = S.check_structure_intent(pb, T70.META, None); self.assertEqual((r["verdict"], r["limit"]), ("NO_PROHIBITED_STRUCTURE_FOUND", "BEHAVIOURAL_PROBE_ONLY_NOT_A_PROOF_OF_ABSENCE")); self.assertEqual(r["subexpressions"], ())
    def test_6_a_failed_analysis_is_held_never_read_as_not_found(self):
        pb = extended(); real = EV.evaluate
        def failing(m, series): raise RuntimeError("cannot evaluate")
        EV.evaluate = failing
        try: self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, roles())), F)
        finally: EV.evaluate = real
        self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, roles())), P)                                          # restored: the same call refuses on the structure
    def test_7_the_r82_four_input_behaviour_is_preserved(self):
        for form in ("direct", "commuted_neg"):
            pb = det_prog(form); self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, CELLS)), P)
        pb = det_prog(); self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, OTHER)), None)
