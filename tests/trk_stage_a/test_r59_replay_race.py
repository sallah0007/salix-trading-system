"""R59 (Manager 14 Dec, finding 1): the pinned-parameter comparison must be made INSIDE the store's serialized replay. A changed call paused immediately before `final_store.resolve` (after every precheck), while a genuine call commits, resumed and was answered with the stored Binding (or attached its own request id / second registry payload) because the comparison had been made earlier, outside the lock.
Both lanes (FW, ML), ORIGINAL_AS_OBSERVED, H1 CREATED_TS int 1, registry on and off, warm and after restart. FIXTURE stores/clocks/values only; no provider, no D13 codec, no cross-provider atomicity or publication policy is invented."""
import threading, pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.binding_registry import FinalBindingRegistry as FBR
from stage_a.storage.object_store import InMemoryObjectStore
from .test_boundaries import _entry, I
from .test_r56_step1_rev1_five_decisions import W, F, T, CONS
def cc(f, *a, **k):      # the refusal code, or None when nothing was refused (so a missing refusal is an ASSERTION failure, not a harness exception)
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None

def _state(reg): return {k: reg.get(k) for k in sorted(reg.list_prefix(""))}
def _call(w, h1, h2, rid=None, alias=None): return w.g.resolve_window(rid or w.rid, w.w, _entry(), I, I, 3, F, w.health, data_vintage_mode=w.vint, consumer_h1=h1, context_h2=h2, alias_of_request_id=alias)
def _h1(h1, h2): h1 = dict(h1); h1["CREATED_TS"] = True; return h1, h2
def _h1f(h1, h2): h1 = dict(h1); h1["CREATED_TS"] = 1.0; return h1, h2
def _h2s(h1, h2): h2 = dict(h2); h2["REQUESTED_WINDOW_START"] = True; return h1, h2
def _h2f(h1, h2): h2 = dict(h2); h2["REQUESTED_WINDOW_START"] = 1.0; return h1, h2
def _cb(h1, h2): h1, h2 = dict(h1), dict(h2); h1["CONSUMER_BINDING_ID"] = "ALT-CB"; h2["CONSUMER_BINDING_ID"] = "ALT-CB"; return h1, h2
def _rq(h1, h2): h1 = dict(h1); h1["REQUEST_ID"] = "ALT-REQ"; return h1, h2
MUT = {"h1_true": _h1, "h1_float": _h1f, "h2_start_true": _h2s, "h2_start_float": _h2f, "paired_altCB": _cb, "altReq": _rq}

def race(c, name, registry_on, restart_after=True):
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.h1["CREATED_TS"] = 1; reg = InMemoryObjectStore()
    if registry_on: w.g.binding_registry = FBR(reg)
    w.at(F - 1); cc(w.call); w.at(T)
    good1, good2 = dict(w.h1), dict(w.h2); alt1, alt2 = MUT[name](dict(w.h1), dict(w.h2)); rid = alt1["REQUEST_ID"] if name == "altReq" else w.rid
    fs = w.g.final_store; orig = fs.resolve; at_gate, release = threading.Event(), threading.Event(); out = {}
    def paused(*a, **k):
        if threading.current_thread().name == "alt": at_gate.set(); assert release.wait(10)
        return orig(*a, **k)
    fs.resolve = paused
    def alt():
        try: out["r"] = _call(w, alt1, alt2, rid)
        except Refusal as e: out["r"] = e.code
    t = threading.Thread(target=alt, name="alt"); t.start(); assert at_gate.wait(10)
    genuine = _call(w, good1, good2); before = _state(reg) if registry_on else None; n = fs.evaluations
    release.set(); t.join(10); fs.resolve = orig
    return w, reg, out["r"], genuine, before, n, (good1, good2, alt1, alt2, rid)

@pytest.mark.parametrize("registry_on", [False, True])
@pytest.mark.parametrize("name", sorted(MUT))
@pytest.mark.parametrize("c", CONS)
def test_a_changed_call_overtaken_by_a_genuine_commit_is_refused_inside_the_replay_with_no_effect(c, name, registry_on):
    w, reg, res, genuine, before, n, (g1, g2, a1, a2, rid) = race(c, name, registry_on); fs = w.g.final_store
    assert type(genuine) is G.Binding and res == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"      # the changed call is NOT answered with the stored Binding
    assert fs.evaluations == n and w.stored() == genuine                                       # no second evaluation, one stored decision
    if registry_on: assert _state(reg) == before and len(before) >= 1                          # no second registry payload
    if name == "altReq": assert fs.identity_of(w.c, "ALT-REQ") is None                          # the alternative request id was never attached to the identity
    assert w.g.context_readback(w.rid, w.w, g1, g2) == () and w.g.context_readback(w.rid, w.w, a1, a2) != ()
    g = w.restart() if True else None                                                          # recovery: the same stored decision, still no attachment of the alternative request
    assert w.stored(g) == genuine and g.final_store.identity_of(w.c, "ALT-REQ") is None
    assert g.context_readback(w.rid, w.w, a1, a2) != () and cc(_call_on, g, w, a1, a2, rid) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and _call_on(g, w, g1, g2) == genuine
