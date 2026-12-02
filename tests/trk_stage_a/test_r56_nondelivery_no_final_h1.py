"""R56 Root237 (E09-M1): only an actual issued delivery may land a final H1 CBID object or a FW delivery correlation. A committed NonDeliveryResolution keeps its pin/H1/H2 request correlation and is reused unchanged on retry/restart, but mints no final CBID object, on the Gateway AND on the FW desk. Candidate/SIM stores; the governed resolution-ID carrier/codec (Build Plan p1071 / p2248) stays held and nothing here claims it; no real delivery claim."""
import pytest
from stage_a.errors import Refusal
from stage_a.fw import outcome_desk as OD
from stage_a.gateway import contracts as G
from stage_a.gateway.binding_registry import FinalBindingRegistry as FBR
from stage_a.gateway.durable_final_store import DurableFinalResolutionStore as DS
from stage_a.gateway.h1_record import TypedH1
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.ops.keys_v1 import binding_key
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r55_gateway_context_delivery as GD
from . import test_r55_consumer_context_path as CC
from .test_boundaries import _gw
from .test_r55_h1_binding_immutable import win, code, json_round

def world(wm=None):
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; fin, reg = InMemoryObjectStore(), InMemoryObjectStore()
    g = _gw(); g.final_store = DS(fin); g.binding_registry = FBR(reg); w = FI("FW", "M1", "XAUUSD", "W1")
    if wm is not None: g.set_watermark(wm)
    return r, s, h1, h2, fin, reg, g, w

def test_non_delivery_commits_and_correlates_but_lands_no_final_h1_and_retry_restart_reuse_it():
    r, s, h1, h2, fin, reg, g, w = world(wm=1); nd = win(g, w, h1, h2)
    assert type(nd).__name__ == "NonDeliveryResolution" and nd.reason == "STALE_WATERMARK"
    assert reg.get(binding_key("B1")) is None and g.binding_registry.final_payload("B1") is None            # nothing minted (pre-fix: the supplied H1 incl. FINAL_PACKAGE_HASH was written as the final CBID object)
    assert g.final_store.pin_of(w) is not None and g.final_store.outcome_for(w) == nd                             # the committed non-delivery and its H1/H2 request correlation are intact
    g.set_watermark(100); assert win(g, w, h1, h2) == nd and g.final_store.evaluations == 1 and reg.get(binding_key("B1")) is None   # retry after recovery: the original non-delivery is reused, still no object
    g2 = _gw(); g2.final_store = DS(fin); g2.final_store.recover(); g2.binding_registry = FBR(reg); assert win(g2, w, h1, h2) == nd and g2.final_store.evaluations == 0 and reg.get(binding_key("B1")) is None   # fresh Gateway over retained stores

def test_fw_desk_refuses_to_produce_or_confirm_a_final_h1_or_correlation_for_a_non_delivery_with_no_effects():
    r, s, h1, h2, fin, reg, g, w = world(wm=1); win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g)
    assert code(d.register_h1, TypedH1(h1), identity=w) == "CONSUMER_BINDING_REQUIRES_AN_ISSUED_DELIVERY"
    assert reg.get(binding_key("B1")) is None and d._cb == {} and d._h1 == {} and d._by_req == {}      # the typed-H1 refusal leaves the desk and registry untouched
    rec = OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id); assert d.register_consumer_binding(rec, identity=w) is rec            # legacy loose in-memory association is unchanged (Root243) ...
    P = __import__("tests.trk_stage_a.test_r28_h3", fromlist=["pkg", "ctx"])
    assert code(d.request, "rq1", P.pkg(), P.ctx(), identity=w) == "OUTCOME_REQUEST_WINDOW_OUTCOME_NOT_A_BINDING" and reg.get(binding_key("B1")) is None      # ... and a later request still refuses a non-Binding: no usable series
    g_abs = _gw(); g_abs.final_store = DS(fin); g_abs.final_store.recover(); d2 = OD.OutcomeSeriesDesk(g_abs)                                          # registry port ABSENT, then attached empty: still refused
    assert getattr(g_abs, "binding_registry", None) is None and code(d2.register_h1, TypedH1(h1), identity=w) == "CONSUMER_BINDING_REQUIRES_AN_ISSUED_DELIVERY"
    g_abs.binding_registry = FBR(InMemoryObjectStore()); assert code(d2.register_h1, TypedH1(h1), identity=w) == "CONSUMER_BINDING_REQUIRES_AN_ISSUED_DELIVERY" and g_abs.binding_registry.final_payload("B1") is None

def test_genuine_delivery_still_lands_the_final_h1_on_both_owners_and_foreign_conflicting_cbid_still_refuses():
    r, s, h1, h2, fin, reg, g, w = world(); o = win(g, w, h1, h2); assert isinstance(o, G.Binding)
    assert g.binding_registry.final_payload("B1") == json_round(h1)                                                   # Gateway owner
    d = OD.OutcomeSeriesDesk(g); rec = d.register_h1(TypedH1(h1), identity=w); assert rec.consumer_binding_id == "B1" and d.register_h1(TypedH1(h1), identity=w) == rec     # FW desk owner, idempotent retry
    other = dict(h1, FINAL_PACKAGE_HASH="DIFFERENT-SELF-DECLARED-PAYLOAD"); w_other = FI("FW", "M1", "XAUUSD", "W-OTHER")
    assert code(win, g, w_other, other, r.bind(s, other)["h2"]) == "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL"          # conflicting final CBID guard on the delivery path unchanged
    assert code(d.register_h1, TypedH1(other), identity=w) in ("CONSUMER_BINDING_H1_CONTENT_IMMUTABLE", "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL")
    assert g.binding_registry.final_payload("B1") == json_round(h1)

def test_conflicting_final_cbid_object_still_refuses_a_non_delivery_window_before_any_pin_read_only():
    r, s, h1, h2, fin, reg, g, w = world(); win(g, w, h1, h2)                                                         # a genuine final object exists for B1
    other = dict(h1, FINAL_PACKAGE_HASH="DIFFERENT-SELF-DECLARED-PAYLOAD"); w2 = FI("FW", "M1", "XAUUSD", "W-ND"); g.set_watermark(1)
    assert code(win, g, w2, other, r.bind(s, other)["h2"]) == "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL" and g.final_store.pin_of(w2) is None
