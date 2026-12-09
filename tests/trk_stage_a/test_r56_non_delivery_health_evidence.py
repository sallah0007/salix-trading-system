"""Step 1 correction (D12, Contract V0.38 NON_DELIVERY_RESOLUTION: 'BOUND_HEALTH_RESOLUTION_REF and BOUND_HEALTH_RESOLVED_AT where Health resolution is part of the failure decision';
structured OMISSIONS carry 'observed AVAILABLE_ASOF where one exists' and 'exact dependency/materialization reference where one exists'). The stored outcome of every ordinary Gateway path is the compact
`contracts.NonDeliveryResolution`; it dropped the real Health snapshot it had just evaluated. Synthetic only."""
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import v038 as V, contracts as G
from tests.trk_stage_a.test_boundaries import _gw, _entry, _health, I, R
from tests.trk_stage_a.test_v038_conformance import IDN, KEY, WM

def _bad(**kw): return _gw(avail=4, **kw).resolve("a", _entry(), I, I, 3, 10, _health(ok=False, at=4))

def test_health_refusal_keeps_the_real_snapshot_and_the_selected_row_evidence():
    nd = _bad()
    assert nd.reason == "HEALTH_UNACCEPTABLE"
    assert (nd.bound_health_resolution_ref, nd.bound_health_resolved_at) == (R("hl"), 4)              # the actual snapshot that decided the refusal
    assert (nd.observed_available_asof, nd.dependency_ref) == (4, R("ct"))                           # selected row's AVAILABLE_ASOF and canonical transition reference

def test_window_path_stores_the_same_evidence():
    gw = _gw(avail=4); gw.final_store = V.FinalResolutionStore()
    nd = gw.resolve_window("a", V.FinalResolutionIdentity("FW", None, "EURUSD", "W1"), _entry(), I, I, 3, 10, _health(ok=False, at=4))
    assert nd.reason == "HEALTH_UNACCEPTABLE" and nd.bound_health_resolved_at == 4 and nd.dependency_ref == R("ct")

def test_to_v038_preserves_the_evidence_and_adds_no_health_fact_of_its_own():
    out = V.to_v038(_bad(), IDN, KEY, WM, "FW", "c", "p", "t", 11)
    assert (out.bound_health_resolution_ref, out.bound_health_resolved_at) == (R("hl"), 4)
    assert out.omissions[0].observed_available_asof == 4 and out.omissions[0].dependency_ref == R("ct")

def test_unavailable_health_is_never_invented():
    nd = _gw(avail=4).resolve("m", _entry(), I, I, 3, 10, "not-a-snapshot")                            # malformed Health: no usable snapshot
    assert nd.reason == "HEALTH_SNAPSHOT_MALFORMED" and nd.bound_health_resolution_ref is None and nd.bound_health_resolved_at is None
    out = V.to_v038(nd, IDN, KEY, WM, "FW", "c", "p", "t", 11)
    assert out.bound_health_resolution_ref is None and out.bound_health_resolved_at is None
    pre = _gw(avail=4).resolve("p", _entry(fid=b"\x09" * 16), I, I, 3, 10, _health())                  # no row selected: no row evidence either
    assert pre.reason == "REQUIRED_DEPENDENCY_ABSENT" and pre.dependency_ref is None and pre.observed_available_asof is None

def test_valid_unaffected_control_a_non_health_refusal_and_a_binding():
    nd = _gw(avail=10).resolve("c", _entry(), I, I, 3, 10, _health())
    assert nd.reason == "NOT_AVAILABLE_BEFORE_FENCE" and nd.bound_health_resolution_ref is None       # Health did not inform this failure
    assert isinstance(_gw(avail=4).resolve("ok", _entry(), I, I, 3, 10, _health()), G.Binding)

