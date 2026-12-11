"""R50: the SHADOW PUBLICATION CALLER (generic candidate) that drives `ShadowLedger` from a model-publication path (the named R45/R46 residual: no caller existed). Source: MLCore shadow-live evidence contract p325-329 (cited by role/paragraph, not copied).
What this owns: the ORDER of effects for one expected logical trigger, over four SUPPLIED source slots, each HELD (None => refuse; nothing is defaulted):
  schedule   (iterable of (logical_key, trigger_id))   the governed calendar/schedule's logical triggers - source-owned, cadence/key field list undefined here
  fence      (callable (logical_key, trigger_id) -> bool)  the lifecycle-fence probe; with no probe a trigger can never be PUBLISHED or ABSTAINED (we cannot claim "not fenced")
  event_id   (callable (logical_key, trigger_id) -> str)   the prediction-event-id derivation - source-owned, not invented
  model (callable) model(trigger) -> ("PUBLISH", payload) | ("ABSTAIN", reason); sink: an IDEMPOTENT publication interface `commit(event_id, payload)` + `readback(event_id) -> payload|None` (R51: a bare callable is refused; `AtomicRecordSink` adapts the existing owning `tracker.atomic_publication.AtomicRecordStore`, MLCore p323/p324 immutable prospective record + idempotent single record + different-payload integrity)
Sequence per trigger: terminal already recorded => return it, call NOTHING (retries never count, never re-publish); fence probed BEFORE the model, a fence => LIFECYCLE_FENCED; model raises => no terminal (the trigger stays in the denominator as missing/in-progress, a retry may succeed);
ABSTAIN => provisional abstention, fence re-probed, then MODEL_ABSTAINED or (fence beats provisional, p327) LIFECYCLE_FENCED; PUBLISH => fence probed AGAIN after compute and before the sink, sink commits, THEN PUBLISHED is recorded; sink raises => no PUBLISHED.
Counts come only from the ledger (coverage = published / EXPECTED, missing and fenced stay in the denominator). No coverage threshold, sufficiency verdict or gate is defined or advanced here."""
import json
from ..errors import Refusal
from tracker_component.canonical import canonical_json, sha256_hex
from .shadow_ledger import ShadowLedger
from .shadow_event_gate import DISPOSITIONS


# R51 ordering: EVERY load-bearing ledger constraint (expected slot, sealed key, global event id, provisional) is pre-validated with the ledger's own read-only `check_record` BEFORE any side effect; the sink is read back BEFORE a (re)publication (an already-committed event is RECORDED, never re-committed) and AFTER an exception from `commit`:
# absent => the exception stands (retry allowed); present with the same payload => recovered and recorded; present with a different payload => refuse SHADOW_SINK_DIFFERENT_PAYLOAD; readback itself failing => the slot stays UNKNOWN (SHADOW_PUBLICATION_OUTCOME_UNKNOWN) and neither model nor sink is called again until it resolves.

def _gid(k, t):
    """The gate key is the LOGICAL EVENT SLOT (schedule logical key + trigger id), NOT the prediction-record id: a derivation that changes with the generation (ML V1.16 s28.D) must never open a second decision for the same logical event (s18/s32.C). Opaque composite; no encoding is claimed."""
    return json.dumps([k, t])


def _h(payload):
    try: return sha256_hex(canonical_json(payload))
    except Exception: raise Refusal("payload", code="SHADOW_PAYLOAD_NOT_CANONICAL")


class AtomicRecordSink:
    """Adapter from the existing owning atomic publication store (`tracker.atomic_publication.AtomicRecordStore`: body at a content address, visible only through ONE put_if_absent pointer under the idempotency key = the event id)."""
    def __init__(self, atomic_store): self._a = atomic_store
    def commit(self, event_id, payload): return self._a.publish(event_id, {"event_id": event_id, "payload": payload})
    def readback(self, event_id):
        r = self._a.read(event_id); return None if r is None else r["payload"]