def _call_on(g, w, h1, h2, rid=None): return g.resolve_window(rid or w.rid, w.w, _entry(), I, I, 3, F, w.health, data_vintage_mode=w.vint, consumer_h1=h1, context_h2=h2)

@pytest.mark.parametrize("c", CONS)
def test_valid_duplicates_and_the_explicit_alias_still_replay_in_both_orders(c):
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.h1["CREATED_TS"] = 1; w.at(F - 1); cc(w.call); w.at(T)
    fs = w.g.final_store; orig = fs.resolve; at_gate, release = threading.Event(), threading.Event(); out = {}
    def paused(*a, **k):
        if threading.current_thread().name == "dup": at_gate.set(); assert release.wait(10)
        return orig(*a, **k)
    fs.resolve = paused
    t = threading.Thread(target=lambda: out.setdefault("r", _call(w, dict(w.h1), dict(w.h2))), name="dup"); t.start(); assert at_gate.wait(10)
    genuine = _call(w, dict(w.h1), dict(w.h2)); release.set(); t.join(10); fs.resolve = orig; n = fs.evaluations
    assert out["r"] == genuine and w.call() == genuine and fs.evaluations == n
    assert w.call(rid="OTHER-REQUEST", alias=w.rid) == genuine and fs.identity_of(w.c, "OTHER-REQUEST") == w.w

@pytest.mark.parametrize("c", CONS)
def test_the_overtaken_call_is_the_second_arrival_in_either_order_the_loser_is_refused(c):
    """order 2: the CHANGED call commits first; the GENUINE (now different) call is the one refused."""
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.h1["CREATED_TS"] = 1; w.at(F - 1); cc(w.call); w.at(T)
    a1, a2 = _h1(dict(w.h1), dict(w.h2)); first = _call(w, a1, a2); assert type(first) is G.Binding
    assert cc(w.call) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and w.stored() == first and w.g.context_readback(w.rid, w.w, a1, a2) == ()

# ======================= finding 2: R50 Augmented.rig with an H1-pinned ML resolution =======================
from stage_a.fw import outcome_desk as OD
from stage_a.gateway.h1_record import TypedH1
from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
from stage_a.ml.augmented_desk import AugmentedDesk, FWReturnRecord
from stage_a.ml import receiver as R
from . import test_boundaries as B
from .test_boundaries import _gw, _health
from .test_r28_h3 import pkg, ctx
from .test_r50_h1_augmented import FWML, Q, h1 as fwh1, mlh1

def aug_rig(registry_on=True, ml_h1=True):
    gw = _gw(avail=9); gw.final_store = FinalResolutionStore(); reg = InMemoryObjectStore()
    if registry_on: gw.binding_registry = FBR(reg)
    ref = B.R("lin"); g = FWML(); od = OD.OutcomeSeriesDesk(gw); fw = FI("FW", "M1", "XAUUSD", "W1")
    gw.resolve_window("fw-req", fw, _entry(), I, I, 3, 10, _health()); od.register_h1(TypedH1(fwh1(REQUEST_ID="fw-req")), identity=fw); od.request("fw-req", pkg(), ctx(), identity=fw)
    ml = FI("ML", "MM1", "XAUUSD", "W2"); bd = gw.resolve_window("ml-rq", ml, _entry(), I, I, 3, 10, _health(), consumer_h1=mlh1() if ml_h1 else None)
    desk = AugmentedDesk(gw, g, od); ret = FWReturnRecord("ret1", "fw-req", "fw", ("EVIDENCE", "LINEAGE"), ref); aug = R.AugmentedInput(ref, ref, ref, ref, bd, ref, ref, ref)
    desk.record_fw_return(ret); r = desk.rebind(g["ml"], aug, Q, return_id="ret1"); assert (r.verified, r.association) == (True, "HELD")
    return gw, desk, ml, reg
