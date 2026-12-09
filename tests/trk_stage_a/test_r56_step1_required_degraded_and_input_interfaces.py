"""Step 1 (Manager readback 15:05): (A) the documented required-dependency degraded outcome through the REAL ordinary path (Contract V0.38 'DEGRADED_NOT_CURRENT or otherwise ineligible => NOT_READY_REQUIRED_DEPENDENCY', no degraded delivery state),
and (B) SYNTHETIC interface checks for the three owner inputs (resolver policy id, Ref-to-ID strings, creation time) at the EXISTING points of integration only.
Every value used in (B) is a FIXTURE: none is an appointment, an admitted policy, a qualified clock or a grant, and passing proves only fail-closed interface behaviour that does not depend on adoption."""
import pytest
from stage_a.errors import Refusal
from stage_a.clocks import FixedClock, SystemClock
from stage_a.coordination import attempt_time as AT
from stage_a.gateway import contracts as G, v038 as V
from stage_a.tracker import chain_status as C
from tests.trk_stage_a.test_boundaries import _gw, _entry, _health, I
from tests.trk_stage_a.test_r56_non_delivery_request_context import _stored, OK, IDF

# ---- (A) required + degraded/not-current, normal path --------------------------------------------------------------------------------
def _complete(nd): return V.to_v038(nd, identity=IDF, target_consumer="FW", key=V.ExpectedDependencyKey(nd.feature_version, "STEP_INDEX", 3, "ORIGINAL_AS_OBSERVED"), wm=V.VisibilityWatermark(1, 12), **OK)

@pytest.mark.parametrize("st", [C.DEGRADED, C.CATCHING_UP, C.HALTED])
def test_required_dependency_not_current_is_a_stored_not_ready_refusal_never_a_delivery(st):
    gw = _gw(status=st)
    nd = gw.resolve("a", _entry(), I, I, 3, 10, _health(), consumer_id="FW", observed_at=12, data_vintage_mode="ORIGINAL_AS_OBSERVED")
    assert type(nd) is G.NonDeliveryResolution and nd.reason == "CHAIN_STATUS_NOT_CURRENT:" + st and nd.observed_state == st
    assert V.status_for_reason(nd.reason) == V.NOT_READY and nd.reason not in V.HEALTH_INFORMED_REASONS            # the documented outcome; no Health evidence is invented for a status refusal
    out = _complete(nd)
    assert out.status == V.NOT_READY and out.reason_codes == (nd.reason,) and out.omissions[0].observed_state == st

def test_negative_control_the_same_dependency_current_is_delivered_so_the_refusal_is_caused_by_the_status():
    nd = _gw(status=C.CURRENT).resolve("a", _entry(), I, I, 3, 10, _health(), consumer_id="FW", observed_at=12, data_vintage_mode="ORIGINAL_AS_OBSERVED")
    assert type(nd) is G.Binding

def test_an_optional_absent_dependency_is_not_a_non_delivery_so_the_required_rule_is_not_over_applied():
    gw = _gw(avail=4); gw.rows.clear()
    assert type(gw.resolve("o", _entry(opt=True), I, I, 3, 10, _health())) is G.AbsenceApplied                      # existing governed absence rule; unchanged by this step

# ---- (B1) resolver policy id: required, exact, labelled unbound, never the issuer --------------------------------------------------
FIXTURE_POLICY = "FIXTURE-resolver-policy-NOT-ADOPTED"
def _base(**kw):
    g, nd = _stored(window=False)
    return V.to_v038(nd, identity=IDF, target_consumer="FW", **dict(OK, **kw))

def test_resolver_policy_id_has_no_default_and_a_malformed_one_is_refused():
    g, nd = _stored(window=False)
    with pytest.raises(Refusal) as e: V.to_v038(nd, identity=IDF, target_consumer="FW", **{k: v for k, v in OK.items() if k != "resolver_policy_id"})
    assert e.value.code == "TO_V038_HELD_INPUT_NOT_SUPPLIED" and "resolver_policy_id" in str(e.value)
    class Forged(str):
        def __eq__(self, o): return True
        __hash__ = str.__hash__
    for bad in ("", 7, b"p", Forged("p")):
        with pytest.raises(Refusal): _base(resolver_policy_id=bad)

