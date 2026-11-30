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


# ---- explicit request ALIAS (Root 215 source-boundary correction): a NEW REQUEST_ID for the SAME final identity is correlated separately; the ORIGINAL H1, final object, pin, context and outcome never change
def test_a_separately_correlated_alias_request_reuses_the_original_h1_context_and_outcome_fresh_recovered_and_on_the_consumer_path_with_every_byte_unchanged():
    r, s, h1, h2, obj, g, w = rig(); g.binding_registry = FBR(InMemoryObjectStore()); o = win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g); rec = d.register_h1(TypedH1(h1), identity=w); reg = g.binding_registry
    final_before, pin_before = reg._s.get(binding_key("B1")), g.final_store.pin_of(w)
    assert code(win, g, w, h1, h2, "rq2") == "CONTEXT_H1_REQUEST_ID_DIFFERS"                                                                    # without an explicit alias the unchanged H1 does NOT fit another request
    o2 = g.resolve_window("rq2", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2, alias_of_request_id="rq1")
    assert o2 == o and g.final_store.evaluations == 1                                                                                           # same identity: original outcome, zero new evaluations
    assert reg._s.get(binding_key("B1")) == final_before and g.final_store.pin_of(w) == pin_before and pin_before[-1]["H1"]["REQUEST_ID"] == "rq1"      # object bytes, pin and original H1 UNCHANGED
    assert g.context_readback("rq2", w, h1, h2, "rq1") == () and g.context_readback("rq2", w, h1, h2) == ("CONTEXT_CONTEXT_H1_REQUEST_ID_DIFFERS",)
    assert code(d.request, "rq2", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2) == "OUTCOME_REQUEST_CONSUMER_BINDING_FOR_DIFFERENT_WINDOW"   # not usable until the alias is associated on the desk
    assert d.register_request_alias("rq2", "rq1", identity=w) == rec and d._cb["B1"].request_id == "rq1" and reg._s.get(binding_key("B1")) == final_before
    assert d.request("rq2", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2).delivered is False and d.request("rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2).delivered is False
    assert code(d.request, "rq2", pkg(), ctx(), identity=w) == "CONTEXT_PINNED_IDENTITY_REQUIRES_H1_AND_H2_READBACK"                           # both-omitted still denied under the alias
    g2 = _gw(); g2.final_store = DS(obj); g2.final_store.recover(); g2.binding_registry = reg; d2 = OD.OutcomeSeriesDesk(g2)                    # restart over retained objects
    assert win(g2, w, h1, h2) == o and g2.resolve_window("rq2", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2, alias_of_request_id="rq1") == o and g2.final_store.evaluations == 0
    d2.register_h1(TypedH1(h1), identity=w); d2.register_request_alias("rq2", "rq1", identity=w); assert d2.request("rq2", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2).delivered is False
    assert reg._s.get(binding_key("B1")) == final_before
@pytest.mark.parametrize("field", FIELDS + ("REQUEST_ID",))
def test_a_modified_h1_under_the_same_cbid_is_refused_including_a_request_id_only_modification_and_the_registry_stays_strictly_byte_equal(field):
    r, s, h1, h2, obj, g, w = rig(); g.binding_registry = FBR(InMemoryObjectStore()); win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g); d.register_h1(TypedH1(h1), identity=w); reg = g.binding_registry; before = dict(reg._s._d)
    bad = dict(h1, **{field: "rq2" if field == "REQUEST_ID" else "DIFFERENT-SELF-DECLARED-PAYLOAD"}); h2b = r.bind(s, bad)["h2"]; rid = "rq2" if field == "REQUEST_ID" else "rq1"
    assert code(win, g, w, bad, h2b, rid) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and dict(reg._s._d) == before
    assert code(g.resolve_window, "rq2", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=bad, context_h2=h2b, alias_of_request_id="rq1") in ("RESOLUTION_IDENTITY_PARAMETERS_DIFFER", "CONTEXT_H1_REQUEST_ID_DIFFERS") and dict(reg._s._d) == before   # an alias never carries a modified H1
    assert code(reg.register, TypedH1(bad)) == "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL" and code(reg.check, TypedH1(bad)) == "CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL" and dict(reg._s._d) == before   # strict full-object byte equality, REQUEST_ID included
    assert code(d.register_h1, TypedH1(bad), identity=w) is not None and dict(reg._s._d) == before
def test_an_alias_to_a_foreign_unissued_or_invalid_original_is_refused_everywhere():
    r, s, h1, h2, obj, g, w = rig(); g.binding_registry = FBR(InMemoryObjectStore()); win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g); d.register_h1(TypedH1(h1), identity=w); reg = g.binding_registry; before = dict(reg._s._d)
    w2 = FI("FW", "M1", "XAUUSD", "W2"); h1b = CC.fwh1(REQUEST_ID="rq9", CONSUMER_BINDING_ID="B9"); win(g, w2, h1b, r.bind(s, h1b)["h2"], "rq9"); d.register_h1(TypedH1(h1b), identity=w2); before = dict(reg._s._d)
    call = lambda rid, ident, of: code(g.resolve_window, rid, ident, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2, alias_of_request_id=of)
    assert call("rq2", w, "rq9") == "REQUEST_ALIAS_ORIGINAL_NOT_ISSUED_TO_THIS_IDENTITY"                                                      # rq9 belongs to ANOTHER identity: foreign reassociation refused
    assert call("rq2", w, "rq-nonexistent") == "REQUEST_ALIAS_ORIGINAL_NOT_ISSUED_TO_THIS_IDENTITY" and call("rq1", w, "rq1") == "REQUEST_ALIAS_INVALID"
    assert dict(reg._s._d) == before and g.final_store.identity_of("FW", "rq2") is None                                                         # nothing minted or associated by the refusals
    g.resolve_window("rq2", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2, alias_of_request_id="rq1")
    for al, of, ident in (("rq2", "rq9", w), ("rq9", "rq1", w), ("rq2", "rq1", w2), ("rq2", "rq2", w), ("rq-unissued", "rq1", w)): assert code(d.register_request_alias, al, of, identity=ident) is not None, (al, of)
    assert code(d.register_request_alias, "rq2", "rq1", identity=w) is None and g.context_readback("rq2", w2, h1, h2, "rq1") != ()
    assert g.context_readback("rq-never-issued", w, h1, h2, "rq1") == ("CONTEXT_REQUEST_ALIAS_NOT_ISSUED_TO_THIS_IDENTITY",)
    assert dict(reg._s._d) == before
