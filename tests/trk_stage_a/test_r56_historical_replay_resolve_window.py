"""Step 1 (Contract V0.38 'technical retries ... return/reuse the stored outcome', Build Plan 11.1): the ordinary `resolve_window` replays a final outcome committed under EARLIER known layouts (five-field #406, ten-field #407@26109f06)
and the current layout: original bytes are never rewritten, a fresh request id returns the same decision with zero re-evaluations, and a conflicting or corrupt record refuses. Synthetic only."""
import json, pytest
from stage_a.errors import IntegrityFailure, Refusal
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D
from stage_a.storage.object_store import InMemoryObjectStore
from tests.trk_stage_a.test_boundaries import _gw, _entry, _health, I

IDF = V.FinalResolutionIdentity("FW", "MAN-1", "EURUSD", "WIN-9")
V0 = ("request_id", "feature_id", "feature_version", "reason", "fence")
V1 = V0 + ("observed_state", "observed_available_asof", "dependency_ref", "bound_health_resolution_ref", "bound_health_resolved_at")
V2 = V1 + ("consumer_id", "target_consumer", "manifest_or_dataset_binding_id", "scope", "window_fence_id", "step_index", "data_vintage_mode", "vintage_ref", "instrument_id", "timeframe_id", "status_log_position", "status_log_ref", "resolver_observed_time")      # #407 at 11be3522

def _first(raw):
    gw = _gw(avail=4); gw.final_store = D.DurableFinalResolutionStore(raw)
    return gw, gw.resolve_window("w1", IDF, _entry(), I, I, 3, 10, _health(ok=False))

def _relayout(raw, keep):
    """Rewrite the committed identity record into an earlier layout (what a #406 / #407@26109f06 store holds). Returns its original bytes."""
    k = D._ident_key(IDF); b = raw.get(k)[0]; d = json.loads(b)
    d["outcome"]["f"] = {n: v for n, v in d["outcome"]["f"].items() if n in keep}
    nb = D._dump(d); raw._d[k] = (nb, raw.get(k)[1]) if hasattr(raw, "_d") else None
    return nb

def _raw_seed(layout):
    raw = InMemoryObjectStore(); _, cur = _first(raw)
    if layout == "current": return raw, raw.get(D._ident_key(IDF))[0], cur
    return raw, _relayout(raw, {"v0": V0, "v1": V1, "v2": V2}[layout]), cur

def _replay(raw, rid="w-fresh"):
    gw = _gw(avail=4); gw.final_store = D.DurableFinalResolutionStore(raw); gw.final_store.recover()           # fresh process over the same store
    return gw, gw.resolve_window(rid, IDF, _entry(), I, I, 3, 10, _health(ok=False))

@pytest.mark.parametrize("layout", ["v0", "v1", "v2", "current"])
def test_every_known_layout_replays_through_resolve_window_with_original_bytes_and_no_reevaluation(layout):
    raw, orig, cur = _raw_seed(layout); assert raw.get(D._ident_key(IDF))[0] == orig
    gw, out = _replay(raw)
    assert out.reason == "HEALTH_UNACCEPTABLE" and out.request_id == "w1" and out.fence == 10                      # the ORIGINAL decision, not re-decided for the fresh request
    assert gw.final_store.evaluations == 0
    assert raw.get(D._ident_key(IDF))[0] == orig                                                                  # identity/outcome record bytes unchanged: nothing migrated or rewritten
    again = gw.resolve_window("w-fresh-2", IDF, _entry(), I, I, 3, 10, _health(ok=False)); assert again == out and gw.final_store.evaluations == 0
    if layout == "current": assert out == cur

def test_the_same_request_id_retry_also_replays_a_historical_record():
    raw, orig, _ = _raw_seed("v0")
    gw, out = _replay(raw, rid="w1"); assert out.request_id == "w1" and gw.final_store.evaluations == 0 and raw.get(D._ident_key(IDF))[0] == orig

