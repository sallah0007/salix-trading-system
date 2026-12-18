"""R109 items 15/16/23 (SIM; CODER_AUTHORED; SYNTHETIC; `qualified` False; imports nothing from fw/ml/gateway/tests; NOT a frozen-contract change: the six native intervals are a SEPARATE versioned simulation, Manager ruling; the existing three exports are untouched).
(1) `snapshot_gate`: one 15-minute cycle over the SIX native streams M15 H1 H4 D1 W1 MN1 as ONE versioned snapshot. A stream that is not due keeps its last verified close with the SAME id; a due stream that is missing, late (available not strictly before the cutoff) or held holds the whole package; an unknown interval (H12, M30, ...) is rejected; nothing is aggregated, defaulted or inferred.
(2) `RecallRegister`: an append-only view of recall events (requester, reason, authority, decision and effective instants, first excluded cutoff, before/after versions, scope, variable, parent ids). The six-month window is Jan 1 through Jun 30 inclusive, Jul 1 the first excluded day, by a SUPPLIED broker-calendar port (no calendar is invented). `account` separates ended / not due / expected-but-no-evidence / dispatched-unacknowledged / receipt-only / used / unexpected post-stop delivery / late acknowledgement of a prior dispatch. Unknown history stays unresolved, old events are never altered, nothing is zero-filled, re-enable is a NEW identity.
NOT built (OPEN): real broker session/DST/holiday calendars, the Streamlit-facing settings, retention decision table, a durable store for the register."""
import copy, datetime
from ..errors import Refusal
NATIVE = ("M15", "H1", "H4", "D1", "W1", "MN1")
def _hold(code, why=""): raise Refusal(str(why), code="SIM_NATIVE_" + code)
def snapshot_gate(cutoff, streams, *, version="NATIVE6_V1"):
    """streams: {interval: {"close_id": str, "available": int, "due": bool, "state": "VERIFIED"|"HELD"|"MISSING", "prior": {"close_id", "available", "stream" (== the interval), "state": "VERIFIED"} or None}}   (R110: the prior is typed and same-stream) -> {"version", "cutoff", "closes": {interval: close_id}, "carried": (intervals kept from the prior verified close)}"""
    if type(cutoff) is not int or isinstance(cutoff, bool) or type(version) is not str or not version: _hold("SNAPSHOT_INPUT_MALFORMED_HELD", "cutoff")
    if type(streams) is not dict or set(streams) - set(NATIVE): _hold("INTERVAL_UNKNOWN_REJECTED", ",".join(sorted(map(str, set(streams) - set(NATIVE)))))
    if set(NATIVE) - set(streams): _hold("INTERVAL_MISSING_HELD", ",".join(sorted(set(NATIVE) - set(streams))))
    closes, carried = {}, []
    for n in NATIVE:
        s = streams[n]
        if type(s) is not dict or type(s.get("due")) is not bool: _hold("STREAM_MALFORMED_HELD", n)
        if s["due"]:
            if s.get("state") != "VERIFIED" or type(s.get("close_id")) is not str or not s["close_id"].strip() or s["close_id"] != s["close_id"].strip(): _hold("DUE_STREAM_MISSING_OR_HELD", n)      # R113 (2): a blank or whitespace-padded close id is never a close, on all six intervals
            a = s.get("available")
            if type(a) is not int or isinstance(a, bool) or not a < cutoff: _hold("DUE_STREAM_NOT_AVAILABLE_BEFORE_THE_CUTOFF_HELD", n)      # strict available < cutoff; no future
            closes[n] = s["close_id"]
        else:
            p = s.get("prior")
            if p is None: _hold("NOT_DUE_STREAM_HAS_NO_VERIFIED_PRIOR_CLOSE_HELD", n)
            if type(p) is not dict or set(p) != {"close_id", "available", "stream", "state"}: _hold("NOT_DUE_STREAM_HAS_NO_TYPED_PRIOR_HELD", n)      # R110: a typed prior only (a tuple, an empty tuple or None is a typed hold, never an IndexError or a guess)
            if p["stream"] != n: _hold("PRIOR_IS_FROM_A_FOREIGN_STREAM_HELD", n + ":" + str(p["stream"]))      # R110: a prior closed on ANOTHER stream (an H1 close kept under D1) is refused
            if p["state"] != "VERIFIED" or type(p["close_id"]) is not str or not p["close_id"].strip() or p["close_id"] != p["close_id"].strip() or type(p["available"]) is not int or isinstance(p["available"], bool) or not p["available"] < cutoff: _hold("NOT_DUE_STREAM_HAS_NO_VERIFIED_PRIOR_CLOSE_HELD", n)      # kept ONLY from a verified earlier close with the same id; never zero-filled or fabricated; a blank id is refused
            closes[n] = p["close_id"]; carried.append(n)
    return {"version": version, "cutoff": cutoff, "closes": closes, "carried": tuple(carried)}
