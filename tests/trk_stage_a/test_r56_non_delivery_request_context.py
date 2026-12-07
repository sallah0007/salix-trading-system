"""Step 1 (D12, Contract V0.38 NON_DELIVERY_RESOLUTION field list + EXPECTED_DEPENDENCY_KEY + RESOLUTION_VISIBILITY_WATERMARK): the stored ordinary refusal now carries the actual consumer, supplied H1 target,
final-resolution identity parts, requested step and vintage basis, and the status-log position/reference and resolver-observed time. Absent inputs stay None. Synthetic only."""
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D
from stage_a.storage.object_store import InMemoryObjectStore
from tests.trk_stage_a import test_boundaries as B
from tests.trk_stage_a.test_boundaries import _gw, _entry, _health, I
from tests.trk_stage_a.test_r12_status_projection import jr, commit, decode, MV
from stage_a.tracker import chain_status as C
from stage_a.tracker.status_projection import StatusProjection

IDF = V.FinalResolutionIdentity("FW", "MAN-1", "EURUSD", "WIN-9")
H1 = {"TARGET_CONSUMER": "FW"}

def _win(gw, rid="w1", ident=IDF, avail_bad=True, **kw):
    gw.final_store = kw.pop("store", None) or V.FinalResolutionStore()
    return gw.resolve_window(rid, ident, _entry(), I, I, 3, 10, _health(ok=not avail_bad), consumer_h1=None, **kw)

def test_resolve_route_carries_consumer_step_and_vintage_basis_and_keeps_absent_explicit():
    nd = _gw(avail=4).resolve("a", _entry(), I, I, 3, 10, _health(ok=False), consumer_id="FW", data_vintage_mode="ORIGINAL_AS_OBSERVED", observed_at=12)
    assert (nd.consumer_id, nd.step_index, nd.data_vintage_mode, nd.resolver_observed_time) == ("FW", 3, "ORIGINAL_AS_OBSERVED", 12)
    assert (nd.instrument_id, nd.timeframe_id, nd.vintage_ref) == (I, I, _entry().vintage_ref)
    assert (nd.target_consumer, nd.manifest_or_dataset_binding_id, nd.scope, nd.window_fence_id) == (None, None, None, None)      # no identity / target supplied on this route
    bare = _gw(avail=4).resolve("b", _entry(), I, I, 3, 10, _health(ok=False))
    assert bare.consumer_id is None and bare.data_vintage_mode is None and bare.resolver_observed_time is None      # nothing defaulted

def test_window_route_carries_identity_parts_and_the_supplied_h1_target_and_replay_returns_the_same_record():
    gw = _gw(avail=4); gw.final_store = V.FinalResolutionStore()
    nd = gw.resolve_window("w1", IDF, _entry(), I, I, 3, 10, _health(ok=False))
    assert (nd.consumer_id, nd.manifest_or_dataset_binding_id, nd.scope, nd.window_fence_id) == ("FW", "MAN-1", "EURUSD", "WIN-9")
    assert nd.target_consumer is None                                                                           # no H1 presented: the target is NOT invented from the consumer
    again = gw.resolve_window("w2", IDF, _entry(), I, I, 3, 10, _health(ok=False))                              # new request id, same identity: stored record, not re-evaluated
    assert again == nd and gw.final_store.evaluations == 1

def test_durable_store_replay_and_readback_keep_every_carried_field(tmp_path=None):
    raw = InMemoryObjectStore(); gw = _gw(avail=4); gw.final_store = D.DurableFinalResolutionStore(raw)
    nd = gw.resolve_window("w1", IDF, _entry(), I, I, 3, 10, _health(ok=False), observed_at=11)
    gw2 = _gw(avail=4); gw2.final_store = D.DurableFinalResolutionStore(raw); gw2.final_store.recover()           # restart
    back = gw2.resolve_window("w3", IDF, _entry(), I, I, 3, 10, _health(ok=False), observed_at=11)
    assert back == nd and back.window_fence_id == "WIN-9" and back.step_index == 3 and gw2.final_store.evaluations == 0

