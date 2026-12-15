"""R90 OPT-IN SIM composition (isolated candidate package; imports NO test; no default module imports it; NOT authority; NOT a readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC).
ONE Feed, ONE Gateway: the FW outcome desk, the augmented desk, the reverse-H1 association, the persisted predictive issuance, the strict augmented adapter, the ML dataset/generation registries and the REAL `MLConsumerPath.consume` all run over the SAME Feed Gateway and final store. Every identity and time is DERIVED from the Feed's stored finals and the Gateway-pinned H1 (never from a fixture literal used as authority):
  - request/identity/binding/outcome: the Gateway final store (`identity_of`, `outcome_for`);
  - the consumer H1: the Gateway PIN of the ML identity; an omitted or differing H1 is held (the underlying pin alone is no longer a silent pass);
  - forecast time: the pinned H1 `ELIGIBILITY_AS_OF_T` (three-record agreement is enforced by the adapter);
  - generation manifest id / dataset manifest id: the issued generation id and the issued window binding id; finalization time: the issuance's own `eligible_from`.
LIMITS (stated): the registries, grants and manifests are SYNTHETIC SIM values (labels, not principals); the feature consumed here is the Feed's synthetic base feature, which has NO learned construction: the strict relation therefore REQUIRES a supplied `accepted_upstream` port reading a STORED accepted construction basis and an INDEPENDENT `readback`; without either the consume is held (never invented lineage). The accepted construction in the tests lives in a different Core/journal (its own Rig); no module relates that feature to the Feed's ML entry, and that join is the first broken connection reported in R90."""
import hashlib
from ..errors import Refusal
from ..gateway.h1_record import TypedH1
from ..ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF, augmented_desk as AD, receiver as R2
from ..fw import lanes as LN
from ..tracker.health_wiring import make_supplier as HS
from ..schema.encoding import Ref
from . import sim_fw_ml as FM, sim_assembly as A
from .sim_fixtures import fx_r50_h1_augmented as A50, fx_r28_h3 as H3, fx_boundaries as B
from .sim_fixtures import fx_r53_row_route_delivery as RD

REQ_ML, REQ_FW, MANIFEST = "ml-a", "fw-a", "ml"
NONE_, EXCL = ("ENUM", "REASON", "NONE"), ("ENUM", "REASON", "REQUIRED_DEPENDENCY_NOT_DELIVERED")

def _d(*p): return hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()

class SimFwMlConsume:
    """built from a Feed that RAN with `config={"fw_ml": <class>}`; every later step uses that Feed's own Gateway"""
    def __init__(self, feed, *, structural="pass"):
        if feed.cfg["fw_ml"] is None: raise Refusal("feed", code="SIM_ML_COMPOSITION_FEED_HAS_NO_H1_CARRIERS_HELD")
        self.f = feed; co = feed.w.o["B"][1]; self.co = co; self.gw = co.gateway; self.fs = self.gw.final_store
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
    def _pinned_h1(self, ident):
        pin = self.fs.pin_of(ident); h1 = pin[-1].get("H1") if pin and isinstance(pin[-1], dict) else None
        if not isinstance(h1, dict): raise Refusal(ident.consumer_id, code="SIM_ML_CONSUME_PINNED_H1_MISSING_HELD")
        return h1
    def issue(self):
        """the Feed's OWN issuance (its issuer store, its `_expected`), reconciled: there is no second issuer or model in this composition"""
        self.f.issue(); return self.f.issued
    def adapter(self): return FM.SimAugmentedAdapter(self.desk, self.od, self.gw, FM.SimPredictiveIssuer(self.f.issuer_store))
    def asof(self): return self.fwb.entry.event_time + 2
    def registries(self, issued):
        gid = issued.result.generation_id; dsid = self.mlid.manifest_or_dataset_binding_id; ft = self.h1ml["ELIGIBILITY_AS_OF_T"]
        reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "SIM-LABELS-NOT-PRINCIPALS"); dsr = DM.DatasetRegistry({"w"}, "SIM-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg)
        comps = tuple((n, "h-" + n + gid) for n in GL.MIN_COMPONENTS); wf.write_manifest("w1", GL.CertifiedGenerationManifest(gid, "mh-" + gid, comps, "gen-" + gid, ("XAUUSD",))); wf.finalize("f1", gid, issued.result.eligible_from, "cert")
        dsr.register("w", DM.DatasetProvenanceManifest(dataset_manifest_id=dsid, manifest_hash="h-" + dsid, dataset_hash="dh-" + dsid, source_contracts=("SC1",), source_identities=("SRC1",), row_provenance="RP1", instrument_scope=("XAUUSD",), construction_code_version="cv1", transformation_lineage=("T1",), feed_era_id="E1")); auth.declare_union("w", dsid, ())
        return reg, wf, dsr, auth, gid, dsid
    def consume(self, *, readback, accepted_upstream, feature_view=None, row_id="row-a", consumer_h1=None):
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
