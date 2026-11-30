"""R55 E09-M1 (Build Plan p1063-1072; Root 210 counterexample): ONE final immutable H1 CONSUMER_BINDING per CBID. The FULL typed H1 content (every field, incl. PACKAGE_HASH, FINAL_PACKAGE_HASH, BOUND_PAYLOAD_OR_PACKAGE_ID) is pinned with the issued final-resolution identity
(durable store) and held by the FW desk per CBID. A second payload under the same CBID/request/consumer/manifest binding/identity/H2 is refused on registration, on resolve_window (same identity), on the consumer-side readback and on FW request, fresh and after a restart (new Gateway + desk over the retained durable store);
an exact retry is idempotent; a new legitimate binding (new CBID/request/identity) resolves on its own. Limits: candidate/SIM stores; the values are SELF-DECLARED test strings, not governed hashes or a governed H1 byte codec (held); CBID != manifest binding id; no claim that no other generic store exists; FW `delivered` stays False (held H3)."""
import pytest
from stage_a.errors import Refusal
from stage_a.fw import outcome_desk as OD
from stage_a.gateway.durable_final_store import DurableFinalResolutionStore as DS
from stage_a.gateway.h1_record import TypedH1
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r55_gateway_context_delivery as GD
from . import test_r55_consumer_context_path as CC
from .test_boundaries import _gw, _entry, _health, I
from .test_r28_h3 import pkg, ctx
FIELDS = ("PACKAGE_HASH", "FINAL_PACKAGE_HASH", "BOUND_PAYLOAD_OR_PACKAGE_ID")
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def win(g, w, h1, h2, rid="rq1"): return g.resolve_window(rid, w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2)
def rig():
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; obj = InMemoryObjectStore(); g = _gw(); g.final_store = DS(obj); w = FI("FW", "M1", "XAUUSD", "W1")
    return r, s, h1, h2, obj, g, w
