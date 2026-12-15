"""R93 P6 OPT-IN SIM (isolated candidate package; imports NO test; no default module imports it; NOT authority; NOT a readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC).
A SEPARATE real standalone route: ML_STANDALONE consumed through the REAL `MLConsumerPath.consume` over an ML-ONLY world. It is NOT a relaxation of the augmented guard (`sim_fw_ml.SimAugmentedAdapter.resolve` still holds ML_STANDALONE: SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD) and it never touches the FW desk, the augmented adapter, the predictive issuer or an FW outcome.
  - The world is built with FW services UNAVAILABLE BEFORE INITIALISATION: `fw_poisoned()` makes every FW-side class of this repository raise if it is constructed or called while the world is built, routed and consumed, and the Gateway final store is asserted to hold NO FW identity.
  - The route runs `use(kinds=("ML",))`: one ML Gateway final only, no fabricated FW result or desk.
  - The ancestry (a pinned synthetic graph, sim_ancestry) must classify STANDALONE; WITHHELD, augmented or no source is held BEFORE the effect. The graph and its independent Pin are PASSED PER CALL (never an instance field) and are bound, with the pinned H1 and the exact row, into ONE durable request record; a replay re-checks the supplied graph/pin against it (a different pin is held, an omitted source is not a replay).
  - A fresh effect needs CURRENT joint authority under the fence (the same durable authority the Feed uses); an exact replay of the committed record is historical (zero writes, labelled).
NOT DONE / BARRIERS (named): the Feed's plan, seals, `read()`, `report()` and predictive issuance are FW+ML-bound (a standalone Feed needs a design decision on what its recorded/issued stages are: Manager); there is NO predictive provider here because ML_STANDALONE has no FW predictive readback to read: the strict provider is therefore NOT APPLICABLE and is not counted as connected; no real ancestry resolver, completeness witness or clock domain is appointed (Manager / Parent assurance)."""
import contextlib, copy, hashlib, json, threading
from ..errors import Refusal
from ..gateway.h1_record import TypedH1
from ..ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF, augmented_desk as AD
from ..fw import lanes as LN
from ..tracker.health_wiring import make_supplier as HS
from ..schema.encoding import Ref
from ..storage.object_store import InMemoryObjectStore
from . import sim_fw_ml as FM, sim_assembly as A, sim_ancestry as AN, sim_authority as AU
from .sim_fixtures import fx_r50_h1_augmented as A50, fx_r53_row_route_delivery as RD, fx_r81_fw_ml_matrix as MX
from .sim_ml_composition import NONE_, EXCL, SCHEMA as _S
from .sim_feed import STEPS, SNAP

REQ_ML, GEN = "ml-a", "GEN-STANDALONE-SYN"
SCHEMA = "sim-mlsa-effect/1"
PFX = "SIMULATION/mlsa/"
HOOKS = {}
def _hook(n):
    h = HOOKS.get(n)
    if h is not None: h()
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
def _d(*p): return hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()
@contextlib.contextmanager
def fw_poisoned():
    """every FW-side class a standalone world must never touch raises FW_SERVICE_UNAVAILABLE_FOR_STANDALONE on construction or use, for the whole `with` block (restored on exit)"""
    names = [(FM, "SimPredictiveIssuer"), (FM, "SimAugmentedAdapter"), (FM, "SimForecastDecisions"), (AD, "AugmentedDesk"), (A50, "FWML")]
    saved = []
    def boom(*a, **k): raise Refusal("FW", code="FW_SERVICE_UNAVAILABLE_FOR_STANDALONE")
    for mod, n in names:
        if hasattr(mod, n): saved.append((mod, n, getattr(mod, n))); setattr(mod, n, boom)
    try: yield
    finally:
        for mod, n, v in saved: setattr(mod, n, v)
