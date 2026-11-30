"""R56 D15/D16/D12' functional review (Build Plan / V0.38 settlement + non-delivery classification): the generic helpers must fail CLOSED on malformed inputs. Executed probes before the repair: check_settlement(10, NaN, 5, 100) returned NaN, a NaN certified lag or resolution time passed, bool/negative/float values passed, a str crashed with TypeError; status_for_reason(None/5) raised AttributeError and bytes TypeError; VisibilityWatermark(NaN, ..) made `publish_log_position > watermark` False so a settlement breach was labelled RESOLVER_FAULT.
Scope: typed-input hardening only. The SETTLEMENT_DELAY value / certified lag (D16), the REQUEST_AFTER_CUTOFF trigger (D12') and the NON_DELIVERY reason->status map (D15) remain HELD/OPEN source-owner items; unknown reasons still map to REJECTED_FAIL_CLOSED and no trigger for REQUEST_AFTER_CUTOFF is invented. Clears no gate."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import v038 as V
NAN = float("nan")
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class TypedInputs(unittest.TestCase):
    def test_check_settlement_refuses_malformed_inputs_and_keeps_the_genuine_and_unknown_bound_behaviour(self):
        self.assertEqual(V.check_settlement(10, 5, 5, 15), 15); self.assertEqual(code(V.check_settlement, 10, 5, None, 15), "SETTLEMENT_BOUND_UNAVAILABLE"); self.assertEqual(code(V.check_settlement, 10, 3, 4, 15), "SETTLEMENT_DELAY_TOO_SMALL"); self.assertEqual(code(V.check_settlement, 10, 5, 4, 14), "RESOLUTION_BEFORE_SETTLEMENT")
        for bad in ((10, NAN, 5, 100), (10, 5, NAN, 100), (10, 5, 5, NAN), (10, True, True, 100), (10, -5, 5, 100), (10, 5, -9, 100), (2**63, 5, 5, 100), (10, 5, 5, 2**63), (10, 5.5, 5, 100), ("10", 5, 5, 100), (NAN, 5, 5, 100), (10, 5, 5, True), (10, 5, 5, None)): self.assertEqual(code(V.check_settlement, *bad), "SETTLEMENT_INPUT_MALFORMED", bad)
    def test_status_for_reason_fails_closed_on_non_string_and_blank_and_invents_no_after_cutoff_trigger(self):
        for r in (None, 5, b"x", "", 1.5, ("a",)): self.assertEqual(V.status_for_reason(r), V.REJECTED, r)
        for r in ("REQUEST_AFTER_CUTOFF", "AFTER_CUTOFF", "SOMETHING_NEW"): self.assertEqual(V.status_for_reason(r), V.REJECTED)
        self.assertEqual((V.status_for_reason("REQUIRED_DEPENDENCY_ABSENT"), V.status_for_reason("LATE_VISIBILITY"), V.status_for_reason("CHAIN_STATUS_NOT_CURRENT:X")), (V.NOT_READY,) * 3)
    def test_watermark_and_late_classification_are_typed_before_any_comparison(self):
        for a in ((NAN, 1), (1, NAN), (True, 1), (-1, 1), (1.0, 1), (1, 2**63), (None, 1), (1, None)): self.assertEqual(code(V.VisibilityWatermark, *a), "VISIBILITY_WATERMARK_MALFORMED", a)
        wm = V.VisibilityWatermark(50, 12)
        for a in ((NAN, 10, 99, wm), (9, NAN, 51, wm), (9, 10, NAN, wm), (True, 10, 51, wm), (9, 10, 51, None), (9, 10, 51, (50, 12))): self.assertEqual(code(V.classify_late, *a), "LATE_CLASSIFICATION_INPUT_MALFORMED", a)
        self.assertEqual(code(V.classify_late, 9, 10, 51, wm, omitted_by_resolver=1), "LATE_CLASSIFICATION_INPUT_MALFORMED")
        self.assertEqual((V.classify_late(10, 10, 99, wm), V.classify_late(9, 10, 51, wm), V.classify_late(9, 10, 50, wm)), (V.GENUINE_LATE, V.SETTLEMENT_BREACH, V.RESOLVER_FAULT))      # genuine controls unchanged
from stage_a.context import news_hub_v2 as N
class NewsCausality(unittest.TestCase):
    """D14: executed fail-open before the repair: actual_available_asof(True, NaN, 5, 10, kind) and a NaN cutoff returned CONSUMABLE for both comparators (every comparison with NaN is False); bool/float/negative stamps were accepted; a str stamp crashed. The declared-comparator semantics (<= for DECISION_CUTOFF, strict < for SNAPSHOT_FENCE) are unchanged."""
    def test_nan_bool_float_negative_and_non_bool_presence_are_refused_for_both_comparators_and_genuine_equality_semantics_hold(self):
        for kind in ("DECISION_CUTOFF", "SNAPSHOT_FENCE"):
            for a in ((True, NAN, 5, 10), (True, 5, NAN, 10), (True, 5, 5, NAN), (True, True, 5, 10), (True, 2**63, 5, 10), (True, 5, 5, 2**63), (True, 5.5, 5, 10), (True, 5, 5, 10.0), (True, "5", 5, 10)): self.assertEqual(code(N.actual_available_asof, *a, cutoff_kind=kind), "ACTUAL_TIMESTAMP_MALFORMED", (kind, a))
            for pres in (1, "yes", None): self.assertEqual(code(N.actual_available_asof, pres, 5, 5, 10, cutoff_kind=kind), "ACTUAL_PRESENCE_MALFORMED")
        self.assertEqual(N.actual_available_asof(True, 5, 7, 10, cutoff_kind="DECISION_CUTOFF"), 7); self.assertEqual(N.actual_available_asof(True, 10, 7, 10, cutoff_kind="DECISION_CUTOFF"), 10)      # equality consumable under <=
        self.assertEqual(code(N.actual_available_asof, True, 10, 7, 10, cutoff_kind="SNAPSHOT_FENCE"), "ACTUAL_AFTER_CUTOFF"); self.assertEqual(code(N.actual_available_asof, True, 11, 7, 10, cutoff_kind="DECISION_CUTOFF"), "ACTUAL_AFTER_CUTOFF"); self.assertEqual(code(N.actual_available_asof, True, 5, 7, 10), "CUTOFF_KIND_UNDECLARED"); self.assertIsNone(N.actual_available_asof(False, None, None, 10, cutoff_kind="DECISION_CUTOFF"))
    def test_daily_record_joinable_is_typed_and_half_open(self):
        self.assertTrue(N.daily_record_joinable(9, 10)); self.assertFalse(N.daily_record_joinable(10, 10)); self.assertEqual(code(N.daily_record_joinable, NAN, 10), "DAILY_RECORD_TIME_MALFORMED"); self.assertEqual(code(N.daily_record_joinable, 9, True), "DAILY_RECORD_TIME_MALFORMED")

class SignedTimestampDomain(unittest.TestCase):
    """Annex690 p172-178: TIMESTAMP_UTC is SIGNED INT64 ns (two's complement). Signed values are valid timestamps (no epoch floor is introduced); durations and log positions stay non-negative; INT64 bounds are enforced; <= vs < semantics unchanged."""
    def test_signed_timestamps_are_valid_and_causal_order_still_decides(self):
        self.assertEqual(N.actual_available_asof(True, -5, -4, -3, cutoff_kind="DECISION_CUTOFF"), -4)
        self.assertEqual(N.actual_available_asof(True, -5, -3, -3, cutoff_kind="DECISION_CUTOFF"), -3); self.assertEqual(code(N.actual_available_asof, True, -5, -3, -3, cutoff_kind="SNAPSHOT_FENCE"), "ACTUAL_AFTER_CUTOFF")
        self.assertEqual(code(N.actual_available_asof, True, -2, -4, -3, cutoff_kind="DECISION_CUTOFF"), "ACTUAL_AFTER_CUTOFF")
        top = 2 ** 63 - 1; self.assertEqual(N.actual_available_asof(True, top - 1, top - 2, top, cutoff_kind="DECISION_CUTOFF"), top - 1); self.assertEqual(N.actual_available_asof(True, -2 ** 63, -2 ** 63, -2 ** 63, cutoff_kind="DECISION_CUTOFF"), -2 ** 63)
        for a in ((True, 2 ** 63, 2 ** 63, 2 ** 63 + 1), (True, -2 ** 63 - 1, 0, 0)): self.assertEqual(code(N.actual_available_asof, *a, cutoff_kind="DECISION_CUTOFF"), "ACTUAL_TIMESTAMP_MALFORMED", a)
        self.assertTrue(N.daily_record_joinable(-9, -8)); self.assertFalse(N.daily_record_joinable(-8, -8)); self.assertEqual(code(N.daily_record_joinable, 2 ** 63, 0), "DAILY_RECORD_TIME_MALFORMED")
    def test_settlement_and_watermark_accept_signed_timestamps_but_not_negative_durations_or_positions(self):
        self.assertEqual(V.check_settlement(-10, 5, 5, -5), -5); self.assertEqual(code(V.check_settlement, -10, 5, 5, -6), "RESOLUTION_BEFORE_SETTLEMENT")
        self.assertEqual(code(V.check_settlement, 2 ** 63 - 1, 1, 1, 2 ** 63 - 1), "SETTLEMENT_DUE_TIME_OUT_OF_RANGE")           # fence + delay is itself a timestamp and is not representable
        self.assertEqual(code(V.check_settlement, 10, -1, 0, 100), "SETTLEMENT_INPUT_MALFORMED"); self.assertEqual(code(V.check_settlement, 10, 5, -1, 100), "SETTLEMENT_INPUT_MALFORMED")
        wm = V.VisibilityWatermark(0, -5); self.assertEqual(V.classify_late(-10, -9, 0, wm), V.RESOLVER_FAULT)
        self.assertEqual(code(V.VisibilityWatermark, -1, 0), "VISIBILITY_WATERMARK_MALFORMED"); self.assertEqual(code(V.classify_late, -10, -9, -1, wm), "LATE_CLASSIFICATION_INPUT_MALFORMED")
