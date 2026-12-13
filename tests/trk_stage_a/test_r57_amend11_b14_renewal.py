"""R57 amendment 11 (item 3): the renewal exemption is bound to the ACTUAL fresh adjudication (an unforgeable Adjudication minted by the l2_scope judge for this token), coverage claims are ONE immutable validated snapshot with a closed vocabulary, and a resolver exception is bounded. SIMULATION only; synthetic."""
import unittest
from stage_a.errors import Refusal
from stage_a.tracker import reverification as RV, reverify_scheduler as RS, l2_scope as L2S
from . import test_r57_amend10_b14_renewal as _R
from .test_r38_composition import AP

class Fx(unittest.TestCase):
    def runTest(self): pass
    def setUp(self):
        self.f = _R.FreshRenewalReResolvesApplicability("test_a_resolved_exact_scope_renews_and_delivers_and_the_resolver_is_called_again_at_the_renewal"); self.f.setUp(); f = self.f
        self.c, self.key, self.fk = f.c, f.key, f.fk; self.assertEqual(f.deliver("a", 12, 20), "DELIVERED"); f.mode[0] = _R.mk(revoked=True)          # t10 valid exemption; the scope is then REVOKED
    def fresh(self, now=70, record=False):
        c = self.c; tok = c.request_reverification(self.key, "SCHEDULED")
        res = RV.reverify_accepted(c, journal=self.f.rig.journals.journal(self.fk.namespace()), store=self.f.rig.store, feature_key=self.fk, now=now, max_age=50, record=record, token=tok, l2_resolver=self.f.resolver); return tok, res[0]
    def healthy(self, now): return self.f.health(now)
    def test_the_prototype_recorder_takes_no_caller_coverage_or_basis_and_a_non_proof_exemption_is_refused(self):
        """Amendment 12: `record_accepted_result` has no `covers`/`l2_basis` parameter (a caller cannot claim L2_NOT_REQUIRED, SEGMENTS, ROWS or a bare label there); its only exemption input is an issued Adjudication."""
        tok, res = self.fresh()
        for kw in (dict(covers=("L2_NOT_REQUIRED",)), dict(covers=("SEGMENTS",)), dict(covers=("L2",)), dict(covers=("ROWS",)), dict(l2_basis=self.c.l2_basis(self.key)), dict(covers=("SEGMENTS",), l2_basis=self.c.l2_basis(self.key))):
            with self.subTest(kw=kw):
                with self.assertRaises(TypeError): RV.record_accepted_result(self.c, res, self.fk, 70, 50, tok, **kw)
                self.assertNotEqual(self.healthy(71), "HEALTHY"); self.assertNotEqual(self.f.deliver("x", 71, 80), "DELIVERED")
        for bad in (self.c.l2_basis(self.key), ("L2_NOT_REQUIRED",), object(), "proof"):
            with self.subTest(exemption=bad):
                with self.assertRaises(Refusal) as e: RV.record_accepted_result(self.c, res, self.fk, 70, 50, tok, exemption=bad)
                self.assertEqual(e.exception.code, "L2_NOT_REQUIRED_BASIS_MISSING_OR_MISMATCH"); self.assertNotEqual(self.healthy(71), "HEALTHY")
    def test_the_Core_refuses_an_unknown_coverage_name_directly(self):
        tok, res = self.fresh()
        for bad in (("L2",), ("l2_not_required",), ("SEGMENTS", "everything"), (1,), ("",)):
            with self.subTest(bad=bad):
                with self.assertRaises(Refusal) as e: self.c.record_verification(self.key, self.fk.feature_version, "REQUIRED", "PASS", "PASS", 70, 50, "v", "d", token=tok, covers=bad)
                self.assertEqual(e.exception.code, "COVERAGE_CLAIM_INVALID")
    def test_a_changing_iterable_of_coverage_claims_is_refused_not_snapshotted_differently(self):
        tok, res = self.fresh(); seq = [(), ("L2_NOT_REQUIRED",), ()]
        def gen():
            for x in seq: yield from x
        with self.assertRaises(Refusal) as e: self.c.record_verification(self.key, self.fk.feature_version, "REQUIRED", "PASS", "PASS", 70, 50, "v", "d", token=tok, covers=iter(["L2_NOT_REQUIRED"]))
        self.assertEqual(e.exception.code, "COVERAGE_CLAIM_INVALID")
        class Flip:
            n = 0
            def __iter__(s): s.n += 1; return iter(() if s.n % 2 else ("L2_NOT_REQUIRED",))
        with self.assertRaises(Refusal) as e: self.c.record_verification(self.key, self.fk.feature_version, "REQUIRED", "PASS", "PASS", 70, 50, "v", "d", token=tok, covers=Flip())
        self.assertEqual(e.exception.code, "COVERAGE_CLAIM_INVALID"); self.assertNotEqual(self.healthy(71), "HEALTHY")
    def test_the_adjudication_cannot_be_forged_or_replayed_and_a_genuine_fresh_one_for_a_still_valid_scope_renews(self):
        with self.assertRaises(Exception): L2S.Adjudication("s", "1", "S", "C", "tok", "NOT_REQUIRED_ADMITTED", object())
        self.f.mode[0] = _R.mk()          # the scope is valid again
        out = self.f.renew(self.f.resolver); self.assertEqual([i.outcome for i in out], ["VERIFIED"]); self.assertEqual(self.f.deliver("c", 71, 80), "DELIVERED")          # control: genuine fresh adjudication renews (record)
    def test_a_resolver_RuntimeError_in_a_triggered_pass_is_bounded_and_unrelated_work_is_preserved(self):
        f = self.f; f.mode[0] = lambda *a: (_ for _ in ()).throw(RuntimeError("resolver down"))
        out = f.renew(f.resolver); self.assertEqual(len(out), 1); self.assertNotEqual(out[0].outcome, "VERIFIED"); self.assertNotEqual(self.healthy(71), "HEALTHY")
        s, why, proof = L2S.adjudicate(f.resolver, AP.scope_ref, AP.contract_ref, self.fk.key(), self.fk.feature_version, "t", "d"); self.assertEqual((s, proof), ("UNAVAILABLE", None)); self.assertIn("RESOLVER_ERROR", why)
        self.assertEqual(L2S.judge_l2_scope(f.resolver, AP.scope_ref, AP.contract_ref, self.fk.key(), self.fk.feature_version)[0], "UNAVAILABLE")