class BoundModel:
    """A model callable STRUCTURALLY bound to ONE opaque generation reference (ML V1.16 s31.B/s32.A: the model that runs for a historical event must be the event-time generation the historical resolution names). The reference is opaque: no bytes, hash or provider is implied. The publisher compares it with the resolver's reference and refuses before any model call on any difference."""
    def __init__(self, generation_ref, fn):
        if not (type(generation_ref) is str and generation_ref and callable(fn)): raise Refusal("generation_ref", code="SHADOW_MODEL_BINDING_INVALID")
        self.generation_ref, self._fn = generation_ref, fn
    def __call__(self, slot): return self._fn(slot)


class ShadowPublisher:
    def __init__(self, ledger, *, schedule=None, fence=None, event_id=None, model=None, sink=None, historical_eligibility=None, terminal_store=None, event_gate=None, worker_id=None):
        if not isinstance(ledger, ShadowLedger): raise Refusal("ledger", code="SHADOW_PUBLISHER_LEDGER_INVALID")
        for n, f in (("fence", fence), ("event_id", event_id), ("model", model)):
            if f is not None and not callable(f): raise Refusal(n, code="SHADOW_PUBLISHER_SLOT_INVALID")
        if sink is not None and not (callable(getattr(sink, "commit", None)) and callable(getattr(sink, "readback", None))): raise Refusal("sink", code="SHADOW_SINK_NOT_IDEMPOTENT_INTERFACE")
        if historical_eligibility is not None and not callable(historical_eligibility): raise Refusal("historical_eligibility", code="SHADOW_PUBLISHER_SLOT_INVALID")
        if terminal_store is not None and not (callable(getattr(terminal_store, "commit", None)) and callable(getattr(terminal_store, "readback", None))): raise Refusal("terminal_store", code="SHADOW_TERMINAL_STORE_NOT_IDEMPOTENT_INTERFACE")
        if event_gate is not None and not (callable(getattr(event_gate, "claim", None)) and callable(getattr(event_gate, "decide", None))): raise Refusal("event_gate", code="SHADOW_EVENT_GATE_INTERFACE_INVALID")
        if worker_id is not None and not (type(worker_id) is str and worker_id): raise Refusal("worker_id", code="SHADOW_WORKER_ID_INVALID")
        self._gate, self._wid = event_gate, worker_id
        self._l, self._sched, self._fence, self._eid, self._model, self._sink = ledger, schedule, fence, event_id, model, sink; self._pending = {}; self._hist, self._term = historical_eligibility, terminal_store
    def declare_schedule(self):
        if self._sched is None: raise Refusal("schedule", code="SHADOW_SCHEDULE_HELD")
        items = list(self._sched)
        if not all(isinstance(x, tuple) and len(x) == 2 and all(isinstance(y, str) and y for y in x) for x in items): raise Refusal("schedule", code="SHADOW_SCHEDULE_MALFORMED")
        for k, t in items: self._l.expect(k, t)                    # BEFORE any disposition; idempotent
        return len(items)
    def _need(self):
        for n, f in (("fence", self._fence), ("event_id", self._eid), ("model", self._model), ("sink", self._sink), ("event_gate", self._gate), ("worker_id", self._wid)):
            if f is None: raise Refusal(n, code="SHADOW_%s_HELD" % n.upper())
    def _fenced(self, k, t):
        v = self._fence(k, t)
        if type(v) is not bool: raise Refusal("fence", code="SHADOW_FENCE_PROBE_NOT_BOOLEAN")           # an unreadable probe is not "not fenced"
        return v
    def _readback(self, eid):
        try: return ("OK", self._sink.readback(eid))
        except Exception: return ("UNREADABLE", None)
    def _eligible(self, k, t, eid):
        """(resolver returns (freshness, completeness, generation_ref)) ML V1.16 s31.B/s32.A (generic, source-backed refusal): a trigger may be COMPUTED only when the SUPPLIED historical-eligibility resolver proves BOTH current-read freshness and historical-slice completeness (exact "PASS" strings). No port, an unreadable/malformed answer or anything but PASS/PASS refuses BEFORE the model and the sink and records NO terminal (the slot stays visibly in-progress). No MISSED/QUARANTINED taxonomy is chosen here (undefined by the source); no current-generation fallback exists."""
        if self._hist is None: raise Refusal("historical_eligibility", code="SHADOW_HISTORICAL_ELIGIBILITY_HELD")
        try: v = self._hist(k, t, eid)
        except Exception: raise Refusal(eid, code="SHADOW_HISTORICAL_ELIGIBILITY_NOT_AUTHORITATIVE_HELD")
        if not (type(v) is tuple and len(v) == 3 and v[0] == "PASS" and v[1] == "PASS" and type(v[0]) is str and type(v[1]) is str and type(v[2]) is str and v[2]): raise Refusal(eid, code="SHADOW_HISTORICAL_ELIGIBILITY_NOT_AUTHORITATIVE_HELD")
        mg = getattr(self._model, "generation_ref", None)                                                  # the resolver names the EVENT-TIME generation; a model that does not carry exactly that reference (e.g. today's current generation) never runs
        if not (type(mg) is str and mg == v[2]): raise Refusal(eid, code="SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION")
    def _terminal_commit(self, k, t, eid, out, detail):
        """ML V1.16 s18/s32.C: a non-PUBLISHED terminal is committed to the SUPPLIED idempotent terminal store BEFORE the in-memory ledger records it, so a fresh ledger cannot re-decide it. Held without a store (never recorded in memory only)."""
        if self._term is None: raise Refusal("terminal_store", code="SHADOW_TERMINAL_STORE_HELD")
        try: self._term.commit(eid, out, detail)
        except Exception:
            try: got = self._term.readback(eid)
            except Exception: raise Refusal(eid, code="SHADOW_TERMINAL_OUTCOME_UNKNOWN")
            if got is None: raise
            if got != (out, detail): raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")
    def _claim(self, eid):
        try: rec = self._gate.claim(eid, self._wid)
        except Exception: raise Refusal(eid, code="SHADOW_EVENT_CLAIM_UNKNOWN")                            # a claim that may or may not have landed: no effect follows; a retry by the same owner is idempotent
        if not (type(rec) is tuple and len(rec) == 2 and type(rec[0]) is str and rec[0] and (rec[1] is None or rec[1] in DISPOSITIONS)): raise Refusal(eid, code="SHADOW_EVENT_GATE_MALFORMED")
        return rec
    def _decide(self, eid, out):
        try: rec = self._gate.decide(eid, self._wid, out)
        except Exception: raise Refusal(eid, code="SHADOW_EVENT_DECISION_UNKNOWN")                         # the effect may have landed: evidence is kept, the next delivery adopts it from the store
        if rec != out: raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")
    def _adopt(self, eid, out):
        """Evidence of `out` ALREADY EXISTS in a store: bind it to the shared decision. A different decision is a conflict; undecided and owned by another worker is refused (never adopted on its behalf)."""
        owner, dec = self._claim(eid)
        if dec is not None:
            if dec != out: raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")
            return
        if owner != self._wid: raise Refusal(eid, code="SHADOW_EVENT_OWNED_ELSEWHERE")
        self._decide(eid, out)
    def _own_fresh(self, eid):
        """No evidence of any effect exists: take (or resume) exclusive ownership BEFORE any model/sink/terminal effect."""
        owner, dec = self._claim(eid)
        if dec is not None: raise Refusal(eid, code="SHADOW_EVENT_DECISION_NOT_EVIDENCED")                 # decided but the evidence is unreadable/absent: never recomputed
        if owner != self._wid: raise Refusal(eid, code="SHADOW_EVENT_OWNED_ELSEWHERE")
    def _finalize(self, k, t, eid, out, detail):
        """Non-PUBLISHED terminal: EVERY ledger constraint is validated (read-only) BEFORE the terminal-store effect (R51 duty extended to the store), then store, then ledger."""
        self._l.check_record(k, t, eid, out, detail); self._terminal_commit(k, t, eid, out, detail); self._decide(_gid(k, t), out); self._l.record(k, t, eid, out, detail); return out
    def _recover_terminal(self, k, t, eid):
        """A non-PUBLISHED terminal already in the supplied store is recorded and returned with NO model/sink effect; an unreadable store is UNKNOWN (never 'no terminal')."""
        if self._term is None: raise Refusal("terminal_store", code="SHADOW_TERMINAL_STORE_HELD")          # no store = an earlier non-PUBLISHED terminal is UNKNOWABLE, never proof that none exists: held before any model/publication effect
        try: got = self._term.readback(eid)
        except Exception: raise Refusal(eid, code="SHADOW_TERMINAL_OUTCOME_UNKNOWN")
        if got is None: return None
        if not (type(got) is tuple and len(got) == 2 and got[0] in ("MODEL_ABSTAINED", "LIFECYCLE_FENCED") and type(got[1]) is str): raise Refusal(eid, code="SHADOW_TERMINAL_STORE_MALFORMED")
        return got
    def trigger(self, logical_key, trigger_id):
        self._need(); slot = (logical_key, trigger_id)
        cur = self._l._expected.get(slot, "ABSENT")
        if cur == "ABSENT": raise Refusal("%s/%s" % slot, code="SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")
        if cur is not None: return cur[1]                                                                 # terminal exists: a retry calls neither model nor sink
        eid = self._eid(logical_key, trigger_id)
        st, got = self._readback(eid)                                                                      # R52: HISTORICAL publication is resolved BEFORE the current fence is consulted: a committed event (earlier unknown outcome, restart, fresh ledger) is recorded PUBLISHED and never re-decided from today's fence (the fence is current lifecycle state, annotated separately, not a rewrite of what was durably published, p323/324/327)
        if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # an unresolved receipt is neither "published" nor "never published": it cannot be FENCED either
        if got is not None:
            if self._recover_terminal(logical_key, trigger_id, eid) is not None: raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")          # s32.C: two different terminals for one logical event
            pend = self._pending.get(slot)
            if pend is not None and pend[1] != _h(got): raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")
            self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED"); self._adopt(_gid(logical_key, trigger_id), "PUBLISHED"); self._l.record(logical_key, trigger_id, eid, "PUBLISHED"); self._pending.pop(slot, None); return "PUBLISHED"
        prior = self._recover_terminal(logical_key, trigger_id, eid)
        if prior is not None:                                                                              # s32.C: ONE terminal per logical event survives a fresh ledger; a PUBLISHED sink record for the same id is a two-terminal conflict
            self._l.check_record(logical_key, trigger_id, eid, prior[0]); self._adopt(_gid(logical_key, trigger_id), prior[0]); self._l.record(logical_key, trigger_id, eid, prior[0], prior[1]); return prior[0]
        self._own_fresh(_gid(logical_key, trigger_id))                                                                               # cross-disposition exclusivity: first CAS claim wins; nothing below runs for a loser
        if self._fenced(logical_key, trigger_id): return self._finalize(logical_key, trigger_id, eid, "LIFECYCLE_FENCED", "")          # genuine fence BEFORE any first commit: no model, no sink write
        self._eligible(logical_key, trigger_id, eid)                                                       # s31.B/s32.A: no model call unless historical eligibility is proven
        verdict = self._model(slot)
        if not (isinstance(verdict, tuple) and len(verdict) == 2 and verdict[0] in ("PUBLISH", "ABSTAIN")): raise Refusal("model", code="SHADOW_MODEL_VERDICT_MALFORMED")
        if verdict[0] == "ABSTAIN":
            self._l.provisional_abstain(logical_key, trigger_id, eid)
            out = "LIFECYCLE_FENCED" if self._fenced(logical_key, trigger_id) else "MODEL_ABSTAINED"
            return self._finalize(logical_key, trigger_id, eid, out, str(verdict[1]))
        if self._fenced(logical_key, trigger_id): return self._finalize(logical_key, trigger_id, eid, "LIFECYCLE_FENCED", "")          # fence after compute, before the commit
        self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED")                                    # R51: every ledger constraint is known BEFORE the side effect (sealed key, global event id, provisional, terminal)
        h = _h(verdict[1]); self._pending[slot] = (eid, h)
        try: self._sink.commit(eid, verdict[1])                                                            # commit FIRST; PUBLISHED is recorded only after it is known to have landed
        except Exception:
            st, got = self._readback(eid)
            if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # slot stays UNKNOWN (pending kept)
            if got is None: self._pending.pop(slot, None); raise                                          # confirmed absent: the original failure stands, a retry may succeed
            if _h(got) != h: raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")
        self._decide(_gid(logical_key, trigger_id), "PUBLISHED"); self._l.record(logical_key, trigger_id, eid, "PUBLISHED"); self._pending.pop(slot, None); return "PUBLISHED"
