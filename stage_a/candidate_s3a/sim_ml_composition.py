"""R90 OPT-IN SIM composition (isolated candidate package; imports NO test; no default module imports it; NOT authority; NOT a readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC).
ONE Feed, ONE Gateway: the FW outcome desk, the augmented desk, the reverse-H1 association, the persisted predictive issuance, the strict augmented adapter, the ML dataset/generation registries and the REAL `MLConsumerPath.consume` all run over the SAME Feed Gateway and final store. Every identity and time is DERIVED from the Feed's stored finals and the Gateway-pinned H1 (never from a fixture literal used as authority):
  - request/identity/binding/outcome: the Gateway final store (`identity_of`, `outcome_for`);
  - the consumer H1: the Gateway PIN of the ML identity; an omitted or differing H1 is held (the underlying pin alone is no longer a silent pass);
  - forecast time: the pinned H1 `ELIGIBILITY_AS_OF_T` (three-record agreement is enforced by the adapter);
  - generation manifest id / dataset manifest id: the issued generation id and the issued window binding id; finalization time: the issuance's own `eligible_from`.
LIMITS (stated): the registries, grants and manifests are SYNTHETIC SIM values (labels, not principals); the feature consumed here is the Feed's synthetic base feature, which has NO learned construction: the strict relation therefore REQUIRES a supplied `accepted_upstream` port reading a STORED accepted construction basis and an INDEPENDENT `readback`; without either the consume is held (never invented lineage). The accepted construction in the tests lives in a different Core/journal (its own Rig); no module relates that feature to the Feed's ML entry, and that join is the first broken connection reported in R90."""
from . import sim_row_check as RC
import contextlib, copy, dataclasses, hashlib, json, types
from ..errors import Refusal
from ..gateway.h1_record import TypedH1
from ..ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF, augmented_desk as AD, receiver as R2
from ..shared import consumer_lanes as LN
from ..tracker.health_wiring import make_supplier as HS
from .sim_health_watch import HealthWatch
from ..schema.encoding import Ref
from . import sim_fw_ml as FM, sim_assembly as A, sim_ancestry as AN, sim_prerequisites as PQ
from .sim_fixtures import fx_r50_h1_augmented as A50, fx_r28_h3 as H3, fx_boundaries as B
from .sim_fixtures import fx_r53_row_route_delivery as RD, fx_r81_fw_ml_matrix as A_MX
from .sim_feed import SNAP

REQ_ML, REQ_FW, MANIFEST = "ml-a", "fw-a", "ml"
def _pv():
    from . import sim_provider as PV; return PV
def _fence(readback): return readback.use_fence() if _pv().is_strict(readback) else contextlib.nullcontext()      # R96: a strict provider's ledger fence is held from the strict read through the commit; a plain callable has none (it cannot be fenced and is never treated as strict)
HOOKS = {}      # test seam (named cut points); empty in production use
def _hook(name):
    h = HOOKS.get(name)
    if h is not None: h()
PFX = "SIMULATION/fwml/"
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
def _tsame(a, b):
    """R118 (item 3): TYPED recursive equality (60 != 60.0, 0 != False): a pin is the exact typed value, never a Python-equal one"""
    if type(a) is not type(b): return False
    if type(a) is dict:
        if set(a) != set(b): return False
        for k in a:
            if not _tsame(a[k], b[k]): return False
        return True
    if type(a) in (list, tuple):
        if len(a) != len(b): return False
        for x, y in zip(a, b):
            if not _tsame(x, y): return False
        return True
    return a == b

class Result:
    """what `consume` returns: the consumer's blockers and `qualified` (always False), whether this call REPLAYED a committed record (no new effect), the record itself and the exact number of durable writes this call made"""
    def __init__(self, blockers, replayed, evidence, raw=None, writes=0):
        self.blockers, self.qualified, self.replayed, self.evidence, self.raw, self.writes = tuple(blockers), False, replayed, evidence, raw, writes
        self.basis = "HISTORICAL_RECORD_NOT_CURRENT_USE" if replayed else "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY"      # R93 P1: an exact replay of a COMMITTED request is history only; it is never a current-use grant and carries this label
SCHEMA = "sim-fwml-effect/1"
def _canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), default=repr)
NONE_, EXCL = ("ENUM", "REASON", "NONE"), ("ENUM", "REASON", "REQUIRED_DEPENDENCY_NOT_DELIVERED")

def _d(*p): return hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()

