"""R90 OPT-IN SIM composition (isolated candidate package; imports NO test; no default module imports it; NOT authority; NOT a readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC).
ONE Feed, ONE Gateway: the FW outcome desk, the augmented desk, the reverse-H1 association, the persisted predictive issuance, the strict augmented adapter, the ML dataset/generation registries and the REAL `MLConsumerPath.consume` all run over the SAME Feed Gateway and final store. Every identity and time is DERIVED from the Feed's stored finals and the Gateway-pinned H1 (never from a fixture literal used as authority):
  - request/identity/binding/outcome: the Gateway final store (`identity_of`, `outcome_for`);
  - the consumer H1: the Gateway PIN of the ML identity; an omitted or differing H1 is held (the underlying pin alone is no longer a silent pass);
  - forecast time: the pinned H1 `ELIGIBILITY_AS_OF_T` (three-record agreement is enforced by the adapter);
  - generation manifest id / dataset manifest id: the issued generation id and the issued window binding id; finalization time: the issuance's own `eligible_from`.
LIMITS (stated): the registries, grants and manifests are SYNTHETIC SIM values (labels, not principals); the feature consumed here is the Feed's synthetic base feature, which has NO learned construction: the strict relation therefore REQUIRES a supplied `accepted_upstream` port reading a STORED accepted construction basis and an INDEPENDENT `readback`; without either the consume is held (never invented lineage). The accepted construction in the tests lives in a different Core/journal (its own Rig); no module relates that feature to the Feed's ML entry, and that join is the first broken connection reported in R90."""
import hashlib, json, types
from ..errors import Refusal
from ..gateway.h1_record import TypedH1
from ..ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF, augmented_desk as AD, receiver as R2
from ..fw import lanes as LN
from ..tracker.health_wiring import make_supplier as HS
from ..schema.encoding import Ref
from . import sim_fw_ml as FM, sim_assembly as A
from .sim_fixtures import fx_r50_h1_augmented as A50, fx_r28_h3 as H3, fx_boundaries as B
from .sim_fixtures import fx_r53_row_route_delivery as RD, fx_r81_fw_ml_matrix as A_MX
from .sim_feed import SNAP

REQ_ML, REQ_FW, MANIFEST = "ml-a", "fw-a", "ml"
HOOKS = {}      # test seam (named cut points); empty in production use
def _hook(name):
    h = HOOKS.get(name)
    if h is not None: h()
PFX = "SIMULATION/fwml/"
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
class Result:
    """what `consume` returns: the consumer's blockers and `qualified` (always False) plus whether this call REPLAYED a stored evidence record (no new effect)"""
    def __init__(self, blockers, replayed, evidence, raw=None): self.blockers, self.qualified, self.replayed, self.evidence, self.raw = tuple(blockers), False, replayed, evidence, raw
NONE_, EXCL = ("ENUM", "REASON", "NONE"), ("ENUM", "REASON", "REQUIRED_DEPENDENCY_NOT_DELIVERED")

def _d(*p): return hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()