@pytest.mark.parametrize("field", FIELDS)
def test_a_second_payload_under_the_same_cbid_is_refused_everywhere_fresh_retry_and_restart_and_a_new_binding_resolves_on_its_own(field):
    r, s, h1, h2, obj, g, w = rig(); o = win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g); rec = d.register_h1(TypedH1(h1), identity=w)           # genuine control
    other = dict(h1, **{field: "DIFFERENT-SELF-DECLARED-PAYLOAD"}); T2 = TypedH1(other); assert T2.thaw()[field] != h1[field]                  # the changed H1 is itself VALID (typed validation passes): same CBID/request/consumer/manifest binding
    assert d.register_h1(TypedH1(h1), identity=w) == rec                                                                                      # exact retry: idempotent
    assert code(d.register_h1, T2, identity=w) == "CONSUMER_BINDING_H1_CONTENT_IMMUTABLE"                                                      # same desk
    d_fresh = OD.OutcomeSeriesDesk(g); assert code(d_fresh.register_h1, T2, identity=w) == "CONSUMER_BINDING_H1_NOT_THE_RESOLVED_ONE"            # a desk that never saw the genuine one still reads the pin
    assert code(win, g, w, other, h2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and g.final_store.evaluations == 1                              # window resolution is NOT silently reused for another payload
    assert g.context_readback("rq1", w, other, h2) == ("CONTEXT_NOT_THE_RESOLVED_ONES",) and g.context_readback("rq1", w, h1, h2) == ()
    assert code(d.request, "rq1", pkg(), ctx(), identity=w, consumer_h1=other, context_h2=h2) == "CONTEXT_NOT_THE_RESOLVED_ONES"
    assert d.request("rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2).delivered is False                                       # genuine: still issued (delivered False = held H3)
    g2 = _gw(); g2.final_store = DS(obj); g2.final_store.recover(); assert win(g2, w, h1, h2) == o and g2.final_store.evaluations == 0           # restart: stored outcome, nothing re-evaluated
    assert code(win, g2, w, other, h2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"; dd = OD.OutcomeSeriesDesk(g2)
    assert code(dd.register_h1, T2, identity=w) == "CONSUMER_BINDING_H1_NOT_THE_RESOLVED_ONE"; assert dd.register_h1(TypedH1(h1), identity=w) == rec  # genuine H1 registers again after restart
    h1b = CC.fwh1(REQUEST_ID="rq2", CONSUMER_BINDING_ID="B2", MANIFEST_OR_DATASET_BINDING_ID="M2", **{field: "LEGIT-OTHER"}); w2 = FI("FW", "M2", "XAUUSD", "W2")      # a NEW legitimate binding (new CBID/request/identity) may carry other package fields
    assert win(g2, w2, h1b, r.bind(s, h1b)["h2"], "rq2") is not None and dd.register_h1(TypedH1(h1b), identity=w2).consumer_binding_id == "B2"
def test_the_legacy_no_context_window_without_an_h1_is_unaffected():
    g = _gw(); g.final_store = DS(InMemoryObjectStore()); w = FI("FW", "M1", "XAUUSD", "WL"); win(g, w, None, None); assert not isinstance(g.final_store.pin_of(w)[-1], dict)
    assert g.context_readback("rq1", w, None, None) == ()
@pytest.mark.parametrize("field", FIELDS)
def test_the_same_holds_for_a_genuine_not_requested_window_without_h2(field):
    from tests.trk_stage_a.test_r50_h1_augmented import h1 as H1
    plain = H1(ELIGIBILITY_AS_OF_T=CC.FENCE); g = _gw(); g.final_store = DS(InMemoryObjectStore()); w = FI("FW", "M1", "XAUUSD", "WN"); win(g, w, plain, None)
    other = dict(plain, **{field: "DIFFERENT-SELF-DECLARED-PAYLOAD"}); assert TypedH1(other).thaw()[field] != plain[field]
    assert code(win, g, w, other, None) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and g.context_readback("rq1", w, other, None) == ("CONTEXT_NOT_THE_RESOLVED_ONES",)
    assert g.context_readback("rq1", w, plain, None) == () and g.context_readback("rq1", w, None, None) == () and win(g, w, plain, None) is not None       # genuine retry + both-omitted stay delivered
    assert code(OD.OutcomeSeriesDesk(g).register_h1, TypedH1(other), identity=w) == "CONSUMER_BINDING_H1_NOT_THE_RESOLVED_ONE"


# ---- E09-M1 CBID-keyed final object (independent of window identity / desk / process)
from stage_a.gateway.binding_registry import FinalBindingRegistry as FBR
from stage_a.ops.keys_v1 import binding_key
from stage_a.errors import UnknownCommit
@pytest.mark.parametrize("field", FIELDS)
def test_the_same_cbid_cannot_be_re_presented_with_different_package_fields_under_another_identity_gateway_or_restart(field):
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; reg_obj = InMemoryObjectStore(); fin = InMemoryObjectStore()
    g = _gw(); g.final_store = DS(fin); g.binding_registry = FBR(reg_obj); w = FI("FW", "M1", "XAUUSD", "W1"); win(g, w, h1, h2)
    assert g.binding_registry.final_payload("B1")[field] == h1[field] and reg_obj.get(binding_key("B1")) is not None                          # the final object exists at the candidate key, FINAL_PACKAGE_HASH inside it
    win(g, w, h1, h2); assert g.binding_registry.register(TypedH1(h1)) == "B1"                                                                  # exact retry idempotent
    other = dict(h1, **{field: "DIFFERENT-SELF-DECLARED-PAYLOAD"}); w_other = FI("FW", "M1", "XAUUSD", "W-OTHER")                              # SAME CBID, a DIFFERENT window identity: its own pin is empty, only the CBID object can refuse
    assert code(win, g, w_other, other, r.bind(s, other)["h2"]) == "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL" and g.final_store.pin_of(w_other) is None
    g2 = _gw(); g2.final_store = DS(InMemoryObjectStore()); g2.binding_registry = FBR(reg_obj)                                                 # another gateway/process over the retained registry objects
    assert code(win, g2, w_other, other, r.bind(s, other)["h2"]) == "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL"
    g3 = _gw(); g3.final_store = DS(InMemoryObjectStore()); g3.binding_registry = FBR(InMemoryObjectStore()); win(g3, w_other, other, r.bind(s, other)["h2"])       # this gateway ISSUED w_other with `other` (own empty registry) ...
    g3.binding_registry = FBR(reg_obj); d3 = OD.OutcomeSeriesDesk(g3)                                                                           # ... then points at the retained registry that already holds the genuine final object
    assert code(d3.register_h1, TypedH1(other), identity=w_other) == "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL" and d3._cb == {} and d3._h1 == {}   # conflicting final: refused, the desk is unchanged
    assert FBR(reg_obj).final_payload("B1") == json_round(h1)                                                                                 # the final object is untouched
def json_round(d):
    import json; return json.loads(json.dumps(d, sort_keys=True))
def test_the_registry_handles_unknown_commit_landed_dropped_and_never_landing_and_never_overwrites():
    h1 = CC.fwh1(); st = InMemoryObjectStore(); reg = FBR(st)
    st.drop_next_write = True; assert reg.register(h1) == "B1" and reg.final_payload("B1") == json_round(h1)                                    # write dropped (UnknownCommit): re-attempted, read back
    class Never(InMemoryObjectStore):
        def put_if_absent(self, k, d): raise UnknownCommit("never")
    assert code(FBR(Never()).register, h1) == "CONSUMER_BINDING_WRITE_NOT_LANDED"
    assert code(FBR, None) == "BINDING_REGISTRY_STORE_MISSING" and code(FBR(st).register, {"CONSUMER_BINDING_ID": ""}) == "BINDING_REGISTRY_H1_INVALID"
    assert code(FBR(st).register, dict(h1, PACKAGE_HASH=b"raw-bytes")) == "BINDING_REGISTRY_H1_NOT_SERIALISABLE"


# ---- ORDER (Root 212 call-order finding): every issued-window / correlation / conflict check happens BEFORE a registry effect
def snapshot(reg_obj): return dict(reg_obj._d)
def test_a_refused_registration_never_occupies_the_final_cbid_slot_and_the_genuine_binding_then_resolves_registers_retries_and_restarts():
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; reg_obj = InMemoryObjectStore(); fin = InMemoryObjectStore()
    g = _gw(); g.final_store = DS(fin); g.binding_registry = FBR(reg_obj); d = OD.OutcomeSeriesDesk(g); w = FI("FW", "M1", "XAUUSD", "W1"); bad = dict(h1, PACKAGE_HASH="unissued-different-package"); empty = snapshot(reg_obj)
    assert code(d.register_h1, TypedH1(bad), identity=w) == "CONSUMER_BINDING_NOT_THE_ISSUED_WINDOW_IDENTITY"                                  # NO issued window yet
    assert snapshot(reg_obj) == empty and d._cb == {} and d._h1 == {} and d._by_req == {}                                                       # registry and desk unchanged
    for why, hh, ww in (("wrong request", dict(h1, REQUEST_ID="rq-other"), w), ("foreign manifest binding", dict(h1, MANIFEST_OR_DATASET_BINDING_ID="M-OTHER"), w), ("foreign consumer identity", h1, FI("ML", "M1", "XAUUSD", "W1"))):
        assert code(d.register_h1, TypedH1(hh), identity=ww), why; assert snapshot(reg_obj) == empty and d._cb == {}, why
    o = win(g, w, h1, h2); assert reg_obj.get(binding_key("B1")) is not None                                                                    # the genuine binding resolves AFTER all those refusals (the slot was never poisoned)
    rec = d.register_h1(TypedH1(h1), identity=w); before = snapshot(reg_obj)
    assert code(d.register_h1, TypedH1(bad), identity=w) == "CONSUMER_BINDING_H1_CONTENT_IMMUTABLE" and snapshot(reg_obj) == before            # a refused registration after issuance leaves the registry unchanged
    assert d.register_h1(TypedH1(h1), identity=w) == rec and snapshot(reg_obj) == before                                                        # genuine retry idempotent
    g2 = _gw(); g2.final_store = DS(fin); g2.final_store.recover(); g2.binding_registry = FBR(reg_obj); assert win(g2, w, h1, h2) == o and OD.OutcomeSeriesDesk(g2).register_h1(TypedH1(h1), identity=w) == rec     # restart
    assert code(win, g2, w, bad, h2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and snapshot(reg_obj) == before                                  # conflicting-final control stays
def test_a_window_request_rejected_before_resolution_mints_no_final_binding():
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; reg_obj = InMemoryObjectStore(); g = _gw(); g.final_store = DS(InMemoryObjectStore()); g.binding_registry = FBR(reg_obj); w = FI("FW", "M1", "XAUUSD", "W1")
    for why, kw in (("bad H1 request id", dict(rid="not-the-h1-request")), ):
        assert code(win, g, w, h1, h2, kw["rid"]), why; assert reg_obj._d == {} and g.final_store.pin_of(w) is None
    assert code(g.resolve_window, "rq1", w, _entry(), I, I, 3, CC.FENCE + 1, _health(), consumer_h1=h1, context_h2=h2) and reg_obj._d == {}        # cutoff differs from the fence: refused before any pin/registry effect
    win(g, w, h1, h2); assert reg_obj.get(binding_key("B1")) is not None and g.final_store.evaluations == 1                                   # only a resolved window mints the final object
def test_a_resolution_that_fails_at_the_commit_point_mints_no_final_binding_and_the_retry_reconciles():
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; reg_obj = InMemoryObjectStore(); fin = InMemoryObjectStore(); g = _gw(); g.final_store = DS(fin); g.binding_registry = FBR(reg_obj); w = FI("FW", "M1", "XAUUSD", "W1")
    class Boom(Exception): pass
    real = g.final_store.resolve
    def failing(*a, **k): raise Refusal("store down", code="FINAL_STORE_DOWN_TEST")
    g.final_store.resolve = failing
    assert code(win, g, w, h1, h2) == "FINAL_STORE_DOWN_TEST" and reg_obj._d == {}                                                              # the window never resolved: no final binding minted
    g.final_store.resolve = real; o = win(g, w, h1, h2); assert reg_obj.get(binding_key("B1")) is not None and win(g, w, h1, h2) == o           # retry reconciles


# ---- request ALIAS (Root 211/212 regression): a NEW REQUEST_ID for the SAME final identity reuses the original outcome with the original final H1/context
def alias_of(h1, rid="rq2"): return dict(h1, REQUEST_ID=rid)
def test_a_new_request_id_for_the_same_final_identity_reuses_the_original_outcome_context_and_final_binding_fresh_and_recovered_and_on_the_consumer_path():
    r, s, h1, h2, obj, g, w = rig(); g.binding_registry = FBR(InMemoryObjectStore()); o = win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g); rec = d.register_h1(TypedH1(h1), identity=w); reg = g.binding_registry
    final_before = reg._s.get(binding_key("B1")); ev = g.final_store.evaluations; a = alias_of(h1); h2a = r.bind(s, a)["h2"]
    o2 = win(g, w, a, h2a, "rq2"); assert o2 == o and g.final_store.evaluations == ev == 1                                                     # same identity: original outcome, zero new evaluations
    assert g.final_store.pin_of(w)[-1]["H1"]["PACKAGE_HASH"] == h1["PACKAGE_HASH"] and "REQUEST_ID" not in g.final_store.pin_of(w)[-1]["H1"]      # the original final H1/context pin retained (alias excluded from the canonical payload identity)
    assert reg._s.get(binding_key("B1")) == final_before and reg.final_payload("B1")["REQUEST_ID"] == "rq1"                                      # the CBID final object is NOT rewritten and still names the original request
    assert g.context_readback("rq2", w, a, h2a) == () and g.context_readback("rq1", w, h1, h2) == ()
    assert code(d.request, "rq2", pkg(), ctx(), identity=w, consumer_h1=a, context_h2=h2a) == "OUTCOME_REQUEST_CONSUMER_BINDING_FOR_DIFFERENT_WINDOW"      # the alias request is NOT usable until its H1 is registered against the issued identity
    rec2 = d.register_h1(TypedH1(a), identity=w); assert rec2 == rec and d._by_req["rq2"] == "B1" and d._cb["B1"].request_id == "rq1"            # alias correlation is separate: same CBID, original record kept
    assert d.request("rq2", pkg(), ctx(), identity=w, consumer_h1=a, context_h2=h2a).delivered is False                                       # actual consumer path under the alias (delivered False = held H3)
    assert d.request("rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2).delivered is False
    g2 = _gw(); g2.final_store = DS(obj); g2.final_store.recover(); g2.binding_registry = reg; d2 = OD.OutcomeSeriesDesk(g2)                    # restart over retained objects
    assert win(g2, w, h1, h2) == o and win(g2, w, a, h2a, "rq2") == o and g2.final_store.evaluations == 0
    d2.register_h1(TypedH1(h1), identity=w); d2.register_h1(TypedH1(a), identity=w); assert d2.request("rq2", pkg(), ctx(), identity=w, consumer_h1=a, context_h2=h2a).delivered is False
    assert code(d2.request, "rq2", pkg(), ctx(), identity=w) == "CONTEXT_PINNED_IDENTITY_REQUIRES_H1_AND_H2_READBACK"                          # both-omitted still denied under the alias
@pytest.mark.parametrize("field", FIELDS)
def test_an_alias_with_a_changed_package_field_a_foreign_identity_or_an_unissued_request_is_still_refused(field):
    r, s, h1, h2, obj, g, w = rig(); g.binding_registry = FBR(InMemoryObjectStore()); win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g); d.register_h1(TypedH1(h1), identity=w); reg = g.binding_registry; before = dict(reg._s._d); a = alias_of(h1); h2a = r.bind(s, a)["h2"]
    bad = dict(a, **{field: "DIFFERENT-SELF-DECLARED-PAYLOAD"}); h2b = r.bind(s, bad)["h2"]
    assert code(win, g, w, bad, h2b, "rq2") == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and dict(reg._s._d) == before                              # changed field under the alias: refused, nothing written
    win(g, w, a, h2a, "rq2"); assert code(d.register_h1, TypedH1(bad), identity=w) in ("CONSUMER_BINDING_H1_CONTENT_IMMUTABLE", "CONSUMER_BINDING_H1_NOT_THE_RESOLVED_ONE") and dict(reg._s._d) == before
    assert g.context_readback("rq2", w, bad, h2b) == ("CONTEXT_NOT_THE_RESOLVED_ONES",)
    w2 = FI("FW", "M1", "XAUUSD", "W2"); a3 = alias_of(h1, "rq3"); assert code(win, g, w2, a3, r.bind(s, a3)["h2"], "rq3") is None and g.final_store.pin_of(w2)[-1]["H1"]["PACKAGE_HASH"] == h1["PACKAGE_HASH"]   # a DIFFERENT identity may carry the same payload under another request (its own resolution); it is not the first identity's alias
    assert code(d.register_h1, TypedH1(a3), identity=w2) is None and d._by_req["rq3"] == "B1" and code(d.register_h1, TypedH1(alias_of(h1, "rq3")), identity=w) == "CONSUMER_BINDING_NOT_THE_ISSUED_WINDOW_IDENTITY"   # wrong identity/request reassociation: rq3 belongs to w2, not w
    assert code(d.register_h1, TypedH1(alias_of(h1, "rq-unissued")), identity=w) == "CONSUMER_BINDING_NOT_THE_ISSUED_WINDOW_IDENTITY" and dict(reg._s._d) == before   # an unissued alias request is not reassociated
    assert code(d.request, "rq-unissued", pkg(), ctx(), identity=w) is not None
