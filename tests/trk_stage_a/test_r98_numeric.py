"""R98 item 8 (SIM; CODER_AUTHORED_EXECUTION; UNQUALIFIED; cert_hash, supplied-only PASS, the 24+8+6 corpus and the R97 refusal evidence are unchanged; no protocol/certificate/production gate change; D4/Parent stay the Manager's).
REPRODUCED AS FOUND (kept as REFUSAL-ONLY evidence): the real pipeline with the PLAIN `sqrt(close)` program (`test_r11_arithmetic.SQRT`, no abs, no typed port) accepts CANONICAL_ACCEPTANCE for the clean run, a producer-only sqrt error, a common producer+verifier error and the restored run, because the verifier's probe meets its FIRST negative at index 4 and records an identical admissible DOMAIN_FAILURE that hides the earlier successful-value errors. With `abs` first (R97 SQ) the injections fail RECORDING_VERIFICATION.
R98 adds `stage_a/candidate_s3a/sim_numeric.check`: a SEPARATE successful-value check of the SAME program over the longest successful prefix on batch, lazy, incremental and retry-safe paths against the independent reference, byte for byte, FAIL-CLOSED. Here it is also compared with a TEST-OWNED decimal oracle (a different method). LIMIT: bounded SIM comparison, not a governed general positive oracle."""
import unittest
from stage_a.candidate_s3a import sim_numeric as N
from stage_a.composer.expression import evaluator as EV
from stage_a.tracker.verification import independent_traversal as IT
from .fixtures import Rig, package
from .test_r11_arithmetic import SQRT, man, A, encode_const
from .test_r97_sqrt import Inject, SQ, bump, oracle_sqrt, B, Proxy

XS = [2.0, 3.0, 5.0, 7.0, -1.0, 4.0]      # the first negative is at index 4: three... four earlier successes are hidden by the refusal
def run(inj, mk, tag):
    rig = Rig(); pkg = package(mk(), request_id="R98-%s%d" % (tag, inj), attempt_id="A98-%s%d" % (tag, inj), order_id="O98-%s%d" % (tag, inj)); rig.issue(pkg)
    if inj == 0: return rig.pipe.run(pkg)
    with Inject(EV, IT) if inj == 2 else Inject(EV): return rig.pipe.run(pkg)
class Characterised(unittest.TestCase):
    def test_1_the_refusal_only_evidence_is_kept_plain_sqrt_is_accepted_under_every_injection_while_abs_sqrt_is_refused(self):
        for inj in (0, 1, 2, 0):      # clean, producer-only, common, restored
            r = run(inj, SQRT, "p"); self.assertTrue(r.accepted_ok, (inj, getattr(r, "stage", None)))
        for inj in (1, 2):
            r = run(inj, SQ, "a"); self.assertFalse(r.accepted_ok); self.assertEqual(r.stage, "RECORDING_VERIFICATION", inj)
        self.assertTrue(run(0, SQ, "a").accepted_ok)
class SuccessfulValues(unittest.TestCase):
    def want(self, xs): return [B(oracle_sqrt(x)) for x in xs]
    def test_2_clean_run_is_verified_on_all_four_paths_and_equals_the_test_owned_oracle_with_the_refusal_recorded_separately(self):
        r = N.check(SQRT(), {"close": XS}); self.assertEqual((r["status"], r["prefix"], r["refusal_only"]), (N.VERIFIED, 4, (4, "DOMAIN_FAILURE"))); self.assertEqual(set(r["paths"]), set(N.PATHS))
        want, k, _ = N.reference_prefix(SQRT(), {"close": XS}); self.assertEqual([B(v) for v in want], self.want(XS[:4]))      # the reference equals a different-method oracle
    def test_3_a_producer_only_and_a_common_error_are_caught_on_every_path_even_though_the_pipeline_accepts_them(self):
        for mods in ((EV,), (EV, IT)):
            with Inject(*mods): r = N.check(SQRT(), {"close": XS})
            self.assertEqual(r["status"], N.MISMATCH, mods); self.assertEqual(sorted(r["paths"]), sorted(N.PATHS))
            for p in N.PATHS: self.assertEqual(r["paths"][p][0], 0, (mods, p))      # the FIRST value already differs by one ULP
            self.assertNotEqual(B(r["paths"]["batch"][1]), B(r["paths"]["batch"][2]))
        self.assertEqual(N.check(SQRT(), {"close": XS})["status"], N.VERIFIED)      # restored
    def test_4_the_scalar_vector_and_abs_programs_are_checked_on_the_same_program_and_a_producer_only_change_is_seen_on_batch_incremental_and_retry(self):
        v = [0.0, -0.0, 1.0, 4.0, 9.0, 16.0]
        r = N.check(SQ(), {"close": v}); self.assertEqual(r["status"], N.VERIFIED, r)
        with Inject(EV): r = N.check(SQ(), {"close": v})
        self.assertEqual(r["status"], N.MISMATCH); self.assertTrue(all(r["paths"][p] is not None for p in ("batch", "incremental", "retry")), r)      # the +1 ULP on 1.0 (index 2)
        AP = man([A, {"id": "b", "op": "abs", "args": ["a"]}, {"id": "c", "op": "const", "value": encode_const(1.0)}, {"id": "d", "op": "add", "args": ["b", "c"]}], ["abs", "add", "const", "input"], ["ARITH_BINARY64", "CONST_BINARY64", "INPUT_SERIES"], "d")
        r = N.check(AP, {"close": [1.0, None, -2.0, 3.5]}); self.assertEqual((r["status"], r["prefix"]), (N.VERIFIED, 4))      # None is preserved by every path
    def test_5_fail_closed_no_prefix_unknown_program_and_a_wrong_expected_value_hold(self):
        self.assertEqual(N.check(SQRT(), {"close": [-1.0, 4.0]})["status"], N.NO_ORACLE)      # no successful prefix: nothing to credit
        self.assertEqual(N.check(SQRT(), {"close": []})["status"], N.NO_ORACLE)
        bad = SQRT(); bad["nodes"] = [{"id": "x", "op": "no_such_op", "args": []}]; self.assertEqual(N.check(bad, {"close": [1.0]})["status"], N.NO_ORACLE)
        self.assertFalse(N.GOVERNED_GENERAL_POSITIVE_ORACLE)
        saved = N.reference_prefix
        try:
            N.reference_prefix = lambda mf, s: ([2.0] * 4, 4, None)      # a wrong EXPECTED value must hold, not pass
            self.assertEqual(N.check(SQRT(), {"close": XS})["status"], N.MISMATCH)
        finally: N.reference_prefix = saved
    def test_6_removal_control_a_shared_reference_accepts_the_common_error_so_independence_is_what_the_check_depends_on(self):
        saved = N.IT.reference_evaluate
        try:
            with Inject(EV, IT):
                def shared(p, s):      # the reference is the PRODUCER again (the pre-R97 shape); its refusal is re-typed so the prefix logic still works
                    from stage_a.composer.expression.manifest import Manifest
                    try: return EV.evaluate(Manifest.from_dict(SQRT()), s)
                    except Exception as e: raise IT.RefEvalError("DOMAIN_FAILURE") from e
                N.IT.reference_evaluate = shared
                r = N.check(SQRT(), {"close": XS})
            self.assertEqual(r["status"], N.VERIFIED, "agreement of two copies of the same error passes: why expected-value independence is required")
        finally: N.IT.reference_evaluate = saved
        with Inject(EV, IT): self.assertEqual(N.check(SQRT(), {"close": XS})["status"], N.MISMATCH)
if __name__ == "__main__": unittest.main()
