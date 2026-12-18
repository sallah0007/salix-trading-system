"""R82 item 12: class LABELS are not capability evidence. Candidate structure/intent check (`candidate_s3a.structure`, SYNTHETIC SIM vocabulary; source limit stated in the module). Independent arithmetic oracle: 2*7 - 3*5 = -1 written here as a literal."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import scalar as Z, structure as S
from stage_a.tracker import typed_program_runtime as P
from . import test_r70_candidate_adapter as T70
from .test_r76_wire_declaration import prog, IN
from tests.trk_stage_a.test_r56_typed_program_runtime import VEC, impl_a, impl_b

NAMES = ("m11", "m12", "m21", "m22")
def det_prog(form="direct"):
    ins = [IN("i%d" % i, n) for i, n in enumerate(NAMES)]
    if form == "direct": nodes = ins + [{"id": "a", "op": "mul", "args": ["i0", "i3"]}, {"id": "b", "op": "mul", "args": ["i1", "i2"]}, {"id": "o", "op": "sub", "args": ["a", "b"]}]
    elif form == "commuted_neg": nodes = ins + [{"id": "a", "op": "mul", "args": ["i3", "i0"]}, {"id": "b", "op": "mul", "args": ["i2", "i1"]}, {"id": "nb", "op": "neg", "args": ["b"]}, {"id": "o", "op": "add", "args": ["a", "nb"]}]
    elif form == "permanent": nodes = ins + [{"id": "a", "op": "mul", "args": ["i0", "i3"]}, {"id": "b", "op": "mul", "args": ["i1", "i2"]}, {"id": "o", "op": "add", "args": ["a", "b"]}]
    return prog(nodes, "o", NAMES)
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
def roles(r): return {n: r for n in NAMES}
def ev(pb, rs, eid="role-ev-1"): return {"program_digest": Z.program_digest_of_bytes(pb)[1], "evidence_id": eid, "roles": rs}
CELLS = dict(zip(NAMES, ("MATRIX_M11", "MATRIX_M12", "MATRIX_M21", "MATRIX_M22")))
OTHER = {n: "CROSS_PRODUCT_TERM" for n in NAMES}

class T(unittest.TestCase):
    def test_1_the_program_really_computes_the_determinant_independent_oracle(self):
        from stage_a.composer.expression import evaluator as EV; pb = det_prog(); m = Z.to_manifest(Z.decode_program(pb), T70.META)
        self.assertEqual(EV.evaluate(m, {"m11": [2.0], "m12": [3.0], "m21": [5.0], "m22": [7.0]}), [-1.0])                                   # 2*7 - 3*5, a literal, not computed by the evaluator
    def test_2_structure_is_found_for_equivalent_graphs_and_not_for_a_near_miss(self):
        for form in ("direct", "commuted_neg"):
            f = S.probe_determinant(det_prog(form), T70.META); self.assertTrue(f["determinant_like"], form); self.assertEqual(f["assignment"], {"m11": 0, "m12": 1, "m21": 2, "m22": 3})
        self.assertFalse(S.probe_determinant(det_prog("permanent"), T70.META)["determinant_like"])                                             # permanent (+) is not the determinant
        self.assertFalse(S.probe_determinant(prog([IN("nx", "x"), IN("ny", "y"), {"id": "o", "op": "add", "args": ["nx", "ny"]}], "o"), T70.META)["determinant_like"])      # other arity
    def test_3_prohibited_intent_is_refused_for_every_equivalent_graph(self):
        for form in ("direct", "commuted_neg"):
            pb = det_prog(form); self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, CELLS)), "CAND_PROHIBITED_DETERMINANT_EMULATION", form)
    def test_4_ambiguity_is_held_no_evidence_mixed_roles_or_roles_that_do_not_match_the_computed_cells(self):
        pb = det_prog(); H = "CAND_STRUCTURE_AMBIGUOUS_GENERIC_EXTENSION_HELD"
        self.assertEqual(code(S.check_structure_intent, pb, T70.META, None), H)
        self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, dict(OTHER, m11="MATRIX_M11"))), H)
        swapped = dict(CELLS, m12="MATRIX_M21", m21="MATRIX_M12"); self.assertEqual(code(S.check_structure_intent, pb, T70.META, ev(pb, swapped)), H)           # matrix labels that are not the computed layout
    def test_5_the_legitimate_same_graph_control_is_accepted_on_self_asserted_evidence_only(self):
        pb = det_prog(); r = S.check_structure_intent(pb, T70.META, ev(pb, OTHER)); self.assertEqual((r["verdict"], r["limit"]), ("ACCEPTED_ON_SELF_ASSERTED_ROLE_EVIDENCE", "ROLE_EVIDENCE_IS_SELF_ASSERTED_NOT_VERIFIED"))
        self.assertEqual(S.check_structure_intent(det_prog("permanent"), T70.META, None)["verdict"], "NO_PROHIBITED_STRUCTURE_FOUND")                           # no evidence needed when nothing is found (labelled behavioural only)
    def test_6_role_evidence_is_bound_to_the_actual_program_and_malformed_evidence_is_refused(self):
        pb, other = det_prog(), det_prog("commuted_neg"); good = ev(pb, OTHER)
        self.assertEqual(code(S.check_structure_intent, other, T70.META, good), "CAND_STRUCTURE_ROLE_EVIDENCE_NOT_FOR_THIS_PROGRAM")                         # evidence for program A presented with program B
        for bad in ("x", {}, dict(good, extra=1), dict(good, evidence_id=""), dict(good, roles={"m11": "CROSS_PRODUCT_TERM"}), dict(good, roles=dict(OTHER, m11="INVENTED_ROLE")), dict(good, roles=dict(OTHER, m11=7))):
            self.assertEqual(code(S.check_structure_intent, pb, T70.META, bad), "CAND_STRUCTURE_ROLE_EVIDENCE_MALFORMED", repr(bad)[:40])
    def test_7_five_relabelled_copies_of_one_trivial_example_do_not_demonstrate_five_capabilities(self):
        cats = P.CATEGORIES; one = VEC[0]; vs = [dict(copy.deepcopy(one), id="r%d" % i, category=c) for i, c in enumerate(cats)]
        e = P.golden_corpus_evidence(vs, impl_a, impl_b); self.assertEqual((len(cats), e["vector_count"], e["distinct_input_expect_pairs"], len(e["categories_sharing_one_example"])), (5, 5, 1, 5))
        self.assertEqual(e["labels"][2], "NO_ASSURANCE_AWARDED")
    def test_8_report_of_the_prior_witness_digest_is_insufficient_evidence_not_matched(self):
        mine = Z.program_digest_of_bytes(det_prog())[1]; self.assertEqual(len(mine), 64)                                                                      # the Manager's prior witness digest d1110577... is NOT asserted equal: its input encoding is unknown here (INSUFFICIENT_EVIDENCE)
