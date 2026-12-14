"""R83 SIM recording-policy REHEARSAL (isolated, NON-AUTHORITATIVE; CAND_*/SIM_* codes are candidate codes). It adopts NO schedule, field, retention, rights, backfill or approval policy: every parameter (policy ref/version/pairs/times/expiry/pause, approval kinds, ids) is SUPPLIED by the caller and exists only to exercise the checks. SOURCE LIMIT: no governing source was opened in R83 (the Composer mutant-83 and Registry citations remain Manager-cited, unread).
ALL checks run BEFORE the first effect (`admit`/derived store). Order: types -> policy known/mode/version -> pair -> contemporaneous rights at the ORIGINAL and the WALL time (exact `True`) -> expiry -> schedule or typed on-demand approval -> pause (an explicit typed override for that exact time; an empty/absent/bool 'authorization' is nothing) -> approval-id uniqueness (same content = idempotent retry returning the first result; different content = refused). Raw admission, approval to CALCULATE and approval to PERSIST a derived formula are three separate things: raw admission needs neither; saving a derived formula needs BOTH; an on-demand calculation persists nothing."""
import dataclasses as dc, hashlib, json, math, struct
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

class SimRecorder:
    def __init__(self, admit, policies, rights, derived_store=None, audit_store=None):
        _need(callable(admit) and callable(rights) and type(policies) is dict, "ports", "SIM_RECORDING_PORTS_INCOMPLETE_HELD")
        self._admit, self._pol, self._rights = admit, dict(policies), rights; self.audit = {}; self.derived = {}; self._contents = {}; self._records = {}; self._store = derived_store; self._astore = audit_store      # optional durable store (get / put_if_absent): a fresh recorder over it reads the ORIGINAL results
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
    def _audit_check(self, aid, content):
        """R85: the approval-id -> content digest lives in the DURABLE audit store (when supplied): a fresh service refuses an id reused with different content"""
        if self._astore is None: return
        try: got = self._astore.get("sim-recording/audit/" + hashlib.sha256(aid.encode("utf-8")).hexdigest())
        except Exception as e: raise Refusal(aid, code="SIM_RECORDING_STORE_READ_FAILED_HELD") from e
        _need(got is None or got[0].decode("ascii") == self._adigest(content), aid, "SIM_RECORDING_APPROVAL_ID_REUSED")
    def _audit_put(self, aid, content):
        if self._astore is None: return
        try: self._astore.put_if_absent("sim-recording/audit/" + hashlib.sha256(aid.encode("utf-8")).hexdigest(), self._adigest(content).encode("ascii"))
        except Exception as e: raise Refusal(aid, code="SIM_RECORDING_STORE_WRITE_FAILED_HELD") from e
    def _once(self, a, content, run):
        self._audit_check(a.approval_id, content)
        got = self.audit.get(a.approval_id)
        if got is not None:
            _need(got[0] == content, a.approval_id, "SIM_RECORDING_APPROVAL_ID_REUSED"); return got[1]                 # idempotent retry: the first result, no second effect
        res = run(); self._audit_put(a.approval_id, content); self.audit[a.approval_id] = (content, res); return res
    # ---- effects ----
    def record_raw(self, ref, version, inst, tf, bar, original_t, wall, *, approvals=()):
        """raw admission of one bar; needs NO calculate/persist approval"""
        p = self._common(ref, version, inst, tf, original_t, wall); _need(type(bar) is str and bar, "bar", "SIM_RECORDING_ARGUMENTS_MALFORMED"); a = None
        if p.mode == "ON_DEMAND" or original_t not in p.times:
            a = self._approval(approvals, "ON_DEMAND", p, inst, tf, original_t); _need(a is not None, str(original_t), "SIM_RECORDING_ON_DEMAND_APPROVAL_REQUIRED" if p.mode == "ON_DEMAND" else "SIM_RECORDING_NOT_A_SCHEDULED_TIME")
        if original_t in p.paused:
            ov = self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t); _need(ov is not None, str(original_t), "SIM_RECORDING_PAUSED_HELD"); a = a or ov
        content = ("RAW", ref, version, inst, tf, bar, original_t, wall)
        if a is None: return self._admit(inst, tf, bar, wall)                                                          # a scheduled, unpaused bar: the Core's own idempotency governs repeats
        return self._once(a, content, lambda: self._admit(inst, tf, bar, wall))
    def backfill(self, ref, version, inst, tf, bar, original_t, wall, approval):
        """audited backfill: a typed BACKFILL approval; availability is the WALL time of the write (no backdating); rights at BOTH times"""
        p = self._common(ref, version, inst, tf, original_t, wall); a = self._approval((approval,), "BACKFILL", p, inst, tf, original_t, bar); _need(a is not None, "backfill", "SIM_BACKFILL_NOT_AUTHORIZED")
        return self._once(a, ("BACKFILL", ref, version, inst, tf, bar, original_t, wall), lambda: self._admit(inst, tf, bar, wall))
    def calculate(self, ref, version, inst, tf, formula, original_t, wall, fn, *, approvals=(), formula_version="", source_view=""):
        """on-demand derived value: needs CALCULATE bound to this time/period, formula version and source view; PERSISTS NOTHING"""
        p = self._common(ref, version, inst, tf, original_t, wall); _need(self._approval(approvals, "CALCULATE", p, inst, tf, original_t, formula, derived=True, formula_version=formula_version, source_view=source_view) is not None, formula, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        return fn()
    def save_derived(self, ref, version, inst, tf, formula, original_t, wall, value, *, approvals=(), formula_version="", source_view=""):
        """automatic saving of a derived formula: BOTH approvals (calculate AND persist), each bound to the exact time or period, formula version and source view; a PAUSED time additionally needs a PAUSE_OVERRIDE; IMMUTABLE per (instrument, timeframe, formula, original time): an identical retry returns the ORIGINAL result, a different value (or approval content) at the same key is refused with the original untouched (`SIM_RECORDING_DERIVED_CONFLICT_HELD`)"""
        p = self._common(ref, version, inst, tf, original_t, wall); kw = dict(derived=True, formula_version=formula_version, source_view=source_view)
        value = self._value(value)
        _need(self._approval(approvals, "CALCULATE", p, inst, tf, original_t, formula, **kw) is not None, formula, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        pa = self._approval(approvals, "PERSIST_DERIVED", p, inst, tf, original_t, formula, **kw); _need(pa is not None, formula, "SIM_RECORDING_PERSIST_NOT_APPROVED")
        if original_t in p.paused: _need(self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t) is not None, str(original_t), "SIM_RECORDING_PAUSED_HELD")
        key = (inst, tf, formula, original_t); content = ("DERIVED", ref, version, inst, tf, formula, formula_version, source_view, original_t, wall, struct.pack(">d", float(value)).hex())
        seen = self.audit.get(pa.approval_id); _need(seen is None or seen[0] == content, pa.approval_id, "SIM_RECORDING_APPROVAL_ID_REUSED"); self._audit_check(pa.approval_id, content)
        old = self._get_derived(key)
        if old is not None:
            _need(old[2] == content, formula, "SIM_RECORDING_DERIVED_CONFLICT_HELD"); return (old[0], old[1])                  # the original result is returned, nothing is written
        def run():
            res = self._persist(key, value, wall, content)                                   # R85: DURABLE FIRST; the local cache and the audit entry are published only after durable success, and always with the DURABLE winner's result
            self.derived[key] = res; self._contents[key] = content; return res
        return self._once(pa, content, run)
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
        try: d = json.loads(raw[0]); v = struct.unpack(">d", bytes.fromhex(d["bits"]))[0]; return (v, d["wall"], tuple(d["content"]))
        except (ValueError, KeyError, TypeError, struct.error) as e: raise Refusal(str(key), code="SIM_RECORDING_DERIVED_RECORD_MALFORMED_HELD") from e
    def _get_derived(self, key):
        cur = self._read_derived(key)                                                          # R85: the DURABLE record is authoritative when a store exists (a stale local cache never answers over the store)
        if cur is not None: self.derived[key] = (cur[0], cur[1]); self._contents[key] = cur[2]; return cur
        if self._store is None and key in self.derived: return (self.derived[key][0], self.derived[key][1], self._contents[key])
        return None
    def _persist(self, key, value, wall, content):
        if self._store is None: return (value, wall)
        body = json.dumps({"bits": struct.pack(">d", float(value)).hex(), "wall": wall, "content": list(content)}, sort_keys=True).encode("utf-8")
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
    def save_from_route(self, route, d, ref, version, inst, tf, formula, original_t, wall, *, approvals=(), formula_version=None, source_view=None):
        """persist the value the ACTUAL strict chain evaluates for the pinned derivation `d`. The formula identity, formula version and source view are DERIVED from the route (program digest, binding hash); a caller-supplied label that differs (even one that agrees with the approvals) is refused, as are a scope that is not the derivation's instrument/timeframe, an unknown policy, missing rights and missing approvals - ALL BEFORE the calculation (`route.evaluate`) and again before persistence. A value the caller supplies is never taken."""
        fid, fver, sview = self.route_identity(route, d)
        _need(formula == fid, str(formula), "SIM_RECORDING_FORMULA_NOT_THE_ROUTES_HELD"); _need(formula_version in (None, fver), str(formula_version), "SIM_RECORDING_FORMULA_VERSION_NOT_THE_ROUTES_HELD"); _need(source_view in (None, sview), str(source_view), "SIM_RECORDING_SOURCE_VIEW_NOT_THE_ROUTES_HELD")
        _need((inst, tf) == (d.selected.instrument, d.selected.timeframe), inst + tf, "SIM_RECORDING_SCOPE_NOT_THE_DERIVATIONS_HELD")
        p = self._common(ref, version, inst, tf, original_t, wall); kw = dict(derived=True, formula_version=fver, source_view=sview)                   # policy, pair, rights at both times, expiry: BEFORE calculation
        _need(self._approval(approvals, "CALCULATE", p, inst, tf, original_t, fid, **kw) is not None, fid, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        _need(self._approval(approvals, "PERSIST_DERIVED", p, inst, tf, original_t, fid, **kw) is not None, fid, "SIM_RECORDING_PERSIST_NOT_APPROVED")
        if original_t in p.paused: _need(self._approval(approvals, "PAUSE_OVERRIDE", p, inst, tf, original_t) is not None, str(original_t), "SIM_RECORDING_PAUSED_HELD")
        v, _ = route.evaluate(d)
        return self.save_derived(ref, version, inst, tf, fid, original_t, wall, v, approvals=approvals, formula_version=fver, source_view=sview)
