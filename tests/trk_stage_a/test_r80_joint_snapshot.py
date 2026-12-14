"""R80 S1 (items 3 + 5 together, D-INSTANT candidate criterion): (a) the two-resolver typed path can accept a PROGRAM revoked after its last read, during the second ceiling lookup (Manager control; characterised, labelled SEPARATE_READS_NOT_JOINT); (b) the JOINT-SNAPSHOT path proves both approvals as of ONE answer immediately before evaluation (version, sequence, currentness, revocation of both from that one answer); (c) lone-surrogate / malformed text is a controlled Refusal on both bound paths and the typed ceiling text (no UnicodeEncodeError escapes).
CANDIDATE ONLY; joint consistency is the SUPPLIED source's claim, atomicity across unrelated authorities is NOT claimed; hash rule/operator mapping unbound. SIM fixtures; CODER_AUTHORED_EXECUTION."""
import unittest
from stage_a.candidate_s3a import scalar as Z, adapter as A, artifact_binding as AB
from . import test_r70_candidate_adapter as T, test_r76_wire_declaration as W
from .test_r79_binding_snapshots import Hook, art, cart, typed, RA, RC, PA, PB2, CEIL2, SER, OPSET, code
from stage_a.composer.expression import ceilings as DC

SUR = "\ud800"
def joint(seq=1, jv=b"JV-1", prog=None, ceil=None): return AB.JointResolved(prog if prog is not None else art(), ceil if ceil is not None else cart(), jv, seq)
def run(pb=PA, ref=RA, jr=None, cpin=RC, ept="PROGRAM_REF_SYN", ect="CEILING_REF_SYN", cref="ceil-syn-1", decl=None, ceil=CEIL2, opset=OPSET):
    jr = jr or (lambda p, c, _j=joint(): _j)
    return A.run_candidate_program_bound_joint(pb, T.META, SER, decl or W.decl_of(pb, ref.target_id.decode()), cref, ceil, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES), ref, opset, jr, cpin, ept, ect)
def nth(first, later):
    n = []
    def r(p, c):
        n.append(1); return first if len(n) == 1 else later(len(n))
    return r

class Weak(Hook, unittest.TestCase):
    def test_the_two_resolver_typed_path_accepts_a_program_revoked_after_its_last_read_and_says_so(self):
        """CHARACTERISATION of the known limitation (Manager control): on the second CEILING resolver call the PROGRAM is revoked after its final read; the separate-reads path still evaluates"""
        a = art(); c = cart(); import dataclasses; state = {"revoked": False}
        pres = lambda r: dataclasses.replace(a, revoked=state["revoked"]) ; calls = []
        def cres(r):
            calls.append(1)
            if len(calls) == 2: state["revoked"] = True                                                    # revocation lands DURING the final ceiling lookup, after the program was last read
            return c
        out = typed(pres=pres, cres=cres); self.assertEqual(out["values"], [5.0]); self.assertEqual(out["approval_instant"], "SEPARATE_READS_NOT_JOINT")      # honest label: no joint proof, no claim of current approval as of one instant
        self.evals.clear(); revoked_in_program_read = [0]
        def pres2(r): revoked_in_program_read[0] += 1; return dataclasses.replace(a, revoked=revoked_in_program_read[0] >= 2)
        self.assertEqual(code(typed, pres=pres2), "CAND_BOUND_ARTIFACT_REVOKED")                           # visible during the second PROGRAM read: refused (the earlier order)
    def test_the_default_typed_test_helper_returns_the_same_answer_object_every_call(self):
        """inspection of the R79 helper (contract unchanged): its default resolvers are `lambda r, _a=art(..): _a`, i.e. ONE shared object per run; the shared-object cases therefore exercise snapshot comparison, not independent reads"""
        import inspect; src = inspect.getsource(typed); self.assertIn("lambda r, _a=art(pb, ref): _a", src); self.assertIn("lambda r, _a=cart(): _a", src)

