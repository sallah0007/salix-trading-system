"""R58 (Manager 13 Dec, TR-13 / B21): Python equality is not content identity (1 == True == 1.0, 0.0 == -0.0) while the stored JSON, the hash and the FinalBindingRegistry bytes all differ. Every place that COMPARES, pins or replays an H1/H2 record or a window's governing parameters
now uses ONE exact, type-preserving content rule (`gateway.exact_content`): snapshot the supported value once, compare canonical JSON text, refuse unsupported or ambiguous values with no effect. Existing wire/storage text is unchanged; the D13 byte codec stays HELD.
FIXTURE stores, clocks and values only: none of this is a provider, a governed H1 codec or an acceptance."""
import copy, threading, pytest
from stage_a.errors import Refusal
from stage_a.fw import outcome_desk as OD
from stage_a.gateway import contracts as G, v038 as V, exact_content as X
from stage_a.gateway.binding_registry import FinalBindingRegistry as FBR
from stage_a.gateway.durable_final_store import DurableFinalResolutionStore as DS
from stage_a.gateway.h1_record import TypedH1
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.ops.keys_v1 import binding_key
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r55_gateway_context_delivery as GD, test_r55_consumer_context_path as CC
from .test_boundaries import _gw
from .test_r28_h3 import pkg, ctx
from .test_r56_step1_rev1_five_decisions import W, F, T, CONS, cc

