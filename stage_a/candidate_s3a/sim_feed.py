"""R86 OPT-IN SIMULATION FEED (candidate package; imports NO test; no default module imports it; NOT authority, NOT a Tracker readiness claim; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every input is SYNTHETIC, nothing is a real feed).
ONE runnable assembly, from supplied synthetic observation bytes to both consumers, the approved recording and a COLD RESTART, over SEVEN durable store roles populated from ONE history:
  rows (rows/publications/claims/feature journals) | outcomes (Gateway final store) | core (Tracker Core journal) | ledger (decided-view pins + operation records) | audit (approval-id digests) | derived (approved derived records) | issuer (predictive issuance)
Reproducible (fresh interpreter, repository root as the working directory, no test on the path):
  python -B -m stage_a.candidate_s3a.sim_feed run <DIR>        build, run the feed to the final cut, write the images, the witness and the EXTERNAL expectation
  python -B -m stage_a.candidate_s3a.sim_feed reopen <DIR>     a NEW process: verify the externally expected role set and witness, rebuild Composition+Gateway+route over COPIES, replay READ-ONLY by exact durable identity
R89 notes: the Feed issuance now binds the ML-leg pinned forecast time when that leg carries an H1 (default Feed: none, typed edge SIM_FEED_ML_LEG_HAS_NO_H1_HELD); a REAL MLConsumerPath.consume over THIS Gateway is not built here (its R56 consume world owns its own Gateway/authority/registries: external dependency, see test_r89_fw_ml_forecast_time).
No caller-returned assembled Composition, no retained world between the two processes, no second Gateway, no supplied expected value used as an output."""
import base64, copy, hashlib, json, math, os, struct, sys, types
from ..errors import Refusal
from ..core.tracker_core import TrackerCore
from ..storage.byte_primitives import domain_hash
from . import sim_health_watch as HW
from . import sim_authority as AU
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
ROLES = ("audit", "authority", "core", "derived", "issuer", "ledger", "outcomes", "rows")      # sorted; the EXACT role set expected from OUTSIDE the image (R87: EIGHT roles, `authority` is the separately pinned synthetic authority source)
STEPS = (("P1", 110.0, 3.0, 8, 20), ("P2", 990.0, 3.0, 10, 21))      # R86 brief P1/P2: snapshot fence 28
OP = "o"; RET = "ret-r86"; SNAP = 28; PLAN_KEY = "sim-feed/plan/" + OP
DERIVED_PROFILE_KEYS = frozenset(("closure_digest", "principals_digest"))      # R112: the strict profile V4+ records these two DERIVED digests in the plan config (R111 defect: a cold reopen of a V4/V5 plan was refused as a malformed config); they are optional strings, never defaults, so every historical plan stays byte-identical
DEFAULT_CFG = {"op": OP, "ret": RET, "p4": [1.0, 1.0, 5, "H4"], "save": [10, 10], "rights_through": 10, "approval_t": 10, "approval_ids": ["C-R86", "P-R86"], "required": [], "extras": [], "fw_ml": None, "learned": None, "issued": None, "strict_loss": False, "profile": None}      # R88: EXPLICIT, pinned SIM inputs; every default equals the former hardwired value and is written into the plan (a resume or a cold open uses the plan's, never a guess)
INT_LIMIT = 2 ** 62      # R101 item 25, extended by R102: the ONE SIM range for every integer time / availability / fence field (steps, p4, save, rights, approval, extras, restore); NOT a governed cutoff, only the bound at which the SIM refuses typed instead of failing in a string conversion
def check_steps(steps):
    """R89: the step plan is validated and DETACHED (tuple of tuples) up front, before any store or effect: a mutable list handed in can no longer change the run afterwards, and an unsupported shape is a typed hold, never an IndexError or a late INCONSISTENT. The supported shape is exactly TWO distinct observations (bar, x, y, availability, fence) with finite float values, availability < fence, nondecreasing availability and strictly increasing fences (a genuine duplicate observation admission is exercised separately at `Assembly.admit`)."""
    import math
    bad = lambda d: Refusal(d, code="SIM_FEED_STEPS_MALFORMED_HELD")
    if type(steps) not in (tuple, list): raise bad("steps")
    if len(steps) != 2: raise Refusal("%d steps" % len(steps), code="SIM_FEED_STEPS_SHAPE_UNSUPPORTED_HELD")
    out = []
    for st in steps:
        if type(st) not in (tuple, list) or len(st) != 5: raise bad("step")
        bar, x, y, av, fence = st
        if type(bar) is not str or not bar or type(x) is not float or type(y) is not float or not (math.isfinite(x) and math.isfinite(y)): raise bad("bar or values")
        if type(av) is not int or type(fence) is not int or av < 0 or fence < 0 or av >= fence or fence >= INT_LIMIT: raise bad("availability or fence")      # R102: compared BEFORE any conversion to text
        out.append((bar, x, y, av, fence))
    if out[0][0] == out[1][0] or out[0][3] > out[1][3] or out[0][4] >= out[1][4]: raise bad("order or duplicate bar")
    return tuple(out)
def _plan_cfg(cfg):
    c = dict(cfg)
    if c.get("profile") is None: c.pop("profile", None)      # R108: legacy and non-profile plans stay byte-identical; the versioned profile is recorded only when selected
    if c.get("strict_loss") is False: c.pop("strict_loss")      # R103: legacy plans stay byte-identical; strict is recorded only when selected
    return c
def check_cfg(cfg):
    """typed validation of a supplied SIM configuration (unknown keys, wrong types and negative times are typed holds); omitted keys take the safe defaults above"""
    out = dict(DEFAULT_CFG)
    if cfg is not None:
        if type(cfg) is not dict or set(cfg) - set(DEFAULT_CFG) - DERIVED_PROFILE_KEYS: raise Refusal("config", code="SIM_FEED_CONFIG_MALFORMED_HELD")
        for k_ in DERIVED_PROFILE_KEYS:      # a plain loop (no generator: the committed R99 trace pins the exact call edges)
            if k_ in cfg and type(cfg[k_]) is not str: raise Refusal("config", code="SIM_FEED_CONFIG_MALFORMED_HELD")
        out.update(cfg)
    ints = lambda v: type(v) is int and 0 <= v < INT_LIMIT      # R101 item 25: an overflowing integer is a typed hold too
    p4 = out["p4"]
    if p4 is not None and type(p4) in (list, tuple) and any(type(x) is float and not math.isfinite(x) for x in p4[:2]): raise Refusal("p4", code="SIM_FEED_CONFIG_NONFINITE_VALUE_HELD")      # R101 item 25: nan / inf never enter a plan, a recorder or a restore
    if type(out["extras"]) in (list, tuple) and any(type(e) in (list, tuple) and any(type(x) is float and not math.isfinite(x) for x in e[2:4]) for e in out["extras"]): raise Refusal("extras", code="SIM_FEED_CONFIG_NONFINITE_VALUE_HELD")
    ok = (type(out["op"]) is str and bool(out["op"]) and "/" not in out["op"] and type(out["ret"]) is str and bool(out["ret"]) and (p4 is None or (type(p4) in (list, tuple) and len(p4) == 4 and all(type(x) is float for x in p4[:2]) and ints(p4[2]) and p4[3] == "H4"))
          and type(out["save"]) in (list, tuple) and len(out["save"]) == 2 and all(ints(x) for x in out["save"]) and out["save"][1] >= out["save"][0] and ints(out["rights_through"]) and ints(out["approval_t"])
          and type(out["approval_ids"]) in (list, tuple) and len(out["approval_ids"]) == 2 and all(type(x) is str and x for x in out["approval_ids"]) and out["approval_ids"][0] != out["approval_ids"][1])
    if not ok or type(out["strict_loss"]) is not bool or out["profile"] not in (None, "SIM_STRICT_CONNECTED_V1", "SIM_STRICT_CONNECTED_V2", "SIM_STRICT_CONNECTED_V3", "SIM_STRICT_CONNECTED_V4", "SIM_STRICT_CONNECTED_V5", "SIM_STRICT_CONNECTED_V6"): raise Refusal("config", code="SIM_FEED_CONFIG_MALFORMED_HELD")      # R103: the opt-in STRICT recovery mode is an explicit boolean config key (default False = legacy; written into a plan ONLY when True so every legacy plan is byte-identical)
    if out["fw_ml"] not in (None, "ML_FW_AUGMENTED", "ML_STANDALONE"): raise Refusal("fw_ml", code="SIM_FEED_CONFIG_MALFORMED_HELD")      # R90: opt-in H1 carriers for the FW and ML legs (the generation authority class); an unknown class is held
    from . import sim_learned as LN
    if out["issued"] is not None and not (type(out["issued"]) in (list, tuple) and len(out["issued"]) == 2 and all(type(x) is str and x for x in out["issued"])): raise Refusal("issued", code="SIM_FEED_CONFIG_MALFORMED_HELD")      # R91: opt-in (model, generation) of the predictive ISSUANCE (default = the R86 pair); a separate identity from the learned CONSTRUCTION pair
    if out["learned"] is not None: LN.LearnedSpec.from_cfg(out["learned"])      # R91: opt-in learned feature [model, generation]; malformed is a typed hold
    req, ex = out["required"], out["extras"]
    if not (type(req) in (list, tuple) and all(x == "H4" for x in req) and len(set(req)) == len(req)): raise Refusal("required", code="SIM_FEED_CONFIG_MALFORMED_HELD")      # unknown requirement kinds are held, never ignored
    if not (type(ex) in (list, tuple) and all(type(e) in (list, tuple) and len(e) == 6 and e[0] in (0, 1) and type(e[0]) is int and type(e[1]) is str and e[1] and type(e[2]) is float and type(e[3]) is float and type(e[4]) is int and 0 <= e[4] < INT_LIMIT and type(e[5]) is str and e[5] in ("ORIGINAL_AS_OBSERVED", "CORRECTED") for e in ex)): raise Refusal("extras", code="SIM_FEED_CONFIG_MALFORMED_HELD")
    out["learned"] = None if out["learned"] is None else tuple(out["learned"]); out["issued"] = None if out["issued"] is None else tuple(out["issued"])      # R101 item 24: the config OWNS immutable copies; the caller's lists are never aliased, so a later change to them cannot reach a plan, a run or a restore
    out["required"] = tuple(req); out["extras"] = tuple(tuple(e) for e in ex)
    out["p4"] = None if p4 is None else tuple(p4); out["save"] = tuple(out["save"]); out["approval_ids"] = tuple(out["approval_ids"]); return out
def _check_strict(f, expect, historical, witness_source):
    """R103: the explicit STRICT recovery mode on a reopened world. The mode comes from the PLAN (written at creation), and an INDEPENDENT expectation (supplied by the caller, not read from the image) must equal it: a plan that dropped or flipped the flag (a downgrade) is held; a strict world needs the pre-damage witness and its source (verified NOW); the mode cannot be toggled after opening. With no expectation the mode is the plan's own and is labelled PLAN_ONLY (never an independent binding)."""
    mode = f.cfg.get("strict_loss", False)
    if expect is not None:
        if type(expect) is not bool: raise Refusal("strict", code="SIM_FEED_STRICT_EXPECTATION_MALFORMED_HELD")
        if mode is not expect: raise Refusal("strict", code="SIM_FEED_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD")
        f.rec._mode_locked = True
    if mode:
        from .sim_recording import HistoricalWitness, WitnessSource
        if type(historical) is not HistoricalWitness or type(witness_source) is not WitnessSource or historical.problems() or witness_source.verify(historical): raise Refusal("strict", code="SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD")
    f.strict_basis = "EXPECTED_INDEPENDENT" if expect is not None else ("PLAN_ONLY" if mode else "LEGACY_ABSENT")
SEAL_KEYS = {"consumed": {"finals", "op"}, "recorded": {"derived", "audit"}, "issued": {"issuer"}}
def plan_transition_ok(old, new):
    """`sim-feed/plan/*` (R87 witnessed per-operation plan): identity, steps and the authority epoch at start are FIXED; the three progress flags only move false -> true; identities are written once (empty -> full) and never change"""
    try: o, n = json.loads(old), json.loads(new)
    except ValueError: return False
    if type(o) is not dict or type(n) is not dict or {k: v for k, v in o.items() if k not in ("progress", "identities", "seals")} != {k: v for k, v in n.items() if k not in ("progress", "identities", "seals")}: return False
    if set(o.get("progress", {})) != set(n.get("progress", {})) or any(o["progress"][k] is True and n["progress"][k] is not True for k in o["progress"]): return False
    for k in ("identities", "seals"):      # R88: written ONCE per key and never changed afterwards (a key may be ADDED by a later stage)
        ov, nv = o.get(k, {}), n.get(k, {})
        if type(ov) is not dict or type(nv) is not dict or any(kk not in nv or nv[kk] != vv for kk, vv in ov.items()): return False
    return True
TRANS = {("ledger", "sim-route/pin/"): R.pin_transition_ok, ("ledger", "sim-route/op/"): R.op_transition_ok, ("ledger", "sim-feed/plan/"): plan_transition_ok}      # typed monotone transitions of the ONLY two mutable record families (never a global exemption)
def _h(b): return hashlib.sha256(b).hexdigest()
def _ident(i):
    """R88: the FULL final identity (consumer, manifest/dataset binding id, scope, window) as a canonical JSON array - no delimiter, so no field can collide with another"""
    return json.dumps([i.consumer_id, i.manifest_or_dataset_binding_id, i.scope, i.window_fence_id], separators=(",", ":"), ensure_ascii=True)
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode("ascii")
def _refuse_admit(*a): raise Refusal("raw admission", code="SIM_FEED_RECORDING_MUST_NOT_ADMIT_HELD")
def _mk(img):
    return R.restore_store(dict(img))
def _entry_bits(b): return (b.entry if hasattr(b, "entry") else b.bindings[0].entry)

def _plan_profile(images):
    """R116 (item 10): the profile recorded in the (single) stored plan, read BEFORE any effect; None when there is no readable single plan"""
    pk = sorted(k for k in images["ledger"] if k.startswith(("sim-feed/plan/", "sim-mlfeed/plan/")))
    if len(pk) != 1: return None
    try: c = json.loads(images["ledger"][pk[0]]).get("config")
    except (ValueError, AttributeError, TypeError): return None
    return c.get("profile") if type(c) is dict else None
def _fixtures(learned=None):
    """EXTERNAL fixtures only (pure functions of the synthetic package definition and constants; no durable state): feature key, health binding, entry"""
    oid = OA.order_id_for("cand-2"); pkg = A.package(A.momentum_manifest(feature_id="base7", window=5), order_id=oid, request_id="REQ-2", attempt_id="ATT-2", package_id="PKG-REQ-2")
    wire = A.FB
    if learned is not None:      # R91: the learned construction has its OWN symbol and wire id (never base7)
        from . import sim_learned as LN
        pkg = learned.apply(A.package(A.momentum_manifest(feature_id=LN.SYMBOL, window=5, fit_refs=LN.FR), order_id=oid, request_id="REQ-2", attempt_id="ATT-2", package_id="PKG-REQ-2")); wire = LN.WIRE
        a = admit(pkg, accepted_fit_generations=LN.FITS, conformance=A.SIM_CONF)
    else: a = admit(pkg, accepted_fit_generations={}, conformance=A.SIM_CONF)
    fk = a.feature_key
    return fk, G.HealthBinding(wire, fk.feature_version, A.I, A.I), A._entry(fid=wire, ver=fk.feature_version)

_LOCKED_FEEDS = {}
def _feed_locked_setattr(self, name, value):
    if name == "connected" and self.__dict__.get("connected") and value is not True: raise Refusal("connected", code="SIM_FEED_CONNECTED_MODE_IS_LOCKED_HELD")      # not toggled after opening
    object.__setattr__(self, name, value)
