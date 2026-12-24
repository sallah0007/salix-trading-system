"""R95 CHECKPOINT B: OPT-IN ML-ONLY SIMULATION FEED (candidate package; imports NO test; no default module imports it; NOT authority, NOT a Tracker readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC; `qualified` stays False).
A SIBLING of `sim_feed.Feed` (the FW+ML plan is UNCHANGED): its own namespace, role set, plan key family, plan version, seals and configuration. FW issuance is explicitly N/A: there is no FW leg, no FW carrier, no predictive issuer role and no FW configuration key (a FW key in the configuration is a typed hold).
Flow: raw observation -> Tracker stamping (admit/derive/evaluate/commit) -> accept -> publish -> approved recording (approval/Health/rights) -> Gateway ML final (`use(kinds=("ML",))`) -> the REAL `MLConsumerPath.consume` (via `sim_ml_standalone`) -> a bound DURABLE ML receipt (its own role `mlreceipt`).
Roles (EIGHT, sorted): audit, authority, core, derived, ledger, mlreceipt, outcomes, rows. A cold open (`compose`) REBUILDS over detached copies and never calls `SimMlStandalone.new()` (no re-seeded authority): the authority is loaded from the image's authority role and checked against the externally supplied evidence.
The ancestry (graph + independent Pin) is supplied from OUTSIDE per call (run / resume); the plan records only its digests, so a resume must present the same ancestry. Stage order (ordered flags): recorded -> consumed -> received.
NOT DONE / BARRIERS (named): no CLI (`main`) for this plan; no real ancestry resolver or completeness witness (the graph is synthetic); the recording is written after publication and before the Gateway ML use (a cut between them is a defined, resumable state); receipts are SIM records, not a real exactly-once or fsync claim."""
import copy, hashlib, json, struct, types
from ..errors import Refusal
from ..core.tracker_core import TrackerCore
from . import sim_authority as AU, sim_assembly as A, sim_restore as R, sim_recording as REC, sim_ml_standalone as S, sim_ancestry as AN, sim_feed as F
from ..storage.object_store import InMemoryObjectStore
from ..storage.authority_class import SimulationStore
from ..coordination.object_store_journal import ObjectStoreJournal
from ..tracker import composition as CO, sim_publication_path as SP, row_acceptance as RA
from ..tracker.materialization import row_store as RS
from .sim_route import PinLedger
from .sim_fixtures import fx_r83_recording_policy as RP, fx_r81_fw_ml_matrix as MX
from . import sim_fw_ml as FM, sim_intent as SI
NS = "NS-R95-MLFEED"
ROLES = ("audit", "authority", "core", "derived", "ledger", "mlreceipt", "outcomes", "rows")
PFX = "sim-mlfeed/plan/"; VERSION = "mlfeed-1"; FLAGS = ("recorded", "consumed", "received")
TRANS = {("ledger", "sim-route/pin/"): R.pin_transition_ok, ("ledger", "sim-route/op/"): R.op_transition_ok, ("ledger", PFX): F.plan_transition_ok}
SEAL_KEYS = {"recorded": {"derived", "audit"}, "consumed": {"finals", "op"}, "received": {"receipt"}}
DEFAULT_CFG = {"op": "o-ml", "p4": [1.0, 1.0, 5, "H4"], "save": [10, 10], "rights_through": 10, "approval_t": 10, "approval_ids": ["C-R95", "P-R95"], "required": [], "extras": [], "row_id": "row-a", "strict_loss": False, "profile": None}
FW_KEYS = {"fw_ml", "ret", "issued", "learned"}
def check_cfg(cfg):
    """independent configuration: unknown keys (every FW/issuance key included) are a typed hold; the shared value rules are the FW+ML Feed's own validator applied to the common keys"""
    if cfg is not None and (type(cfg) is not dict or set(cfg) - set(DEFAULT_CFG) - F.DERIVED_PROFILE_KEYS): raise Refusal("config", code="SIM_MLFEED_CONFIG_MALFORMED_HELD" if not (type(cfg) is dict and set(cfg) & FW_KEYS) else "SIM_MLFEED_FW_CONFIG_KEY_NOT_APPLICABLE_HELD")
    out = dict(DEFAULT_CFG); out.update(cfg or {})
    if type(out["row_id"]) is not str or not out["row_id"]: raise Refusal("row_id", code="SIM_MLFEED_CONFIG_MALFORMED_HELD")
    common = {k: v for k, v in out.items() if k != "row_id"}; common["ret"] = "ret-unused"
    try: chk = F.check_cfg(common)
    except Refusal as e: raise Refusal("config", code=e.code.replace("SIM_FEED_", "SIM_MLFEED_")) from e
    res = {k: chk[k] for k in common if k != "ret"}; res["row_id"] = out["row_id"]; return res