class ProofBinding(Fx):
    def proof(self, scope="SCOPE-REF-SUPPLIED", contract="CONTRACT-REF-SUPPLIED", token=None, resolver=None, state_ok=True):
        tok = token if token is not None else self.c.request_reverification(self.key, "SCHEDULED"); self.tok = tok
        st, why, pf = L2S.adjudicate(resolver or _R.mk(), scope, contract, self.key, self.fk.feature_version, tok, "d"); return tok, pf
    def rec(self, tok, pf, covers=("L2_NOT_REQUIRED",)): self.c.record_verification(self.key, self.fk.feature_version, "REQUIRED", "PASS", "PASS", 70, 50, "v", "d", token=tok, covers=covers, l2_basis=pf)
    def test_control_a_proof_for_this_subject_version_token_and_the_durable_refs_records_and_renews(self):
        tok, pf = self.proof(); self.assertIsNotNone(pf); self.rec(tok, pf); self.assertEqual(self.healthy(71), "HEALTHY")
    def test_a_proof_for_other_refs_another_token_or_a_non_exempting_state_is_refused(self):
        tok, pf = self.proof(scope="OTHER-S", contract="OTHER-C"); self.assertIsNotNone(pf)
        with self.assertRaises(Refusal) as e: self.rec(tok, pf)
        self.assertEqual(e.exception.code, "L2_NOT_REQUIRED_BASIS_MISSING_OR_MISMATCH")
        tok, pf = self.proof(); other = self.c.request_reverification(self.key, "SCHEDULED")          # a proof minted for the EARLIER token
        with self.assertRaises(Refusal) as e: self.rec(other, pf)
        self.assertEqual(e.exception.code, "L2_NOT_REQUIRED_BASIS_MISSING_OR_MISMATCH")
        tok, pf = self.proof(resolver=_R.mk(revoked=True)); self.assertIsNone(pf)
        with self.assertRaises(Refusal) as e: self.rec(tok, pf)
        self.assertEqual(e.exception.code, "L2_NOT_REQUIRED_BASIS_MISSING_OR_MISMATCH"); self.assertNotEqual(self.healthy(71), "HEALTHY")
    def test_a_caller_exemption_label_never_covers_a_reaffirmation_and_duplicates_persist_once(self):
        tok = self.c.request_reverification(self.key, "SCHEDULED"); self.assertFalse(self.c.reaffirm_health(self.key, tok, covers=("L2_NOT_REQUIRED",))); self.assertNotEqual(self.healthy(71), "HEALTHY")
        import json
        tok = self.c.request_reverification(self.key, "SCHEDULED"); self.c.record_verification(self.key, self.fk.feature_version, "REQUIRED", "FAIL", "PASS", 72, 50, "v", "d2", token=tok, covers=["SEGMENTS", "ROWS", "SEGMENTS"])
        cov = [json.loads(r.body_json).get("covers") for r in self.c._j.read_from(1) if "covers" in r.body_json]; self.assertEqual(cov[-1], ["ROWS", "SEGMENTS"])

if __name__ == "__main__": unittest.main()