def test_a_conflicting_stored_outcome_is_refused_not_adopted():
    raw, orig, _ = _raw_seed("v0")
    gw = _gw(avail=4); gw.final_store = D.DurableFinalResolutionStore(raw); gw.final_store.recover()
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0]); d["outcome"]["f"]["reason"] = "SOMETHING_ELSE"; raw._d[k] = (D._dump(d), raw.get(k)[1])       # the store now disagrees with what recovery adopted
    with pytest.raises(IntegrityFailure): gw.resolve_window("w-x", IDF, _entry(), I, I, 3, 10, _health(ok=False))

def test_a_corrupt_stored_record_is_refused_at_recovery_and_at_replay():
    raw, orig, _ = _raw_seed("v1"); k = D._ident_key(IDF)
    gw = _gw(avail=4); gw.final_store = D.DurableFinalResolutionStore(raw); gw.final_store.recover()
    raw._d[k] = (b"not json", raw.get(k)[1])
    with pytest.raises(IntegrityFailure): gw.resolve_window("w-y", IDF, _entry(), I, I, 3, 10, _health(ok=False))
    with pytest.raises(Exception): D.DurableFinalResolutionStore(raw).recover()
    raw2, _, _ = _raw_seed("v0"); k2 = D._ident_key(IDF); d = json.loads(raw2.get(k2)[0]); d["outcome"]["f"]["consumer_id"] = None          # a half-new layout (v0 plus one new field) is neither known layout
    raw2._d[k2] = (D._dump(d), raw2.get(k2)[1])
    with pytest.raises(Refusal): D.DurableFinalResolutionStore(raw2).recover()


def _fence1(raw):
    gw = _gw(avail=4); gw.final_store = D.DurableFinalResolutionStore(raw)
    return gw, gw.resolve_window("w1", IDF, _entry(), I, I, 3, 1, _health(ok=False))

def test_replay_comparison_is_type_preserving_and_a_differently_typed_record_is_refused():
    raw = InMemoryObjectStore(); gw, out = _fence1(raw); assert out.fence == 1 and type(out.fence) is int
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0]); assert d["outcome"]["f"]["fence"] == 1
    again = gw.resolve_window("w2", IDF, _entry(), I, I, 3, 1, _health(ok=False)); assert again == out and gw.final_store.evaluations == 1      # current layout readback succeeds
    d["outcome"]["f"]["fence"] = True                                                                              # True == 1 in Python: decoded-object equality would have accepted this
    raw._d[k] = (D._dump(d), raw.get(k)[1])
    with pytest.raises(IntegrityFailure): gw.resolve_window("w3", IDF, _entry(), I, I, 3, 1, _health(ok=False))
    assert gw.final_store.evaluations == 1

@pytest.mark.parametrize("layout", ["v0", "v1", "v2"])
def test_a_typed_difference_in_a_historical_layout_record_is_refused_while_its_original_bytes_replay(layout):
    raw = InMemoryObjectStore(); gw = _gw(avail=4); gw.final_store = D.DurableFinalResolutionStore(raw)
    gw.resolve_window("w1", IDF, _entry(), I, I, 3, 1, _health(ok=False))
    orig = _relayout(raw, {"v0": V0, "v1": V1, "v2": V2}[layout]); k = D._ident_key(IDF)
    ok = _gw(avail=4); ok.final_store = D.DurableFinalResolutionStore(raw); ok.final_store.recover()
    assert ok.resolve_window("w9", IDF, _entry(), I, I, 3, 1, _health(ok=False)).fence == 1 and raw.get(k)[0] == orig and ok.final_store.evaluations == 0      # expanded defaults only: replays
    d = json.loads(orig); d["outcome"]["f"]["fence"] = True; raw._d[k] = (D._dump(d), raw.get(k)[1])
    with pytest.raises(IntegrityFailure): ok.resolve_window("w10", IDF, _entry(), I, I, 3, 1, _health(ok=False))

def test_the_historical_defaults_expansion_never_completes_an_unknown_layout():
    out = D.encode(_fence1(InMemoryObjectStore())[1]); out["f"].pop("reason")                                        # missing a REQUIRED field: not a known layout
    with pytest.raises(Refusal): D.decode(out)
    odd = D.encode(_fence1(InMemoryObjectStore())[1]); odd["f"].pop("scope")                                         # missing an OPTIONAL one in the current layout: not a known layout either
    assert D._expand_historical(odd) == odd