class Joint(Hook, unittest.TestCase):
    def test_positive_reports_the_as_of_pins_the_joint_proof_and_what_is_not_claimed(self):
        r = run(); self.assertEqual((r["values"], r["certification_path"], r["approval_instant"]), ([5.0], "STRICT_CANDIDATE_BOUND_JOINT_SNAPSHOT", "ONE_JOINT_ANSWER_BEFORE_EVALUATION")); b = r["artifact_binding"]
        self.assertEqual((b["as_of_pins"]["program"]["identity"], b["as_of_pins"]["ceiling"]["identity"], b["as_of_pins"]["ceiling"]["target_version"]), (RA.target_hash.hex(), RC.target_hash.hex(), RC.target_version.hex()))
        self.assertEqual((b["joint_proof"]["joint_version"], b["joint_proof"]["decision_seq_certified"], b["joint_proof"]["decision_seq_at_use"], b["joint_proof"]["consistency"], b["joint_proof"]["atomicity_across_unrelated_authorities"]), (b"JV-1".hex(), 1, 1, "CLAIMED_BY_SUPPLIED_JOINT_SOURCE_NOT_VERIFIED", "NOT_CLAIMED"))
        self.assertEqual((b["hash_rule"], b["operator_set_to_mapping"]), ("UNBOUND_SOURCE_VALUE", "UNBOUND_SOURCE_VALUE")); self.assertEqual(self.evals, [1])
        self.assertEqual(run(jr=nth(joint(1), lambda n: joint(2)))["artifact_binding"]["joint_proof"]["decision_seq_at_use"], 2)       # a later sequence with the SAME version and snapshots is accepted (unchanged versions)
    def test_both_mutation_orders_refuse_in_the_joint_answer_and_nothing_evaluates(self):
        import dataclasses
        for label, c, later in (("program revoked in the final answer", "CAND_BOUND_ARTIFACT_REVOKED", lambda n: joint(2, prog=art(revoked=True))), ("ceiling revoked in the final answer", "CAND_BOUND_CEILING_ARTIFACT_REVOKED", lambda n: joint(2, ceil=cart(revoked=True))),
                                ("program stale", "CAND_BOUND_ARTIFACT_NOT_CURRENT", lambda n: joint(2, prog=art(current=False))), ("ceiling stale", "CAND_BOUND_CEILING_ARTIFACT_NOT_CURRENT", lambda n: joint(2, ceil=cart(current=False))),
                                ("both revoked", "CAND_BOUND_ARTIFACT_REVOKED", lambda n: joint(2, prog=art(revoked=True), ceil=cart(revoked=True)))):
            self.refuses(c, run, jr=nth(joint(1), later))
    def test_changed_versions_stale_sequence_and_missing_proof(self):
        for label, c, later in (("changed joint version", "CAND_JOINT_CHANGED_BEFORE_USE", lambda n: joint(2, jv=b"JV-2")), ("changed program bytes", "CAND_JOINT_CHANGED_BEFORE_USE", lambda n: joint(2, prog=art(PB2))),
                                ("changed ceiling values", "CAND_JOINT_CHANGED_BEFORE_USE", lambda n: joint(2, ceil=cart(values=dict(CEIL2, MAX_BRANCH_COUNT=CEIL2["MAX_BRANCH_COUNT"] + 1)))), ("older sequence", "CAND_JOINT_PROOF_STALE", lambda n: joint(0)),
                                ("missing version at use", "CAND_JOINT_PROOF_MISSING_HELD", lambda n: AB.JointResolved(art(), cart(), None, 2)), ("missing sequence at use", "CAND_JOINT_PROOF_MISSING_HELD", lambda n: AB.JointResolved(art(), cart(), b"JV-1", None)),
                                ("missing artifact at use", "CAND_JOINT_PROOF_MISSING_HELD", lambda n: AB.JointResolved(None, cart(), b"JV-1", 2))):
            self.refuses(c, run, jr=nth(joint(1), later))
        for label, c, first in (("no version", "CAND_JOINT_PROOF_MISSING_HELD", AB.JointResolved(art(), cart(), None, 1)), ("no sequence", "CAND_JOINT_PROOF_MISSING_HELD", AB.JointResolved(art(), cart(), b"JV-1", None)), ("empty version", "CAND_JOINT_RESOLVED_MALFORMED", joint(1, jv=b"")),
                                ("bytearray version", "CAND_JOINT_RESOLVED_MALFORMED", joint(1, jv=bytearray(b"JV"))), ("bool sequence", "CAND_JOINT_RESOLVED_MALFORMED", joint(True)), ("negative sequence", "CAND_JOINT_RESOLVED_MALFORMED", joint(-1)), ("not a JointResolved", "CAND_JOINT_RESOLVED_MALFORMED", (art(), cart()))):
            self.refuses(c, run, jr=lambda p, cc, _f=first: _f)
        self.refuses("CAND_JOINT_RESOLVER_MISSING", A.run_candidate_program_bound_joint, PA, T.META, SER, W.decl_of(PA, "prog-syn-1"), "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES), RA, OPSET, None, RC, "PROGRAM_REF_SYN", "CEILING_REF_SYN")
        self.refuses("CAND_JOINT_RESOLVER_RAISED", run, jr=lambda p, c: 1 / 0)
    def test_every_typed_binding_check_still_applies_to_the_single_answer(self):
        for label, c, kw in (("foreign ceiling version", "CAND_BOUND_CEILING_RESOLVED_REF_MISMATCH", dict(jr=lambda p, c: joint(ceil=cart(target_version=b"c2")))), ("pin link differs", "CAND_BOUND_CEILING_LINK_DIFFERS", dict(jr=lambda p, c: joint(prog=art(ceiling_target_version=b"c2")))),
                             ("ceiling values differ", "CAND_BOUND_CEILING_VALUES_DIFFER", dict(jr=lambda p, c: joint(ceil=cart(values=dict(CEIL2, MAX_VECTOR_LENGTH=CEIL2["MAX_VECTOR_LENGTH"] + 1))))), ("program bytes differ", "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED", dict(jr=lambda p, c: joint(prog=art(PB2)))),
                             ("role mixup", "CAND_BOUND_REF_TYPE_ROLE_MISMATCH", dict(cpin=RA)), ("identical expectations", "CAND_BOUND_ROLE_EXPECTATION_REQUIRED", dict(ept="X", ect="X")), ("bytearray echo", "CAND_BOUND_RESOLVED_MALFORMED", dict(jr=lambda p, c: joint(prog=art(target_id=bytearray(RA.target_id)))))):
            self.refuses(c, run, **kw)
        self.assertEqual(run(PB2, W.RB, jr=lambda p, c: joint(prog=art(PB2, W.RB)), decl=W.decl_of(PB2, "prog-syn-2"))["values"], [7.0])    # the second program binds to its own pins
    def test_in_place_mutation_of_a_shared_joint_answer_between_reads_refuses(self):
        j = joint(); n = []
        def r(p, c):
            n.append(1)
            if len(n) == 2: j.ceiling.values["MAX_STATE_ELEMENTS"] += 1; j.program.ceiling_values["MAX_STATE_ELEMENTS"] += 1
            return j
        self.refuses("CAND_JOINT_CHANGED_BEFORE_USE", run, jr=r)
    def test_prior_routes_are_unchanged(self):
        self.assertEqual(typed()["certification_path"], "STRICT_CANDIDATE_BOUND_TYPED_RESOURCES"); self.assertNotIn("joint_proof", typed()["artifact_binding"])
        self.assertEqual(W.bound(PA)["certification_path"], "STRICT_CANDIDATE_BOUND_ARTIFACT")

class Text(Hook, unittest.TestCase):
    def test_lone_surrogate_program_ref_is_a_controlled_refusal_on_both_bound_paths(self):
        d = dict(W.decl_of(PA, "prog-syn-1"), PROGRAM_REF=SUR)
        self.refuses("CAND_BOUND_TEXT_NOT_UTF8_ENCODABLE", lambda: A.run_candidate_program_bound(PA, T.META, SER, d, "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES), RA, OPSET, lambda r: art()))
        self.refuses("CAND_BOUND_TEXT_NOT_UTF8_ENCODABLE", lambda: A.run_candidate_program_bound_typed(PA, T.META, SER, d, "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES), RA, OPSET, lambda r: art(), RC, lambda r: cart(), "PROGRAM_REF_SYN", "CEILING_REF_SYN"))
        self.refuses("CAND_BOUND_TEXT_NOT_UTF8_ENCODABLE", run, decl=d)                                                                 # and the joint path
    def test_matching_malformed_ceiling_text_on_the_typed_and_joint_paths(self):
        """the Manager case: the program artifact's ceiling_ref and the supplied ceiling_ref are BOTH the same malformed text, so the equality check passes and the UTF-8 encode would be reached"""
        self.refuses("CAND_BOUND_TEXT_NOT_UTF8_ENCODABLE", typed, cref=SUR, pres=lambda r: art(ceiling_ref=SUR))
        self.refuses("CAND_BOUND_TEXT_NOT_UTF8_ENCODABLE", run, cref=SUR, jr=lambda p, c: joint(prog=art(ceiling_ref=SUR)))
    def test_positive_controls_and_non_str_text_and_other_bad_keys_keep_their_own_codes(self):
        d = W.decl_of(PA, "prog-syn-1"); self.assertEqual(run(decl=d)["values"], [5.0]); self.assertEqual(typed()["values"], [5.0])                 # control: normal text still passes
        self.refuses("CAND_BOUND_DECLARATION_PROGRAM_REF_DIFFERS", run, decl=dict(d, PROGRAM_REF="prog-syn-9")); self.refuses("CAND_BOUND_DECLARATION_PROGRAM_REF_DIFFERS", run, decl=dict(d, PROGRAM_REF=b"prog-syn-1"))
        self.refuses("CAND_BOUND_CEILING_REF_DIFFERS", run, cref="other"); self.refuses("CAND_BOUND_ROLE_EXPECTATION_REQUIRED", run, ept=SUR, ect=SUR)
        self.refuses("CAND_BOUND_REF_TYPE_ROLE_MISMATCH", run, ept=SUR)                                                                        # a surrogate in a supplied role type is an ordinary mismatch, never an escape
