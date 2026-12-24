"""R81 joint-approval controls on the SIM joint source: ABA (revoke then restore changes the joint version and sequence), rollback of the sequence is NOT possible through the API, aliases are copies, a refusal evaluates nothing. LIMIT (stated, not closed): the SIM joint answer is SELF-ASSERTED by the same process that evaluates; it proves the runtime refuses what the answer says, not that the answer is true. No second registry, no fallback to separate reads. SIMULATION; CODER_AUTHORED_EXECUTION."""
from stage_a.errors import Refusal
from . import r81_world as W
from .test_r81_value_chain import _Base
from .test_r79_binding_snapshots import RA, RC

class Joint(_Base):
    def d(self):
        self.admit("P1", 110.0, 3.0, 8); return self.derive(20)
    def test_1_aba_revoke_then_restore_yields_a_new_version_and_sequence(self):
        j0 = self.auth.resolve(RA, RC); self.auth.mutate_program(RA, revoked=True); j1 = self.auth.resolve(RA, RC); self.auth.mutate_program(RA, revoked=False); j2 = self.auth.resolve(RA, RC)
        self.assertEqual((j0.program.revoked, j1.program.revoked, j2.program.revoked), (False, True, False))
        self.assertEqual(len({j0.joint_version, j1.joint_version, j2.joint_version}), 3); self.assertEqual(j2.decision_seq, j0.decision_seq + 2)        # same CONTENT as j0 but a different version: an ABA is visible
    def test_2_revocation_is_refused_with_the_exact_code_and_restoration_evaluates_again(self):
        d = self.d(); self.assertEqual(self.evaluate(d)[0], 113.0); self.auth.mutate_program(RA, revoked=True)
        with self.assertRaises(Refusal) as r: self.evaluate(d)
        self.assertEqual(r.exception.code, "CAND_BOUND_ARTIFACT_REVOKED"); self.auth.mutate_program(RA, revoked=False); self.assertEqual(self.evaluate(d)[0], 113.0)
    def test_3_an_empty_joint_source_is_held_with_its_exact_code_and_returned_objects_are_copies(self):
        a = W.SC.SimJointAuthority(); self.assertIsNone(a.resolve(RA, RC).program)
        with self.assertRaises(Refusal) as r: self.evaluate(self.d(), auth=a)
        self.assertEqual(r.exception.code, "CAND_JOINT_PROOF_MISSING_HELD")      # observed: an empty answer is held as a missing proof
        self.assertIsNot(self.auth.resolve(RA, RC).program, self.auth.resolve(RA, RC).program); self.assertEqual(self.auth.resolve(RA, RC).program, self.auth.resolve(RA, RC).program)
    def test_4_no_program_evaluation_runs_after_a_joint_refusal(self):
        from stage_a.composer.expression import evaluator as real
        d = self.d(); self.auth.mutate_program(RA, revoked=True); calls = []; orig = real.evaluate
        real.evaluate = lambda *a, **k: calls.append(1) or orig(*a, **k)
        try:
            with self.assertRaises(Refusal) as r: self.evaluate(d)
        finally: real.evaluate = orig
        self.assertEqual((r.exception.code, calls), ("CAND_BOUND_ARTIFACT_REVOKED", []))
