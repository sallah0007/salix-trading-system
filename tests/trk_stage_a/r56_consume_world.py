"""R56 shared world for the ML consume cold-recovery proof (NOT a test module). `assemble(t, d, fresh)` is run twice: by the PARENT (fresh=True: builds and persists) and by a SEPARATE OS process (fresh=False: reconstructs from the files under DIR).
RECONSTRUCTED FROM DURABLE FILES in the child: Gateway final-resolution identities/pins/outcomes/request bindings (DurableFinalResolutionStore), the final H1 binding objects (FinalBindingRegistry), dataset registry (+reverse-H1 links), generation registry (manifests, lifecycle, request-snapshot ISSUE),
writer/finalizer audit, union declarations, consumption claims, the issued request manifest + ResponsePackage (issuer durable record). RE-SUPPLIED / FIXTURE-REBUILT in the child (held, not durable): the Tracker Core/acceptance/publication chain (rebuilt by the same fixture code; its published rows are CLEARED before recovery so any
re-evaluation could not deliver), the source-owned event store behind H2 (GD.Route), grants labels, SUPPLIED currentness policy/clock, the formula-identity relationship, the Health supplier, join/catalog records, the consumer's own copy of the package (file). NOT durable and NOT covered: feature view / row snapshot manifests, the Gateway's in-process caches (rebuilt by recovery), the real store/provider qualification."""
import json
from stage_a.gateway import contracts as G, durable_final_store as DFS, binding_registry as BR
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.ml import consumer_path as CP, durable_ml as DML, consumption_claim as CC_, revocation_currentness as RC
from stage_a.storage.file_object_store import FileObjectStore
from . import health_fixtures as HF, test_r55_gateway_context_delivery as GD, test_r55_consumer_context_path as CC, test_r43_ml_integration as MI
from .test_boundaries import I
from .test_r41_separated_caller import FB, supplied, AP, T, R, _entry
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man, ev
from .test_r56_consumer_request import H, req
from .test_r56_response_issue import registry, issuer, CTX
from .test_r56_revocation_currentness import Clock
NONE_ = ("ENUM", "REASON", "NONE"); EXCL = ("ENUM", "REASON", "REQUIRED_DEPENDENCY_NOT_DELIVERED")
GRANTS = {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}
MLF = lambda e: "FORMULA-ML-" + e.feature_id.hex() + "-" + e.feature_version      # SUPPLIED relationship stub (not a governed identity)
POLICY = RC.CurrentnessPolicy(10, frozenset({"TRAIN"}), frozenset(), "SUPPLIED-TEST-POLICY-NOT-GOVERNED")
class W(MI.MLIntegration): pass
for _n in dir(MI.MLIntegration):
    if _n.startswith("test_"): setattr(W, _n, None)
def world_obj(): w = W("runTest"); w.setUp(); return w
def assemble(t, d, fresh, recover_claims=True):
    fs = FileObjectStore(d); X = {"fs": fs}
    pb, fkb, cob = t._feature("mom4", 2); rb = cob.accept_and_publish(pb, supplied(feature_id=FB), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=t.acc); t.c.declare_ancestry_complete(fkb.key(), "src")
    gw = cob.gateway; gw.final_store = DFS.DurableFinalResolutionStore(fs); gw.binding_registry = BR.FinalBindingRegistry(fs); X.update(gw=gw, fkb=fkb)
    L = lambda p: DML.EventLog(fs, p, H)
    if fresh:
        dsr = DML.DurableDatasetRegistry({"w"}, "TEST-GRANT-LABEL", L("ml/ds")); reg = DML.DurableGenerationRegistry(L("ml/gen")); wf = DML.DurableGenerationAuthority(reg, GRANTS, "TEST-LABELS-NOT-PRINCIPALS", L("ml/wf")); claims = DML.DurableClaimLedger(L("ml/claims")); auth = DML.DurableDatasetAuthority(dsr, reg, L("ml/union"), claims)
        for g in ("G1", "G2"): wf.write_manifest("w1", man(g)); wf.finalize("f1", g, 10, "cert")
        for x in ("D1", "D2"): dsr.register("w", ds(x)); auth.declare_union("w", x, ())
    else:
        gw.final_store.recover(); gw.rows.clear()      # a recomputation could only yield a non-delivery
        dsr = DML.DurableDatasetRegistry.recover(L("ml/ds"), {"w"}, "TEST-GRANT-LABEL"); reg = DML.DurableGenerationRegistry.recover(L("ml/gen")); wf = DML.DurableGenerationAuthority.recover(reg, GRANTS, "TEST-LABELS-NOT-PRINCIPALS", L("ml/wf"))
        claims = DML.DurableClaimLedger.recover(L("ml/claims")) if recover_claims else DML.DurableClaimLedger(L("ml/claims")); auth = DML.DurableDatasetAuthority.recover(dsr, reg, L("ml/union"), claims=claims)
    X.update(dsr=dsr, reg=reg, wf=wf, auth=auth, claims=claims)
    route = GD.Route(); s = route.store(); h1 = CC.mlh1(); h1.update(REQUEST_ID="ml-C1", MANIFEST_OR_DATASET_BINDING_ID="BIND-C1"); h2 = route.bind(s, h1)["h2"]; X.update(h1=h1, h2=h2)
    def resolve(tag, bind, a=None, b=None):
        hb = G.HealthBinding(FB, fkb.feature_version, I, I); t.c.associate_subject(fkb.key(), hb, "assoc-" + tag); e = _entry(fid=FB, ver=fkb.feature_version)
        health = t.c.gateway_health(fkb.key(), fkb.feature_version, 12, R("hl-" + tag), 11, binding=hb, require_ancestry=True); ev0 = gw.final_store.evaluations
        return e, gw.resolve_window("ml-" + tag, FI("ML", bind, "XAUUSD", tag), e, I, I, 3, 20, health, consumer_h1=a, context_h2=b), gw.final_store.evaluations - ev0
    e, o, n1 = resolve("C1", "BIND-C1", h1, h2); e2, o2, n2 = resolve("B1", "BIND-B1"); X.update(e=e, o=o, e2=e2, o2=o2, evaluations=(n1, n2))
    rm = registry(); rm._fk = lambda x: (x.feature_id.hex(), int(x.feature_version)); gw.request_manifests = rm; fk = (e.feature_id.hex(), int(e.feature_version)); X["fk"] = fk
    if fresh: rm.register("ml-C1", req(consumer="ML", features=((fk[0], fk[1], "REQUIRED"),), timeframes=("H4",)))
    X["iss"] = issuer(gw, rm, formula_identity_of=MLF, durable=fs); X["rm"] = rm
    return X