ALTS = {"changed_CBID": dict(CONSUMER_BINDING_ID="other"), "changed_PURPOSE": dict(PURPOSE="changed-purpose"), "CREATED_TS_True": dict(CREATED_TS=True), "CREATED_TS_float": dict(CREATED_TS=1.0), "extra_field": dict(ZZ_EXTRA=1)}
@pytest.mark.parametrize("registry_on", [False, True])
@pytest.mark.parametrize("name", sorted(ALTS))
def test_a_changed_reverse_H1_is_not_associated_before_or_after_the_genuine_one(name, registry_on):
    gw, desk, ml, reg = aug_rig(registry_on); alt = TypedH1(mlh1(**ALTS[name])); good = TypedH1(mlh1()); before = _state(reg)
    for _ in range(2): assert cc(desk.associate, "ml", alt, ml) in ("ASSOCIATION_H1_NOT_THE_RESOLVED_ONE", "H1_RECORD_VALUE_UNSUPPORTED") and desk.result_for("ml").association == "HELD" and desk.result_for("ml").consumer_binding_id is None
    r = desk.associate("ml", good, ml); assert (r.association, r.consumer_binding_id, r.manifest_or_dataset_binding_id) == ("BOUND", "MB1", "MM1")
    assert cc(desk.associate, "ml", alt, ml) == "ASSOCIATION_H1_NOT_THE_RESOLVED_ONE" and desk.associate("ml", good, ml) == r and desk.result_for("ml") == r and _state(reg) == before
def test_the_unchanged_R50_legacy_fixture_without_an_H1_keeps_its_earlier_checks_and_the_limit_is_real():
    gw, desk, ml, reg = aug_rig(False, ml_h1=False); assert gw.final_store.pin_of(ml) is not None and "H1" not in repr(gw.final_store.pin_of(ml)[-1:])
    r = desk.associate("ml", TypedH1(mlh1()), ml); assert r.association == "BOUND"      # no owning H1 evidence exists to compare: the mapping check alone applies (LIMIT: not stronger than the source allows)
    assert cc(desk.associate, "ml", TypedH1(mlh1(CONSUMER_BINDING_ID="OTHER")), ml) == "AUGMENTED_ASSOCIATION_IMMUTABLE"
def test_wrong_manifest_and_wrong_request_controls_still_refuse_and_the_genuine_one_binds():
    gw, desk, ml, reg = aug_rig(True)
    assert cc(desk.associate, "ml", TypedH1(mlh1(req="other-req")), ml) == "ASSOCIATION_H1_REQUEST_NOT_THE_REBIND_REQUEST" and cc(desk.associate, "ml", TypedH1(mlh1(mid="OTHER")), ml) in ("ASSOCIATION_H1_NOT_THE_RESOLVED_ONE", "ASSOCIATION_IDENTITY_NOT_ISSUED_TO_ML_REQUEST", "IDENTITY_BINDING_DIFFERS_FROM_BINDING")
    assert desk.associate("ml", TypedH1(mlh1()), ml).association == "BOUND"

# ======================= finding 3: the full wrapped representation is validated BEFORE effects =======================
from stage_a.gateway import exact_content as X
from stage_a.gateway.h1_record import TypedH1 as _TH
def nest(n):
    x = 1
    for _ in range(n): x = [x]
    return x
def _fresh(c, **zz):
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.h1.update(zz); return w
def _nothing(w): fs = w.g.final_store; return (fs.admission_of(w.w), w.stored(), fs.pin_of(w.w), fs.evaluations, fs.identity_of(w.c, w.rid))
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("n", [1, 30, 61])
def test_a_wrapped_pin_within_the_representable_depth_is_decided_replayed_warm_and_after_restart_and_read_back(c, n):
    w = _fresh(c, ZZ=nest(n)); w.at(F - 1); cc(w.call); b = w.at(T).call()
    assert type(b) is G.Binding and w.call() == b and w.g.context_readback(w.rid, w.w, w.h1, w.h2) == ()
    g = w.restart(); assert w.call(g=g) == b and g.context_readback(w.rid, w.w, w.h1, w.h2) == ()
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("n", [62, 63, 64, 70, 500])
def test_a_wrapped_pin_beyond_the_representable_depth_is_refused_before_any_effect(c, n):
    w = _fresh(c, ZZ=nest(n)); w.at(F - 1); before = _nothing(w)
    assert cc(w.call) in ("CONTEXT_PIN_CONTENT_NOT_REPRESENTABLE", "CONTEXT_H1_CONTENT_NOT_PINNABLE") and _nothing(w) == before == (None, None, None, 0, None)
    w.at(T); assert cc(w.call) in ("CONTEXT_PIN_CONTENT_NOT_REPRESENTABLE", "CONTEXT_H1_CONTENT_NOT_PINNABLE") and _nothing(w) == before