class RecallRegister:
    FIELDS = ("requester", "reason", "authority", "decided_at", "effective_at", "first_excluded_cutoff", "before_version", "after_version", "side", "variable", "parent_ids")
    def __init__(self, day_of):
        if not callable(day_of): _hold("BROKER_CALENDAR_PORT_REQUIRED_HELD")
        self._day = day_of; self._ev = []
    def append(self, rid, *, legacy=False, supersedes=None, instrument=None, timeframe=None, **f):
        if type(rid) is not str or not rid or any(e["id"] == rid for e in self._ev): _hold("RECALL_IDENTITY_HELD", rid)
        if set(f) != set(self.FIELDS): _hold("RECALL_FIELDS_HELD", rid)
        if f["side"] not in ("FW", "ML") or type(f["variable"]) is not str or not f["variable"] or type(f["parent_ids"]) not in (list, tuple): _hold("RECALL_SCOPE_MALFORMED_HELD", rid)
        if any(v is not None and (type(v) is not str or not v.strip()) for v in (instrument, timeframe)) or (instrument is None) != (timeframe is None): _hold("RECALL_SCOPE_MALFORMED_HELD", rid)      # R113 (4): the exact instrument AND timeframe travel together, or neither (an unscoped legacy record stays visible as such)
        for k in ("decided_at", "effective_at", "first_excluded_cutoff"):
            if type(f[k]) is not int or isinstance(f[k], bool): _hold("RECALL_INSTANT_MALFORMED_HELD", rid)
        r = f["reason"]; reason_ok = type(r) is str and r.strip() != ""
        if not reason_ok and not legacy: _hold("RECALL_REASON_MISSING_HELD", rid)      # a NEW discretionary change needs a reason; an OLD record without one stays visible as UNRESOLVED, never edited
        who_ok = all(type(f[k]) is str and f[k].strip() != "" for k in ("requester", "authority"))
        if not who_ok and not legacy: _hold("RECALL_REQUESTER_OR_AUTHORITY_MISSING_HELD", rid)      # R113 (4): a blank requester or authority is never a decision; an OLD record stays visible as UNRESOLVED
        if any(type(i) is not str or not i.strip() for i in f["parent_ids"]) or len(set(f["parent_ids"])) != len(f["parent_ids"]): _hold("RECALL_PARENT_IDS_MALFORMED_HELD", rid)
        prov_ok = len(f["parent_ids"]) > 0 and f["before_version"] != f["after_version"] and all(type(f[k]) is str and f[k].strip() != "" for k in ("before_version", "after_version"))
        if supersedes is not None:      # R112: a VALID supersession names an EXISTING earlier decision of the SAME side+variable and is decided no earlier than it; anything else is held, never trusted
            old = [e for e in self._ev if e["id"] == supersedes]
            if type(supersedes) is not str or not old or old[0]["side"] != f["side"] or old[0]["variable"] != f["variable"] or f["decided_at"] < old[0]["decided_at"]: _hold("RECALL_SUPERSESSION_INVALID_HELD", rid)
            if (old[0].get("instrument"), old[0].get("timeframe")) != (instrument, timeframe): _hold("RECALL_SUPERSESSION_INVALID_HELD", rid)      # R113: only inside the same exact scope
            if legacy or not who_ok or not reason_ok or supersedes not in f["parent_ids"]: _hold("RECALL_SUPERSESSION_UNAUTHORISED_HELD", rid)      # R113 (4): a supersession needs a named requester, authority and reason AND must list the superseded decision among its parent ids
        if not prov_ok and not legacy: _hold("RECALL_TRANSITION_OR_PARENT_PROVENANCE_MISSING_HELD", rid)      # R114: a NEW stop needs a real before->after transition and independent parent ids; an OLD record without them stays visible as UNRESOLVED
        self._ev.append(dict(f, id=rid, legacy=bool(legacy), supersedes=supersedes, instrument=instrument, timeframe=timeframe, parent_ids=tuple(f["parent_ids"]), reason_status="OK" if reason_ok else "UNRESOLVED", who_status="OK" if who_ok else "UNRESOLVED", provenance_status="OK" if prov_ok else "UNRESOLVED"))
    @classmethod
    def restore(cls, day_of, events):
        """R113 (4) restart: rebuild the register from its exported events through the SAME validation (never a raw load); the superseding order is kept"""
        r = cls(day_of)
        need = set(cls.FIELDS) | {"id", "legacy"}; opt = {"supersedes", "instrument", "timeframe", "reason_status", "who_status", "provenance_status"}
        for e in events:
            if type(e) is not dict or not need <= set(e) or not set(e) <= need | opt: _hold("RECALL_EXPORT_MALFORMED_HELD", e.get("id") if type(e) is dict else type(e).__name__)      # R114: a deleted / extra key in an exported event is a typed hold (never a KeyError); a PRESENT blank value stays a visible UNRESOLVED legacy record
            f = {k: e[k] for k in cls.FIELDS}; r.append(e["id"], legacy=e["legacy"], supersedes=e.get("supersedes"), instrument=e.get("instrument"), timeframe=e.get("timeframe"), **f)
        return r
    def events(self): return copy.deepcopy(self._ev)
    def in_window(self, cutoff, year):
        d = self._day(cutoff)
        if not isinstance(d, datetime.date): _hold("BROKER_CALENDAR_PORT_MALFORMED_HELD")
        return datetime.date(year, 1, 1) <= d <= datetime.date(year, 6, 30)      # Jan 1 .. Jun 30 INCLUSIVE; Jul 1 is the first excluded day
    def recall_for(self, side, variable, cutoff, *, known_at=None, instrument=None, timeframe=None):
        """R110: KNOWN-AT is separate from EFFECTIVE time. The latest DECISION (decided_at, then effective_at) for this side+variable that was already decided by `known_at` (default: the asked cutoff) and whose effective instant and first excluded cutoff are <= cutoff; an event decided after `known_at` is invisible (no future leak). The other side is never touched. Returns a deep COPY (history cannot be edited through it)."""
        if (instrument is None) != (timeframe is None) or any(v is not None and (type(v) is not str or not v.strip()) for v in (instrument, timeframe)): _hold("RECALL_QUERY_SCOPE_INCOMPLETE_HELD", "%s/%s" % (instrument, timeframe))      # R114: a half scope (timeframe only or instrument only) is refused BEFORE any lookup, never widened or narrowed silently
        k = cutoff if known_at is None else known_at
        hit = [e for e in self._ev if e["side"] == side and e["variable"] == variable and e["decided_at"] <= k and e["effective_at"] <= cutoff and e["first_excluded_cutoff"] <= cutoff and (instrument is None or (e.get("instrument"), e.get("timeframe")) in ((instrument, timeframe), (None, None)))]      # R113: a scoped query sees its exact scope AND any unscoped legacy record (never silently skipped)
        gone = {e["supersedes"] for e in hit if e.get("supersedes") is not None}; hit = [e for e in hit if e["id"] not in gone]      # R112: a proven supersession removes the superseded decision
        if not hit: return None
        top = max((e["decided_at"], e["effective_at"]) for e in hit); tied = [e for e in hit if (e["decided_at"], e["effective_at"]) == top]
        same = lambda e: (e["reason"], e["requester"], e["authority"], e["before_version"], e["after_version"], e["first_excluded_cutoff"], e["parent_ids"], e.get("instrument"), e.get("timeframe"), bool(e.get("legacy")))      # R114: the exact scope and legacy status are part of the decision (two otherwise identical events, one scoped and one unscoped legacy, are a CONFLICT whose answer never depends on insertion order)
        if any(same(e) != same(tied[0]) for e in tied): _hold("RECALL_DECISIONS_CONFLICT_HELD", "%s/%s:%s:%s" % (side, variable, instrument, timeframe) + "|" + ",".join(sorted(e["id"] for e in tied)))      # R112: two different decisions at the SAME decision and effective instants are an explicit CONFLICT, never an insertion-order pick
        return copy.deepcopy(tied[0])
    def account(self, side, variable, cutoff, due_cutoffs, evidence, *, instrument=None, timeframe=None):
        """evidence: {"dispatched"|"acknowledged"|"received"|"used": set of cutoffs, or None when the history is unknown}. -> {cutoff: state}"""
        out = {}
        if (instrument is None) != (timeframe is None) or any(v is not None and (type(v) is not str or not v.strip()) for v in (instrument, timeframe)): _hold("RECALL_QUERY_SCOPE_INCOMPLETE_HELD", "%s/%s" % (instrument, timeframe))      # R114: refused at account() before any lookup or cycle
        for c in due_cutoffs:
            if c > cutoff:      # R112 (MR09/MR13 timing): a FUTURE cycle is withheld even when evidence for it is supplied; a stop already decided for it is shown as a separate planned change
                try: planned = self.recall_for(side, variable, c, known_at=cutoff, instrument=instrument, timeframe=timeframe) is not None
                except Refusal: out[c] = "UNRESOLVED_CONFLICTING_RECALL_DECISIONS"; continue
                out[c] = "NOT_DUE_PLANNED_STOP" if planned else "NOT_DUE"; continue
            try: rc = self.recall_for(side, variable, c, known_at=cutoff, instrument=instrument, timeframe=timeframe)      # R110: `cutoff` is the AS-OF (known-at) instant of this accounting
            except Refusal: out[c] = "UNRESOLVED_CONFLICTING_RECALL_DECISIONS"; continue
            ev = {k: evidence.get(k) for k in ("dispatched", "acknowledged", "received", "used")}
            if rc is not None and (rc["reason_status"] != "OK" or rc["who_status"] != "OK" or rc.get("provenance_status") != "OK" or (instrument is not None and rc.get("instrument") is None)): out[c] = "UNRESOLVED_INCOMPLETE_RECALL_RECORD"; continue      # R113 (4): a record without reason, requester, authority or scope never reads as ENDED
            if rc is not None:
                if ev["dispatched"] is None: out[c] = "UNRESOLVED_UNKNOWN_HISTORY"
                elif c in ev["dispatched"]: out[c] = "UNEXPECTED_POST_STOP_DELIVERY"
                elif any(ev[k] is not None and c in ev[k] for k in ("acknowledged", "received", "used")): out[c] = "CONTRADICTORY_EVIDENCE_WITHOUT_DISPATCH"      # R111: later evidence with NO dispatch is shown as a contradiction, never read as ENDED, a dispatch or a revival
                elif any(ev[k] is None for k in ("acknowledged", "received", "used")): out[c] = "UNRESOLVED_UNKNOWN_HISTORY"      # R114: ENDED needs KNOWN-empty evidence at every stage; unknown is never read as empty (positive contradictions above still win)
                else: out[c] = "ENDED"
                continue
            if any(v is None for v in ev.values()): out[c] = "UNRESOLVED_UNKNOWN_HISTORY"; continue
            if c not in ev["dispatched"]: out[c] = ("CONTRADICTORY_EVIDENCE_WITHOUT_DISPATCH" if any(c in ev[k] for k in ("acknowledged", "received", "used")) else "EXPECTED_BUT_NO_DISPATCH_EVIDENCE") if c <= cutoff else "NOT_DUE"
            else:
                bits = tuple(c in ev[k] for k in ("dispatched", "acknowledged", "received", "used")); n = sum(bits)
                if bits != (True,) * n + (False,) * (4 - n): out[c] = "CONTRADICTORY_EVIDENCE_OUT_OF_ORDER"      # R113 (4): 1011, 1101, 1001, 1010 ... a later stage without its earlier stage is never hidden behind the earlier state
                else: out[c] = ("DISPATCHED_UNACKNOWLEDGED", "ACKNOWLEDGED_NOT_RECEIVED", "RECEIPT_ONLY", "USED")[n - 1]
        return out
    def late_acknowledgements(self, side, variable, evidence_ack_after, *, instrument=None, timeframe=None):
        """an acknowledgement that arrived AFTER the recall for a dispatch made BEFORE it is a LATE ACK OF A PRIOR DISPATCH, not a post-stop delivery"""
        return {c: ("LATE_ACK_OF_PRIOR_DISPATCH" if self.recall_for(side, variable, a, known_at=a, instrument=instrument, timeframe=timeframe) is not None and self.recall_for(side, variable, c, known_at=a, instrument=instrument, timeframe=timeframe) is None else "ACK_IN_TIME") for c, a in evidence_ack_after.items()}
