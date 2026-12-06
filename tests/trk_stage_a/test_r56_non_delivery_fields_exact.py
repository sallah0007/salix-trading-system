"""R56 s36 (D12, Contract V0.38 NON_DELIVERY_RESOLUTION): the constructor accepted free-text omissions ('Free-form omission text alone is insufficient'), an unstructured/forged status or issuer, a missing/foreign watermark or identity, and untyped timestamps / reason codes. Synthetic only."""
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import v038 as V

I = b"\x01" * 16
KEY = V.ExpectedDependencyKey("f1", "STEP_INDEX", 3, "m")
OM = (V.StructuredOmission(I, "f1", "X", KEY),)
IDN = V.FinalResolutionIdentity("FW", None, "EURUSD", "W1"); WM = V.VisibilityWatermark(1, 2)

class Forged(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__

def mk(**kw):
    d = dict(request_id="r", identity=IDN, status=V.NOT_READY, target_consumer="FW", eligibility_as_of_t=5, causal_policy_id="c", resolver_policy_id="p",
             temporal_contract_id="t", watermark=WM, omissions=OM, reason_codes=("X",), created_ts=9)
    d.update(kw); return V.NonDeliveryResolutionV038(**d)

def test_positive_control_valid_record_and_other_statuses():
    assert mk().status == V.NOT_READY
    assert mk(status=V.REJECTED, omissions=()).status == V.REJECTED and mk(status=V.AFTER_CUTOFF, omissions=()).status == V.AFTER_CUTOFF

@pytest.mark.parametrize("kw", [
    dict(omissions=("free text",)), dict(omissions=[object()]), dict(omissions=[OM[0]]),           # unstructured / non-tuple omissions
    dict(status=Forged("ANYTHING")), dict(issuer=Forged("EVIL")),
    dict(watermark=None), dict(identity="x"),
    dict(created_ts="soon"), dict(created_ts=True), dict(eligibility_as_of_t=float("nan")),
    dict(reason_codes="X"), dict(reason_codes=()), dict(reason_codes=("",)), dict(reason_codes=(Forged("X"),)),
    dict(request_id=Forged("r")), dict(request_id=""), dict(target_consumer=None), dict(causal_policy_id=3), dict(resolver_policy_id=""), dict(temporal_contract_id=Forged("t")),
    dict(bound_health_resolved_at="x", bound_health_resolution_ref=None),
])
def test_malformed_non_delivery_field_is_refused(kw):
    with pytest.raises(Refusal): mk(**kw)

def test_omission_and_key_fields_are_exact():
    with pytest.raises(Refusal): V.StructuredOmission(I, Forged("f1"), "X", KEY)
    with pytest.raises(Refusal): V.StructuredOmission(I, "f1", Forged("X"), KEY)
    with pytest.raises(Refusal): V.ExpectedDependencyKey(Forged("f1"), "STEP_INDEX", 3, "m")
    with pytest.raises(Refusal): V.ExpectedDependencyKey("f1", Forged("STEP_INDEX"), 3, "m")
    with pytest.raises(Refusal): V.ExpectedDependencyKey("f1", "STEP_INDEX", True, "m")
    with pytest.raises(Refusal): V.StructuredOmission(I, "f1", "X", KEY, observed_available_asof=float("nan"))

@pytest.mark.parametrize("st", ["DEGRADED_NOT_CURRENT", "CATCHING_UP", "HALTED"])
def test_required_dependency_not_current_maps_to_not_ready_never_a_degraded_delivery(st):
    assert V.status_for_reason("CHAIN_STATUS_NOT_CURRENT:" + st) == V.NOT_READY          # "no DEGRADED_REQUIRED_DEPENDENCY delivery state"; SUPERSEDED/other names are not statuses
    assert "DEGRADED_REQUIRED_DEPENDENCY" not in V.NON_DELIVERY_STATUSES and "SUPERSEDED" not in V.NON_DELIVERY_STATUSES
