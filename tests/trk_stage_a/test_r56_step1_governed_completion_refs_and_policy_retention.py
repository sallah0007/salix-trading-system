"""Step 1 correction (Manager review of Batch 94): (1) AUTHORITATIVE completion is made by the Gateway from a registry READBACK of the exact references the recovered decision holds, with no public input able to confer verified status; (2) governed issuance enforces the CURRENT temporal reference on every new decision (legacy route labelled);
(3) the exact resolver-policy reference is retained on delivered Binding and AbsenceApplied too, replays unchanged, and only the governed clock can supply a new compact record's creation time.
EVERY registry entry, policy reference, time port, H1/H2 and store here is a SYNTHETIC FIXTURE: none is an admitted instance, qualified clock/provider, atomic primitive, binary reference type, grant or appointment; passing opens no gate."""
import dataclasses, json, pytest
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D, resolver_policy as RP
from stage_a.fw import receiver as FWR
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import chain_status as C
from stage_a.tracker.status_projection import StatusProjection
from tests.trk_stage_a import test_boundaries as B, test_r55_gateway_context_delivery as GD
from tests.trk_stage_a.test_boundaries import _gw, _entry, _health, I, R
from tests.trk_stage_a.test_r12_status_projection import jr, commit, decode
from tests.trk_stage_a.test_r11_both import lane
from tests.trk_stage_a.test_r56_step1_adopted_policy_and_creation_time import Reg, ent, Tick, POL, IDF

def reg_ok(**kw): return Reg(ent(), **kw)

def fresh(raw, reg, tick=None, wired=True):
    """A restarted Gateway over the same durable store (empty memory), with its own registry port."""
    j = jr(); commit(j, 1, C.CURRENT); p = StatusProjection(j, decode); p.refresh()
    g = G.SimulatedGateway(B.T, p, watermark=777, allow_shape_only_health=True); g.publish(B._row())
    g.final_store = D.DurableFinalResolutionStore(raw, time_port=tick)
    if wired: g.set_policy_authority(reg, POL)
    return g

def held(consumer, reg, tick, raw=None, ok=None, policy_id="tracker.gateway.resolver", breg=None, hs=None):
    """(BATCH 100) default failure is a NON-Health one (vintage mismatch): a Health-informed decision made on a shape-only snapshot cannot complete authoritatively, so the registry-readback tests use a decision Health did not inform; pass ok=False for the Health-informed case.
    FULLY HELD fixture: committed status projection (log position/ref), supplied observed time + vintage, consumer H1/H2 (target), committed identity. Returns (gateway, raw, identity, stored compact refusal)."""
    raw = raw or InMemoryObjectStore(); g = fresh(raw, reg, tick); g.binding_registry = breg
    if hs is not None and hs[1] is not None: g.allow_shape_only_health = False; g.health_source = hs[1]      # (snapshot, None) = a plain snapshot on the shape-only harness      # (snapshot, source): a journal-confirmed Health reading instead of the shape-only harness
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = lane(consumer, ml=(consumer == "ML"), RESOLVER_POLICY_ID=policy_id, **GD.CTX); h2 = r.bind(s, h1)["h2"]
    w = V.FinalResolutionIdentity(consumer, h1.get("MANIFEST_OR_DATASET_BINDING_ID"), "XAUUSD", "W1")
    nd = g.resolve_window(h1["REQUEST_ID"], w, _entry(), I, I, 3, 20, (hs[0] if hs is not None else _health(ok=True if ok is None else ok)), observed_at=21, data_vintage_mode="ORIGINAL_AS_OBSERVED" if (ok is not None or hs is not None) else "REVISED", consumer_h1=h1, context_h2=h2)
    return g, raw, w, nd

def code(f, *a, **k):
    with pytest.raises(Refusal) as e: f(*a, **k)
    return e.value.code

CONSUMERS = ("FW", "ML")

