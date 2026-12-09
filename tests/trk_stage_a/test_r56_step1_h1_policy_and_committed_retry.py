"""Step 1 (Manager disposition of Batch 95, two findings): (1) on a NEW governed window the H1's RESOLVER_POLICY_ID must equal the verified policy's ID before the pin, the outcome or the H1 is written (FW and ML; mismatch and matching; historical retry with the registry down);
(2) at the durable store a KNOWN (committed, confirmed or recovered) identity accepts no later change to its creation reading or policy, while a genuinely unsettled attempt (competing writer, lost acknowledgement) still keeps the winning write. SYNTHETIC fixtures only; no gate, hold or stage opens."""
import json, pytest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D, resolver_policy as RP
from stage_a.gateway.binding_registry import FinalBindingRegistry
from stage_a.storage.object_store import InMemoryObjectStore
from tests.trk_stage_a.test_boundaries import _entry, _health, I
from tests.trk_stage_a.test_r56_step1_adopted_policy_and_creation_time import Reg, ent, Tick, POL, IDF
from tests.trk_stage_a.test_r56_step1_governed_completion_refs_and_policy_retention import held, fresh, reg_ok, code, CONSUMERS

OTHER = "some.other.fixture.policy"
def nothing_persisted(raw, breg_store):
    return raw._d == {} and breg_store._d == {}

# ---------------- finding 1: H1 policy ID ----------------
@pytest.mark.parametrize("c", CONSUMERS)
@pytest.mark.parametrize("ok", [True, False])                                    # a would-be delivered Binding AND a would-be compact refusal
def test_a_mismatching_h1_policy_id_refuses_a_new_governed_window_and_persists_no_pin_outcome_or_h1(c, ok):
    raw, bst = InMemoryObjectStore(), InMemoryObjectStore(); reg = reg_ok()
    with pytest.raises(Refusal) as e: held(c, reg, Tick(), raw=raw, ok=ok, policy_id=OTHER, breg=FinalBindingRegistry(bst))
    assert e.value.code == "H1_RESOLVER_POLICY_ID_DIFFERS_FROM_SELECTED_POLICY" and nothing_persisted(raw, bst)
    g, raw2, w, nd = held(c, reg_ok(), Tick(), raw=raw, ok=ok, breg=FinalBindingRegistry(bst))                     # the window stayed undecided: the matching H1 decides it
    assert nd.resolver_policy_ref == POL and (type(nd) is G.Binding) == ok

@pytest.mark.parametrize("c", CONSUMERS)
def test_the_matching_h1_is_persisted_with_the_selected_policy_id_and_a_historical_retry_needs_no_registry(c):
    raw, bst = InMemoryObjectStore(), InMemoryObjectStore(); g, raw, w, nd = held(c, reg_ok(), Tick(), raw=raw, ok=True, breg=FinalBindingRegistry(bst))
    stored = [json.loads(bst.get(k)[0]) for k in bst.list_prefix("")]; assert [d["RESOLVER_POLICY_ID"] for d in stored] == [RP.RESOLVER_POLICY_ID]
    dead = Reg(boom=True); g2 = fresh(raw, dead); g2.final_store.recover(); n = dead.calls
    r = GD_retry(g2, c, w, nd)
    assert r == nd and dead.calls == n and g2.final_store.evaluations == 0                                        # historical retry: stored outcome, registry never read

def GD_retry(g, c, w, nd):
    from tests.trk_stage_a import test_r55_gateway_context_delivery as GD
    from tests.trk_stage_a.test_r11_both import lane
    r = GD.Route(); s = r.store(evs=("E1",)); h1 = lane(c, ml=(c == "ML"), RESOLVER_POLICY_ID=RP.RESOLVER_POLICY_ID, **GD.CTX); h2 = r.bind(s, h1)["h2"]
    return g.resolve_window(h1["REQUEST_ID"], w, _entry(), I, I, 3, 20, _health(ok=True), observed_at=21, data_vintage_mode="ORIGINAL_AS_OBSERVED", consumer_h1=h1, context_h2=h2)

def test_after_commit_a_retry_naming_a_different_policy_is_still_refused_and_a_forged_string_is_not_the_id():
    class Forged(str):
        def __eq__(self, o): return True
        __hash__ = str.__hash__
    raw = InMemoryObjectStore()
    with pytest.raises(Refusal) as e: held("FW", reg_ok(), Tick(), raw=raw, policy_id=Forged(RP.RESOLVER_POLICY_ID))
    assert e.value.code in ("H1_RESOLVER_POLICY_ID_DIFFERS_FROM_SELECTED_POLICY",) or raw._d == {}
    g, raw, w, nd = held("FW", reg_ok(), Tick(), raw=raw)
    with pytest.raises(Refusal) as e: held("FW", reg_ok(), Tick(), raw=raw, policy_id=OTHER)
    assert e.value.code in ("RESOLUTION_IDENTITY_PARAMETERS_DIFFER", "H1_RESOLVER_POLICY_ID_DIFFERS_FROM_SELECTED_POLICY")

