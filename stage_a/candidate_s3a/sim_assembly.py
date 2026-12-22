"""R86 OPT-IN SIMULATION ASSEMBLY (candidate package; imports NO test, no pytest/unittest; no default module imports it; NOT authority, NOT a Tracker readiness claim; labels SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED).
The world classes are the R81/R83 test-world code FACTORED OUT UNCHANGED in behaviour (`Chain`, `RouteWorld`), with the R53 `Assembly.build` fixture, over the vendored SYNTHETIC fixtures in `sim_fixtures` (test-grade placeholders, not governed values)."""
import threading
import dataclasses as dc, struct
from stage_a.errors import Refusal
from stage_a.core import time_family as TF
from stage_a.core.tracker_core import TrackerCore
from stage_a.schema.encoding import Ref
from stage_a.schema import independent as X
from stage_a.gateway import contracts as G, durable_final_store as D
from stage_a.gateway.contracts import SimulatedGateway
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker import composition as CO, sim_publication_path as SP, row_publication as RP, row_acceptance as RA, sim_value_chain as V, accepted_manifest as AM
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.candidate_s3a import sim_chain as SC, artifact_binding as AB, sim_route as SR
from stage_a.tracker.observation_snapshot import ObservationSnapshotAdapter as OA_
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from .sim_fixtures import fx_r79_binding_snapshots as B79, fx_r76_wire_declaration as W, fx_r70_candidate_adapter as T70
from .sim_fixtures.fx_fixtures import Rig, package, momentum_manifest, SIM_CONF
from .sim_fixtures.fx_boundaries import T as _BT, I, _entry, R
from .sim_fixtures.fx_r29_intake_order import issue, br, rec
from .sim_fixtures.fx_r25_scheduler import core, ver
from .sim_fixtures.fx_r24_core import NONE_, adm, facts
from .sim_fixtures.fx_r37_sim_publication_path import SPEC, supplied
from .sim_fixtures.fx_r37_stored_values import SER, H
from .sim_fixtures.fx_r53_real_assembly_base import FA, FB, EM
from .sim_fixtures.fx_r50_status_emitter import MAP
from stage_a.tracker.status_emitter import StatusEmitter
from .sim_fixtures.fx_r53_row_route_delivery import GTAB, _gw
from .sim_fixtures.fx_r53_row_acceptance import T, FX, CP, Time, kw as rkw, SCHEMA, H as RH, _ref_step, _i_enc, _i_dec
from .sim_fixtures.fx_r53_state_rows import step_fn, enc, dec
from .sim_fixtures.fx_r44_snapshot_carrier import HI
from .sim_fixtures.fx_r56_step1_batch103_composition_admission_order import Clock, Esc

class ThreadClock(Clock):
    """R92 G (SIM fixture; NOT a qualified Tracker clock; no production time changed). The consume helper sets the governed time to FIRST (a pending attempt) then OBS (the decision). With ONE shared `.t`, two writers racing for the same operation reset each other's time mid-decision (the Manager's deterministic R91 mechanism: B's FIRST made A's decision refuse RESOLUTION_BEFORE_SETTLEMENT and doubled the evaluations). Each thread now keeps its OWN governed time; a thread that never set one sees the value last set by the thread that created the clock. Settlement semantics, the policy and the stored finals are unchanged."""
    def __init__(s, t=0): s._tl = threading.local(); s._owner = threading.get_ident(); s._d = t
    @property
    def t(s): return getattr(s._tl, "t", s._d)
    @t.setter
    def t(s, v):
        s._tl.t = v
        if threading.get_ident() == s._owner: s._d = v
def _eq(a, b):
    if a != b: raise Refusal(repr(a), code="SIM_ASSEMBLY_BUILD_UNEXPECTED_HELD")
def _ne(a, b):
    if a == b: raise Refusal(repr(a), code="SIM_ASSEMBLY_BUILD_UNEXPECTED_HELD")
def _gt(a, b):
    if not a > b: raise Refusal(repr(a), code="SIM_ASSEMBLY_BUILD_UNEXPECTED_HELD")
def _gr(proj, c, raw):
    g = SimulatedGateway(T_BOUND, proj, watermark=100, health_source=c, allow_shape_only_health=False, allow_simulation_status=True); g.final_store = D.DurableFinalResolutionStore(raw)
    return g
T_BOUND = _BT