def _freeze(ancestry):
    """R96: the admitted ancestry is FROZEN (deep-copied) at entry and the frozen copy is used through the receipt: a caller that mutates its own graph / pin object after the plan (R95: add an `outside` DATASET node, re-pin, the run still succeeded with one receipt and read() then said INCONSISTENT) changes nothing the run uses"""
    if ancestry is None: return None
    try: g, pin = ancestry
    except Exception: return ancestry      # malformed: left for _pre_check to hold with its typed reason
    return (copy.deepcopy(g), copy.deepcopy(pin))
def _graph_digests(ancestry):
    g, pin = ancestry; return {"graph": g.digest(), "pin": pin.digest}
class MlFeed(F.Feed):
    GATE_KINDS = ("ML",)
    NS, ROLES = NS, ROLES
    def __init__(self, steps=F.STEPS, config=None):
        self.w = None; self.r = None; self.cuts = []; self.steps = F.check_steps(steps); self.values = []; self.cfg = types.MappingProxyType(check_cfg(config)); self.op = self.cfg["op"]; self.ret = None; self.plan_key = PFX + self.op
    def stores(self):
        w = self.w
        return {"rows": w.a.rig.store._i, "outcomes": w.a.raws["B"], "core": w.c._j._s._i, "ledger": self.ledger_store, "audit": self.audit_store, "derived": self.derived_store, "mlreceipt": self.receipt_store, "authority": self.authority_store}
    def witness(self, wid, prior=None, prior_bytes=None): return R.capture(self.readers(), witness_id=wid, namespace=NS, expected_roles=ROLES, prior=prior, prior_bytes=prior_bytes, transitions=TRANS)
    @classmethod
    def new(cls, steps=F.STEPS, config=None):
        f = cls(steps, config); w = f.w = A.RouteWorld(); w.setUp(); f.anchors = w.a.anchors; f.ledger_store, f.audit_store, f.derived_store, f.receipt_store, f.authority_store = (InMemoryObjectStore() for _ in range(5))
        w.auth = AU.DurableAuthority.bootstrap(f.authority_store, A.B79.art(), A.B79.cart()); w.rights = w.auth.rights_port
        f.r = w.make("B", ledger_store=f.ledger_store); f.r.chain.required = tuple(f.cfg["required"]); f._set_h1(w); f.rec = f._recorder(); return f
    def _set_h1(self, w):
        _fw, mlid = A.window_identities("a"); e = w.o["B"][4]; w.h1 = {"ML": FM.h1_carrier("ML", "ml-a", mlid, e, A.FENCE, authority_class="ML_STANDALONE")}      # NO "FW" carrier
    def _sa(self):
        """the standalone ML consumer over THIS world's Gateway, routes and durable receipt role; never `new()`: the authority store is the image's own"""
        _fw, mlid = A.window_identities("a"); s = S.SimMlStandalone(self.w, self.r, self.receipt_store, mlid, self.w.o["B"][4], principal=(None if self._pr is None else (lambda allf: self._select_principal("ML", allf)))); s.astore = self.authority_store; s.failed_source = self.failed_source; return s
    def _pre_check(self, ancestry):
        """the supplied ancestry is validated against THIS world's actual identity BEFORE the plan or any effect (pure: nothing is written)"""
        if ancestry is None: raise Refusal(self.op, code="SIM_MLFEED_ANCESTRY_REQUIRED_HELD")
        _fw, mlid = A.window_identities("a"); c = S.SimMlStandalone.__new__(S.SimMlStandalone); c.entry, c.mlid = self.w.o["B"][4], mlid
        c._ancestry(ancestry, None); return _graph_digests(ancestry)
    # ---- plan ----
    def plan(self):
        got = self.ledger_store.get(self.plan_key)
        if got is None: return None
        try:
            p = json.loads(got[0])
            if type(p) is not dict or set(p) - {"seals"} != {"version", "op", "steps", "authority", "progress", "identities", "config", "ancestry"} or type(p.get("seals", {})) is not dict or p["version"] != VERSION or p["op"] != self.op or set(p["progress"]) != set(FLAGS) or not all(type(v) is bool for v in p["progress"].values()) or type(p["ancestry"]) is not dict or set(p["ancestry"]) != {"graph", "pin"}: raise ValueError("plan")
        except (ValueError, KeyError, TypeError) as e: raise Refusal(self.plan_key, code="SIM_MLFEED_PLAN_MALFORMED_HELD") from e
        return p
    def _plan_begin(self, anc):
        e = self.w.auth.evidence(); p = {"version": VERSION, "op": self.op, "steps": [list(x) for x in self.steps], "authority": {"epoch": e.epoch, "digest": e.digest}, "progress": {k: False for k in FLAGS}, "identities": {}, "seals": {}, "config": F._plan_cfg(self.cfg), "ancestry": anc}
        if not self.ledger_store.put_if_absent(self.plan_key, F._dump(p)):
            cur = self.plan()
            if {k: v for k, v in cur.items() if k not in ("progress", "identities", "seals")} != {k: v for k, v in p.items() if k not in ("progress", "identities", "seals")}: raise Refusal(self.op, code="SIM_MLFEED_PLAN_DIFFERS_HELD")
        return self.plan()
    def _components(self, stage, plan):
        if stage == "consumed":
            fs, ident = self._fw_ids(plan); b = fs.outcome_for(ident["ML"])
            return {"finals": F._h(F._dump([[F._ident(ident["ML"]), F._entry_bits(b).published_projection_bits.hex(), FM.binding_digest(b)]])), "op": F._h(json.dumps(self.r.ledger.op_get(self.op)["legs"], sort_keys=True, default=repr).encode("utf-8"))}
        if stage == "recorded":
            fid = plan["identities"]["recording"]; raw = self.derived_store.get(REC._dkey(("XAUUSD", "H1", fid, self.cfg["save"][0])))
            au = [[a, (lambda g: None if g is None else g[0].decode("ascii"))(self.audit_store.get(REC.SimRecorder._akey(a)))] for a in plan["identities"]["audit"]]
            return {"derived": F._h(raw[0]) if raw is not None else "ABSENT", "audit": F._h(F._dump(au))}
        ks = sorted(self.receipt_store._d); return {"receipt": F._h(F._dump([[k, F._h(self.receipt_store._d[k][0])] for k in ks]))}
    def _progress(self, flag, identities=None, extra=None):
        for _ in range(8):
            got = self.ledger_store.get(self.plan_key); p = self.plan()
            if p["progress"][flag] and (identities is None or p["identities"] == identities) and (extra is None or all(p["identities"].get(k) == v for k, v in extra.items())): return p
            p["progress"][flag] = True
            if identities is not None: p["identities"] = identities
            if extra is not None: p["identities"] = dict(p["identities"], **extra)
            if flag not in p.get("seals", {}): p["seals"] = dict(p.get("seals", {}), **{flag: self._components(flag, p)})
            if self.ledger_store.put_if_match(self.plan_key, F._dump(p), got[1]): self._pw = getattr(self, "_pw", 0) + 1; return p
        raise Refusal(self.op, code="SIM_MLFEED_PLAN_STATE_RACE_HELD")
    def _identities(self):
        fs = self.w.o["B"][1].gateway.final_store; return {"ML": [F._ident(i) for i, _ in fs.outcomes() if i.consumer_id == "ML"]}
    def _record(self, plan, d, calls=None):
        fid, approvals = self._approvals(d)
        out = self._effect("record", lambda: self.rec.save_from_route(self.r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, self.cfg["save"][0], self.cfg["save"][1], approvals=approvals, inputs_available=self._inputs_available())); self.rec_result = out
        self._progress("recorded", extra={"recording": fid, "audit": [a.approval_id for a in approvals]}); return out
    def _receive(self, ancestry):
        """the REAL consumer path via the standalone route over the durable receipt role (a fresh effect needs current joint authority; a committed receipt replays with zero writes)"""
        self._gate("receive")
        if self.failed_source is not None or getattr(self, "_receipts", None) is not None or self._gate_port is not None: self._pre_effect_all("ACTUAL_FINAL")      # R111 (15): the actual consumer receipt is a fresh effect: re-decided at its own instant (an ambiguous source or failed subject that appeared after `consumed` holds it with zero writes)
        pl = self.plan()
        if pl is None or _graph_digests(ancestry) != pl["ancestry"]: raise Refusal(self.op, code="SIM_MLFEED_ANCESTRY_NOT_THE_PLANNED_ONE_HELD")      # R96: the plan is verified immediately before the effect
        self._adopt_final()
        if getattr(self, "recipient", None) is not None: self.recipient.issue("ML", S.REQ_ML)      # R124: the dispatch is recorded BEFORE the standalone consumer runs
        res = self._sa().consume(ancestry=ancestry, row_id=self.cfg["row_id"]); self.receipt_result = res
        if not res["blockers"] and getattr(self, "recipient", None) is not None: self.recipient.observe_standalone(S.REQ_ML, self._sa())      # R123 (SIM, optional): the SOLO ML consumer's own durable record is observed by the separate recipient store
        if res["blockers"]: raise Refusal(self.op, code="SIM_MLFEED_CONSUMER_BLOCKED_HELD:" + ",".join(map(str, res["blockers"]))[:160])
        return res
    def _adopt_final(self):
        """a COLD-OPENED Gateway holds the ML final only in its durable store; the consumer path requires the outcome object this Gateway ISSUED. The Gateway's own idempotent window request ADOPTS the stored final (restart path: `_window_outcome` / `_window_issued`); it decides nothing new and writes nothing. Done only when this process holds no issued outcome."""
        gw = self.w.o["B"][1].gateway
        if gw.outcome(S.REQ_ML, "ML") is not None: return
        r = self.r; op = r.ledger.op_get(self.op); d = r.pinned_view(op["key"]); h = op["row"]; v = r.rehydrate(d, h, 1, self.op); sn = MX.snap(self.w, F.SNAP); b = copy.deepcopy(self.images()["outcomes"])
        basis, pub = r._leg_checks(d, v, 1, h, sn); sel = r._port("intent_fields")("ML")      # the SAME leg checks and frozen intent `use` applies before a leg (they append the route's own read evidence to the Core role; the final itself is only re-read)
        r.ports["deliver"]("ML", d, v, sn, SI.SimIntent("ML", 1, pub, sel, r.live_ticks(lambda: r._leg_checks(d, v, 1, h, sn)), hold=r.chain.hold))
        if self.images()["outcomes"] != b or gw.outcome(S.REQ_ML, "ML") is None: raise Refusal(self.op, code="SIM_MLFEED_FINAL_ADOPTION_CHANGED_THE_STORE_OR_FAILED_HELD")
    # ---- run ----
    def run(self, ancestry=None, stages=None):
        """admit -> derive -> evaluate -> commit -> accept -> publish -> recover -> RECORD (approved) -> Gateway ML final (`use(kinds=("ML",))`) -> consumer path receipt. `stages(label)` is called at every durable boundary"""
        if getattr(self, "recipient", None) is not None: self.recipient.standalone_must_prove_use = True      # R125: in the SOLO feed `used` needs the standalone consumer's OWN record; the Gateway leg proves delivery only
        ancestry = _freeze(ancestry); self._check_source_contract(); anc = self._pre_check(ancestry); w, r = self.w, self.r; st = stages or (lambda label: None); out = []; self._declare_request(); self._plan_begin(anc); self._ev_seen = self.w.auth.evidence(); st("planned")
        for i, (bar, x, y, av, fence) in enumerate(self.steps):
            self._capture_ticks(bar); w.admit(bar, x, y, av); self._verify_admitted(bar, x, y, av); self._admit_p4(); self._extras(i); st("admitted%d" % i); self._recheck_receipts(i + 1, "DERIVE"); d = r.derive(fence); self._selected(d, bar, av); st("derived%d" % i); v, _ = r.evaluate(d); self.values.append(v)
            self._recheck_receipts(i + 1, "RECORD"); h = r.record(i, d, v); st("committed%d" % i); self._recheck_receipts(i + 1, "ACCEPT"); r.accept(d, v, h); st("accepted%d" % i); self._recheck_receipts(i + 1, "PUBLISH"); self._failed_gate(("ML",)) if self.failed_source is not None else None; r.publish(d, v, h); st("published%d" % i); out.append((d, v, h))
        w.o["B"][1]._gf = lambda proj, c=w.c, rw=w.a.raws["B"]: A._gw(proj, c, rw); w.res = w.o["B"][1].recover_publication(w.o["B"][0]); w.wire("B")
        d, v, h = out[1]; self.d, self.v, self.h = d, v, h; self.sn = MX.snap(w, F.SNAP)
        self._record(self.plan(), d); st("recorded")
        ledger_op = r.ledger.op_leg
        def watch(opid, kind, state, *a, **k):
            if state == "DONE": st("final%s_before_receipt" % kind)
            res = ledger_op(opid, kind, state, *a, **k)
            if state == "DONE": st("leg%s_done" % kind)
            return res
        r.ledger.op_leg = watch
        try:
            if self.failed_source is not None: self._failed_gate(("ML",))
            self._recheck_receipts(len(self.steps), "USE"); o = r.use(d, v, 1, h, snapshot=self.sn, kinds=("ML",), operation=self.op)
        finally: r.ledger.op_leg = ledger_op
        self.out = o; self.status = dict(r.status)
        if self.failed_source is not None or getattr(self, "_receipts", None) is not None or self._gate_port is not None: self._pre_effect_all("PROGRESS")
        self._progress("consumed", extra=self._identities()); st("consumed")
        self._receive(ancestry); self._progress("received"); st("received"); return o
    # ---- read (PURE) ----
    def _bind_check(self, plan, out):
        pr = out["problems"]; vals = [float(x) + float(y) for _, x, y, _, _ in plan["steps"]]; fin = out["fields"].get("finals", {})
        try:
            if "ML" in fin and fin["ML"]["value"] != sum(vals): pr.append("SIM_MLFEED_CROSS_STORE_VALUE_DIFFERS_FROM_PLAN:final:ML")
            rec = out["fields"].get("recorded")
            if rec is not None and rec[0] != vals[-1]: pr.append("SIM_MLFEED_CROSS_STORE_VALUE_DIFFERS_FROM_PLAN:recording")
            pg = plan["progress"]
            for a, b in (("consumed", "recorded"), ("received", "consumed")):
                if pg[a] and not pg[b]: pr.append("SIM_MLFEED_CROSS_STORE_STAGE_ORDER_VIOLATED")
            have = self._stored_observations()
            for bar, x, y, av, _fe in plan["steps"]:
                if any(h[0] == bar for h in have) and (bar, float(x), float(y), int(av)) not in have: pr.append("SIM_MLFEED_CROSS_STORE_STEP_PROVENANCE_DIFFERS:" + str(bar))
            for stage in FLAGS:
                if not pg[stage]: continue
                sealed = plan.get("seals", {}).get(stage)
                if sealed is None: pr.append("SIM_MLFEED_CROSS_STORE_SEAL_MISSING:" + stage); continue
                if not (isinstance(sealed, dict) and set(sealed) == SEAL_KEYS[stage]): pr.append("SIM_MLFEED_CROSS_STORE_SEAL_INCOMPLETE:" + stage); continue
                cur = self._components(stage, plan); diff = sorted(k for k in sealed if sealed[k] != cur.get(k))
                if diff: pr.append("SIM_MLFEED_CROSS_STORE_BINDING_DIFFERS:%s:%s" % (stage, ",".join(diff)))
        except Refusal as e: pr.append("SIM_MLFEED_CROSS_STORE_UNCHECKABLE:" + getattr(e, "code", "REFUSAL"))
        except (KeyError, TypeError, ValueError, AttributeError) as e: pr.append("SIM_MLFEED_CROSS_STORE_UNCHECKABLE:" + type(e).__name__)
    def read(self, expected=None):
        """PURE HISTORICAL READ: no write, no claim, no evaluation. -> {status COMPLETE_VERIFIED | INCOMPLETE | INCONSISTENT | CORRUPT, missing, problems, fields}"""
        out = {"status": "INCOMPLETE", "missing": [], "problems": [], "fields": {}}; f = out["fields"]
        try:
            plan = self.plan(); r = self.r
            if plan is None: out["missing"].append("plan")
            else: f["plan_progress"] = dict(plan["progress"]); f["authority_at_plan"] = plan["authority"]
            op = r.ledger.op_get(self.op)
            if op is None: out["missing"].append("operation")
            else:
                f["op"] = {k: {"state": v["state"], "receipt": v.get("receipt")} for k, v in op["legs"].items()}; f["op_complete"] = op["complete"]
                if set(op["legs"]) - {"ML"}: out["problems"].append("SIM_MLFEED_CROSS_STORE_FOREIGN_LEG:" + ",".join(sorted(set(op["legs"]) - {"ML"})))
                if not op["complete"]: out["missing"].append("operation_complete")
            fs, ident = self._fw_ids(plan); f["finals"] = {}
            if any(i.consumer_id != "ML" for i, _ in fs.outcomes()): out["problems"].append("SIM_MLFEED_CROSS_STORE_FOREIGN_FINAL")
            fin = fs.outcome_for(ident["ML"]) if "ML" in ident else None
            if fin is None: out["missing"].append("final:ML")
            else: b = F._entry_bits(fin); f["finals"]["ML"] = {"identity": F._ident(ident["ML"]), "step": b.step_index, "bits": b.published_projection_bits.hex(), "value": struct.unpack(">d", b.published_projection_bits)[0]}
            fid = plan["identities"].get("recording") if plan is not None else None
            got = None if fid is None else self.rec.read_derived("XAUUSD", "H1", fid, self.cfg["save"][0]); f["recorded"] = None if got is None else [got[0], got[1]]
            if got is None: out["missing"].append("recording")
            if plan is not None:
                for stage in FLAGS:
                    if not plan["progress"][stage]: out["missing"].append("progress:" + stage)
                for a in plan["identities"].get("audit", []) if fid else []:
                    if self.audit_store.get(REC.SimRecorder._akey(a)) is None: out["missing"].append("recording_audit:" + str(a))
            if plan is not None and fid:
                want = {REC.SimRecorder._akey(a_) for a_ in plan["identities"].get("audit", [])} | {REC.SimRecorder._rkey(a_) for a_ in plan["identities"].get("audit", [])} | {REC.SimRecorder._okey(("XAUUSD", "H1", fid, self.cfg["save"][0]))}; extra = sorted(set(self.audit_store._d) - want)
                if extra: out["problems"].append("SIM_MLFEED_CROSS_STORE_FOREIGN_AUDIT_RECORD:%d" % len(extra))
                if f.get("recorded") is not None:
                    v, det = self.rec.read_decision("XAUUSD", "H1", fid, self.cfg["save"][0], claim_ids=plan["identities"].get("audit"))
                    if v == "VERIFIED" and det: f["decision_format"] = det
                    if v == "INCONSISTENT": out["problems"].append("SIM_MLFEED_CROSS_STORE_DECISION_" + det)
                    elif v == "INCOMPLETE": out["missing"].append("decision_settled:" + det)
            keys = sorted(self.receipt_store._d); rr = self._sa().read() if "ML" in ident else {"status": "ABSENT"}; f["receipt"] = rr["status"]
            if "ML" not in ident and keys: out["problems"].append("SIM_MLFEED_CROSS_STORE_RECEIPT_WITHOUT_A_FINAL")
            if len(keys) > 1: out["problems"].append("SIM_MLFEED_CROSS_STORE_FOREIGN_RECEIPT_RECORD:%d" % len(keys))
            if rr["status"] == "ABSENT": out["missing"].append("receipt")
            elif rr["status"] != "VERIFIED": out["problems"].append("SIM_MLFEED_CROSS_STORE_RECEIPT_" + rr["status"] + ":" + ",".join(rr.get("problems", [])))
            elif plan is not None:
                try: rec = json.loads(self.receipt_store._d[keys[0]][0]); g = rec["request"]["ancestry"]
                except Exception: rec, g = None, None
                if g is None or g.get("graph") != plan["ancestry"]["graph"] or g.get("pin") != plan["ancestry"]["pin"] or rec["request"]["row_id"] != self.cfg["row_id"]: out["problems"].append("SIM_MLFEED_CROSS_STORE_RECEIPT_ANCESTRY_NOT_THE_PLANNED_ONE")
            f["qualified"] = False
            f["authority"] = {"epoch": self.w.auth.evidence().epoch, "digest": self.w.auth.evidence().digest}; f["current_use"] = list(self.w.auth.effect_state()[1])
        except Refusal as e: out["status"] = "CORRUPT"; out["problems"].append(getattr(e, "code", "REFUSAL")); return out
        except Exception as e: out["status"] = "CORRUPT"; out["problems"].append("UNEXPECTED_" + type(e).__name__); return out
        if plan is not None: self._bind_check(plan, out)
        if not out["missing"]: out["status"] = "COMPLETE_VERIFIED"
        if any(p.startswith("SIM_MLFEED_CROSS_STORE") for p in out["problems"]) and out["status"] in ("INCOMPLETE", "COMPLETE_VERIFIED"): out["status"] = "INCONSISTENT"
        if expected is not None:
            diff = sorted(k for k in expected if k != "status" and f.get(k) != expected[k])
            if expected.get("status") not in (None, out["status"]): diff.append("status")
            if diff: out["problems"].append("DIFFERS:" + ",".join(diff)); out["status"] = "CORRUPT" if out["status"] == "COMPLETE_VERIFIED" else out["status"]
        return out
    def report(self):
        rd = self.read(); fs, ident = self._fw_ids(); pl = self.plan(); stp = pl["steps"] if pl else []; inputs = [[x, y] for _b, x, y, _av, _fe in stp]
        return {"namespace": NS, "roles": {n: {"keys": len(img), "sha256": F._h(json.dumps(sorted((k, F._h(v)) for k, v in img.items())).encode())} for n, img in sorted(self.images().items())}, "status": rd["status"], "inputs": inputs, "values": [x + y for x, y in inputs], "stored_result": rd["fields"].get("recorded"), "finals": rd["fields"].get("finals"), "op": rd["fields"].get("op"), "receipt": rd["fields"].get("receipt"), "qualified": False, "fw": "NOT_APPLICABLE", "issuance": "NOT_APPLICABLE", "cuts": [c[0] for c in self.cuts]}
    # ---- cold open ----
    @classmethod
    def compose(cls, images, anchors=None, historical=None, witness_source=None, expect_strict_loss=None):
        from . import sim_learned as LN
        if set(images) != set(ROLES): raise Refusal("roles", code="SIM_MLFEED_ROLE_SET_DIFFERS_HELD")
        f = cls(); f.anchors = anchors if anchors is not None else LN.AnchorLedger()
        fk, b, e = F._fixtures(None); rig2 = A.Rig(store=F._mk(images["rows"])); raws = F._mk(images["outcomes"]); cs = F._mk(images["core"])
        j2 = ObjectStoreJournal(SimulationStore(cs), "rv", "reopen"); j2.acquire_epoch(); c2 = TrackerCore(j2, simulation=True, timeframes=A.REG())
        sj = ObjectStoreJournal(rig2.store, "SIMPUB-%s-B" % fk.scope.instrument, "w"); sj.acquire_epoch()
        path = SP.SimulationPublicationPath(rig2.store, rig2.journals.journal(fk.namespace()), sj, A.SPEC)
        co2 = CO.Composition(pipeline=rig2.pipe, journals=rig2.journals, store=rig2.store, core=c2, path=path, gateway_factory=lambda proj: A._gw(proj, c2, raws), upstream={})
        res = co2.recover_publication(fk)
        _old_w = f.w; n = f.w = A.RouteWorld(); n.recipient = getattr(_old_w, "recipient", None); n.a = types.SimpleNamespace(raws={"B": raws}, rig=rig2, wire_b=A.FB); n.c = c2; n.o = {"B": (fk, co2, res, b, e)}; n.res = res; n.rows = RS.PendingRowStore(rig2.store, A.T)
        n.acc = RA.RowAcceptor(rig2.journals, n.rows, A.T, A.attempt_time(True, required=F._plan_profile(images) == "SIM_STRICT_CONNECTED_V6"), A.CP()); n.obs = TrackerCore(j2, simulation=True, timeframes=A.REG()); n.auth = AU.DurableAuthority.load(F._mk(images["authority"]), A.B79.art(), A.B79.cart())
        n.rights = n.auth.rights_port; n.wm = {"H4": 9, "H1": 20}; n.deriv = {}; n.chains = {}; n.step_log = []; n.hashes = []
        hs = [k.rsplit("/", 1)[1] for k in sorted(rig2.store._i._d) if k.startswith("SIMULATION/pending-row/")]; rows = sorted(((n.rows.load(h), h) for h in hs), key=lambda p: p[0].event_time); n.chain = {"B": [(r_, types.SimpleNamespace(row_hash=h_)) for r_, h_ in rows]}
        n.acc.check_time_continuity(hs)      # R116 (item 10): the reopened chain's accepted high-water is an independent floor, held BEFORE any effect
        n.wire("B"); n.o["B"][1].gateway.final_store.recover()
        f.ledger_store, f.audit_store, f.derived_store, f.receipt_store = (F._mk(images[x]) for x in ("ledger", "audit", "derived", "mlreceipt")); f.authority_store = n.auth._st
        keys = sorted(k for k in f.ledger_store._d if k.startswith(PFX))
        if len(keys) > 1: raise Refusal("plan", code="SIM_MLFEED_AMBIGUOUS_OPERATION_HELD")
        if any(k.startswith("sim-feed/plan/") for k in f.ledger_store._d): raise Refusal("plan", code="SIM_MLFEED_FOREIGN_FW_PLAN_HELD")
        if keys:
            try: pl = json.loads(f.ledger_store._d[keys[0]][0]); f.cfg = types.MappingProxyType(check_cfg(pl.get("config"))); f.steps = F.check_steps(pl["steps"])
            except (ValueError, KeyError, TypeError) as e: raise Refusal(keys[0], code="SIM_MLFEED_PLAN_MALFORMED_HELD") from e
            f.op, f.plan_key = f.cfg["op"], keys[0]
            if keys[0] != PFX + f.op: raise Refusal(keys[0], code="SIM_MLFEED_PLAN_MALFORMED_HELD")
        f.r = n.make("B", ledger_store=f.ledger_store); f.r.chain.required = tuple(f.cfg["required"]); f._set_h1(n); f.r.ledger = PinLedger(f.ledger_store); f.rec = f._recorder(); f.rec.historical = historical; f.rec.witness_source = witness_source; F._check_strict(f, expect_strict_loss, historical, witness_source); return f
    # ---- resume ----
    def resume(self, current_authority, ancestry=None):
        """RECOVERY (separate from the pure read): completes ONLY what is not durable, by exact durable identity, after FRESH authority evidence AND the same ancestry the plan recorded. Missing/conflicting evidence makes no new effect."""
        if getattr(self, "recipient", None) is not None: self.recipient.standalone_must_prove_use = True
        self._require_recovery(); self._check_source_contract(); self._require_time_source(); AU.require_current(self.w.auth.evidence(), current_authority); self._ev_seen = current_authority; ancestry = _freeze(ancestry)      # R104: a connected world resumes only on a current strict basis
        plan = self.plan(); calls = {"use": 0, "record": 0, "receive": 0, "derive": 0, "pipeline": 0, "progress": 0}; pw0 = getattr(self, "_pw", 0); r = self.r
        if plan is None: raise Refusal(self.op, code="SIM_MLFEED_NO_PLAN_TO_RESUME_HELD")
        if getattr(getattr(self._gate_port, "__self__", None), "preflight_stored", None) is not None: self._gate_port.__self__.preflight_stored(plan_recorded=True)      # R114 (item 9): settlement prerequisites before ANY effect
        if self._pre_check(ancestry) != plan["ancestry"]: raise Refusal(self.op, code="SIM_MLFEED_ANCESTRY_NOT_THE_PLANNED_ONE_HELD")
        pre = self.read()
        if pre["status"] in ("CORRUPT", "INCONSISTENT"): raise Refusal(self.op, code="SIM_MLFEED_STORES_INCONSISTENT_HELD:" + ",".join(pre["problems"])[:200])
        op = r.ledger.op_get(self.op)
        if op is None: self._resume_pipeline(plan, calls); op = r.ledger.op_get(self.op)      # cuts BEFORE the Gateway use: the deterministic pipeline continues by durable predicates (the inherited, idempotent one)
        if pre["fields"].get("recorded") is None or any(m.startswith("decision_settled:") for m in pre["missing"]):
            self._gate("record"); d = r.pinned_view(op["key"]) if op is not None else self.d; self.d = d; fid, approvals = self._approvals(d)
            missing = self._pre_seal(plan, d, fid, approvals); unsettled = self.rec.read_decision("XAUUSD", "H1", fid, self.cfg["save"][0], claim_ids=[a.approval_id for a in approvals])[0] == "INCOMPLETE"
            if missing or unsettled: calls["record"] += 1; self.rec_result = self._effect("record", lambda: self.rec.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, self.cfg["save"][0], self.cfg["save"][1], approvals=approvals, inputs_available=self._inputs_available()))
            self._progress("recorded", extra={"recording": fid, "audit": [a.approval_id for a in approvals]})
        else: self._progress("recorded")
        op = r.ledger.op_get(self.op)
        if op is None or not op["complete"]:
            self._gate("use"); d = r.pinned_view(op["key"]) if op is not None else self.d; h = op["row"] if op is not None else self.h
            v = r.rehydrate(d, h, 1, self.op) if op is not None else self.v; self.d, self.v, self.h = d, v, h; sn = MX.snap(self.w, F.SNAP); calls["use"] += 1
            self._recheck_receipts(len(self.steps), "USE")
            if self.failed_source is not None: self._failed_gate(("ML",))
            self.out = r.use(d, v, 1, h, snapshot=sn, kinds=("ML",), operation=self.op); self.status = dict(r.status)
        if self._gate_port is not None and r.ledger.op_get(self.op) is not None: self._adopt_final()      # R112 (strict V5+ only): the earlier process's stored ML final is adopted through the route's own idempotent delivery so the parent response is re-verified against it
        if self.failed_source is not None or getattr(self, "_receipts", None) is not None or self._gate_port is not None: self._pre_effect_all("PROGRESS")
        self._progress("consumed", extra=self._identities() if not self.plan()["identities"].get("ML") else None)
        if self._sa().read()["status"] != "VERIFIED": calls["receive"] += 1; self._receive(ancestry)
        self._progress("received"); calls["progress"] = getattr(self, "_pw", 0) - pw0; return calls