def test_a_fixture_policy_id_is_carried_but_labelled_unbound_and_never_becomes_the_issuer():
    out = _base(resolver_policy_id=FIXTURE_POLICY)
    assert out.resolver_policy_id == FIXTURE_POLICY and "resolver_policy_id" in out.unbound_inputs
    assert out.issuer == "TRACKER_CONSUMER_GATEWAY" and not hasattr(out, "policy_approver")                         # issuer (who minted) and approver (who approved a policy) are different things; no approver is asserted
    with pytest.raises(Refusal): V.NonDeliveryResolutionV038(**{**out.__dict__, "issuer": FIXTURE_POLICY})          # issuer is a fixed constant, not a caller value

# ---- (B2) Ref-to-ID strings: retained Refs come only from held facts; supplied strings are labelled, never derived or verified -------
def test_supplied_id_strings_never_replace_or_derive_from_the_retained_refs_and_stay_labelled_unverified():
    g, nd = _stored(window=False)
    a = V.to_v038(nd, identity=IDF, target_consumer="FW", **dict(OK, causal_policy_id="FIXTURE-A", temporal_contract_id="FIXTURE-T1"))
    b = V.to_v038(nd, identity=IDF, target_consumer="FW", **dict(OK, causal_policy_id="FIXTURE-B", temporal_contract_id="FIXTURE-T2"))
    assert (a.temporal_contract_ref, a.causal_policy_ref) == (b.temporal_contract_ref, b.causal_policy_ref) == (nd.temporal_ref, nd.source_or_causal_policy_ref) and a.temporal_contract_ref is not None
    assert {"causal_policy_id", "temporal_contract_id"} <= set(a.unbound_inputs) and a.temporal_contract_id != b.temporal_contract_id      # no lookup exists, so a different string for the same Ref is accepted AND labelled: the mapping is a held owner input
    for missing in ("causal_policy_id", "temporal_contract_id"):
        with pytest.raises(Refusal) as e: V.to_v038(nd, identity=IDF, target_consumer="FW", **{k: v for k, v in OK.items() if k != missing})
        assert missing in str(e.value)

# ---- (B3) creation time: no default, exact int64, labelled; the existing time-port protocol never accepts an identity clock ------------
class FixtureTimePort:                                                  # FIXTURE_NOT_AN_ADMITTED_CLOCK
    def __init__(self, *vals): self._v = list(vals)
    def mint(self): return self._v.pop(0)

def test_created_ts_has_no_default_and_only_an_exact_int64_is_accepted_and_it_is_labelled():
    g, nd = _stored(window=False)
    with pytest.raises(Refusal) as e: V.to_v038(nd, identity=IDF, target_consumer="FW", **{k: v for k, v in OK.items() if k != "created_ts"})
    assert "created_ts" in str(e.value)
    for bad in (True, 1.5, float("nan"), "13", 2 ** 63, -2 ** 63 - 1):
        with pytest.raises(Refusal): _base(created_ts=bad)
    assert "created_ts" in _base(created_ts=13).unbound_inputs and _base(created_ts=-5).created_ts == -5               # a timestamp is not required non-negative (no epoch floor is a source norm)

def test_the_time_port_protocol_refuses_a_missing_port_and_any_identity_clock_and_a_repeated_value():
    with pytest.raises(Refusal) as e: AT.port_ok(None)
    assert e.value.code == "ATTEMPT_TIME_PORT_UNBOUND_HELD"
    for clk in (FixedClock(), SystemClock()):
        with pytest.raises(Refusal) as e: AT.port_ok(clk)
        assert e.value.code == "ATTEMPT_TIME_PORT_IS_IDENTITY_CLOCK"
    AT.port_ok(FixtureTimePort(1))                                                                           # interface shape only: this fixture is not an admitted trusted clock
    seen = set(); p = FixtureTimePort(5, 5, True)
    assert AT.mint_fresh(p, seen) == 5
    for _ in range(2):
        with pytest.raises(Refusal): AT.mint_fresh(p, seen)                                                  # repeated value, then a bool