class Assembly:
    def build(self, declare_base=True, base_raw=False, stored=True, separate_base_source=False, learned=None):
        """R91: `learned` (a sim_learned.LearnedSpec, opt-in) replaces the BASE feature (tag B) by a LEARNED construction with its own symbol and wire id; None = the neutral base7, exactly as before"""
        from . import sim_learned as LN
        self.learned = learned; self.wire_b = LN.WIRE if learned else FB; self.anchors = LN.AnchorLedger()
        rig = Rig(fits=LN.FITS, ancestry_resolver=LN.genuine_resolver, upstream_metadata_source=learned.metadata_source) if learned else Rig()
        if learned: self.anchors.capture(rig.pipe)
        c = core(); out = {}; raw = None; self.base_series = [x + 7 for x in SER]; self.rig, self.raws, self.fks, self.pkgs = rig, {}, {}, {}
        if base_raw: adm(c, bar_identity="raw"); raw = c.obs_key(facts(bar_identity="raw"))                          # a persisted RAW observation the BASE derives from (recorded closure)
        for tag, cand, fid, rid, att, win, F in (("A", "cand-1", "mom3", "REQ-1", "ATT-1", 3, FA), ("B", "cand-2", LN.SYMBOL if learned else "base7", "REQ-2", "ATT-2", 5, self.wire_b)):
            lrn = learned if (learned and tag == "B") else None
            oid = OA.order_id_for(cand); pkg = package(momentum_manifest(feature_id=fid, window=win, **({"fit_refs": LN.FR} if lrn else {})), order_id=oid, request_id=rid, attempt_id=att, package_id="PKG-" + rid); pkg = lrn.apply(pkg) if lrn else pkg; a = admit(pkg, accepted_fit_generations=rig.fits, conformance=SIM_CONF)
            issue(rig.claims, rec(CANDIDATE_IDENTITY=cand), subject_key=a.subject_key); abs_(rig.claims, oid, br(CANDIDATE_IDENTITY=cand)); fk = a.feature_key
            sj = ObjectStoreJournal(rig.store, "SIMPUB-%s-%s" % (fk.scope.instrument, tag), "w"); sj.acquire_epoch(); path = SP.SimulationPublicationPath(rig.store, rig.journals.journal(fk.namespace()), sj, SPEC)
            co = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=c, path=path, gateway_factory=lambda proj, c=c, rw=self.raws.setdefault(tag, InMemoryObjectStore()): _gr(proj, c, rw), upstream={fk.key(): ("UP",)} if tag == "A" else ({fk.key(): (raw,)} if raw else {}))
            SRC_ = (self.base_series if (separate_base_source and tag == "B") else SER); si = dict(bindings={"close": {"ref": "SRC/close", "hash": H(SRC_)}}, fetch=lambda ref, S_=SRC_: S_, series_hash=H)
            ver(c, "UP", version="1", at=9, age=50) if tag == "A" else None
            r = co.accept_and_publish(pkg, supplied(feature_id=F), None, sequence=1, now=10, max_age=50, stored_inputs=si if stored else None, l2_applicability=None if stored else CO.L2Applicability('SCOPE-REF-SUPPLIED', 'CONTRACT-REF-SUPPLIED', False), status_emitter=StatusEmitter(path, kind_to_token=MAP), emit=EM())
            _eq((tag, r.status), (tag, "PUBLISHED_SIMULATION" if stored else "PUBLISHED_SIMULATION_L2_NOT_PASS")); _gt(r.published_rows, 0)
            b = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(fk.key(), b, "assoc-" + tag); self.fks[tag] = fk; out[tag] = (fk, co, r, b, _entry(fid=F, ver=fk.feature_version))
        _ne(out["A"][0].key(), out["B"][0].key()); (c.declare_ancestry_complete(out["B"][0].key(), "src-base") if declare_base else None)                                            # ONLY the BASE feature's own ancestry (supplied ref)
        return c, out

REG = lambda: TF.TimeframeRegistry([("H4", "H1"), ("H1", "M15"), ("M15", None)])
FENCE, S, LAG, FIRST, OBS, NOW = 60, 2, 1, 54, 62, 20
def window_identities(n="a"):
    """R90: the FW and ML window identities of operation suffix `n`, defined ONCE (the deliver calls below use the same construction)"""
    return FI("FW", "M-" + n, "XAUUSD", "W" + n), FI("ML", "D-" + n, "XAUUSD", "W" + n)          # the R80 SYNTHETIC strict-settlement control values (not official)