# ======================= ITEM 1: authoritative completion through the owning method =======================
@pytest.mark.parametrize("c", CONSUMERS)
def test_authoritative_completion_reads_back_the_registry_for_the_held_references_fresh_and_after_durable_recovery(c):
    reg = reg_ok(); g, raw, w, nd = held(c, reg, Tick()); n = reg.calls
    a = g.complete_non_delivery_authoritative(nd.request_id, c)
    assert reg.calls > n                                                                                   # the verification IS a registry read, not a caller value
    assert a.authoritative is True and a.unbound_inputs == () and a.created_ts == nd.created_ts == 1001 and a.resolver_policy_ref == POL
    assert (a.resolver_policy_id, a.temporal_contract_id, a.causal_policy_id) == ("tracker.gateway.resolver", "temporal-contract-fixture", "causal-policy-fixture")      # ID strings come from the entries
    assert dict(a.verification) == {"RESOLVER_POLICY": RP.CURRENT, "TEMPORAL_CONTRACT": RP.CURRENT, "CAUSAL_POLICY": RP.CURRENT} and a.issuer == "TRACKER_CONSUMER_GATEWAY"
    g2 = fresh(raw, reg_ok()); g2.final_store.recover()                                                      # restart: empty memory, recovered from the store
    assert g2.complete_non_delivery_authoritative(nd.request_id, c) == a and g2.final_store.evaluations == 0

@pytest.mark.parametrize("c", CONSUMERS)
def test_the_same_decision_through_the_ordinary_route_stays_a_labelled_synthetic_projection(c):
    g, raw, w, nd = held(c, reg_ok(), Tick())
    syn = g.complete_non_delivery(nd.request_id, c, causal_policy_id="FIXTURE-C", resolver_policy_id="FIXTURE-P", temporal_contract_id="FIXTURE-T")
    assert syn.authoritative is False and syn.verification == () and {"causal_policy_id", "resolver_policy_id", "temporal_contract_id"} <= set(syn.unbound_inputs)

