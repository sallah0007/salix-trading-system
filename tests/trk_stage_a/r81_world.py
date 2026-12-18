"""R81 SIM world (test support; imports of tests by runtime code are NOT allowed and none exist): the real assembly (Core, row store, acceptor, publication, Composition, Gateway) with the rows produced from values DERIVED through `stage_a.tracker.sim_value_chain` from bytes admitted into the Core's journal (the SAME journal the assembly's Core health uses: a second `TrackerCore` over `c._j` with a timeframe registry). SYNTHETIC; every port below is explicitly supplied and labelled."""
import dataclasses as dc, struct
from stage_a.errors import Refusal
from stage_a.core import time_family as TF
from stage_a.core.tracker_core import TrackerCore
from stage_a.schema.encoding import Ref
from stage_a.schema import independent as X
from stage_a.gateway import contracts as G, durable_final_store as D
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.tracker import row_publication as RP, row_acceptance as RA, sim_value_chain as V
from stage_a.candidate_s3a import sim_chain as SC
from stage_a.tracker.observation_snapshot import ObservationSnapshotAdapter as OA
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from stage_a.candidate_s3a import artifact_binding as AB
from . import test_r53_row_route_delivery as RR
from . import test_r79_binding_snapshots as B79, test_r76_wire_declaration as W, test_r70_candidate_adapter as T70
from .test_r53_row_route_delivery import GTAB, I, R, NONE_
from .test_r53_row_acceptance import T, FX, CP, Time, kw as rkw, SCHEMA, enc, dec, step_fn, H as RH, _ref_step, _i_enc, _i_dec
from .test_r24_core import facts
from .test_r44_snapshot_carrier import HI
from .test_r56_step1_batch103_composition_admission_order import Clock, Esc
from stage_a.candidate_s3a.sim_assembly import ThreadClock

REG = lambda: TF.TimeframeRegistry([("H4", "H1"), ("H1", "M15"), ("M15", None)])
FENCE, S, LAG, FIRST, OBS, NOW = 60, 2, 1, 54, 62, 20          # the R80 SYNTHETIC strict-settlement control values (not official)
def payload(x, y=3.0, tag=""): return ("x=%r;y=%r;%s" % (x, y, tag)).encode()
def decoder(b, f):
    """SYNTHETIC explicit decoder port (SIM_PAYLOAD_V0 ascii `x=<float>;y=<float>;<tag>`): NOT an adopted wire format"""
    d = dict(kv.split("=") for kv in b.decode().split(";")[:2]); return {k: float(v) for k, v in d.items()}
def rights_allowed(key, f, avail, asof): return V.RightsEvidence("ALLOWED", 0, "rights-syn-1")