@pytest.mark.parametrize("c", CONS)
def test_an_int_beyond_the_text_conversion_limit_is_refused_before_any_effect_not_raised_with_a_pin_present(c):
    w = _fresh(c, ZZ=10**4301); w.at(F - 1); assert cc(w.call) == "CONTEXT_H1_CONTENT_NOT_PINNABLE" and _nothing(w) == (None, None, None, 0, None)
    ok = _fresh(c, ZZ=10**4000); ok.at(F - 1); cc(ok.call); assert type(ok.at(T).call()) is G.Binding      # below the limit the same content round-trips and works
@pytest.mark.parametrize("c", CONS)
def test_colliding_escaped_keys_and_surrogate_scalars_are_refused_valid_unicode_works_and_a_swap_is_not_the_same_content(c):
    emoji, pair = chr(0x1f600), chr(0xd83d) + chr(0xde00)
    for bad in ({emoji: 1, pair: 2}, {pair: 1}, pair, [pair], {"k": [{pair: 0}]}):
        w = _fresh(c, ZZ=bad); w.at(F - 1); assert cc(w.call) == "CONTEXT_H1_CONTENT_NOT_PINNABLE" and _nothing(w) == (None, None, None, 0, None)
    w = _fresh(c, ZZ={emoji: 1, "é": "日本語", "k": emoji}); w.at(F - 1); cc(w.call); b = w.at(T).call(); assert type(b) is G.Binding and w.restart() is not None and w.call(g=w.restart()) == b
    w.h1["ZZ"] = {emoji: 1, "é": "日本語", "k": pair}; assert cc(w.call) in ("CONTEXT_H1_CONTENT_NOT_PINNABLE", "RESOLUTION_IDENTITY_PARAMETERS_DIFFER") and w.stored() == b
    w.h1["ZZ"] = {emoji: 1, "é": "日本語", "k": "x"}; assert cc(w.call) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"
def test_the_snapshot_rule_itself_refuses_what_json_text_would_silently_change_and_keeps_valid_content():
    for bad in (chr(0xd83d) + chr(0xde00), {chr(0xd83d) + chr(0xde00): 1}, [chr(0xd83d) + chr(0xde00)], 10**4301, {chr(0x1f600): 1, chr(0xd83d) + chr(0xde00): 2}): assert refused_x(X.snapshot, bad) == "CONTENT_VALUE_UNSUPPORTED"
    for ok in (chr(0xd800), {chr(0xdc00): 1}, chr(0x1f600), {"é": [1, 2.5, None, True, "日本語"]}, -0.0, 10**300, "", {}): assert X.same(ok, X.snapshot(ok)) and X.exact_equal(X.snapshot(ok), X.snapshot(ok))
    assert refused_x(X.same, chr(0x1f600), chr(0xd83d) + chr(0xde00)) == "CONTENT_VALUE_UNSUPPORTED"      # the swap is refused, never judged 'same'