def payload(x, y=3.0, tag=""): return ("x=%r;y=%r;%s" % (x, y, tag)).encode()
import re as _re
_NUM_P = r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?"
PAYLOAD_RE = _re.compile(r"x=(" + _NUM_P + r");y=(" + _NUM_P + r");(.*)\Z", _re.S)      # R107: the ONE SIM_PAYLOAD_V0 grammar as DATA (a compiled pattern), shared by `parse_payload` and the Feed's inline reader so no second interpretation and no new traced call edge exists
def parse_payload(b):
    """R107: the ONE SIM_PAYLOAD_V0 interpretation (`x=<number>;y=<number>;<opaque tag>`; NOT an adopted wire format): ASCII bytes, the FIRST field is x, the SECOND is y, everything after the second ';' is an OPAQUE tag (never parsed, may contain anything incl. 'x=' and ';'); numerics are plain finite decimals. Failures are the typed hold SIM_PAYLOAD_V0_MALFORMED_HELD."""
    import math
    bad = lambda w: Refusal(w, code="SIM_PAYLOAD_V0_MALFORMED_HELD")
    if type(b) is not bytes: raise bad("type")
    try: t = b.decode("ascii")
    except UnicodeDecodeError: raise bad("ascii")
    m = PAYLOAD_RE.match(t)
    if m is None: raise bad("fields")
    x, y = float(m.group(1)), float(m.group(2))
    if not (math.isfinite(x) and math.isfinite(y)): raise bad("finite")
    return x, y, m.group(3)
def decoder(b, f):
    """SYNTHETIC explicit decoder port (SIM_PAYLOAD_V0, `parse_payload`): NOT an adopted wire format"""
    x, y, _tag = parse_payload(b); return {"x": x, "y": y}
def rights_allowed(key, f, avail, asof): return V.RightsEvidence("ALLOWED", 0, "rights-syn-1")

def _no_attempt_time_source(recover=False): raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_NOT_PROVIDED_HELD")
ATTEMPT_TIME = _no_attempt_time_source      # R116 (item 10): the SHIPPED default is NO source. An explicit, durable, process-safe SIM source (`sim_attempt_time.DurableAttemptTime`, built with `recover=`) is installed by the caller; a recovery / strict (V6) path with none is held before any effect
LEGACY_ATTEMPT_TIME = lambda: Time(20)      # the isolated OLD-profile default: an in-memory counter for a FRESH in-process world of a profile below V6; never used on a reopen / resume of a strict V6 world
def attempt_time(recover=False, required=False):
    f = ATTEMPT_TIME
    if f is _no_attempt_time_source:
        if required: _no_attempt_time_source(recover)
        return LEGACY_ATTEMPT_TIME()
    p = f(recover)
    if required and getattr(type(p), "SIM_DURABLE", False) is not True: _no_attempt_time_source(recover)      # a strict V6 recovery accepts only the durable, witnessed SIM source (never an in-memory counter)
    return p
