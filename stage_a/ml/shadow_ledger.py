"""ML shadow-live evidence ledger (R45, corrected R46). Source: MLCore shadow-live evidence contract (cited by role/paragraph, not copied):
 p325 the EXPECTED count is the governed calendar/schedule's logical triggers, counted ONCE, BEFORE any disposition; p326 each expected trigger has ONE terminal
 disposition {PUBLISHED, MODEL_ABSTAINED, LIFECYCLE_FENCED}; p327 a lifecycle fence beats a PROVISIONAL abstention; p328 retries do not count; p329 coverage = published / EXPECTED.
SOURCE-OWNED, UNBOUND here (held, not invented): the schedule/calendar and its cadence, the logical-event key field list, the prediction-event-id derivation, any coverage threshold or
sufficiency verdict, window cadence. The expected triggers are SUPPLIED by the caller (`expect`); with none supplied coverage is HELD (None).
Coverage is an exact (published, expected) pair. An expected trigger with no disposition (missing / in progress) stays in the denominator. Nothing here advances any gate.
NO CALLER integrates this yet: the model-publication path that would call it does not exist in this repository (named residual)."""
import functools, threading
from ..errors import Refusal

OUTCOMES = ("PUBLISHED", "MODEL_ABSTAINED", "LIFECYCLE_FENCED")
ADOPT = object()      # R57: `attempt` value for ADOPTING already-landed durable evidence: any provisional marker written by a NAMED attempt is stale against durable evidence

def _locked(fn):
    """R57: every ledger operation is ONE critical section over the local maps (expected / provisional / attempt / id index / sealed). The lock is re-entrant, guards LOCAL state only and is never held across a model, store, sink or gate call (the ledger makes none), so the
    compare-and-removal in `discard_provisional`, marker replacement, finalisation and the readbacks are indivisible with respect to each other."""
    @functools.wraps(fn)
    def w(self, *a, **k):
        with self._lk: return fn(self, *a, **k)
    return w

