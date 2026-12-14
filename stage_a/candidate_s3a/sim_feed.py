"""R86 OPT-IN SIMULATION FEED (candidate package; imports NO test; no default module imports it; NOT authority, NOT a Tracker readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC, nothing is a real feed).
ONE runnable assembly, from supplied synthetic observation bytes to both consumers, the approved recording and a COLD RESTART, over SEVEN durable store roles populated from ONE history:
  rows (rows/publications/claims/feature journals) | outcomes (Gateway final store) | core (Tracker Core journal) | ledger (decided-view pins + operation records) | audit (approval-id digests) | derived (approved derived records) | issuer (predictive issuance)
Reproducible (fresh interpreter, repository root as the working directory, no test on the path):
  python -B -m stage_a.candidate_s3a.sim_feed run <DIR>        build, run the feed to the final cut, write the images, the witness and the EXTERNAL expectation
  python -B -m stage_a.candidate_s3a.sim_feed reopen <DIR>     a NEW process: verify the externally expected role set and witness, rebuild Composition+Gateway+route over COPIES, replay READ-ONLY by exact durable identity
No caller-returned assembled Composition, no retained world between the two processes, no second Gateway, no supplied expected value used as an output."""
import base64, copy, hashlib, json, os, sys, types
from ..errors import Refusal
from ..core.tracker_core import TrackerCore
from ..storage.object_store import InMemoryObjectStore
from ..storage.authority_class import SimulationStore
from ..coordination.object_store_journal import ObjectStoreJournal
from ..gateway import contracts as G
from ..gateway.v038 import FinalResolutionIdentity as FI
from ..tracker import composition as CO, sim_publication_path as SP, row_acceptance as RA
from ..tracker.materialization import row_store as RS
from ..tracker.quant_intake_adapter import admit
from ..composer import order_authority as OA
from . import sim_assembly as A, sim_restore as R, sim_open as O, sim_recording as REC, sim_fw_ml as FM
from .sim_route import PinLedger
from .sim_fixtures import fx_r83_recording_policy as RP, fx_r81_fw_ml_matrix as MX

NS = "NS-R86-FEED"
ROLES7 = ("audit", "core", "derived", "issuer", "ledger", "outcomes", "rows")      # sorted; the EXACT role set expected from OUTSIDE the image
STEPS = (("P1", 110.0, 3.0, 8, 20), ("P2", 990.0, 3.0, 10, 21))      # R86 brief P1/P2: snapshot fence 28
OP = "o"; SNAP = 28
TRANS = {("ledger", "sim-route/pin/"): R.pin_transition_ok, ("ledger", "sim-route/op/"): R.op_transition_ok}      # typed monotone transitions of the ONLY two mutable record families (never a global exemption)
def _h(b): return hashlib.sha256(b).hexdigest()
def _refuse_admit(*a): raise Refusal("raw admission", code="SIM_FEED_RECORDING_MUST_NOT_ADMIT_HELD")
def _mk(img):
    s = InMemoryObjectStore(); s._d = {k: (v, 1) for k, v in img.items()}; return s
def _entry_bits(b): return (b.entry if hasattr(b, "entry") else b.bindings[0].entry)

def _fixtures():
    """EXTERNAL fixtures only (pure functions of the synthetic package definition and constants; no durable state): feature key, health binding, entry"""
    oid = OA.order_id_for("cand-2"); pkg = A.package(A.momentum_manifest(feature_id="base7", window=5), order_id=oid, request_id="REQ-2", attempt_id="ATT-2", package_id="PKG-REQ-2")
    a = admit(pkg, accepted_fit_generations={}, conformance=A.SIM_CONF); fk = a.feature_key
    return fk, G.HealthBinding(A.FB, fk.feature_version, A.I, A.I), A._entry(fid=A.FB, ver=fk.feature_version)

