"""R93 P6 OPT-IN SIM (isolated candidate package; imports NO test; no default module imports it; NOT authority; NOT a readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC).
A SEPARATE real standalone route: ML_STANDALONE consumed through the REAL `MLConsumerPath.consume` over an ML-ONLY world. It is NOT a relaxation of the augmented guard (`sim_fw_ml.SimAugmentedAdapter.resolve` still holds ML_STANDALONE: SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD) and it never touches the FW desk, the augmented adapter, the predictive issuer or an FW outcome.
  - R95: the world is built from NEUTRAL modules only. No FW package is imported or substituted at runtime (the R93 process-wide `fw_poisoned()` substitution was REMOVED: it leaked into concurrent users of the same interpreter). Isolation is proved in separate cold interpreters in which `stage_a.fw` is unimportable BEFORE startup (`tests/trk_stage_a/test_r95_isolation.py`).
  - The route runs `use(kinds=("ML",))`: one ML Gateway final only, no fabricated FW result or desk.
  - The ancestry (a pinned synthetic graph, sim_ancestry) must classify STANDALONE; WITHHELD, augmented or no source is held BEFORE the effect. The graph and its independent Pin are PASSED PER CALL (never an instance field) and are bound, with the pinned H1 and the exact row, into ONE durable request record; a replay re-checks the supplied graph/pin against it (a different pin is held, an omitted source is not a replay).
  - A fresh effect needs CURRENT joint authority under the fence (the same durable authority the Feed uses); an exact replay of the committed record is historical (zero writes, labelled).
NOT DONE / BARRIERS (named): the Feed's plan, seals, `read()`, `report()` and predictive issuance are FW+ML-bound (a standalone Feed needs a design decision on what its recorded/issued stages are: Manager); there is NO predictive provider here because ML_STANDALONE has no FW predictive readback to read: the strict provider is therefore NOT APPLICABLE and is not counted as connected; no real ancestry resolver, completeness witness or clock domain is appointed (Manager / Parent assurance)."""
from . import sim_row_check as RC
import copy, hashlib, json, threading
from ..errors import Refusal
from ..gateway.h1_record import TypedH1
from ..ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF
from ..shared import consumer_lanes as LN
from ..tracker.health_wiring import make_supplier as HS
from .sim_health_watch import HealthWatch
from ..schema.encoding import Ref
from ..storage.object_store import InMemoryObjectStore
from . import sim_fw_ml as FM, sim_assembly as A, sim_ancestry as AN, sim_authority as AU, sim_prerequisites as PQ
from .sim_fixtures import fx_r53_row_route_delivery as RD, fx_r81_fw_ml_matrix as MX
from .sim_ml_composition import NONE_, EXCL, SCHEMA as _S
from .sim_feed import STEPS, SNAP