def _lock_feed(f):
    """R104: a CONNECTED feed instance is switched to a locked subclass (the hook exists on that subclass only, so legacy feeds and the R103 call trace are unchanged)"""
    base = type(f); sub = _LOCKED_FEEDS.get(base)
    if sub is None: sub = _LOCKED_FEEDS[base] = type("Connected" + base.__name__, (base,), {"__setattr__": _feed_locked_setattr})
    f.__class__ = sub
P4_RECEIPT_RULE = "R120_P4_RECEIPT_REQUIRED_WHEN_DECLARED_ADMITTED_OR_USED_V2"      # the earlier path (R119: compared only when the receipts table named P4) was the named legacy rule R119_P4_RECEIPT_IF_NAMED_V1 and is no longer reachable
class Feed:
    """the seven-role world; `new()` builds from scratch, `compose()` rebuilds over detached image copies"""
    connected = False      # R104: a CONNECTED world was created strict (`new_connected`) or reopened through `compose_connected` with the independent expectation; legacy worlds stay readable but are never current-eligible
    strict_basis = "LEGACY_ABSENT"
    @classmethod
    def new_connected(cls, steps=STEPS, config=None, issuer_store=None):
        """R104: the NORMAL connected creation: the strict recovery mode is part of the plan from the first write (a config that says otherwise is held, never overridden silently)"""
        cfg = dict(config or {})
        if "strict_loss" in cfg and cfg["strict_loss"] is not True: raise Refusal("config", code="SIM_FEED_CONNECTED_CONFIG_CONTRADICTS_STRICT_HELD")
        cfg["strict_loss"] = True; f = cls.new(steps, cfg) if issuer_store is None else cls.new(steps, cfg, issuer_store); f.strict_basis = "CREATED_STRICT"; f.connected = True; _lock_feed(f); return f
    @classmethod
    def compose_connected(cls, images, anchors=None, *, historical=None, witness_source=None, expect_strict_loss=None, issuer_store=None):
        """R104: the NORMAL connected reopen: the independent expectation is REQUIRED (omitted or False is held, never defaulted), the plan must say strict, and the pre-damage witness is verified NOW; a legacy plan stays readable through `compose` and is labelled LEGACY_ABSENT there"""
        if expect_strict_loss is not True: raise Refusal("connected", code="SIM_FEED_CONNECTED_NEEDS_THE_INDEPENDENT_STRICT_EXPECTATION_HELD")
        f = cls.compose(images, anchors, historical, witness_source, expect_strict_loss=True) if issuer_store is None else cls.compose(images, anchors, historical, witness_source, expect_strict_loss=True, issuer_store=issuer_store)
        if f.strict_basis != "EXPECTED_INDEPENDENT" or f.rec.strict_loss is not True: raise Refusal("connected", code="SIM_FEED_CONNECTED_STRICT_BASIS_NOT_INDEPENDENT_HELD")
        f.connected = True; _lock_feed(f); return f
    def current_recovery(self):
        """R104: 'ELIGIBLE' only for a connected world on an independent strict basis whose witness (when reopened) is verified NOW; 'LEGACY_ABSENT' for an unconnected world (never an approval); otherwise 'HELD:<why>'"""
        if not self.connected: return "LEGACY_ABSENT"
        rec = getattr(self, "rec", None)
        if self.strict_basis not in ("CREATED_STRICT", "EXPECTED_INDEPENDENT") or getattr(rec, "strict_loss", None) is not True: return "HELD:STRICT_BASIS_NOT_INDEPENDENT"
        if self.strict_basis == "EXPECTED_INDEPENDENT":
            w, src = getattr(rec, "historical", None), getattr(rec, "witness_source", None)
            try: bad = "WITNESS_UNBOUND" if w is None or src is None else (w.problems() or src.verify(w))
            except Exception as e: bad = "WITNESS_" + type(e).__name__
            if bad: return "HELD:" + str(bad)
        return "ELIGIBLE"
    def _require_recovery(self):
        if self.connected and self.current_recovery() != "ELIGIBLE": raise Refusal(self.op, code="SIM_FEED_CONNECTED_RECOVERY_NOT_CURRENT_HELD:" + self.current_recovery())
    def __init__(self, steps=STEPS, config=None): self.w = None; self.r = None; self.cuts = []; self.steps = check_steps(steps); self.values = []; self.cfg = types.MappingProxyType(check_cfg(config)); self.op, self.ret = self.cfg["op"], self.cfg["ret"]; self.plan_key = "sim-feed/plan/" + self.op
    def stores(self):
        w = self.w
        return {"rows": w.a.rig.store._i, "outcomes": w.a.raws["B"], "core": w.c._j._s._i, "ledger": self.ledger_store, "audit": self.audit_store, "derived": self.derived_store, "issuer": self.issuer_store, "authority": self.authority_store}
    def readers(self): return {n: R.inmemory_reader(s) for n, s in self.stores().items()}
    def images(self): return {n: {k: v[0] for k, v in s._d.items()} for n, s in self.stores().items()}
    def witness(self, wid, prior=None, prior_bytes=None): return R.capture(self.readers(), witness_id=wid, namespace=NS, expected_roles=ROLES, prior=prior, prior_bytes=prior_bytes, transitions=TRANS)
    def cut(self, label):
        prior = self.cuts[-1] if self.cuts else None
        wit = self.witness("W-" + label, prior=prior[1] if prior else None, prior_bytes=prior[2] if prior else None); self.cuts.append((label, wit, copy.deepcopy(self.images()))); return wit
    @classmethod
    def new(cls, steps=STEPS, config=None, issuer_store=None):      # R104: an optional SHARED durable issuer role (None = the unchanged in-memory default)
        from . import sim_learned as LN
        f = cls(steps, config); w = f.w = A.RouteWorld(); w.learned_spec = LN.LearnedSpec.from_cfg(f.cfg["learned"]); w.setUp(); f.anchors = w.a.anchors; f.ledger_store, f.audit_store, f.derived_store, f.issuer_store, f.authority_store = (InMemoryObjectStore() for _ in range(5))
        if issuer_store is not None: f.issuer_store = issuer_store
        w.auth = AU.DurableAuthority.bootstrap(f.authority_store, A.B79.art(), A.B79.cart()); w.rights = w.auth.rights_port      # R87: the authority is the DURABLE source (its own role), never a re-minted in-memory object
        f.r = w.make("B", ledger_store=f.ledger_store); f.r.chain.required = tuple(f.cfg["required"]); f._set_h1(w); f.rec = f._recorder(); return f
    def _set_h1(self, w):
        """R90: when the pinned config names a generation authority class, BOTH legs carry H1 carriers built from the ACTUAL request ids, the window identities (`sim_assembly.window_identities`, one definition) and the entry, at the assembly's window fence; absent: the former call exactly"""
        cls = self.cfg["fw_ml"]
        if cls is None: return
        fwid, mlid = A.window_identities("a"); e = w.o["B"][4]
        w.h1 = {"FW": FM.h1_carrier("FW", "fw-a", fwid, e, A.FENCE), "ML": FM.h1_carrier("ML", "ml-a", mlid, e, A.FENCE, authority_class=cls)}
    def _recorder(self):
        r = self._recorder0(); r.strict_loss = self.cfg.get("strict_loss", False) is True      # R103: the configured mode reaches the recorder on creation, compose, reopen and resume (one definition)
        if r.strict_loss: r._mode_locked = True      # not toggled after opening
        return r
    def _recorder0(self): return REC.SimRecorder(_refuse_admit, {RP.POL.ref: RP.POL}, lambda i, tf, t, th=self.cfg["rights_through"]: t <= th, derived_store=self.derived_store, audit_store=self.audit_store)
    def _selected(self, d, bar, av):
        """R89: the member the derivation actually SELECTED must be the planned step's bar and availability; a quarantined (conflicting) later bar makes the Core fall back to an OLDER eligible bar, which must be a typed hold BEFORE any consumer effect, never an issued result that only a later read finds inconsistent"""
        if (d.selected.bar_identity, d.selected.available_asof) != (bar, av): raise Refusal("%s@%s vs %s@%s" % (d.selected.bar_identity, d.selected.available_asof, bar, av), code="SIM_FEED_SELECTED_MEMBER_DIFFERS_FROM_THE_PLANNED_STEP_HELD")
    def _extras(self, i):
        """R89: EXTRA admissions of a step (same-valued repeat, conflicting duplicate, later correction): their outcome is whatever the Core decides; the original view and the decided outputs are never rewritten by them"""
        for (k, bar, x, y, av, vint) in self.cfg["extras"]:
            if k == i: self.w.admit(bar, x, y, av, vint=vint)
    def _admit_p4(self):
        """the H4 observation is SUPPLIED by the configuration (None = not supplied: the derivation then decides by its own required-input rule)"""
        if self.cfg["p4"] is not None: self.w.admit("P4", *self.cfg["p4"])
    def _inputs_available(self, plan_steps=None):
        """the latest availability of the inputs the value was derived from, from the PLAN's own steps and H4 supply"""
        steps = plan_steps if plan_steps is not None else self.steps; return max([int(st[3]) for st in steps] + ([] if self.cfg["p4"] is None else [int(self.cfg["p4"][2])]))
    def _approvals(self, d):
        fid, fver, sv = REC.SimRecorder.route_identity(self.r, d)
        return fid, (RP.ap("CALCULATE", self.cfg["approval_t"], self.cfg["approval_ids"][0], fid, source_view=sv, formula_version=fver), RP.ap("PERSIST_DERIVED", self.cfg["approval_t"], self.cfg["approval_ids"][1], fid, source_view=sv, formula_version=fver))
    def _require_time_source(self):
        """R116 (item 10): a strict V6 world accepts rows only through an EXPLICIT durable, process-safe SIM attempt-time source; the in-memory legacy counter is isolated to the old profiles and is held here before any effect"""
        if getattr(self, "_profile", None) == "SIM_STRICT_CONNECTED_V6" and getattr(type(getattr(self.w.acc, "_time", None)), "SIM_DURABLE", False) is not True: raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_NOT_PROVIDED_HELD")
    def _declare_request(self):
        self._require_time_source()
        d = getattr(getattr(self._gate_port, "__self__", None), "declare", None)      # R115 (item 2): V6 only; the settlement port records the full declared request of every leg before the first effect
        if d is not None: d()
    def run(self, stages=None):
        """admit -> derive/seal -> evaluate -> commit -> accept -> publish -> recover -> consume FW+ML (strict) -> record -> issue. `stages(label)` is called at every durable boundary (the cut points)"""
        self._check_source_contract(); w, r = self.w, self.r; st = stages or (lambda label: None); out = []; self._declare_request(); self._plan_begin(); self._ev_seen = self.w.auth.evidence(); st("planned")
        for i, (bar, x, y, av, fence) in enumerate(self.steps):
            self._capture_ticks(bar); w.admit(bar, x, y, av); self._verify_admitted(bar, x, y, av); self._admit_p4(); self._extras(i); st("admitted%d" % i); self._recheck_receipts(i + 1, "DERIVE"); d = r.derive(fence); self._selected(d, bar, av); st("derived%d" % i); v, _ = r.evaluate(d); self.values.append(v)
            self._recheck_receipts(i + 1, "RECORD"); h = r.record(i, d, v); st("committed%d" % i); self._recheck_receipts(i + 1, "ACCEPT"); r.accept(d, v, h); st("accepted%d" % i); self._recheck_receipts(i + 1, "PUBLISH"); self._failed_gate(("FW", "ML")) if self.failed_source is not None else None; r.publish(d, v, h); st("published%d" % i); out.append((d, v, h))
        w.o["B"][1]._gf = lambda proj, c=w.c, rw=w.a.raws["B"]: A._gw(proj, c, rw); w.res = w.o["B"][1].recover_publication(w.o["B"][0]); w.wire("B")
        d, v, h = out[1]; self.d, self.v, self.h = d, v, h; sn = MX.snap(w, SNAP); self.sn = sn
        ledger_op = r.ledger.op_leg
        def watch(opid, kind, state, *a, **k):
            if state == "DONE": st("final%s_before_receipt" % kind)      # the Gateway final exists; the route receipt is written by THIS call
            res = ledger_op(opid, kind, state, *a, **k)
            if state == "DONE": st("leg%s_done" % kind)
            return res
        r.ledger.op_leg = watch
        try:
            if self.failed_source is not None: self._failed_gate(("FW", "ML"))
            self._recheck_receipts(len(self.steps), "USE"); o = r.use(d, v, 1, h, snapshot=sn, kinds=("FW", "ML"), operation=self.op)
        finally: r.ledger.op_leg = ledger_op
        self.out = o; self.status = dict(r.status)
        if self.failed_source is not None or getattr(self, "_receipts", None) is not None or self._gate_port is not None: self._pre_effect_all("PROGRESS")      # R110: recording the consumed identities is a later effect: the completed legs stay, the record is held
        self._progress("consumed", self._identities())
        fid, approvals = self._approvals(d)
        self.rec_result = self._effect("record", lambda: self.rec.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, self.cfg["save"][0], self.cfg["save"][1], approvals=approvals, inputs_available=self._inputs_available())); self._progress("recorded", extra={"recording": fid, "audit": [a.approval_id for a in approvals]}); st("recorded")
        self._effect("issue", self.issue); self._progress("issued"); st("issued")
        return o
    # ---- R87 plan (witnessed, per operation, versioned; written BEFORE the first effect) ----
    def _pre_seal(self, plan, d, fid, approvals):
        """R89 (PURE): the expected recording is derived from the PLAN and the pinned derivation (value = the last step's x+y, exact content incl. formula version, source view, versions, times, purpose-bound claims). The stores may hold NOTHING, a PREFIX (claims only, a record without all claims) or the exact expectation; any other derived key, any extra claim, a differing record or a differing claim digest is a typed hold. -> True when something is still missing (the retry completes it)"""
        fid_, fver, sv = REC.SimRecorder.route_identity(self.r, d); inst, tf, orig, wall = "XAUUSD", "H1", self.cfg["save"][0], self.cfg["save"][1]
        val = float(plan["steps"][-1][1]) + float(plan["steps"][-1][2]); bits = struct.pack(">d", val).hex()
        content = ("DERIVED", "POLICY-SIM-1", 1, inst, tf, fid, fver, sv, orig, wall, bits); ca, pa = approvals
        grant = ("CALCULATE", ca.policy_ref, ca.version, tuple(ca.scope), ca.subject, ca.original_time, ca.period, ca.formula_version, ca.source_view)
        want_claims = {REC.SimRecorder._akey(pa.approval_id): REC.SimRecorder._adigest(content), REC.SimRecorder._akey(ca.approval_id): REC.SimRecorder._adigest(grant)}
        dkeys = [k for k in self.derived_store.list_prefix("sim-recording/derived/")]; ek = REC._dkey(("XAUUSD", "H1", fid, orig))
        if any(k != ek for k in dkeys): raise Refusal(self.op, code="SIM_FEED_PRE_SEAL_FOREIGN_DERIVED_HELD")
        akeys = list(self.audit_store.list_prefix("sim-recording/audit/"))
        if any(k not in want_claims for k in akeys): raise Refusal(self.op, code="SIM_FEED_PRE_SEAL_FOREIGN_AUDIT_HELD")
        for k in akeys:
            got = self.audit_store.get(k)
            if got is None or got[0] != want_claims[k].encode("ascii"): raise Refusal(self.op, code="SIM_FEED_PRE_SEAL_AUDIT_DIFFERS_FROM_INTENT_HELD")
        rec = self.rec.read_derived(inst, tf, fid, orig)
        if rec is not None and (tuple(rec[2]) != content or rec[1] != wall or struct.pack(">d", float(rec[0])).hex() != bits): raise Refusal(self.op, code="SIM_FEED_PRE_SEAL_DERIVED_DIFFERS_FROM_INTENT_HELD")
        return rec is None or len(akeys) != len(want_claims)
    def _bind_check(self, plan, out):
        """R88 (PURE; never repairs): every sealed stage is recomputed from the stores and compared with the seal bound in the plan; values are also re-derived arithmetically from the PLAN's own steps (independent of every other role); the stored issuance must equal the one the stored finals determine. A difference is INCONSISTENT (typed with stage and role), never silently COMPLETE."""
        pr = out["problems"]; vals = [float(x) + float(y) for _, x, y, _, _ in plan["steps"]]; fin = out["fields"].get("finals", {})
        try:
            for kind, want in (("FW", sum(vals)), ("ML", sum(vals))):
                if kind in fin and fin[kind]["value"] != want: pr.append("SIM_FEED_CROSS_STORE_VALUE_DIFFERS_FROM_PLAN:final:" + kind)
            rec = out["fields"].get("recorded")
            if rec is not None and rec[0] != vals[-1]: pr.append("SIM_FEED_CROSS_STORE_VALUE_DIFFERS_FROM_PLAN:recording")
            pg = plan["progress"]
            if (pg["recorded"] and not pg["consumed"]) or (pg["issued"] and not pg["recorded"]): pr.append("SIM_FEED_CROSS_STORE_STAGE_ORDER_VIOLATED")      # R90: ordered transitions (consumed -> recorded -> issued); a later flag without its predecessor is never a state this program writes
            have = self._stored_observations()
            for bar, x, y, av, _fe in plan["steps"]:
                if any(h[0] == bar for h in have) and (bar, float(x), float(y), int(av)) not in have: pr.append("SIM_FEED_CROSS_STORE_STEP_PROVENANCE_DIFFERS:" + str(bar))      # R90: the plan's inputs are compared with the observations the CORE role actually stored once a bar is admitted (equal sums are not equal provenance)
            for stage in ("consumed", "recorded", "issued"):
                if not pg[stage]: continue
                sealed = plan.get("seals", {}).get(stage)
                if sealed is None: pr.append("SIM_FEED_CROSS_STORE_SEAL_MISSING:" + stage); continue
                if not (isinstance(sealed, dict) and set(sealed) == SEAL_KEYS[stage]): pr.append("SIM_FEED_CROSS_STORE_SEAL_INCOMPLETE:" + stage); continue      # R90: the FULL expected component set; an emptied or partial seal never passes
                cur = self._components(stage, plan); diff = sorted(k for k in sealed if sealed[k] != cur.get(k))
                if diff: pr.append("SIM_FEED_CROSS_STORE_BINDING_DIFFERS:%s:%s" % (stage, ",".join(diff)))
            got = FM.SimPredictiveIssuer(self.issuer_store).lookup("fw-a", self.ret)
            if got is not None and "FW" in fin and "ML" in fin:
                exp, fwb, mlb = self._expected(plan)
                if got.result.to_json() != exp.to_json() or got.fw_digest != FM.binding_digest(fwb) or got.rebind_digest != FM.binding_digest(mlb): pr.append("SIM_FEED_CROSS_STORE_BINDING_DIFFERS:issuance:finals")
        except Refusal as e: pr.append("SIM_FEED_CROSS_STORE_UNCHECKABLE:" + getattr(e, "code", "REFUSAL"))
        except (KeyError, TypeError, ValueError, AttributeError) as e: pr.append("SIM_FEED_CROSS_STORE_UNCHECKABLE:" + type(e).__name__)
    def bind_source_contract(self, steps):
        """R106 OPT-IN (SIM; NOT an appointed source): the independently supplied contract of the raw inputs, ((bar, x, y, available_asof, fence), ...). Once bound, `run` refuses any plan whose steps differ from it BEFORE the plan write or any dependent effect. A changed plan is a NEW contract, bound explicitly (e.g. P1(110.25,3), P2(990,4) -> 1107.25); reassigning `steps` alone is no contract."""
        c = check_steps(steps)
        if getattr(self, "_contract", None) not in (None, c): raise Refusal("contract", code="SIM_FEED_SOURCE_CONTRACT_REBOUND_HELD")
        self._contract = c
    FACT_KEYS = ("instrument", "timeframe", "bar_identity", "broker_time", "utc_time", "broker_utc_rule", "source_provider", "raw_source_version", "schema_version")
    def bind_source_facts(self, table, timing=None, timing_scope=None, as_known_at=None):
        """R107 07/08/09 OPT-IN (SIM; NOT an appointed source): the independently supplied, EXACT recorded facts of every planned observation, {bar: {instrument, timeframe, bar_identity, broker_time, utc_time, broker_utc_rule, source_provider, raw_source_version, schema_version}}. Once bound, every observation the Core role stored (fresh, resumed, adopted) must carry exactly these facts and no stored observation may be outside the table; the numeric contract alone left a whole-feed change of any of these fields unnoticed. LIMIT: a supplied table, not a governed source."""
        if type(table) is not dict or not table: raise Refusal("facts", code="SIM_FEED_SOURCE_FACTS_MALFORMED_HELD")
        t = {}
        for bar, d in table.items():
            if type(bar) is not str or type(d) is not dict or tuple(sorted(d)) != tuple(sorted(self.FACT_KEYS)) or any(type(v) is not str or not v for v in d.values()) or d["bar_identity"] != bar: raise Refusal("facts", code="SIM_FEED_SOURCE_FACTS_MALFORMED_HELD")
            t[bar] = tuple(sorted(d.items()))
        tp = None
        if timing is not None:       # R132 item 1: the facts' UTC must be what the INDEPENDENT effective-dated rule gives for the wall label, and the rule version named in the fact must be the one that produced it
            from . import sim_timing_rules as _T
            if timing_scope is None: raise Refusal("facts", code="SIM_FEED_SOURCE_FACTS_TIMING_SCOPE_MISSING_HELD")
            tp = _T.verify_facts_timing(timing, timing_scope, {b: dict(d) for b, d in table.items()}, as_known_at)
            tp = tuple(sorted((b, p["rev_id"], p["entry"], p["digest"], p["utc"]) for b, p in tp.items()))
        if getattr(self, "_facts_contract", None) not in (None, t) or (getattr(self, "_facts_contract", None) is not None and getattr(self, "facts_timing_used", None) != tp): raise Refusal("facts", code="SIM_FEED_SOURCE_FACTS_REBOUND_HELD")
        self._facts_contract = t
        self.facts_timing_used = tp
    TICKREQ = "sim-feed/tickreq/"
    TICKINT = "sim-feed/tickint/"
    def bind_tick_journal(self, journal, ticks_by_bar, depends_on=None, proven_empty=None):
        """R128/R129/R130 (SIM): the durable native-tick journal on the REAL intake path of BOTH feeds. `ticks_by_bar` maps EVERY planned bar's identity to the native ticks `(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags[, backfill][, {append kwargs}])` offered for it (an explicit empty tuple is recorded as NO_TICKS_OFFERED, never as zero ticks; a planned bar missing from the map is a hold). EVERY offer is made and independently read back; only a problem on a DEPENDED-ON instrument holds this feed's effects.
        R130: the requirement is part of the OPERATION, not of the replaceable journal or the caller's objects: the offers are copied to private immutable tuples at bind (a later change of the caller's lists or dicts changes nothing), and ONE requirement record {offers digest, depended-on instruments, journal identity, instruments proven empty} is written once to the operation's own ledger store (put_if_absent). A run or resume of an operation that has this record and no journal bound, a journal with another identity, another map, or another dependency scope is a typed hold; a feed that never bound a journal stays the historical unbound feed. A depended-on instrument must have at least one offer in the map or be named in `proven_empty` ({instrument: basis reference}; a recorded caller claim, never an authority): unknown is not empty. `depends_on` None = every instrument offered (an empty map with no proven-empty instrument is unknown, a hold)."""
        st0 = self.ledger_store      # R131: the INTENT to require a tick journal is persisted BEFORE any validation: a first bind that is rejected (malformed, unknown dependency, unplanned bar, bad empty proof) and swallowed by the caller leaves the operation requiring a valid journal, it never reverts to the legacy unbound feed
        if st0 is not None and hasattr(st0, "put_if_absent"): st0.put_if_absent(self.TICKINT + self.op, _dump({"v": 1, "op": self.op, "intent": "TICK_JOURNAL_REQUIRED"}))
        if not all(hasattr(journal, a) for a in ("append", "stats", "disposition", "offer_eid", "note", "bind_feed", "window", "anchor", "fence", "verify_offer")) or type(ticks_by_bar) is not dict or (depends_on is not None and (type(depends_on) not in (set, frozenset, tuple, list) or not depends_on or not all(type(x) is str and x for x in depends_on))) or (proven_empty is not None and (type(proven_empty) is not dict or not all(type(k) is str and k for k in proven_empty))): raise Refusal("tick journal", code="SIM_FEED_TICK_JOURNAL_MALFORMED")
        missing = [b for b, *_ in self.steps if b not in ticks_by_bar]
        if missing: raise Refusal(str(missing[0]), code="SIM_FEED_TICK_CAPTURE_UNBOUND_BAR_HELD")
        planned = {b for b, *_ in self.steps}; extra = sorted(str(b) for b in ticks_by_bar if b not in planned)
        if extra: raise Refusal(extra[0], code="SIM_FEED_TICK_CAPTURE_UNPLANNED_BAR_HELD")      # R131: the map's keys are EXACTLY the planned bars: offers filed under another key would be required of no effect
        for b, ts in ticks_by_bar.items():
            if type(ts) not in (tuple, list) or any(type(t) not in (tuple, list) or not 8 <= len(t) <= 10 for t in ts): raise Refusal(str(b), code="SIM_FEED_TICK_JOURNAL_MALFORMED")
        frozen = {b: tuple((tuple(t[:-1]) + (dict(t[-1]),)) if type(t[-1]) is dict else tuple(t) for t in ts) for b, ts in ticks_by_bar.items()}
        import hashlib as _h, json as _j
        dig = _h.sha256(_j.dumps({b: [list(t) for t in ts] for b, ts in sorted(frozen.items())}, sort_keys=True, default=str).encode()).hexdigest()
        offered = sorted({t[0] for ts in frozen.values() for t in ts if type(t[0]) is str})
        src = {}
        for ts in frozen.values():
            for t in ts:
                kw = t[-1] if type(t[-1]) is dict else {}; src.setdefault(t[0], set()).add((kw.get("provider", ""), kw.get("server", ""), kw.get("epoch", "")))
        multi = sorted(i for i, v in src.items() if len(v) > 1)
        if multi: raise Refusal(multi[0], code="SIM_FEED_TICK_MULTIPLE_SOURCES_FOR_ONE_INSTRUMENT_HELD")      # R130: one authenticated stream per instrument: no merged totals across providers or epochs
        rng = {i: (min(t[1] for ts in frozen.values() for t in ts if t[0] == i), max(t[1] for ts in frozen.values() for t in ts if t[0] == i)) for i in src}
        dep = sorted(set(depends_on)) if depends_on is not None else offered
        if not dep: raise Refusal(self.op, code="SIM_FEED_TICK_DEPENDENCY_UNKNOWN_HELD")      # nothing offered and nothing declared: unknown is not empty
        empty = dict(proven_empty or {})
        for i_, ev in empty.items():      # R131: an empty claim is a structured, scoped record {"basis": sha256 hex, "range": [lo, hi]}, not a bare string; it is re-checked against the journal at bind and at every effect
            if type(i_) is not str or not i_ or type(ev) is not dict or set(ev) != {"basis", "range"} or type(ev.get("basis")) is not str or len(ev.get("basis")) != 64 or len(set(ev.get("basis"))) < 8 or any(ch not in "0123456789abcdef" for ev_b in (ev.get("basis"),) for ch in ev_b) or type(ev.get("range")) not in (list, tuple) or len(ev.get("range")) != 2 or any(type(x) is not int or isinstance(x, bool) for x in ev.get("range")) or ev.get("range")[0] > ev.get("range")[1]: raise Refusal(str(i_), code="SIM_FEED_TICK_PROVEN_EMPTY_EVIDENCE_HELD")
            empty[i_] = {"basis": ev["basis"], "range": [ev["range"][0], ev["range"][1]]}
            if journal.any_rows(i_, ev["range"][0], ev["range"][1]): raise Refusal(i_, code="SIM_FEED_TICK_PROVEN_EMPTY_VIOLATED_HELD")
        noff = [i for i in dep if i not in offered and i not in empty]
        if noff: raise Refusal(noff[0], code="SIM_FEED_TICK_DEPENDED_ON_INSTRUMENT_NOT_OFFERED_HELD")      # missing is not proven empty
        req = {"v": 1, "op": self.op, "digest": dig, "dep": dep, "anchor": journal.anchor(), "empty": {k: empty[k] for k in sorted(empty)}}
        raw = _dump(req); st = self.ledger_store; key = self.TICKREQ + self.op
        if not st.put_if_absent(key, raw):
            got = st.get(key)
            if got is None or got[0] != raw: raise Refusal(self.op, code="SIM_FEED_TICK_REQUIREMENT_DIFFERS_FROM_PERSISTED_HELD")
        journal.bind_feed(self.op, dig); self._tj, self._tj_ticks, self._tj_dep = journal, frozen, frozenset(dep); self._tj_report = {}; self._tj_req = raw; self._tj_src, self._tj_rng = {i: next(iter(v)) for i, v in src.items()}, rng; self._tj_empty = {i: tuple(v["range"]) for i, v in empty.items()}
        self.r.ports["tick_check"] = self._tick_verify_effect; self.w.auth.add_fence(self._tick_fence_cm)
        if getattr(self, "_receipts", None) is None: self.r.ports["pre_effect"] = self._pre_effect_ticks
    def _tick_entry(self):
        """R130: an operation whose own ledger carries a tick requirement is never run or resumed without that journal bound (the binding is not feed memory)."""
        st = getattr(self, "ledger_store", None)
        if st is None or not hasattr(st, "get"): return
        got = st.get(self.TICKREQ + self.op)
        if got is None:
            if st.get(self.TICKINT + self.op) is not None: raise Refusal(self.op, code="SIM_FEED_TICK_JOURNAL_REQUIRED_NOT_BOUND_HELD")      # R131: a rejected first bind is still a requirement
            return
        if getattr(self, "_tj", None) is None: raise Refusal(self.op, code="SIM_FEED_TICK_JOURNAL_REQUIRED_NOT_BOUND_HELD")
        if got[0] != getattr(self, "_tj_req", None): raise Refusal(self.op, code="SIM_FEED_TICK_REQUIREMENT_DIFFERS_FROM_PERSISTED_HELD")
        if getattr(self, "_tj", None) is None or self._tj.anchor() != json.loads(got[0])["anchor"]: raise Refusal(self.op, code="SIM_FEED_TICK_JOURNAL_REPLACED_HELD")
    def _tick_fence_cm(self): return self._tick_fence()
    def _tick_fence(self):
        """R130: held across {the verification, the durable effect} (a context manager): appenders of the depended-on instruments wait, every other instrument is unaffected."""
        j = getattr(self, "_tj", None)
        return __import__("contextlib").nullcontext() if j is None else j.fence(self._tj_dep)
    def _tick_verify_effect(self):
        """R130: the offers of EVERY planned bar are compared field by field with the stored rows at the effect instant (under the fence when called from it); a contested, missing or different row for a depended-on instrument holds."""
        j = getattr(self, "_tj", None)
        if j is None: return
        self._tick_entry()
        for bar, *_ in self.steps:
            for t in self._tj_ticks.get(bar, ()):
                core, kw = self._split_offer(t)
                if not self._tick_dep(core[0]): continue
                why = j.verify_offer(*core, **kw)
                if why: raise Refusal("%s: %s %s %s" % (bar, core[0], core[1], why), code="SIM_FEED_TICK_CAPTURE_HELD_AT_EFFECT")
        for ins, (lo, hi) in sorted(getattr(self, "_tj_empty", {}).items()):
            if j.any_rows(ins, lo, hi): raise Refusal(ins, code="SIM_FEED_TICK_PROVEN_EMPTY_VIOLATED_HELD")      # R131: an instrument proven empty for a range stays empty at the effect (any stream)
        for ins in sorted(self._tj_dep & set(self._tj_src)):
            lo, hi = self._tj_rng[ins]; eh = j.expected_hull(ins)      # R131: the REQUIRED range is the hull of the offers AND the declared expected range
            if eh is not None: lo, hi = min(lo, eh[0]), max(hi, eh[1])
            fr = j.foreign_rows(ins, lo, hi, {self._tj_src[ins]})
            if fr: raise Refusal("%s %s" % (ins, fr[0]), code="SIM_FEED_TICK_FOREIGN_SOURCE_ROW_HELD")      # a row of another stream inside this operation's range is never merged in
        self._tick_coverage(self.steps[-1][0], True, "EFFECT")
    @staticmethod
    def _split_offer(t):
        kw = t[-1] if type(t[-1]) is dict else {}; core = tuple(t[:-1] if type(t[-1]) is dict else t); return core, kw
    def tick_capture_report(self): return {b: [dict(x) for x in v] for b, v in getattr(self, "_tj_report", {}).items()}
    def _capture_ticks(self, bar):
        """every offer of this bar is made (a problem never stops the rest of the batch), each is read back independently, and only a problem on a depended-on instrument holds the dependent effects; coverage declared upstream is judged for the depended-on instruments (the tail only after the LAST planned bar)."""
        j = getattr(self, "_tj", None)
        if j is None: return
        offers = self._tj_ticks.get(bar)
        if offers is None: raise Refusal(str(bar), code="SIM_FEED_TICK_CAPTURE_UNBOUND_BAR_HELD")
        rep, bad = [], []
        if not offers: j.note("NO_TICKS_OFFERED", str(bar), None, "explicitly offered no ticks; not zero ticks")
        for t in offers:
            core, kw = self._split_offer(t); ins = core[0] if core and type(core[0]) is str else "?"; seq = core[1] if len(core) > 1 and type(core[1]) is int else None
            try: eid = j.offer_eid(*core, **kw)
            except Refusal as e: j.note("OFFER_REFUSED", ins, seq, e.code); disp = "REFUSED:" + e.code
            else:
                why = None
                try: j.append(*core, **kw)
                except Refusal as e: why = e.code      # a capacity hold is durable (pending); the read-back below decides what actually happened to the offer
                disp = j.disposition(ins, seq, eid)
                if disp == "NOT_ON_FILE": disp = "REFUSED:" + (why or "NOT_ON_FILE")
            rep.append({"instrument": ins, "src_seq": seq, "disposition": disp})
            if disp != "STORED" and (self._tj_dep is None or ins in self._tj_dep or ins == "?"): bad.append((ins, seq, disp))
        self._tj_report[bar] = rep
        if bad: raise Refusal("%s: %s" % (bar, bad[0]), code="SIM_FEED_TICK_CAPTURE_HELD")
        self._tick_coverage(bar, bar == self.steps[-1][0], "INTAKE")
    def _tick_dep(self, ins): return self._tj_dep is None or ins in self._tj_dep
    def _tick_coverage(self, bar, last, where):
        j = self._tj
        for ins in sorted({t[0] for ts in self._tj_ticks.values() for t in ts if type(t[0]) is str and self._tick_dep(t[0])} | (set(self._tj_dep) if self._tj_dep else set())):
            w = j.window(ins, 0, 1 << 53, source=getattr(self, "_tj_src", {}).get(ins))      # R131: the AUTHENTICATED stream only; another stream's rows neither fill a gap nor set the top
            if w["pending"]: raise Refusal("%s: %s pending" % (bar, ins), code="SIM_FEED_TICK_CAPTURE_HELD" + ("" if where == "INTAKE" else "_BEFORE_" + where))
            top = max([r["src_seq"] for r in w["ticks"]] or [-1]); gaps = [m for m in w["missing"] if last or m[1] < top]
            if gaps: raise Refusal("%s: %s %s" % (bar, ins, gaps[0]), code="SIM_FEED_TICK_COVERAGE_GAP_HELD" + ("" if where == "INTAKE" else "_BEFORE_" + where))
    def _tick_recheck(self, upto, where):
        """R129: BEFORE every dependent effect the offers of every admitted bar are read back again (a later conflict, a lost row or a pending offer for a depended-on instrument holds the effect; other instruments never do)."""
        j = getattr(self, "_tj", None)
        if j is None: return
        for bar, *_ in self.steps[:upto]:
            for t in self._tj_ticks.get(bar, ()):
                core, kw = self._split_offer(t)
                if not self._tick_dep(core[0]): continue
                if j.disposition(core[0], core[1], j.offer_eid(*core, **kw)) != "STORED": raise Refusal("%s: %s %s" % (bar, core[0], core[1]), code="SIM_FEED_TICK_CAPTURE_HELD_BEFORE_" + where)
        self._tick_coverage(self.steps[min(upto, len(self.steps)) - 1][0], upto >= len(self.steps), where)
    def _pre_effect_ticks(self, kind, where): self._tick_recheck(len(self.steps), where + "_" + kind)
    def bind_source_receipts(self, receipts, contracts, decision_clock=None):
        """R108 item 12 OPT-IN (SIM; NOT an appointed source): the independent scoped receipt of every planned observation, {bar: {"contract": (id, version), "raw_digest": sha256 hex of TRK/RAW}}, and the contracts the Core must hold ((id, version, max_staleness), battery passed). At every admission (fresh, resumed, adopted) the Core's own `resolve_contract` over the ACTUAL stored raw and envelope must resolve EXACTLY ONE contract equal to the receipt and the raw digest must equal the receipt's: ZERO_MATCH, MULTI_MATCH, stale or future watermark and a different raw are typed holds before any dependent effect. Contracts are registered once (idempotent by id)."""
        if type(receipts) is not dict or not receipts or type(contracts) not in (list, tuple) or not contracts: raise Refusal("receipts", code="SIM_FEED_SOURCE_RECEIPTS_MALFORMED_HELD")
        t = {}
        for bar, d in receipts.items():
            c = d.get("contract") if type(d) is dict else None
            if type(bar) is not str or type(d) is not dict or set(d) != {"contract", "raw_digest"} or type(c) is not tuple or len(c) != 2 or any(type(x) is not str or not x for x in c) or type(d["raw_digest"]) is not str or len(d["raw_digest"]) != 64: raise Refusal(str(bar), code="SIM_FEED_SOURCE_RECEIPTS_MALFORMED_HELD")
            t[bar] = (c, d["raw_digest"])
        canon = {}      # R128: the WHOLE contract set is validated and canonicalised BEFORE any write; identical repeats collapse, a repeat with another bound is a hold, and a rebound set is refused before it registers anything
        for x in contracts:
            if type(x) not in (tuple, list) or len(x) != 3 or type(x[0]) is not str or type(x[1]) is not str or not x[0] or not x[1] or type(x[2]) is not int or isinstance(x[2], bool) or x[2] < 0: raise Refusal(str(x), code="SIM_FEED_SOURCE_CONTRACTS_MALFORMED_HELD")
            if canon.setdefault((x[0], x[1]), x[2]) != x[2]: raise Refusal(str(x[:2]), code="SIM_FEED_SOURCE_CONTRACTS_CONTRADICT_HELD")
        cset = tuple(sorted((k[0], k[1], v) for k, v in canon.items()))
        if getattr(self, "_receipts", None) not in (None, t) or getattr(self, "_contract_set", None) not in (None, cset): raise Refusal("receipts", code="SIM_FEED_SOURCE_RECEIPTS_REBOUND_HELD")
        reg = self.w.obs._replay()["contracts"]; fp = TrackerCore.derive_fingerprint({"symbol": "x", "timeframe": "x", "payload": "x", "watermark": 0})
        for (cid, ver), ms in canon.items():      # R129: an already persisted contract is compared on every term the entered contract states (staleness bound, battery result; the shape fingerprint stays with the typed ZERO_MATCH hold at resolution, which fires before any dependent effect) BEFORE any registration, port or state write; an entered bound that differs is a hold, never silently replaced by the persisted one (a persisted 10 had made an entered 0 complete)
            have = reg.get((cid, ver))
            if have is not None and (have.get("max_staleness"), have.get("battery_passed")) != (ms, True): raise Refusal("%s/%s" % (cid, ver), code="SIM_FEED_SOURCE_CONTRACT_TERMS_DIFFER_FROM_PERSISTED_HELD")
        self.r.ports["pre_effect"] = self._pre_effect      # R110 (now after every check)
        for (cid, ver), ms in canon.items():
            if (cid, ver) not in reg: self.w.obs.register_contract(cid, ver, fp, ms, True)
        self._contract_set = cset
        self._receipts = t; self._decision_clock = decision_clock      # R126: the INDEPENDENT governed decision clock (a callable (bar, where) -> int in the watermark's time domain; never the fence sequence and never the bar's own availability)
    def _check_source_contract(self):
        self._integrity(); self._tick_entry()
        pf = getattr(self, "_profile", None); cp = self.cfg.get("profile")
        if cp != pf: raise Refusal("profile", code="SIM_STRICT_PROFILE_PERSISTED_PLAN_DIFFERS_FROM_ENTERED_HELD:%s/%s" % (cp, pf))      # R108: the profile is part of the DURABLE plan: a plan that records it cannot be resumed or run without it, and a profile that the plan does not record is never entered midstream (no stripping, no downgrade, no late upgrade)
        if pf is not None:      # R107 decision 1 (inline, no new call edge): in the versioned strict connected profile EVERY required port must be present at EVERY run and resume; nothing is optional and nothing downgrades
            miss = [n for n, ok in (("connected", self.connected is True), ("strict_recovery", getattr(getattr(self, "rec", None), "strict_loss", None) is True), ("source_contract", getattr(self, "_contract", None) is not None), ("source_facts", getattr(self, "_facts_contract", None) is not None), ("expected_delivery", callable(self.r.ports.get("expected_delivery")) and self.r.ports.get("require_expected_delivery") is True), ("source_receipts", pf == "SIM_STRICT_CONNECTED_V1" or getattr(self, "_receipts", None) is not None), ("failed_subject_source", pf not in ("SIM_STRICT_CONNECTED_V3", "SIM_STRICT_CONNECTED_V4", "SIM_STRICT_CONNECTED_V5", "SIM_STRICT_CONNECTED_V6") or self.failed_source is not None), ("failed_subject_closure", pf != "SIM_STRICT_CONNECTED_V4" or self.failed_closure is not None)) if not ok]
            if pf not in ("SIM_STRICT_CONNECTED_V1", "SIM_STRICT_CONNECTED_V2", "SIM_STRICT_CONNECTED_V3", "SIM_STRICT_CONNECTED_V4", "SIM_STRICT_CONNECTED_V5", "SIM_STRICT_CONNECTED_V6") or miss: raise Refusal(",".join(miss) or str(pf), code="SIM_STRICT_PROFILE_REQUIRED_PORT_MISSING_HELD:" + ",".join(miss))
        c = getattr(self, "_contract", None)
        if c is not None and tuple(tuple(x) for x in self.steps) != tuple(tuple(x) for x in c): raise Refusal("steps", code="SIM_FEED_PLAN_DIFFERS_FROM_SOURCE_CONTRACT_HELD")
    failed_source = None      # R109 (04/13): ONE shared failed-subject source (SIM injection) for every consumer of this world
    _fc = None; _fc_digest = None      # R111: the SUPPLIED dependency closure is OWNED (deep-frozen at bind); `failed_closure` returns a copy and cannot be rebound
    @property
    def failed_closure(self): return None if self._fc is None else {k: tuple(v) for k, v in self._fc}
    @failed_closure.setter
    def failed_closure(self, v): raise Refusal("failed_closure", code="SIM_FEED_FAILED_CLOSURE_IMMUTABLE_HELD")
    @staticmethod
    def closure_digest(closure):
        import hashlib, json
        if closure is not None and (type(closure) is not dict or not closure or any(type(k) is not bytes or type(v) not in (tuple, list) or any(type(x) is not bytes for x in v) for k, v in closure.items())): raise Refusal("failed_closure", code="SIM_FEED_FAILED_CLOSURE_MALFORMED_HELD")      # R114: validated BEFORE the digest (a str member used to leak AttributeError at .hex())
        return None if closure is None else hashlib.sha256(json.dumps(sorted([k.hex(), [x.hex() for x in v]] for k, v in closure.items())).encode()).hexdigest()
    def _integrity(self):
        """R111 (16): a strict profile that bound a pre-effect port or a closure keeps them: a removed / substituted port or a changed closure is a hold at startup, run, every effect and use (never a fallback to the V3 default)"""
        if getattr(self, "_profile", None) in ("SIM_STRICT_CONNECTED_V5", "SIM_STRICT_CONNECTED_V6") and self._gate_port is None: raise Refusal("response_gate", code="SIM_FEED_RESPONSE_GATE_REMOVED_HELD")
        if getattr(self, "_profile", None) == "SIM_STRICT_CONNECTED_V6" and (getattr(getattr(self.w, "settlement", None), "gate", None) != self._gate_port or self._gate_port is None): raise Refusal("settled_parent", code="SIM_FEED_SETTLEMENT_PORT_REMOVED_OR_NOT_THE_GATE_HELD")      # R113 (1)
        if getattr(self, "_profile", None) == "SIM_STRICT_CONNECTED_V6" and (self._pr is None or self._pr_digest != self.principals_digest(self._pr)): raise Refusal("principals", code="SIM_FEED_OPERATION_PRINCIPALS_REMOVED_OR_CHANGED_HELD")
        if self.failed_source is None and getattr(self, "_receipts", None) is None: return
        if self.r.ports.get("pre_effect") != self._pre_effect: raise Refusal("pre_effect", code="SIM_FEED_PRE_EFFECT_PORT_REMOVED_OR_SUBSTITUTED_HELD")
        if self._fc_digest != self.closure_digest(self.failed_closure): raise Refusal("failed_closure", code="SIM_FEED_FAILED_CLOSURE_CHANGED_HELD")
    _gate_port = None
    _pr = None; _pr_digest = None
    @staticmethod
    def principals_digest(spec):
        import hashlib, json
        return None if spec is None else hashlib.sha256(json.dumps(sorted(spec.items()), separators=(",", ":")).encode("ascii")).hexdigest()
    def bind_operation_principals(self, spec):
        """R112 (10/11, profile V6): the declared PRINCIPAL final and the declared CHILD finals (a, b, omissions bound up front) of THIS operation, per consumer kind, as full `_ident` strings. Immutable once bound; a rebind with different content is held. The principal is selected ONLY when the stored finals of the kind are EXACTLY principal + children (never first, never silently filtered, never a global count)."""
        if type(spec) is not dict or not spec or set(spec) - {"FW", "ML"}: raise Refusal("principals", code="SIM_FEED_OPERATION_PRINCIPALS_MALFORMED_HELD")
        out = {}
        for k, v in spec.items():
            if type(v) is not dict or set(v) != {"principal", "children"} or type(v["principal"]) is not str or not v["principal"] or type(v["children"]) not in (list, tuple) or any(type(c) is not str or not c for c in v["children"]) or len(set(v["children"])) != len(v["children"]) or v["principal"] in v["children"]: raise Refusal("principals", code="SIM_FEED_OPERATION_PRINCIPALS_MALFORMED_HELD")
            out[k] = (v["principal"], tuple(sorted(v["children"])))
        if self._pr is not None and self._pr != out: raise Refusal("principals", code="SIM_FEED_OPERATION_PRINCIPALS_REBOUND_HELD")
        self._pr = out; self._pr_digest = self.principals_digest(out)
    def _select_principal(self, kind, allf):
        """exact union proof: the stored finals of `kind` are EXACTLY the declared principal + declared children; the principal is then the one declared"""
        self._integrity(); pr, ch = self._pr[kind]; have = sorted(_ident(i) for i in allf if i.consumer_id == kind)
        if not have: return None      # this consumer has not started (a mid-operation reopen / resume): nothing to select; the exact proof applies the moment ANY final of the kind is stored
        if pr not in have: raise Refusal(kind, code="SIM_FEED_DECLARED_PRINCIPAL_MISSING_HELD")
        if have != sorted((pr,) + ch): raise Refusal(kind, code="SIM_FEED_FINALS_DIFFER_FROM_THE_DECLARED_OPERATION_HELD")
        return [i for i in allf if _ident(i) == pr][0]
    def bind_response_gate(self, gate):
        """R111 (10/11, profile V5): ONE SUPPLIED response gate `gate(kind, where) -> True` is called before EVERY consumer effect (each fresh leg, its receipt, the consumed record, the actual record / issue / consumer receipt). It must answer exactly True (a complete, current, governed response exists for THIS consumer now); anything else - False, None, a raise - holds with no effect. Rebinding is refused."""
        if not callable(gate): raise Refusal("response_gate", code="SIM_FEED_RESPONSE_GATE_MALFORMED_HELD")
        if self._gate_port is not None and self._gate_port is not gate: raise Refusal("response_gate", code="SIM_FEED_RESPONSE_GATE_REBOUND_HELD")
        self._gate_port = gate; self.r.ports["pre_effect"] = self._pre_effect
    def _response_check(self, kind, where):
        if self._gate_port is None: return
        try: ok = self._gate_port(kind, where)
        except Refusal: raise
        except Exception as e: raise Refusal(where, code="SIM_FEED_RESPONSE_GATE_UNREADABLE_HELD") from e
        if ok is not True: raise Refusal(where, code="SIM_FEED_RESPONSE_NOT_ISSUED_OR_NOT_CURRENT_HELD")
    def bind_failed_subjects(self, src, closure=None):
        if not callable(src): raise Refusal("failed_subjects", code="SIM_FEED_FAILED_SUBJECT_SOURCE_MALFORMED_HELD")
        if closure is not None and (type(closure) is not dict or not closure or any(type(k) is not bytes or type(v) not in (tuple, list) or any(type(x) is not bytes for x in v) for k, v in closure.items()) or self.w.o["B"][4].feature_id not in closure): raise Refusal("failed_subjects", code="SIM_FEED_FAILED_SUBJECT_CLOSURE_MALFORMED_HELD")
        if self.failed_source is not None and (self.failed_source is not src or self._fc_digest != self.closure_digest(closure)): raise Refusal("failed_subjects", code="SIM_FEED_FAILED_SUBJECT_SOURCE_REBOUND_HELD")
        self.failed_source = src; self._fc = None if closure is None else tuple(sorted((k, tuple(v)) for k, v in closure.items())); self._fc_digest = self.closure_digest(closure); self.r.ports["pre_effect"] = self._pre_effect
    def _failed_gate(self, kinds):
        self._integrity()
        HW.failed_gate(self.failed_source, self.w.o["B"][4], kinds, "SIM_FEED", self.failed_closure)
    GATE_KINDS = ("FW", "ML")
    def _pre_effect_all(self, where):
        self._integrity(); self._recheck_receipts(len(self.steps), where); self._recheck_blocked(where)
        for k in self.GATE_KINDS: self._response_check(k, where)
        if self.failed_source is not None: self._failed_gate(self.GATE_KINDS)
    def _pre_effect(self, kind, where):
        """R110 (13 timing): called by the route before EVERY fresh consumer leg and before its receipt: the scoped source receipts are re-resolved and the shared failed-subject source is asked for THIS leg NOW (a completed earlier leg is kept honestly; the next effect is held)"""
        self._integrity(); self._recheck_receipts(len(self.steps), where + "_" + kind); self._recheck_blocked(where + "_" + kind); self._response_check(kind, where)
        if self.failed_source is not None: self._failed_gate((kind,))
    def _decision_now(self, bar, av, where):
        """R126: the time at which freshness is decided comes from the independent clock port. Missing, malformed or earlier-than-availability readings are typed holds (a clock before the watermark is a future watermark, never fresh)."""
        ck = getattr(self, "_decision_clock", None)
        if not callable(ck): self._quarantine_clock(bar, "DECISION_CLOCK_MISSING"); raise Refusal(bar, code="SIM_FEED_DECISION_CLOCK_MISSING_HELD")
        try: now = ck(bar, where)
        except Exception: self._quarantine_clock(bar, "DECISION_CLOCK_UNREADABLE"); raise Refusal(bar, code="SIM_FEED_DECISION_CLOCK_UNREADABLE_HELD")
        if type(now) is not int or now < 0: self._quarantine_clock(bar, "DECISION_CLOCK_MALFORMED"); raise Refusal(bar, code="SIM_FEED_DECISION_CLOCK_MALFORMED_HELD")
        if now < int(av): self._quarantine_clock(bar, "DECISION_CLOCK_BEFORE_AVAILABILITY"); raise Refusal(bar, code="SIM_FEED_DECISION_CLOCK_BEFORE_AVAILABILITY_HELD")
        return now
    def _quarantine_clock(self, bar, reason):
        ft = (getattr(self, "_facts_contract", None) or {}).get(bar)
        if ft is not None: self._quarantine_bar(bar, dict(ft), reason)
    def _receipt_match(self, bar, raw, av, where="admission"):
        """R108/R109: the Core's OWN contract resolution over the ACTUAL stored raw must name exactly the independent receipt, and the raw digest must be the receipt's. R109 (13): repeated BEFORE every later dependent effect (a contract registered AFTER admission makes the same envelope MULTI_MATCH; the admission-time answer is not current authority)"""
        rc = self._receipts; ft = dict(self._facts_contract[bar]); rr = rc.get(bar)
        if rr is None: self._quarantine_bar(bar, ft, "SOURCE_RECEIPT_MISSING"); raise Refusal(bar, code="SIM_FEED_SOURCE_RECEIPT_MISSING_HELD")
        res = self.w.obs.resolve_contract({"symbol": ft["instrument"], "timeframe": ft["timeframe"], "payload": raw.hex(), "watermark": int(av)}, raw, self._decision_now(bar, av, where))
        if res != ("RESOLVED", rr[0]) or domain_hash("TRK/RAW", raw) != rr[1]:
            why = res[1] if res[0] != "RESOLVED" else "DIFFERS"; self._quarantine_bar(bar, ft, "SOURCE_RECEIPT_NOT_MATCHED:" + why); raise Refusal(bar, code="SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:%s" % why)
    def _recheck_blocked(self, where):
        """R125: immediately before EVERY consumer-dependent effect the Core's own state of each admitted observation is re-read: a quarantine, epoch invalidation, ambiguity or blocked ancestor recorded AFTER admission (even after an earlier leg completed) holds the next effect. The earlier completed leg stays as history; no later leg is credited."""
        fc = getattr(self, "_facts_contract", None)
        if not fc: return
        for bar in [x[0] for x in self.steps] + (["P4"] if self.cfg.get("p4") is not None and "P4" in fc else []):
            ft = dict(fc[bar]); key = self.w.obs.obs_key(A.facts(timeframe=ft["timeframe"], bar_identity=bar, instrument=ft["instrument"]))
            b = self.w.obs.blocked(key)
            if b: raise Refusal(bar, code="SIM_FEED_ADMITTED_OBSERVATION_BLOCKED_HELD_BEFORE_" + where + ":" + ",".join(b))
    def _quarantine_bar(self, bar, ft, reason):
        """R125: the hold is not only the feed's. The admitted observation is quarantined IN THE CORE (its own `Q_REASON` record, raw preserved, reason recorded) so the same Core can never seal, derive or evaluate it through another path; clearing needs the Core's own reactivation with lineage."""
        key = self.w.obs.obs_key(A.facts(timeframe=ft["timeframe"], bar_identity=bar, instrument=ft["instrument"]))
        if key in self.w.obs._replay()["obs"]: self.w.obs.quarantine(key, reason)
    def _recheck_receipts(self, upto, where):
        self._tick_recheck(upto, where); self._recheck_receipts_bound(upto, where); self._selection_identity(upto, where)
    def _selection_identity(self, upto, where):
        """R129: the version the Core CURRENTLY selects for every admitted bar (and the declared P4) must carry the availability and the vintage the plan admitted, with or without bound receipts: a receipt covers bytes, not availability or vintage, so a later resolved candidate with the same bytes at another availability (10 -> 9) or another vintage (REVISED) had completed both lanes. Checked before every dependent effect; the earlier typed holds (receipt, clock) keep their codes because they run first."""
        fc = getattr(self, "_facts_contract", None)
        if not fc: return
        p4 = self.cfg.get("p4"); want = [(bar, int(av)) for bar, _x, _y, av, _f in self.steps[:upto]] + ([("P4", int(p4[2]))] if p4 is not None and "P4" in fc else [])
        for bar, av in want:
            ft = dict(fc[bar]); cur = self.w.obs._replay()["obs"].get(self.w.obs.obs_key(A.facts(timeframe=ft["timeframe"], bar_identity=bar, instrument=ft["instrument"])))
            if cur is None: continue      # absence is judged by the cardinality and declaration checks, not here
            if int(cur["available_asof"]) != av: raise Refusal(bar, code="SIM_FEED_SELECTED_AVAILABILITY_DIFFERS_FROM_ADMITTED_HELD_BEFORE_" + where)
            if cur.get("vintage") != "ORIGINAL_AS_OBSERVED": raise Refusal(bar, code="SIM_FEED_SELECTED_VINTAGE_DIFFERS_FROM_ADMITTED_HELD_BEFORE_" + where)
    def _recheck_receipts_bound(self, upto, where):
        """R109 (13): every bar already admitted is re-resolved NOW, before the next dependent effect `where`; a later ambiguity or a lost match is a typed hold with no further effect (prior immutable reads stand)"""
        if getattr(self, "_receipts", None) is None: return
        for bar, x, y, av, _f in self.steps[:upto]:
            m = self._obs_extra.get(bar, [])
            if len(m) != 1 or not m[0][2]: raise Refusal(bar, code="SIM_FEED_ADMITTED_OBSERVATION_CARDINALITY_DIFFERS_FROM_PLAN_HELD")
            raw, cav = self._current_selection(bar, m[0][0], av)      # R127: the receipt is compared with the Core's CURRENT selected version (a later resolved candidate included), never with the bytes seen at admission
            try: self._receipt_match(bar, raw, cav, where)
            except Refusal as e: raise Refusal(bar, code=e.code + "_BEFORE_" + where) from e
        p4 = self.cfg.get("p4")
        if p4 is not None and "P4" not in self._receipts: raise Refusal("P4", code="SIM_FEED_P4_DECLARED_WITHOUT_AN_INDEPENDENT_RECEIPT_HELD_BEFORE_" + where)      # R120 (item 5, Manager SIM decision; rule version P4_RECEIPT_RULE): a declared / admitted / used optional H4 observation REQUIRES its receipt, including on recovery; no fabricated P4, held before any dependency write
        if p4 is None:
            if "P4" in self._receipts: raise Refusal("P4", code="SIM_FEED_P4_RECEIPT_FOR_AN_UNDECLARED_OBSERVATION_HELD_BEFORE_" + where)
            self._stored_observations()
            if self._obs_extra.get("P4"): raise Refusal("P4", code="SIM_FEED_P4_ADMITTED_WITHOUT_A_DECLARATION_HELD_BEFORE_" + where)      # absence is established by reading the stored observations, never assumed
        if p4 is not None and "P4" in self._receipts and upto >= 1:      # R119 (item 5): the OPTIONAL AUXILIARY H4 observation is compared with its independent receipt ONLY when the receipts table names it (presence bound to the original authority, never to a fixture); the stored P4 is re-read NOW, so a P4 admitted after the step bar is seen
            self._stored_observations(); m = self._obs_extra.get("P4", [])
            if "P4" not in (getattr(self, "_facts_contract", None) or {}): raise Refusal("P4", code="SIM_FEED_SOURCE_RECEIPT_WITHOUT_FACTS_HELD_BEFORE_" + where)
            if len(m) != 1 or not m[0][2]: raise Refusal("P4", code="SIM_FEED_ADMITTED_OBSERVATION_CARDINALITY_DIFFERS_FROM_PLAN_HELD_BEFORE_" + where)
            self._p4_declaration(p4, m[0], where)      # R122 (item 6): the FULL typed declaration is compared with the independent stored observation and its stored availability BEFORE the receipt and before any derivation or write; the receipt below then binds the SAME stored bytes
            raw4, av4 = self._current_selection("P4", m[0][0], int(p4[2]))
            try: self._receipt_match("P4", raw4, av4, where)
            except Refusal as e: raise Refusal("P4", code=e.code + "_BEFORE_" + where) from e
    def _current_selection(self, bar, raw, av):
        """R127: the bytes and availability the Core CURRENTLY selects for the bar (obs.get through the owning observation key). A selection that is missing, ambiguous or blocked is a typed hold; a read that cannot be made falls back to NOTHING (never to the admission bytes)."""
        ft = dict((getattr(self, "_facts_contract", None) or {}).get(bar) or ())
        if not ft: return raw, av
        key = self.w.obs.obs_key(A.facts(timeframe=ft["timeframe"], bar_identity=bar, instrument=ft["instrument"])); cur = self.w.obs._replay()["obs"].get(key)
        if cur is None: raise Refusal(bar, code="SIM_FEED_CURRENT_SELECTION_MISSING_HELD")
        try: return bytes.fromhex(cur["payload_hex"]), int(cur["available_asof"])
        except (KeyError, ValueError, TypeError): raise Refusal(bar, code="SIM_FEED_CURRENT_SELECTION_MALFORMED_HELD")
    def _p4_declaration(self, p4, stored, where):
        """R122 (item 6): the declared optional H4 observation (x, y, availability, timeframe label) must EQUAL what the Core role actually stored for P4: the decoded x and y (exact floats, bytes `x=..;y=..;tag`), the stored availability (a stored time altered either way is held, not only a declaration changed) and the stored timeframe fact. A receipt over the stored bytes cannot stand in for the declaration."""
        raw, av, ok = stored; bad = "SIM_FEED_P4_DECLARATION_DIFFERS_FROM_STORED_OBSERVATION_HELD_BEFORE_" + where
        if type(p4) not in (tuple, list) or len(p4) < 3 or not ok: raise Refusal("P4", code=bad)
        m = A.PAYLOAD_RE.match(raw.decode("ascii")); tag = m.group(3)
        if raw != ("x=%r;y=%r;%s" % (float(p4[0]), float(p4[1]), tag)).encode() or av != int(p4[2]): raise Refusal("P4", code=bad)
        ft = dict((getattr(self, "_facts_contract", None) or {}).get("P4", ()))
        if len(p4) > 3 and ft.get("timeframe") != p4[3]: raise Refusal("P4", code=bad)
    def _verify_admitted(self, bar, x, y, av):
        """R106/R107: the opaque raw tag is not proof of the decoded economics. After each admission (fresh AND resumed) and for every adopted prefix, BEFORE any dependent effect, the observation the Core role actually stored for this bar is decoded by the ONE interpretation and compared (field AND bytes) with the plan; with a bound source contract it must also be the contracted one. Exactly one stored observation per bar. Edge-neutral by design: the committed R99-R103 call traces are unchanged (the reader is inline in `_stored_observations`)."""
        have = {o for o in self._stored_observations() if o[0] == bar}; mine = self._obs_extra.get(bar, [])
        if len(mine) != 1 or len(have) != 1: raise Refusal(bar, code="SIM_FEED_ADMITTED_OBSERVATION_CARDINALITY_DIFFERS_FROM_PLAN_HELD")      # R108: exactly ONE stored observation for the bar AND exactly one side-evidence entry; a reader that lost the bar is a typed hold, never an unpack crash
        raw, avail, ok = mine[0]
        if not ok: raise Refusal(bar, code="SIM_FEED_ADMITTED_OBSERVATION_MALFORMED_HELD")
        (_b, px, py, _a), = have; tag = A.PAYLOAD_RE.match(raw.decode("ascii")).group(3); want = {(bar, float(x), float(y), int(av))}
        if have != want or raw != ("x=%r;y=%r;%s" % (float(x), float(y), tag)).encode(): raise Refusal(bar, code="SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_PLAN_HELD")
        c = getattr(self, "_contract", None)
        if c is not None and not any((b, float(cx), float(cy), int(ca)) in want for b, cx, cy, ca, _f in c if b == bar): raise Refusal(bar, code="SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_SOURCE_CONTRACT_HELD")
        if getattr(self, "_receipts", None) is not None: self._receipt_match(bar, raw, av)      # R108 item 12 (only when bound)
    def _stored_observations(self):
        """R90/R107: (bar, x, y, availability) of every well-formed ORIGINAL/CORRECTED observation the Core role stored, decoded by the ONE grammar (`sim_assembly.PAYLOAD_RE`; the tag is never scanned). Side data for `_verify_admitted`: `_obs_extra[bar] = [(raw bytes, availability, well_formed)]`. With a bound facts table (`bind_source_facts`) EVERY stored observation must carry exactly the bound facts (a stored observation outside the table is held)."""
        out = set(); self._obs_extra = {}; ft = getattr(self, "_facts_contract", None)
        for v in list(self.stores()["core"]._d.values()):
            try: b = json.loads(json.loads(v[0])["body_json"]); facts = b["facts"]; raw = bytes.fromhex(b["payload_hex"]); av = int(b["available_asof"]); bar = facts["bar_identity"]
            except (ValueError, KeyError, TypeError): continue
            if ft is not None and (type(facts) is not dict or ft.get(bar) != tuple(sorted(facts.items()))): raise Refusal(str(bar), code="SIM_FEED_ADMITTED_FACTS_DIFFER_FROM_SOURCE_FACTS_HELD")
            try: m = A.PAYLOAD_RE.match(raw.decode("ascii"))
            except UnicodeDecodeError: m = None
            ok = m is not None and math.isfinite(float(m.group(1))) and math.isfinite(float(m.group(2)))
            if ok:      # an independent second reading of the FIRST TWO fields only (never the opaque tag): the grammar and the field split must agree
                kv = dict(t.split("=", 1) for t in raw.decode("ascii").split(";", 2)[:2] if "=" in t); ok = float(kv.get("x", "nan")) == float(m.group(1)) and float(kv.get("y", "nan")) == float(m.group(2))
            self._obs_extra.setdefault(bar, []).append((raw, av, ok))
            if ok: out.add((bar, float(m.group(1)), float(m.group(2)), av))
        return out
    def _components(self, stage, plan):
        """R88 CROSS-STORE BINDING: one digest per role-owned artifact of THIS operation's stage, over content and FULL identity (never a delimiter-joined string): consumed -> finals (outcomes) and op receipts (ledger); recorded -> derived record and audit claims; issued -> issuer record. A role swapped in from another history changes its own component."""
        if stage == "consumed":
            fs, ident = self._fw_ids(plan); fin = []
            for k in ("FW", "ML"):
                b = fs.outcome_for(ident[k]); fin.append([_ident(ident[k]), _entry_bits(b).published_projection_bits.hex(), FM.binding_digest(b)])
            return {"finals": _h(_dump(fin)), "op": _h(json.dumps(self.r.ledger.op_get(self.op)["legs"], sort_keys=True, default=repr).encode("utf-8"))}
        if stage == "recorded":
            fid = plan["identities"]["recording"]; raw = self.derived_store.get(REC._dkey(("XAUUSD", "H1", fid, self.cfg["save"][0])))
            au = [[a, (lambda g: None if g is None else g[0].decode("ascii"))(self.audit_store.get(REC.SimRecorder._akey(a)))] for a in plan["identities"]["audit"]]
            return {"derived": _h(raw[0]) if raw is not None else "ABSENT", "audit": _h(_dump(au))}
        got = self.issuer_store.get(FM.SimPredictiveIssuer._key(self.ret)); return {"issuer": _h(got[0]) if got is not None else "ABSENT"}
    def _gate(self, name):
        ev, problems = self.w.auth.effect_state()
        if problems: raise Refusal(name, code=problems[0])
        self._moved(name, ev); return ev
    def _moved(self, name, ev):
        """R89: the authority epoch must be the one this run last observed: a revoke-then-restore between two effects (ABA) leaves the CURRENT state clean but is a different epoch, so it is held (fresh evidence is required to continue; a restored approval is never silently current)"""
        seen = getattr(self, "_ev_seen", None)
        if seen is not None and ev != seen: raise Refusal(name, code="SIM_EFFECT_AUTHORITY_MOVED_SINCE_LAST_CHECK_HELD")
        self._ev_seen = ev
    def _effect(self, name, fn):
        """R88: a NEW external effect (recording, issuance) runs under the route's serialization with the JOINT authority state (program, ceiling, rights) checked at the effect instant and again after it; a move between the two (ABA included: the epoch is non-repeating) is a typed hold. The pure read never calls this."""
        with self.r.chain.hold():
            ev, problems = self.w.auth.effect_state()
            if problems: raise Refusal(name, code=problems[0])
            self._moved(name, ev)
            if self.failed_source is not None or getattr(self, "_receipts", None) is not None or self._gate_port is not None: self._pre_effect_all("EFFECT_" + name.upper())      # R111 (15): the ACTUAL record / issue effect is gated at its own instant (also on resume and inside callbacks); trace-neutral without a strict profile
            self._tick_verify_effect(); out = fn()
            if self.w.auth.evidence() != ev: raise Refusal(name, code="SIM_EFFECT_AUTHORITY_MOVED_DURING_EFFECT_HELD")
            return out
    def plan(self):
        got = self.ledger_store.get(self.plan_key)
        if got is None: return None
        try:
            p = json.loads(got[0])
            if type(p) is not dict or set(p) - {"seals"} != {"version", "op", "steps", "authority", "progress", "identities", "config"} or type(p.get("seals", {})) is not dict or p["version"] != 1 or p["op"] != self.op or set(p["progress"]) != {"consumed", "recorded", "issued"} or not all(type(v) is bool for v in p["progress"].values()): raise ValueError("plan")
        except (ValueError, KeyError, TypeError) as e: raise Refusal(self.plan_key, code="SIM_FEED_PLAN_MALFORMED_HELD") from e
        return p
    def _plan_begin(self):
        e = self.w.auth.evidence(); p = {"version": 1, "op": self.op, "steps": [list(x) for x in self.steps], "authority": {"epoch": e.epoch, "digest": e.digest}, "progress": {"consumed": False, "recorded": False, "issued": False}, "identities": {}, "seals": {}, "config": _plan_cfg(self.cfg)}
        if not self.ledger_store.put_if_absent(self.plan_key, _dump(p)):
            cur = self.plan()
            if {k: v for k, v in cur.items() if k not in ("progress", "identities", "seals")} != {k: v for k, v in p.items() if k not in ("progress", "identities", "seals")}: raise Refusal(self.op, code="SIM_FEED_PLAN_DIFFERS_HELD")
        return self.plan()
    def _progress(self, flag, identities=None, extra=None):
        for _ in range(8):
            got = self.ledger_store.get(self.plan_key); p = self.plan()
            if p["progress"][flag] and (identities is None or p["identities"] == identities) and (extra is None or all(p["identities"].get(k) == v for k, v in extra.items())): return p
            p["progress"][flag] = True
            if identities is not None: p["identities"] = identities
            if extra is not None: p["identities"] = dict(p["identities"], **extra)
            if flag not in p.get("seals", {}): p["seals"] = dict(p.get("seals", {}), **{flag: self._components(flag, p)})      # R88: the cross-store SEAL of this stage, bound to the plan in the same conditional write
            if self.ledger_store.put_if_match(self.plan_key, _dump(p), got[1]): self._pw = getattr(self, "_pw", 0) + 1; return p
        raise Refusal(self.op, code="SIM_FEED_PLAN_STATE_RACE_HELD")
    def _identities(self):
        fs = self.w.o["B"][1].gateway.final_store; out = {}
        for i, _ in fs.outcomes():
            if i.consumer_id in ("FW", "ML"): out.setdefault(i.consumer_id, []).append(_ident(i))
        return out
    def _fw_ids(self, plan=None):
        """FULL-identity resolution: the stored finals of THIS operation are selected by the plan's exact (consumer|scope|window) identity, never by consumer id alone (a second operation or scope must not shadow the first); without a plan a consumer id that maps to more than one identity is refused"""
        fs = self.w.o["B"][1].gateway.final_store; plan = plan if plan is not None else self.plan(); allf = [i for i, _ in fs.outcomes()]; ident = {}
        if self._pr is not None:
            for kind in self._pr:
                if plan is not None and plan["identities"].get(kind) is not None and sorted(plan["identities"][kind]) != sorted((self._pr[kind][0],) + self._pr[kind][1]): raise Refusal(kind, code="SIM_FEED_FINALS_DIFFER_FROM_THE_DECLARED_OPERATION_HELD")
                got = self._select_principal(kind, allf)
                if got is not None: ident[kind] = got
            return fs, ident
        if plan is not None and plan["identities"]:
            for kind, names in plan["identities"].items():
                if kind not in ("FW", "ML"): continue      # R88: other plan identities (recording) are not Gateway finals
                hit = [i for i in allf if _ident(i) in names]
                if len(hit) != len(names) or len(hit) != 1: raise Refusal(kind, code="SIM_FEED_FINAL_IDENTITY_NOT_UNIQUE_HELD")
                ident[kind] = hit[0]
        else:
            for kind in ("FW", "ML"):
                hit = [i for i in allf if i.consumer_id == kind]
                if len(hit) > 1: raise Refusal(kind, code="SIM_FEED_AMBIGUOUS_CONSUMER_IDENTITY_HELD")
                if hit: ident[kind] = hit[0]
        return fs, ident
    def _ml_h1(self):
        fs, ident = self._fw_ids(); pin = fs.pin_of(ident["ML"]); last = pin[-1] if pin else None
        return "H1_PRESENT" if isinstance(last, dict) and last.get("H1") else "SIM_FEED_ML_LEG_HAS_NO_H1_HELD"
    def _pinned_forecast_time(self, fs, ident):
        """R89: the forecast time BOUND INTO the issuance = the H1 `ELIGIBILITY_AS_OF_T` the Gateway pinned for the ML leg (None while that leg carries no H1: the issuance then stays unbound and the augmented adapter holds it); the adapter separately requires the FW pin and the issuance to agree"""
        pin = fs.pin_of(ident["ML"]); h1 = pin[-1].get("H1") if pin and isinstance(pin[-1], dict) else None; t = h1.get("ELIGIBILITY_AS_OF_T") if isinstance(h1, dict) else None
        return t if type(t) is int and t >= 0 else None
    def _expected(self, plan=None):
        """the predictive result this history's STORED finals determine (pure; refs DERIVED from the actual Gateway-issued FW Binding, never a supplied pair) -> (PredictiveResult, fw Binding, ml Binding)"""
        fs, ident = self._fw_ids(plan); fwb = fs.outcome_for(ident["FW"]); mlb = fs.outcome_for(ident["ML"]); mlb = mlb.bindings[0] if hasattr(mlb, "bindings") else mlb
        ref = lambda n: FM.Ref("SIM_FEED", n.encode(), b"v", hashlib.sha256(n.encode() + FM.binding_digest(fwb).encode()).digest()); ob = b"synthetic-predictive-output-r86"
        pr = FM.PredictiveResult("fw-a", self.ret, "ml", *(self.cfg["issued"] or ("MODEL-R86", "GEN-R86")), hashlib.sha256(ob).hexdigest(), ref("lineage"), ref("uncertainty"), ref("ood"), ref("interval"), ref("generation"), ref("exposure"), ref("support"),
                                 output_bytes=ob, upstream_feature_ref=FM.derive_feature_ref(fwb), window_ref=FM.derive_window_ref(ident["FW"], fwb), eligible_from=fwb.entry.event_time + 1, forecast_time=self._pinned_forecast_time(fs, ident))
        return pr, fwb, mlb
    def issue(self, from_stored=False):
        """SYNTHETIC predictive issuance bound to the ACTUAL stored FW and ML Bindings of this history. The default Feed's ML leg carries NO H1 unless `w.h1` supplies one, so the augmented adapter cannot lawfully resolve it: the typed edge is recorded, not hidden"""
        pr, fwb, mlb = self._expected(); self.issued = FM.SimPredictiveIssuer(self.issuer_store).issue(pr, rebind=mlb, fw_binding=fwb); self.fw_ml_edge = self._ml_h1()
    def report(self):
        fs, ident = self._fw_ids(); rd = self.read(); fin = rd["fields"]["finals"]      # R88: a report of an ALREADY COMPLETE world is built from the STORED evidence when this process holds no in-memory result
        if not hasattr(self, "out"): self.out = {"FW": fs.outcome_for(ident["FW"]), "ML": types.SimpleNamespace(bindings=[fs.outcome_for(ident["ML"])])}
        if not hasattr(self, "status"): self.status = {}
        if not hasattr(self, "rec_result"): self.rec_result = tuple(rd["fields"]["recorded"])
        if not hasattr(self, "issued"): self.issued = FM.SimPredictiveIssuer(self.issuer_store).lookup("fw-a", self.ret)
        if not hasattr(self, "fw_ml_edge"): self.fw_ml_edge = self._ml_h1()
        pl = self.plan(); stp = pl["steps"] if pl else []
        inputs = [[x, y] for _b, x, y, _av, _fe in stp]; vals = [x + y for x, y in inputs]      # R90: the ACTUAL inputs and their derived values come from the stored plan (live and cold alike); the stored result and the projected output are DIFFERENT quantities and are reported under their own names
        rep = {"namespace": NS, "roles": {n: {"keys": len(img), "sha256": _h(json.dumps(sorted((k, _h(v)) for k, v in img.items())).encode())} for n, img in sorted(self.images().items())},
               "status": self.status, "value": self.rec_result[0], "values": vals, "inputs": inputs, "stored_result": list(self.rec_result), "projected_output": fin["ML"]["value"], "fw": {"step": _entry_bits(self.out["FW"]).step_index, "bits": _entry_bits(self.out["FW"]).published_projection_bits.hex()}, "ml": {"step": _entry_bits(self.out["ML"]).step_index, "bits": _entry_bits(self.out["ML"]).published_projection_bits.hex()},
               "finals": sorted("%s#%s" % (_ident(i), _h(repr(i).encode())[:12]) for i, _ in fs.outcomes()),
               "op": {k: {"state": v["state"], "receipt": v.get("receipt")} for k, v in self.r.ledger.op_get(self.op)["legs"].items()}, "finals_full": self.read()["fields"]["finals"], "authority": {"epoch": self.w.auth.evidence().epoch, "digest": self.w.auth.evidence().digest}, "recorded": list(self.rec_result), "issuance": self.issued.issuance_id, "fw_ml_edge": self.fw_ml_edge, "cuts": [c[0] for c in self.cuts]}
        return rep
    @classmethod
    def compose(cls, images, anchors=None, historical=None, witness_source=None, expect_strict_loss=None, issuer_store=None):
        """rebuild Composition + Gateway + route over DETACHED COPIES of the seven roles (no retained world, no re-admission); only EXTERNAL fixtures are re-derived"""
        from . import sim_learned as LN
        if type(images) is not dict or set(images) != set(ROLES): raise Refusal("roles", code="SIM_FEED_ROLE_SET_DIFFERS_HELD")      # R96: the EXACT role set (symmetric with the ML-only Feed): a missing role (R95: untyped KeyError 'issuer' for an ML-only image) and an EXTRA role (R95: silently discarded, read COMPLETE_VERIFIED) are typed holds BEFORE any effect
        if any(k.startswith("sim-mlfeed/") for k in images["ledger"]): raise Refusal("plan", code="SIM_FEED_FOREIGN_ML_PLAN_HELD")      # R96: an ML-only plan is never read or ignored by the FW+ML Feed
        f = cls(); f.anchors = anchors if anchors is not None else LN.AnchorLedger(); learned = None
        pk = sorted(k for k in images["ledger"] if k.startswith("sim-feed/plan/"))
        if len(pk) == 1:
            try: learned = LN.LearnedSpec.from_cfg(check_cfg(json.loads(images["ledger"][pk[0]]).get("config"))["learned"])
            except (ValueError, KeyError, TypeError, AttributeError): learned = None      # a malformed plan is typed below
        fk, b, e = _fixtures(learned); rig2 = A.Rig(store=_mk(images["rows"])); raws = _mk(images["outcomes"]); cs = _mk(images["core"])
        j2 = ObjectStoreJournal(SimulationStore(cs), "rv", "reopen"); j2.acquire_epoch(); c2 = TrackerCore(j2, simulation=True, timeframes=A.REG())
        sj = ObjectStoreJournal(rig2.store, "SIMPUB-%s-B" % fk.scope.instrument, "w"); sj.acquire_epoch()
        path = SP.SimulationPublicationPath(rig2.store, rig2.journals.journal(fk.namespace()), sj, A.SPEC)
        co2 = CO.Composition(pipeline=rig2.pipe, journals=rig2.journals, store=rig2.store, core=c2, path=path, gateway_factory=lambda proj: A._gw(proj, c2, raws), upstream={})
        res = co2.recover_publication(fk)
        _old_w = f.w; n = f.w = A.RouteWorld(); n.recipient = getattr(_old_w, "recipient", None); n.a = types.SimpleNamespace(raws={"B": raws}, rig=rig2, wire_b=(LN.WIRE if learned is not None else A.FB)); n.c = c2; n.o = {"B": (fk, co2, res, b, e)}; n.res = res; n.rows = RS.PendingRowStore(rig2.store, A.T)
        n.acc = RA.RowAcceptor(rig2.journals, n.rows, A.T, A.attempt_time(True, required=_plan_profile(images) == "SIM_STRICT_CONNECTED_V6"), A.CP()); n.obs = TrackerCore(j2, simulation=True, timeframes=A.REG()); n.auth = AU.DurableAuthority.load(_mk(images["authority"]), A.B79.art(), A.B79.cart())      # R87: rebuilt ONLY from the authority ROLE of the image (never re-minted as allowed)
        n.rights = n.auth.rights_port; n.wm = {"H4": 9, "H1": 20}; n.deriv = {}; n.chains = {}; n.step_log = []; n.hashes = []
        hs = [k.rsplit("/", 1)[1] for k in sorted(rig2.store._i._d) if k.startswith("SIMULATION/pending-row/")]; rows = sorted(((n.rows.load(h), h) for h in hs), key=lambda p: p[0].event_time); n.chain = {"B": [(r_, types.SimpleNamespace(row_hash=h_)) for r_, h_ in rows]}      # the committed rows are READ from the rows role by their durable keys
        n.acc.check_time_continuity(hs)      # R116 (item 10): the reopened chain's accepted high-water is an independent floor for the time source, held BEFORE any effect
        n.wire("B"); n.o["B"][1].gateway.final_store.recover()
        f.ledger_store, f.audit_store, f.derived_store, f.issuer_store, f.authority_store = (_mk(images[x]) for x in ("ledger", "audit", "derived", "issuer", "authority")); f.authority_store = n.auth._st
        if issuer_store is not None: f.issuer_store = issuer_store      # R105 item 5: the SHARED durable issuer role (the reopened plan is rebuilt from the images; the role itself is the shared store)
        keys = sorted(k for k in f.ledger_store._d if k.startswith("sim-feed/plan/"))
        if len(keys) > 1: raise Refusal("plan", code="SIM_FEED_AMBIGUOUS_OPERATION_HELD")      # one operation per opened world; a second plan is never guessed between
        if keys:      # the pinned configuration travels IN the plan: a cold open uses it, never a default
            try: pl = json.loads(f.ledger_store._d[keys[0]][0]); f.cfg = types.MappingProxyType(check_cfg(pl.get("config"))); f.steps = check_steps(pl["steps"])
            except (ValueError, KeyError, TypeError) as e: raise Refusal(keys[0], code="SIM_FEED_PLAN_MALFORMED_HELD") from e
            f.op, f.ret, f.plan_key = f.cfg["op"], f.cfg["ret"], keys[0]
            if keys[0] != "sim-feed/plan/" + f.op: raise Refusal(keys[0], code="SIM_FEED_PLAN_MALFORMED_HELD")
        f.r = n.make("B", ledger_store=f.ledger_store); f.r.chain.required = tuple(f.cfg["required"]); f._set_h1(n); f.r.ledger = PinLedger(f.ledger_store); f.rec = f._recorder(); f.rec.historical = historical; f.rec.witness_source = witness_source; _check_strict(f, expect_strict_loss, historical, witness_source); return f
    def _adopt_finals(self):
        """R112: a COLD-OPENED Gateway holds earlier finals only in its durable store; the response issuer re-derives the parent from the outcome objects THIS Gateway issued. The route's own idempotent delivery ADOPTS each stored final (decides nothing new, writes nothing); the store must be byte-identical afterwards"""
        from . import sim_intent as SI
        gw = self.w.o["B"][1].gateway; r = self.r; op = r.ledger.op_get(self.op)
        if op is None: return
        need = [k for k, rid in (("FW", "fw-a"), ("ML", "ml-a")) if r._port("stored_outcome")(k) is not None and gw.outcome(rid, k) is None]
        if not need: return
        d = r.pinned_view(op["key"]); h = op["row"]; v = r.rehydrate(d, h, 1, self.op); sn = MX.snap(self.w, SNAP); b = copy.deepcopy(self.images()["outcomes"])
        for k in need:
            basis, pub = r._leg_checks(d, v, 1, h, sn); sel = r._port("intent_fields")(k)
            r.ports["deliver"](k, d, v, sn, SI.SimIntent(k, 1, pub, sel, r.live_ticks(lambda: r._leg_checks(d, v, 1, h, sn)), hold=r.chain.hold))
        if self.images()["outcomes"] != b: raise Refusal(self.op, code="SIM_FEED_FINAL_ADOPTION_CHANGED_THE_STORE_HELD")
    def resume(self, current_authority):
        """RECOVERY (explicitly separate from the pure read): completes ONLY what is not durable, by EXACT durable identity, and only after FRESH authority evidence. `current_authority` is the live authority source's head supplied from OUTSIDE the image (never read from the image); absent/older/different evidence is HELD before any effect. A leg whose final is stored is never re-decided; with the operation complete nothing is evaluated, no snapshot is taken and no key is written. -> dict of call counters"""
        self._require_recovery(); self._check_source_contract(); self._require_time_source(); AU.require_current(self.w.auth.evidence(), current_authority); self._ev_seen = current_authority
        w, r = self.w, self.r; plan = self.plan(); calls = {"use": 0, "record": 0, "issue": 0, "derive": 0, "pipeline": 0, "progress": 0}; pw0 = getattr(self, "_pw", 0)
        if plan is None: raise Refusal(self.op, code="SIM_FEED_NO_PLAN_TO_RESUME_HELD")
        if getattr(getattr(self._gate_port, "__self__", None), "preflight_stored", None) is not None: self._gate_port.__self__.preflight_stored(plan_recorded=True)      # R114 (item 9): every settlement prerequisite is checked BEFORE the first sibling effect (use / row / issue / receipt)
        pre = self.read()
        if pre["status"] in ("CORRUPT", "INCONSISTENT"): raise Refusal(self.op, code="SIM_FEED_STORES_INCONSISTENT_HELD:" + ",".join(pre["problems"])[:200])      # R88: checked BEFORE the first effect
        op = r.ledger.op_get(self.op)
        if op is None: self._resume_pipeline(plan, calls); op = r.ledger.op_get(self.op)
        if op is None or not op["complete"]:
            self._gate("use")      # R88: the consumer use is a NEW effect; the joint state is checked before any re-derivation consults current rights
            d = r.pinned_view(op["key"]) if op is not None else self.d; h = op["row"] if op is not None else self.h
            v = r.rehydrate(d, h, 1, self.op) if op is not None else self.v; self.d, self.v, self.h = d, v, h; sn = MX.snap(w, SNAP); calls["use"] += 1
            self._recheck_receipts(len(self.steps), "USE")
            if self.failed_source is not None: self._failed_gate(("FW", "ML"))
            self.out = r.use(d, v, 1, h, snapshot=sn, kinds=("FW", "ML"), operation=self.op); self.status = dict(r.status); op = r.ledger.op_get(self.op)
        if self._gate_port is not None: self._adopt_finals()      # R112 (strict V5+ only): finals stored by an EARLIER process are adopted through the route's own idempotent delivery so the parent response can be re-verified against them
        if self.failed_source is not None or getattr(self, "_receipts", None) is not None or self._gate_port is not None: self._pre_effect_all("PROGRESS")
        self._progress("consumed", self._identities() if not self.plan()["identities"] else None)
        rd = self.read()
        if rd["status"] in ("CORRUPT", "INCONSISTENT"): raise Refusal(self.op, code="SIM_FEED_STORES_INCONSISTENT_HELD:" + ",".join(rd["problems"])[:200])      # R88: never complete, publish or repair on top of stores that do not bind to each other
        unsettled = any(m.startswith("decision_settled:") for m in rd["missing"])      # R94: the output is durable but its decision is still R/K: completed by the exact idempotent retry under freshly checked authority, never blessed as verified
        if rd["fields"].get("recorded") is None or unsettled:
            self._gate("record")      # hold BEFORE any re-derivation: a re-derivation consults CURRENT rights
            d = r.pinned_view(op["key"]); self.d = d; fid, approvals = self._approvals(d)
            missing = self._pre_seal(plan, d, fid, approvals)      # R89: the partial evidence is VALIDATED against the intent BEFORE it is accepted or sealed; foreign or differing bytes are a typed hold, never blessed by sealing them
            unsettled = unsettled or self.rec.read_decision("XAUUSD", "H1", fid, self.cfg["save"][0], claim_ids=[a.approval_id for a in approvals])[0] == "INCOMPLETE"      # the plan may not carry the recording identity yet (a cut before the plan write): the decision is read by the identity just derived
            if missing or unsettled:      # a crash after the claims/save and before the plan write: what is missing is completed by the exact idempotent retry (claims repaired, nothing saved twice)
                calls["record"] += 1; self.rec_result = self._effect("record", lambda: self.rec.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, self.cfg["save"][0], self.cfg["save"][1], approvals=approvals, inputs_available=self._inputs_available()))
            self._progress("recorded", extra={"recording": fid, "audit": [a.approval_id for a in approvals]})
        else: self._progress("recorded")
        if self.read()["fields"].get("issuance") is None: calls["issue"] += 1; self._effect("issue", self._issue_from_store)
        self._progress("issued"); calls["progress"] = getattr(self, "_pw", 0) - pw0; return calls
    def _resume_pipeline(self, plan, calls):
        """cuts BEFORE the first consumer effect: continue the deterministic pipeline by durable predicates (committed row -> never re-recorded; accept/publish are idempotent); admission is idempotent by exact identity"""
        self._gate("pipeline")      # R88: admission/derivation/commit are NEW effects: the joint authority state is checked before the first one (a denied resume used to add Core journal records first)
        w, r = self.w, self.r; calls["pipeline"] += 1; out = []
        for i, (bar, x, y, av, fence) in enumerate(plan["steps"]):
            prow = sorted(r.ports["pending_rows"](), key=lambda p: p[1].event_time)
            self._capture_ticks(bar)      # R129: an adopted (already published) bar's offers are still made (idempotent RETRY) and read back: a resume never skips the intake
            if i < len(prow) and r.adopt_published_prefix(i, prow[i][0]): self._verify_admitted(bar, x, y, av); continue                      # fully published already: never re-derived (a later admission would change what it sees); R107: the ADOPTED prefix is re-verified against the plan before it is reused
            self._capture_ticks(bar); w.admit(bar, x, y, av); self._verify_admitted(bar, x, y, av); self._admit_p4(); self._extras(i); self._recheck_receipts(i + 1, "DERIVE"); d = r.derive(fence); self._selected(d, bar, av); calls["derive"] += 1; v, _ = r.evaluate(d); self.values.append(v)
            h = r.reattach_row(d, i, v)
            if h is None: self._recheck_receipts(i + 1, "RECORD"); h = r.record(i, d, v); calls["record"] += 1
            self._recheck_receipts(i + 1, "PUBLISH"); self._failed_gate(("FW", "ML")) if self.failed_source is not None else None; r.accept(d, v, h); r.publish(d, v, h); out.append((i, d, v, h))
        if not out or out[-1][0] != len(plan["steps"]) - 1:      # the LAST step was already published: its derivation is needed again only for the consumer use, and only after every admission (the original derived it after both)
            i = len(plan["steps"]) - 1; fence = plan["steps"][i][4]; d = r.derive(fence); calls["derive"] += 1; v, _ = r.evaluate(d); h = r.reattach_row(d, i, v)
            if h is None: raise Refusal(str(i), code="SIM_FEED_PUBLISHED_ROW_NOT_FOUND_HELD")
            out.append((i, d, v, h))
        self.d, self.v, self.h = out[-1][1:]
        w.o["B"][1]._gf = lambda proj, c=w.c, rw=w.a.raws["B"]: A._gw(proj, c, rw); w.res = w.o["B"][1].recover_publication(w.o["B"][0]); w.wire("B")
        self.sn = MX.snap(w, SNAP)
    def _issue_from_store(self):
        fs, ident = self._fw_ids(); op = self.r.ledger.op_get(self.op)
        self.out = {"FW": fs.outcome_for(ident["FW"]), "ML": types.SimpleNamespace(bindings=[fs.outcome_for(ident["ML"])])}; self.issue(from_stored=True)
    def read(self, expected=None):
        """PURE HISTORICAL READ (R87; the ONLY read API): no write, no approval claim, no evaluation, no fresh clock/snapshot, no issuance, even on partial or corrupt inputs. Never raises: -> {"status": COMPLETE_VERIFIED | INCOMPLETE | CORRUPT, "missing": [...], "problems": [...], "fields": {...}}. Needs NO authority evidence (clean historical replay stays possible when fresh authority is unavailable) and is NOT a Gateway decision. With `expected` (a dict of the SAME fields) every required field - values and status included - is compared."""
        out = {"status": "INCOMPLETE", "missing": [], "problems": [], "fields": {}}; f = out["fields"]
        try:
            plan = self.plan(); r = self.r
            if plan is None: out["missing"].append("plan")
            else: f["plan_progress"] = dict(plan["progress"]); f["authority_at_plan"] = plan["authority"]
            op = r.ledger.op_get(self.op)
            if op is None: out["missing"].append("operation")
            else:
                f["op"] = {k: {"state": v["state"], "receipt": v.get("receipt")} for k, v in op["legs"].items()}; f["op_complete"] = op["complete"]
                if not op["complete"]: out["missing"].append("operation_complete")
            fs, ident = self._fw_ids(plan); f["finals"] = {}      # by the plan's FULL identities when written, else by a UNIQUE consumer identity (an ambiguous one is a typed CORRUPT)
            for kind in ("FW", "ML"):
                fin = fs.outcome_for(ident[kind]) if kind in ident else None
                if fin is None: out["missing"].append("final:" + kind); continue
                b = _entry_bits(fin); f["finals"][kind] = {"identity": _ident(ident[kind]), "step": b.step_index, "bits": b.published_projection_bits.hex(), "value": struct.unpack(">d", b.published_projection_bits)[0]}
            if op is not None:
                fid = (plan["identities"].get("recording") if plan is not None else None)      # R88: the recording identity is the one STORED in the plan when it was saved; the pure read never re-derives the use (a re-derivation consults CURRENT rights and made a historical read depend on current permission)
                got = None if fid is None else self.rec.read_derived("XAUUSD", "H1", fid, self.cfg["save"][0])
                f["recorded"] = None if got is None else [got[0], got[1]]
                if got is None: out["missing"].append("recording")
            if plan is not None:
                for stage in ("consumed", "recorded", "issued"):
                    if not plan["progress"][stage]: out["missing"].append("progress:" + stage)      # R90: the stores may be complete while the plan flag lags (a cut before the flag): that is INCOMPLETE with this exact name, never COMPLETE_VERIFIED
                for a in plan["identities"].get("audit", []) if plan["identities"].get("recording") else []:
                    if self.audit_store.get(REC.SimRecorder._akey(a)) is None: out["missing"].append("recording_audit:" + str(a))      # R90: the FULL audit claim set
            if plan is not None and plan["identities"].get("recording"):      # R90: a FOREIGN record in a witnessed role is a typed problem (one operation per world; the set of audit claims is exactly the plan's)
                want = {REC.SimRecorder._akey(a_) for a_ in plan["identities"].get("audit", [])} | {REC.SimRecorder._rkey(a_) for a_ in plan["identities"].get("audit", [])} | {REC.SimRecorder._okey(("XAUUSD", "H1", plan["identities"]["recording"], self.cfg["save"][0]))}; extra = sorted(set(self.audit_store._d) - want)      # R92: the durable group RESERVATION keys of the plan's own ids are part of its record
                if extra: out["problems"].append("SIM_FEED_CROSS_STORE_FOREIGN_AUDIT_RECORD:%d" % len(extra))
            if plan is not None and plan["identities"].get("recording") and f.get("recorded") is not None:      # R94: the output-key DECISION relation is verified on the direct read (not only on the witnessed replay)
                v, det = self.rec.read_decision("XAUUSD", "H1", plan["identities"]["recording"], self.cfg["save"][0], claim_ids=plan["identities"].get("audit"))
                if v == "VERIFIED" and det: f["decision_format"] = det      # the historical R93 format is REPORTED, never silently equal to the current one
                if v == "INCONSISTENT": out["problems"].append("SIM_FEED_CROSS_STORE_DECISION_" + det)
                elif v == "INCOMPLETE": out["missing"].append("decision_settled:" + det)
            if sum(1 for k_ in self.issuer_store._d if k_.startswith("SIMULATION/predictive/")) > 1: out["problems"].append("SIM_FEED_CROSS_STORE_FOREIGN_ISSUANCE_RECORD")
            got = FM.SimPredictiveIssuer(self.issuer_store).lookup("fw-a", self.ret); f["issuance"] = None if got is None else got.issuance_id
            if got is None: out["missing"].append("issuance")
            f["authority"] = {"epoch": self.w.auth.evidence().epoch, "digest": self.w.auth.evidence().digest}
            f["current_use"] = list(self.w.auth.effect_state()[1])      # R88: CURRENT permission is reported SEPARATELY from the historical status (a denied current use never turns a complete history CORRUPT)
        except Refusal as e: out["status"] = "CORRUPT"; out["problems"].append(getattr(e, "code", "REFUSAL")); return out
        except Exception as e: out["status"] = "CORRUPT"; out["problems"].append("UNEXPECTED_" + type(e).__name__); return out
        if plan is not None: self._bind_check(plan, out)
        if not out["missing"]: out["status"] = "COMPLETE_VERIFIED"
        if out["status"] == "INCOMPLETE" and any(p.startswith("SIM_FEED_CROSS_STORE") for p in out["problems"]): out["status"] = "INCONSISTENT"
        elif out["status"] == "COMPLETE_VERIFIED" and any(p.startswith("SIM_FEED_CROSS_STORE") for p in out["problems"]): out["status"] = "INCONSISTENT"
        if expected is not None:
            diff = sorted(k for k in expected if k != "status" and f.get(k) != expected[k])
            if expected.get("status") not in (None, out["status"]): diff.append("status")
            if diff: out["problems"].append("DIFFERS:" + ",".join(diff)); out["status"] = "CORRUPT" if out["status"] == "COMPLETE_VERIFIED" else out["status"]
        return out