class Feed:
    """the seven-role world; `new()` builds from scratch, `compose()` rebuilds over detached image copies"""
    def __init__(self, steps=STEPS): self.w = None; self.r = None; self.cuts = []; self.steps = steps; self.values = []
    def stores(self):
        w = self.w
        return {"rows": w.a.rig.store._i, "outcomes": w.a.raws["B"], "core": w.c._j._s._i, "ledger": self.ledger_store, "audit": self.audit_store, "derived": self.derived_store, "issuer": self.issuer_store}
    def readers(self): return {n: R.inmemory_reader(s) for n, s in self.stores().items()}
    def images(self): return {n: {k: v[0] for k, v in s._d.items()} for n, s in self.stores().items()}
    def witness(self, wid, prior=None, prior_bytes=None): return R.capture(self.readers(), witness_id=wid, namespace=NS, expected_roles=ROLES7, prior=prior, prior_bytes=prior_bytes, transitions=TRANS)
    def cut(self, label):
        prior = self.cuts[-1] if self.cuts else None
        wit = self.witness("W-" + label, prior=prior[1] if prior else None, prior_bytes=prior[2] if prior else None); self.cuts.append((label, wit, copy.deepcopy(self.images()))); return wit
    @classmethod
    def new(cls, steps=STEPS):
        f = cls(steps); w = f.w = A.RouteWorld(); w.setUp(); f.ledger_store, f.audit_store, f.derived_store, f.issuer_store = (InMemoryObjectStore() for _ in range(4))
        f.r = w.make("B", ledger_store=f.ledger_store); f.rec = f._recorder(); return f
    def _recorder(self): return REC.SimRecorder(_refuse_admit, {RP.POL.ref: RP.POL}, lambda i, t, at: True, derived_store=self.derived_store, audit_store=self.audit_store)
    def _approvals(self, d):
        fid, fver, sv = REC.SimRecorder.route_identity(self.r, d)
        return fid, (RP.ap("CALCULATE", 10, "C-R86", fid, source_view=sv, formula_version=fver), RP.ap("PERSIST_DERIVED", 10, "P-R86", fid, source_view=sv, formula_version=fver))
    def run(self, stages=None):
        """admit -> derive/seal -> evaluate -> commit -> accept -> publish -> recover -> consume FW+ML (strict) -> record -> issue. `stages(label)` is called at every durable boundary (the cut points)"""
        w, r = self.w, self.r; st = stages or (lambda label: None); out = []
        for i, (bar, x, y, av, fence) in enumerate(self.steps):
            w.admit(bar, x, y, av); w.admit("P4", 1.0, 1.0, 5, "H4"); st("admitted%d" % i); d = r.derive(fence); st("derived%d" % i); v, _ = r.evaluate(d); self.values.append(v)
            h = r.record(i, d, v); st("committed%d" % i); r.accept(d, v, h); st("accepted%d" % i); r.publish(d, v, h); st("published%d" % i); out.append((d, v, h))
        w.o["B"][1]._gf = lambda proj, c=w.c, rw=w.a.raws["B"]: A._gw(proj, c, rw); w.res = w.o["B"][1].recover_publication(w.o["B"][0]); w.wire("B")
        d, v, h = out[1]; self.d, self.v, self.h = d, v, h; sn = MX.snap(w, SNAP); self.sn = sn
        ledger_op = r.ledger.op_leg
        def watch(opid, kind, state, *a, **k):
            if state == "DONE": st("final%s_before_receipt" % kind)      # the Gateway final exists; the route receipt is written by THIS call
            res = ledger_op(opid, kind, state, *a, **k)
            if state == "DONE": st("leg%s_done" % kind)
            return res
        r.ledger.op_leg = watch
        try: o = r.use(d, v, 1, h, snapshot=sn, kinds=("FW", "ML"), operation=OP)
        finally: r.ledger.op_leg = ledger_op
        self.out = o; self.status = dict(r.status)
        fid, approvals = self._approvals(d)
        self.rec_result = self.rec.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=approvals); st("recorded")
        self.issue(); st("issued")
        return o
    def _fw_ids(self):
        fs = self.w.o["B"][1].gateway.final_store; ident = {i.consumer_id: i for i, _ in fs.outcomes()}
        return fs, ident
    def _ml_h1(self):
        fs, ident = self._fw_ids(); pin = fs.pin_of(ident["ML"]); last = pin[-1] if pin else None
        return "H1_PRESENT" if isinstance(last, dict) and last.get("H1") else "SIM_FEED_ML_LEG_HAS_NO_H1_HELD"
    def issue(self):
        """SYNTHETIC predictive issuance bound to the ACTUAL assembled FW and ML Bindings of this history (the refs are DERIVED from them, never a supplied pair). The ML leg of THIS assembly carries NO H1 (`Composition.deliver_ml` has no `consumer_h1` parameter), so the augmented adapter cannot lawfully resolve it: the typed edge is recorded, not hidden"""
        fs, ident = self._fw_ids(); fwb = self.out["FW"]; mlb = self.out["ML"].bindings[0] if hasattr(self.out["ML"], "bindings") else self.out["ML"]; ref = lambda n: FM.Ref("SIM_FEED", n.encode(), b"v", hashlib.sha256(n.encode() + FM.binding_digest(fwb).encode()).digest())
        ob = b"synthetic-predictive-output-r86"
        pr = FM.PredictiveResult("fw-a", "ret-r86", "ml", "MODEL-R86", "GEN-R86", hashlib.sha256(ob).hexdigest(), ref("lineage"), ref("uncertainty"), ref("ood"), ref("interval"), ref("generation"), ref("exposure"), ref("support"),
                                 output_bytes=ob, upstream_feature_ref=FM.derive_feature_ref(fwb), window_ref=FM.derive_window_ref(ident["FW"], fwb), eligible_from=fwb.entry.event_time + 1)
        self.issued = FM.SimPredictiveIssuer(self.issuer_store).issue(pr, rebind=mlb, fw_binding=fwb); self.fw_ml_edge = self._ml_h1()
    def report(self):
        fs, ident = self._fw_ids()
        rep = {"namespace": NS, "roles": {n: {"keys": len(img), "sha256": _h(json.dumps(sorted((k, _h(v)) for k, v in img.items())).encode())} for n, img in sorted(self.images().items())},
               "status": self.status, "value": self.v, "values": self.values, "fw": {"step": _entry_bits(self.out["FW"]).step_index, "bits": _entry_bits(self.out["FW"]).published_projection_bits.hex()}, "ml": {"step": _entry_bits(self.out["ML"]).step_index, "bits": _entry_bits(self.out["ML"]).published_projection_bits.hex()},
               "finals": sorted("%s|%s|%s|%s" % (i.consumer_id, i.scope, i.window_fence_id, _h(repr(i).encode())[:12]) for i, _ in fs.outcomes()),
               "op": {k: {"state": v["state"], "receipt": v.get("receipt")} for k, v in self.r.ledger.op_get(OP)["legs"].items()}, "recorded": list(self.rec_result), "issuance": self.issued.issuance_id, "fw_ml_edge": self.fw_ml_edge, "cuts": [c[0] for c in self.cuts]}
        return rep
    @classmethod
    def compose(cls, images):
        """rebuild Composition + Gateway + route over DETACHED COPIES of the seven roles (no retained world, no re-admission); only EXTERNAL fixtures are re-derived"""
        f = cls(); fk, b, e = _fixtures(); rig2 = A.Rig(store=_mk(images["rows"])); raws = _mk(images["outcomes"]); cs = _mk(images["core"])
        j2 = ObjectStoreJournal(SimulationStore(cs), "rv", "reopen"); j2.acquire_epoch(); c2 = TrackerCore(j2, simulation=True, timeframes=A.REG())
        sj = ObjectStoreJournal(rig2.store, "SIMPUB-%s-B" % fk.scope.instrument, "w"); sj.acquire_epoch()
        path = SP.SimulationPublicationPath(rig2.store, rig2.journals.journal(fk.namespace()), sj, A.SPEC)
        co2 = CO.Composition(pipeline=rig2.pipe, journals=rig2.journals, store=rig2.store, core=c2, path=path, gateway_factory=lambda proj: A._gw(proj, c2, raws), upstream={})
        res = co2.recover_publication(fk)
        n = f.w = A.RouteWorld(); n.a = types.SimpleNamespace(raws={"B": raws}, rig=rig2); n.c = c2; n.o = {"B": (fk, co2, res, b, e)}; n.res = res; n.rows = RS.PendingRowStore(rig2.store, A.T)
        n.acc = RA.RowAcceptor(rig2.journals, n.rows, A.T, A.Time(20), A.CP()); n.obs = TrackerCore(j2, simulation=True, timeframes=A.REG()); n.auth = A.SC.SimJointAuthority(); n.auth.put_program(A.B79.art()); n.auth.put_ceiling(A.B79.cart())
        n.rights = lambda key, ff, av, asof: A.V.RightsEvidence("ALLOWED", 0, "rights-syn-1", None, 1); n.wm = {"H4": 9, "H1": 20}; n.deriv = {}; n.chains = {}; n.step_log = []; n.hashes = []
        hs = [k.rsplit("/", 1)[1] for k in sorted(rig2.store._i._d) if k.startswith("SIMULATION/pending-row/")]; rows = sorted(((n.rows.load(h), h) for h in hs), key=lambda p: p[0].event_time); n.chain = {"B": [(r_, types.SimpleNamespace(row_hash=h_)) for r_, h_ in rows]}      # the committed rows are READ from the rows role by their durable keys
        n.wire("B"); n.o["B"][1].gateway.final_store.recover()
        f.ledger_store, f.audit_store, f.derived_store, f.issuer_store = (_mk(images[x]) for x in ("ledger", "audit", "derived", "issuer"))
        f.r = n.make("B", ledger_store=f.ledger_store); f.r.ledger = PinLedger(f.ledger_store); f.rec = f._recorder(); return f
    def resume(self):
        """RECOVER BY EXACT DURABLE IDENTITY after a cut at or after the first consumer effect (the saved operation exists): the pinned view, the saved operation and the stored finals are re-read; only what is NOT durable is completed (a missing leg, the recording, the issuance); a leg whose final is stored is NEVER re-decided and the recorder/issuer return their durable winners. Cuts BEFORE the first consumer effect are NOT resumable here (see the R86 document: a naive re-run double-effects or forks)"""
        w, r = self.w, self.r; op = r.ledger.op_get(OP)
        if op is None: raise Refusal(OP, code="SIM_FEED_NO_DURABLE_OPERATION_TO_RESUME_HELD")
        d = r.pinned_view(op["key"]); v = r.rehydrate(d, op["row"], 1, OP); self.d, self.v, self.h = d, v, op["row"]; sn = MX.snap(w, SNAP)
        self.out = r.use(d, v, 1, op["row"], snapshot=sn, kinds=("FW", "ML"), operation=OP); self.status = dict(r.status)
        fid, approvals = self._approvals(d); self.rec_result = self.rec.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=approvals)
        got = FM.SimPredictiveIssuer(self.issuer_store).lookup("fw-a", "ret-r86")
        if got is None: self.issue()
        else: self.issued = got; self.fw_ml_edge = self._ml_h1()
        return self.out
    def replay(self):
        """READ-ONLY replay by EXACT durable identity: the DECIDED view re-derived from its pins, the saved operation, both stored finals, the recorder's durable winner, the stored issuance. Returns (images unchanged, images before)"""
        w, r = self.w, self.r; before = copy.deepcopy(self.images()); op = r.ledger.op_get(OP); h = op["row"]; d = r.pinned_view(op["key"]); v = r.rehydrate(d, h, 1, OP)
        fs, ident = self._fw_ids(); self.out = {"FW": fs.outcome_for(ident["FW"]), "ML": types.SimpleNamespace(bindings=[fs.outcome_for(ident["ML"])])}; self.status = {k: ("REPLAY_STORED" if self.out[k] is not None else "MISSING") for k in self.out}; self.d, self.v, self.h = d, v, h
        fid, approvals = self._approvals(d); self.rec_result = self.rec.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=approvals)      # the recorder's durable winner for the same content: a replay, not a second record
        self.issued = FM.SimPredictiveIssuer(self.issuer_store).lookup("fw-a", "ret-r86"); self.fw_ml_edge = self._ml_h1()
        return before == self.images(), before