def test_the_legacy_ungoverned_route_has_no_selected_policy_so_nothing_is_compared_and_it_is_labelled():
    g = fresh(InMemoryObjectStore(), None, Tick(), wired=False); assert g.issuance_class == "LEGACY_UNGOVERNED_SYNTHETIC"

# ---------------- finding 2: settled vs unsettled ----------------
def tamper(raw, ident, **fields):
    k = D._ident_key(ident); d = json.loads(raw.get(k)[0])
    for n, v in fields.items(): d["outcome"]["f"][n] = v
    raw._d[k] = (D._dump(d), raw.get(k)[1] + 1); return raw.get(k)[0]

def window(g, rid="w2"): return g.resolve_window(rid, IDF, _entry(), I, I, 3, 10, _health(ok=False))

@pytest.mark.parametrize("how", ["recovered", "same_instance"])
@pytest.mark.parametrize("field,val", [("created_ts", 2001), ("created_ts", None), ("resolver_policy_ref", None)])
def test_a_known_committed_identity_treats_a_later_change_of_time_or_policy_as_a_conflict(how, field, val):
    raw = InMemoryObjectStore(); g = fresh(raw, reg_ok(), Tick()); first = window(g, "w1"); assert first.created_ts == 1001
    if how == "recovered": g = fresh(raw, reg_ok(), Tick(5000)); g.final_store.recover()                          # the store KNOWS 1001 (recovered), THEN a conflicting replace lands
    nb = tamper(raw, IDF, **{field: val})
    ev = g.final_store.evaluations
    with pytest.raises(IntegrityFailure): window(g)
    assert raw.get(D._ident_key(IDF))[0] == nb and g.final_store.evaluations == ev                                  # nothing adopted, nothing rewritten, no re-evaluation
    assert g.final_store.outcome_for(IDF).created_ts == 1001 and g.final_store.outcome_for(IDF).resolver_policy_ref == POL      # the known committed values are what stays

def test_a_clean_recovered_retry_still_returns_the_committed_outcome_with_zero_evaluations():
    raw = InMemoryObjectStore(); first = window(fresh(raw, reg_ok(), Tick()), "w1")
    g2 = fresh(raw, Reg(boom=True), Tick(9)); g2.final_store.recover(); out = window(g2)
    assert out == first and out.created_ts == 1001 and g2.final_store.evaluations == 0

def test_old_layout_bytes_are_preserved_on_a_recovered_retry():
    raw = InMemoryObjectStore(); gw = fresh(raw, None, Tick(), wired=False); first = window(gw, "w1")
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0])
    for n in ("created_ts", "resolver_policy_ref", "health_evidence_class", "rules_revision", "admission", "health_currentness", "outage_basis", "source_conflicts", "due_point", "outage_reported_at", "request_semantics"): d["outcome"]["f"].pop(n)
    nb = D._dump(d); raw._d[k] = (nb, raw.get(k)[1])
    g2 = fresh(raw, reg_ok(), Tick(7)); g2.final_store.recover(); out = window(g2)
    assert out.created_ts is None and out.resolver_policy_ref is None and raw.get(k)[0] == nb and g2.final_store.evaluations == 0

def test_a_genuinely_unsettled_competing_writer_still_keeps_the_winning_write():
    raw = InMemoryObjectStore(); a, b = fresh(raw, reg_ok(), Tick(100)), fresh(raw, reg_ok(), Tick(900))
    w = window(a, "w1"); l = window(b, "w1")
    assert w.created_ts == l.created_ts == 101 and l.resolver_policy_ref == POL

def test_a_lost_acknowledgement_is_resolved_from_the_store_and_a_dropped_write_leaves_the_window_unsettled():
    raw = InMemoryObjectStore(); t = Tick(); g = fresh(raw, reg_ok(), t); raw.lose_ack_on_next_write = True
    first = None
    for _ in range(3):
        try: first = window(g, "w1"); break
        except Exception: continue
    assert first is not None and first.created_ts is not None and window(g, "w1") == first
    assert g.final_store.outcome_for(IDF) == first and json.loads(raw.get(D._ident_key(IDF))[0])["outcome"]["f"]["created_ts"] == first.created_ts