def dump_images(images): return {n: {k: base64.b64encode(v).decode("ascii") for k, v in img.items()} for n, img in images.items()}
def load_images(j): return {n: {k: base64.b64decode(v) for k, v in img.items()} for n, img in j.items()}
def witness_json(w): return {"witness_id": w.witness_id, "namespace": w.namespace, "scope": list(w.scope), "cut_seq": w.cut_seq, "prior_hash": w.prior_hash, "stores": [[n, [list(p) for p in ks]] for n, ks in w.stores], "views": list(w.views), "lineage": list(w.lineage)}
def witness_load(j): return R.SimWitness(j["witness_id"], j["namespace"], tuple(j["scope"]), j["cut_seq"], j["prior_hash"], tuple((n, tuple(tuple(p) for p in ks)) for n, ks in j["stores"]), tuple(j["views"]), tuple(j["lineage"]))
SAME = ("value", "values", "status", "fw", "ml", "finals", "finals_full", "op", "recorded", "issuance", "fw_ml_edge", "authority")


BASE_KEYS = {"namespace", "roles", "witness_hash", "report", "read"}; RESUME_KEYS = BASE_KEYS | {"generation", "source_witness_hash", "source_images_sha256"}
GEN_BASE_OFFSET = 0      # R91: a witness that is not a resume witness is generation 0; the generation of a resume witness is DERIVED from its (hash-bound) id, never read from expected.json
_RESUME_ID = __import__("re").compile(r"\AW-resume-([1-9][0-9]{0,5})-([0-9a-f]{8})\Z")
_HEX64 = __import__("re").compile(r"\A[0-9a-f]{64}\Z")
def derived_generation(wit):
    """-> (generation, problems). The witness id is covered by witness_hash (so by the supplied trusted anchor when one is given); `W-resume-<n>-<first 8 of the prior hash>` must name ITS OWN prior link. Display-only otherwise."""
    m = _RESUME_ID.match(wit.witness_id)
    if m is None: return GEN_BASE_OFFSET, ([] if not wit.witness_id.startswith("W-resume") else ["resume_id_malformed"])
    n = int(m.group(1)); bad = [] if m.group(2) == wit.prior_hash[:8] else ["resume_id_prior_hash_differs"]
    return GEN_BASE_OFFSET + n, bad