def test_status_log_position_comes_from_the_committed_projection_not_the_currentness_watermark():
    j = jr(); commit(j, 1, C.CURRENT); p = StatusProjection(j, decode); head = p.refresh()
    g = G.SimulatedGateway(B.T, p, watermark=777, allow_shape_only_health=True); g.publish(B._row())
    nd = g.resolve("s", _entry(), I, I, 3, 10, _health(ok=False), True, observed_at=12)
    assert nd.reason == "HEALTH_UNACCEPTABLE"
    assert (nd.status_log_position, nd.status_log_ref, nd.resolver_observed_time) == (head.seq, head.hash, 12) and nd.status_log_position != 777
    commit(j, 2, C.CURRENT)                                                                                       # projection now stale: not authoritative => position absent, never a stale head
    assert g.resolve("s2", _entry(), I, I, 3, 10, _health(ok=False), True).status_log_position is None
    assert _gw(avail=4).resolve("n", _entry(), I, I, 3, 10, _health(ok=False)).status_log_position is None      # bare in-memory authority exposes no log position

def test_to_v038_uses_held_values_and_names_what_is_missing_without_manufacturing():
    j = jr(); commit(j, 1, C.CURRENT); p = StatusProjection(j, decode); p.refresh()
    g = G.SimulatedGateway(B.T, p, watermark=777, allow_shape_only_health=True); g.publish(B._row()); g.final_store = V.FinalResolutionStore()
    h1 = {"TARGET_CONSUMER": "FW", "CONSUMER_BINDING_ID": "cb"}
    nd = g.resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=False), observed_at=12, data_vintage_mode="ORIGINAL_AS_OBSERVED")
    out = V.to_v038(nd, None, None, None, "FW", "c", "p", "t", 13)                                                  # identity, key, watermark all from the stored record
    assert (out.identity, out.omissions[0].expected_key.time_value, out.omissions[0].expected_key.data_vintage_mode, out.watermark.status_log_position, out.watermark.observed_time) == (IDF, 3, "ORIGINAL_AS_OBSERVED", 1, 12)
    for miss, kw in (("causal_policy_id", dict(causal_policy_id=None)), ("created_ts", dict(created_ts=None)), ("temporal_contract_id", dict(temporal_contract_id=None)), ("resolver_policy_id", dict(resolver_policy_id=None))):
        a = dict(causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t", created_ts=13); a.update(kw)
        with pytest.raises(Refusal) as e: V.to_v038(nd, None, None, None, "FW", **a)
        assert e.value.code == "TO_V038_HELD_INPUT_NOT_SUPPLIED" and miss in str(e.value)
    bare = _gw(avail=4).resolve("b", _entry(), I, I, 3, 10, _health(ok=False))                                    # no vintage basis, no log position, no observed time held
    with pytest.raises(Refusal) as e: V.to_v038(bare, IDF, None, None, "FW", "c", "p", "t", 13)
    assert "expected_key" in str(e.value)
    with pytest.raises(Refusal) as e: V.to_v038(nd, V.FinalResolutionIdentity("FW", "OTHER", "EURUSD", "WIN-9"), None, None, "FW", "c", "p", "t", 13)
    assert e.value.code == "TO_V038_EVIDENCE_CONFLICT"

def test_unaffected_success_is_still_a_binding_and_stores_no_refusal_context():
    gw = _gw(avail=4); gw.final_store = V.FinalResolutionStore()
    assert isinstance(gw.resolve_window("ok", IDF, _entry(), I, I, 3, 10, _health()), G.Binding)
    assert isinstance(_gw(avail=4).resolve("ok2", _entry(), I, I, 3, 10, _health(), consumer_id="FW"), G.Binding)

def test_supplied_h1_target_is_carried_on_a_context_window_refusal_and_survives_durable_replay():
    from tests.trk_stage_a.test_r55_h1_binding_immutable import rig, win
    from tests.trk_stage_a import test_r55_consumer_context_path as CC
    r, s, h1, h2, obj, g, w = rig()
    bad = g.resolve_window("rq1", w, _entry(), I, I, 3, CC.FENCE, _health(ok=False), consumer_h1=h1, context_h2=h2)
    assert bad.reason == "HEALTH_UNACCEPTABLE" and bad.target_consumer == h1["TARGET_CONSUMER"] == "FW" and bad.window_fence_id == "W1"
    g2 = _gw(); g2.final_store = D.DurableFinalResolutionStore(obj); g2.final_store.recover()
    assert g2.resolve_window("rq1", w, _entry(), I, I, 3, CC.FENCE, _health(ok=False), consumer_h1=h1, context_h2=h2) == bad