def dump_images(images): return {n: {k: base64.b64encode(v).decode("ascii") for k, v in img.items()} for n, img in images.items()}
def load_images(j): return {n: {k: base64.b64decode(v) for k, v in img.items()} for n, img in j.items()}
def witness_json(w): return {"witness_id": w.witness_id, "namespace": w.namespace, "scope": list(w.scope), "cut_seq": w.cut_seq, "prior_hash": w.prior_hash, "stores": [[n, [list(p) for p in ks]] for n, ks in w.stores], "views": list(w.views), "lineage": list(w.lineage)}
def witness_load(j): return R.SimWitness(j["witness_id"], j["namespace"], tuple(j["scope"]), j["cut_seq"], j["prior_hash"], tuple((n, tuple(tuple(p) for p in ks)) for n, ks in j["stores"]), tuple(j["views"]), tuple(j["lineage"]))
SAME = ("value", "fw", "ml", "finals", "op", "recorded", "issuance", "fw_ml_edge")

def main(argv):
    if len(argv) != 3 or argv[1] not in ("run", "reopen"): print(__doc__); return 2
    cmd, d = argv[1], argv[2]
    if cmd == "run":
        f = Feed.new(); f.run(stages=f.cut); wit = f.cut("final"); rep = f.report(); os.makedirs(d, exist_ok=True)
        json.dump(dump_images(f.images()), open(os.path.join(d, "images.json"), "w")); json.dump(witness_json(wit), open(os.path.join(d, "witness.json"), "w"))
        json.dump({"namespace": NS, "roles": list(ROLES7), "witness_hash": wit.witness_hash, "report": rep}, open(os.path.join(d, "expected.json"), "w"), indent=1, sort_keys=True); print(json.dumps(rep, sort_keys=True)); return 0
    exp = json.load(open(os.path.join(d, "expected.json"))); images = load_images(json.load(open(os.path.join(d, "images.json")))); wit = witness_load(json.load(open(os.path.join(d, "witness.json"))))
    ow = O.open_replay(images, wit, trusted_hash=exp["witness_hash"], latest_hash=exp["witness_hash"], expect_namespace=exp["namespace"], compose=Feed.compose, readers_of=lambda f: f.readers(), expected_roles=tuple(exp["roles"]))
    f = ow.world; unchanged, before = f.replay(); f.cuts = []; rep = f.report(); same = {k: rep[k] for k in SAME} == {k: exp["report"][k] for k in SAME}
    print(json.dumps({"opened": ow.mode, "witness_hash": ow.witness_hash, "replay_status": f.status, "images_byte_identical_after_replay": unchanged, "report_equals_original": same, "roles": rep["roles"]}, sort_keys=True)); return 0 if (unchanged and same) else 1
if __name__ == "__main__": sys.exit(main(sys.argv))