class Chain:
    """`setUp` builds the world WITHOUT pre-built rows (R86: the former test-world class, no TestCase base, no test import)"""
    def setUp(self):
        a = self.a = Assembly(); self.c, o = a.build(learned=getattr(self, "learned_spec", None)); self.o = o; rig = a.rig
        self.rows = RS.PendingRowStore(rig.store, T); self.acc = RA.RowAcceptor(rig.journals, self.rows, T, attempt_time(False), CP()); self.chain = {}; self.obs = TrackerCore(self.c._j, simulation=True, timeframes=REG())
        self.auth = SC.SimJointAuthority(); self.auth.put_program(B79.art()); self.auth.put_ceiling(B79.cart()); self.rights = rights_allowed; self.wm = {"H4": 9, "H1": 20}; self.deriv = {}; self.chains = {}
        self.step_log = []
    # ---- admitted world ----
    def admit(self, bar, x, y=3.0, av=8, tf="H1", vint="ORIGINAL_AS_OBSERVED", tag="", instrument="XAUUSD"):
        f = facts(timeframe=tf, bar_identity=bar, instrument=instrument); r = self.obs.admit_observation(f, payload(x, y, tag), av, vint); return r, self.obs.obs_key(f)
    def adapter(self, pc=lambda k, f: True): return OA_(self.obs, parent_complete=pc, watermark_source=self.wm.get)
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
        fk = self.o[tag][0]; mh = AM.read_accepted_manifest(self.a.rig.journals.journal(fk.namespace()), self.a.rig.store, fk).manifest_hash
        fixed = dict(FX, feature_id=FA if tag == "A" else self.a.wire_b, feature_version=fk.feature_version, quant_manifest_hash=bytes.fromhex(mh), instrument_id=I, timeframe_id=I, materialization_version="mrow")
        ch = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.rows); out, ph = [], None; self.values = []
        for i, (bar, x, y, av, fence) in enumerate(steps):
            self.admit(bar, x, y, av); self.admit("P4", 1.0, 1.0, 5, "H4"); d = self.derive(fence); v, rep = self.evaluate(d); self.values.append(v); ref, hh = self.row_ref(d, i, v)
            k = dict(rkw(i, origin=ph is None), event_time=30 + i); k["input_refs_and_hashes"] = ((ref, hh),)
            row, rc = ch.step(step_fn, ph, {"x": v}, **k); out.append((row, rc)); ph = rc.row_hash
        self.chain[tag] = out; self.o[tag][1]._gf = lambda proj, c=self.c, rw=self.a.raws[tag]: _gw(proj, c, rw); return out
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
        ps = {} if getattr(self, "settlement", None) is None else {"parent_settlement": self.settlement}      # R112 (opt-in, SIM): the strict profile V6 binds ONE parent-settlement port; absent = the former call exactly
        h1 = getattr(self, "h1", None) or {}      # R87: OPTIONAL per-consumer H1 carriers forwarded through Composition (omitted: the former call exactly)
        calls = {"fw": lambda: co.deliver("fw-" + n, FI("FW", "M-" + n, "XAUUSD", "W" + n), e, I, I, step, FENCE, res, snapshot=snapshot, intent=intent, **({"consumer_h1": h1["FW"]} if "FW" in h1 else {}), **ps, **k),
                 "ml": lambda: co.deliver_ml("ml-" + n, FI("ML", "D-" + n, "XAUUSD", "W" + n), e, I, I, step, FENCE, res, row_id="row-" + n, generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "R81"), intent=intent, **({"consumer_h1": h1["ML"]} if "ML" in h1 else {}), **ps, **k)}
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


