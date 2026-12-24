"""R100 item 9 (S1/S2; B11 B12 B13 B14; SIM; CODER_AUTHORED_EXECUTION; bounded SIM comparison ONLY: no general numeric certification).
FOUND on R99 (tools/evidence/r100_repro_before.txt 9a/9b): `sim_numeric._paths` ignored the return of the NaN challenge and swallowed every Exception, so a retry-safe evaluator that ACCEPTED the poisoned row (returned None) or raised an UNRELATED error still sealed, read and cold-verified COMPLETE_VERIFIED.
R100: the challenge is exercised ALWAYS (before row 0 for a one-row prefix), and recovery is credited only for the SPECIFIC refusal INPUT_NOT_FINITE_BINARY64 with the accepted history unchanged and the later rows equal to the independent reference; anything else is a typed hold (NUMERIC_MISMATCH_HELD, retry path (-2, ...)). `retry_challenges` is reported."""
import contextlib, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_numeric as N, sim_composite as K
from stage_a.candidate_s3a.sim_incremental import RetrySafeIncremental as RSI
from stage_a.composer.expression.manifest import Manifest
from . import test_r98_composite as T
from . import test_r93_incremental as I93
NAN = "INPUT_NOT_FINITE_BINARY64"
def isnan(v): return v is not None and v != v
class ProbeNone(RSI):
    def push(self, row):
        if any(isnan(v) for v in row.values()): return None      # (a) the poisoned push is silently accepted
        return super().push(row)
class ProbeRaise(RSI):
    def push(self, row):
        if any(isnan(v) for v in row.values()): raise RuntimeError("unrelated")      # (b) an unrelated error
        return super().push(row)
class ProbeAdvance(RSI):
    def push(self, row):
        if any(isnan(v) for v in row.values()):
            try: return super().push(row)
            finally: self._rows.append({k: 0.0 for k in row})      # the refusal is right but the accepted history was changed
        return super().push(row)
@contextlib.contextmanager
def probe(cls):
    keep = N.RetrySafeIncremental; N.RetrySafeIncremental = cls
    try: yield
    finally: N.RetrySafeIncremental = keep
def series_for_93():
    m = I93.mk(); return m, {"num": [9., 8., 6., 4.], "den": [3., 2., 3., 1.]}
class Probes(unittest.TestCase):
    def test_1_the_real_retry_path_is_exercised_refused_with_the_specific_code_and_credited(self):
        m, s = series_for_93(); r = N.check(m, s); self.assertEqual(r["status"], N.VERIFIED); self.assertEqual([c[1:] for c in r["retry_challenges"]], [[NAN, 0]]); self.assertEqual(r["retry_challenges"][0][0], 2)
        from . import test_r98_numeric as T98
        r1 = N.check(T98.SQRT(), {"close": [4.]}); self.assertEqual(r1["status"], N.VERIFIED); self.assertEqual(r1["retry_challenges"][0][0], 0, "a one-row prefix is challenged before row 0: recovery is never credited unexercised")
    def test_2_a_swallowed_or_unrelated_or_history_changing_challenge_is_a_typed_hold_for_the_93_program(self):
        m, s = series_for_93()
        for cls in (ProbeNone, ProbeRaise, ProbeAdvance):
            with probe(cls): r = N.check(m, s)
            self.assertEqual(r["status"], N.MISMATCH, cls.__name__); self.assertEqual(r["paths"]["retry"][0], -2, cls.__name__)
    def test_3_the_composite_is_held_before_any_effect_under_each_probe_and_the_four_challenges_per_cold_check_are_each_exercised(self):
        for cls in (ProbeNone, ProbeRaise, ProbeAdvance):
            with probe(cls):
                with self.assertRaises(Refusal) as cm: T.done()
            self.assertIn("NOT_VERIFIED_HELD", cm.exception.code, cls.__name__)
        k, a, s = T.done(); self.assertEqual(k.read(a)["status"], "COMPLETE_VERIFIED")
        seen = []
        real = RSI.push
        def spy(self, row):
            if any(isnan(v) for v in row.values()):
                try: return real(self, row)
                except Refusal as e: seen.append(e.code); raise
            return real(self, row)
        RSI.push = spy
        try: self.assertEqual(K.verify_cold(K.carry(k.f, k.evidence, a))["status"], "COMPLETE_VERIFIED")
        finally: RSI.push = real
        self.assertEqual(seen, [NAN] * 20, "R102 (dated 2026-12-16): was [NAN] * 4. Each of the four checks keeps its ONE R100 challenge and now ALSO makes the R102 state challenge: refusals at the first row, twice at a middle row and at the last row (4 more), each refused with the specific code (4 x (1 + 4) = 20)")
    def test_4_a_probe_installed_after_sealing_makes_warm_and_cold_reads_inconsistent_not_complete(self):
        k, a, s = T.done()
        for cls in (ProbeNone, ProbeRaise):
            with probe(cls):
                self.assertEqual(k.read(a)["status"], "INCONSISTENT", cls.__name__); self.assertNotEqual(K.verify_cold(K.carry(k.f, k.evidence, a))["status"], "COMPLETE_VERIFIED", cls.__name__)
    def test_5_removal_control_the_r99_shape_credits_each_probe(self):
        m, s = series_for_93()
        # build the R99 retry loop inline and show it credits the probes
        def r99_retry(cls):
            M = Manifest.from_dict(__import__("copy").deepcopy(m)); names = list(s); r = cls(M); got = []
            for i in range(4):
                if i == 2:
                    try: r.push({nm: float("nan") for nm in names})
                    except Exception: pass
                got.append(r.push({nm: s[nm][i] for nm in names}))
            return got
        base = r99_retry(RSI)
        for cls in (ProbeNone, ProbeRaise): self.assertEqual(r99_retry(cls), base, "the R99 loop cannot tell the probes from the real path")
    def test_6_removing_the_rebuild_is_still_held_and_the_finite_zero_and_missing_controls_are_kept(self):
        m, s = series_for_93(); keep = RSI._rebuild
        class Empty(RSI):
            def _rebuild(self): return N.IncrementalEvaluator(self._m)
        with probe(Empty): r = N.check(m, s)
        self.assertEqual(r["status"], N.MISMATCH); self.assertTrue(any(v is not None for v in r["paths"].values()))
        self.assertEqual(N.check(__import__("tests.trk_stage_a.test_r98_numeric", fromlist=["x"]).SQRT(), {"close": [0.]})["status"], N.VERIFIED)
        self.assertEqual(N.check(__import__("tests.trk_stage_a.test_r98_numeric", fromlist=["x"]).SQRT(), {"close": [None]})["status"], N.NO_ORACLE)
if __name__ == "__main__": unittest.main()
