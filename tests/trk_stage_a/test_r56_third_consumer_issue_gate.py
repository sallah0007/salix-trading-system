"""Step 1 (D11, Contract V0.38 H1 'CONSUMER_ID = FW | ML | other authorized consumer'): before this change any consumer label obtained a Binding from the ordinary issuer (`resolve`, `resolve_window`). The only existing
authorizing input is the issued-request manifest registry; a consumer other than FW/ML is refused: a registered manifest names a requester but is not a grant. Synthetic only."""
import dataclasses
from stage_a.errors import Refusal
from stage_a.gateway import consumer_request as CR, contracts as G, v038 as V
from tests.trk_stage_a.test_boundaries import _gw, _entry, _health, I, J
from tests.trk_stage_a.test_r56_consumer_request import LA, MB, req
import pytest

def _reg():
    return CR.ManifestRegistry(label_access_classes=LA, missingness_behaviors=MB, feature_key_of=lambda e: (e.feature_id.hex(), int(e.feature_version[1:])), instrument_of=lambda b: {I: "XAUUSD", J: "EURUSD"}.get(b, "?"), timeframe_of=lambda b: "H4")

def _code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code

def _third_manifest(cid="THIRD"): return req(consumer=cid, features=((I.hex(), 1, "REQUIRED"),), timeframes=("H4",))

def test_unlisted_consumer_without_an_issued_request_gets_no_outcome_on_either_route():
    gw = _gw(avail=4)
    assert _code(gw.resolve, "a", _entry(), I, I, 3, 10, _health(), consumer_id="THIRD") == "CONSUMER_NOT_AUTHORIZED_NO_GOVERNED_GRANT"      # no registry at all
    gw.request_manifests = _reg()                                                                                                           # registry present, request not registered (require=False legacy path)
    assert _code(gw.resolve, "a", _entry(), I, I, 3, 10, _health(), consumer_id="THIRD") == "CONSUMER_NOT_AUTHORIZED_NO_GOVERNED_GRANT"
    gw.final_store = V.FinalResolutionStore()
    assert _code(gw.resolve_window, "w", V.FinalResolutionIdentity("THIRD", None, "EURUSD", "W1"), _entry(), I, I, 3, 10, _health()) == "CONSUMER_NOT_AUTHORIZED_NO_GOVERNED_GRANT"
    assert gw.final_store.evaluations == 0 and gw.outcome("a", "THIRD") is None                                                              # refused before any evaluation or stored outcome

def test_registered_request_is_not_a_grant_and_is_refused_before_any_binding_on_both_routes():
    gw = _gw(avail=4); gw.request_manifests = _reg(); gw.request_manifests.register("a", _third_manifest()); gw.request_manifests.register("w", _third_manifest())
    assert _code(gw.resolve, "a", _entry(), I, I, 3, 10, _health(), consumer_id="THIRD") == "CONSUMER_NOT_AUTHORIZED_NO_GOVERNED_GRANT"
    assert gw.outcome("a", "THIRD") is None
    gw.final_store = V.FinalResolutionStore()
    assert _code(gw.resolve_window, "w", V.FinalResolutionIdentity("THIRD", None, "EURUSD", "W1"), _entry(), I, I, 3, 10, _health()) == "CONSUMER_NOT_AUTHORIZED_NO_GOVERNED_GRANT"
    assert gw.final_store.evaluations == 0 and gw.final_store.outcomes() == []

def test_a_registered_fw_request_is_still_served():
    gw = _gw(avail=4); gw.request_manifests = _reg(); gw.request_manifests.register("f", req(consumer="FW", features=((I.hex(), 1, "REQUIRED"),), timeframes=("H4",)))
    assert isinstance(gw.resolve("f", _entry(), I, I, 3, 10, _health(), consumer_id="FW"), G.Binding)

def test_valid_unaffected_controls_fw_ml_and_the_unlabelled_legacy_path():
    for cid in ("FW", "ML", None):
        assert isinstance(_gw(avail=4).resolve("c", _entry(), I, I, 3, 10, _health(), consumer_id=cid), G.Binding)
    gw = _gw(avail=4); gw.final_store = V.FinalResolutionStore()
    assert isinstance(gw.resolve_window("w", V.FinalResolutionIdentity("FW", None, "EURUSD", "W1"), _entry(), I, I, 3, 10, _health()), G.Binding)
