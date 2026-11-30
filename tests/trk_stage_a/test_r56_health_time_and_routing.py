"""R56 D18/D8 functional review. Executed probes before repair: derive_silence(10, inf, 'EXPECTED') returned None (an infinite expiry never went STALE); NaN/bool accepted, str crashed with TypeError; check_envelope accepted EFFECTIVE_FROM=NaN (`EFFECTIVE_TO < NaN` False) and crashed on a str;
ExpectationAssertion refused valid negative signed timestamps. route_from_adapter compared with `==` so an object with a permissive __eq__ was routed. Scope: typed time inputs only (signed INT64 TIMESTAMP_UTC, Annex690 p172-178); no threshold/flap/critical-set/profile exists or is invented; D17/D18 remain HELD. Clears no gate."""
import unittest
from stage_a.errors import Refusal
from stage_a.health import envelope as E, expectation as X
from stage_a.composer import request_classification as RC
from stage_a.tracker import quant_intake_adapter as A
NAN, INF = float("nan"), float("inf")
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class HealthTime(unittest.TestCase):
    def test_silence_refuses_non_timestamps_and_keeps_semantics_including_signed_values(self):
        for a in ((10, INF), (10, NAN), (NAN, 100), (True, 100), (10, "100"), (10.0, 100), (2 ** 63, 100)): self.assertEqual(code(E.derive_silence, *a, "EXPECTED"), "HEALTH_SILENCE_TIME_MALFORMED", a)
        self.assertIsNone(E.derive_silence(10, 10, "EXPECTED")); self.assertEqual(E.derive_silence(11, 10, "EXPECTED"), "STALE_NO_PRODUCER"); self.assertEqual(E.derive_silence(-3, -4, "EXPECTATION_UNKNOWN"), "EXPECTATION_UNKNOWN_SILENCE"); self.assertIsNone(E.derive_silence(-5, -4, "EXPECTED"))
    def test_envelope_effective_from_is_a_real_signed_timestamp(self):
        e = dict.fromkeys(E.REQUIRED, 1); e.update(SUBJECT_IDENTITY={"AUTHORITY_STATE": 1, "INSTRUMENT_ID": 1}, EXPECTATION_STATE="EXPECTED", EFFECTIVE_FROM_BASIS="OBSERVED", PRODUCER_SEQUENCE=1, HEALTH_ENVELOPE_SCHEMA_VERSION="v", EFFECTIVE_FROM=1, EFFECTIVE_TO="OPEN")
        E.check_envelope(e, ["v"]); E.check_envelope(dict(e, EFFECTIVE_FROM=-5, EFFECTIVE_TO=-4), ["v"])                                 # signed values are valid
        for f in (NAN, INF, "x", True, 1.5): self.assertEqual(code(E.check_envelope, dict(e, EFFECTIVE_FROM=f), ["v"]), "HEALTH_ENVELOPE_TIME_MALFORMED", f)
        for t in (NAN, INF, True, "9", 2 ** 63): self.assertEqual(code(E.check_envelope, dict(e, EFFECTIVE_TO=t), ["v"]), "BAD_EFFECTIVE_TO", t)
        self.assertEqual(code(E.check_envelope, dict(e, EFFECTIVE_FROM=5, EFFECTIVE_TO=4), ["v"]), "BAD_EFFECTIVE_TO")
    def test_expectation_windows_accept_signed_and_refuse_non_timestamps(self):
        a = X.ExpectationAssertion("s", "EXPECTED", -5, 5, "r"); res = lambda ref: X.ResolvedExpectation("r", "s", "EXPECTED", -5, 5, True, True, False)
        self.assertEqual(X.expectation_for([a], "s", -1, res), ("EXPECTED", "")); self.assertEqual(X.expectation_for([a], "s", 5, res)[0], "EXPECTATION_UNKNOWN")           # half-open
        for v in (NAN, INF, True, 2 ** 63, 1.0): self.assertEqual(code(X.ExpectationAssertion, "s", "EXPECTED", v, 9, "r"), "EXPECTATION_ASSERTION_INVALID", v)
        for at in (NAN, True, 2 ** 63, "1"): self.assertEqual(code(X.expectation_for, [a], "s", at, res), "EXPECTATION_INPUT_INVALID", at)
class Routing(unittest.TestCase):
    def test_route_from_adapter_compares_only_exact_str_and_keeps_the_fail_closed_mapping(self):
        class Spoof(str):
            def __eq__(self, o): return True
            __hash__ = str.__hash__
        class Obj:
            def __eq__(self, o): return True
        for bad in (Spoof("x"), Obj(), None, 5): self.assertEqual(code(RC.route_from_adapter, bad), "UNKNOWN_CLASSIFICATION")
        self.assertEqual(RC.route_from_adapter(A.QUANT_FEATURE), RC.COMPOSER_BUILT_QUANT_FEATURE); self.assertEqual(RC.route_from_adapter(A.NO_QUANT_FEATURE), RC.NO_QUANT_FEATURE)
        self.assertEqual(code(RC.route_from_adapter, A.FAILED_REQUESTED_BUILD), "FAILED_BUILD_NOT_ROUTABLE"); self.assertNotIn(RC.DIRECT_TRACKER_FEATURE, [RC.route_from_adapter(A.QUANT_FEATURE), RC.route_from_adapter(A.NO_QUANT_FEATURE)])
