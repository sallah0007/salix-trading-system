"""R83 SIM recording-policy REHEARSAL (isolated, NON-AUTHORITATIVE; CAND_*/SIM_* codes are candidate codes). It adopts NO schedule, field, retention, rights, backfill or approval policy: every parameter (policy ref/version/pairs/times/expiry/pause, approval kinds, ids) is SUPPLIED by the caller and exists only to exercise the checks. SOURCE LIMIT: no governing source was opened in R83 (the Composer mutant-83 and Registry citations remain Manager-cited, unread).
ALL checks run BEFORE the first effect (`admit`/derived store). Order: types -> policy known/mode/version -> pair -> contemporaneous rights at the ORIGINAL and the WALL time (exact `True`) -> expiry -> schedule or typed on-demand approval -> pause (an explicit typed override for that exact time; an empty/absent/bool 'authorization' is nothing) -> approval-id uniqueness (same content = idempotent retry returning the first result; different content = refused). Raw admission, approval to CALCULATE and approval to PERSIST a derived formula are three separate things: raw admission needs neither; saving a derived formula needs BOTH; an on-demand calculation persists nothing."""
import dataclasses as dc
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

def _int(x): return type(x) is int
def _need(ok, why, code): 
    if not ok: raise Refusal(why, code=code)

class SimRecorder:
    def __init__(self, admit, policies, rights):
        _need(callable(admit) and callable(rights) and type(policies) is dict, "ports", "SIM_RECORDING_PORTS_INCOMPLETE_HELD")
        self._admit, self._pol, self._rights = admit, dict(policies), rights; self.audit = {}; self.derived = {}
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
    def _approval(self, approvals, kind, p, inst, tf, original_t=None, subject=""):
        for a in approvals if type(approvals) in (list, tuple) else ():
            if type(a) is Approval and a.kind == kind and a.policy_ref == p.ref and a.version == p.version and type(a.approval_id) is str and a.approval_id and (inst, tf) in a.scope \
               and (original_t is None or a.original_time == original_t) and a.subject == subject: return a
        return None
    def _once(self, a, content, run):
        got = self.audit.get(a.approval_id)
        if got is not None:
            _need(got[0] == content, a.approval_id, "SIM_RECORDING_APPROVAL_ID_REUSED"); return got[1]                 # idempotent retry: the first result, no second effect
        res = run(); self.audit[a.approval_id] = (content, res); return res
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
    def calculate(self, ref, version, inst, tf, formula, original_t, wall, fn, *, approvals=()):
        """on-demand derived value: needs CALCULATE; PERSISTS NOTHING"""
        p = self._common(ref, version, inst, tf, original_t, wall); _need(self._approval(approvals, "CALCULATE", p, inst, tf, None, formula) is not None, formula, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        return fn()
    def save_derived(self, ref, version, inst, tf, formula, original_t, wall, value, *, approvals=()):
        """automatic saving of a derived formula: BOTH approvals (calculate AND persist), independent of the raw admission"""
        p = self._common(ref, version, inst, tf, original_t, wall)
        _need(self._approval(approvals, "CALCULATE", p, inst, tf, None, formula) is not None, formula, "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        pa = self._approval(approvals, "PERSIST_DERIVED", p, inst, tf, None, formula); _need(pa is not None, formula, "SIM_RECORDING_PERSIST_NOT_APPROVED")
        def run(): self.derived[(inst, tf, formula, original_t)] = (value, wall); return (value, wall)
        return self._once(pa, ("DERIVED", ref, version, inst, tf, formula, original_t, wall, value), run)
