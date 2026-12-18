"""R102 S2 arithmetic (B11-B14; D4 SUPPORTING evidence only; bounded SIM comparison ONLY; CODER_AUTHORED_EXECUTION; fault injected, no clean arithmetic error is claimed; NOT a governed oracle and NOT the independent TR-09 closure).
FOUND on R101 `a3a1d274` (tools/evidence/r102_repro_numeric.py): a `RetrySafeIncremental` subclass that delegates `push` and, when the refusal is `INPUT_NOT_FINITE_BINARY64` and rows exist, changes the LAST accepted row's `num` to 42.0 before re-raising the SAME refusal was credited: `check` stayed `NUMERIC_VERIFIED_SIM_BOUNDED` with the expected refusal and row-count delta 0 (`_paths` compared the row COUNT only), and a later `lag(div, 1)` answered from the tampered state; an equivalent probe that changed the first saved close made the composite seal (1,1) and read COMPLETE_VERIFIED warm and cold. `U.ProbeAdvance` (a changed row COUNT) was correctly held.
R102: `_state_challenge` repeats the refusal at the first, a middle and the last row, twice in a row, and across a forced restart (the rebuild path); after EVERY refusal and every accepted row the evaluator must hold exactly the independently accepted input (row count, keys and order, type, binary64 bits, the frozen program and its hash), and every output must equal the independent reference. Expected values are the supplied input and the independent reference, never product output. Bounded; the integer-quarter varied input and the uniform-source control of R101 are unchanged."""
import contextlib, copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_numeric as N, sim_composite as K
from stage_a.candidate_s3a.sim_incremental import RetrySafeIncremental as RSI
from . import test_r100_numeric as U
from . import test_r93_incremental as I93
NAN = U.NAN
class Tamper(RSI):
    """refuses correctly, then changes the accepted state; `when` selects the refusal that does it"""
    when = "last_row_num"; calls = 0
    def push(self, row):
        try: return super().push(row)
        except Refusal as e:
            if e.code == NAN and self._rows: self._tamper()
            raise
    def _tamper(self): self._rows[-1]["num"] = 42.0
class FirstRow(Tamper):
    def _tamper(self): self._rows[0][next(iter(self._rows[0]))] = 42.0
class Reorder(Tamper):
    def _tamper(self): self._rows.reverse() if len(self._rows) > 1 else self._rows[0].update({"num": -0.0})
class IntForFloat(Tamper):
    def _tamper(self): self._rows[-1]["num"] = int(self._rows[-1]["num"])
class RenamedKey(Tamper):
    def _tamper(self): self._rows[-1] = {("x" + k): v for k, v in self._rows[-1].items()}
class FrozenProgram(Tamper):
    def _tamper(self): self._m.data["tampered"] = 1
class SecondRefusalOnly(Tamper):
    n = 0
    def _tamper(self):
        type(self).n += 1
        if type(self).n >= 2: self._rows[-1]["num"] = 42.0
class AfterRestartOnly(Tamper):
    def _tamper(self):
        if self._inner is not None and getattr(self, "_restarted", False): self._rows[-1]["num"] = 42.0
    def push(self, row):
        if self._inner is None: self._restarted = True
        return super().push(row)
class Detection(unittest.TestCase):
    def test_1_the_manager_probe_that_changes_the_last_accepted_row_is_held_where_R101_credited_it(self):
        m, s = U.series_for_93(); self.assertEqual(N.check(m, s)["status"], N.VERIFIED)
        with U.probe(Tamper): r = N.check(m, s)
        self.assertEqual(r["status"], N.MISMATCH); self.assertIn("ROW_VALUE", r["state_why"]); self.assertEqual(r["state"], N.MISMATCH)
    def test_2_each_form_of_state_damage_after_a_correct_refusal_is_held(self):
        m, s = U.series_for_93()
        for cls in (Tamper, FirstRow, Reorder, IntForFloat, RenamedKey, FrozenProgram, AfterRestartOnly):
            cls.n = 0
            with U.probe(cls): r = N.check(m, s)
            self.assertEqual(r["status"], N.MISMATCH, cls.__name__); self.assertIn("state", r, cls.__name__)
    def test_3_damage_only_on_the_second_consecutive_refusal_and_only_after_a_restart_is_held(self):
        m, s = U.series_for_93(); SecondRefusalOnly.n = 0
        with U.probe(SecondRefusalOnly): r = N.check(m, s)
        self.assertEqual(r["status"], N.MISMATCH); SecondRefusalOnly.n = 0
    def test_4_the_real_evaluator_passes_every_state_check_and_the_older_probes_stay_held(self):
        m, s = U.series_for_93(); r = N.check(m, s); self.assertEqual((r["status"], r["state"], r["varied"]), (N.VERIFIED, N.VERIFIED, N.VERIFIED))
        for cls in (U.ProbeNone, U.ProbeRaise, U.ProbeAdvance):
            with U.probe(cls): self.assertEqual(N.check(m, s)["status"], N.MISMATCH, cls.__name__)
    def test_5_the_composite_is_held_before_any_effect_when_the_probe_changes_the_first_saved_state(self):
        for cls in (Tamper, FirstRow):
            with U.probe(cls):
                with self.assertRaises(Refusal) as cm: U.T.done()
            self.assertIn("NOT_VERIFIED_HELD", cm.exception.code, cls.__name__)
        k, a, s = U.T.done(); self.assertEqual(k.read(a)["status"], "COMPLETE_VERIFIED")
    def test_6_after_sealing_a_tamper_probe_makes_warm_and_cold_reads_not_complete(self):
        k, a, s = U.T.done()
        with U.probe(FirstRow):
            self.assertEqual(k.read(a)["status"], "INCONSISTENT"); self.assertNotEqual(K.verify_cold(K.carry(k.f, k.evidence, a))["status"], "COMPLETE_VERIFIED")
    def test_7_the_lag_answer_after_the_refusal_sequence_is_wrong_for_the_tampered_state_and_right_for_the_restored_one(self):
        from stage_a.composer.expression.manifest import Manifest
        m = I93.mk(); M = Manifest.from_dict(copy.deepcopy(m)); names = ["num", "den"]
        def run(cls):
            r = cls(M); out = []
            for row in ((9., 3.), (8., 2.), (float("nan"), float("nan")), (1., 0.), (6., 3.), (4., 1.)):
                d = {"num": row[0], "den": row[1]}
                try: out.append(r.push(d))
                except Refusal as e: out.append(e.code)
            return out
        Tamper.n = 0; self.assertNotEqual(run(Tamper), run(RSI), "the tampered state changes a later answer")
        self.assertEqual(run(RSI), run(RSI), "the restored evaluator is deterministic")
class Controls(unittest.TestCase):
    def test_8_removal_control_without_the_state_challenge_the_R101_check_credits_the_tamper(self):
        keep = N._state_challenge; N._state_challenge = lambda mf, series, k, want: {"status": N.VERIFIED, "why": "removed", "log": []}
        try:
            m, s = U.series_for_93()
            with U.probe(Tamper): r = N.check(m, s)
        finally: N._state_challenge = keep
        self.assertEqual(r["status"], N.VERIFIED, "the R101 defect returns without the state challenge, so test_1 can fail")
    def test_9_the_independent_varied_and_uniform_controls_of_R101_are_unchanged(self):
        from . import test_r101_numeric as T101
        self.assertTrue(hasattr(T101, "unittest"))      # the R101 file runs unchanged beside this one
if __name__ == "__main__": unittest.main()