REQ_ML, GEN = "ml-a", "GEN-STANDALONE-SYN"
SCHEMA = "sim-mlsa-effect/1"
PFX = "SIMULATION/mlsa/"
HOOKS = {}
_NULL = object()      # R94
def _hook(n):
    h = HOOKS.get(n)
    if h is not None: h()
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
def _d(*p): return hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()
class SimMlStandalone(PQ.ConnectedMixin):
    failed_source = None      # R109 (04/13): the ONE shared failed-subject source (SIM injection), set from the feed; None = the historical local empty default
    joint_strict = False      # R103: explicit strict JOINT mode
    joint_expected = None
    prereq = None      # R102: optional `sim_prerequisites.Boundary`
    def __init__(self, w, r, store, mlid, e, principal=None):
        self.w, self.r, self.st, self.mlid, self.e = w, r, store, mlid, e; PQ.install(store); self._lock = threading.RLock(); self._writes = 0
        self.gw = w.o["B"][1].gateway; self.fs = self.gw.final_store
        ids = [i for i, _ in self.fs.outcomes()]
        if principal is not None: ids = [principal(ids)]      # R112: the Feed's EXACT union proof already selected the ONE declared ML principal (children a, b are declared, not foreign); without it the historical single-ML-final rule below applies unchanged
        if any(i.consumer_id == "FW" for i in ids) or [i.consumer_id for i in ids] != ["ML"]: raise Refusal("finals", code="SIM_MLSA_WORLD_HAS_A_NON_ML_FINAL_HELD")
        self.ident = ids[0]; self.mlb = self.gw.outcome(REQ_ML, "ML")
        if self.mlb is None:      # R95: a COLD-OPENED world (the ML-only Feed's `compose`) holds the final in the durable final store, not in the Gateway's in-memory outcome map: the stored final is the same object the original read
            self.mlb = self.fs.outcome_for(self.ident); self.mlb = self.mlb.bindings[0] if hasattr(self.mlb, "bindings") else self.mlb
        if self.mlb is None: raise Refusal(REQ_ML, code="SIM_MLSA_NO_ML_FINAL_HELD")
        self.entry = self.mlb.entry
        pin = self.fs.pin_of(self.ident); self.h1 = pin[-1].get("H1") if pin and isinstance(pin[-1], dict) else None
        if not isinstance(self.h1, dict) or self.h1.get("GENERATION_AUTHORITY_CLASS") != "ML_STANDALONE": raise Refusal(REQ_ML, code="SIM_MLSA_PINNED_H1_NOT_ML_STANDALONE_HELD")
    @classmethod
    def new(cls, steps=STEPS, store=None):
        """ML-only world built from neutral modules only (R95: no FW package is imported or substituted; the cold-interpreter tests block `stage_a.fw` before startup)"""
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
        try: v = json.loads(got[0]); return _NULL if v is None else v      # a stored JSON null is a PRESENT but invalid record, never an absent one
        except ValueError as e: raise Refusal(key, code="SIM_MLSA_RECORD_MALFORMED_HELD") from e
    def _gate(self):
        ev, problems = self.w.auth.effect_state()
        if problems: raise Refusal("ml_standalone", code=problems[0])
        return ev
    # ---- ancestry: passed per call, classified, bound ----
    EXPECTED_KEYS = ("subject", "version", "dataset", "generation")
    strict_integrated = False      # R98: opt-in strict integrated simulation (set by the integrated entry): every applicable learned link needs evidence and the pin must be independently carried
    def _ancestry(self, ancestry, expected=None):
        if ancestry is None: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_SOURCE_REQUIRED_HELD")      # a standalone use is never assumed clean
        if callable(ancestry):      # R98: an AUTHORITATIVE source is read afresh at every use (deep copies); loss is a hold
            try: ancestry = ancestry()
            except Exception as e: raise Refusal("ancestry", code="SIM_MLSA_ANCESTRY_SOURCE_LOST_HELD") from e
        try: g, pin = ancestry
        except Exception as e: raise Refusal("ancestry", code="SIM_MLSA_ANCESTRY_SOURCE_MALFORMED_HELD") from e
        cls, why, ev = AN.classify(g, pin)
        if cls != AN.STANDALONE: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_HELD:" + cls + ":" + ",".join(why or ["CLASS_NOT_STANDALONE"])[:160])
        # R94: a self-consistent graph with its OWN pin is not THIS row's ancestry. The subject's version is bound to the WORLD's actual feature version (never to the graph), and an independently held `expected` (subject / version / dataset / generation) is compared with the graph's nodes.
        sub = g.nodes.get(g.subject)
        if sub is None or sub[0] != "FEATURE" or sub[1] != str(self.entry.feature_version): raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD")
        if expected is not None:
            if type(expected) is not dict or set(expected) - set(self.EXPECTED_KEYS) or any(type(v) is not str for v in expected.values()): raise Refusal("expected", code="SIM_MLSA_EXPECTED_BINDING_MALFORMED_HELD")
            kinds = {"dataset": "DATASET", "generation": "GENERATION"}
            if "subject" in expected and g.subject != expected["subject"]: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_SUBJECT_NOT_THE_EXPECTED_HELD")
            if "version" in expected and sub[1] != expected["version"]: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_VERSION_NOT_THE_EXPECTED_HELD")
            for k, kind in kinds.items():
                if k in expected and not any(v[0] == kind and v[1] == expected[k] for v in g.nodes.values()): raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_" + k.upper() + "_NOT_IN_THE_GRAPH_HELD")
        want = self.world_identity()      # R95: the REQUIRED binding is derived from THIS world's actual feature / dataset / generation, never from the graph, a self-pin or an optional `expected`
        if sub[1] != want["version"] or g.subject != want["subject"]: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD")
        why = AN.world_problem(g, want)      # R96: bound on the subject's CONTENT closure (see sim_ancestry.world_problem)
        if why: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_" + why + "_HELD")
        if self.strict_integrated:
            bad = AN.integrated_problems(g, pin)
            if bad: raise Refusal(REQ_ML, code="SIM_MLSA_ANCESTRY_INTEGRATED_HELD:" + ",".join(bad)[:160])
        out = {"class": cls, "graph": ev["graph"], "pin": pin.digest, "subject": g.subject}
        if self.strict_integrated: out["integrated"] = AN.integrated_evidence(g, pin)      # R100 item 14: the strict ISSUANCE evidence is part of the digested, frozen request at the actual standalone consumer too (it used to be written only by the composition)
        return out
    def _take_fence(self, ancestry):
        """R99 item 11: a STRICT integrated run needs a FENCED (versioned) authoritative ancestry source (its token); an unfenced source returns None (only the strict integrated ENTRY refuses it), a lost source is a hold. Non-strict runs take no token."""
        if ancestry is None or not self.strict_integrated: return None
        try: t = AN.source_token(ancestry)
        except LookupError as e: raise Refusal("ancestry", code="SIM_MLSA_ANCESTRY_SOURCE_LOST_HELD") from e
        return t
    def _watch(self, supplier, prefix):
        self._hw = HealthWatch(supplier, prefix); return self._hw
    def _probe_health(self):
        reg, wf, dsr, auth, dsid = self._registries(); e = self.entry
        w = HealthWatch(HS({dsid: LN.ConsumerManifest(dsid, "ML", (e.feature_id,))}, {e.feature_id: ()}, (self.failed_source or (lambda: ())), ()), "SIM_MLSA"); w.decide(dsid, "ML", e); return w
    def _watch_probe(self):
        self._hw = self._probe_health(); return self._hw
    def current_eligible(self):
        """R105 item 1: Health and the joint approval are ONE decision: both are read twice (joint rows from one snapshot each time, with their versions); a difference between the reads is HELD:TORN_DECISION (R104 read Health, then the joint rows, so a state in which no instant was jointly valid returned eligible)"""
        (h, (j, v)), stable = self._stable_read(lambda: (self.health_current(), self._joint_read()))
        if not stable: return False, {"health": h, "joint": "HELD:TORN_DECISION"}
        return (h == "ELIGIBLE" or h == "OK" or h is True) and j in (("ELIGIBLE",) if self.connected else ("ELIGIBLE", "LEGACY_ABSENT")), {"health": h, "joint": j}      # R104: a connected object never accepts LEGACY_ABSENT
    def health_current(self):
        try: hw = getattr(self, "_hw", None) or self._probe_health(); return hw.current()
        except Refusal as e: return "HELD:" + e.code
        except Exception as e: return "UNKNOWN:" + type(e).__name__
    def world_identity(self):
        """the independently derived identity an ancestry must carry for THIS world's row: feature id (hex), feature version, dataset binding id, generation id (R95; the world's own values, not a caller's)"""
        return {"subject": bytes(self.entry.feature_id).hex(), "version": str(self.entry.feature_version), "dataset": self.mlid.manifest_or_dataset_binding_id, "generation": GEN}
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
        z = p.consume("w", DM.DatasetProvenanceManifest(dataset_manifest_id=dsid, manifest_hash="h-" + dsid, dataset_hash="dh-" + dsid, source_contracts=("SC1",), source_identities=("SRC1",), row_provenance="RP1", instrument_scope=("XAUUSD",), construction_code_version="cv1", transformation_lineage=("T1",), feed_era_id="E1"),
                         e, self.mlb, REQ_ML, row_id=row_id, generation_ref=Ref("R", b"gen", b"v", None), generation_manifest_id=GEN, event=ev, request_start_ts=ft, fence=elig, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL,
                         health=self._watch(HS({dsid: LN.ConsumerManifest(dsid, "ML", (e.feature_id,))}, {e.feature_id: ()}, (self.failed_source or (lambda: ())), ()), "SIM_MLSA"), consumer_h1=TypedH1(self.h1), joins=joins, catalog_snapshot={(bytes(e.feature_id).hex(), e.feature_version): (dh, _d("formula", dh), _d("graph", dh))},
                         upstream_forecast_relation=None, feature_view=None)
        if not z.blockers and z.row is not None:      # R107 item 12: the ACTUAL returned row against an independent expectation, before any adoption or write (inline: no new traced call edge on a clean run; the typed field list comes from sim_row_check only on failure)
            _r = z.row; _got = (_r.row_id, _r.generation_binding_ref, _r.row_eligibility_reason, _r.row_exclusion_reason, _r.bindings, _r.absence_applied); _exp = (row_id, Ref("R", b"gen", b"v", None), NONE_, None, (self.mlb,), ())
            if _got != _exp or repr(_got) != repr(_exp): RC.require(_r, dict(zip(RC.FIELDS, _exp)), "SIM_MLSA_FINAL_ROW_DIFFERS_FROM_EXPECTED_HELD"); raise Refusal("row", code="SIM_MLSA_FINAL_ROW_DIFFERS_FROM_EXPECTED_HELD:UNSPECIFIED")
        return z
    @staticmethod
    def _shape(rec):
        """R94: the stored record's SHAPE (type-checked before any field is trusted); -> problems"""
        if type(rec) is not dict: return ["RECORD_NOT_AN_OBJECT"]
        pr = []; rq = rec.get("request"); au = rec.get("authority")
        if type(rq) is not dict or type(rq.get("row_id")) is not str or type(rq.get("ancestry")) is not dict: pr.append("REQUEST_MISSING_OR_MALFORMED")
        if not (type(au) is list and len(au) == 2 and type(au[0]) is int and type(au[0]) is not bool and au[0] >= 1 and type(au[1]) is str and len(au[1]) == 64 and all(c in "0123456789abcdef" for c in au[1]) and au[1] != "0" * 64): pr.append("AUTHORITY_EVIDENCE_MALFORMED")
        return pr
    def read(self):
        """PURE read of the durable record: status VERIFIED / ABSENT / INCONSISTENT; never checks CURRENT authority (labelled)"""
        ident, body = self.identity()
        try: rec = self._load(self._k(ident))
        except Refusal as e: return {"status": "INVALID", "effects": 0, "problems": [e.code]}      # R94: a malformed record is a typed status, never an exception
        if rec is None: return {"status": "ABSENT", "effects": 0}
        pr = self._shape(rec)
        if pr: return {"status": "INVALID", "effects": 0, "problems": pr}
        try: ep = AU.DurableAuthority.eligibility_at(self.astore, rec["authority"][0], rec["authority"][1])      # R94: the recorded epoch must be a member of the durable log and eligible then
        except Exception as e: return {"status": "INVALID", "effects": 0, "problems": ["AUTHORITY_EPOCH_UNREADABLE_" + type(e).__name__]}
        if ep: return {"status": "INVALID", "effects": 0, "problems": ["AUTHORITY_" + str(x) for x in ep]}
        if rec.get("request_sha") != _d(_dump(rec["request"]).decode()): return {"status": "INCONSISTENT", "effects": 0, "problems": ["REQUEST_DIGEST_DIFFERS_FROM_THE_STORED_REQUEST"]}      # R94: an edited request field (e.g. row_id) no longer matches the digest written with it
        if self.strict_integrated and not AN.strict_evidence_ok(rec["request"].get("ancestry")): return {"status": "INCONSISTENT", "effects": 0, "problems": ["NO_STRICT_ENTRY_EVIDENCE"]}      # R100 item 14: a strict reader never accepts a record written without the strict entry evidence as strict history
        ok = rec.get("schema") == SCHEMA and rec.get("key") == ident and _dump(rec.get("identity")) == _dump(body) and rec.get("qualified") is False and rec.get("h1_sha") == _d(_dump(self.h1).decode()) and rec.get("row") == self._row_digest()
        return {"status": "VERIFIED" if ok else "INCONSISTENT", "effects": 1 if ok else 0, "not_checked": ["current authority", "ancestry source"], "request_sha": rec.get("request_sha"), "key": rec.get("key"), "authority": list(rec.get("authority") or ())}      # R125: the exact owning request (row id + ancestry digest), key and authority epoch are visible to the recipient
    def consume(self, *, ancestry, row_id="row-a", expected=None):
        """fresh effect (current authority under the fence) or an exact historical replay of the committed record. Everything per-call is an ARGUMENT or a local; no request field is kept on the instance."""
        if self.connected and not (self.joint_strict is True and type(self.joint_expected) in (dict, __import__("types").MappingProxyType) and type(self.prereq) in PQ._BOUNDARIES): raise Refusal("connected", code="SIM_CONNECTED_JOINT_NOT_CONFIGURED_HELD")      # R104: inline (no call: the R103 trace is unchanged); refuses before anything else
        with self._lock:
            AN.require_exclusion(ancestry, self.strict_integrated); fence0 = self._take_fence(ancestry)      # R99: the versioned token is taken BEFORE the first ancestry read of this call
            if self.strict_integrated and (ancestry is None or fence0 is None): raise Refusal("ancestry", code="SIM_MLSA_STRICT_REQUIRES_A_BOUND_FENCED_SOURCE_HELD")      # R100 item 14: see the composition; a strict standalone `lambda`/tuple used to write VERIFIED
            req_anc = self._ancestry(ancestry, expected)      # classified BEFORE any effect, whether fresh or replay
            ident, body = self.identity(); key = self._k(ident); rec = self._load(key); w0 = self._writes
            if rec is not None and not isinstance(rec, dict): raise Refusal(key, code="SIM_MLSA_RECORD_INVALID_HELD")
            if rec is not None:
                st = self.read()["status"]
                if st == "INVALID": raise Refusal(key, code="SIM_MLSA_RECORD_INVALID_HELD")      # R94: typed, zero effect, the irreversible history stays as it is
                if st != "VERIFIED": raise Refusal(key, code="SIM_MLSA_RECORD_INCONSISTENT_HELD")
                if rec["request"]["ancestry"] != req_anc or rec["request"]["row_id"] != row_id: raise Refusal(key, code="SIM_MLSA_REPLAY_REQUEST_DIFFERS_HELD")      # a changed pin or graph across recheck and replay
                return {"blockers": (), "replayed": True, "writes": 0, "basis": "HISTORICAL_RECORD_NOT_CURRENT_USE", "qualified": False}
            self._hw = None; ev = self._gate(); _hook("before_consume"); z = self._consume(row_id)
            if z.blockers: return {"blockers": tuple(z.blockers), "replayed": False, "writes": 0, "basis": "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY", "qualified": False}
            rec = {"schema": SCHEMA, "key": ident, "identity": body, "request": {"row_id": row_id, "ancestry": req_anc}, "request_sha": _d(_dump({"row_id": row_id, "ancestry": req_anc}).decode()), "authority": [ev.epoch, ev.digest], "h1_sha": _d(_dump(self.h1).decode()), "row": self._row_digest(), "qualified": False}
            with self.r.chain.hold():
                tc = self.r.ports.get("tick_check")
                if tc is not None: tc()      # R130: the SAME offers re-verified field by field INSIDE the fence, immediately before the guard and the put
                _hook("before_write")      # the harness seam: ANY activity up to the guard below
                with AN.publication_window(ancestry):      # R100 item 13: the guard AND the durable put are ONE in-process critical section with every withdrawal of a fenced source
                    ev2 = self._gate()      # R99 item 11: THE defined effect instant = this guard + the put that follows it, with NO harness callback between: authority, then the ancestry (token-bracketed, versioned), then the write
                    if (ev2.epoch, ev2.digest) != (ev.epoch, ev.digest): raise Refusal(key, code="SIM_MLSA_AUTHORITY_MOVED_BEFORE_THE_EFFECT_HELD")
                    t0 = self._take_fence(ancestry); cur = self._ancestry(ancestry, expected); t1 = self._take_fence(ancestry)
                    if cur != req_anc: raise Refusal(key, code="SIM_MLSA_ANCESTRY_MOVED_BEFORE_THE_EFFECT_HELD")
                    if t0 != fence0 or t1 != t0: raise Refusal(key, code="SIM_MLSA_ANCESTRY_FENCE_MOVED_BEFORE_THE_EFFECT_HELD")
                    (getattr(self, "_hw", None) or self._watch_probe()).recheck()      # R101 item 21: the SAME Health decision, repeated at the effect instant
                    raw = _dump(rec)
                    if not callable(getattr(self.st, "put_if_absent", None)): raise Refusal(key, code="SIM_MLSA_STORE_WITHOUT_CONDITIONAL_PUT_HELD")      # R101 item 32
                    snap = self.prereq.snapshot() if self.prereq is not None else None
                    jt = PQ.joint_freeze(self.prereq, self.joint_expected) if self.joint_strict else None      # R103
                    def cond(k):
                        if jt is not None: PQ.joint_check(self.prereq, jt, "SIM_MLSA")      # R102: evaluated INSIDE the store call at the real insertion, whatever wrapper sits in front of it
                        ev3 = self._gate()
                        if (ev3.epoch, ev3.digest) != (ev.epoch, ev.digest): raise Refusal(key, code="SIM_MLSA_AUTHORITY_MOVED_AT_THE_INSERTION_HELD")
                        if self._take_fence(ancestry) != fence0: raise Refusal(key, code="SIM_MLSA_ANCESTRY_FENCE_MOVED_AT_THE_INSERTION_HELD")
                        (getattr(self, "_hw", None) or self._watch_probe()).recheck()
                        if snap is not None: self.prereq.verify(snap, "SIM_MLSA_PREREQUISITE")
                    with AN.put_phase(ancestry), PQ.conditioned(self.st, cond, getattr(self.prereq, "lock", None)) as arm: created = self.st.put_if_absent(key, raw)
                    if not arm["ran"] and self.strict_integrated: raise Refusal(key, code="SIM_MLSA_STORE_DID_NOT_APPLY_THE_INSERTION_CONDITION_HELD")
                    if created: self._writes += 1
                got = self.st.get(key)
                if got is None or got[0] != raw: raise Refusal(key, code="SIM_MLSA_PERSISTED_RECORD_DIFFERS_HELD")
            _hook("after_write")
            return {"blockers": (), "replayed": False, "writes": self._writes - w0, "basis": "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY", "qualified": False}