def consume(t, X, which="C1", *, package=None, ctx=CTX, gate=None, obs=None, use=None, issuer_on=True, context=True, dsid="D1", **k):
    e, o = (X["e"], X["o"]) if which == "C1" else (X["e2"], X["o2"]); bind = "BIND-" + which
    path = CP.MLConsumerPath(gateway=X["gw"], final_store=X["gw"].final_store, authority=X["auth"], generations=X["reg"], writer=X["wf"], tables=T, currentness=gate, issuer=X["iss"] if issuer_on and which == "C1" else None)
    j = MI.MLIntegration.joins(t, e, bind, dsid, "G1", X["reg"].manifest_of("G1"), X["reg"]); kw = dict(row_id="row-" + which, generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL,
        health=HF.ml_supplier(e, dsid), catalog_snapshot={(e.feature_id.hex(), e.feature_version): ("d", "f", "g")})
    if which == "C1" and issuer_on: kw.update(response_package=package, response_context=ctx)
    if which == "C1" and context: kw.update(consumer_h1=X["h1"], context_h2=X["h2"])
    if gate is not None: kw.update(currentness_observation=obs, currentness_use=use)
    kw.update(k); return path.consume("w", ds(dsid), e, o, "ml-" + which, joins=j, **kw)
def summ(x):
    return {"blockers": list(x.blockers), "held": list(x.held), "usable": x.usable_for_simulation, "qualified": x.qualified, "included": x.row.included, "binding": None if x.binding_health is None else x.binding_health.get("binding_id"),
            "snapshot": None if x.snapshot is None else [x.snapshot.request_id, x.snapshot.manifest_id, x.snapshot.epoch_at_snapshot], "gate": None if x.gate is None else x.gate["verdict"], "joins": None if x.joins is None else [[a, b] for a, b, *_ in x.joins.statuses]}

def evidence_scenarios(t, X, pkg, gate, obs):
    """R56: labelled SUPPLIED TEST Health suppliers + a list sink through the ACTUAL consume (issuer readback, H1/H2 pin, currentness gate, six joins). Returns JSON-able {scenario: {blockers, records, chain_ran}}."""
    import dataclasses as dc
    Q = b"\x01" * len(X["e"].feature_id); fid = X["e"].feature_id; out = {}
    def rec(r): return {k: (v.hex() if isinstance(v, bytes) else [x.hex() for x in v] if isinstance(v, tuple) else v) for k, v in dc.asdict(r).items()}
    sc = {"own": dict(), "affected": dict(failed=(Q,), deps={fid: (Q,)}), "unknown": dict(failed=(Q,), deps={}), "unbound": dict(dsid="OTHER"), "restored": dict()}
    for name, a in sc.items():
        recs = []; dsid = a.pop("dsid", "D1"); h = HF.ml_supplier(X["e"], dsid, **a)
        c = consume(t, X, package=pkg, gate=gate, obs=obs, use="TRAIN" if gate else None, health=h, carried_evidence_sink=recs.append)
        out[name] = {"blockers": list(c.blockers), "records": [rec(r) for r in recs], "chain_ran": c.snapshot is not None and c.joins is not None and c.binding_health is not None}
    return out
