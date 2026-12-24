"""R103 S2 arithmetic discrimination (B11-14, TR-09 supporting; bounded SIM; CODER_AUTHORED_EXECUTION; `qualified` False; NOT a governed positive oracle; exact big-endian bits, no epsilon).
FOUND on R102 (tools/evidence/r103_repro_numeric.py; the tip's output is quoted in the closeout): (1) a manifest whose reference REJECTS row 2 (DOMAIN_FAILURE) still received NUMERIC_VERIFIED_SIM_BOUNDED because `_varied(series)` tested the WHOLE supplied series, including the rejected suffix, while the accepted prefix [5,5] was uniform; (2) the 30-row varied challenge could not reach a window of 30 or more, and the supplied series then stood in for it, so a window-ignoring mutant on a linear 0..35 series with window 31 was credited.
R103: discrimination comes ONLY from the accepted prefix (never the rejected suffix) or from an independent challenge that GROWS (30/64/128/256/512 rows, the resource bound) until the composed lag/window warmup is passed and at least 3 results are defined and finite; otherwise a typed NO_POSITIVE_ORACLE_HELD (never a credit). NAMED LIMITS: windows beyond ~500 rows are NO_ORACLE; the challenge input domain is positive quarter-integers (a manifest needing another domain is NO_ORACLE unless the accepted prefix itself is varied and has >= 3 defined results); the verifier is verifier-authored (not an appointed oracle)."""
import unittest
from stage_a.candidate_s3a import sim_numeric as N
from stage_a.composer.expression import evaluator as EV
from stage_a.candidate_s3a.sim_fixtures.fx_fixtures import momentum_manifest
from .test_r101_numeric import mutant_window
DIV = {"schema": "SALIX_EXPR_MANIFEST_V1", "feature_id": "dv", "feature_version": "1", "instrument": "XAUUSD", "timeframe": "H4", "inputs": ["close", "ref"],
       "nodes": [{"id": "a", "op": "input", "name": "close"}, {"id": "b", "op": "input", "name": "ref"}, {"id": "c", "op": "sub", "args": ["a", "b"]}, {"id": "d", "op": "div", "args": ["a", "c"]}], "output": "d", "fit_refs": [],
       "declared_opcodes": ["div", "input", "sub"], "declared_capabilities": ["ARITH_BINARY64", "INPUT_SERIES"]}
def check_mutant(mf, series, mutant):
    real = EV._window_value
    if mutant: EV._window_value = mutant_window(real)
    try: return N.check(mf, series)
    finally: EV._window_value = real
class Prefix(unittest.TestCase):
    def test_1_a_rejected_suffix_never_supplies_the_discrimination(self):
        r = N.check(DIV, {"close": [5., 5., 6.], "ref": [4., 4., 6.]}); self.assertEqual(r["status"], N.NO_ORACLE); self.assertEqual(r["refusal_only"], (2, "DOMAIN_FAILURE"))
        r = N.check(DIV, {"close": [5., 7., 8., 9.], "ref": [4., 4., 4., 9.]}); self.assertEqual(r["status"], N.NO_ORACLE, "accepted prefix [5,7,8] is varied but only 3 rows at the minimum: see test_2 for a longer varied prefix")
    def test_2_a_varied_accepted_prefix_alone_never_stands_in_for_the_independent_challenge(self):
        close = [5., 6., 7., 8., 9., 10.]; ref = [4., 4.5, 5., 5.5, 6., 10.]
        r = N.check(DIV, {"close": close, "ref": ref}); self.assertEqual(r["status"], N.NO_ORACLE, r.get("why")); self.assertIs(r["prefix_varied"], True); self.assertEqual(r["prefix"], 5)
    def test_3_the_uniform_prefix_and_flat_and_missing_series_are_not_credited(self):
        for ser in ({"close": [3., 3.]}, {"close": [None] * 10}, {"close": [3., 3., 5.]}):
            self.assertEqual(N.check(momentum_manifest(), ser)["status"], N.NO_ORACLE, ser)
class Windows(unittest.TestCase):
    def test_4_the_window_ignoring_mutant_is_detected_at_widths_29_to_32_and_longer_on_a_linear_uniform_and_flat_series(self):
        for w in (29, 30, 31, 32, 40, 100):
            mf = momentum_manifest(window=w)
            for name, ser in (("linear", [float(i) for i in range(w + 6)]), ("flat", [100.0] * (w + 6))):
                good = check_mutant(mf, {"close": ser}, False); bad = check_mutant(mf, {"close": ser}, True)
                self.assertEqual(good["status"], N.VERIFIED, (w, name, good.get("why"))); self.assertEqual(bad["status"], N.MISMATCH, (w, name)); self.assertEqual(bad["varied"], N.MISMATCH, (w, name))
    def test_5_beyond_the_resource_bound_the_result_is_a_typed_no_oracle_not_a_credit(self):
        mf = momentum_manifest(window=600); r = N.check(mf, {"close": [float(i) for i in range(640)]}); self.assertEqual(r["status"], N.NO_ORACLE); self.assertIn("resource bound", r["why"])
    def test_6_removal_controls_without_the_growth_the_mutant_at_window_31_is_not_detected_and_with_a_stubbed_challenge_the_rejected_suffix_is_credited(self):
        keep2 = N.LENGTHS; N.LENGTHS = (30,)
        try: r = check_mutant(momentum_manifest(window=31), {"close": [float(i) for i in range(36)]}, True)
        finally: N.LENGTHS = keep2
        self.assertNotEqual(r["status"], N.MISMATCH, "with only the 30-row challenge the mutant at window 31 is not detected: test_4 fails without the growth")
        keep = N._varied_challenge; N._varied_challenge = lambda mf, names: {"status": N.VERIFIED, "prefix": 30, "why": "removed"}
        try: old = N.check(DIV, {"close": [5., 5., 6.], "ref": [4., 4., 6.]})["status"]
        finally: N._varied_challenge = keep
        self.assertEqual(old, N.VERIFIED, "with the challenge stubbed the rejected-suffix series is credited: test_1 depends on the challenge, not on the supplied series")
if __name__ == "__main__": unittest.main()