def verify_expected(exp, wit, world):
    """-> problems list. Closed field set and exact types of expected.json, the generation DERIVED from the witness chain, the stored prior link against the witness's own prior_hash, source image digests as shape-only DISPLAY fields (the source generation's bytes are not retained, so they cannot be re-verified: stated), and the stored report fields against the REOPENED world."""
    P = []
    if type(exp) is not dict: return ["not_an_object"]
    gen, bad = derived_generation(wit); P += bad
    allowed = RESUME_KEYS if gen else BASE_KEYS
    if set(exp) != allowed: P.append("field_set:" + ",".join(sorted(set(exp) ^ allowed))[:120])
    if type(exp.get("namespace")) is not str or type(exp.get("witness_hash")) is not str or type(exp.get("roles")) is not list: P.append("shape")
    if gen:
        g = exp.get("generation")
        if type(g) is not int or g != gen: P.append("generation_differs_from_the_witness_chain")
        if exp.get("source_witness_hash") != wit.prior_hash or type(exp.get("source_witness_hash")) is not str: P.append("source_witness_hash_differs_from_the_witness_prior_link")
        si = exp.get("source_images_sha256")
        if not (type(si) is dict and sorted(si) == sorted(exp.get("roles") or []) and all(type(v) is str and _HEX64.match(v) for v in si.values())): P.append("source_images_sha256_shape")
    rep = exp.get("report")
    if rep is not None:
        if type(rep) is not dict: P.append("report_shape")
        else:
            now = world.report()
            for k in ("op", "recorded", "issuance", "finals_full", "values", "inputs", "value", "stored_result"):
                if rep.get(k) != now.get(k): P.append("report." + k)
    return P