def refused_x(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
def test_a_typed_H1_with_a_non_roundtrippable_value_is_refused_at_construction():
    from .test_r50_h1_augmented import h1 as fwh1
    for bad in (chr(0xd83d) + chr(0xde00), 10**4301): assert refused_x(_TH, fwh1(ZZ=bad)) in ("H1_RECORD_VALUE_UNSUPPORTED", "H1_FIELD_MISSING")

# ======================= finding 4: response_issue exact key types and values (FW and ML consumers, warm and recovered) =======================
from stage_a.gateway import response_issue as RI
from . import test_boundaries as TB
from .test_r56_response_issue import issuer, registry, manifest, K, CTX
def _issued(consumer="FW", durable=None):
    g = TB._gw(); reg = registry(); g.request_manifests = reg; reg.register("q", manifest(consumer=consumer)); b = g.resolve("q", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id=consumer); assert isinstance(b, G.Binding)
    kw = {"durable": durable} if durable is not None else {}; return g, reg, kw, issuer(g, reg, **kw)
@pytest.mark.parametrize("durable_on", [False, True])
@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_an_alias_of_query_asof_or_of_the_sub_request_key_is_not_a_retry_and_a_valid_retry_is_the_same_package(consumer, durable_on):
    d = InMemoryObjectStore() if durable_on else None; g, reg, kw, iss = _issued(consumer, d)
    assert cc(iss.issue, "q", {K: "q"}, query_asof=15.0) == "CONSUMER_RESPONSE_SHAPE_INVALID"      # a FRESH float query_asof is refused by the shape check, so a retry must not be easier than the first call
    p = iss.issue("q", {K: "q"}, query_asof=15); assert iss.issue("q", {K: "q"}, query_asof=15) is p
    wrong_asof = [15.0, True, 16]; alias_keys = [(K[0], True), (K[0], 1.0)]
    def check(i):
        for a in wrong_asof: assert cc(i.issue, "q", {K: "q"}, query_asof=a) == "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY", a
        for k in alias_keys: assert cc(i.issue, "q", {k: "q"}, query_asof=15) == "RESPONSE_ISSUE_SUB_REQUEST_MAP_NOT_THE_MANIFEST_FEATURES", k
        assert cc(i.issue, "q", {K: "other"}, query_asof=15) == "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY" and cc(i.issue, "q", {K: b"q"}, query_asof=15) == "RESPONSE_ISSUE_SUB_REQUEST_MAP_NOT_THE_MANIFEST_FEATURES"
        assert cc(i.readback, "q", consumer, dataclasses_replace(p, query_asof=15.0), CTX) == "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE" and i.readback("q", consumer, i.issue("q", {K: "q"}, query_asof=15), CTX) is not None
    check(iss)
    if durable_on: fresh = issuer(g, reg, **kw); r = fresh.recover("q"); assert exact(r, p); check(fresh); assert exact(fresh.issue("q", {K: "q"}, query_asof=15), p)
import dataclasses
def dataclasses_replace(p, **k): return dataclasses.replace(p, **k)
def exact(a, b): return X.exact_equal(a, b)
def test_the_sub_request_map_rejects_non_exact_types_without_effects():
    g, reg, kw, iss = _issued("FW", InMemoryObjectStore())
    for bad in ({(K[0], True): "q"}, {(K[0], 1.0): "q"}, {K: 1}, {K: True}, {K: None}):
        assert cc(iss.issue, "q", bad, query_asof=15) == "RESPONSE_ISSUE_SUB_REQUEST_MAP_NOT_THE_MANIFEST_FEATURES"
    assert not list(iss._dur.list_prefix("issue/package/"))      # nothing persisted by a refused call
    assert iss.issue("q", {K: "q"}, query_asof=15) is not None

# ======================= §7.11 review: stored-vs-presented record compares that did NOT type-check their ingress =======================
import dataclasses as _dc
from stage_a.ml import tracker_ml_contract as TMC
class _Forged(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__
def test_a_feature_view_manifest_retried_with_an_int_alias_is_not_the_stored_manifest():
    from .test_r53_tracker_ml_contract import setup
    m, res, st, fk, hs, rows = setup()
    assert st.register("ml-writer", m) is m      # the identical retry is idempotent
    for alias in (_dc.replace(m, splits=(("train", False, 100), ("validation", 100, 150), ("test", 150, 200))), _dc.replace(m, fitting_windows=(("w1", False, 90),))):      # False == 0 (a float is refused earlier by the manifest's own freeze)
        assert cc(st.register, "ml-writer", alias) == "FEATURE_VIEW_MANIFEST_IMMUTABLE"
    assert st.get(m.manifest_id) is m
def test_a_consumer_binding_record_made_of_forged_equal_strings_is_not_the_stored_record():
    gw = _gw(); gw.final_store = FinalResolutionStore(); w = FI("FW", "M1", "XAUUSD", "W1")
    from .test_r50_h1_augmented import _entry as _e
    gw.resolve_window("rq1", w, _e(), I, I, 3, 10, _health()); d = OD.OutcomeSeriesDesk(gw); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", "M1"), identity=w)
    forged = OD.ConsumerBindingRecord(_Forged("B1"), "FW", "rq1", _Forged("M1"))
    assert cc(d.register_consumer_binding, forged, identity=w) in ("CONSUMER_BINDING_IMMUTABLE", "CONSUMER_BINDING_RECORD_MALFORMED") and type(d._cb["B1"].consumer_binding_id) is str
def test_an_FW_return_record_of_forged_equal_strings_is_not_the_recorded_return():
    from .test_r50_h1_augmented import FWML
    gw, desk, ml, reg = aug_rig(False); ref = B.R("lin"); g = FWML()
    ret = desk._ret["ret1"]; assert desk.record_fw_return(FWReturnRecord("ret1", "fw-req", "fw", ("EVIDENCE", "LINEAGE"), ref)) is ret      # the identical retry is idempotent
    assert cc(desk.record_fw_return, FWReturnRecord(_Forged("ret1"), _Forged("fw-req"), _Forged("fw"), ("EVIDENCE", "LINEAGE"), ref)) in ("FW_RETURN_IMMUTABLE", "FW_RETURN_RECORD_MALFORMED") and desk._ret["ret1"] is ret

# ======================= the undecided-but-pinned race: a stale 'no pin yet' call is refused BEFORE any dependency/Health work =======================
from stage_a.gateway import request_basis as RB
from .test_boundaries import _health as _hl
@pytest.mark.parametrize("c", CONS)
def test_a_call_that_read_no_pin_then_loses_the_race_to_a_pinned_hold_is_refused_before_any_health_read(c):
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.h1["CREATED_TS"] = 1; sup = G.HealthSupplier(lambda: _hl(ok=True)); bas = RB.RequestBasis(mode="ORIGINAL_AS_OBSERVED"); w.at(F - 1)
    def call(h1, h2): return w.g.resolve_window(w.rid, w.w, _entry(), I, I, 3, F, sup, data_vintage_mode=w.vint, consumer_h1=h1, context_h2=h2, request_basis=bas)
    fs = w.g.final_store; orig = fs.resolve; at_gate, release = threading.Event(), threading.Event(); out = {}
    def paused(*a, **k):
        if threading.current_thread().name == "alt": at_gate.set(); assert release.wait(10)
        return orig(*a, **k)
    fs.resolve = paused; alt1 = dict(w.h1, CREATED_TS=True)
    def alt():
        try: out["r"] = call(alt1, dict(w.h2))
        except Refusal as e: out["r"] = e.code
    t = threading.Thread(target=alt, name="alt"); t.start(); assert at_gate.wait(10)
    assert cc(call, dict(w.h1), dict(w.h2)) == "RESOLUTION_BEFORE_SETTLEMENT" and fs.pin_of(w.w) is not None      # the genuine hold wrote the pin while the changed call was already past its own (empty) read
    w.at(T); release.set(); t.join(10); fs.resolve = orig
    assert out["r"] == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and sup.calls == 0 and w.stored() is None      # refused BEFORE the Health supplier was read, and nothing was decided
    done = call(dict(w.h1), dict(w.h2)); assert w.stored() == done and sup.calls == 1 and call(dict(w.h1), dict(w.h2)) == done and sup.calls == 1      # the genuine call still decides exactly once (whatever the fixture's decision is), and a replay reads nothing


# ======================= the mixed-vintage declaration and the registry as owning evidence of an association =======================
from .test_r56_step1_batch106_g4_aggregate_issue import Agg, KI, KJ, ORIG, CORR
@pytest.mark.parametrize("kind", ["FW", "ML"])
def test_a_mixed_declaration_whose_lineage_versions_are_aliases_is_not_the_governed_lineage_and_not_a_retry(kind):
    a = Agg(kind); iss = a.issuer(); alias = a.decl(lineage=((KI[0], True, ORIG, None), (KJ[0], True, CORR, None)))
    assert cc(a.issue, iss, alias) == "MIXED_VINTAGE_LINEAGE_MISMATCH" and not iss._issued      # refused before anything is stored or issued
    p = a.issue(iss, a.decl()); assert a.issue(iss, a.decl()) is p
    assert cc(a.issue, iss, alias) == "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY" and a.issue(iss, a.decl()) is p
def test_a_registry_that_diverged_from_the_pin_is_not_an_association_evidence_even_when_the_pinned_H1_matches():
    from stage_a.ops.keys_v1 import binding_key
    gw, desk, ml, reg = aug_rig(True); good = TypedH1(mlh1()); key = binding_key("MB1"); assert reg.get(key) is not None
    other = TypedH1(mlh1(PURPOSE="registry-held-other-purpose")); cbid, raw = FBR.payload(other); assert cbid == "MB1"
    reg._d[key] = (raw, reg._d[key][1])      # SIMULATED divergence of the registry's own final object for this CBID (the in-memory store's internals are a fixture)
    assert cc(desk.associate, "ml", good, ml) == "ASSOCIATION_H1_NOT_THE_RESOLVED_ONE" and desk.result_for("ml").association == "HELD"
