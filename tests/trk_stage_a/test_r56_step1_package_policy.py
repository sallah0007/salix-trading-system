"""Step 1 (Manager verdict on Batch 96; Registry s12 'the response identifies the resolver policy actually used'; adopted P6): a NEW GOVERNED response package takes its resolver-policy ID (and the key for the full-response resolver-policy hash) from the exact policy reference carried by the stored sub-outcomes, the issuer's configuration may only AGREE with it,
and conflicting configuration, disagreeing governed references or mixed governed/ungoverned provenance never produce, save or serve a governed package. The legacy ungoverned route is unchanged. SYNTHETIC fixtures only: no hash format, D13 value, provider, clock or registry instance is admitted."""
import dataclasses, json, unittest
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, durable_final_store as D, response_issue as RI, resolver_policy as RP
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.fw import outcome_desk as OD
from stage_a.ml import receiver as MLR
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import chain_status as C
from tests.trk_stage_a import test_boundaries as TB
from tests.trk_stage_a.test_boundaries import R
from tests.trk_stage_a.test_r56_consumer_request import H, content, req
from tests.trk_stage_a.test_r36_outcome_desk import pkg, ctx
from tests.trk_stage_a.test_r56_response_issue import registry, CTX, LA, MB
from tests.trk_stage_a.test_r56_issue_full_source import Src, KINDS
from tests.trk_stage_a.test_r56_durable_issue import Mem
from tests.trk_stage_a.test_r56_step1_adopted_policy_and_creation_time import Reg, ent, Tick, POL

GOV = "tracker.gateway.resolver"
F1, F2 = TB.I, TB.J
K1, K2 = (F1.hex(), 1), (F2.hex(), 1)
FORM = {(F1.hex(), "f1"): "FORMULA-F1", (F2.hex(), "f1"): "FORMULA-F2"}
def code(f, *a, **k):
    with pytest.raises(Refusal) as e: f(*a, **k)
    return e.value.code

def man(consumer, two=False, full=False, **k):
    feats = ((F1.hex(), 1, "REQUIRED"),) + (((F2.hex(), 1, "REQUIRED"),) if two else ())
    if full: k["raw_semantic_requirements"] = ((F1.hex(), 1, "RAW"),)
    return req(consumer=consumer, features=feats, timeframes=("H4",), **k)
def issuer(g, reg, rp=GOV, **k):
    kw = dict(gateway=g, registry=reg, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=lambda e: FORM.get((e.feature_id.hex(), e.feature_version)), resolver_policy=rp, label_access_classes=LA, missingness_behaviors=MB); kw.update(k)
    return RI.ResponseIssuer(**kw)

def rig(consumer="FW", two=False, full=False, governed=True, raw=None, tick=None, second_governed=True):
    """A Gateway (governed by default) with the issued request manifest and window outcomes for sub-requests s1 (and s2)."""
    g = TB._gw(); g.publish(TB._row(fid=F2)); g.status.append(C.StatusFact((F2, "f1", TB.I, TB.I, "m1"), 1, C.CURRENT, 1, False))
    g.final_store = D.DurableFinalResolutionStore(raw or InMemoryObjectStore(), time_port=tick or Tick())
    reg = registry(); reg._rsk = KINDS; reg._fk = lambda e: (e.feature_id.hex(), int(e.feature_version[1:])); g.request_manifests = reg
    reg.register("rq1", man(consumer, two, full)); reg.bind_sub("s2", "rq1")
    if governed: g.set_policy_authority(Reg(ent()), POL)
    w1 = FI(consumer, "M1", "XAUUSD", "W1"); o1 = g.resolve_window("rq1", w1, TB._entry(), TB.I, TB.I, 3, 10, TB._health()); outs = [o1]
    if two:
        if not second_governed: g.policy_registry = None
        w2 = FI(consumer, "M1", "XAUUSD", "W2"); outs.append(g.resolve_window("s2", w2, TB._entry(fid=F2), TB.I, TB.I, 3, 10, TB._health()))
        if not second_governed and governed: g.set_policy_authority(Reg(ent()), POL)
    return g, reg, outs
