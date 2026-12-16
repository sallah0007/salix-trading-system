"""R101 item 27 (S2; B11 B12 B13; bounded SIM only; CODER_AUTHORED_EXECUTION; `qualified` stays False; NOT a governed positive oracle).
FOUND on R100 (Manager observation, reproduced in tools/evidence/r101_repro_before.txt section 27 for the default source): the numeric check compared the four producers with the independent reference ONLY over the supplied series; for a UNIFORM series a window operator and "the current value" coincide, so a producer whose `rolling_mean` ignored its window still verified on the connected path (uneven input held with 1648 differences).
R101: `N.check` additionally runs the SAME program through the SAME four producer paths over an independently generated UNEVEN input (`varied_input`: integer quarters `q[t] = 400 + 2t + int(t >= j)`, exactly representable in binary64) against the verifier's independent reference; a difference is MISMATCH (`varied` / `varied_why`); a uniform supplied series whose varied challenge cannot run is NO_ORACLE, never a pass.
The expected values below are computed from INTEGERS here (`(q[t]-q[t-w]) / (4*w)`), not by any repo evaluator or by the arithmetic the checker uses; big-endian doubles are compared. Every patch is restored in `finally`."""
import struct, unittest
from stage_a.candidate_s3a import sim_numeric as N, sim_composite as K, sim_stored_values as SV
from stage_a.composer.expression import evaluator as EV
from stage_a.composer.expression.manifest import Manifest
from stage_a.candidate_s3a.sim_fixtures.fx_fixtures import momentum_manifest
from . import test_r98_integrated as I
B = lambda x: None if x is None else struct.pack(">d", x)
def q_series(j, sign): return [400 + 2 * t + sign * int(t >= j) for t in range(30)]
def expected(q, w): return [None if t < w else (q[t] - q[t - w]) / (4 * w) for t in range(30)]
def mutant_window(real):
    def w(node, op, t, get):
        if op == "rolling_mean":      # the window MEAN is replaced by the current value, but warm-up and missing propagation are kept: ONLY uneven input can tell
            vals = [get(node["args"][0], i) for i in range(t - node["n"] + 1, t + 1)] if t - node["n"] + 1 >= 0 else [None]
            return None if any(x is None for x in vals) else vals[-1]
        return real(node, op, t, get)
    return w
class Oracle(unittest.TestCase):
    def test_1_116_integer_cases_every_producer_path_equals_the_integer_oracle(self):
        n = errs = 0; cases = 0
        for w in (3, 5):
            mf = momentum_manifest(window=w)
            for sign in (1, -1):
                for j in range(1, 30):
                    cases += 1; q = q_series(j, sign); close = [x / 4 for x in q]; want = expected(q, w); got = N._paths(mf, {"close": close}, 30, poison=False)
                    for p in N.PATHS:
                        for t in range(30):
                            n += 1; errs += B(got[p][t]) != B(want[t])
        self.assertEqual((cases, n, errs), (116, 13920, 0), "116 cases x 4 paths x 30 indices: every double equals the integer oracle")
    def test_2_the_oracle_can_fail_a_window_ignoring_producer_differs_from_the_integer_oracle(self):
        real = EV._window_value; EV._window_value = mutant_window(real)
        try:
            mf = momentum_manifest(window=3); q = q_series(7, 1); got = EV.evaluate(Manifest.from_dict(mf), {"close": [x / 4 for x in q]})
        finally: EV._window_value = real
        want = expected(q, 3); self.assertGreater(sum(B(got[t]) != B(want[t]) for t in range(30)), 0, "the mutant is visible to the integer oracle")
class Connected(unittest.TestCase):
    UNIFORM = ({"close": [100.0] * 30}, None)
    def uniform(self):
        series = {"close": [100.0] * 30}; return (series, SV.H(series["close"]))
    def run_check(self, mutant, source=None):
        real = EV._window_value
        if mutant: EV._window_value = mutant_window(real)
        try: return N.check(momentum_manifest(window=3), (source or self.uniform())[0])
        finally: EV._window_value = real
    def test_3_a_uniform_series_with_the_window_mutant_is_detected_by_the_varied_challenge(self):
        r = self.run_check(False); self.assertEqual((r["status"], r["varied"]), (N.VERIFIED, N.VERIFIED))
        r = self.run_check(True); self.assertEqual(r["status"], N.MISMATCH, r); self.assertEqual(r["varied"], N.MISMATCH); self.assertIn("varied-input differences", r["varied_why"])
    def test_4_through_the_connected_numeric_leg_the_mutant_holds_with_a_uniform_source_and_restored_passes(self):
        f, c, L, v, s, e = I.mk(); src = self.uniform(); images = f.images(); has = lambda ps: any(p.startswith("NUMERIC_NOT_VERIFIED") for p in ps)
        self.assertFalse(has(K.numeric_leg(images, src)[1]), "restored: the numeric leg verifies (the STORED-value leg is bound to the recorded source and is reported apart)")
        real = EV._window_value; EV._window_value = mutant_window(real)
        try: problems = K.numeric_leg(images, src)[1]
        finally: EV._window_value = real
        self.assertTrue(has(problems), problems); self.assertFalse(has(K.numeric_leg(images, src)[1]), "restored again")
    def test_5_removal_control_without_the_varied_challenge_the_uniform_mutant_verifies(self):
        keep = N._varied_challenge; keep_adv = N._adversarial; N._varied_challenge = lambda mf, names: {"status": N.VERIFIED, "prefix": 30, "why": "removed"}; N._adversarial = lambda mf, names: None      # R105 (edited openly, 2026-12-17): the R105 order-sensitive challenge ALSO discriminates this mutant, so the control removes BOTH challenges to restore the R100 defect
        try: r = self.run_check(True)
        finally: N._varied_challenge = keep; N._adversarial = keep_adv
        self.assertEqual(r["status"], N.VERIFIED, "this is the R100 defect the challenges close")
    def test_6_a_uniform_series_whose_challenge_cannot_run_is_no_oracle_not_a_pass(self):
        keep = N._varied_challenge; N._varied_challenge = lambda mf, names: {"status": N.NO_ORACLE, "prefix": 0, "why": "forced"}
        try: r = self.run_check(False)
        finally: N._varied_challenge = keep
        self.assertEqual(r["status"], N.NO_ORACLE); self.assertIn("uniform", r["why"])
    def test_7_the_varied_input_is_uneven_distinct_per_name_and_binary64_exact(self):
        v = N.varied_input(["a", "b"]); self.assertNotEqual(v["a"], v["b"]); self.assertGreaterEqual(len(set(v["a"])), 30); self.assertTrue(all(x * 4 == int(x * 4) for x in v["a"]))
    def test_8_nothing_is_left_patched(self): self.assertEqual(EV._window_value.__name__, "_window_value")
if __name__ == "__main__": unittest.main()