class RouteWorld(Chain):
    recipient = None      # R123 (SIM, optional): a separate recipient-side evidence store (`sim_consumer_evidence.RecipientEvidence`) that observes what the ACTUAL owning deliver call returned; the world never reads it back
    def setUp(self):
        super().setUp(); self.rights = lambda key, f, av, asof: V.RightsEvidence("ALLOWED", 0, "rights-syn-1", None, 1)          # a VERSIONED supplied rights evidence (the strict use basis requires a version)
    def make(self, tag="B", n="a", step=0, pending=True, ledger_store=None):
        """-> (route, row_hashes) ; the route's ports are the world's actual owning calls"""
        fk, co = self.o[tag][0], self.o[tag][1]; mh = AM.read_accepted_manifest(self.a.rig.journals.journal(fk.namespace()), self.a.rig.store, fk).manifest_hash
        fixed = dict(FX, feature_id=FA if tag == "A" else self.a.wire_b, feature_version=fk.feature_version, quant_manifest_hash=bytes.fromhex(mh), instrument_id=I, timeframe_id=I, materialization_version="mrow")
        self.rc = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.rows); self.ph = None; self.hashes = []; self.row_tag = tag
        rp = RP.RowPublication(co._path, self.a.rig.journals, self.rows, T, self.a.rig.store); ch = self.chain_obj(strict=True)
        def commit(i, d, v):
            ref, hh = ch.row_ref(d, i, v); k = dict(rkw(i, origin=self.ph is None), event_time=30 + i); k["input_refs_and_hashes"] = ((ref, hh),)
            row, rc = self.rc.step(step_fn, self.ph, {"x": v}, **k); self.ph = rc.row_hash; self.hashes.append(rc.row_hash); self.chain.setdefault(tag, []).append((row, rc)); return rc.row_hash
        def published(h):
            pub = co._path.published_row_for(h); auth, _ = rp.authoritative_inputs(fk, h, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol")); return pub, auth, self.rows.load(h)
        def deliver(kind, d, v, snapshot, intent=None):
            rq = ("fw-" if kind == "FW" else "ml-") + n
            if self.recipient is not None: self.recipient.issue(kind, rq)      # R124: the dispatch is recorded BEFORE the owning call; only a frozen, issued request can be observed
            o = self.consume(tag, n, intent.step, snapshot=snapshot, which=(kind.lower(),), pending=pending, intent=intent)[kind.lower()]
            if isinstance(o, Exception): raise o
            if self.recipient is not None: self.recipient.observe(kind, rq, o, stored_outcome(kind))      # RAW and provisional; the stages come from `leg_committed` after the route's own decision      # R123: the recipient observes the object the owning call RETURNED, against the owning Gateway store's own stored outcome
            return o
        def receipt(kind, d, o):
            rid = ("fw-" if kind == "FW" else "ml-") + n; fs = co.gateway.final_store; e = o.entry if kind == "FW" else o.bindings[0].entry
            return any(getattr(so, "request_id", None) == rid and so.entry.published_projection_bits == e.published_projection_bits and so.entry.canonical_transition_ref == e.canonical_transition_ref for _, so in fs.outcomes())
        def intent_fields(kind):
            """SUPPLIED synthetic owning-path selectors of the consumer request the route is about to make (request id, FinalResolutionIdentity parts, instrument/timeframe ids, fence); the GATEWAY compares them with the actual call"""
            i = FI(kind, ("M-" if kind == "FW" else "D-") + n, "XAUUSD", "W" + n)
            return dict(request_id=("fw-" if kind == "FW" else "ml-") + n, consumer_id=i.consumer_id, scope=i.scope, binding_id=i.manifest_or_dataset_binding_id, window_fence_id=i.window_fence_id, instrument_id=I, timeframe_id=I, fence=FENCE)
        def stored_outcome(kind):
            """read-only owning lookup: the Gateway final store's stored outcome for this window identity (None when none is stored); never evaluates"""
            return co.gateway.final_store.outcome_for(FI(kind, ("M-" if kind == "FW" else "D-") + n, "XAUUSD", "W" + n))
        def row_projection(h): return self.rows.load(h).published_projection_bits
        def pending_rows(): return [(k.rsplit("/", 1)[1], self.rows.load(k.rsplit("/", 1)[1])) for k in sorted(self.a.rig.store._i._d) if k.startswith("SIMULATION/pending-row/")]      # R87: the DURABLE pending rows (read only)
        def adopt_row(h):
            """R87 restart: continue the committed-row chain from an EXISTING durable row (predecessor of the next commit); never creates a row"""
            if h in self.hashes: return
            self.ph = h; self.hashes.append(h)
        def replay(kind, d, v, snapshot): return self.consume(tag, n, step, snapshot=snapshot, which=(kind.lower(),), pending=False)[kind.lower()]
        self.ledger = SR.PinLedger(ledger_store or SimulationStore(InMemoryObjectStore()))
        return SR.SimStrictRoute(ch, self.ledger, dict(commit_row=commit, accept_row=lambda h: self.accept(h), publish_row=lambda h: self.publish(tag, self.hashes.index(h)), published=published, deliver=deliver, receipt=receipt, replay=replay, leg_committed=(lambda kind, receipt, o: None if self.recipient is None else self.recipient.commit(kind, ("fw-" if kind == "FW" else "ml-") + n, stored_outcome(kind))), intent_fields=intent_fields, row_projection=row_projection, stored_outcome=stored_outcome, pending_rows=pending_rows, adopt_row=adopt_row))
    def go_route(self, steps=((("P1", 110.0, 3.0, 8, 20)),), tag="B"):
        """supplied raw observations -> Core (admit) -> route.derive -> evaluate -> record -> accept -> publish; leaves the world ready for route.use"""
        r = self.make(tag); out = []
        for i, (bar, x, y, av, fence) in enumerate(steps):
            self.admit(bar, x, y, av); self.admit("P4", 1.0, 1.0, 5, "H4"); d = r.derive(fence); v, _ = r.evaluate(d); h = r.record(i, d, v); r.accept(d, v, h); r.publish(d, v, h); out.append((d, v, h))
        self.o[tag][1]._gf = lambda proj, c=self.c, rw=self.a.raws[tag]: _gw(proj, c, rw); self.res = self.o[tag][1].recover_publication(self.o[tag][0]); self.wire(tag); return r, out