def test_constructor_requires_the_health_pair_when_the_reason_is_health_informed():
    om = (V.StructuredOmission(I, "f1", "HEALTH_UNACCEPTABLE", KEY),)
    base = dict(request_id="r", identity=IDN, status=V.NOT_READY, target_consumer="FW", eligibility_as_of_t=5, causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t", watermark=WM, omissions=om, created_ts=9)
    for code in ("HEALTH_UNACCEPTABLE", "HEALTH_NOT_RESOLVED_BEFORE_FENCE", "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE"):
        with pytest.raises(Refusal) as e: V.NonDeliveryResolutionV038(**base, reason_codes=(code,))
        assert e.value.code == "NON_DELIVERY_HEALTH_EVIDENCE_REQUIRED"
    with pytest.raises(Refusal): V.NonDeliveryResolutionV038(**base, reason_codes=("HEALTH_UNACCEPTABLE",), bound_health_resolution_ref="x", bound_health_resolved_at=4)
    ok = V.NonDeliveryResolutionV038(**base, reason_codes=("HEALTH_UNACCEPTABLE",), bound_health_resolution_ref=R("hl"), bound_health_resolved_at=4)
    assert ok.bound_health_resolved_at == 4
    V.NonDeliveryResolutionV038(**dict(base, omissions=(V.StructuredOmission(I, "f1", "X", KEY),)), reason_codes=("X",))      # control: a non-Health reason needs no Health pair

def test_durable_codec_roundtrips_the_evidence_and_still_reads_an_older_compact_record():
    from stage_a.gateway import durable_final_store as D
    nd = _bad(); assert D.decode(D.encode(nd)) == nd
    old = D.encode(G.NonDeliveryResolution("r", I, "f1", "X", 1))
    for k in list(old["f"]):
        if k not in ("request_id", "feature_id", "feature_version", "reason", "fence"): old["f"].pop(k)          # the first stored layout (five fields)
    assert D.decode(old).bound_health_resolved_at is None

def _full_v038():
    from tests.trk_stage_a.test_v038_conformance import IDN, KEY, WM
    return V.to_v038(G.NonDeliveryResolution("r", I, "f1", "X", 1), IDN, KEY, WM, "FW", "c", "p", "t", 11)

def test_codec_scope_legacy_compact_only_and_strict_for_everything_else():
    from stage_a.gateway import durable_final_store as D
    legacy = D.encode(G.NonDeliveryResolution("r", I, "f1", "X", 1))
    for k in list(legacy["f"]):
        if k not in ("request_id", "feature_id", "feature_version", "reason", "fence"): legacy["f"].pop(k)
    assert D.decode(legacy) == G.NonDeliveryResolution("r", I, "f1", "X", 1)                             # historical compact layout still decodes
    v1 = D.encode(G.NonDeliveryResolution("r", I, "f1", "X", 1))                                              # BATCH 86 ten-field layout also still decodes
    for k in list(v1["f"]):
        if k not in ("request_id", "feature_id", "feature_version", "reason", "fence", "observed_state", "observed_available_asof", "dependency_ref", "bound_health_resolution_ref", "bound_health_resolved_at"): v1["f"].pop(k)
    assert D.decode(v1).reason == "X"
    mixed = dict(v1, f=dict(v1["f"], consumer_id=None))                                                      # ten fields plus ONE new one is neither historical layout: refuses
    with pytest.raises(Refusal): D.decode(mixed)
    cur = _full_v038(); assert D.decode(D.encode(cur)) == cur                                              # current V0.38 roundtrip
    for k in ("issuer", "watermark", "bound_health_resolved_at", "reason_codes"):                         # control: any missing field of a V0.38 record (issuer included) refuses; no default is materialized
        j = D.encode(cur); j["f"].pop(k)
        with pytest.raises(Refusal) as e: D.decode(j)
        assert e.value.code == "FINAL_OUTCOME_CODEC_FIELDS_MISMATCH", k
    part = D.encode(_bad()); part["f"].pop("dependency_ref")                                               # partial NEW compact layout (some evidence fields, not all) refuses
    with pytest.raises(Refusal): D.decode(part)
    b = D.encode(_gw(avail=4).resolve("ok", _entry(), I, I, 3, 10, _health())); b["f"].pop("fence")        # other classes stay exact
    with pytest.raises(Refusal): D.decode(b)

def test_a_contrary_summary_cannot_strip_the_health_facts():
    from tests.trk_stage_a.test_v038_conformance import IDN, KEY, WM
    om = (V.StructuredOmission(I, "f1", "HEALTH_UNACCEPTABLE", KEY),)
    with pytest.raises(Refusal) as e:
        V.NonDeliveryResolutionV038(request_id="r", identity=IDN, status=V.NOT_READY, target_consumer="FW", eligibility_as_of_t=5, causal_policy_id="c", resolver_policy_id="p",
                                    temporal_contract_id="t", watermark=WM, omissions=om, reason_codes=("OTHER_SUMMARY",), created_ts=9)
    assert e.value.code == "NON_DELIVERY_HEALTH_EVIDENCE_REQUIRED"
