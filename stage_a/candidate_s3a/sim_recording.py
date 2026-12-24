"""R83 SIM recording-policy REHEARSAL (isolated, NON-AUTHORITATIVE; CAND_*/SIM_* codes are candidate codes). It adopts NO schedule, field, retention, rights, backfill or approval policy: every parameter (policy ref/version/pairs/times/expiry/pause, approval kinds, ids) is SUPPLIED by the caller and exists only to exercise the checks. SOURCE LIMIT: no governing source was opened in R83 (the Composer mutant-83 and Registry citations remain Manager-cited, unread).
ALL checks run BEFORE the first effect (`admit`/derived store). Order: types -> policy known/mode/version -> pair -> contemporaneous rights at the ORIGINAL and the WALL time (exact `True`) -> expiry -> schedule or typed on-demand approval -> pause (an explicit typed override for that exact time; an empty/absent/bool 'authorization' is nothing) -> approval-id uniqueness (same content = idempotent retry returning the first result; different content = refused). Raw admission, approval to CALCULATE and approval to PERSIST a derived formula are three separate things: raw admission needs neither; saving a derived formula needs BOTH; an on-demand calculation persists nothing."""
import dataclasses as dc, hashlib, json, math, re, struct, types
from ..errors import Refusal

MODES = ("AUTOMATIC", "ON_DEMAND")
KINDS = ("ON_DEMAND", "BACKFILL", "PAUSE_OVERRIDE", "CALCULATE", "PERSIST_DERIVED")

@dc.dataclass(frozen=True)
class SimPolicy:
    ref: str; version: int; pairs: tuple; mode: str; times: tuple = (); expires: int = None; paused: tuple = ()
@dc.dataclass(frozen=True)
class Approval:
    """typed approval: bound to ONE policy ref + version, a scope of (instrument, timeframe) pairs, an optional exact original time and subject (bar or formula id), and a unique id"""
    kind: str; policy_ref: str; version: int; scope: tuple; approval_id: str; original_time: int = None; subject: str = ""
    period: tuple = None            # R84: an explicit bounded (first, last) original-time period; CALCULATE / PERSIST_DERIVED need an exact original_time OR a period (never "any time")
    formula_version: str = ""       # R84: derived approvals bind the formula version and the source view they were granted for
    source_view: str = ""

def _int(x): return type(x) is int
def _dkey(key): return "sim-recording/derived/" + hashlib.sha256(json.dumps(key, sort_keys=True).encode("utf-8")).hexdigest()
def _need(ok, why, code): 
    if not ok: raise Refusal(why, code=code)

class HistoricalWitness:
    """R96/R97: INDEPENDENT provenance for output-key decisions written BEFORE the `fmt` marker existed (R93: no original content; R94: original content present, no marker). Supplied from OUTSIDE the image (never read from it).
    R97: the object is IMMUTABLE after construction (read-only properties; the content digest is fixed at construction and re-computed at every check, so a mutated private field is detected), the source id must be a non-empty exact `str`
    (None, "", False, 123 are malformed) and every entry must be (key under sim-recording/decision/, label in LABELS, 64 lower-hex sha256). A malformed witness never raises at construction; `problems()` names the first defect (fail closed at use)."""
    LABELS = ("R93", "R94", "CUR")      # R104: "CUR" = an independently captured CURRENT-format (fmt-bearing) decision: what a connected strict recorder may restore after a loss
    _HEX = re.compile(r"[0-9a-f]{64}")
    def __init__(self, source_id, entries):
        bad = None
        try: items = tuple(sorted((k, (v[0], v[1])) for k, v in dict(entries).items()))
        except Exception: items = (); bad = "ENTRIES_SHAPE"
        object.__setattr__(self, "_sid", source_id); object.__setattr__(self, "_items", items); object.__setattr__(self, "_bad", bad)
        object.__setattr__(self, "_fixed", self._digest_now())
    def __setattr__(self, n, v): raise AttributeError("HistoricalWitness is immutable")
    def _digest_now(self):
        try: return hashlib.sha256(json.dumps([self._sid, self._items], sort_keys=True).encode("utf-8")).hexdigest()
        except Exception: return None
    @property
    def source_id(self): return self._sid
    @property
    def entries(self): return types.MappingProxyType(dict(self._items))
    def problems(self):
        if self._bad: return self._bad
        if type(self._sid) is not str or not self._sid: return "SOURCE_ID"
        for k, v in self._items:
            if type(k) is not str or not k.startswith("sim-recording/decision/"): return "ENTRY_KEY"
            if type(v) is not tuple or len(v) != 2 or type(v[0]) is not str or v[0] not in self.LABELS: return "ENTRY_LABEL"
            if type(v[1]) is not str or not self._HEX.fullmatch(v[1]): return "ENTRY_DIGEST"
        if self._digest_now() != self._fixed: return "MUTATED_AFTER_CONSTRUCTION"
        return None
    def digest(self): return self._fixed
    @classmethod
    def capture(cls, source_id, astore, include_current=False):
        """a trusted capture of the CURRENT stored marker-less decisions (a test stands in for the external capture made when the image was written). R104: `include_current=True` ALSO pins the current-format (`fmt`) decisions as "CUR" entries (the pre-damage witness of a normal connected world)"""
        out = {}
        for k in astore.list_prefix("sim-recording/decision/"):
            raw = astore.get(k)[0]; d = json.loads(raw.decode("ascii") if isinstance(raw, bytes) else raw); h = hashlib.sha256(raw if isinstance(raw, bytes) else raw.encode("ascii")).hexdigest()
            if "fmt" not in d: out[k] = ("R94" if "ct" in d else "R93", h)
            elif include_current: out[k] = ("CUR", h)
        return cls(source_id, out)
class WitnessSource:
    """R97 EXPLICIT OPT-IN SIMULATION of an external pinned-provenance source (NOT a real authority: no real historical provenance source is appointed; that stays with Sallah and the storage/publisher owner). It pins a witness's
    (source_id, content digest) OUTSIDE the image and revokes by source id. `verify` is re-run on EVERY read (nothing is cached across a restart). Without a WitnessSource the recorder is UNBOUND and a marker-less decision stays INCOMPLETE."""
    def __init__(self): self._pin = {}; self._old = {}; self._revoked = set(); self._events = []
    def characterise(self, w):
        """R98: what a CURRENT pin of this witness is. A pin made after a revocation is an explicit SIMULATION RE-PIN of the same bytes (the test chose to restore it); it is NEVER fresh or real provenance, and nothing here appoints a historical source"""
        sid = getattr(w, "source_id", None); ev = [e for e in self._events if e[1] == sid]
        if not ev or sid not in self._pin or sid in self._revoked or self._pin[sid] != w.digest(): return "NOT_CURRENTLY_PINNED"
        return "SIMULATION_REPIN_AFTER_REVOKE" if any(e[0] == "REPIN_AFTER_REVOKE" for e in ev) else "SIMULATION_PIN"
    def pin(self, w):
        if type(w) is not HistoricalWitness or w.problems(): raise ValueError("witness malformed")
        self._events.append(("REPIN_AFTER_REVOKE" if w.source_id in self._revoked else "PIN", w.source_id, w.digest()))
        if w.source_id in self._pin and self._pin[w.source_id] != w.digest(): self._old.setdefault(w.source_id, set()).add(self._pin[w.source_id])
        self._pin[w.source_id] = w.digest(); self._revoked.discard(w.source_id); return self
    def revoke(self, source_id): self._revoked.add(source_id)
    def verify(self, w):
        """-> None (pinned, current, not revoked) or MISSING / REVOKED / STALE / WRONG"""
        sid = w.source_id
        if sid not in self._pin: return "MISSING"
        if sid in self._revoked: return "REVOKED"
        if w.digest() == self._pin[sid]: return None
        return "STALE" if w.digest() in self._old.get(sid, ()) else "WRONG"