class ShadowLedger:
    def __init__(self):
        self._lk = threading.RLock()
        self._expected = {}      # (logical_key, trigger_id) -> None until a terminal exists, else (prediction_event_id, outcome, detail)
        self._provisional = {}   # (logical_key, trigger_id) -> prediction_event_id of a PROVISIONAL abstention (not terminal)
        self._prov_attempt = {}  # (logical_key, trigger_id) -> the ATTEMPT token that wrote the provisional marker (None = written without one: treated conservatively, never stale)
        self._ids = {}           # prediction_event_id -> (logical_key, trigger_id, kind)  kind in OUTCOMES|"PROVISIONAL"|"SUPERSEDED" (SUPERSEDED = an abstention id replaced by a final row with another id: still bound to its slot, no marker)
        self._sealed = set()

    @staticmethod
    def _str(**kw):
        for k, v in kw.items():
            if type(v) is not str or not v: raise Refusal(k, code="SHADOW_FIELD_INVALID")      # R56 BATCH 53: EXACT str (a subclass with a forged __eq__ was admitted as an outcome and then broke `counters` with KeyError)

    @_locked
    def expect(self, logical_key, trigger_id):
        """Register one governed logical trigger BEFORE any disposition (idempotent; never counted twice). Refused after the key is sealed (no retroactive denominators)."""
        self._str(logical_key=logical_key, trigger_id=trigger_id)
        if logical_key in self._sealed and (logical_key, trigger_id) not in self._expected: raise Refusal(logical_key, code="SHADOW_RETROACTIVE_BACKFILL_PROHIBITED")
        self._expected.setdefault((logical_key, trigger_id), None)

    def _slot(self, logical_key, trigger_id, prediction_event_id):
        self._str(prediction_event_id=prediction_event_id, logical_key=logical_key, trigger_id=trigger_id)
        if (logical_key, trigger_id) not in self._expected: raise Refusal("%s/%s" % (logical_key, trigger_id), code="SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")

    def _stale(self, slot, attempt):
        """R57: a provisional marker is STALE for `attempt` when it was written by a different NAMED attempt (or, with ADOPT, by any named attempt): provisional state is attempt-scoped. Exclusivity between attempts is the shared gate's duty, not this ledger's;
        a marker written without an attempt, or a caller passing none, keeps the conservative pre-R57 behaviour (never stale)."""
        mark = self._prov_attempt.get(slot)
        return slot in self._provisional and mark is not None and attempt is not None and (attempt is ADOPT or attempt != mark)

    def _drop_provisional(self, slot):
        eid = self._provisional.pop(slot, None); self._prov_attempt.pop(slot, None)
        if eid is not None and self._ids.get(eid) == (slot[0], slot[1], "PROVISIONAL"): del self._ids[eid]

    def _supersede_provisional(self, slot, final_eid):
        """Finalisation: drop the marker and its attempt token. A marker whose event id DIFFERS from the final one (a fence may carry another id) stays BOUND to its slot (R47: an id once offered for a slot is never reusable elsewhere) but is relabelled SUPERSEDED, so a PROVISIONAL index entry exists
        if and only if a marker exists."""
        eid = self._provisional.pop(slot, None); self._prov_attempt.pop(slot, None)
        if eid is not None and eid != final_eid and self._ids.get(eid) == (slot[0], slot[1], "PROVISIONAL"): self._ids[eid] = (slot[0], slot[1], "SUPERSEDED")

    @_locked
    def provisional_abstain(self, logical_key, trigger_id, prediction_event_id, attempt=None):
        """A PROVISIONAL abstention is not a terminal disposition; it is replaced by a lifecycle fence or confirmed as MODEL_ABSTAINED (p327). With `attempt`, a marker left by a DIFFERENT attempt is stale and is replaced (R57)."""
        self._slot(logical_key, trigger_id, prediction_event_id)
        if self._expected[(logical_key, trigger_id)] is not None: raise Refusal(trigger_id, code="SHADOW_TERMINAL_ALREADY_RECORDED")
        if logical_key in self._sealed: raise Refusal(logical_key, code="SHADOW_RETROACTIVE_BACKFILL_PROHIBITED")
        slot = (logical_key, trigger_id); stale = self._stale(slot, attempt)
        prev = self._ids.get(prediction_event_id)      # R47: a prediction_event_id binds to ONE (key, trigger) globally, checked BEFORE any write
        if prev is not None and prev[:2] != slot: raise Refusal(prediction_event_id, code="SHADOW_EVENT_ID_CONFLICT")
        old = self._provisional.get(slot)
        if old is not None and old != prediction_event_id and not stale: raise Refusal(trigger_id, code="SHADOW_EVENT_ID_CONFLICT")
        if stale: self._drop_provisional(slot)
        self._provisional[slot] = prediction_event_id; self._prov_attempt[slot] = attempt; self._ids[prediction_event_id] = (logical_key, trigger_id, "PROVISIONAL")
        return "PROVISIONAL"

    @_locked
    def discard_provisional(self, logical_key, trigger_id, prediction_event_id, attempt):
        """R57: drop the PROVISIONAL abstention that THIS attempt wrote and that never became terminal (its attempt exited cleanly before any terminal/sink effect and released its claim). Matches the event id AND the attempt: a late cleanup by an
        old attempt never removes a marker a newer attempt wrote (even for the same event id). Returns True when something was dropped; never touches a terminal."""
        self._str(prediction_event_id=prediction_event_id, logical_key=logical_key, trigger_id=trigger_id)
        slot = (logical_key, trigger_id)
        if attempt is None or self._expected.get(slot) is not None or self._provisional.get(slot) != prediction_event_id or self._prov_attempt.get(slot) != attempt: return False
        self._drop_provisional(slot); return True

    def _check_record(self, logical_key, trigger_id, prediction_event_id, outcome, detail="", attempt=None):
        """Every constraint of `record`, with NO write: returns ("DUPLICATE_NOOP"|"WRITE", slot, row) or raises the same refusals `record` raises."""
        self._slot(logical_key, trigger_id, prediction_event_id)
        if type(outcome) is not str or outcome not in OUTCOMES: raise Refusal(repr(outcome)[:40], code="SHADOW_OUTCOME_NOT_ADMITTED")
        if type(detail) is not str: raise Refusal("detail", code="SHADOW_FIELD_INVALID")
        slot = (logical_key, trigger_id); cur = self._expected[slot]; row = (prediction_event_id, outcome, detail)
        if cur is not None:
            if cur == row: return "DUPLICATE_NOOP", slot, row
            raise Refusal(trigger_id, code="SHADOW_EVENT_ID_CONFLICT" if cur[0] != prediction_event_id else "SHADOW_TERMINAL_IMMUTABLE")
        prev = self._ids.get(prediction_event_id)
        if prev is not None and prev[:2] != slot: raise Refusal(prediction_event_id, code="SHADOW_EVENT_ID_CONFLICT")
        if logical_key in self._sealed: raise Refusal(logical_key, code="SHADOW_RETROACTIVE_BACKFILL_PROHIBITED")
        prov = None if self._stale(slot, attempt) else self._provisional.get(slot)
        if prov is not None and prov != prediction_event_id and outcome != "LIFECYCLE_FENCED": raise Refusal(trigger_id, code="SHADOW_EVENT_ID_CONFLICT")
        # a PROVISIONAL abstention may be finalized as MODEL_ABSTAINED or superseded by LIFECYCLE_FENCED (fence wins); PUBLISHED after a provisional abstention is not defined by source: refused
        if prov is not None and outcome == "PUBLISHED": raise Refusal(trigger_id, code="SHADOW_PUBLISHED_AFTER_PROVISIONAL_ABSTENTION_NOT_DEFINED")
        return "WRITE", slot, row

    @_locked
    def check_record(self, logical_key, trigger_id, prediction_event_id, outcome, detail="", attempt=None):
        """R51: read-only pre-validation (a caller with a publication side effect must know the record will be accepted BEFORE the effect). Returns "WRITE" or "DUPLICATE_NOOP"."""
        return self._check_record(logical_key, trigger_id, prediction_event_id, outcome, detail, attempt)[0]

    @_locked
    def record(self, logical_key, trigger_id, prediction_event_id, outcome, detail="", attempt=None):
        """The ONE terminal disposition of an expected trigger. Exact repeat (a retry) = no-op, never a second count; a different outcome/id for a finalized trigger is refused (immutable)."""
        what, slot, row = self._check_record(logical_key, trigger_id, prediction_event_id, outcome, detail, attempt)
        if what == "DUPLICATE_NOOP": return what
        self._expected[slot] = row; self._supersede_provisional(slot, prediction_event_id); self._ids[prediction_event_id] = (logical_key, trigger_id, outcome)      # R57: finalising removes the marker and keeps the local id index coherent; durable reverse bindings live in the shared gate and are not touched here
        return "RECORDED"

    @_locked
    def slot_state(self, logical_key, trigger_id):
        """R57: a detached, immutable snapshot of one slot, taken in ONE critical section (callers never touch the mutable maps): ("ABSENT", None) = never expected; ("PENDING", None) = expected, no terminal; ("TERMINAL", (prediction_event_id, outcome, detail)).
        The row is an immutable tuple of exact str; the snapshot is a point-in-time observation, not a reservation (a later decision must still be made through `check_record`/`record`)."""
        slot = (logical_key, trigger_id)
        if slot not in self._expected: return ("ABSENT", None)
        row = self._expected[slot]
        return ("PENDING", None) if row is None else ("TERMINAL", tuple(row))

    @_locked
    def seal(self, logical_key): self._sealed.add(logical_key)

    @_locked
    def counters(self, logical_key):
        c = {o: 0 for o in OUTCOMES}; c["EXPECTED"] = 0; c["MISSING_OR_IN_PROGRESS"] = 0
        for (k, _), v in self._expected.items():
            if k != logical_key: continue
            c["EXPECTED"] += 1
            if v is None: c["MISSING_OR_IN_PROGRESS"] += 1
            else: c[v[1]] += 1
        return c

    @_locked
    def coverage(self, logical_key):
        """(published, EXPECTED) or None when no trigger was supplied (HELD: the schedule is source-owned and unbound). Missing and fenced opportunities stay in the denominator."""
        c = self.counters(logical_key); return None if c["EXPECTED"] == 0 else (c["PUBLISHED"], c["EXPECTED"])

    @_locked
    def missing(self, logical_key): return sorted(t for (k, t), v in self._expected.items() if k == logical_key and v is None)
    @_locked
    def fenced(self, logical_key): return sorted(t for (k, t), v in self._expected.items() if k == logical_key and v is not None and v[1] == "LIFECYCLE_FENCED")
