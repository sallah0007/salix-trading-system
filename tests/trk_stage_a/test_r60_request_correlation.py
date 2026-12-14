"""R60 (Manager 14 Dec, Page sequence157; UNDER MANAGER REVIEW): request-correlation identity ownership.
(1) ONE request id is either a DIRECT manifest id or a bound SUB-request of a parent - never both, in either registration order, and the issuer / readback never accept the second role.
(2) A sub-request id is owned by ONE issued parent across the DURABLE `issue/package/*` records (not only this issuer's cache): conflicting issue / recovery / readback refuse BEFORE any package, durable record, association or consumer effect; an unreadable membership source is a hold, never an absence.
Reproduced through the real Gateway, the FW desk and the ML consumer path. A single-process serialization is tested; a cross-process atomicity guarantee is NOT claimed (named residual)."""
import dataclasses, threading, unittest
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import consumer_request as CR, response_issue as RI, contracts as G
from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.fw import outcome_desk as OD
from . import test_boundaries as TB
from .test_r56_response_issue import registry, manifest, issuer, K, CTX, code
from .test_r36_outcome_desk import pkg, ctx
from .test_r56_consumer_request import req

MORE = "CONSUMER_RESPONSE_SUB_REQUEST_IN_MORE_THAN_ONE_PARENT"
def cc(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
def rig(require=True, durable=None, issue=True):
    g = TB._gw(); g.final_store = FinalResolutionStore(); reg = registry(require); g.request_manifests = reg; reg.register("P1", manifest()); reg.bind_sub("C1", "P1")
    w = FI("FW", "M1", "XAUUSD", "W1"); b = g.resolve_window("C1", w, TB._entry(), TB.I, TB.I, 3, 10, TB._health()); assert isinstance(b, G.Binding)
    iss = issuer(g, reg, durable=durable); p = iss.issue("P1", {K: "C1"}, query_asof=15) if issue else None; return g, reg, w, b, iss, p
def keys(store): return sorted(store.list_prefix("issue/package/"))

# ============================ finding 1: direct id versus sub-request id, both orders ============================
@pytest.mark.parametrize("require", [True, False])
def test_a_bound_child_can_not_become_a_direct_manifest(require):
    g, reg, w, b, iss, p = rig(require)
    assert cc(reg.register, "C1", manifest(run="r2", instrument="EURUSD")) == "CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST" and "C1" not in reg._m
    assert cc(reg.register, "C1", manifest()) == "CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST"      # even the parent's own manifest: the id is a child, not a direct request
    assert iss.readback("C1", "FW", p, CTX) is p and iss.issue("P1", {K: "C1"}, query_asof=15) is p      # genuine same-parent reuse is untouched
@pytest.mark.parametrize("require", [True, False])
def test_a_direct_manifest_can_not_become_a_child_the_reverse_order(require):
    g = TB._gw(); reg = registry(require); reg.register("P1", manifest()); reg.register("D1", manifest())
    assert cc(reg.bind_sub, "D1", "P1") == "CONSUMER_REQUEST_SUB_BINDING_INVALID" and "D1" not in reg._parent
def test_the_issuer_and_readback_refuse_the_second_role_even_if_the_registry_is_corrupted_underneath():
    g, reg, w, b, iss, p = rig(True); eur = manifest(run="r2", instrument="EURUSD"); reg._m["C1"] = eur      # a registry bug / foreign write that bypassed register()
    assert cc(iss.issue, "C1", {K: "C1"}, query_asof=15) == "RESPONSE_ISSUE_SUB_REQUEST_NOT_BOUND_TO_PARENT" and "C1" not in iss._issued      # no second package over the same outcome
    assert cc(iss.readback, "C1", "FW", p, CTX) == "CONSUMER_RESPONSE_REQUEST_ID_BOTH_DIRECT_AND_SUB_REQUEST"      # readback never prefers the direct record over the original parent
    del reg._m["C1"]; assert iss.readback("C1", "FW", p, CTX) is p      # and the genuine parent is still readable once the corruption is gone
def test_the_fw_desk_still_works_for_the_genuine_parent_and_a_direct_request_is_unchanged():
    g, reg, w, b, iss, p = rig(True); d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "C1", w.manifest_or_dataset_binding_id), identity=w)
    r = d.request("C1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX); assert r.delivered is False
    g2 = TB._gw(); g2.final_store = FinalResolutionStore(); r2 = registry(True); g2.request_manifests = r2; r2.register("D1", manifest()); w2 = FI("FW", "M1", "XAUUSD", "W2"); assert isinstance(g2.resolve_window("D1", w2, TB._entry(), TB.I, TB.I, 3, 10, TB._health()), G.Binding)
    i2 = issuer(g2, r2); p2 = i2.issue("D1", {K: "D1"}, query_asof=15); assert i2.readback("D1", "FW", p2, CTX) is p2      # a legitimate DIRECT request (its own sub) is preserved
    assert cc(issuer(g2, r2).issue, "D2", {K: "D1"}, query_asof=15) == "CONSUMER_REQUEST_MANIFEST_MISSING"

# ============================ finding 2: durable membership outside the issuer cache ============================
def cold(g, store, require=True, parent2="P2", run="r2", bind=True):
    reg2 = registry(require); g.request_manifests = reg2; reg2.register(parent2, manifest(run=run))
    if bind: reg2.bind_sub("C1", parent2)
    return reg2, issuer(g, reg2, durable=store)
@pytest.mark.parametrize("require", [True, False])
def test_a_cold_second_parent_over_the_same_child_is_refused_before_any_effect(require):
    store = InMemoryObjectStore(); g, reg, w, b, iss, p = rig(require, store); assert keys(store) == ["issue/package/P1"]
    reg2, iss2 = cold(g, store, require); assert cc(iss2.issue, "P2", {K: "C1"}, query_asof=15) == MORE
    assert keys(store) == ["issue/package/P1"] and "P2" not in iss2._issued      # no durable record, no package
    iss3 = issuer(g, registry(require), durable=store); assert iss3.recover("P1").package_hash == p.package_hash and iss3.readback("C1", "FW", p, CTX) is iss3._issued["P1"][0]      # genuine recovery afterwards is unaffected
@pytest.mark.parametrize("order", ["recover_first", "attempt_first"])
def test_both_recovery_orders_refuse_the_conflict_and_keep_the_genuine_parent(order):
    store = InMemoryObjectStore(); g, reg, w, b, iss, p = rig(True, store)
    if order == "recover_first":
        reg2, iss2 = cold(g, store, bind=False); assert iss2.recover("P1").package_hash == p.package_hash      # the genuine parent is recovered first; the binding of the other parent comes later
        assert cc(reg2.bind_sub, "C1", "P2") == "CONSUMER_REQUEST_SUB_REBOUND_TO_OTHER_PARENT"
        assert reg2._parent == {"C1": "P1"}
        assert cc(iss2.issue, "P2", {K: "C1"}, query_asof=15) == "RESPONSE_ISSUE_SUB_REQUEST_NOT_BOUND_TO_PARENT"
        # Even bypassing the earlier registry refusal must not create a second package.
        reg2._parent["C1"] = "P2"
        assert cc(iss2.issue, "P2", {K: "C1"}, query_asof=15) == MORE
    else:
        reg2, iss2 = cold(g, store); assert cc(iss2.issue, "P2", {K: "C1"}, query_asof=15) == MORE
        assert cc(iss2.recover, "P1") == MORE      # this issuer's registry binds the child to the OTHER parent: the genuine record is not recovered into a conflicting registry
        iss3 = issuer(g, registry(True), durable=store); assert iss3.recover("P1").package_hash == p.package_hash      # a clean process recovers it
    assert keys(store) == ["issue/package/P1"]
def test_the_cold_readback_of_the_child_through_a_conflicting_registry_binding_refuses_and_the_genuine_one_reads():
    store = InMemoryObjectStore(); g, reg, w, b, iss, p = rig(True, store); reg2, iss2 = cold(g, store)
    assert cc(iss2.readback, "C1", "FW", p, CTX) in (MORE, "CONSUMER_RESPONSE_SUB_REQUEST_FOREIGN_PARENT")      # the registry says P2, the durable record says P1: never answered
    iss3 = issuer(g, registry(True), durable=store); assert cc(iss3.readback, "C1", "FW", p, CTX) == "CONSUMER_RESPONSE_PARENT_NOT_RECOVERED_HELD"; iss3.recover("P1"); assert iss3.readback("C1", "FW", p, CTX) is iss3._issued["P1"][0]
def test_a_historical_durable_conflict_refuses_recovery_and_readback_of_both_parents():
    store = InMemoryObjectStore(); g, reg, w, b, iss, p = rig(True, store)
    raw, etag = store.get("issue/package/P1"); import json
    rec = RI._dec(raw, "P1"); rec.pop("check"); rec["request_id"] = "P2"; rec["manifest"] = RI._manifest_enc(manifest(run="r2")); rec["check"] = iss._h(rec); store.put_if_absent("issue/package/P2", RI._enc(rec))      # a pre-existing conflicting history
    for pid in ("P1", "P2"): assert cc(issuer(g, registry(True), durable=store).recover, pid) == MORE
    assert cc(issuer(g, registry(True), durable=store).readback, "C1", "FW", p, CTX) == MORE
def test_unreadable_or_corrupt_membership_is_a_hold_never_an_absence():
    store = InMemoryObjectStore(); g, reg, w, b, iss, p = rig(True, store); reg2, iss2 = cold(g, store)
    orig = store.list_prefix
    def boom(prefix): raise OSError("store down")
    store.list_prefix = boom; assert cc(iss2.issue, "P2", {K: "C1"}, query_asof=15) == "RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD"; store.list_prefix = orig
    store.put_if_absent("issue/package/ZZ", b"not a record"); assert cc(iss2.issue, "P2", {K: "C1"}, query_asof=15) == "DURABLE_ISSUE_RECORD_CORRUPT" and "issue/package/P2" not in keys(store)
@pytest.mark.parametrize("winner", ["P1", "P2"])
def test_concurrent_conflicting_assignments_have_one_deterministic_winner_in_either_order(winner):
    store = InMemoryObjectStore(); g, reg, w, b, iss, p = rig(True, InMemoryObjectStore())      # a separate store holds the setup so BOTH parents are new to the shared one
    reg1 = registry(True); reg1.register("P1", manifest()); reg1.bind_sub("C1", "P1"); reg2 = registry(True); reg2.register("P2", manifest(run="r2")); reg2.bind_sub("C1", "P2")
    out, inside, release = {}, threading.Event(), threading.Event(); loser = "P2" if winner == "P1" else "P1"
    g.request_manifests = reg1; i1 = issuer(g, reg1, durable=store); g.request_manifests = reg2; i2 = issuer(g, reg2, durable=store)
    isu = {"P1": i1, "P2": i2}; orig = store.put_if_absent
    def slow(key, data):
        if key == "issue/package/" + winner: inside.set(); assert release.wait(10)
        return orig(key, data)
    store.put_if_absent = slow
    def run(pid):
        try: out[pid] = isu[pid].issue(pid, {K: "C1"}, query_asof=15)
        except Refusal as e: out[pid] = e.code
    tw = threading.Thread(target=run, args=(winner,)); tw.start(); assert inside.wait(10)
    tl = threading.Thread(target=run, args=(loser,)); tl.start(); tl.join(0.3); release.set(); tw.join(10); tl.join(10); store.put_if_absent = orig
    assert out[loser] == MORE and not isinstance(out[winner], str) and keys(store) == ["issue/package/" + winner]

# ============================ the ACTUAL callers: FW desk and ML consumer path ============================
def test_fw_desk_effects_through_the_real_caller_for_both_findings():
    store = InMemoryObjectStore(); g, reg, w, b, iss, p = rig(True, store); d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "C1", w.manifest_or_dataset_binding_id), identity=w)
    assert cc(reg.register, "C1", manifest(run="r2", instrument="EURUSD")) == "CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST" and cc(iss.issue, "C1", {K: "C1"}, query_asof=15) == "CONSUMER_REQUEST_MANIFEST_MISSING"      # no wrong EURUSD package can exist
    r = d.request("C1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX); assert r.delivered is False and d.return_for("C1") is r      # the genuine parent package still passes
    reg2, iss2 = cold(g, store); assert cc(iss2.issue, "P2", {K: "C1"}, query_asof=15) == MORE
    d2 = OD.OutcomeSeriesDesk(g, issuer=iss2); d2.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "C1", w.manifest_or_dataset_binding_id), identity=w)
    assert cc(d2.request, "C1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX) is not None and d2.return_for("C1") is None      # a conflicting cold issuer answers nothing and stores no return
from .test_r56_response_issue import MLIssue as _MLI
from .test_r41_separated_caller import R, AP
from .test_r29_generation_lifecycle import ev
from .test_r43_ml_integration import NONE_, EXCL
from . import health_fixtures as HF
class MLCorrelation(_MLI):
    test_ml_consume_requires_the_issued_package_and_the_actual_outcome_before_effects = None      # the earlier test is not re-run under this differently-wired _ml
    """The parent mapping and the registry are installed BEFORE the real Gateway resolves ml-B1 (the Manager's reproduction order)."""
    def _ml(self, co, fk, r, tag, fid, bind):
        reg = registry(True); reg._fk = lambda e: (e.feature_id.hex(), int(e.feature_version)); fkey = (fid.hex(), int(fk.feature_version))
        reg.register("MP1", req(consumer="ML", features=((fkey[0], fkey[1], "REQUIRED"),), timeframes=("H4",))); reg.bind_sub("ml-" + tag, "MP1"); co.gateway.request_manifests = reg; self.mreg, self.fkey = reg, fkey
        return super()._ml(co, fk, r, tag, fid, bind)
    def _run(self, env, path, eb, ob, **k):
        kw = dict(row_id="row-i", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, catalog_snapshot={(eb.feature_id.hex(), eb.feature_version): ("d", "f", "g")}, health=HF.ml_supplier(eb, "D1"))
        kw.update(k); from .test_r35_dataset_manifest import ds
        j = self.joins(eb, "BIND-B1", "D1", "G1", env[3].manifest_of("G1"), env[3]); return path.consume("w", ds("D1"), eb, ob, ob.request_id, joins=j, **kw)
    def test_recovery_restores_the_ml_child_role_before_consumption(self):
        env = self._env()
        gw, eb, ob = env[0].gateway, env[1], env[2]
        store = InMemoryObjectStore()

        def build(reg):
            gw.request_manifests = reg
            reg._fk = self.mreg._fk
            return issuer(gw, reg, formula_identity_of=lambda e: "FORMULA-ML-" + e.feature_id.hex() + "-" + e.feature_version, durable=store)

        p = build(self.mreg).issue("MP1", {self.fkey: "ml-B1"}, query_asof=15)
        foreign = req(consumer="ML", run="r2", instrument="EURUSD",
                      features=((*self.fkey, "REQUIRED"),), timeframes=("H4",))
        bad = build(registry(True))
        bad._r.register("ml-B1", foreign)
        self.assertEqual(cc(bad.recover, "MP1"), MORE)
        self.assertFalse(bad._issued)
        self.assertIsNotNone(cc(self._run, env, self._route(env, bad), eb, ob, response_package=p, response_context=CTX))
        good = build(registry(True))
        self.assertEqual(good.recover("MP1"), p)
        self.assertEqual(cc(good._r.register, "ml-B1", foreign), "CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST")
        result = self._run(env, self._route(env, good), eb, ob, response_package=p, response_context=CTX)
        self.assertTrue(result.usable_for_simulation)
        self.assertFalse(result.qualified)
        self.assertEqual(result.blockers, ())

    def test_ml_consumer_effects_through_the_real_caller_for_both_findings(self):
        env = self._env(); cob, eb, ob = env[0], env[1], env[2]; gw = cob.gateway; reg = self.mreg; MLF = lambda e: "FORMULA-ML-" + e.feature_id.hex() + "-" + e.feature_version
        store = InMemoryObjectStore(); iss = issuer(gw, reg, formula_identity_of=MLF, durable=store); p = iss.issue("MP1", {self.fkey: "ml-B1"}, query_asof=15)
        assert cc(reg.register, "ml-B1", req(consumer="ML", run="r2", instrument="EURUSD", features=((self.fkey[0], self.fkey[1], "REQUIRED"),), timeframes=("H4",))) == "CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST"      # finding 1: no direct EURUSD manifest for the child
        assert cc(iss.issue, "ml-B1", {self.fkey: "ml-B1"}, query_asof=15) == "CONSUMER_REQUEST_MANIFEST_MISSING"
        path = self._route(env, iss); x = self._run(env, path, eb, ob, response_package=p, response_context=CTX); assert x.blockers == () and x.usable_for_simulation and not x.qualified      # the genuine XAUUSD package passes
        assert cc(self._run, env, path, eb, ob, response_package=p, response_context={**CTX, "run": "r2"}) == "CONSUMER_RESPONSE_CONTEXT_MISMATCH:RUN"
        reg2 = registry(True); reg2._fk = reg._fk; reg2.register("MP2", req(consumer="ML", run="r2", features=((self.fkey[0], self.fkey[1], "REQUIRED"),), timeframes=("H4",))); reg2.bind_sub("ml-B1", "MP2"); gw.request_manifests = reg2      # finding 2: a cold registry/issuer and another parent over the same child
        iss2 = issuer(gw, reg2, formula_identity_of=MLF, durable=store); assert cc(iss2.issue, "MP2", {self.fkey: "ml-B1"}, query_asof=15) == MORE and sorted(store.list_prefix("issue/package/")) == ["issue/package/MP1"]
        gw.request_manifests = registry(True); iss3 = issuer(gw, gw.request_manifests, formula_identity_of=MLF, durable=store); gw.request_manifests._fk = reg._fk; iss3.recover("MP1")
        y = self._run(env, self._route(env, iss3), eb, ob, response_package=p, response_context=CTX); assert y.blockers == () and y.usable_for_simulation      # genuine cold recovery still works through the real consumer

# ============================ the related reading-only seams (7.11 residual): proven source-backed ingress gaps ============================
from stage_a.gateway import request_basis as RB, resolver_policy as RP
from stage_a.schema.encoding import Ref
class _FStr(str):
    def __eq__(self, o): return True
    def __ne__(self, o): return False
    __hash__ = str.__hash__
class _FBytes(bytes):
    def __eq__(self, o): return True
    def __ne__(self, o): return False
    __hash__ = bytes.__hash__
def test_request_basis_shape_requires_exact_str_mode_and_origin():
    assert RB.check_shape(RB.RequestBasis(mode=_FStr("zzz"))).held == "REQUEST_BASIS_MODE_UNKNOWN"      # a forged-equality value is not a known mode ...
    assert RB.check_shape(RB.RequestBasis(mode=RB.ORIGINAL, causal_origin=_FStr("zzz"))).held == "REQUEST_BASIS_CAUSAL_ORIGIN_UNKNOWN"      # ... nor a known origin (the mode is genuine here, so only the origin check can refuse)
    ok = RB.RequestBasis(mode=RB.ORIGINAL); assert RB.check_shape(ok) is ok      # the genuine basis is unchanged
def test_a_governed_registry_entry_whose_reference_fields_are_not_exact_never_matches():
    ref = Ref(RP.RESOLVER_POLICY_REF_TYPE, b"id", b"v1", b"\x01" * 32)
    class Port:
        def __init__(s, e): s.e = e
        def entries_for(s, *a): return [s.e]
    forged = RP.GovernedEntry(Ref(RP.RESOLVER_POLICY_REF_TYPE, _FBytes(b"other"), b"v1", b"\x01" * 32), "ID", RP.CURRENT)
    assert cc(RP.lookup_exact, Port(forged), ref) == "GOVERNED_REF_UNVERIFIABLE"      # not a hit: an unreadable entry is not a match
    assert RP.lookup_exact(Port(RP.GovernedEntry(ref, "ID", RP.CURRENT)), ref).id_string == "ID"      # genuine control
def test_a_consumer_binding_record_with_non_exact_strings_is_malformed_at_ingress():
    g, reg, w, b, iss, p = rig(True); d = OD.OutcomeSeriesDesk(g, issuer=iss)
    assert cc(d.register_consumer_binding, OD.ConsumerBindingRecord(_FStr("B1"), "FW", "C1", _FStr("M1")), identity=w) == "CONSUMER_BINDING_RECORD_MALFORMED" and d.return_for("C1") is None
    assert cc(d.register_consumer_binding, OD.ConsumerBindingRecord("B1", "FW", "C1", w.manifest_or_dataset_binding_id), identity=w) is None
def test_a_directly_issued_id_that_a_durable_record_also_owns_as_a_sub_request_is_not_read_back_as_direct():
    store = InMemoryObjectStore(); g = TB._gw(); g.final_store = FinalResolutionStore(); reg = registry(True); g.request_manifests = reg; reg.register("D1", manifest()); w = FI("FW", "M1", "XAUUSD", "W1")
    assert isinstance(g.resolve_window("D1", w, TB._entry(), TB.I, TB.I, 3, 10, TB._health()), G.Binding); iss = issuer(g, reg, durable=store); p = iss.issue("D1", {K: "D1"}, query_asof=15); assert iss.readback("D1", "FW", p, CTX) is p
    rec = RI._dec(store.get("issue/package/D1")[0], "D1"); rec.pop("check"); rec["request_id"] = "X9"; rec["sub_ids"] = [[a, b, "D1"] for a, b, _ in rec["sub_ids"]]; rec["check"] = iss._h(rec); store.put_if_absent("issue/package/X9", RI._enc(rec))      # a historical record of ANOTHER parent that names D1 as its sub-request
    assert cc(iss.readback, "D1", "FW", p, CTX) == "CONSUMER_RESPONSE_REQUEST_ID_BOTH_DIRECT_AND_SUB_REQUEST"

@pytest.mark.parametrize("durable", [False, True])
def test_the_genuine_parent_is_issued_reissued_and_read_back_without_any_refusal(durable):
    g, reg, w, b, iss, _ = rig(True, InMemoryObjectStore() if durable else None, issue=False)
    assert cc(iss.issue, "P1", {K: "C1"}, query_asof=15) is None and cc(iss.issue, "P1", {K: "C1"}, query_asof=15) is None      # the first issue and the exact same-parent reuse are not refused by the ownership rule
    p = iss.issue("P1", {K: "C1"}, query_asof=15); assert cc(iss.readback, "C1", "FW", p, CTX) is None and cc(iss.readback, "P1", "FW", p, CTX) is None

# Cold role restoration. A direct registration can predate recovery when
# the new registry has no knowledge of the durable store.
@pytest.mark.parametrize("require", [False, True])
def test_cold_direct_child_and_recovery_never_coexist_at_fw_desk(require):
    store = InMemoryObjectStore()
    g, _, w, _, _, p = rig(require, store)
    record = store.get("issue/package/P1")
    foreign = manifest(run="r2", instrument="EURUSD")
    reg = registry(require)
    g.request_manifests = reg
    reg.register("C1", foreign)
    bad = issuer(g, reg, durable=store)
    assert cc(bad.recover, "P1") == MORE
    assert cc(bad.issue, "P1", {K: "C1"}, query_asof=15) == MORE
    assert not bad._issued and set(reg._m) == {"C1"} and not reg._parent

    def desk_for(i):
        desk = OD.OutcomeSeriesDesk(g, issuer=i)
        desk.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "C1", w.manifest_or_dataset_binding_id), identity=w)
        return desk

    desk = desk_for(bad)
    assert cc(desk.request, "C1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX)
    assert desk.return_for("C1") is None
    reg = registry(require)
    g.request_manifests = reg
    good = issuer(g, reg, durable=store)
    assert good.recover("P1") == p
    assert cc(reg.register, "C1", foreign) == "CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST"
    assert reg._parent == {"C1": "P1"}
    reg.bind_sub("C1", "P1")
    assert good.issue("P1", {K: "C1"}, query_asof=15) == p
    desk = desk_for(good)
    result = desk.request("C1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX)
    assert result is desk.return_for("C1") and not result.delivered
    assert store.get("issue/package/P1") == record and keys(store) == ["issue/package/P1"]


def test_known_issue_cannot_disappear_from_listing_or_be_listed_twice():
    store = InMemoryObjectStore()
    g, _, _, _, warm, p = rig(True, store)
    listing = store.list_prefix
    held = "RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD"
    for invalid in ([], ["issue/package/P1"] * 2, [None], "", ["issue/package/"], ["other/P1"]):
        store.list_prefix = lambda prefix: invalid
        fresh = issuer(g, registry(True), durable=store)
        assert cc(fresh.recover, "P1") == held
        assert not fresh._issued and not fresh._r._m
        assert cc(warm.issue, "P1", {K: "C1"}, query_asof=15) == held
        assert cc(warm.readback, "C1", "FW", p, CTX) == held
    store.list_prefix = listing
    assert warm.readback("C1", "FW", p, CTX) is p


@pytest.mark.parametrize("change", ["duplicate", "bool", "extra"])
def test_delivery_keys_match_exactly_before_restoring_roles(change):
    store = InMemoryObjectStore()
    g, _, _, _, first, p = rig(True, store)
    key = "issue/package/P1"
    raw, version = store.get(key)
    rec = RI._dec(raw, key)
    rec.pop("check")
    entries = rec["delivered"]
    if change == "duplicate":
        entries.append(entries[0])
    elif change == "bool":
        entries[0][1] = True
    else:
        entries.append(["other", 1, entries[0][2]])
    rec["check"] = first._h(rec)
    assert store.put_if_match(key, RI._enc(rec), version)
    fresh = issuer(g, registry(True), durable=store)
    assert cc(fresh.recover, "P1") == "DURABLE_ISSUE_RECORD_CORRUPT"
    assert cc(fresh.retrieve_committed, "P1") == "DURABLE_ISSUE_RECORD_CORRUPT"
    assert not fresh._issued and not fresh._r._m and not fresh._r._parent
    assert store.put_if_match(key, raw, store.get(key)[1])
    assert fresh.recover("P1") == p


def test_recovery_conflict_during_validation_leaves_no_partial_roles():
    store = InMemoryObjectStore()
    g, _, _, _, first, p = rig(True, store)
    reg = registry(True)
    g.request_manifests = reg
    fresh = issuer(g, reg, durable=store)
    formula = fresh._fid

    def register_during_recovery(entry):
        reg.register("C1", manifest(instrument="EURUSD", run="r2"))
        return formula(entry)

    fresh._fid = register_during_recovery
    assert cc(fresh.recover, "P1") == "CONSUMER_REQUEST_SUB_BINDING_INVALID"
    assert not fresh._issued and set(reg._m) == {"C1"} and not reg._parent
    assert not first.retrieve_committed("P1").verified
    assert first.retrieve_committed("P1").package == p


def test_issue_rechecks_the_typed_feature_key_after_window_resolution():
    store = InMemoryObjectStore()
    g, reg, _, _, first, _ = rig(True, store, issue=False)
    key_of = reg._fk
    for alias in (True, 1.0):
        reg._fk = lambda entry: (K[0], alias)
        assert cc(first.issue, "P1", {K: "C1"}, query_asof=15) == "RESPONSE_ISSUE_OUTCOME_IS_NOT_THE_REQUESTED_FEATURE"
        assert not first._issued and not keys(store)
    reg._fk = key_of
    assert first.issue("P1", {K: "C1"}, query_asof=15).instrument == "XAUUSD"