@pytest.mark.parametrize("c", CONSUMERS)
@pytest.mark.parametrize("make,expect", [
    (lambda: Reg(ent(), tc=False), "GOVERNED_REF_NOT_FOUND"),                                                           # temporal entry missing
    (lambda: Reg(ent(), ca=False), "GOVERNED_REF_NOT_FOUND"),                                                           # causal entry missing
    (lambda: Reg(ent(), RP.GovernedEntry(R("tc"), "x", RP.REVOKED), tc=False), "GOVERNED_REF_REVOKED"),
    (lambda: Reg(ent(RP.REVOKED)), "GOVERNED_REF_REVOKED"),
    (lambda: Reg(ent(), RP.GovernedEntry(Ref("R", b"tc", b"v", b"\x01" * 32), "x", RP.CURRENT), tc=False), "GOVERNED_REF_INCONSISTENT"),    # contradictory: same key, different hash
    (lambda: Reg(ent(), RP.GovernedEntry(R("tc"), "a", RP.CURRENT), RP.GovernedEntry(R("tc"), "b", RP.CURRENT), tc=False), "GOVERNED_REF_AMBIGUOUS"),
    (lambda: Reg(ent(), boom=True), "GOVERNED_REF_UNVERIFIABLE"),                                                        # unavailable
])
def test_unverified_references_refuse_authoritative_completion_after_recovery_and_never_touch_the_stored_decision(c, make, expect):
    g, raw, w, nd = held(c, reg_ok(), Tick()); before = {k: v for k, v in raw._d.items()}
    g2 = fresh(raw, make()); g2.final_store.recover()
    assert code(g2.complete_non_delivery_authoritative, nd.request_id, c) == expect
    assert raw._d == before                                                                                               # stored decision bytes untouched
    assert g2.complete_non_delivery(nd.request_id, c, **dict(causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t")).authoritative is False      # the synthetic route is unaffected

@pytest.mark.parametrize("c", CONSUMERS)
def test_a_superseded_recorded_version_verifies_as_historical_and_no_registry_means_no_authority(c):
    g, raw, w, nd = held(c, reg_ok(), Tick())
    g2 = fresh(raw, Reg(ent(RP.SUPERSEDED), RP.GovernedEntry(R("tc"), "tcid", RP.SUPERSEDED), tc=False)); g2.final_store.recover()
    a = g2.complete_non_delivery_authoritative(nd.request_id, c)
    assert a.authoritative and dict(a.verification)["RESOLVER_POLICY"] == RP.HISTORICAL_SUPERSEDED and dict(a.verification)["TEMPORAL_CONTRACT"] == RP.HISTORICAL_SUPERSEDED
    g3 = fresh(raw, None, wired=False); g3.final_store.recover()
    assert code(g3.complete_non_delivery_authoritative, nd.request_id, c) == "GOVERNED_REF_PORT_NOT_SUPPLIED_HELD"

def test_no_public_completion_input_can_confer_verified_status():
    g, raw, w, nd = held("FW", reg_ok(), Tick())
    for kw in (dict(authoritative=True), dict(admitted=object()), dict(authoritative=True, admitted=None)):
        assert code(g.complete_non_delivery, nd.request_id, "FW", **kw) == "VERIFIED_STATUS_IS_NOT_A_PUBLIC_COMPLETION_INPUT"
        assert code(g.complete_non_delivery_authoritative, nd.request_id, "FW", **kw) == "VERIFIED_STATUS_IS_NOT_A_PUBLIC_COMPLETION_INPUT"
    assert code(RP.AdmittedIds, "tracker.gateway.resolver", POL, "c", R("pol"), "t", R("tc"), (("X", "CURRENT"),)) == "ADMITTED_IDS_NOT_FROM_REGISTRY_READBACK"
    assert code(RP.AdmittedIds, "tracker.gateway.resolver", POL, "c", R("pol"), "t", R("tc"), (("X", "CURRENT"),), _mint=object()) == "ADMITTED_IDS_NOT_FROM_REGISTRY_READBACK"
    forged = object.__new__(RP.AdmittedIds)                                                                               # bypassing the constructor still cannot satisfy the exact-reference check below
    for k, v in dict(resolver_policy_id="p", resolver_policy_ref=POL, causal_policy_id="c", causal_policy_ref=R("pol"), temporal_contract_id="t", temporal_contract_ref=R("tc"), verification=(("X", "CURRENT"),), _mint=None).items(): object.__setattr__(forged, k, v)
    assert code(V.to_v038, nd, stored_identity=w, admitted=forged, authoritative=True) == "TO_V038_ADMITTED_NOT_EXACT"
    real = RP.readback_completion_refs(reg_ok(), nd); assert RP.was_read_back(real) and code(V.to_v038, nd, stored_identity=w, admitted=dataclasses.replace(real), authoritative=True) in ("ADMITTED_IDS_NOT_FROM_REGISTRY_READBACK", "TO_V038_ADMITTED_NOT_EXACT")
    assert code(g.complete_non_delivery_authoritative, nd.request_id, "FW", resolver_policy_id="OTHER") == "TO_V038_EVIDENCE_CONFLICT"      # a contradicting caller value conflicts with the READ-BACK one
    assert g.complete_non_delivery_authoritative(nd.request_id, "FW", resolver_policy_id="tracker.gateway.resolver").unbound_inputs == ()   # an equal value is not an extra authority
    assert code(g.complete_non_delivery_authoritative, nd.request_id, None) == "AUTHORITATIVE_COMPLETION_REQUIRES_A_CONSUMER"

def test_a_completion_is_refused_unless_every_value_is_held_so_authority_is_never_lent_to_caller_values():
    reg = reg_ok(); g = fresh(InMemoryObjectStore(), reg, Tick())
    nd = g.resolve_window("w1", IDF, _entry(), I, I, 3, 10, _health(ok=False))      # no H1 target / vintage / observed time / log position held
    assert code(g.complete_non_delivery_authoritative, "w1", "FW") in ("TO_V038_HELD_INPUT_NOT_SUPPLIED",)
    assert code(g.complete_non_delivery_authoritative, "w1", "FW", target_consumer="FW", wm=V.VisibilityWatermark(1, 12), key=V.ExpectedDependencyKey("f1", "STEP_INDEX", 3, "ORIGINAL_AS_OBSERVED")) == "AUTHORITATIVE_COMPLETION_HAS_UNBOUND_INPUTS"

def test_a_compact_refusal_with_no_admitted_clock_or_on_the_legacy_route_never_completes_authoritatively():
    g, raw, w, nd = held("FW", reg_ok(), None); assert nd.created_ts is None
    assert code(g.complete_non_delivery_authoritative, nd.request_id, "FW") == "AUTHORITATIVE_COMPLETION_NOT_ADMITTED"
    g2 = fresh(raw, reg_ok(), Tick(9000)); g2.final_store.recover(); assert code(g2.complete_non_delivery_authoritative, nd.request_id, "FW") == "AUTHORITATIVE_COMPLETION_NOT_ADMITTED" and g2.final_store.outcome_for(w).created_ts is None
    legacy = fresh(InMemoryObjectStore(), None, Tick(), wired=False); assert legacy.issuance_class == "LEGACY_UNGOVERNED_SYNTHETIC"
    ndl = legacy.resolve_window("w1", IDF, _entry(), I, I, 3, 10, _health(ok=False)); assert ndl.resolver_policy_ref is None
    assert code(legacy.complete_non_delivery_authoritative, "w1", "FW") == "AUTHORITATIVE_COMPLETION_NOT_ADMITTED"      # no recorded policy: not authority, whatever the registry

# ======================= ITEM 2: governed issuance enforces the CURRENT temporal reference =======================
def tmp(ref): return dataclasses.replace(_entry(), temporal_ref=ref)
BAD_TEMPORAL = [
    ("unknown", lambda: Reg(ent(), tc=False), None, "GOVERNED_REF_NOT_FOUND"),
    ("ambiguous", lambda: Reg(ent(), RP.GovernedEntry(R("tc"), "a", RP.CURRENT), RP.GovernedEntry(R("tc"), "b", RP.CURRENT), tc=False), None, "GOVERNED_REF_AMBIGUOUS"),
    ("inconsistent", lambda: Reg(ent(), RP.GovernedEntry(Ref("R", b"tc", b"v", b"\x01" * 32), "x", RP.CURRENT), tc=False), None, "GOVERNED_REF_INCONSISTENT"),
    ("unversioned", lambda: reg_ok(), Ref("R", b"tc", b"", None), "GOVERNED_REF_UNVERSIONED"),
    ("unverifiable", lambda: Reg(ent(), boom=True), None, "GOVERNED_REF_UNVERIFIABLE"),
    ("superseded", lambda: Reg(ent(), RP.GovernedEntry(R("tc"), "x", RP.SUPERSEDED), tc=False), None, "GOVERNED_REF_STALE"),
    ("revoked", lambda: Reg(ent(), RP.GovernedEntry(R("tc"), "x", RP.REVOKED), tc=False), None, "GOVERNED_REF_REVOKED"),
    ("not-a-reference", lambda: reg_ok(), "NONE", "GOVERNED_REF_MALFORMED"),
]
@pytest.mark.parametrize("name,make,ref,expect", BAD_TEMPORAL)
@pytest.mark.parametrize("route", ["window", "ordinary"])
def test_an_unverified_temporal_reference_cannot_authorize_a_new_decision_or_publish_a_binding(name, make, ref, expect, route):
    raw = InMemoryObjectStore(); g = fresh(raw, make(), Tick())
    entry = tmp(None if ref == "NONE" else ref if ref is not None else R("tc"))
    for ok in (True, False):                                                                                   # a would-be Binding AND a would-be compact refusal: both refused, neither stored
        run = (lambda: g.resolve_window("w1", IDF, entry, I, I, 3, 10, _health(ok=ok))) if route == "window" else (lambda: g.resolve("r1", entry, I, I, 3, 10, _health(ok=ok), consumer_id="FW"))
        assert code(run) == expect
    assert raw._d == {} and g.outcome("w1", "FW") is None and g.outcome("r1", "FW") is None and g.outcome("r1") is None

def test_control_with_every_reference_current_the_same_calls_decide_and_a_retry_needs_no_registry():
    reg = reg_ok(); g = fresh(InMemoryObjectStore(), reg, Tick())
    b = g.resolve_window("w1", IDF, _entry(), I, I, 3, 10, _health(ok=True)); assert type(b) is G.Binding and b.resolver_policy_ref == POL
    reg.boom = True; n = reg.calls; assert g.resolve_window("w2", IDF, _entry(), I, I, 3, 10, _health(ok=True)) == b and reg.calls == n

def test_legacy_ungoverned_route_is_labelled_and_never_authoritative_while_governed_issuance_is_not_optional_once_wired():
    legacy = fresh(InMemoryObjectStore(), None, wired=False); assert legacy.issuance_class == "LEGACY_UNGOVERNED_SYNTHETIC"
    assert legacy.resolve_window("w1", IDF, tmp(R("anything")), I, I, 3, 10, _health(ok=True)).resolver_policy_ref is None                       # supported synthetic route: no reference stored
    gov = fresh(InMemoryObjectStore(), Reg(ent(), tc=False), wired=True); assert gov.issuance_class == "GOVERNED"
    assert code(gov.resolve_window, "w1", IDF, _entry(), I, I, 3, 10, _health(ok=True)) == "GOVERNED_REF_NOT_FOUND"                            # once wired, the legacy shortcut is gone

def test_a_stored_decision_survives_the_temporal_contract_being_superseded_or_the_registry_vanishing_later():
    raw = InMemoryObjectStore(); g = fresh(raw, reg_ok(), Tick()); nd = g.resolve_window("w1", IDF, _entry(), I, I, 3, 10, _health(ok=False))
    g2 = fresh(raw, Reg(ent(RP.REVOKED), boom=True)); g2.final_store.recover()
    assert g2.resolve_window("w9", IDF, _entry(), I, I, 3, 10, _health(ok=False)) == nd and g2.final_store.evaluations == 0

# ======================= ITEM 3: policy identity on every outcome kind =======================
def opt_gw(raw, reg, tick=None):
    g = fresh(raw, reg, tick); g.rows.clear(); return g

def test_delivered_binding_and_absence_retain_the_exact_policy_reference_in_the_durable_record_and_replay_unchanged():
    raw = InMemoryObjectStore(); g = fresh(raw, reg_ok(), Tick()); b = g.resolve_window("wb", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    ia = V.FinalResolutionIdentity("FW", "MAN-1", "EURUSD", "WIN-A"); ga = opt_gw(raw, reg_ok(), Tick()); a = ga.resolve_window("wa", ia, _entry(opt=True), I, I, 3, 10, _health(ok=True))
    assert type(b) is G.Binding and type(a) is G.AbsenceApplied and b.resolver_policy_ref == POL and a.resolver_policy_ref == POL
    for ident, o in ((IDF, b), (ia, a)):
        assert json.loads(raw.get(D._ident_key(ident))[0])["outcome"]["f"]["resolver_policy_ref"]["f"]["target_id"] == {"$b": POL.target_id.hex()}      # the DURABLE source
    g2 = fresh(raw, Reg(boom=True)); g2.final_store.recover(); ga2 = opt_gw(raw, Reg(boom=True)); ga2.final_store.recover()
    assert g2.resolve_window("x1", IDF, _entry(), I, I, 3, 10, _health(ok=True)) == b and ga2.resolve_window("x2", ia, _entry(opt=True), I, I, 3, 10, _health(ok=True)) == a
    assert g2.final_store.evaluations == 0 and ga2.final_store.evaluations == 0

def test_the_policy_reference_does_not_change_the_delivered_hash_or_the_delivered_entry():
    gov = fresh(InMemoryObjectStore(), reg_ok(), Tick()).resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    leg = fresh(InMemoryObjectStore(), None, wired=False).resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    assert gov.delivered_feature_hash == leg.delivered_feature_hash and gov.entry == leg.entry and leg.resolver_policy_ref is None

@pytest.mark.parametrize("kind", ["binding", "absence"])
def test_records_committed_before_this_layout_replay_with_their_original_bytes_and_no_policy(kind):
    raw = InMemoryObjectStore(); gw = fresh(raw, None, Tick(), wired=False)
    if kind == "absence": gw.rows.clear()
    out = gw.resolve_window("w", IDF, _entry(opt=(kind == "absence")), I, I, 3, 10, _health(ok=True))
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0]); d["outcome"]["f"].pop("resolver_policy_ref"); d["outcome"]["f"].pop("request_semantics", None); d["outcome"]["f"].pop("era", None); nb = D._dump(d); raw._d[k] = (nb, raw.get(k)[1])
    reg = reg_ok(); g2 = fresh(raw, reg, Tick()); 
    if kind == "absence": g2.rows.clear()
    g2.final_store.recover(); back = g2.resolve_window("w2", IDF, _entry(opt=(kind == "absence")), I, I, 3, 10, _health(ok=True))
    assert back == out and back.resolver_policy_ref is None and raw.get(k)[0] == nb and reg.calls == 0 and g2.final_store.evaluations == 0       # not rewritten, not backfilled

def test_a_binding_committed_before_request_semantics_replays_with_its_original_bytes_and_none():
    raw = InMemoryObjectStore(); gw = fresh(raw, None, Tick(), wired=False)
    out = gw.resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0]); d["outcome"]["f"].pop("request_semantics"); d["outcome"]["f"].pop("era", None); nb = D._dump(d); raw._d[k] = (nb, raw.get(k)[1])      # the layout between the retained policy reference and the request basis (STEP 1 G4)
    g2 = fresh(raw, reg_ok(), Tick()); g2.final_store.recover(); back = g2.resolve_window("w2", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    assert back == out and back.request_semantics is None and raw.get(k)[0] == nb and g2.final_store.evaluations == 0      # not rewritten, not backfilled, not re-evaluated

def test_a_binding_committed_before_era_replays_with_its_original_bytes_and_no_era():      # Contract V0.38 Backfill/Live Era Disclosure: the layout between the request basis and the era marking
    raw = InMemoryObjectStore(); gw = fresh(raw, None, Tick(), wired=False)
    out = gw.resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0]); d["outcome"]["f"].pop("era"); nb = D._dump(d); raw._d[k] = (nb, raw.get(k)[1])
    g2 = fresh(raw, reg_ok(), Tick()); g2.final_store.recover(); back = g2.resolve_window("w2", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    assert back == out and back.era is None and raw.get(k)[0] == nb and g2.final_store.evaluations == 0      # not rewritten, not backfilled, not re-evaluated

def test_fw_and_ml_receiving_paths_accept_the_governed_outcomes_and_still_refuse_forgeries():
    g = fresh(InMemoryObjectStore(), reg_ok(), Tick()); idw = V.FinalResolutionIdentity("FW", "MAN-1", "EURUSD", "WIN-FW")
    b = g.resolve_window("rfw", idw, _entry(), I, I, 3, 10, _health(ok=True))
    assert FWR.receive_verified(b, _entry(), I, I, B.T, g) is b                                                                 # FW: owned entry + independent hash + the issued stored outcome
    forged = dataclasses.replace(b, resolver_policy_ref=None)
    assert code(FWR.receive_verified, forged, _entry(), I, I, B.T, g) == "BINDING_NOT_FROM_GATEWAY"                          # a different outcome object is not the issued one
    idm = V.FinalResolutionIdentity("ML", "MAN-1", "EURUSD", "WIN-ML"); bm = g.resolve_window("rml", idm, _entry(), I, I, 3, 10, _health(ok=True))
    from stage_a.ml import receiver as MLR
    NONE_ = ("ENUM", "REASON", "NONE"); row = MLR.build_row("r1", R("gen"), [_entry()], [bm], g, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=g.t)
    assert row.included and bm.resolver_policy_ref == POL                                                                       # ML row building accepts the issued governed Binding (hash re-derived independently)
    assert code(MLR.build_row, "r2", R("gen"), [_entry()], [dataclasses.replace(bm, resolver_policy_ref=None)], g, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=g.t) == "BINDING_NOT_FROM_GATEWAY"

# ======================= store boundary: only the governed clock supplies a creation time =======================
@pytest.mark.parametrize("value", [1, 0, 2**62, -5, "x", True])
def test_an_evaluator_supplied_creation_time_is_refused_at_the_store_boundary_with_or_without_a_clock(value):
    for tick in (None, Tick()):
        store = D.DurableFinalResolutionStore(InMemoryObjectStore(), time_port=tick)
        nd = G.NonDeliveryResolution("r", b"f" * 16, "f1", "REQUIRED_DEPENDENCY_ABSENT", 10, created_ts=value)
        assert code(store.resolve, "r", IDF, lambda: nd) == "CREATION_TIME_NOT_FROM_THE_GOVERNED_CLOCK" and store._o._d == {}
    base = V.FinalResolutionStore(time_port=Tick()); assert code(base.resolve, "r", IDF, lambda: nd) == "CREATION_TIME_NOT_FROM_THE_GOVERNED_CLOCK"

def test_a_stored_reading_that_is_not_a_valid_time_is_never_adopted_by_a_losing_attempt():
    raw = InMemoryObjectStore(); a = fresh(raw, reg_ok(), Tick(100)); w = a.resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=False))
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0]); d["outcome"]["f"]["created_ts"] = -7; raw._d[k] = (D._dump(d), raw.get(k)[1])
    b = fresh(raw, reg_ok(), Tick(900))
    with pytest.raises(Exception): b.resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=False))