class SimFwMlConsume(PQ.ConnectedMixin):
    failed_source = None      # R109 (04/13): the ONE shared failed-subject source (SIM injection), set from the feed; None = the historical local empty default
    joint_strict = False      # R103: explicit strict JOINT mode (the exact typed boundary set, expected identities supplied OUTSIDE it)
    joint_expected = None
    prereq = None      # R102: an optional `sim_prerequisites.Boundary` of separately injectable versioned inputs, compared AT THE INSERTION
    """built from a Feed that RAN with `config={"fw_ml": <class>}`; every later step uses that Feed's own Gateway"""
    def __init__(self, feed, *, structural="pass"):
        if feed.cfg["fw_ml"] is None: raise Refusal("feed", code="SIM_ML_COMPOSITION_FEED_HAS_NO_H1_CARRIERS_HELD")
        self.f = feed; self.failed_source = feed.failed_source; co = feed.w.o["B"][1]; self.co = co; self.gw = co.gateway; self.fs = self.gw.final_store; self.st = feed.issuer_store; PQ.install(self.st); self.dec = FM.SimForecastDecisions(self.st)      # ONE durable role (the issuer role) holds the issuance, the decision records, the desk record and the consume evidence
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
    # ---- durable evidence: the issuer role; put-if-absent, first writer wins ----
    def _put(self, key, body, cond=None):
        raw = _dump(body)
        if not callable(getattr(self.st, "put_if_absent", None)): raise Refusal(key, code="SIM_ML_COMPOSITION_STORE_WITHOUT_CONDITIONAL_PUT_HELD")      # R101 item 32: no conditional put, no effect
        if cond is None:
            with AN.put_phase(getattr(self, "_anc", None)): created = self.st.put_if_absent(key, raw)
        else:      # R102: the effect puts compare ALL prerequisites AT THE INSERTION, inside the store call, whatever wrapper sits in front of it
            with AN.put_phase(getattr(self, "_anc", None)), PQ.conditioned(self.st, cond, getattr(getattr(self, "prereq", None), "lock", None)) as arm: created = self.st.put_if_absent(key, raw)
            if not arm["ran"] and self.strict_integrated: raise Refusal(key, code="SIM_ML_COMPOSITION_STORE_DID_NOT_APPLY_THE_INSERTION_CONDITION_HELD")      # a foreign store replaced the layer: no success is reported (named limit: detected after the put)
        got = self.st.get(key)
        if got is None or got[0] != raw: raise Refusal(key, code="SIM_ML_COMPOSITION_PERSISTED_RECORD_DIFFERS_HELD")      # a different record already stands: never overwritten, never accepted
        if created: self._writes += 1      # `writes` counts NEW durable records only (an idempotent identical put is not a write)
    def _load(self, key):
        got = self.st.get(key)
        if got is None: return None
        try: return json.loads(got[0])
        except ValueError as e: raise Refusal(key, code="SIM_ML_COMPOSITION_PERSISTED_RECORD_MALFORMED_HELD") from e
    _writes = 0
    def desk_record(self):
        """what the desk, the association and the H1 carriers ARE for this history, recomputed from the Gateway pins and the Feed's own predictive result (never read back from the record under test)"""
        pr = self.f._expected()[0]; rj = pr.to_json()
        return {"fw_request_id": REQ_FW, "return_id": self.f.ret, "manifest": MANIFEST, "association": {"manifest": MANIFEST, "identity": [self.mlid.consumer_id, self.mlid.manifest_or_dataset_binding_id, self.mlid.scope, self.mlid.window_fence_id], "h1_sha": _d(_dump(self.h1ml).decode())},
                "h1_fw_sha": _d(_dump(self.h1fw).decode()), "refs": {k: rj[k] for k in ("lineage_ref", "uncertainty_ref", "ood_ref", "dependency_interval_ref", "generation_identity_ref", "research_exposure_ref", "support_ref")}, "fw_binding_digest": FM.binding_digest(self.fwb), "ml_binding_digest": FM.binding_digest(self.mlb)}
    def _issued(self):
        try: issued = FM.SimPredictiveIssuer(self.st).lookup(REQ_FW, self.f.ret)
        except Refusal: issued = None
        if issued is None: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_NO_ISSUANCE_HELD")
        return issued
    def _row_digest(self):
        e = self.entry; b = getattr(e, "published_projection_bits", b"")
        return _d("row", bytes(e.feature_id).hex(), e.feature_version, bytes(e.quant_manifest_hash).hex(), e.event_time, bytes(b).hex() if isinstance(b, (bytes, bytearray)) else repr(b))
    def identity(self, issued=None):
        """the idempotency identity of the EFFECT: derived from the ACTUAL row content, dataset, generation, event and operation (never from the caller's row label)"""
        issued = issued or self._issued(); ft = self.h1ml["ELIGIBILITY_AS_OF_T"]
        body = {"schema": SCHEMA, "op": self.f.op, "request_id": REQ_ML, "dataset": self.mlid.manifest_or_dataset_binding_id, "generation": issued.result.generation_id, "event": [ft, "XAUUSD", "T1"], "row": self._row_digest()}
        return _d(_dump(body).decode()), body
    def _k(self, ident, part): return PFX + "effect/" + ident + "/" + part
    def construction(self):
        """the accepted construction of the feature the Feed delivers (None for the neutral base7), read through a DIRECT read-only handle over the Feed's own rows store, anchored to the INDEPENDENT ledger"""
        if self.f.cfg["learned"] is None: return None
        from . import sim_learned as LN
        c = LN.read_construction(self.f.stores()["rows"], self.f.w.o["B"][0], self.f.anchors)
        if c.wire_feature_id != bytes(self.entry.feature_id).hex() or c.symbol != LN.SYMBOL: raise Refusal(c.symbol, code="SIM_ML_CONSUME_CONSTRUCTION_NOT_THE_DELIVERED_FEATURE_HELD")
        return c
    def learned_basis(self):
        """a SIM-OWNED accepted-basis port for a learned Feed: reads the STORED accepted construction through a read-only handle (no caller callback)"""
        def port():
            c = self.construction()
            if c is None: raise Refusal("construction", code="SIM_ML_CONSUME_FEED_HAS_NO_LEARNED_CONSTRUCTION_HELD")
            return tuple(c.upstream)
        return port
    def _basis(self, port):
        try: v = port()
        except Refusal: raise
        except Exception as e: raise Refusal("accepted_upstream", code="SIM_ML_CONSUME_ACCEPTED_BASIS_RAISED_HELD") from e
        if not (type(v) in (tuple, list) and len(v) == 2 and all(type(x) is str and x for x in v)): raise Refusal("accepted_upstream", code="SIM_ML_CONSUME_ACCEPTED_BASIS_UNKNOWN_HELD")
        return tuple(v)
    def _event(self):
        ft = self.h1ml["ELIGIBILITY_AS_OF_T"]; return GL.EventIdentity(forecast_ts=ft, instrument_id="XAUUSD", target_horizon_id="T1", knowledge_boundary=ft)
    DEC_KEYS = ("authority", "issuance_id", "generation_id", "eligible_from", "forecast_time", "event_time", "h1_sha", "h1_fw_sha", "ml_binding_digest", "fw_binding_digest", "accepted", "issued_pair", "construction", "basis_source", "dataset", "row")
    def _decision(self, issued, accepted, *, authority=True):
        """the immutable decision snapshot: every SIM-owned fact the adoption depends on; compared AGAIN, field by field, at the adoption point"""
        ev = None
        if authority:
            ev, problems = self.f.w.auth.effect_state()
            if problems: raise Refusal("ml_consume", code=problems[0])
        con = self.construction(); ft = self.h1ml["ELIGIBILITY_AS_OF_T"]; res = self.adapter().resolve(MANIFEST, self.aug, as_of=self.asof())
        if con is not None:
            if tuple(con.upstream) != tuple(accepted): raise Refusal("accepted_upstream", code="SIM_ML_CONSUME_ACCEPTED_BASIS_DIFFERS_FROM_THE_STORED_CONSTRUCTION_HELD")
            from . import sim_learned as LN
            bad = LN.causality_problems(con, feature_event_time=self.entry.event_time, forecast_time=ft, result_eligible_from=issued.result.eligible_from)
            if bad: raise Refusal(bad[0], code="SIM_ML_CONSUME_CONSTRUCTION_CAUSALITY_HELD:" + bad[0])
        return {"authority": [ev.epoch, ev.digest] if ev is not None else None, "issuance_id": issued.issuance_id, "generation_id": issued.result.generation_id, "eligible_from": issued.result.eligible_from, "forecast_time": ft, "event_time": self.entry.event_time, "h1_sha": _d(_dump(self.h1ml).decode()), "h1_fw_sha": _d(_dump(self.h1fw).decode()),
                "ml_binding_digest": FM.binding_digest(self.mlb), "fw_binding_digest": FM.binding_digest(self.fwb), "accepted": list(accepted), "issued_pair": [res.model_id, res.generation_id], "construction": None if con is None else con.as_dict(),
                "basis_source": "STORED_ACCEPTED_CONSTRUCTION" if con is not None else "CALLER_SUPPLIED_NOT_BOUND_TO_A_STORED_CONSTRUCTION", "dataset": self.mlid.manifest_or_dataset_binding_id, "row": self._row_digest()}
    def _expected_effects(self, issued):
        gid = issued.result.generation_id; dsid = self.mlid.manifest_or_dataset_binding_id; ft = self.h1ml["ELIGIBILITY_AS_OF_T"]
        reg = self.registries(issued)[0]; gm = reg.manifest_of(gid)      # R120 (item 3): the HISTORICAL issuance snapshot (manifest hash, generation identity, ledger epoch at the snapshot, request start) is RECOMPUTED from the same disposable registries the real consume uses; before R120 only the types of the last two and none of the first two values were compared, so an altered stored snapshot was committed and used
        return {"links": [[dsid, self.mlid.manifest_or_dataset_binding_id]], "issues": [{"request_id": REQ_ML, "forecast_ts": ft, "instrument_id": "XAUUSD", "target_horizon_id": "T1", "manifest_id": gid, "manifest_hash": gm.manifest_hash, "generation_id": gm.generation_id, "epoch_at_snapshot": reg.epoch, "request_start_ts": ft}]}
    def _effects_match(self, eff, exp):
        if not (type(eff) is dict and set(eff) == {"links", "issues"} and type(eff["links"]) is list and type(eff["issues"]) is list): return False
        if eff["links"] != exp["links"] or len(eff["issues"]) != len(exp["issues"]): return False
        want = {"request_id", "forecast_ts", "instrument_id", "target_horizon_id", "manifest_id", "manifest_hash", "generation_id", "epoch_at_snapshot", "request_start_ts"}
        return all(type(i) is dict and set(i) == want and all(i[k] == e[k] and type(i[k]) is type(e[k]) for k in e) and type(i["epoch_at_snapshot"]) is int and type(i["request_start_ts"]) is int for i, e in zip(eff["issues"], exp["issues"]))
    @staticmethod
    def _snap(k, v):
        ev = v.event; return {"request_id": k, "forecast_ts": ev.forecast_ts, "instrument_id": ev.instrument_id, "target_horizon_id": ev.target_horizon_id, "manifest_id": v.manifest_id, "manifest_hash": v.manifest_hash, "generation_id": v.generation_id, "epoch_at_snapshot": v.epoch_at_snapshot, "request_start_ts": v.request_start_ts}
    def _prepared(self, reg, dsr): return {"links": sorted([k, v] for k, v in dsr._links.items()), "issues": [self._snap(k, v) for k, v in sorted(reg._issued.items())]}
    def _request(self, row_id, feature_view, calls, accepted):
        return {"row_id": row_id, "view": _d(_canon(feature_view)), "h1_sha": _d(_dump(self.h1ml).decode()), "readback_args": list(calls[0][0]), "readback_digest": calls[0][1], "accepted": list(accepted)}
    strict_integrated = False      # R98: opt-in (see sim_integrated.StrictIntegrated); default False keeps the older optional demonstrations unchanged and labelled PARTIAL
    require_ancestry_when_strict = False      # R97: opt-in; set True by an integrated strict run. Default False keeps the R92-R96 optional demonstrations unchanged (labelled PARTIAL in the R97 closeout)
    def _ancestry_check(self, ancestry):
        """R92 B: classify the pinned synthetic ancestry graph and require it to match the Feed's configured consumer class. WITHHELD / mismatch is held BEFORE both effects. -> the evidence bound into the durable request, or None when no ancestry source was supplied (the pre-R92 behaviour)."""
        if ancestry is None: return None
        from . import sim_ancestry as AN
        if callable(ancestry):      # R98: an AUTHORITATIVE source is read afresh at EVERY check (deep copies): a caller's detached copy cannot change it, and its loss is a hold
            try: ancestry = ancestry()
            except Exception as e: raise Refusal("ancestry", code="SIM_ML_CONSUME_ANCESTRY_SOURCE_LOST_HELD") from e
        try: g, pin = ancestry
        except Exception as e: raise Refusal("ancestry", code="SIM_ML_CONSUME_ANCESTRY_SOURCE_MALFORMED_HELD") from e
        cls, why, ev = AN.classify(g, pin); want = {"ML_STANDALONE": AN.STANDALONE, "ML_FW_AUGMENTED": AN.AUGMENTED}[self.f.cfg["fw_ml"]]
        if cls != want: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_ANCESTRY_HELD:" + cls + ":" + ",".join(why or ["CLASS_NOT_THE_FEEDS"])[:160])
        wid = {"subject": bytes(self.entry.feature_id).hex(), "version": str(self.entry.feature_version), "dataset": self.mlid.manifest_or_dataset_binding_id, "generation": self._issued().result.generation_id}      # R96: the REQUIRED binding is THIS world's own identity (never the graph's, a self-pin's or a callback's)
        bad = AN.world_problem(g, wid)
        if bad: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_ANCESTRY_WORLD_HELD:" + bad)
        if self.strict_integrated:      # R98: strict integrated simulation: evidence for every applicable learned link; an independently carried pin
            ib = AN.integrated_problems(g, pin)
            if ib: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_ANCESTRY_INTEGRATED_HELD:" + ",".join(ib)[:160])
        out = {"class": cls, "graph": ev["graph"], "pin": pin.digest, "subject": g.subject}
        if self.strict_integrated: out["integrated"] = AN.integrated_evidence(g, pin)      # R99 item 12: the strict entry evidence is part of the digested, frozen request
        return out
    def _governed(self, r, ev, readback):
        """R96: a CLAIM of strictness (the attribute) only TIGHTENS the field check (all governed fields required); it never earns the strict status (the type does: fence, `provider_strict`, no downgrade). R92 A: the governed fields of the readback are checked BEFORE any effect (see sim_provider). A strict provider must supply ALL of them; a plain callable only the core five (the R56 relation reads those) but nothing it adds may be wrong or unknown."""
        from . import sim_provider as PV
        con = self.construction(); probs, ext = PV.check_governed(r, event=ev, construction=con, require_all=(PV.is_strict(readback) or bool(getattr(readback, "strict_governed", False))), clock_domain=PV.SYN_CLOCK)
        if probs: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_READBACK_GOVERNED_FIELD_HELD:" + ",".join(probs)[:200])
        return ext
    def _stage(self, *, readback, accepted, feature_view, row_id):
        """the REAL consume on DISPOSABLE registries (nothing visible); every readback answer is captured"""
        calls = []; self._held_by_readback = None; self._ext = ""
        def cap(fid, ver, ev):
            try: r = readback(fid, ver, ev); self._ext = self._governed(r, ev, readback)
            except Refusal as e: self._held_by_readback = e; raise      # the R56 relation turns a raised readback into a blocker: the TYPED reason is kept and re-raised after staging
            calls.append(((fid, ver), _d(_canon(r)))); return copy.deepcopy(r)
        z = self._consume_effect(readback=cap, accepted_upstream=lambda: accepted, feature_view=feature_view, row_id=row_id)
        if self._held_by_readback is not None: raise self._held_by_readback
        return z, calls
    def consume(self, *, readback, accepted_upstream, feature_view=None, row_id="row-a", consumer_h1=None, ancestry=None):
        """fresh effect OR strict retry of the SAME frozen request. fresh: decision snapshot -> disposable staging of the REAL consume -> ONE adoption section (callbacks first, then SIM-owned rechecks, then the writes). A refusal anywhere leaves the durable state byte-identical. Historical, side-effect-free reading is `read()`/`observe()`, never this call"""
        if self.connected and not (self.joint_strict is True and type(self.joint_expected) in (dict, __import__("types").MappingProxyType) and type(self.prereq) in PQ._BOUNDARIES): raise Refusal("connected", code="SIM_CONNECTED_JOINT_NOT_CONFIGURED_HELD")      # R104: inline (no call: the R103 trace is unchanged); refuses before anything else
        if not callable(readback): raise Refusal("readback", code="SIM_ML_CONSUME_INDEPENDENT_READBACK_REQUIRED_HELD")
        if accepted_upstream is None or not callable(accepted_upstream): raise Refusal("accepted_upstream", code="SIM_ML_CONSUME_ACCEPTED_BASIS_REQUIRED_HELD")
        if type(row_id) is not str or not row_id: raise Refusal("row_id", code="SIM_ML_CONSUME_ROW_ID_MALFORMED_HELD")
        if readback is accepted_upstream or (getattr(readback, "__self__", None) is not None and getattr(readback, "__self__", None) is getattr(accepted_upstream, "__self__", 0)): raise Refusal("readback", code="SIM_ML_CONSUME_READBACK_NOT_INDEPENDENT_HELD")
        if consumer_h1 is not None and not _tsame(dict(consumer_h1), dict(self.h1ml)): raise Refusal(REQ_ML, code="SIM_ML_CONSUME_H1_DIFFERS_FROM_THE_GATEWAY_PIN_HELD")
        self._hw = None; w0 = self._writes; issued = self._issued(); ident, _ = self.identity(issued); pre = self._load(self._k(ident, "prepared")); com = self._load(self._k(ident, "commit"))
        for k in self.st._d:
            if k.startswith(PFX) and k != PFX + "desk" and k.split("/")[3:4] != [ident]: raise Refusal(k, code="SIM_ML_COMPOSITION_FOREIGN_OR_RENAMED_KEY_HELD")      # a record that is not this identity is never ignored and never answered by a fresh pair
        AN.require_exclusion(ancestry, self.strict_integrated); self._anc = ancestry; self._anc_fence = self._take_fence(ancestry)      # R99: the fence token of a strict integrated run is taken BEFORE the first ancestry read of this call
        if self.strict_integrated and (ancestry is None or self._anc_fence is None): raise Refusal("ancestry", code="SIM_ML_CONSUME_STRICT_REQUIRES_A_BOUND_FENCED_SOURCE_HELD")      # R100 item 14: a STRICT consumer needs the bound, versioned authoritative source ITSELF (independent of `require_ancestry_when_strict` and of the provider type); a plain callable / tuple / lambda over a source is unfenced and is never strict (the optional routes stay PARTIAL)
        # R92 B: the SIM ancestry source (opt-in) for this call: a fresh effect classifies it, a retry re-checks it against the frozen request
        if pre is not None or com is not None: return self._retry(ident, issued, pre, com, readback, accepted_upstream, feature_view, row_id, w0)
        ev0 = self.f._gate("ml_consume"); accepted = self._basis(accepted_upstream); dec = self._decision(issued, accepted)
        _hook("before_consume"); z, calls = self._stage(readback=readback, accepted=accepted, feature_view=feature_view, row_id=row_id)
        if z.blockers: return Result(z.blockers, False, None, z)
        if not calls: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_READBACK_NOT_CONSULTED_HELD")
        if len({c[1] for c in calls}) != 1: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_READBACK_UNSTABLE_HELD")
        prep = self._prepared(self.last["reg"], self.last["dsr"]); req = self._request(row_id, feature_view, calls, accepted)
        anc = self._ancestry_check(ancestry)
        if anc is None and self.require_ancestry_when_strict and _pv().is_strict(readback): raise Refusal("ancestry", code="SIM_ML_CONSUME_ANCESTRY_REQUIRED_FOR_A_STRICT_RUN_HELD")      # R97: a STRICT integrated run requires ancestry evidence (opt-in per composition; the older optional demonstrations stay PARTIAL)
        if anc is not None: req["ancestry"] = anc
        if _pv().is_strict(readback): req["provider_strict"] = True      # R94: a request made through a STRICT provider is never retried through a plain callable (downgrade) and its provider identity is in the digested extension fields (substitution)
        if self._ext: req["governed_ext"] = self._ext      # R92 A: the digest of the documented extension (X_) fields is bound into the durable request; they are never read as governed
        if not self._effects_match(prep, self._expected_effects(issued)): raise Refusal(REQ_ML, code="SIM_ML_CONSUME_EFFECTS_DIFFER_FROM_THE_RECOMPUTED_IDENTITY_HELD")
        rec = {"schema": SCHEMA, "key": ident, "identity": self.identity(issued)[1], "request": req, "decision": dec, "desk": self.desk_record(), "effects": prep, "qualified": False, "blockers": []}
        with _fence(readback), self.f.r.chain.hold():
            self._recheck(dec, accepted_upstream, readback, req, issued, strict_authority=True); _hook("before_adopt")
            with AN.publication_window(self._anc):      # R100 item 13: the in-process exclusion with every withdrawal of a fenced source from the guard THROUGH the durable put
                self._effect_guard(readback, req, ev0); ic = self._insertion_cond(ev0); self._put(PFX + "desk", rec["desk"], ic); self._put(self._k(ident, "prepared"), rec, ic)
            _hook("after_consume")      # R98: the joint authority / Health / approval state is proven at the SAME instant as the last provider + ancestry read, BEFORE the first (prepared) write on a fresh run too; R96: the provider is read ONCE MORE immediately before the writes, under its fence
            self._recheck(dec, accepted_upstream, readback, req, issued, strict_authority=True)
            with AN.publication_window(self._anc):
                self._effect_guard(readback, req, ev0); self._put(self._k(ident, "commit"), self._commit_body(ident, rec), self._insertion_cond(ev0))
            _hook("after_commit")      # R97: ONE defined effect instant THROUGH the commit: authority, Health and the provider are re-read after the prepared prefix and before the commit; a change holds the commit and leaves the RECOVERABLE prepared prefix
        return Result((), False, rec, z, self._writes - w0)
    def _take_fence(self, ancestry):
        """R99 item 11: a STRICT integrated run needs a FENCED (versioned) authoritative ancestry source: -> its token. A source that exposes no token (a plain tuple or callable, the older demonstrations) is unfenced and returns None here: only the strict integrated ENTRY refuses an unfenced source; a lost source is a hold. Non-strict runs (the older optional demonstrations) take no token."""
        if ancestry is None or not self.strict_integrated: return None
        from . import sim_ancestry as AN
        try: t = AN.source_token(ancestry)
        except LookupError as e: raise Refusal("ancestry", code="SIM_ML_CONSUME_ANCESTRY_SOURCE_LOST_HELD") from e
        return t
    def _watch(self, supplier, prefix):
        """R101 item 21: the Health supplier of the REAL consume is wrapped so its actual decide arguments are recorded and can be repeated at every effect instant"""
        self._hw = HealthWatch(supplier, prefix); return self._hw
    def _probe_health(self):
        """a retry (no staging in this call): the SAME decision the real path makes, built now through the same factory"""
        issued = self._issued(); reg, wf, dsr, auth, gid, dsid = self.registries(issued); e = self.entry
        w = HealthWatch(HS({dsid: LN.ConsumerManifest(dsid, "ML", (e.feature_id,))}, {e.feature_id: ()}, (self.failed_source or (lambda: ())), ()), "SIM_ML_CONSUME"); w.decide(dsid, "ML", e); return w
    def _health_at_effect(self):
        hw = getattr(self, "_hw", None)
        if hw is None: hw = self._hw = self._probe_health()
        hw.recheck()
    def health_current(self):
        """CURRENT Health eligibility reported apart from history (a pure read)"""
        try: hw = getattr(self, "_hw", None) or self._probe_health(); return hw.current()
        except Refusal as e: return "HELD:" + e.code
        except Exception as e: return "UNKNOWN:" + type(e).__name__
    def _feed_prerequisite(self):
        """R101 item 22: a STRICT integrated run needs the FW Feed history it stands on to be VERIFIED at EVERY effect instant (a lost audit/ledger/derived key is a PREREQUISITE LOSS, distinct from a revocation): no new effect after the loss"""
        if not self.strict_integrated: return
        try: st = self.f.read()["status"]
        except Exception as e: raise Refusal("feed", code="SIM_ML_CONSUME_FEED_PREREQUISITE_UNREADABLE_HELD") from e
        if st != "COMPLETE_VERIFIED": raise Refusal("feed", code="SIM_ML_CONSUME_FEED_PREREQUISITE_NOT_VERIFIED_HELD:" + str(st))
    def _insertion_cond(self, ev0):
        """R102: the condition evaluated INSIDE the store call at the real insertion: the bound snapshot, the Feed prerequisite, the SAME Health decision, the joint epoch, the ancestry fence token and (when injected) every versioned prerequisite against the snapshot taken here at the guard. No provider read and no callback: those stay at the guard"""
        snap = self.prereq.snapshot() if getattr(self, "prereq", None) is not None else None
        jt = PQ.joint_freeze(getattr(self, "prereq", None), self.joint_expected) if self.joint_strict else None      # R103: frozen at the attempt (before desk), compared at every insertion
        def cond(key):
            if jt is not None: PQ.joint_check(getattr(self, "prereq", None), jt, "SIM_ML_CONSUME")
            bind = getattr(self, "_effect_binding", None)
            if bind is not None: bind()
            if self.connected and self.f.current_recovery() != "ELIGIBLE": raise Refusal(REQ_ML, code="SIM_ML_CONSUME_CONNECTED_RECOVERY_NOT_CURRENT_AT_THE_EFFECT_HELD:" + self.f.current_recovery()[:120])      # R105 item 2: the recovery basis is re-read at EVERY effect instant (inline: legacy traces unchanged)
            self._feed_prerequisite(); self._health_at_effect(); self._same_epoch(ev0, self._joint_now("ml_consume"))
            if getattr(self, "_anc", None) is not None and self._take_fence(self._anc) != getattr(self, "_anc_fence", None): raise Refusal(REQ_ML, code="SIM_ML_CONSUME_ANCESTRY_FENCE_MOVED_AT_THE_INSERTION_HELD")
            if snap is not None: self.prereq.verify(snap, "SIM_ML_CONSUME_PREREQUISITE")
        return cond
    def _effect_guard(self, readback, req, ev0):
        """R99 item 11: THE defined effect instant. Immediately before EACH effect write (prepared put, commit put) the joint authority / Health / approval state, the provider and the ancestry are read in this ONE step, in this order, with NO callback of the harness between the last read and the write that follows: (1) the joint authority state against the attempt gate; (2) the fence token of the ancestry source, then the provider and ancestry re-read (`_final_read`), then the token AGAIN. A loss, swap or ABA of the source at any point before the write (including inside the reads themselves) moves the versioned token or fails the read and HOLDS with zero writes of this step. A change AFTER the write is history and is preserved (the written record is never rewritten)."""
        bind = getattr(self, "_effect_binding", None)
        if bind is not None: bind()      # R100 item 11: a bound validated snapshot (set by the composite for the duration of ONE run) is re-checked at this very effect instant
        self._feed_prerequisite(); self._health_at_effect()      # R101 items 21/22: the Feed prerequisite and the SAME Health decision, repeated at this effect instant
        if self.connected and self.f.current_recovery() != "ELIGIBLE": raise Refusal(REQ_ML, code="SIM_ML_CONSUME_CONNECTED_RECOVERY_NOT_CURRENT_AT_THE_EFFECT_HELD:" + self.f.current_recovery()[:120])      # R105 item 2: the recovery basis is re-read at EVERY effect instant (inline: legacy traces unchanged)
        self._same_epoch(ev0, self._joint_now("ml_consume"))
        t0 = self._take_fence(getattr(self, "_anc", None)); self._final_read(readback, req); t1 = self._take_fence(getattr(self, "_anc", None))
        if t0 != getattr(self, "_anc_fence", None) or t1 != t0: raise Refusal(REQ_ML, code="SIM_ML_CONSUME_ANCESTRY_FENCE_MOVED_BEFORE_THE_EFFECT_HELD")
    def _final_read(self, readback, req):
        """R96: the last provider read before the writes: any change since the frozen request (withdrawal, head move, other answer) is a typed hold with ZERO writes"""
        try: r = readback(req["readback_args"][0], req["readback_args"][1], self._event())
        except Refusal: raise
        except Exception as e: raise Refusal("readback", code="SIM_ML_CONSUME_READBACK_RAISED_BEFORE_ADOPTION_HELD") from e
        if _d(_canon(r)) != req["readback_digest"]: raise Refusal("readback", code="SIM_ML_CONSUME_READBACK_CHANGED_BEFORE_ADOPTION_HELD")
        if "ancestry" in req or getattr(self, "_anc", None) is not None:      # R98: the bound ancestry is re-read at EVERY final read (fresh and prepared runs, before the prepared put and before the commit): no check/use gap
            cur = self._ancestry_check(getattr(self, "_anc", None))
            if cur != req.get("ancestry"): raise Refusal(REQ_ML, code="SIM_ML_CONSUME_ANCESTRY_" + ("REQUIRED_FOR_THE_FROZEN_REQUEST" if cur is None else "CHANGED_BEFORE_ADOPTION") + "_HELD")
    def _commit_body(self, ident, rec):
        ev = self.f.w.auth.evidence(); return {"schema": SCHEMA, "key": ident, "prepared_sha": _d(_canon(rec)), "authority": [ev.epoch, ev.digest]}
    def _recheck(self, dec, accepted_upstream, readback, req, issued, *, strict_authority):
        """INSIDE the adoption section: callbacks FIRST (each exactly once), then the SIM-owned rechecks. A callback that mutates the authority on this thread is refused by the coordinator; one that mutates other SIM state is seen by the rechecks that follow it"""
        pair = self._basis(accepted_upstream)
        if req.get("provider_strict") is True and _pv().is_strict(readback) is not True: raise Refusal("readback", code="SIM_ML_CONSUME_STRICT_PROVIDER_DOWNGRADED_TO_A_PLAIN_CALLABLE_HELD")
        if list(pair) != req["accepted"]: raise Refusal("accepted_upstream", code="SIM_ML_CONSUME_ACCEPTED_BASIS_CHANGED_BEFORE_ADOPTION_HELD")
        try: r = readback(req["readback_args"][0], req["readback_args"][1], self._event())
        except Refusal: raise
        except Exception as e: raise Refusal("readback", code="SIM_ML_CONSUME_READBACK_RAISED_BEFORE_ADOPTION_HELD") from e
        if _d(_canon(r)) != req["readback_digest"]: raise Refusal("readback", code="SIM_ML_CONSUME_READBACK_CHANGED_BEFORE_ADOPTION_HELD")
        if "ancestry" in req or getattr(self, "_anc", None) is not None:
            cur = self._ancestry_check(getattr(self, "_anc", None))
            if cur != req.get("ancestry"): raise Refusal(REQ_ML, code="SIM_ML_CONSUME_ANCESTRY_" + ("REQUIRED_FOR_THE_FROZEN_REQUEST" if cur is None else "CHANGED_BEFORE_ADOPTION") + "_HELD")
        now = self._decision(self._issued(), pair, authority=strict_authority)      # R92: an exact replay of a COMMITTED request is HISTORICAL (zero writes, labelled): it does not demand CURRENT authority; any fresh effect (including completing a prepared record) is gated before this point and uses strict_authority=True / the gate
        if not strict_authority: now["authority"] = dec["authority"]
        if _canon(now) != _canon(dec): raise Refusal(REQ_ML, code="SIM_ML_CONSUME_DECISION_CHANGED_BEFORE_ADOPTION_HELD:" + ",".join(sorted(k for k in dec if _canon(dec[k]) != _canon(now.get(k))))[:160])
    # ---- strict record validation (closed field sets, exact types, recomputed identity) ----
    REC_KEYS = {"schema", "key", "identity", "request", "decision", "desk", "effects", "qualified", "blockers"}
    REQ_KEYS = {"row_id", "view", "h1_sha", "readback_args", "readback_digest", "accepted"}
    def _hex64(self, v): return type(v) is str and len(v) == 64 and all(c in "0123456789abcdef" for c in v)
    def _validate_prepared(self, ident, rec):
        """-> list of typed problem names (empty = valid). Every deterministic field is compared with a value RECOMPUTED now from stored finals, pins, the issuance and the stored construction"""
        P = []
        if type(rec) is not dict or set(rec) != self.REC_KEYS: return ["shape"]
        issued = self._issued(); want_ident, want_body = self.identity(issued)
        if ident != want_ident: P.append("key_is_not_this_history")
        if rec["schema"] != SCHEMA: P.append("schema")
        if rec["key"] != ident: P.append("body_key_differs_from_the_record_key")
        if not _tsame(rec["identity"], want_body): P.append("identity")      # R118 (item 3): typed (event time 60 vs 60.0 is a different stored byte string)
        if not _tsame(rec["desk"], self.desk_record()): P.append("desk")
        if rec["qualified"] is not False: P.append("qualified")
        if rec["blockers"] != [] or type(rec["blockers"]) is not list: P.append("blockers")
        rq = rec["request"]
        if not (type(rq) is dict and set(rq) - {"ancestry", "governed_ext", "provider_strict"} == self.REQ_KEYS and (("governed_ext" not in rq) or self._hex64(rq["governed_ext"])) and (("provider_strict" not in rq) or rq["provider_strict"] is True) and (("ancestry" not in rq) or (type(rq["ancestry"]) is dict and set(rq["ancestry"]) - {"integrated"} == {"class", "graph", "pin", "subject"} and rq["ancestry"]["class"] in ("STANDALONE", "FW_AUGMENTED") and self._hex64(rq["ancestry"]["graph"]) and self._hex64(rq["ancestry"]["pin"]))) and type(rq["row_id"]) is str and rq["row_id"] and type(rq["view"]) is str and self._hex64(rq["view"]) and rq["h1_sha"] == _d(_dump(self.h1ml).decode()) and type(rq["readback_args"]) is list and len(rq["readback_args"]) == 2 and all(type(x) is str for x in rq["readback_args"])
                and self._hex64(rq["readback_digest"]) and type(rq["accepted"]) is list and len(rq["accepted"]) == 2 and all(type(x) is str and x for x in rq["accepted"])): P.append("request")
        dc = rec["decision"]
        if not (type(dc) is dict and set(dc) == set(self.DEC_KEYS)): P.append("decision_shape")
        else:
            try: now = self._decision(issued, tuple(rq["accepted"]) if P.count("request") == 0 else ("x", "y"), authority=False)
            except Refusal as e: now = None; P.append("decision_recompute:" + e.code)
            if now is not None:
                for k in self.DEC_KEYS:
                    if k != "authority" and _canon(dc[k]) != _canon(now[k]): P.append("decision." + k)      # R92: TYPED equality (60.0 == 60 in Python, but a float time is not the int the SIM recomputes)
            a = dc["authority"]
            if not (type(a) is list and len(a) == 2 and type(a[0]) is int and a[0] >= 1 and type(a[1]) is str): P.append("decision.authority")
            else:
                from . import sim_authority as AU
                log = AU.DurableAuthority.read_log(self.f.authority_store)
                if a[0] > len(log) or log[a[0] - 1][1] != a[1]: P.append("decision.authority_not_in_the_durable_log")
                else: self._eligible(a, P, "decision.authority")
        if not self._effects_match(rec["effects"], self._expected_effects(issued)): P.append("effects")
        return P
    def _retry(self, ident, issued, pre, com, readback, accepted_upstream, feature_view, row_id, w0):
        if pre is None: raise Refusal(ident, code="SIM_ML_COMPOSITION_PREPARED_LOST_AFTER_COMMIT_HELD")      # a commit marker with no prepared record: loss AFTER commitment, never completed by guessing
        bad = self._validate_prepared(ident, pre)
        if bad: raise Refusal(ident, code="SIM_ML_COMPOSITION_RECORD_INVALID_HELD:" + bad[0])
        if com is not None:
            cb = self._commit_problems(ident, pre, com)
            if cb: raise Refusal(ident, code="SIM_ML_COMPOSITION_COMMIT_INVALID_HELD:" + cb[0])
        dk = self._load(PFX + "desk")
        if dk is not None and not _tsame(dk, pre["desk"]): raise Refusal(ident, code="SIM_ML_COMPOSITION_RECORD_INVALID_HELD:desk")
        if dk is None and com is not None: raise Refusal(ident, code="SIM_ML_COMPOSITION_RECORD_INVALID_HELD:desk_lost_after_prepared")
        rq = pre["request"]
        for name, got, want in (("row_id", row_id, rq["row_id"]), ("view", _d(_canon(feature_view)), rq["view"])):
            if got != want: raise Refusal(ident, code="SIM_ML_CONSUME_REQUEST_DIFFERS_FROM_THE_FROZEN_ONE_HELD:" + name)
        if com is not None:
            with self.f.r.chain.hold(): self._recheck(pre["decision"], accepted_upstream, readback, rq, issued, strict_authority=False)      # the callbacks must still agree with the frozen request; NO write
            return Result((), True, pre, None, self._writes - w0)
        ev0 = self.f._gate("ml_consume")      # completing a prepared-but-uncommitted effect IS a new effect: current authority required
        _hook("after_gate")
        with _fence(readback), self.f.r.chain.hold():
            ev1 = self._joint_now("ml_consume"); self._same_epoch(ev0, ev1)      # R94: the gate ran BEFORE the fence; the joint state is proven again INSIDE it
            self._recheck(pre["decision"], accepted_upstream, readback, rq, issued, strict_authority=False); ev2 = self._joint_now("ml_consume"); self._same_epoch(ev0, ev2)      # after the callbacks
            _hook("before_adopt")
            with AN.publication_window(self._anc):      # R100 item 13: the single defined effect instant THROUGH the durable puts, excluded in-process from every withdrawal of a fenced source
                self._effect_guard(readback, rq, ev0); ic = self._insertion_cond(ev0); self._put(PFX + "desk", pre["desk"], ic); self._put(self._k(ident, "commit"), self._commit_body(ident, pre), ic)
            _hook("after_commit")
        return Result((), False, pre, None, self._writes - w0)
    def _joint_now(self, name):
        """R94: the JOINT program/ceiling/rights state at this instant; any problem is a typed hold. -> the evidence (epoch, digest)"""
        ev, problems = self.f.w.auth.effect_state()
        if problems: raise Refusal(name, code=problems[0])
        return ev
    @staticmethod
    def _same_epoch(a, b):
        if (a.epoch, a.digest) != (b.epoch, b.digest): raise Refusal("ml_consume", code="SIM_ML_CONSUME_AUTHORITY_MOVED_SINCE_THE_ATTEMPT_GATE_HELD")
    def _eligible(self, a, P, name):
        from . import sim_authority as AU
        bad = AU.DurableAuthority.eligibility_at(self.f.authority_store, a[0], a[1])
        if bad: P.append(name + "_epoch_not_eligible:" + bad[0])
    def _commit_problems(self, ident, pre, com):
        P = []
        if not (type(com) is dict and set(com) == {"schema", "key", "prepared_sha", "authority"}): return ["shape"]
        if com["schema"] != SCHEMA: P.append("schema")
        if com["key"] != ident: P.append("key")
        if com["prepared_sha"] != _d(_canon(pre)): P.append("prepared_sha")
        a = com["authority"]
        if not (type(a) is list and len(a) == 2 and type(a[0]) is int and type(a[1]) is str): P.append("authority")
        else:
            from . import sim_authority as AU
            log = AU.DurableAuthority.read_log(self.f.authority_store)
            if not (1 <= a[0] <= len(log) and log[a[0] - 1][1] == a[1]): P.append("authority_not_in_the_durable_log")      # R92: EXACT historical log membership for the commit authority too (R91 accepted [-1,''], [999,'0'*64], [old,'f'*64])
            else:
                pa = pre.get("decision", {}).get("authority") if type(pre) is dict else None
                self._eligible(a, P, "commit_authority")      # R94: membership alone is insufficient: the state RECORDED at the commit epoch must itself have allowed the effect
                if type(pa) is list and len(pa) == 2 and type(pa[0]) is int and a[0] < pa[0]: P.append("authority_older_than_the_prepared_decision")      # ordering: the commit is made at or after the prepared decision (a later epoch is legitimate after a prepared retry)
        return P
    def read(self):
        """PURE historical read (no write, no callback, no registry, no evaluation). -> {"status": VERIFIED | INCOMPLETE | INCONSISTENT, "missing": [...], "problems": [...], "effects": (links, issues)}. An incomplete PREFIX (desk only, prepared without commit) is INCOMPLETE; a commit with no prepared record, a body that is not its key, a foreign key or any recomputation difference is INCONSISTENT"""
        out = {"status": "INCOMPLETE", "missing": [], "problems": [], "effects": (0, 0)}
        try:
            d = self._load(PFX + "desk")
            if d is not None and not _tsame(d, self.desk_record()): out["problems"].append("desk")
            keys = sorted(k for k in self.st._d if k.startswith(PFX) and k != PFX + "desk"); want_ident = self.identity()[0]; seen = {}
            for k in keys:
                parts = k[len(PFX):].split("/")
                if len(parts) != 3 or parts[0] != "effect" or parts[2] not in ("prepared", "commit"): out["problems"].append("unknown_key:" + k[len(PFX):][:60]); continue
                seen.setdefault(parts[1], {})[parts[2]] = self._load(k)
            if not seen: out["missing"].append("effect")
            for ident, parts in seen.items():
                if ident != want_ident: out["problems"].append("effect_key_is_not_this_history"); continue
                pre, com = parts.get("prepared"), parts.get("commit")
                if pre is None: out["problems"].append("prepared_lost_after_commit"); continue
                bad = self._validate_prepared(ident, pre); out["problems"] += ["prepared." + b for b in bad]
                if d is None: out["problems"].append("desk_lost_after_prepared")
                if com is None: out["missing"].append("commit")
                else:
                    cb = self._commit_problems(ident, pre, com); out["problems"] += ["commit." + b for b in cb]
                    if not bad and not cb: out["effects"] = (len(pre["effects"]["links"]), len(pre["effects"]["issues"]))
            if d is None and not seen: out["missing"].insert(0, "desk")
        except Refusal as e: out["problems"].append(e.code)
        if out["problems"]: out["status"] = "INCONSISTENT"
        elif not out["missing"]: out["status"] = "VERIFIED"
        out["evidence"] = {"RECOMPUTED_FROM_CURRENT_STATE": ["identity", "decision.*(except authority)", "effects", "desk", "authority (exact membership in the durable log)"], "SELF_CONSISTENT_ONLY": ["request.row_id (a caller label; the identity derives from the actual row)", "request.view", "request.readback_digest (needs the callback to verify)", "request.accepted"], "NOT_CHECKED_BY_A_PURE_READ": ["current authority", "callbacks", "ancestry source"]}      # R92: what a VERIFIED read does and does not establish
        return out
    def effects(self):
        """the COMMITTED effects observed BY IDENTITY from the durable record (no retained registry object; a new process sees the same)"""
        r = self.read(); return r["effects"] if r["status"] == "VERIFIED" else (0, 0)      # R92: counts are reported ONLY for a VERIFIED history; any other status is (0,0) here and the problems are in read() (never a count taken from a record that failed validation)
    def _consume_effect(self, *, readback, accepted_upstream, feature_view=None, row_id="row-a"):
        """the REAL `MLConsumerPath.consume` over DISPOSABLE registries: the relation is built with the accepted-basis callback; the H1 is the Gateway PIN"""
        issued = self._issued()
        rel = self.adapter().upstream_relation(MANIFEST, self.aug, readback, as_of=self.asof(), accepted_upstream=accepted_upstream)
        reg, wf, dsr, auth, gid, dsid = self.registries(issued); e = self.entry; ft = self.h1ml["ELIGIBILITY_AS_OF_T"]
        gm = reg.manifest_of(gid); bind = self.mlid.manifest_or_dataset_binding_id; dh = _d("def", bytes(e.feature_id).hex(), e.feature_version, bytes(e.quant_manifest_hash).hex())
        joins = {"J1_DATASET_MANIFEST": {"binding_id": bind, "dataset_manifest_id": dsid, "dataset_manifest_hash": "h-" + dsid},
                 "J2_INCLUDED_FEATURES": [{"feature_id": bytes(e.feature_id).hex(), "feature_version": e.feature_version, "definition_hash": dh, "formula_hash": _d("formula", dh), "graph_hash": _d("graph", dh), "closure_ref": "c"}],
                 "J3_BIND_TIME_HEALTH": {"EVIDENCE_REF": self.h1ml["BOUND_HEALTH_RESOLUTION_REF"]}, "J4_GENERATION_COMPONENTS": {"manifest_id": gid, "manifest_hash": gm.manifest_hash, "components": dict(gm.components)},
                 "J5_LIFECYCLE_LEDGER": {"manifest_id": gid, "manifest_hash": gm.manifest_hash, "epoch": reg.epoch}, "J6_RESEARCH_FAMILY_EXPOSURE": {"family_ref": "fam", "ledger_ref": "l", "ledger_version": "1", "ledger_hash": "lh", "consulted_available_asof": issued.result.eligible_from - 1}}
        p = CP.MLConsumerPath(gateway=self.gw, final_store=self.fs, authority=auth, generations=reg, writer=wf, tables=RD.GTAB)
        ev = self._event()
        z = p.consume("w", DM.DatasetProvenanceManifest(dataset_manifest_id=dsid, manifest_hash="h-" + dsid, dataset_hash="dh-" + dsid, source_contracts=("SC1",), source_identities=("SRC1",), row_provenance="RP1", instrument_scope=("XAUUSD",), construction_code_version="cv1", transformation_lineage=("T1",), feed_era_id="E1"),
                      e, self.mlb, REQ_ML, row_id=row_id, generation_ref=Ref("R", b"gen", b"v", None), generation_manifest_id=gid, event=ev, request_start_ts=ft, fence=issued.result.eligible_from, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL,
                      health=self._watch(HS({dsid: LN.ConsumerManifest(dsid, "ML", (e.feature_id,))}, {e.feature_id: ()}, (self.failed_source or (lambda: ())), ()), "SIM_ML_CONSUME"), consumer_h1=TypedH1(self.h1ml), joins=joins, catalog_snapshot={(bytes(e.feature_id).hex(), e.feature_version): (dh, _d("formula", dh), _d("graph", dh))},
                      upstream_forecast_relation=rel, feature_view=feature_view)
        if not z.blockers and z.row is not None:      # R107 item 12: the ACTUAL returned row against an independent expectation, before any adoption or write (inline: no new traced call edge on a clean run; the typed field list comes from sim_row_check only on failure)
            _r = z.row; _got = (_r.row_id, _r.generation_binding_ref, _r.row_eligibility_reason, _r.row_exclusion_reason, _r.bindings, _r.absence_applied); _exp = (row_id, Ref("R", b"gen", b"v", None), NONE_, None, (self.mlb,), ())
            if _got != _exp or repr(_got) != repr(_exp): RC.require(_r, dict(zip(RC.FIELDS, _exp)), "SIM_ML_FINAL_ROW_DIFFERS_FROM_EXPECTED_HELD"); raise Refusal("row", code="SIM_ML_FINAL_ROW_DIFFERS_FROM_EXPECTED_HELD:UNSPECIFIED")
        self.last = dict(reg=reg, dsr=dsr, wf=wf, auth=auth); return z
