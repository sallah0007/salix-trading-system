"""Step 1 (D11, Contract V0.38 H1 'CONSUMER_ID = FW | ML | other authorized consumer'): before this change any consumer label obtained a Binding from the ordinary issuer (`resolve`, `resolve_window`). The only existing
authorizing input is the issued-request manifest registry; a consumer other than FW/ML now needs a registered manifest naming it. Synthetic only."""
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
    assert _code(gw.resolve, "a", _entry(), I, I, 3, 10, _health(), consumer_id="THIRD") == "CONSUMER_NOT_AUTHORIZED_NO_ISSUED_REQUEST"      # no registry at all
    gw.request_manifests = _reg()                                                                                                           # registry present, request not registered (require=False legacy path)
    assert _code(gw.resolve, "a", _entry(), I, I, 3, 10, _health(), consumer_id="THIRD") == "CONSUMER_NOT_AUTHORIZED_NO_ISSUED_REQUEST"
    gw.final_store = V.FinalResolutionStore()
    assert _code(gw.resolve_window, "w", V.FinalResolutionIdentity("THIRD", None, "EURUSD", "W1"), _entry(), I, I, 3, 10, _health()) == "CONSUMER_NOT_AUTHORIZED_NO_ISSUED_REQUEST"
    assert gw.final_store.evaluations == 0 and gw.outcome("a", "THIRD") is None                                                              # refused before any evaluation or stored outcome

def test_registered_manifest_naming_that_consumer_is_the_authorizing_evidence_and_foreign_ones_stay_refused():
    gw = _gw(avail=4); gw.request_manifests = _reg(); gw.request_manifests.register("a", _third_manifest())
    assert isinstance(gw.resolve("a", _entry(), I, I, 3, 10, _health(), consumer_id="THIRD"), G.Binding)
    gw.request_manifests.register("b", _third_manifest("OTHER2"))
    assert _code(gw.resolve, "b", _entry(), I, I, 3, 10, _health(), consumer_id="THIRD") == "CONSUMER_REQUEST_FOREIGN_CONSUMER"

def test_valid_unaffected_controls_fw_ml_and_the_unlabelled_legacy_path():
    for cid in ("FW", "ML", None):
        assert isinstance(_gw(avail=4).resolve("c", _entry(), I, I, 3, 10, _health(), consumer_id=cid), G.Binding)
    gw = _gw(avail=4); gw.final_store = V.FinalResolutionStore()
    assert isinstance(gw.resolve_window("w", V.FinalResolutionIdentity("FW", None, "EURUSD", "W1"), _entry(), I, I, 3, 10, _health()), G.Binding)