def refused(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None

# ---------------------------------------------------------------- the rule itself
class TestExactContentRule:
    @pytest.mark.parametrize("a,b", [(1, True), (1, 1.0), (True, 1.0), (0, False), (0, 0.0), (0.0, -0.0), ([1], [True]), ({"k": 1}, {"k": 1.0}), ({"a": [0.0]}, {"a": [-0.0]})])
    def test_python_equal_aliases_are_different_content(self, a, b):
        assert a == b and not X.same(a, b) and X.canon(a) != X.canon(b)
    def test_the_same_content_is_the_same_and_list_tuple_and_key_order_are_normalised(self):
        assert X.same({"b": [1, (2, 3)], "a": 1.5}, {"a": 1.5, "b": (1, [2, 3])}) and X.same(-0.0, -0.0) and X.same(10**30, 10**30)
    @pytest.mark.parametrize("bad", [bytearray(b"x"), b"x", float("nan"), float("inf"), {1: "a"}, {"a": {2, 3}}, object(), [bytearray()], (lambda: 1)])
    def test_unsupported_values_are_refused(self, bad):
        assert refused(X.snapshot, bad) == "CONTENT_VALUE_UNSUPPORTED"
    def test_a_str_or_int_subclass_with_a_forged_eq_is_refused(self):
        class S(str):
            def __eq__(s, o): return True
            __hash__ = str.__hash__
        class I_(int): pass
        assert refused(X.snapshot, S("a")) == "CONTENT_VALUE_UNSUPPORTED" and refused(X.snapshot, {"k": I_(1)}) == "CONTENT_VALUE_UNSUPPORTED"
    def test_a_cycle_and_extreme_depth_are_refused_not_recursed(self):
        a = []; a.append(a); assert refused(X.snapshot, a) == "CONTENT_VALUE_UNSUPPORTED"
        d = 1
        for _ in range(200): d = [d]
        assert refused(X.snapshot, d) == "CONTENT_VALUE_UNSUPPORTED"
    def test_the_snapshot_is_independent_of_the_callers_object(self):
        src = {"a": [1, {"b": 2}]}; s = X.snapshot(src); src["a"][1]["b"] = 3; src["a"].append(9); assert s == {"a": [1, {"b": 2}]}
    def test_the_h2_key_list_is_exactly_the_checked_and_pinned_keys(self):
        assert tuple(G.H2_PINNED_KEYS) == V.H2_REQUIRED + ("APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF")

# ---------------------------------------------------------------- Gateway replay / readback, both lanes
def _w(c, vint="ORIGINAL_AS_OBSERVED", **h1):
    w = W(c, vint=vint)
    for k, v in h1.items(): w.h1[k] = v
    return w
def _snap(w, g=None):
    g = g or w.g; return (g.final_store.pin_of(w.w), g.final_store.outcome_for(w.w), g.final_store.admission_of(w.w), g.final_store.evaluations)
ALIASES = [(1, True), (1, 1.0), (True, 1), (True, 1.0), (1.0, 1), (0, False), (0.0, -0.0), (-0.0, 0.0), (0, 0.0)]
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("field", ["CREATED_TS", "ZZ_EXTRA"])
@pytest.mark.parametrize("orig,alias", ALIASES)
def test_a_changed_H1_scalar_alias_is_refused_warm_after_restart_by_readback_and_replay_and_changes_nothing(c, field, orig, alias):
    w = _w(c, **{field: orig}); w.at(F - 1); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"
    b = w.at(T).call(); assert type(b) is G.Binding
    before = _snap(w); assert type(w.g.final_store.pin_of(w.w)[-1]["H1"][field]) is type(orig) and repr(w.g.final_store.pin_of(w.w)[-1]["H1"][field]) == repr(orig)      # the pin kept the ORIGINAL exact value
    w.h1[field] = alias
    assert cc(w.call) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and w.g.context_readback(w.rid, w.w, w.h1, w.h2) == ("CONTEXT_NOT_THE_RESOLVED_ONES",)
    g2 = w.restart(); r_before = _snap(w, g2)
    assert cc(w.call, g2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and g2.context_readback(w.rid, w.w, w.h1, w.h2) == ("CONTEXT_NOT_THE_RESOLVED_ONES",)
    assert _snap(w, g2) == r_before and _snap(w) == before                                                      # no pin, outcome, admission or evaluation changed
    w.h1[field] = orig                                                                                         # genuine identical retry: warm and restarted
    assert w.call() == b and w.call(g2) == b and g2.context_readback(w.rid, w.w, w.h1, w.h2) == ()
    assert repr(g2.final_store.pin_of(w.w)[-1]["H1"][field]) == repr(orig)                                       # restart preserved the exact type
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("orig,alias", [(1, True), (1, 1.0), (0.0, -0.0), ((1, 2), [True, 2])])
def test_nested_and_signed_H1_values_are_compared_exactly(c, orig, alias):
    w = _w(c, ZZ_NESTED={"a": [{"b": orig}]}); w.at(F - 1); cc(w.call); b = w.at(T).call()
    w.h1["ZZ_NESTED"] = {"a": [{"b": alias}]}
    assert cc(w.call) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and w.restart().context_readback(w.rid, w.w, w.h1, w.h2) == ("CONTEXT_NOT_THE_RESOLVED_ONES",)
    w.h1["ZZ_NESTED"] = {"a": [{"b": orig}]}; assert w.call() == b
@pytest.mark.parametrize("c", CONS)
def test_a_list_and_a_tuple_of_the_same_content_stay_the_same_valid_normalisation(c):
    w = _w(c, ZZ_NESTED=[1, [2]]); w.at(F - 1); cc(w.call); b = w.at(T).call(); w.h1["ZZ_NESTED"] = (1, (2,)); assert w.call() == b and w.g.context_readback(w.rid, w.w, w.h1, w.h2) == ()
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("alias", [True, 1.0])
def test_a_changed_H2_REQUESTED_WINDOW_START_alias_is_refused_at_readback_and_replay_and_exact_replay_works(c, alias):
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); assert w.h2["REQUESTED_WINDOW_START"] == 1 and type(w.h2["REQUESTED_WINDOW_START"]) is int
    w.at(F - 1); cc(w.call); b = w.at(T).call(); before = _snap(w)
    good = dict(w.h2); w.h2 = dict(good, REQUESTED_WINDOW_START=alias)
    assert cc(w.call) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and w.g.context_readback(w.rid, w.w, w.h1, w.h2) == ("CONTEXT_NOT_THE_RESOLVED_ONES",) and _snap(w) == before
    g2 = w.restart(); assert cc(w.call, g2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"
    w.h2 = good; assert w.call() == b and w.call(g2) == b
@pytest.mark.parametrize("c", CONS)
def test_the_default_REVISED_non_delivery_route_also_refuses_a_changed_H1_alias(c):
    w = _w(c, vint="REVISED", CREATED_TS=1); w.at(F - 1); cc(w.call); first = w.at(T).call(); before = _snap(w)
    w.h1["CREATED_TS"] = True
    assert cc(w.call) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and _snap(w) == before
    w.h1["CREATED_TS"] = 1; assert w.call() == first
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("bad", [bytearray(b"p"), float("nan"), b"p", {1: "x"}])
def test_an_unsupported_value_in_H1_or_H2_is_refused_before_any_admission_or_effect(c, bad):
    for rec, k in (("h1", "PURPOSE"), ("h2", "COVERAGE_BASIS"), ("h1", "ZZ_EXTRA")):
        w = W(c, vint="ORIGINAL_AS_OBSERVED"); getattr(w, rec)[k] = bad; w.at(F - 1)
        assert cc(w.call) in ("CONTEXT_H1_CONTENT_NOT_PINNABLE", "CONTEXT_H2_CONTENT_NOT_PINNABLE", "H1_FIELD_MISSING")
        assert w.g.final_store.admission_of(w.w) is None and w.stored() is None and w.g.final_store.pin_of(w.w) is None and w.g.final_store.evaluations == 0
@pytest.mark.parametrize("c", CONS)
def test_a_caller_mutating_its_H1_after_the_call_changes_neither_the_pin_nor_a_later_replay(c):
    w = _w(c, ZZ_NESTED=[1, {"x": 2}]); w.at(F - 1); cc(w.call); b = w.at(T).call(); pin = copy.deepcopy(w.g.final_store.pin_of(w.w))
    w.h1["ZZ_NESTED"][1]["x"] = 99; w.h1["ZZ_NESTED"].append(5)
    assert w.g.final_store.pin_of(w.w) == pin and cc(w.call) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"
    w.h1["ZZ_NESTED"] = [1, {"x": 2}]; assert w.call() == b
@pytest.mark.parametrize("c", CONS)
def test_concurrent_first_decision_of_two_aliases_has_exactly_one_winner_and_the_pin_keeps_the_winners_exact_type(c):
    from .test_boundaries import _entry, I
    for _ in range(5):
        w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.h1["ZZ_EXTRA"] = 1; w.at(F - 1); cc(w.call); w.at(T); res = []; gate = threading.Barrier(2)
        def go(h):
            gate.wait()
            try: res.append(("ok", w.g.resolve_window(w.rid, w.w, _entry(), I, I, 3, F, w.health, data_vintage_mode=w.vint, consumer_h1=h, context_h2=w.h2)))
            except Refusal as e: res.append(("refused", e.code))
        ts = [threading.Thread(target=go, args=(h,)) for h in (dict(w.h1), dict(w.h1, ZZ_EXTRA=True))]; [t.start() for t in ts]; [t.join() for t in ts]
        won = repr(w.g.final_store.pin_of(w.w)[-1]["H1"]["ZZ_EXTRA"]); stored = w.stored()
        assert won in ("1", "True") and type(stored) is G.Binding and sorted(k if k == "ok" else v for k, v in res) == ["RESOLUTION_IDENTITY_PARAMETERS_DIFFER", "ok"]      # exactly one winner, the other alias refused (whichever thread won), one stored decision
        assert [v for k, v in res if k == "ok"] == [stored]
        assert refused(w.g.resolve_window, w.rid, w.w, _entry(), I, I, 3, F, w.health, data_vintage_mode=w.vint, consumer_h1=dict(w.h1, ZZ_EXTRA=(True if won == "1" else 1)), context_h2=w.h2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"
class _Store:
    def __init__(s, exc): s.exc = exc; s.calls = 0
    def set_pin(s, *a, **k): s.calls += 1; raise s.exc
def test_a_pin_conflict_at_the_first_arrival_write_is_surfaced_and_a_technical_failure_still_leaves_the_arrival_pending():
    g = _gw(); i = FI("FW", "M1", "XAUUSD", "WP")
    g.final_store = _Store(Refusal("x", code="RESOLUTION_IDENTITY_PARAMETERS_DIFFER")); assert refused(g._pin_first_arrival, i, ["a"], {}) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"      # another concurrent first writer won: THIS call refuses, it does not answer 'pending'
    for e in (OSError("down"), Refusal("x", code="SOME_TECHNICAL_REFUSAL")): g.final_store = _Store(e); assert g._pin_first_arrival(i, ["a"], {}) is None and g.final_store.calls == 1      # unchanged: a technical write failure leaves it pending for the next attempt

# ---------------------------------------------------------------- TypedH1, the registry bytes and the FW desk
def _base(): return CC.fwh1()
class TestTypedH1:
    def test_equality_hash_and_registry_payload_agree_and_distinguish_aliases(self):
        a = TypedH1(dict(_base(), ZZ=1)); b = TypedH1(dict(_base(), ZZ=True)); c = TypedH1(dict(_base(), ZZ=1.0)); a2 = TypedH1(dict(_base(), ZZ=1))
        assert a == a2 and hash(a) == hash(a2) and FBR.payload(a) == FBR.payload(a2)
        for o in (b, c): assert a != o and FBR.payload(a) != FBR.payload(o)
        assert TypedH1(dict(_base(), ZZ=0.0)) != TypedH1(dict(_base(), ZZ=-0.0))
    @pytest.mark.parametrize("bad", [bytearray(b"x"), float("nan"), b"x"])
    def test_unsupported_values_refuse_at_construction(self, bad):
        assert refused(TypedH1, dict(_base(), PURPOSE=bad)) in ("H1_RECORD_VALUE_UNSUPPORTED", "H1_FIELD_MISSING") and refused(TypedH1, dict(_base(), ZZ=bad)) == "H1_RECORD_VALUE_UNSUPPORTED"
    def test_a_bytearray_cannot_stay_caller_mutable_inside_a_record(self):
        ba = bytearray(b"x"); assert refused(TypedH1, dict(_base(), PURPOSE=ba)) is not None
    def test_the_source_dict_and_a_nested_list_are_snapshotted_once(self):
        src = dict(_base(), ZZ=[1, {"k": 2}]); t = TypedH1(src); src["ZZ"][1]["k"] = 3; src["ZZ"].append(1); assert t.thaw()["ZZ"] == [1, {"k": 2}] and t == TypedH1(dict(_base(), ZZ=[1, {"k": 2}]))
    def test_a_dict_subclass_is_still_refused_by_name(self):
        class D(dict): pass
        assert refused(TypedH1, D(_base())) == "H1_RECORD_VALUE_UNSUPPORTED" or refused(TypedH1, D(_base())) == "H1_FIELDS_NOT_EXACT_DICT"

def rig():
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h1["ZZ"] = 1; h2 = r.bind(s, h1)["h2"]; obj = InMemoryObjectStore(); reg = InMemoryObjectStore()
    return r, s, h1, h2, obj, reg
def win(g, w, h1, h2, rid="rq1"):
    from .test_boundaries import _entry, _health, I
    return g.resolve_window(rid, w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2)
@pytest.mark.parametrize("registry_on", [False, True])
@pytest.mark.parametrize("alias", [True, 1.0])
def test_the_FW_desk_refuses_a_changed_H1_alias_with_the_registry_on_or_off_and_writes_nothing_new(registry_on, alias):
    r, s, h1, h2, obj, reg = rig(); g = _gw(); g.final_store = DS(obj)
    if registry_on: g.binding_registry = FBR(reg)
    w = FI("FW", "M1", "XAUUSD", "W1"); o = win(g, w, h1, h2); d = OD.OutcomeSeriesDesk(g); rec = d.register_h1(TypedH1(h1), identity=w)
    alt = TypedH1(dict(h1, ZZ=alias)); stored_before = None if not registry_on else reg.get(binding_key("B1"))
    assert refused(d.register_h1, alt, identity=w) == "CONSUMER_BINDING_H1_CONTENT_IMMUTABLE"
    assert refused(OD.OutcomeSeriesDesk(g).register_h1, alt, identity=w) == "CONSUMER_BINDING_H1_NOT_THE_RESOLVED_ONE"            # a desk that never saw the genuine one still reads the exact pin
    assert refused(win, g, w, dict(h1, ZZ=alias), h2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and g.context_readback("rq1", w, dict(h1, ZZ=alias), h2) == ("CONTEXT_NOT_THE_RESOLVED_ONES",)
    assert refused(d.request, "rq1", pkg(), ctx(), identity=w, consumer_h1=dict(h1, ZZ=alias), context_h2=h2) == "CONTEXT_NOT_THE_RESOLVED_ONES"
    if registry_on: assert reg.get(binding_key("B1")) == stored_before
    assert d.register_h1(TypedH1(h1), identity=w) == rec and d.request("rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2).delivered is False
    g2 = _gw(); g2.final_store = DS(obj); g2.final_store.recover()
    if registry_on: g2.binding_registry = FBR(reg)
    assert win(g2, w, h1, h2) == o and refused(win, g2, w, dict(h1, ZZ=alias), h2) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER" and refused(OD.OutcomeSeriesDesk(g2).register_h1, alt, identity=w) == "CONSUMER_BINDING_H1_NOT_THE_RESOLVED_ONE"
def test_the_registry_refuses_an_unsupported_value_and_its_bytes_for_supported_values_are_unchanged():
    t = TypedH1(_base()); cbid, raw = FBR.payload(t); import json
    assert raw == json.dumps(t.thaw(), sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    assert refused(FBR.payload, {"CONSUMER_BINDING_ID": "B", "X": bytearray(b"a")}) == "BINDING_REGISTRY_H1_NOT_SERIALISABLE" and refused(FBR.payload, {"CONSUMER_BINDING_ID": "B", "X": float("nan")}) == "BINDING_REGISTRY_H1_NOT_SERIALISABLE"
def test_the_durable_store_set_pin_compares_exactly_not_by_python_equality():
    ds = DS(InMemoryObjectStore()); i = FI("FW", "M1", "XAUUSD", "WD"); ds.set_pin(i, ["x", 1, {"k": 0.0}], {"observed_at": None, "watermark": None})
    for alias in (["x", True, {"k": 0.0}], ["x", 1.0, {"k": 0.0}], ["x", 1, {"k": -0.0}]): assert refused(ds.set_pin, i, alias, {"observed_at": None, "watermark": None}) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"
    ds.set_pin(i, ["x", 1, {"k": 0.0}], {"observed_at": None, "watermark": None})                                # identical: idempotent

@pytest.mark.parametrize("alias_val", [True, 1.0])
def test_a_genuine_request_alias_with_the_exact_original_H1_replays_and_an_alias_of_the_content_is_refused_without_effects(alias_val):
    from .test_boundaries import _entry, _health, I
    r, s, h1, h2, obj, reg = rig(); g = _gw(); g.final_store = DS(obj); g.binding_registry = FBR(reg); w = FI("FW", "M1", "XAUUSD", "W1"); o = win(g, w, h1, h2)
    w2 = FI("FW", "M1", "XAUUSD", "W1"); call = lambda h: g.resolve_window("rq2", w2, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h, context_h2=h2, alias_of_request_id="rq1")
    before = (g.final_store.pin_of(w), g.final_store.evaluations, dict(reg._d) if hasattr(reg, "_d") else None)
    assert refused(call, dict(h1, ZZ=alias_val)) in ("RESOLUTION_IDENTITY_PARAMETERS_DIFFER", "CONTEXT_H1_REQUEST_ID_DIFFERS") and (g.final_store.pin_of(w), g.final_store.evaluations, dict(reg._d) if hasattr(reg, "_d") else None) == before
    assert call(h1) == o and g.final_store.evaluations == 1                                                  # the genuine identical alias replays the stored outcome

@pytest.mark.parametrize("c", CONS)
def test_a_cutoff_alias_is_refused_between_H1_H2_and_the_fence(c):
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); assert type(w.h2["AVAILABLE_ASOF"]) is int and w.h1["ELIGIBILITY_AS_OF_T"] == w.h2["AVAILABLE_ASOF"]
    assert refused(V.check_h1_h2_agree, w.h1, w.h2) is None
    for k, alias in (("AVAILABLE_ASOF", float(w.h2["AVAILABLE_ASOF"])), ("CONSUMER_BINDING_ID", True), ("COVERAGE_BASIS", None)):
        bad = dict(w.h2, **{k: alias}); assert refused(V.check_h1_h2_agree, w.h1, bad) in ("H2_CUTOFF_DIFFERS_FROM_H1_ELIGIBILITY_AS_OF_T", "H2_BINDING_ID_DIFFERS_FROM_H1", "H2_FIELD_MISSING", "H2_DISAGREES_WITH_H1_CONTEXT")
    h1f = dict(w.h1, ELIGIBILITY_AS_OF_T=float(w.h1["ELIGIBILITY_AS_OF_T"])); h2f = dict(w.h2, AVAILABLE_ASOF=float(w.h2["AVAILABLE_ASOF"]))
    assert refused(V.check_h1_h2_agree, h1f, w.h2) == "H2_CUTOFF_DIFFERS_FROM_H1_ELIGIBILITY_AS_OF_T"            # an alias that Python calls equal is not the same cutoff
    w.at(F - 1)
    assert refused(w.g.resolve_window, w.rid, w.w, __import__("tests.trk_stage_a.test_boundaries", fromlist=["x"])._entry(), *[__import__("tests.trk_stage_a.test_boundaries", fromlist=["x"]).I] * 2, 3, F, w.health, data_vintage_mode=w.vint, consumer_h1=h1f, context_h2=h2f) == "CONTEXT_CUTOFF_DIFFERS_FROM_RESOLUTION_FENCE"
    assert w.g.final_store.admission_of(w.w) is None and w.g.final_store.pin_of(w.w) is None
class _Flip:
    """a record whose `thaw` answers a DIFFERENT dict on every call: any code that reads the supplied H1 more than once would act on two contents."""
    def __init__(s, a, b): s.n, s.a, s.b = 0, a, b
    def thaw(s): s.n += 1; return dict(s.a if s.n == 1 else s.b)
@pytest.mark.parametrize("c", CONS)
def test_the_supplied_H1_is_read_once_the_policy_check_and_the_pin_see_the_same_content(c):
    from .test_boundaries import _entry, I
    w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.at(F - 1); seen = []; real = w.g._check_h1_policy
    w.g._check_h1_policy = lambda rid, h1, flag: (seen.append(copy.deepcopy(h1)), real(rid, h1, flag))[1]
    flip = _Flip(dict(w.h1, ZZ_EXTRA=1), dict(w.h1, ZZ_EXTRA=2))
    w.at(T); b = refused(w.g.resolve_window, w.rid, w.w, _entry(), I, I, 3, F, w.health, data_vintage_mode=w.vint, consumer_h1=flip, context_h2=w.h2)
    assert flip.n == 1 and (b is None or b)                                                                         # read ONCE
    assert seen and all(h["ZZ_EXTRA"] == 1 for h in seen) and w.g.final_store.pin_of(w.w)[-1]["H1"]["ZZ_EXTRA"] == 1
def test_TypedH1_hash_separates_aliases_in_sets_and_dicts():
    a, b, c = (TypedH1(dict(_base(), ZZ=v)) for v in (1, True, 1.0)); assert hash(a) != hash(b) and len({a, b, c}) == 3 and len({a, TypedH1(dict(_base(), ZZ=1))}) == 1
def test_the_registry_refuses_non_str_keys_and_subclasses_instead_of_stringifying_them():
    class I_(int): pass
    for bad in ({"CONSUMER_BINDING_ID": "B", 1: "x"}, {"CONSUMER_BINDING_ID": "B", "X": I_(1)}): assert refused(FBR.payload, bad) == "BINDING_REGISTRY_H1_NOT_SERIALISABLE"
def test_the_in_memory_final_store_also_compares_pins_exactly():
    st = V.FinalResolutionStore(); i = FI("FW", "M1", "XAUUSD", "WM"); st.set_pin(i, ["x", 1, {"k": 0.0}])
    for alias in (["x", True, {"k": 0.0}], ["x", 1.0, {"k": 0.0}], ["x", 1, {"k": -0.0}]): assert refused(st.set_pin, i, alias) == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"
    st.set_pin(i, ["x", 1, {"k": 0.0}]); assert st.pin_of(i) == ["x", 1, {"k": 0.0}]