class SimRecorder:
    def __setattr__(self, name, value):
        if name == "strict_loss" and self.__dict__.get("_mode_locked") and value is not self.__dict__.get("strict_loss"): raise Refusal("strict_loss", code="SIM_RECORDING_STRICT_MODE_IS_LOCKED_HELD")      # R103: the recovery mode is not toggled after opening
        object.__setattr__(self, name, value)
    def __init__(self, admit, policies, rights, derived_store=None, audit_store=None):
        _need(callable(admit) and callable(rights) and type(policies) is dict, "ports", "SIM_RECORDING_PORTS_INCOMPLETE_HELD")
        self._admit, self._pol, self._rights = admit, dict(policies), rights; self.audit = {}; self._loss_raw = {}; self.derived = {}; self._contents = {}; self._records = {}; self._store = derived_store; self._astore = audit_store      # optional durable store (get / put_if_absent): a fresh recorder over it reads the ORIGINAL results
    # ---- checks (no effect) ----
    def _policy(self, ref, version):
        _need(type(ref) is str and ref, "policy ref", "SIM_RECORDING_POLICY_MISSING_HELD")
        p = self._pol.get(ref); _need(p is not None, ref, "SIM_RECORDING_POLICY_UNKNOWN_HELD")
        _need(type(p) is SimPolicy and p.mode in MODES, str(getattr(p, "mode", None)), "SIM_RECORDING_POLICY_MODE_UNKNOWN_HELD")
        _need(_int(version) and version == p.version, str(version), "SIM_RECORDING_POLICY_VERSION_DIFFERS_HELD"); return p
    def _common(self, ref, version, inst, tf, original_t, wall):
        _need(type(inst) is str and type(tf) is str and inst and tf and _int(original_t) and _int(wall) and wall >= original_t, "args", "SIM_RECORDING_ARGUMENTS_MALFORMED")
        p = self._policy(ref, version); _need((inst, tf) in p.pairs, inst + tf, "SIM_RECORDING_PAIR_NOT_IN_POLICY")
        for t, label in ((original_t, "ORIGINAL"), (wall, "WALL")):
            try: ok = self._rights(inst, tf, t)
            except Exception as e: raise Refusal(type(e).__name__, code="SIM_RECORDING_RIGHTS_CALLBACK_RAISED_HELD") from e
            _need(ok is True, "%s@%s" % (inst, label), "SIM_RECORDING_RIGHTS_MISSING")                  # rights must hold when the bar OCCURRED and when it is WRITTEN
        _need(p.expires is None or wall < p.expires, str(wall), "SIM_RECORDING_POLICY_EXPIRED"); return p
    @staticmethod
    def _exact(a):
        """exact field types (a bool is not an int; `True == 1` must never match version 1), no loose scope or period shapes"""
        return (type(a.kind) is str and type(a.policy_ref) is str and type(a.version) is int and type(a.approval_id) is str and bool(a.approval_id) and type(a.subject) is str and type(a.formula_version) is str and type(a.source_view) is str
                and type(a.scope) is tuple and all(type(x) is tuple and len(x) == 2 and type(x[0]) is str and type(x[1]) is str for x in a.scope) and (a.original_time is None or type(a.original_time) is int)
                and (a.period is None or (type(a.period) is tuple and len(a.period) == 2 and type(a.period[0]) is int and type(a.period[1]) is int and a.period[0] <= a.period[1])))
    def _approval(self, approvals, kind, p, inst, tf, original_t=None, subject="", *, derived=False, formula_version="", source_view=""):
        for a in approvals if type(approvals) in (list, tuple) else ():
            if not (type(a) is Approval and self._exact(a)): continue
            if not (a.kind == kind and a.policy_ref == p.ref and a.version == p.version and (inst, tf) in a.scope and a.subject == subject): continue
            if derived:                                                                                                  # derived approvals: a bound time or period, formula version and source view EXACTLY as approved
                if original_t is None or not ((a.original_time is not None and a.original_time == original_t) or (a.period is not None and a.period[0] <= original_t <= a.period[1])): continue
                if a.formula_version != formula_version or a.source_view != source_view: continue
            elif original_t is not None and a.original_time != original_t: continue
            return a
        return None
    @staticmethod
    def _adigest(content): return hashlib.sha256(json.dumps(content, sort_keys=True, default=repr).encode("utf-8")).hexdigest()
    @staticmethod
    def _akey(aid): return "sim-recording/audit/" + hashlib.sha256(aid.encode("utf-8")).hexdigest()
    def _peek(self, aid, content):
        """read-only: REUSED when the id is already claimed with other content (so a loser claims nothing)"""
        if self._astore is None:
            got = self.audit.get(aid); _need(got is None or self._adigest(got[0]) == self._adigest(content), aid, "SIM_RECORDING_APPROVAL_ID_REUSED"); return
        try: cur = self._astore.get(self._akey(aid))
        except Exception as e: raise Refusal(aid, code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
        _need(cur is None or cur[0] == self._adigest(content).encode("ascii"), aid, "SIM_RECORDING_APPROVAL_ID_REUSED")
    def _claimed(self, aid):
        """R92: read-only, True when ANY claim exists at this id (content-blind: used by the PREFLIGHT, where a value that is not yet computed cannot be compared)"""
        if self._astore is None: return self.audit.get(aid) is not None
        try: return self._astore.get(self._akey(aid)) is not None
        except Exception as e: raise Refusal(aid, code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
    def _reservation(self, aid):
        if self._astore is None: return None
        try: cur = self._astore.get(self._rkey(aid))
        except Exception as e: raise Refusal(aid, code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
        if cur is None: return None
        try: d = json.loads(cur[0])
        except Exception: return None
        return d if type(d) is dict else None
    def _reserved_kind(self, aid):
        if self._astore is None: return None
        try: cur = self._astore.get(self._rkey(aid))
        except Exception as e: raise Refusal(aid, code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
        if cur is None: return None
        try: d = json.loads(cur[0])
        except Exception: return "CORRUPT"
        return d.get("kind", "RAW") if d.get("st") in ("R", "C") else None
    def _preflight(self, approvals, p, inst, tf, original_t, fid, fver, sview, ref, version):
        """R92 D: every contradiction determinable from the approvals and the durable claim table is held BEFORE the route is evaluated. SEPARATED: authority to CALCULATE (a grant, shared and idempotent by its digest), permission to PERSIST (an exclusive id, claimed with the value), retry semantics (an existing derived record makes the persist id's content known; otherwise any prior claim of it is another use). Reads only; it claims nothing. The live recheck at the durable effect (save_derived) remains."""
        kw = dict(derived=True, formula_version=fver, source_view=sview)
        ca = self._approval(approvals, "CALCULATE", p, inst, tf, original_t, fid, **kw); pa = self._approval(approvals, "PERSIST_DERIVED", p, inst, tf, original_t, fid, **kw)
        ov = self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t) if original_t in p.paused else None
        ids = [ca.approval_id, pa.approval_id] + ([ov.approval_id] if ov is not None else []); _need(len(set(ids)) == len(ids), "ids", "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD")
        grant = ("CALCULATE", ca.policy_ref, ca.version, tuple(ca.scope), ca.subject, ca.original_time, ca.period, ca.formula_version, ca.source_view); self._peek(ca.approval_id, grant)
        if ov is not None: self._peek(ov.approval_id, ("PAUSE_OVERRIDE", ref, version, inst, tf, original_t, "DERIVED", fid))
        old = self._get_derived((inst, tf, fid, original_t)); use = self._okey((inst, tf, fid, original_t)).rsplit("/", 1)[1]
        for aid in [pa.approval_id] + ([ov.approval_id] if ov is not None else []):      # R94: an id COMMITTED for another logical output is a known incompatible use: held before the route is evaluated
            rv = self._reservation(aid)
            if rv is not None and rv.get("st") == "C" and rv.get("use") and rv["use"] != use: raise Refusal(aid, code="SIM_RECORDING_APPROVAL_ID_REUSED")
        if old is not None: self._peek(pa.approval_id, old[2])
        else: _need(self._reserved_kind(pa.approval_id) in (None, "DERIVED"), pa.approval_id, "SIM_RECORDING_APPROVAL_ID_REUSED")      # a RAW-kind reservation is a different use of the id; a legacy claim with no reservation (or a derived one: possibly this very operation, interrupted) cannot be judged without the value and is left to the live check at the effect
    def _claim(self, aid, content):
        """R86: CLAIM an approval id FIRST, atomically (put_if_absent) in the durable audit store with the digest of its exact use. -> True when this call owns/continues the claim; REUSED when another content holds it (a corrupt claim never matches). Without an audit store only the local table applies."""
        dg = self._adigest(content)
        if self._astore is None:
            got = self.audit.get(aid); _need(got is None or self._adigest(got[0]) == dg, aid, "SIM_RECORDING_APPROVAL_ID_REUSED"); return
        try:
            won = self._astore.put_if_absent(self._akey(aid), dg.encode("ascii"))
            cur = None if won else self._astore.get(self._akey(aid))
        except Exception as e: raise Refusal(aid, code="SIM_RECORDING_STORE_WRITE_FAILED_HELD") from e
        if not won:
            if cur is None: raise Refusal(aid, code="SIM_RECORDING_STORE_WRITE_FAILED_HELD")
            _need(cur[0] == dg.encode("ascii"), aid, "SIM_RECORDING_APPROVAL_ID_REUSED")
    def _claim_all(self, pairs):
        """R89: EVERY applicable authorisation of ONE effect is claimed once. (1) the ids must be pairwise DISTINCT (one id never serves two roles of an effect); (2) ALL are peeked first, so a conflict claims NOTHING; (3) then each is claimed (an interrupted sequence is completed by the exact retry, because a claim of the same digest is idempotent). pairs: [(approval_id, content)]"""
        ids = [i for i, _ in pairs]; _need(len(set(ids)) == len(ids), "ids", "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD")
        for i, c in pairs: self._peek(i, c)
        for i, c in pairs: self._claim(i, c)
    # ---- R92 E: durable group reservation (exclusive ids reserved in ONE canonical order with an owner token, released by the owner on contention, never stranded) ----
    @staticmethod
    def _rkey(aid): return "sim-recording/reserve/" + hashlib.sha256(aid.encode("utf-8")).hexdigest()
    @staticmethod
    def _opdg(pairs, shared): return hashlib.sha256(json.dumps([sorted([i, SimRecorder._adigest(c)] for i, c in pairs), sorted([i, SimRecorder._adigest(c)] for i, c in shared)], sort_keys=True).encode("utf-8")).hexdigest()
    def _reserve(self, pairs, op, kind="RAW", use=None):
        """-> list of (key, etag-after) reserved by THIS operation. Exclusive ids only, sorted (a canonical order, never the only protection: the owner token + release below are). Another operation's live reservation is CONTENDED (a retryable hold, distinct from REUSED); a committed claim is REUSED. With no audit store there is nothing durable to reserve (stated limit)."""
        held = []
        if self._astore is None: return held
        try:
            for i, c in sorted(pairs, key=lambda x: x[0]):
                k = self._rkey(i); want = json.dumps(dict({"op": op, "st": "R", "kind": kind}, **({"use": use} if use else {})), sort_keys=True).encode("ascii")      # R94: the LOGICAL OUTPUT the id is reserved for (so a later use of a committed id for another output is known WITHOUT evaluating)
                if self._astore.put_if_absent(k, want): held.append(k); continue
                cur = self._astore.get(k); d = json.loads(cur[0]) if cur is not None else {}
                if d.get("op") == op and d.get("st") in ("R", "C"): held.append(k); continue      # our own reservation (a retry resumes it)
                if d.get("st") == "X" and self._astore.put_if_match(k, want, cur[1]): held.append(k); continue      # a RELEASED reservation is re-takeable
                if d.get("st") == "C": self._release(held, op); raise Refusal(i, code="SIM_RECORDING_APPROVAL_ID_REUSED")      # another operation COMMITTED this id: a denial, not a contention
                self._release(held, op); raise Refusal(i, code="SIM_RECORDING_APPROVAL_CONTENDED_HELD")      # a live reservation by another operation: nothing of ours is left behind
        except Refusal: raise
        except Exception as e:
            self._release(held, op); raise Refusal("reserve", code="SIM_RECORDING_STORE_WRITE_FAILED_HELD") from e
        return held
    def _release(self, held, op):
        for k in held:
            try:
                cur = self._astore.get(k)
                if cur is not None and json.loads(cur[0]).get("op") == op and json.loads(cur[0]).get("st") == "R": self._astore.put_if_match(k, json.dumps(dict(json.loads(cur[0]), st="X"), sort_keys=True).encode("ascii"), cur[1])
            except Exception: pass      # an unreleasable reservation stays owned by its operation: the exact retry resumes it
    def _finish(self, held, op):
        for k in held:
            try:
                cur = self._astore.get(k)
                if cur is not None and json.loads(cur[0]).get("op") == op and json.loads(cur[0]).get("st") == "R": self._astore.put_if_match(k, json.dumps(dict(json.loads(cur[0]), st="C"), sort_keys=True).encode("ascii"), cur[1])
            except Exception: pass
    # ---- R93 P4: ONE recoverable decision per LOGICAL OUTPUT KEY, written before any irreversible claim ----
    # record {op, cd, st}: op = the approvals operation digest, cd = the digest of the exact saved content. R = decided, nothing irreversible yet (a competitor with a DIFFERENT value may take it over by CAS); K = claims begun (never taken over; only the owner's exact retry resumes it, a competitor is CONTENDED, a retryable hold); C = persisted; X = released by its owner before any claim.
    @staticmethod
    def _okey(key): return "sim-recording/decision/" + hashlib.sha256(("OUT|" + _dkey(key)).encode("utf-8")).hexdigest()
    @staticmethod
    def _orec(op, cd, st, ct=None):
        d = {"op": op, "cd": cd, "st": st}
        if ct is not None: d["ct"] = list(ct); d["fmt"] = SimRecorder.FMT      # R94: the EXACT original content (incl. the value bits): what a roll-forward may complete, never a guessed value
        return json.dumps(d, sort_keys=True).encode("ascii")
    def _out_begin(self, key, cd, op, content):
        """-> the decision key this operation OWNS, or None (no store, or the same value is already decided under other grants: idempotent shared completion). A different committed value is CONFLICT; a live competing decision is CONTENDED."""
        if self._astore is None: return None
        k = self._okey(key); want = self._orec(op, cd, "R", content)
        try:
            for _ in range(4):
                cur = self._astore.get(k)
                if cur is None:
                    if self._astore.put_if_absent(k, want): return k
                    continue
                d = json.loads(cur[0])
                if d["cd"] == cd and d["op"] == op:
                    if d["st"] != "X": return k      # our own decision (R/K/C): an exact retry resumes it
                    if self._astore.put_if_match(k, want, cur[1]): return k
                    continue
                if d["cd"] == cd:
                    if d["st"] in ("K", "C"): return None        # R94: the same value PROTECTED (claims begun or persisted) under other grants: both complete idempotently
                    if self._astore.put_if_match(k, want, cur[1]): return k      # R94: an equal digest on a REPLACEABLE decision (R/X) cannot bypass the fence: it is taken over like any other
                    continue
                old = self._read_derived(key)
                if old is not None:
                    if old[2] == content: return None
                    raise Refusal(str(key), code="SIM_RECORDING_DERIVED_CONFLICT_HELD")      # a different value is durable: nothing of ours was reserved or claimed
                if d["st"] in ("R", "X"):
                    if self._astore.put_if_match(k, want, cur[1]): return k      # nothing irreversible had begun: take the decision over atomically
                    continue
                break
        except Refusal: raise
        except Exception as e: raise Refusal("decision", code="SIM_RECORDING_STORE_WRITE_FAILED_HELD") from e
        raise Refusal(str(key), code="SIM_RECORDING_APPROVAL_CONTENDED_HELD")
    def _release_own(self, pairs, op):
        """the OWNER's cleanup of its own leftover reservations (state R, same operation digest): a reservation of another operation, or a committed one, is never touched"""
        if self._astore is None: return
        for i, _ in pairs:
            try:
                k = self._rkey(i); cur = self._astore.get(k)
                if cur is None: continue
                d = json.loads(cur[0])
                if d.get("op") == op and d.get("st") == "R": self._astore.put_if_match(k, json.dumps(dict(d, st="X"), sort_keys=True).encode("ascii"), cur[1])
            except Exception: pass
    def _out_move(self, k, op, frm, to):
        """CAS this operation's own decision frm -> to; False when it is no longer ours or not in `frm` (a competitor took an R decision over)."""
        try:
            cur = self._astore.get(k)
            if cur is None: return False
            d = json.loads(cur[0])
            if d["op"] != op or d["st"] not in frm: return False
            return bool(self._astore.put_if_match(k, self._orec(op, d["cd"], to, d.get("ct")), cur[1]))
        except Exception: return False
    def _group_claim(self, pairs, shared=(), kind="RAW", gate=None, use=None):
        """ONE operation's authorisations: exclusive `pairs` (reserved) + `shared` grants (idempotent by digest). Peek everything, reserve the exclusive ids, peek again under the reservation, then claim. -> (held, op). A refusal BEFORE the first claim lands releases every reservation."""
        ids = [i for i, _ in list(pairs) + list(shared)]; _need(len(set(ids)) == len(ids), "ids", "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD")
        for i, c in list(pairs) + list(shared): self._peek(i, c)
        op = self._opdg(pairs, shared); held = self._reserve(pairs, op, kind, use); landed = 0
        try:
            for i, c in list(pairs) + list(shared): self._peek(i, c)
            if gate is not None: gate()      # R93: the output-key decision is fenced (R -> K) after the reservation and BEFORE the first irreversible claim
            for i, c in list(pairs) + list(shared): self._claim(i, c); landed += 1
        except Refusal:
            if not landed: self._release(held, op)
            raise
        return held, op
    def _once(self, a, content, run):
        self._claim(a.approval_id, content)
        got = self.audit.get(a.approval_id)
        if got is not None: return got[1]                                                                             # idempotent retry: the first result, no second effect
        res = run(); self.audit[a.approval_id] = (content, res); return res
    # ---- effects ----
    def record_raw(self, ref, version, inst, tf, bar, original_t, wall, *, approvals=()):
        """raw admission of one bar; needs NO calculate/persist approval"""
        p = self._common(ref, version, inst, tf, original_t, wall); _need(type(bar) is str and bar, "bar", "SIM_RECORDING_ARGUMENTS_MALFORMED"); a = None
        if p.mode == "ON_DEMAND" or original_t not in p.times:
            a = self._approval(approvals, "ON_DEMAND", p, inst, tf, original_t); _need(a is not None, str(original_t), "SIM_RECORDING_ON_DEMAND_APPROVAL_REQUIRED" if p.mode == "ON_DEMAND" else "SIM_RECORDING_NOT_A_SCHEDULED_TIME")
        ov = None
        if original_t in p.paused: ov = self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t); _need(ov is not None, str(original_t), "SIM_RECORDING_PAUSED_HELD")
        content = ("RAW", ref, version, inst, tf, bar, original_t, wall)
        pairs = ([(a.approval_id, content)] if a is not None else []) + ([(ov.approval_id, ("PAUSE_OVERRIDE", ref, version, inst, tf, original_t, "RAW", bar))] if ov is not None else [])
        held, op = self._group_claim(pairs)      # R92: reserved as ONE group first, then claimed
        if a is None:
            r = self._admit(inst, tf, bar, wall); self._finish(held, op); return r                                  # a scheduled bar: the Core's own idempotency governs repeats (a pause override, if any, is claimed once first)
        r = self._once(a, content, lambda: self._admit(inst, tf, bar, wall)); self._finish(held, op); return r
    def backfill(self, ref, version, inst, tf, bar, original_t, wall, approval):
        """audited backfill: a typed BACKFILL approval; availability is the WALL time of the write (no backdating); rights at BOTH times"""
        p = self._common(ref, version, inst, tf, original_t, wall); a = self._approval((approval,), "BACKFILL", p, inst, tf, original_t, bar); _need(a is not None, "backfill", "SIM_BACKFILL_NOT_AUTHORIZED")
        return self._once(a, ("BACKFILL", ref, version, inst, tf, bar, original_t, wall), lambda: self._admit(inst, tf, bar, wall))
    def calculate(self, ref, version, inst, tf, formula, original_t, wall, fn, *, approvals=(), formula_version="", source_view=""):
        """on-demand derived value: needs CALCULATE bound to this time/period, formula version and source view; PERSISTS NOTHING"""
        p = self._common(ref, version, inst, tf, original_t, wall); ca = self._approval(approvals, "CALCULATE", p, inst, tf, original_t, formula, derived=True, formula_version=formula_version, source_view=source_view); _need(ca is not None, formula, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        self._peek(ca.approval_id, ("CALCULATE", ca.policy_ref, ca.version, tuple(ca.scope), ca.subject, ca.original_time, ca.period, ca.formula_version, ca.source_view))      # R92 D ASSUMPTION (not adopted policy): a CALCULATE approval is a GRANT; a standalone calculate persists nothing and consumes nothing, but an id already claimed for ANOTHER use is refused before the function runs
        return fn()
    def save_derived(self, ref, version, inst, tf, formula, original_t, wall, value, *, approvals=(), formula_version="", source_view=""):
        """automatic saving of a derived formula: BOTH approvals (calculate AND persist), each bound to the exact time or period, formula version and source view; a PAUSED time additionally needs a PAUSE_OVERRIDE; IMMUTABLE per (instrument, timeframe, formula, original time): an identical retry returns the ORIGINAL result, a different value (or approval content) at the same key is refused with the original untouched (`SIM_RECORDING_DERIVED_CONFLICT_HELD`)"""
        p = self._common(ref, version, inst, tf, original_t, wall); kw = dict(derived=True, formula_version=formula_version, source_view=source_view)
        value = self._value(value)
        ca = self._approval(approvals, "CALCULATE", p, inst, tf, original_t, formula, **kw); _need(ca is not None, formula, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        pa = self._approval(approvals, "PERSIST_DERIVED", p, inst, tf, original_t, formula, **kw); _need(pa is not None, formula, "SIM_RECORDING_PERSIST_NOT_APPROVED")
        ov = None
        if original_t in p.paused: ov = self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t); _need(ov is not None, str(original_t), "SIM_RECORDING_PAUSED_HELD")
        key = (inst, tf, formula, original_t); content = ("DERIVED", ref, version, inst, tf, formula, formula_version, source_view, original_t, wall, struct.pack(">d", float(value)).hex())
        self._peek(pa.approval_id, content)                                                                           # an id already used for OTHER content is REUSED (before any conflict question)
        ovp = [(ov.approval_id, ("PAUSE_OVERRIDE", ref, version, inst, tf, original_t, "DERIVED", formula))] if ov is not None else []
        _need(len({pa.approval_id, ca.approval_id} | {i for i, _ in ovp}) == 2 + len(ovp), "ids", "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD")
        for i, c in ovp: self._peek(i, c)
        old = self._get_derived(key)
        grant = ("CALCULATE", ca.policy_ref, ca.version, tuple(ca.scope), ca.subject, ca.original_time, ca.period, ca.formula_version, ca.source_view)      # the CALCULATE id is bound to its GRANT (a period grant legitimately serves many times)
        excl = [(pa.approval_id, content)] + ovp; shared = [(ca.approval_id, grant)]
        opd = self._opdg(excl, shared); self._historical_gate(key, content, excl, shared, opd)      # R99 item 15: a NEW effect never attaches to an UNVERIFIED marker-less (historical) decision
        if old is not None:
            if old[2] != content: self._release_own(excl, opd); raise Refusal(formula, code="SIM_RECORDING_DERIVED_CONFLICT_HELD")      # a different value at the key: the original stands (a crashed earlier attempt's own reservations are released by its owner)
            held, op = self._group_claim(excl, shared, "DERIVED", lambda: self._historical_gate(key, content, excl, shared, opd), self._okey(key).rsplit("/", 1)[1]); self._finish(held, op)      # R100: the retry path re-judges the decision UNDER its reservation too
            if self._astore is not None:
                self._out_move(self._okey(key), opd, ("R", "K"), "C")      # R93: a retry that finds the value durable settles its own decision
                try: gone = self._astore.get(self._okey(key)) is None
                except Exception as e: raise Refusal(str(key), code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
                if gone:
                    if self.strict_loss: self._strict_restore(key, content, opd, old)      # R102: STRICT: the witness is verified AGAIN at the insertion, the conditional result and the readback are verified, and no other format is ever written
                    else: self._astore.put_if_absent(self._okey(key), self._orec(opd, self._adigest(content), "C", content))      # LEGACY (R94, unchanged): the durable output equals the exact content but its decision record is ABSENT: the exact retry re-establishes it as settled (disclosed residual)
            return (old[0], old[1])          # an exact retry also REPAIRS a missing claim; a different use of either id is REUSED
        for i, c in excl + shared: self._peek(i, c)      # contradictions determinable now are held BEFORE anything is written (no decision, no reservation)
        cd = self._adigest(content); box = []
        def gate():
            self._historical_gate(key, content, excl, shared, opd)      # R100: the decision is re-judged UNDER the reservation, before the first claim (a loss, revocation or substitution between the first gate and here is held)
            o2 = self._read_derived(key)      # recheck under the reservation: a value that became durable meanwhile holds before the first claim
            if o2 is not None and o2[2] != content: raise Refusal(str(key), code="SIM_RECORDING_DERIVED_CONFLICT_HELD")
            k = self._out_begin(key, cd, opd, content); box.append(k)      # R93 P4: the OUTPUT KEY is decided (one recoverable record) after our ids are reserved and BEFORE the first irreversible claim
            if k is not None and not self._out_move(k, opd, ("R", "K", "C"), "K"): raise Refusal(str(key), code="SIM_RECORDING_APPROVAL_CONTENDED_HELD")      # a competitor took the decision over: we stop before any claim
        try: held, op = self._group_claim(excl, shared, "DERIVED", gate, self._okey(key).rsplit("/", 1)[1])      # R92: ONE group reservation (persist id + override exclusive, the calculate grant shared); a loser leaves nothing behind
        except Refusal as e:
            ok = box[0] if box else None
            if ok is not None: self._out_move(ok, opd, ("R",), "X")      # only while nothing irreversible began; once claims landed the decision stays K for the owner's exact retry
            if e.code == "SIM_RECORDING_DERIVED_CONFLICT_HELD": self._release_own(excl, opd)
            raise
        ok = box[0] if box else None
        def run():
            res = self._persist(key, value, wall, content)                                   # DURABLE FIRST; the local cache is published only after durable success, always with the DURABLE winner's result
            self.derived[key] = res; self._contents[key] = content; return res
        r = self._once(pa, content, run); self._finish(held, op)
        if ok is not None: self._out_move(ok, opd, ("R", "K"), "C")
        return r
    strict_loss = False      # R101 item 29: opt-in. False = the R100 behaviour (a lost decision is re-created by an exact retry, a DISCLOSED legacy-unqualified residual); True = a lost decision is re-created ONLY from an independently pinned witness entry
    def _strict_restore(self, key, content, opd, old):
        """R102 (S2 strict recovery): the ONLY way a strict recorder re-creates a lost decision. (1) the independent witness is verified AGAIN at the real INSERTION (the condition layer runs inside the store call, whatever wrapper precedes it: a source revoked just before the put is a typed hold with nothing written); (2) the bytes are the EXACT witnessed legacy bytes (reconstructed and compared with the pinned digest), never the current format; (3) the conditional result must be True (an existing identical record is an idempotent success, anything else is a hold) and the READBACK must equal the intended bytes; a store that did not apply the insertion condition, returned a foreign result, or holds other bytes is a typed hold - never a success; (4) no deletion is attempted anywhere (a foreign write stays for the owner). Zero silent format upgrade."""
        from . import sim_prerequisites as PQ
        okey = self._okey(key); raw = self._loss_gate(key, content, opd, self._read_derived(key))
        if not PQ.install(self._astore): raise Refusal(str(key), code="SIM_RECORDING_STRICT_RESTORE_STORE_CANNOT_CONDITION_HELD")
        def cond(k): self._loss_gate(key, content, opd, self._read_derived(key))
        with PQ.conditioned(self._astore, cond) as arm:
            try: created = self._astore.put_if_absent(okey, raw)
            except Refusal: raise
            except Exception as e: raise Refusal(str(key), code="SIM_RECORDING_STRICT_RESTORE_PUT_FAILED_HELD") from e
        got = self._astore.get(okey); gb = None if got is None else (got[0] if isinstance(got[0], bytes) else str(got[0]).encode("ascii"))
        if not arm["ran"]: raise Refusal(str(key), code="SIM_RECORDING_STRICT_RESTORE_CONDITION_NOT_APPLIED_HELD")
        if created is not True and gb != raw: raise Refusal(str(key), code="SIM_RECORDING_STRICT_RESTORE_PUT_NOT_APPLIED_HELD")
        if gb != raw: raise Refusal(str(key), code="SIM_RECORDING_STRICT_RESTORE_READBACK_DIFFERS_HELD")
    def _loss_gate(self, key, content, opd, out):
        """R101 item 29: -> the exact LEGACY decision bytes to restore, or a typed hold. The witness (supplied from OUTSIDE the image) pins sha256 of the ORIGINAL R94 decision bytes {op, cd, st, ct}; the bytes are RECONSTRUCTED here from the recomputed request (operation digest of THIS call's approval ids, digest and exact content of the surviving durable output) in each legal state and compared with that pin. A different operation (other ids), a changed or re-typed content, a missing entry, an R93 entry (no original content) or an unverifiable witness is a hold with ZERO durable change; nothing is upgraded to the current format and nothing sealed is rewritten."""
        def held(c, why=""): raise Refusal(str(key) + why, code=c)
        w, src = self.historical, self.witness_source
        if type(w) is not HistoricalWitness: held("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD:DECISION_LOST_NEEDS_AN_INDEPENDENT_WITNESS")
        pb = w.problems()
        if pb: held("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD:DECISION_HISTORICAL_WITNESS_MALFORMED_" + pb)
        if type(src) is not WitnessSource: held("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD:DECISION_HISTORICAL_SOURCE_UNBOUND")
        bad = src.verify(w)
        if bad: held("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD:DECISION_HISTORICAL_WITNESS_" + bad)
        e = dict(w.entries).get(self._okey(key))
        if e is None or e[0] not in ("R94", "CUR"): held("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD:DECISION_LOST_NOT_WITNESSED_WITH_ORIGINAL_CONTENT")
        cd = self._adigest(content)
        if self._adigest(out[2]) != cd or self._strict(list(content)) != self._strict(json.loads(json.dumps(out[2], default=repr))): held("SIM_RECORDING_HISTORICAL_DECISION_NEW_OPERATION_HELD", ":content")
        for st in ("R", "K", "C", "X"):
            raw = json.dumps({"op": opd, "cd": cd, "st": st, "ct": list(content)}, sort_keys=True).encode("ascii") if e[0] == "R94" else self._orec(opd, cd, st, content)      # R104: a CUR entry is rebuilt in the CURRENT format
            if hashlib.sha256(raw).hexdigest() == e[1]: return raw
        held("SIM_RECORDING_HISTORICAL_DECISION_NEW_OPERATION_HELD", ":operation")
    def _witnessed_total_loss(self, key):
        """R104: True only when a VERIFIED, currently pinned independent witness has an entry for this decision key (the caller already saw the decision AND the output absent)"""
        w, src = self.historical, self.witness_source
        try: return type(w) is HistoricalWitness and not w.problems() and type(src) is WitnessSource and not src.verify(w) and self._okey(key) in dict(w.entries)
        except Exception: return False
    def _historical_gate(self, key, content, excl, shared, opd):
        """R99 item 15 + R100 item 10 (SIM): a NEW effect never attaches to a decision that is not independently what it claims to be. R99 returned early for a missing, unreadable, non-object or `fmt`-carrying decision; R100 (reproduced on R99: tools/evidence/r100_repro_before.txt, 10a) found four malformed formats returning success with read_decision INCONSISTENT, a changed operation adding 3 audit keys over them, and a missing decision admitting a changed operation with 4 new keys.
        Before ANY reservation, claim or decision write (and AGAIN under the group reservation, before the first claim): (1) a MISSING decision keeps the R94 repair (disclosed residual); a missing decision with no durable output is a genuinely new key; (2) UNREADABLE, non-object, wrong-typed or wrong-state decision: SIM_RECORDING_DECISION_MALFORMED_HELD; (3) a `fmt` decision must be exactly the current format with an original-content list and a digest equal to the durable output's; (4) a MARKER-LESS decision must be VERIFIED by the independent witness at THIS use and accepts only its own operation and content. Unverified or different-operation: held, zero writes. No retention, deletion, rewrite or provenance is invented."""
        if self._astore is None: return
        cd = self._adigest(content)
        def held(code, why=""): raise Refusal(str(key) + why, code=code)
        try: cur = self._astore.get(self._okey(key)); out = self._read_derived(key)
        except Refusal: raise
        except Exception as e: raise Refusal(str(key), code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
        if cur is None and out is not None and self.strict_loss:      # R101 item 29 (opt-in STRICT recovery): a decision LOST while its output survives is repaired ONLY as the exact operation an independent witness pinned before the loss
            self._loss_raw[key] = self._loss_gate(key, content, opd, out); return
        if cur is None and out is None and self.strict_loss and self._witnessed_total_loss(key): held("SIM_RECORDING_STRICT_TOTAL_LOSS_OF_A_WITNESSED_DECISION_HELD", ":not a first use")      # R104: the independent pre-damage witness names this decision, so its absence WITH the output is a loss, never a first use
        if cur is None: return      # R100: a MISSING decision keeps the R94 repair (an exact retry re-creates it: R86 test_4 and R89 test_3 require it). A different operation with fresh ids over the same durable value is NOT distinguishable from a lost-everything exact retry: a DISCLOSED RESIDUAL (R100 closeout section 4), pinned by test_r100_decision_gate.test_3
        try: d = json.loads(cur[0].decode("ascii") if isinstance(cur[0], bytes) else cur[0])
        except Exception:
            if out is None: return      # no durable output: the existing decision path holds typed (SIM_RECORDING_STORE_WRITE_FAILED_HELD) before anything irreversible (R93 Malformed.test_1, unchanged)
            held("SIM_RECORDING_DECISION_MALFORMED_HELD", ":unreadable")
        if type(d) is not dict or type(d.get("op")) is not str or type(d.get("cd")) is not str or d.get("st") not in ("R", "K", "C", "X"):
            if out is None: return
            held("SIM_RECORDING_DECISION_MALFORMED_HELD", ":shape")
        if "fmt" in d:
            if type(d["fmt"]) is not int or d["fmt"] != self.FMT or type(d.get("ct")) is not list: held("SIM_RECORDING_DECISION_MALFORMED_HELD", ":fmt")
            if out is not None and d["cd"] != self._adigest(out[2]) and d["st"] in ("K", "C"): held("SIM_RECORDING_DECISION_MALFORMED_HELD", ":digest")
            return
        verdict, detail = self.read_decision(key[0], key[1], key[2], key[3])
        if not (verdict == "VERIFIED" or (verdict == "INCOMPLETE" and detail == "NO_CLAIM_IDS_TO_RECONSTRUCT_THE_OPERATION")): held("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD:" + str(detail))
        if d.get("cd") != cd or d.get("op") != opd: held("SIM_RECORDING_HISTORICAL_DECISION_NEW_OPERATION_HELD")
    def _derived_ops(self, ref, version, inst, tf, formula, original_t, wall, value, approvals, formula_version, source_view):
        """R94: the exact (content, exclusive, shared, operation digest) that save_derived would use for these arguments; NO write"""
        p = self._common(ref, version, inst, tf, original_t, wall); kw = dict(derived=True, formula_version=formula_version, source_view=source_view); value = self._value(value)
        ca = self._approval(approvals, "CALCULATE", p, inst, tf, original_t, formula, **kw); _need(ca is not None, formula, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        pa = self._approval(approvals, "PERSIST_DERIVED", p, inst, tf, original_t, formula, **kw); _need(pa is not None, formula, "SIM_RECORDING_PERSIST_NOT_APPROVED")
        ov = None
        if original_t in p.paused: ov = self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t); _need(ov is not None, str(original_t), "SIM_RECORDING_PAUSED_HELD")
        content = ("DERIVED", ref, version, inst, tf, formula, formula_version, source_view, original_t, wall, struct.pack(">d", float(value)).hex())
        ovp = [(ov.approval_id, ("PAUSE_OVERRIDE", ref, version, inst, tf, original_t, "DERIVED", formula))] if ov is not None else []
        grant = ("CALCULATE", ca.policy_ref, ca.version, tuple(ca.scope), ca.subject, ca.original_time, ca.period, ca.formula_version, ca.source_view)
        excl = [(pa.approval_id, content)] + ovp; shared = [(ca.approval_id, grant)]
        return content, excl, shared, self._opdg(excl, shared)
    def recover_derived(self, inst, tf, formula, original_t, *, approvals, fresh):
        """R94 (Manager SIM decision): roll a STRANDED decision (state K: claims begun, owner gone) forward ONLY as exactly the ORIGINAL immutable operation: the saved content (including the value) comes from the decision record, the supplied approvals must reproduce the recorded operation digest and are re-validated now, and `fresh()` (the caller's rights/authority check) must pass NOW. No lease, no timeout takeover, no new principal, no guessed value, no blanket release. Anything else is an explicit RETRYABLE hold (SIM_RECORDING_RECOVERY_HELD_RETRYABLE:<reason>). Idempotent: any number of recovery workers converge on the same durable record."""
        def held(why): raise Refusal(why, code="SIM_RECORDING_RECOVERY_HELD_RETRYABLE:" + why)
        if self._astore is None or self._store is None: held("NO_DURABLE_STORE")
        key = (inst, tf, formula, original_t); k = self._okey(key)
        try: cur = self._astore.get(k)
        except Exception: held("DECISION_UNREADABLE")
        if cur is None: held("NO_DECISION")
        try: d = json.loads(cur[0]); ct = tuple(d["ct"]); st = d["st"]; op = d["op"]
        except (ValueError, KeyError, TypeError): held("DECISION_MALFORMED")
        if "fmt" in d and (type(d["fmt"]) is not int or d["fmt"] != self.FMT): held("DECISION_MALFORMED")      # R100: a present-but-wrong format marker is malformed, never read as current
        if st not in ("K", "C"): held("NOT_STRANDED_STATE_" + str(st))
        try:
            if not (len(ct) == 11 and ct[0] == "DERIVED" and ct[3:6] == (inst, tf, formula) and ct[8] == original_t and self._adigest(ct) == d["cd"]): held("RECORDED_CONTENT_DOES_NOT_MATCH")
            value = struct.unpack(">d", bytes.fromhex(ct[10]))[0]
        except (ValueError, struct.error, TypeError, IndexError): held("RECORDED_CONTENT_MALFORMED")
        if st == "C":      # a SETTLED decision is history: the durable record answers, zero writes, no current-authority demand
            old = self._read_derived(key)
            if old is None or old[2] != ct: held("SETTLED_DECISION_WITHOUT_THE_MATCHING_OUTPUT")
            return (old[0], old[1])
        try: fresh()
        except Refusal as e: held("RIGHTS_OR_AUTHORITY_NOT_FRESH:" + str(e.code)[:60])
        try: content, excl, shared, opd = self._derived_ops(ct[1], ct[2], inst, tf, formula, original_t, ct[9], value, approvals, ct[6], ct[7])
        except Refusal as e: held("APPROVALS_NOT_VALID_NOW:" + str(e.code)[:60])
        if opd != op or content != ct: held("NOT_THE_ORIGINAL_OPERATION")
        return self.save_derived(ct[1], ct[2], inst, tf, formula, original_t, ct[9], value, approvals=approvals, formula_version=ct[6], source_view=ct[7])
    @staticmethod
    def _value(value):
        """EXACT numeric domain of a saved derived value: a finite float, or an int exactly representable as one (|x| <= 2**53); a bool, nan, inf, an int outside the exact range (e.g. 10**400) or any other type is a TYPED refusal. Signed zero is kept as given (its bits are part of the content)."""
        if type(value) is float:
            _need(math.isfinite(value), "value", "SIM_RECORDING_VALUE_NOT_FINITE_HELD"); return value
        _need(type(value) is int and abs(value) <= 2 ** 53, "value", "SIM_RECORDING_ARGUMENTS_MALFORMED"); return float(value)
    def _read_derived(self, key):
        """durable read WITHOUT caching: (value, wall, content) or None; an interrupted or malformed read is a typed hold"""
        if self._store is None: return None
        try: raw = self._store.get(_dkey(key))
        except Exception as e: raise Refusal(str(key), code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
        if raw is None: return None
        try:
            d = json.loads(raw[0]); content = tuple(d["content"]); v = struct.unpack(">d", bytes.fromhex(d["bits"]))[0]
            if d["digest"] != self._ddigest(content, d["bits"], d["wall"]) or content[-1] != d["bits"] or content[-2] != d["wall"] or type(d["wall"]) is not int: raise ValueError("record does not bind its own content")      # R86: content, bits and wall are bound BEFORE exposure
            return (v, d["wall"], content)
        except (ValueError, KeyError, TypeError, struct.error) as e: raise Refusal(str(key), code="SIM_RECORDING_DERIVED_RECORD_MALFORMED_HELD") from e
    FMT = 2      # R95: the decision record format that carries the exact original content (`ct`). Records WITHOUT `fmt` are the R93 HISTORICAL format (no original content): verified only by reconstruction and reported with the explicit label below; never migrated.
    @staticmethod
    def _strict(x): return json.dumps(x, sort_keys=True, default=repr)      # exact typed comparison: 10 and 10.0 and True are different here
    historical = None      # R96: an optional HistoricalWitness (supplied from outside the image)
    witness_source = None      # R97: the (SIM, opt-in) pinned source of witnesses; None = UNBOUND = fail closed
    def read_decision(self, inst, tf, formula, original_t, claim_ids=None, historical=None, witness_source=None):
        """PURE READ (no write, no claim, no evaluation) of the output-key decision relation for a durable derived record: -> (verdict, detail). R95: with `claim_ids` (the operation's approval ids, e.g. the plan's audit ids) the operation digest is RECONSTRUCTED independently from the durable claims and reservations (never read back from the decision) and every own reservation must be `kind == DERIVED`, for this very output (`use`) and carry that digest; the decision must be (a) the own operation, or (b) another operation that really completed a DERIVED reservation for this output with the same content digest (a valid shared completion). The stored original content is compared EXACTLY TYPED. A decision without `fmt` is the HISTORICAL R93 format: verified by the same reconstruction and labelled `HISTORICAL_FORMAT_NO_ORIGINAL_CONTENT` (not an error, not migrated). Without `claim_ids` nothing can be reconstructed: the verdict is INCOMPLETE `NO_CLAIM_IDS_TO_RECONSTRUCT_THE_OPERATION`, never VERIFIED. VERIFIED -> ("VERIFIED", "") or ("VERIFIED", "HISTORICAL_FORMAT_NO_ORIGINAL_CONTENT"). R/K with the output durable = INCOMPLETE (recoverable by the exact original operation); everything contradictory = INCONSISTENT."""
        if self._astore is None: return ("NO_STORE", "")
        key = (inst, tf, formula, original_t); k = self._okey(key)
        try: cur = self._astore.get(k); got = self._read_derived(key)
        except Exception as e: return ("INCONSISTENT", "DECISION_OR_RECORD_UNREADABLE_" + type(e).__name__)
        if got is None: return ("INCONSISTENT", "NO_DURABLE_OUTPUT")
        if cur is None: return ("INCONSISTENT", "DECISION_MISSING")
        try: d = json.loads(cur[0].decode("ascii") if isinstance(cur[0], bytes) else cur[0])
        except Exception: return ("INCONSISTENT", "DECISION_UNREADABLE")
        if type(d) is not dict or type(d.get("op")) is not str or type(d.get("cd")) is not str or d.get("st") not in ("R", "K", "C", "X"): return ("INCONSISTENT", "DECISION_MALFORMED")
        if d["cd"] != self._adigest(got[2]): return ("INCONSISTENT", "DECISION_DIGEST_NOT_THE_DURABLE_CONTENT")
        legacy = "fmt" not in d
        if legacy:      # R96: a marker-less decision is AMBIGUOUS (R93 / R94 historical, or a current decision with fmt/ct stripped): it is verified ONLY against an independent witness of the exact bytes
            w = historical if historical is not None else self.historical; raw = cur[0] if isinstance(cur[0], bytes) else cur[0].encode("ascii")
            if type(w) is not HistoricalWitness: return ("INCOMPLETE", "DECISION_HISTORICAL_FORMAT_NEEDS_AN_INDEPENDENT_WITNESS")
            pb = w.problems()
            if pb: return ("INCOMPLETE", "DECISION_HISTORICAL_WITNESS_MALFORMED_" + pb)      # R97: exact shape, frozen, non-empty exact-str source
            src = witness_source if witness_source is not None else self.witness_source
            if type(src) is not WitnessSource: return ("INCOMPLETE", "DECISION_HISTORICAL_SOURCE_UNBOUND")      # R97: no pinned source supplied from outside: nothing real is appointed, so FAIL CLOSED
            bad = src.verify(w)
            if bad: return (("INCONSISTENT" if bad in ("WRONG", "STALE") else "INCOMPLETE"), "DECISION_HISTORICAL_WITNESS_" + bad)      # wrong/stale content conflicts; missing/revoked cannot be verified
            e = dict(w.entries).get(k)      # frozen at entry: the pinned, validated snapshot is what is read
            if e is None or e[0] not in HistoricalWitness.LABELS: return ("INCOMPLETE", "DECISION_HISTORICAL_FORMAT_NOT_WITNESSED")
            if e[1] != hashlib.sha256(raw).hexdigest(): return ("INCONSISTENT", "DECISION_BYTES_NOT_THE_WITNESSED_ONES")
            if (e[0] == "R94") != ("ct" in d): return ("INCONSISTENT", "DECISION_FORMAT_NOT_THE_WITNESSED_ONE")
            if e[0] == "R94" and (type(d["ct"]) is not list or self._strict(d["ct"]) != self._strict(json.loads(json.dumps(got[2], default=repr)))): return ("INCONSISTENT", "DECISION_ORIGINAL_CONTENT_NOT_THE_DURABLE_CONTENT")
        if not legacy:
            if d.get("fmt") != self.FMT or type(d.get("fmt")) is not int or type(d.get("ct")) is not list: return ("INCONSISTENT", "DECISION_FORMAT_OR_ORIGINAL_CONTENT_MALFORMED")
            if self._strict(d["ct"]) != self._strict(json.loads(json.dumps(got[2], default=repr))): return ("INCONSISTENT", "DECISION_ORIGINAL_CONTENT_NOT_THE_DURABLE_CONTENT")
        use = k.rsplit("/", 1)[1]
        if claim_ids is None: return ("INCOMPLETE", "NO_CLAIM_IDS_TO_RECONSTRUCT_THE_OPERATION")
        try:
            excl, shared = [], []
            for aid in claim_ids:
                ac = self._astore.get(self._akey(aid)); rc = self._astore.get(self._rkey(aid))
                if ac is None: return ("INCONSISTENT", "CLAIM_MISSING_FOR_A_RECONSTRUCTED_ID")
                dig = ac[0].decode("ascii") if isinstance(ac[0], bytes) else ac[0]
                if rc is None: shared.append([aid, dig]); continue
                r = json.loads(rc[0])
                if type(r) is not dict or r.get("kind") != "DERIVED" or r.get("use") != use: return ("INCONSISTENT", "OWN_RESERVATION_NOT_A_DERIVED_RESERVATION_FOR_THIS_OUTPUT")
                excl.append([aid, dig, r])
            if not excl: return ("INCONSISTENT", "NO_OWN_EXCLUSIVE_RESERVATION_TO_RECONSTRUCT_FROM")
            own = hashlib.sha256(json.dumps([sorted([a, g] for a, g, _ in excl), sorted(shared)], sort_keys=True).encode("utf-8")).hexdigest()
            if any(r.get("op") != own for _, _, r in excl): return ("INCONSISTENT", "OWN_RESERVATION_OPERATION_NOT_THE_RECONSTRUCTED_ONE")
            if d["op"] != own:      # another grant set decided/completed this output: a VALID shared completion needs a COMPLETED DERIVED reservation of that operation for this output whose claim carries the same content digest
                ok = False
                for rk in self._astore.list_prefix("sim-recording/reserve/"):
                    r = json.loads(self._astore.get(rk)[0]); h = rk.rsplit("/", 1)[1]
                    if type(r) is dict and r.get("op") == d["op"] and r.get("use") == use and r.get("kind") == "DERIVED" and r.get("st") == "C":
                        a = self._astore.get("sim-recording/audit/" + h)
                        if a is not None and (a[0].decode("ascii") if isinstance(a[0], bytes) else a[0]) == d["cd"]: ok = True; break
                if not ok: return ("INCONSISTENT", "DECISION_OPERATION_NOT_THE_OWN_NOR_A_COMPLETED_SHARED_ONE")
            elif d["st"] == "C" and any(r.get("st") != "C" for _, _, r in excl): return ("INCONSISTENT", "DECISION_SETTLED_BUT_OWN_RESERVATION_NOT")
        except Exception as e: return ("INCONSISTENT", "RECONSTRUCTION_UNREADABLE_" + type(e).__name__)
        if d["st"] in ("R", "K"): return ("INCOMPLETE", "DECISION_" + d["st"] + "_OUTPUT_COMPLETE")
        if d["st"] == "X": return ("INCONSISTENT", "DECISION_RELEASED_BUT_OUTPUT_DURABLE")
        return ("VERIFIED", ("HISTORICAL_FORMAT_" + ("R94_WITNESSED" if "ct" in d else "R93_NO_ORIGINAL_CONTENT_WITNESSED")) if legacy else "")
    def read_derived(self, inst, tf, formula, original_t):
        """R87 PURE READ of the durable derived record for (instrument, timeframe, formula, original time): (value, wall, content) or None; no cache write, no approval, no claim, no evaluation"""
        return self._read_derived((inst, tf, formula, original_t))
    def _get_derived(self, key):
        cur = self._read_derived(key)                                                          # R85: the DURABLE record is authoritative when a store exists (a stale local cache never answers over the store)
        if cur is not None: self.derived[key] = (cur[0], cur[1]); self._contents[key] = cur[2]; return cur
        if self._store is None and key in self.derived: return (self.derived[key][0], self.derived[key][1], self._contents[key])
        return None
    @staticmethod
    def _ddigest(content, bits, wall): return hashlib.sha256(json.dumps([list(content), bits, wall], sort_keys=True, default=repr).encode("utf-8")).hexdigest()
    def _persist(self, key, value, wall, content):
        if self._store is None: return (value, wall)
        bits = struct.pack(">d", float(value)).hex(); body = json.dumps({"bits": bits, "wall": wall, "content": list(content), "digest": self._ddigest(content, bits, wall)}, sort_keys=True).encode("utf-8")
        try: won = self._store.put_if_absent(_dkey(key), body)
        except Refusal: raise
        except Exception as e: raise Refusal(str(key), code="SIM_RECORDING_STORE_WRITE_FAILED_HELD") from e      # unknown commit state: nothing is cached; a retry re-reads the durable record first
        if won: return (value, wall)
        cur = self._read_derived(key)                                                          # another writer (or OUR lost acknowledgement) holds the key: recover the EXACT durable winner
        if cur is not None and cur[2] == content and struct.pack(">d", cur[0]) == struct.pack(">d", float(value)) and cur[1] == wall: return (cur[0], cur[1])      # identical content: this IS our write
        raise Refusal(str(key), code="SIM_RECORDING_DERIVED_CONFLICT_HELD")                    # a different winner: held, nothing local is published; the next call returns the winner's value from the store
    @staticmethod
    def route_identity(route, d):
        """the formula identity/version and source view of the ACTUAL strict route + pinned derivation: (formula id, formula version, source view). Never taken from the caller."""
        pd = route.chain.pd; _need(type(pd) is str and pd, "program digest", "SIM_RECORDING_ROUTE_IDENTITY_UNAVAILABLE_HELD")
        return "PROGRAM:" + pd, pd, d.binding_hash
    def save_from_route(self, route, d, ref, version, inst, tf, formula, original_t, wall, *, approvals=(), formula_version=None, source_view=None, inputs_available=None):
        """persist the value the ACTUAL strict chain evaluates for the pinned derivation `d`. The formula identity, formula version and source view are DERIVED from the route (program digest, binding hash); a caller-supplied label that differs (even one that agrees with the approvals) is refused, as are a scope that is not the derivation's instrument/timeframe, an unknown policy, missing rights and missing approvals - ALL BEFORE the calculation (`route.evaluate`) and again before persistence. A value the caller supplies is never taken."""
        fid, fver, sview = self.route_identity(route, d)
        _need(formula == fid, str(formula), "SIM_RECORDING_FORMULA_NOT_THE_ROUTES_HELD"); _need(formula_version in (None, fver), str(formula_version), "SIM_RECORDING_FORMULA_VERSION_NOT_THE_ROUTES_HELD"); _need(source_view in (None, sview), str(source_view), "SIM_RECORDING_SOURCE_VIEW_NOT_THE_ROUTES_HELD")
        _need((inst, tf) == (d.selected.instrument, d.selected.timeframe), inst + tf, "SIM_RECORDING_SCOPE_NOT_THE_DERIVATIONS_HELD")
        true_av = d.selected.available_asof                    # R89: the TRUE availability is read from the PINNED derivation's immutable selected member, never from a caller claim
        _need(_int(true_av) and true_av >= 0, "selected availability", "SIM_RECORDING_ROUTE_IDENTITY_UNAVAILABLE_HELD")
        if inputs_available is not None: _need(_int(inputs_available) and inputs_available >= true_av, "claimed %s < pinned %s" % (inputs_available, true_av), "SIM_RECORDING_AVAILABILITY_CLAIM_CONTRADICTS_THE_PINNED_DERIVATION_HELD")      # a lower or malformed claim is a contradiction held BEFORE any effect; a higher claim (e.g. a later parent) only tightens
        bound = max(true_av, inputs_available or 0)
        _need(original_t >= bound, "%s<%s" % (original_t, bound), "SIM_RECORDING_ORIGINAL_BEFORE_INPUTS_AVAILABLE_HELD"); _need(wall >= bound, "%s<%s" % (wall, bound), "SIM_RECORDING_SAVE_BEFORE_INPUTS_AVAILABLE_HELD")
        p = self._common(ref, version, inst, tf, original_t, wall); kw = dict(derived=True, formula_version=fver, source_view=sview)                   # policy, pair, rights at both times, expiry: BEFORE calculation
        _need(self._approval(approvals, "CALCULATE", p, inst, tf, original_t, fid, **kw) is not None, fid, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        _need(self._approval(approvals, "PERSIST_DERIVED", p, inst, tf, original_t, fid, **kw) is not None, fid, "SIM_RECORDING_PERSIST_NOT_APPROVED")
        if original_t in p.paused: _need(self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t) is not None, str(original_t), "SIM_RECORDING_PAUSED_HELD")
        self._preflight(approvals, p, inst, tf, original_t, fid, fver, sview, ref, version)      # R92 D: contradictions determinable now are held BEFORE the (costly) evaluation
        with route.hold():      # R86 ONE serialization order: evaluation and the durable save run under the SAME coordinator every authority mutation takes. A revocation first -> `evaluate` refuses and nothing is saved; the save first -> the revocation waits and lands after the record (history retained; the record means 'valid at the commit instant', and the next evaluation refuses)
            v, _ = route.evaluate(d)
            route._proof(d, v)      # the full use proof again immediately before the effect, inside the coordinator
            return self.save_derived(ref, version, inst, tf, fid, original_t, wall, v, approvals=approvals, formula_version=fver, source_view=sview)