class SimMlStandalone:
    def __init__(self, w, r, store, mlid, e):
        self.w, self.r, self.st, self.mlid, self.e = w, r, store, mlid, e; self._lock = threading.RLock(); self._writes = 0
        self.gw = w.o["B"][1].gateway; self.fs = self.gw.final_store
        ids = [i for i, _ in self.fs.outcomes()]
        if any(i.consumer_id == "FW" for i in ids) or [i.consumer_id for i in ids] != ["ML"]: raise Refusal("finals", code="SIM_MLSA_WORLD_HAS_A_NON_ML_FINAL_HELD")
        self.ident = ids[0]; self.mlb = self.gw.outcome(REQ_ML, "ML"); self.entry = self.mlb.entry
        pin = self.fs.pin_of(self.ident); self.h1 = pin[-1].get("H1") if pin and isinstance(pin[-1], dict) else None
        if not isinstance(self.h1, dict) or self.h1.get("GENERATION_AUTHORITY_CLASS") != "ML_STANDALONE": raise Refusal(REQ_ML, code="SIM_MLSA_PINNED_H1_NOT_ML_STANDALONE_HELD")
    @classmethod
    def new(cls, steps=STEPS, store=None):
        """ML-only world; FW unavailable BEFORE initialisation (`fw_poisoned` is active while everything is built and routed)"""
        with fw_poisoned():
            w = A.RouteWorld(); w.setUp(); astore = InMemoryObjectStore()
            w.auth = AU.DurableAuthority.bootstrap(astore, A.B79.art(), A.B79.cart()); w.rights = w.auth.rights_port
            r = w.make("B", ledger_store=InMemoryObjectStore()); r.chain.required = (); _fw, mlid = A.window_identities("a"); e = w.o["B"][4]
            w.h1 = {"ML": FM.h1_carrier("ML", "ml-a", mlid, e, A.FENCE, authority_class="ML_STANDALONE")}      # NO "FW" carrier at all
            out = []
            for i, (bar, x, y, av, fence) in enumerate(steps):
                w.admit(bar, x, y, av); d = r.derive(fence); v, _ = r.evaluate(d); h = r.record(i, d, v); r.accept(d, v, h); r.publish(d, v, h); out.append((d, v, h))
            w.o["B"][1]._gf = lambda proj, c=w.c, rw=w.a.raws["B"]: A._gw(proj, c, rw); w.res = w.o["B"][1].recover_publication(w.o["B"][0]); w.wire("B")
            d, v, h = out[1]; sn = MX.snap(w, SNAP); r.use(d, v, 1, h, snapshot=sn, kinds=("ML",), operation="op-mlsa")
            s = cls(w, r, store if store is not None else InMemoryObjectStore(), mlid, e); s.astore = astore; return s
    # ---- identity / row ----
    def _row_digest(self):
        e = self.entry; b = getattr(e, "published_projection_bits", b"")
        return _d("row", bytes(e.feature_id).hex(), e.feature_version, bytes(e.quant_manifest_hash).hex(), e.event_time, bytes(b).hex() if isinstance(b, (bytes, bytearray)) else repr(b))
    def identity(self):
        ft = self.h1["ELIGIBILITY_AS_OF_T"]; body = {"schema": SCHEMA, "request_id": REQ_ML, "dataset": self.mlid.manifest_or_dataset_binding_id, "generation": GEN, "event": [ft, "XAUUSD", "T1"], "row": self._row_digest()}
        return _d(_dump(body).decode()), body
    def _k(self, ident): return PFX + "effect/" + ident
    def _load(self, key):
        got = self.st.get(key)
        if got is None: return None
        try: return json.loads(got[0])
        except ValueError as e: raise Refusal(key, code="SIM_MLSA_RECORD_MALFORMED_HELD") from e
    def _gate(self):
        ev, problems = self.w.auth.effect_state()
        if problems: raise Refusal("ml_standalone", code=problems[0])
        return ev
    # ---- ancestry: passed per call, classified, bound ----
    @staticmethod
    def _ancestry(ancestry):
        if ancestry is None: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_SOURCE_REQUIRED_HELD")      # a standalone use is never assumed clean
        try: g, pin = ancestry
        except Exception as e: raise Refusal("ancestry", code="SIM_MLSA_ANCESTRY_SOURCE_MALFORMED_HELD") from e
        cls, why, ev = AN.classify(g, pin)
        if cls != AN.STANDALONE: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_HELD:" + cls + ":" + ",".join(why or ["CLASS_NOT_STANDALONE"])[:160])
        return {"class": cls, "graph": ev["graph"], "pin": pin.digest, "subject": g.subject}
    def _registries(self):
        dsid = self.mlid.manifest_or_dataset_binding_id; reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "SIM-LABELS-NOT-PRINCIPALS"); dsr = DM.DatasetRegistry({"w"}, "SIM-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg)
        comps = tuple((n, "h-" + n + GEN) for n in GL.MIN_COMPONENTS); wf.write_manifest("w1", GL.CertifiedGenerationManifest(GEN, "mh-" + GEN, comps, "gen-" + GEN, ("XAUUSD",))); wf.finalize("f1", GEN, self.entry.event_time + 1, "cert")
        dsr.register("w", DM.DatasetProvenanceManifest(dataset_manifest_id=dsid, manifest_hash="h-" + dsid, dataset_hash="dh-" + dsid, source_contracts=("SC1",), source_identities=("SRC1",), row_provenance="RP1", instrument_scope=("XAUUSD",), construction_code_version="cv1", transformation_lineage=("T1",), feed_era_id="E1")); auth.declare_union("w", dsid, ())
        return reg, wf, dsr, auth, dsid
    def _consume(self, row_id="row-a"):
        """the REAL `MLConsumerPath.consume` over DISPOSABLE registries, NO upstream forecast relation (standalone has no FW predictive input)"""
        reg, wf, dsr, auth, dsid = self._registries(); e = self.entry; ft = self.h1["ELIGIBILITY_AS_OF_T"]; elig = e.event_time + 1; gm = reg.manifest_of(GEN); bind = self.mlid.manifest_or_dataset_binding_id; dh = _d("def", bytes(e.feature_id).hex(), e.feature_version, bytes(e.quant_manifest_hash).hex())
        joins = {"J1_DATASET_MANIFEST": {"binding_id": bind, "dataset_manifest_id": dsid, "dataset_manifest_hash": "h-" + dsid},
                 "J2_INCLUDED_FEATURES": [{"feature_id": bytes(e.feature_id).hex(), "feature_version": e.feature_version, "definition_hash": dh, "formula_hash": _d("formula", dh), "graph_hash": _d("graph", dh), "closure_ref": "c"}],
                 "J3_BIND_TIME_HEALTH": {"EVIDENCE_REF": self.h1["BOUND_HEALTH_RESOLUTION_REF"]}, "J4_GENERATION_COMPONENTS": {"manifest_id": GEN, "manifest_hash": gm.manifest_hash, "components": dict(gm.components)},
                 "J5_LIFECYCLE_LEDGER": {"manifest_id": GEN, "manifest_hash": gm.manifest_hash, "epoch": reg.epoch}, "J6_RESEARCH_FAMILY_EXPOSURE": {"family_ref": "fam", "ledger_ref": "l", "ledger_version": "1", "ledger_hash": "lh", "consulted_available_asof": elig - 1}}
        p = CP.MLConsumerPath(gateway=self.gw, final_store=self.fs, authority=auth, generations=reg, writer=wf, tables=RD.GTAB)
        ev = GL.EventIdentity(forecast_ts=ft, instrument_id="XAUUSD", target_horizon_id="T1", knowledge_boundary=ft)
        return p.consume("w", DM.DatasetProvenanceManifest(dataset_manifest_id=dsid, manifest_hash="h-" + dsid, dataset_hash="dh-" + dsid, source_contracts=("SC1",), source_identities=("SRC1",), row_provenance="RP1", instrument_scope=("XAUUSD",), construction_code_version="cv1", transformation_lineage=("T1",), feed_era_id="E1"),
                         e, self.mlb, REQ_ML, row_id=row_id, generation_ref=Ref("R", b"gen", b"v", None), generation_manifest_id=GEN, event=ev, request_start_ts=ft, fence=elig, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL,
                         health=HS({dsid: LN.ConsumerManifest(dsid, "ML", (e.feature_id,))}, {e.feature_id: ()}, lambda: (), ()), consumer_h1=TypedH1(self.h1), joins=joins, catalog_snapshot={(bytes(e.feature_id).hex(), e.feature_version): (dh, _d("formula", dh), _d("graph", dh))},
                         upstream_forecast_relation=None, feature_view=None)
    def read(self):
        """PURE read of the durable record: status VERIFIED / ABSENT / INCONSISTENT; never checks CURRENT authority (labelled)"""
        ident, body = self.identity(); rec = self._load(self._k(ident))
        if rec is None: return {"status": "ABSENT", "effects": 0}
        ok = rec.get("schema") == SCHEMA and rec.get("key") == ident and rec.get("identity") == body and rec.get("qualified") is False and rec.get("h1_sha") == _d(_dump(self.h1).decode()) and rec.get("row") == self._row_digest()
        return {"status": "VERIFIED" if ok else "INCONSISTENT", "effects": 1 if ok else 0, "not_checked": ["current authority", "ancestry source"]}
    def consume(self, *, ancestry, row_id="row-a"):
        """fresh effect (current authority under the fence) or an exact historical replay of the committed record. Everything per-call is an ARGUMENT or a local; no request field is kept on the instance."""
        with self._lock:
            req_anc = self._ancestry(ancestry)      # classified BEFORE any effect, whether fresh or replay
            ident, body = self.identity(); key = self._k(ident); rec = self._load(key); w0 = self._writes
            if rec is not None:
                if self.read()["status"] != "VERIFIED": raise Refusal(key, code="SIM_MLSA_RECORD_INCONSISTENT_HELD")
                if rec["request"]["ancestry"] != req_anc or rec["request"]["row_id"] != row_id: raise Refusal(key, code="SIM_MLSA_REPLAY_REQUEST_DIFFERS_HELD")      # a changed pin or graph across recheck and replay
                return {"blockers": (), "replayed": True, "writes": 0, "basis": "HISTORICAL_RECORD_NOT_CURRENT_USE", "qualified": False}
            ev = self._gate(); _hook("before_consume"); z = self._consume(row_id)
            if z.blockers: return {"blockers": tuple(z.blockers), "replayed": False, "writes": 0, "basis": "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY", "qualified": False}
            rec = {"schema": SCHEMA, "key": ident, "identity": body, "request": {"row_id": row_id, "ancestry": req_anc}, "authority": [ev.epoch, ev.digest], "h1_sha": _d(_dump(self.h1).decode()), "row": self._row_digest(), "qualified": False}
            with self.r.chain.hold():
                ev2 = self._gate()      # recheck at the effect boundary under the fence: an ABA or revocation since the staging is a hold, nothing written
                if (ev2.epoch, ev2.digest) != (ev.epoch, ev.digest): raise Refusal(key, code="SIM_MLSA_AUTHORITY_MOVED_BEFORE_THE_EFFECT_HELD")
                if self._ancestry(ancestry) != req_anc: raise Refusal(key, code="SIM_MLSA_ANCESTRY_MOVED_BEFORE_THE_EFFECT_HELD")
                _hook("before_write"); raw = _dump(rec)
                if self.st.put_if_absent(key, raw): self._writes += 1
                got = self.st.get(key)
                if got is None or got[0] != raw: raise Refusal(key, code="SIM_MLSA_PERSISTED_RECORD_DIFFERS_HELD")
            _hook("after_write")
            return {"blockers": (), "replayed": False, "writes": self._writes - w0, "basis": "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY", "qualified": False}