class Chain(RR.RowRoute):
    """tests are NOT inherited (see below); `setUp` builds the world WITHOUT pre-built rows"""
    def setUp(self):
        a = self.a = RR.AB.Assembly("build"); self.c, o = a.build(); self.o = o; rig = a.rig
        self.rows = RS.PendingRowStore(rig.store, T); self.acc = RA.RowAcceptor(rig.journals, self.rows, T, Time(20), CP()); self.chain = {}; self.obs = TrackerCore(self.c._j, simulation=True, timeframes=REG())
        self.auth = SC.SimJointAuthority(); self.auth.put_program(B79.art()); self.auth.put_ceiling(B79.cart()); self.rights = rights_allowed; self.wm = {"H4": 9, "H1": 20}; self.deriv = {}; self.chains = {}
        self.step_log = []
    # ---- admitted world ----
    def admit(self, bar, x, y=3.0, av=8, tf="H1", vint="ORIGINAL_AS_OBSERVED", tag="", instrument="XAUUSD"):
        f = facts(timeframe=tf, bar_identity=bar, instrument=instrument); r = self.obs.admit_observation(f, payload(x, y, tag), av, vint); return r, self.obs.obs_key(f)
    def adapter(self, pc=lambda k, f: True): return OA(self.obs, parent_complete=pc, watermark_source=self.wm.get)
    def chain_obj(self, **kw):
        """the reusable OPT-IN candidate-package path (R82), bound to THIS world's Core and ports; `kw` overrides the ports for a control"""
        pb = B79.PA; name = B79.RA.target_id.decode()
        ev = dict(program_bytes=pb, meta=T70.META, decl=W.decl_of(pb, name), ceiling_ref="ceil-syn-1", ceiling_values=dict(B79.CEIL2), wire_declared=[1], opcode_mapping=dict(B79.Z.OPCODES), program_ref=B79.RA, operator_set_version=B79.OPSET,
                  ceiling_pin=B79.RC, expected_program_ref_type="PROGRAM_REF_SYN", expected_ceiling_ref_type="CEILING_REF_SYN")
        a = dict(core=self.obs, adapter=self.adapter(), decoder=decoder, rights_port=lambda *x: self.rights(*x), input_names=("x", "y"), authority=self.auth, eval_kw=ev, program_digest=B79.Z.program_digest_of_bytes(B79.PA)[1], held_inputs=HI); a.update(kw)
        return SC.SimValueChain(**a)
    def derive(self, fence=20, asof=None, tf="H1", rights=None, **kw):
        ch = self.chain_obj(**({"rights_port": rights} if rights else {}), **({"decoder": kw["decoder"]} if "decoder" in kw else {}))
        return ch.derive(fence, asof, tf)
    def evaluate(self, d, program=None, ref=None, auth=None, **kw):
        over = {}
        if program is not None or ref is not None:
            pb = program or B79.PA; r = ref or B79.RA; over = dict(program_bytes=pb, decl=W.decl_of(pb, r.target_id.decode()), program_ref=r)
        ch = self.chain_obj(**({"authority": auth} if auth else {})); over.update(kw); return ch.evaluate(d, **over)
    def row_ref(self, d, i, value): return self.chain_obj().row_ref(d, i, value)
    def resolve_inputs(self, decl): return self.chain_obj().resolve_inputs(decl)
    def build_chain(self, tag, steps):
        """steps: [(bar, x, y, avail, fence)] - each step admits its bar, derives, evaluates and commits the row from the EVALUATED value"""
        fk = self.o[tag][0]; mh = RR.AM.read_accepted_manifest(self.a.rig.journals.journal(fk.namespace()), self.a.rig.store, fk).manifest_hash
        fixed = dict(FX, feature_id=RR.FA if tag == "A" else RR.FB, feature_version=fk.feature_version, quant_manifest_hash=bytes.fromhex(mh), instrument_id=I, timeframe_id=I, materialization_version="mrow")
        ch = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.rows); out, ph = [], None; self.values = []
        for i, (bar, x, y, av, fence) in enumerate(steps):
            self.admit(bar, x, y, av); self.admit("P4", 1.0, 1.0, 5, "H4"); d = self.derive(fence); v, rep = self.evaluate(d); self.values.append(v); ref, hh = self.row_ref(d, i, v)
            k = dict(rkw(i, origin=ph is None), event_time=30 + i); k["input_refs_and_hashes"] = ((ref, hh),)
            row, rc = ch.step(step_fn, ph, {"x": v}, **k); out.append((row, rc)); ph = rc.row_hash
        self.chain[tag] = out; self.o[tag][1]._gf = lambda proj, c=self.c, rw=self.a.raws[tag]: RR._gw(proj, c, rw); return out
    def accept(self, h):
        row = self.acc._rows.load(h); pred = None if row.predecessor_row_hash is None else self.acc._rows.load(row.predecessor_row_hash.hex())
        res = VR.verify_row_step(row=row, predecessor=pred, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc, resolve_inputs=self.resolve_inputs, input_symbols={"x": 0},
            recompute_row_hash=lambda r: X.row_hash(RS.independent_dict(T, r), T.enums).hex(), expect_row_hash=h, schema_registry=lambda v: __import__("copy").deepcopy(SCHEMA))
        ev = Ref("VERIFICATION_EVIDENCE_REF", b"row-step", b"v1", bytes.fromhex(res.result_hash))
        return res, self.acc.accept(h, verification_result=res, verification_evidence_ref=ev, currentness_state="CURRENT", status_event="PUBLISHABLE")
    def publish(self, tag, i):
        fk, co = self.o[tag][0], self.o[tag][1]; h = self.chain[tag][i][1].row_hash; self.accept(h)
        return RP.RowPublication(co._path, self.a.rig.journals, self.rows, T, self.a.rig.store).publish(fk, h, "SIM_CUR", sequence=i + 1, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol"))
    # ---- strict-settlement consumers (the R80 synthetic control: legacy shortcut OFF, first 54, fence 60, S 2, lag 1, observe 62) ----
    def wire(self, tag="B"):
        co = self.o[tag][1]; g = co.gateway; self.clock = ThreadClock(FIRST)
        g.final_store = D.DurableFinalResolutionStore(self.a.raws[tag], time_port=self.clock); g.set_settlement_authority(G.SettlementPolicy(S, LAG)); g.health_escalation = Esc(); g.legacy_fixture_scope = None
        assert g.legacy_fixture_scope is None
    def consume(self, tag, n, step, *, snapshot=None, which=("fw", "ml"), pending=True, intent=None):
        """each consumer call is first made at FIRST (pending: RESOLUTION_BEFORE_SETTLEMENT) and decided at OBS; returns {fw: Binding|exception, ml: row|exception}"""
        fk, co, r0, b, e = self.o[tag]; e = dc.replace(e, expected_projection=self.chain[tag][0][0].published_projection_name); k = dict(binding=b, now=NOW, ref=R("hl-" + n), resolved_at=NOW - 1, tables=GTAB); res = self.res
        calls = {"fw": lambda: co.deliver("fw-" + n, FI("FW", "M-" + n, "XAUUSD", "W" + n), e, I, I, step, FENCE, res, snapshot=snapshot, intent=intent, **k),
                 "ml": lambda: co.deliver_ml("ml-" + n, FI("ML", "D-" + n, "XAUUSD", "W" + n), e, I, I, step, FENCE, res, row_id="row-" + n, generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "R81"), intent=intent, **k)}
        out = {}
        for w in which:
            self.clock.t = FIRST
            if pending:                                                                          # a NEW window is first admitted pending; a REPLAY (pending=False) goes straight to the stored/decided outcome
                try: calls[w]()
                except Refusal as x:
                    if x.code != "RESOLUTION_BEFORE_SETTLEMENT": raise                 # R85: an intent/validity refusal from the owning writer is the call's result, not a fixture assertion
            self.clock.t = OBS
            try: out[w] = calls[w]()
            except Exception as x: out[w] = x
        return out
    def consume_checked(self, tag, n, step, d, value, *, snapshot=None, which=("fw", "ml"), pending=True):
        """R82: every SIM validation BEFORE the consumer effect (recheck of the pinned derivation incl. fresh rights; snapshot-to-derivation relation), then the consume, then the external bridge on both entries against the STORED row. Returns (outcomes, problems)."""
        ch = self.chain_obj(); ch.recheck(d)
        if snapshot is not None: ch.snapshot_guard(snapshot, d)
        out = self.consume(tag, n, step, snapshot=snapshot, which=which, pending=pending); row = self.chain[tag][step][0]; pd = B79.Z.program_digest_of_bytes(B79.PA)[1]; probs = {}
        if "fw" in out and isinstance(out["fw"], G.Binding): probs["fw"] = V.consumed_row_problems(out["fw"].entry, d, value, step_index=step, program_digest=pd, row=row)
        if "ml" in out and getattr(out["ml"], "included", False): probs["ml"] = V.consumed_row_problems(out["ml"].bindings[0].entry, d, value, step_index=step, program_digest=pd, row=row)
        return out, probs
    def go(self, steps, publish=(0,), tag="B"):
        self.build_chain(tag, steps)
        for i in publish: self.publish(tag, i)
        self.res = self.o[tag][1].recover_publication(self.o[tag][0]); self.wire(tag)