def subs(two): return {K1: "rq1", **({K2: "s2"} if two else {})}

# ---------------- accepted: matching governed issuance, FW and ML, minimal and full ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
@pytest.mark.parametrize("two", [False, True])
def test_a_governed_package_names_the_selected_policy_from_the_stored_outcomes_across_subrequests(consumer, two):
    g, reg, outs = rig(consumer, two); assert all(o.resolver_policy_ref == POL for o in outs)
    iss = issuer(g, reg); p = iss.issue("rq1", subs(two), query_asof=15)
    assert p.resolver_policy == GOV and iss.readback("rq1", consumer, p, CTX) is p and iss.issue("rq1", subs(two), query_asof=15) is p

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_the_full_response_hash_is_looked_up_for_the_selected_policy_not_the_configured_string(consumer):
    g, reg, outs = rig(consumer, full=True); asked = []
    class S(Src):
        def policy_hash_of(s, p): asked.append(p); return {"p": "HASH-P", GOV: "HASH-GOV"}.get(p)
    iss = issuer(g, reg, full_source=S()); p = iss.issue("rq1", subs(False), query_asof=15)
    assert p.resolver_policy_hash == "HASH-GOV" and GOV in asked and iss.readback("rq1", consumer, p, CTX) is p

def test_fw_desk_and_ml_row_building_accept_the_governed_package_and_outcome():
    g, reg, outs = rig("FW"); iss = issuer(g, reg); p = iss.issue("rq1", subs(False), query_asof=15); w = FI("FW", "M1", "XAUUSD", "W1")
    d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w)
    assert d.request("rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX).delivered is False
    gm, regm, om = rig("ML"); NONE_ = ("ENUM", "REASON", "NONE")
    assert MLR.build_row("r1", R("gen"), [TB._entry()], [om[0]], gm, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=gm.t).included

# ---------------- refused: nothing produced or saved ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_a_conflicting_issuer_configuration_produces_and_saves_no_governed_package(consumer):
    g, reg, outs = rig(consumer); store = Mem()
    assert code(issuer(g, reg, rp="some.other.policy", durable=store).issue, "rq1", subs(False), query_asof=15) == "RESPONSE_ISSUE_CONFIGURED_POLICY_CONFLICTS_WITH_SELECTED"
    assert store.d == {}
    assert issuer(g, reg, durable=store).issue("rq1", subs(False), query_asof=15).resolver_policy == GOV and len(store.d) == 1       # the matching configuration is accepted afterwards

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_mixed_governed_and_ungoverned_outcomes_refuse_before_any_package_write(consumer):
    g, reg, outs = rig(consumer, two=True, second_governed=False); store = Mem()
    assert outs[0].resolver_policy_ref == POL and outs[1].resolver_policy_ref is None
    assert code(issuer(g, reg, durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_MIXED_GOVERNED_AND_UNGOVERNED_PROVENANCE" and store.d == {}
    assert code(issuer(g, reg, rp="rp", durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_MIXED_GOVERNED_AND_UNGOVERNED_PROVENANCE"      # the legacy label cannot launder a mixed set

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_disagreeing_or_foreign_governed_references_refuse_before_any_package_write(consumer):
    g, reg, outs = rig(consumer, two=True); store = Mem()
    other = dataclasses.replace(POL, target_version=b"2")
    g._window_issued[(consumer, "s2")] = dataclasses.replace(outs[1], resolver_policy_ref=other)
    assert code(issuer(g, reg, durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_OUTCOME_POLICY_REFS_DISAGREE" and store.d == {}
    g._window_issued[(consumer, "rq1")] = dataclasses.replace(outs[0], resolver_policy_ref=other); g._window_issued[(consumer, "s2")] = dataclasses.replace(outs[1], resolver_policy_ref=other)
    assert code(issuer(g, reg, durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_SELECTED_POLICY_NOT_THE_ADOPTED_ONE" and store.d == {}

# ---------------- legacy / synthetic route stays explicit and unchanged ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_the_legacy_ungoverned_route_keeps_the_configured_string_and_writes_no_governed_marker(consumer):
    g, reg, outs = rig(consumer, governed=False); store = Mem(); assert outs[0].resolver_policy_ref is None
    p = issuer(g, reg, rp="rp", durable=store).issue("rq1", subs(False), query_asof=15)
    assert p.resolver_policy == "rp" and "governed_resolver_policy" not in json.loads(store.d["issue/package/rq1"][0])
    assert issuer(g, reg, rp=GOV).issue("rq1", subs(False), query_asof=15).resolver_policy == GOV       # an ungoverned outcome may be issued under any configured string (legacy, labelled)

# ---------------- durable retry / recovery ----------------
def restarted(raw, fk):
    """A new process: new Gateway, durable final store recovered, outcomes re-read through the ordinary retry (stored, zero evaluations), then a NEW EMPTY manifest registry."""
    g2 = TB._gw(); g2.final_store = D.DurableFinalResolutionStore(raw); g2.final_store.recover()
    g2.resolve_window("rq1", FI("FW", "M1", "XAUUSD", "W1"), TB._entry(), TB.I, TB.I, 3, 10, TB._health()); assert g2.final_store.evaluations == 0
    r2 = registry(); r2._fk = fk; g2.request_manifests = r2; return g2, r2
def test_durable_recovery_rebuilds_and_rechecks_the_governed_package_and_refuses_a_changed_policy():
    raw, store = InMemoryObjectStore(), Mem(); g, reg, outs = rig("FW", raw=raw); iss = issuer(g, reg, durable=store); p = iss.issue("rq1", subs(False), query_asof=15)
    rec = json.loads(store.d["issue/package/rq1"][0]); assert rec["governed_resolver_policy"]["id"] == POL.target_id.hex()
    def restart(mutate=None, rp=GOV):
        g2, r2 = restarted(raw, reg._fk)
        if mutate: mutate(g2)
        return issuer(g2, r2, rp=rp, durable=store), g2
    i2, g2 = restart(); i2.recover("rq1")
    assert i2.readback("rq1", "FW", p, CTX) == p and i2.issue("rq1", subs(False), query_asof=15) == p                                  # recovered from the durable record, identical retry
    def drop_policy(g2): g2._window_issued[("FW", "rq1")] = dataclasses.replace(g2.outcome("rq1", "FW"), resolver_policy_ref=None)
    i3, g3 = restart(drop_policy); assert code(i3.recover, "rq1") == "CONSUMER_RESPONSE_RESOLVER_POLICY_CHANGED_SINCE_ISSUE"      # the outcome no longer carries the policy the package named
    i4, g4 = restart(rp="some.other.policy"); assert i4.recover("rq1") == p                                                         # recovery follows the SAVED package, not a new configuration; the saved package still names the selected policy
    st = dict(store.d); k = "issue/package/rq1"; r = json.loads(st[k][0]); r["governed_resolver_policy"] = None; r.pop("check"); r["check"] = H(r); store.d[k] = (RI._enc(r), 1)
    i5, g5 = restart(); assert code(i5.recover, "rq1") == "CONSUMER_RESPONSE_RESOLVER_POLICY_CHANGED_SINCE_ISSUE"                 # the marker cannot be stripped to read a governed package as legacy
    store.d.update(st)

def test_a_legacy_package_saved_before_this_correction_recovers_with_its_original_bytes():
    raw, store = InMemoryObjectStore(), Mem(); g, reg, outs = rig("FW", raw=raw, governed=False); p = issuer(g, reg, rp="rp", durable=store).issue("rq1", subs(False), query_asof=15)
    before = dict(store.d)
    g2, r2 = restarted(raw, reg._fk); i2 = issuer(g2, r2, rp="rp", durable=store); assert i2.recover("rq1") == p and store.d == before