class SimFwMlConsume:
    """built from a Feed that RAN with `config={"fw_ml": <class>}`; every later step uses that Feed's own Gateway"""
    def __init__(self, feed, *, structural="pass"):
        if feed.cfg["fw_ml"] is None: raise Refusal("feed", code="SIM_ML_COMPOSITION_FEED_HAS_NO_H1_CARRIERS_HELD")
        self.f = feed; co = feed.w.o["B"][1]; self.co = co; self.gw = co.gateway; self.fs = self.gw.final_store; self.st = feed.issuer_store; self.dec = FM.SimForecastDecisions(self.st)      # ONE durable role (the issuer role) holds the issuance, the decision records, the desk record and the consume evidence
        if self.gw.outcome(REQ_FW, "FW") is None or self.gw.outcome(REQ_ML, "ML") is None: self._rehydrate(feed)
        fs, ident = feed._fw_ids()
        if "FW" not in ident or "ML" not in ident: raise Refusal("feed", code="SIM_ML_COMPOSITION_FEED_FINALS_MISSING_HELD")
        self.fwid, self.mlid = ident["FW"], ident["ML"]
        fwb = self.gw.outcome(REQ_FW, "FW"); self.mlb = self.gw.outcome(REQ_ML, "ML"); self.fwb = fwb; self.entry = self.mlb.entry
        self.h1fw = self._pinned_h1(self.fwid); self.h1ml = self._pinned_h1(self.mlid)
        self.od = co.outcome_desk(); self.od.register_h1(TypedH1(self.h1fw), identity=self.fwid)
        kw = dict(consumer_binding_id=self.h1fw["CONSUMER_BINDING_ID"])
        if structural == "withheld": kw["series_id"] = None      # SYNTHETIC withheld FW structural outcome (the adapter must hold it)
        elif structural != "pass": raise Refusal(structural, code="SIM_ML_COMPOSITION_STRUCTURAL_UNKNOWN_HELD")
        self.out = self.od.request(REQ_FW, H3.pkg(**kw), H3.ctx(), identity=self.fwid)
        self.g = A50.FWML(); self.ref = B.R("lin"); self.desk = AD.AugmentedDesk(self.gw, self.g, self.od)
        pr = feed._expected()[0]      # the refs the Feed's OWN predictive result carries: ONE model, ONE issuer (no second issuer or fixture ref)
        self.ref = pr.lineage_ref; self.ret = AD.FWReturnRecord(feed.ret, REQ_FW, "fw", ("EVIDENCE", "LINEAGE"), pr.lineage_ref)
        self.aug = R2.AugmentedInput(pr.lineage_ref, pr.uncertainty_ref, pr.ood_ref, pr.dependency_interval_ref, self.mlb, pr.generation_identity_ref, pr.research_exposure_ref, pr.support_ref)
        self.desk.record_fw_return(self.ret); self.desk.rebind(self.g[MANIFEST], self.aug, A50.Q, return_id=feed.ret); self.desk.associate(MANIFEST, TypedH1(self.h1ml), self.mlid)
    def _rehydrate(self, feed):
        """COLD world: the new Gateway holds no issued-binding objects. The PUBLIC replay path (`RouteWorld.consume(pending=False)`: the stored/decided outcome of each window) re-issues them from the STORED finals; it must write nothing new to the outcomes role"""
        before = {k: v[0] for k, v in feed.stores()["outcomes"]._d.items()}
        try: feed.w.consume("B", "a", 1, snapshot=A_MX.snap(feed.w, SNAP), pending=False, intent=None)
        except Refusal: raise
        except Exception as e: raise Refusal("replay", code="SIM_ML_COMPOSITION_REPLAY_FAILED_HELD") from e
        if {k: v[0] for k, v in feed.stores()["outcomes"]._d.items()} != before: raise Refusal("replay", code="SIM_ML_COMPOSITION_REPLAY_WROTE_FINALS_HELD")
        if self.gw.outcome(REQ_FW, "FW") is None or self.gw.outcome(REQ_ML, "ML") is None: raise Refusal("replay", code="SIM_ML_COMPOSITION_BINDINGS_NOT_REISSUED_HELD")
    def _pinned_h1(self, ident):
        pin = self.fs.pin_of(ident); h1 = pin[-1].get("H1") if pin and isinstance(pin[-1], dict) else None
        if not isinstance(h1, dict): raise Refusal(ident.consumer_id, code="SIM_ML_CONSUME_PINNED_H1_MISSING_HELD")
        return h1
    def issue(self):
        """the Feed's OWN issuance (its issuer store, its `_expected`), reconciled: there is no second issuer or model in this composition"""
        self.f.issue(); return self.f.issued
    def adapter(self): return FM.SimAugmentedAdapter(self.desk, self.od, self.gw, FM.SimPredictiveIssuer(self.f.issuer_store), self.dec)
    def asof(self): return self.fwb.entry.event_time + 2
    def registries(self, issued):
        gid = issued.result.generation_id; dsid = self.mlid.manifest_or_dataset_binding_id; ft = self.h1ml["ELIGIBILITY_AS_OF_T"]
        reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "SIM-LABELS-NOT-PRINCIPALS"); dsr = DM.DatasetRegistry({"w"}, "SIM-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg)
        comps = tuple((n, "h-" + n + gid) for n in GL.MIN_COMPONENTS); wf.write_manifest("w1", GL.CertifiedGenerationManifest(gid, "mh-" + gid, comps, "gen-" + gid, ("XAUUSD",))); wf.finalize("f1", gid, issued.result.eligible_from, "cert")
        dsr.register("w", DM.DatasetProvenanceManifest(dataset_manifest_id=dsid, manifest_hash="h-" + dsid, dataset_hash="dh-" + dsid, source_contracts=("SC1",), source_identities=("SRC1",), row_provenance="RP1", instrument_scope=("XAUUSD",), construction_code_version="cv1", transformation_lineage=("T1",), feed_era_id="E1")); auth.declare_union("w", dsid, ())
        return reg, wf, dsr, auth, gid, dsid
    # ---- durable evidence (put-if-absent, first writer wins; the issuer role) ----
    def _put(self, kind, body):
        k = PFX + kind; raw = _dump(body); self.st.put_if_absent(k, raw); got = self.st.get(k)
        if got is None or got[0] != raw: raise Refusal(kind, code="SIM_ML_COMPOSITION_PERSISTED_RECORD_DIFFERS_HELD")      # a different record already stands: never overwritten, never accepted
        return body
    def _get(self, kind):
        got = self.st.get(PFX + kind)
        if got is None: return None
        try: return json.loads(got[0])
        except ValueError as e: raise Refusal(kind, code="SIM_ML_COMPOSITION_PERSISTED_RECORD_MALFORMED_HELD") from e
    def desk_record(self):
        """what the desk, the association and the H1 carriers ARE for this history, recomputed from the Gateway pins and the Feed's own predictive result (never read back from the record under test)"""
        pr = self.f._expected()[0]; rj = pr.to_json()
        return {"fw_request_id": REQ_FW, "return_id": self.f.ret, "manifest": MANIFEST, "association": {"manifest": MANIFEST, "identity": [self.mlid.consumer_id, self.mlid.manifest_or_dataset_binding_id, self.mlid.scope, self.mlid.window_fence_id], "h1_sha": _d(_dump(self.h1ml).decode())},
                "h1_fw_sha": _d(_dump(self.h1fw).decode()), "refs": {k: rj[k] for k in ("lineage_ref", "uncertainty_ref", "ood_ref", "dependency_interval_ref", "generation_identity_ref", "research_exposure_ref", "support_ref")}, "fw_binding_digest": FM.binding_digest(self.fwb), "ml_binding_digest": FM.binding_digest(self.mlb)}
    def ensure_desk(self):
        _hook("before_desk"); rec = self._put("desk", self.desk_record()); _hook("after_desk"); return rec
    def read(self):
        """PURE: no write, no registry, no evaluation. -> {"status": VERIFIED | INCOMPLETE | INCONSISTENT, "missing": [...], "problems": [...]}: the persisted desk record and each consume evidence record are compared with values RECOMPUTED from this cold Gateway's stored finals, the pins and the issuance"""
        out = {"status": "INCOMPLETE", "missing": [], "problems": []}
        try:
            d = self._get("desk")
            if d is None: out["missing"].append("desk")
            elif d != self.desk_record(): out["problems"].append("SIM_ML_COMPOSITION_DESK_RECORD_DIFFERS_FROM_RECOMPUTED")
            ev = [k for k in self.st._d if k.startswith(PFX + "consume/")]
            if not ev: out["missing"].append("consume")
            for k in ev:
                e = self._get(k[len(PFX):]); exp = self._expected_evidence(e["row_id"]) if isinstance(e, dict) and "row_id" in e else None
                if exp is None or {k2: e.get(k2) for k2 in exp} != exp: out["problems"].append("SIM_ML_COMPOSITION_CONSUME_EVIDENCE_DIFFERS_FROM_RECOMPUTED")
        except Refusal as e: out["problems"].append(e.code)
        if out["problems"]: out["status"] = "INCONSISTENT"
        elif not out["missing"]: out["status"] = "VERIFIED"
        return out
    def _expected_evidence(self, row_id):
        issued = FM.SimPredictiveIssuer(self.st).lookup(REQ_FW, self.f.ret)
        if issued is None: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_NO_ISSUANCE_HELD")
        return {"request_id": REQ_ML, "row_id": row_id, "forecast_time": self.h1ml["ELIGIBILITY_AS_OF_T"], "h1_sha": _d(_dump(self.h1ml).decode()), "generation_id": issued.result.generation_id, "dataset_binding_id": self.mlid.manifest_or_dataset_binding_id,
                "issuance_id": issued.issuance_id, "ml_binding_digest": FM.binding_digest(self.mlb), "effects": {"dataset_links": 1, "generation_issues": 1}, "qualified": False, "blockers": []}
    def consume(self, *, readback, accepted_upstream, feature_view=None, row_id="row-a", consumer_h1=None):
        """persisted + idempotent: the desk record is ensured, then the consume EFFECT runs once and its evidence is written put-if-absent; a repeat (same process or a cold one) re-verifies the stored evidence against recomputed values and the CURRENT accepted basis and REPLAYS it with no new effect"""
        if not callable(readback): raise Refusal("readback", code="SIM_ML_CONSUME_INDEPENDENT_READBACK_REQUIRED_HELD")
        if accepted_upstream is None or not callable(accepted_upstream): raise Refusal("accepted_upstream", code="SIM_ML_CONSUME_ACCEPTED_BASIS_REQUIRED_HELD")
        self.ensure_desk(); stored = self._get("consume/%s/%s" % (REQ_ML, row_id))
        if stored is not None:
            exp = self._expected_evidence(row_id)
            if {k: stored.get(k) for k in exp} != exp: raise Refusal(row_id, code="SIM_ML_COMPOSITION_CONSUME_EVIDENCE_DIFFERS_FROM_RECOMPUTED_HELD")
            rel = self.adapter().upstream_relation(MANIFEST, self.aug, readback, as_of=self.asof(), accepted_upstream=accepted_upstream)
            try: rel["expected_upstream"]()
            except Refusal as e: raise Refusal(row_id, code="SIM_ML_COMPOSITION_REPLAY_BASIS_NOT_CURRENT_HELD:" + e.code) from e
            return Result((), True, stored)
        self.f._gate("ml_consume")      # a NEW effect needs CURRENT joint authority (a replay of stored evidence above does not)
        _hook("before_consume"); z = self._consume_effect(readback=readback, accepted_upstream=accepted_upstream, feature_view=feature_view, row_id=row_id, consumer_h1=consumer_h1); _hook("after_consume")
        if z.blockers: return Result(z.blockers, False, None, z)
        ev = dict(self._expected_evidence(row_id)); self._put("consume/%s/%s" % (REQ_ML, row_id), ev); return Result((), False, ev, z)
    def _consume_effect(self, *, readback, accepted_upstream, feature_view=None, row_id="row-a", consumer_h1=None):
        """strict consume: the relation is built with the accepted-basis callback (a missing port or readback is held BEFORE any effect); the H1 is the Gateway PIN; a supplied H1 must equal it"""
        if not callable(readback): raise Refusal("readback", code="SIM_ML_CONSUME_INDEPENDENT_READBACK_REQUIRED_HELD")
        if accepted_upstream is None or not callable(accepted_upstream): raise Refusal("accepted_upstream", code="SIM_ML_CONSUME_ACCEPTED_BASIS_REQUIRED_HELD")
        if consumer_h1 is not None and dict(consumer_h1) != dict(self.h1ml): raise Refusal(REQ_ML, code="SIM_ML_CONSUME_H1_DIFFERS_FROM_THE_GATEWAY_PIN_HELD")
        try: issued = FM.SimPredictiveIssuer(self.f.issuer_store).lookup(REQ_FW, self.f.ret)      # the PERSISTED issuance, read back from the issuer role (never an in-memory attribute)
        except Refusal: issued = None
        if issued is None: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_NO_ISSUANCE_HELD")
        rel = self.adapter().upstream_relation(MANIFEST, self.aug, readback, as_of=self.asof(), accepted_upstream=accepted_upstream)
        reg, wf, dsr, auth, gid, dsid = self.registries(issued); e = self.entry; ft = self.h1ml["ELIGIBILITY_AS_OF_T"]
        gm = reg.manifest_of(gid); bind = self.mlid.manifest_or_dataset_binding_id; dh = _d("def", bytes(e.feature_id).hex(), e.feature_version, bytes(e.quant_manifest_hash).hex())
        joins = {"J1_DATASET_MANIFEST": {"binding_id": bind, "dataset_manifest_id": dsid, "dataset_manifest_hash": "h-" + dsid},
                 "J2_INCLUDED_FEATURES": [{"feature_id": bytes(e.feature_id).hex(), "feature_version": e.feature_version, "definition_hash": dh, "formula_hash": _d("formula", dh), "graph_hash": _d("graph", dh), "closure_ref": "c"}],
                 "J3_BIND_TIME_HEALTH": {"EVIDENCE_REF": self.h1ml["BOUND_HEALTH_RESOLUTION_REF"]}, "J4_GENERATION_COMPONENTS": {"manifest_id": gid, "manifest_hash": gm.manifest_hash, "components": dict(gm.components)},
                 "J5_LIFECYCLE_LEDGER": {"manifest_id": gid, "manifest_hash": gm.manifest_hash, "epoch": reg.epoch}, "J6_RESEARCH_FAMILY_EXPOSURE": {"family_ref": "fam", "ledger_ref": "l", "ledger_version": "1", "ledger_hash": "lh", "consulted_available_asof": issued.result.eligible_from - 1}}
        p = CP.MLConsumerPath(gateway=self.gw, final_store=self.fs, authority=auth, generations=reg, writer=wf, tables=RD.GTAB)
        ev = GL.EventIdentity(forecast_ts=ft, instrument_id="XAUUSD", target_horizon_id="T1", knowledge_boundary=ft)
        z = p.consume("w", DM.DatasetProvenanceManifest(dataset_manifest_id=dsid, manifest_hash="h-" + dsid, dataset_hash="dh-" + dsid, source_contracts=("SC1",), source_identities=("SRC1",), row_provenance="RP1", instrument_scope=("XAUUSD",), construction_code_version="cv1", transformation_lineage=("T1",), feed_era_id="E1"),
                      e, self.mlb, REQ_ML, row_id=row_id, generation_ref=Ref("R", b"gen", b"v", None), generation_manifest_id=gid, event=ev, request_start_ts=ft, fence=issued.result.eligible_from, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL,
                      health=HS({dsid: LN.ConsumerManifest(dsid, "ML", (e.feature_id,))}, {e.feature_id: ()}, lambda: (), ()), consumer_h1=TypedH1(self.h1ml), joins=joins, catalog_snapshot={(bytes(e.feature_id).hex(), e.feature_version): (dh, _d("formula", dh), _d("graph", dh))},
                      upstream_forecast_relation=rel, feature_view=feature_view)
        self.last = dict(reg=reg, dsr=dsr, wf=wf, auth=auth); return z
    def effects(self): return (len(self.last["dsr"]._links), len(self.last["reg"]._issued)) if hasattr(self, "last") else (0, 0)