def _expected_fields(rep):
    """the fields the pure read is compared against: values, finals identities and bits, receipts, recording, issuance (status included)"""
    return {"op": rep["op"], "recorded": rep["recorded"], "issuance": rep["issuance"], "finals": rep["finals_full"]}

HOOKS = {}      # R89 test seam ONLY: named barrier points inside `main` (never set by the CLI itself)
def _hook(name):
    h = HOOKS.get(name)
    if h is not None: h()
def main(argv):
    """python -B -m stage_a.candidate_s3a.sim_feed run DIR | reopen DIR | resume DIR OUT AUTH_EPOCH AUTH_DIGEST   (reopen is the PURE read and needs no authority; resume needs the CURRENT authority head supplied on the command line, writes ONLY into OUT and leaves DIR intact, and fails closed (non-zero, no OUT) on partial or inconsistent evidence)"""
    if len(argv) < 3 or argv[1] not in ("run", "reopen", "resume") or (argv[1] == "resume" and len(argv) not in (6, 7)) or (argv[1] == "reopen" and len(argv) not in (3, 4)) or (argv[1] == "run" and len(argv) != 3): print(main.__doc__); return 2
    cmd, d = argv[1], argv[2]; trusted = (argv[3] if cmd == "reopen" and len(argv) == 4 else argv[6] if cmd == "resume" and len(argv) == 7 else None)      # R88: an OPTIONAL independently held witness hash (from the previous process's stdout); a directory never certifies itself when one is given
    if cmd == "run":
        f = Feed.new(); f.run(stages=f.cut); wit = f.cut("final"); rep = f.report(); os.makedirs(d, exist_ok=True)
        json.dump(dump_images(f.images()), open(os.path.join(d, "images.json"), "w")); json.dump(witness_json(wit), open(os.path.join(d, "witness.json"), "w")); rd = f.read()
        json.dump({"namespace": NS, "roles": list(ROLES), "witness_hash": wit.witness_hash, "report": rep, "read": rd}, open(os.path.join(d, "expected.json"), "w"), indent=1, sort_keys=True)
        for label, w_, img_ in f.cuts:      # every interruption point is a self-contained directory a fresh process can reopen / resume
            cd = os.path.join(d, "cut_" + label); os.makedirs(cd, exist_ok=True); json.dump(dump_images(img_), open(os.path.join(cd, "images.json"), "w")); json.dump(witness_json(w_), open(os.path.join(cd, "witness.json"), "w"))
            json.dump({"namespace": NS, "roles": list(ROLES), "witness_hash": w_.witness_hash, "report": None, "read": None}, open(os.path.join(cd, "expected.json"), "w"), indent=1, sort_keys=True)
        print(json.dumps(rep, sort_keys=True)); return 0
    try: exp = json.load(open(os.path.join(d, "expected.json"))); images = load_images(json.load(open(os.path.join(d, "images.json")))); wit = witness_load(json.load(open(os.path.join(d, "witness.json"))))
    except (OSError, ValueError, KeyError, TypeError) as e: print(json.dumps({"opened": False, "code": "SIM_FEED_GENERATION_INCOMPLETE_HELD", "detail": type(e).__name__})); return 1      # a partial/garbled generation is a typed hold, never a traceback
    if not (type(exp) is dict and type(exp.get("witness_hash")) is str and type(exp.get("namespace")) is str and type(exp.get("roles")) is list): print(json.dumps({"opened": False, "code": "SIM_FEED_EXPECTED_RECORD_INVALID_HELD", "problems": ["shape"]})); return 1      # R91: a non-object / mistyped record is a typed hold, never an AttributeError/TypeError
    if trusted is not None and trusted != exp["witness_hash"]: print(json.dumps({"opened": False, "code": "CAND_OPEN_TRUSTED_ANCHOR_DIFFERS_HELD"})); return 1
    if cmd == "resume" and os.path.exists(argv[3]) and os.listdir(argv[3]): print(json.dumps({"resumed": False, "code": "SIM_FEED_OUT_EXISTS_HELD"})); return 1      # no overwrite, no partial-generation reuse
    if cmd == "resume": _hook("after_out_check")
    src_images = copy.deepcopy(images)
    try: ow = O.open_replay(images, wit, trusted_hash=exp["witness_hash"], latest_hash=exp["witness_hash"], expect_namespace=exp["namespace"], compose=Feed.compose, readers_of=lambda f: f.readers(), expected_roles=tuple(exp["roles"]))
    except Refusal as e: print(json.dumps({"opened": False, "code": e.code})); return 1      # R91: a swapped / foreign witness is a typed hold, nothing written
    f = ow.world; before = copy.deepcopy(f.images())
    vp = verify_expected(exp, wit, f)
    if vp: print(json.dumps({"opened": False, "code": "SIM_FEED_EXPECTED_RECORD_INVALID_HELD", "problems": vp[:12]})); return 1      # R91: nothing is written, nothing is resumed
    if cmd == "reopen":
        rd = f.read(expected=None if exp["read"] is None else exp["read"]["fields"] | {"status": exp["read"]["status"]}); unchanged = before == f.images()
        print(json.dumps({"opened": ow.mode, "witness_hash": ow.witness_hash, "read_status": rd["status"], "problems": rd["problems"], "missing": rd["missing"], "images_byte_identical_after_read": unchanged, "roles": {n: len(i) for n, i in sorted(f.images().items())}}, sort_keys=True)); return 0 if (unchanged and rd["status"] not in ("CORRUPT", "INCONSISTENT") and (exp["read"] is None or rd["status"] == "COMPLETE_VERIFIED")) else 1
    try: ev = AU.AuthorityEvidence(int(argv[4]), argv[5]); calls = f.resume(ev)
    except Refusal as e: print(json.dumps({"resumed": False, "code": e.code})); return 1
    rd = f.read()
    if rd["status"] != "COMPLETE_VERIFIED": print(json.dumps({"resumed": True, "calls": calls, "read_status": rd["status"], "written": False})); return 1
    out = argv[3]; os.makedirs(out, exist_ok=True); gen = derived_generation(wit)[0] + 1      # R91: from the verified witness chain, never from the editable record
    _hook("before_claim")
    try: cfd = os.open(os.path.join(out, ".claim"), os.O_CREAT | os.O_EXCL | os.O_WRONLY)      # R89: EXCLUSIVE publication: exactly one process creates the claim; the loser writes NOTHING and gets a typed hold (the check-then-write race of R88 let both succeed and the last writer clobber the first)
    except FileExistsError: print(json.dumps({"resumed": False, "code": "SIM_FEED_OUT_CLAIMED_HELD"})); return 1
    os.write(cfd, ("%d:%s" % (os.getpid(), wit.witness_hash)).encode("ascii")); os.close(cfd)
    _hook("after_claim")      # R90 test seam: a real crash HERE leaves a partial claim
    nw = f.witness("W-resume-%d-%s" % (gen, wit.witness_hash[:8]), prior=wit, prior_bytes=src_images)      # the NEW generation is witnessed and CHAINED to its source witness
    files = {"images.json": json.dumps(dump_images(f.images())), "witness.json": json.dumps(witness_json(nw)), "expected.json": json.dumps({"namespace": NS, "roles": list(ROLES), "witness_hash": nw.witness_hash, "report": dict(f.report(), historical_status=(exp["report"] or {}).get("status") if exp.get("report") else None, invocation_status=f.report()["status"]), "read": rd, "generation": gen, "source_witness_hash": wit.witness_hash, "source_images_sha256": {n: _h(json.dumps(sorted((k, _h(v)) for k, v in im.items())).encode()) for n, im in sorted(src_images.items())}}, indent=1, sort_keys=True)}
    for name in ("images.json", "witness.json", "expected.json"):      # expected.json LAST: its presence is the commit marker; each file lands atomically (tmp + replace), so a crash leaves NO coherent generation
        tmp = os.path.join(out, name + ".tmp"); open(tmp, "w").write(files[name]); os.replace(tmp, os.path.join(out, name))
    print(json.dumps({"resumed": True, "calls": calls, "read_status": rd["status"], "witness_hash": nw.witness_hash, "generation": gen}, sort_keys=True)); return 0
if __name__ == "__main__": sys.exit(main(sys.argv))
