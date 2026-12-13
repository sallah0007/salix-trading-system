"""R50: the SHADOW PUBLICATION CALLER (generic candidate) that drives `ShadowLedger` from a model-publication path (the named R45/R46 residual: no caller existed). Source: MLCore shadow-live evidence contract p325-329 (cited by role/paragraph, not copied).
What this owns: the ORDER of effects for one expected logical trigger, over four SUPPLIED source slots, each HELD (None => refuse; nothing is defaulted):
  schedule   (iterable of (logical_key, trigger_id))   the governed calendar/schedule's logical triggers - source-owned, cadence/key field list undefined here
  fence      (callable (logical_key, trigger_id) -> bool)  the lifecycle-fence probe; with no probe a trigger can never be PUBLISHED or ABSTAINED (we cannot claim "not fenced")
  event_id   (callable (logical_key, trigger_id) -> str)   the prediction-event-id derivation - source-owned, not invented
  model (callable) model(trigger) -> ("PUBLISH", payload) | ("ABSTAIN", reason); sink: an IDEMPOTENT publication interface `commit(event_id, payload)` + `readback(event_id) -> payload|None` (R51: a bare callable is refused; `AtomicRecordSink` adapts the existing owning `tracker.atomic_publication.AtomicRecordStore`, MLCore p323/p324 immutable prospective record + idempotent single record + different-payload integrity)
Sequence per trigger: terminal already recorded => return it, call NOTHING (retries never count, never re-publish); fence probed BEFORE the model, a fence => LIFECYCLE_FENCED; model raises => no terminal (the trigger stays in the denominator as missing/in-progress; a PUBLISHER-CONTROLLED pre-effect failure releases the claim, an exception from an effect port never does);
ABSTAIN => provisional abstention, fence re-probed, then MODEL_ABSTAINED or (fence beats provisional, p327) LIFECYCLE_FENCED; PUBLISH => fence probed AGAIN after compute and before the sink, sink commits, THEN PUBLISHED is recorded; sink raises => no PUBLISHED.
Counts come only from the ledger (coverage = published / EXPECTED, missing and fenced stay in the denominator). No coverage threshold, sufficiency verdict or gate is defined or advanced here."""
import json, uuid
from ..errors import Refusal
from tracker_component.canonical import canonical_json, sha256_hex
from .shadow_ledger import ShadowLedger, ADOPT
from .shadow_event_gate import DISPOSITIONS


# R51 ordering: EVERY load-bearing ledger constraint (expected slot, sealed key, global event id, provisional) is pre-validated with the ledger's own read-only `check_record` BEFORE any side effect; the sink is read back BEFORE a (re)publication (an already-committed event is RECORDED, never re-committed) and AFTER an exception from `commit`:
# absent => the exception stands and the claim stays HELD (an absent readback is an OBSERVATION, not proof of final non-commit: a pending write may still land); present with the same payload => recovered and recorded; present with a different payload => refuse SHADOW_SINK_DIFFERENT_PAYLOAD; readback itself failing => the slot stays UNKNOWN (SHADOW_PUBLICATION_OUTCOME_UNKNOWN) and neither model nor sink is called again until it resolves.

def _gid(k, t):
    """The gate key is the LOGICAL EVENT SLOT (schedule logical key + trigger id), NOT the prediction-record id: a derivation that changes with the generation (ML V1.16 s28.D) must never open a second decision for the same logical event (s18/s32.C). Opaque composite; no encoding is claimed."""
    return json.dumps([k, t])


def _h(payload):
    try: return sha256_hex(canonical_json(payload))
    except Exception: raise Refusal("payload", code="SHADOW_PAYLOAD_NOT_CANONICAL")


class AtomicRecordSink:
    """Adapter from the existing owning atomic publication store (`tracker.atomic_publication.AtomicRecordStore`: body at a content address, visible only through ONE put_if_absent pointer under the idempotency key = the event id)."""
    def __init__(self, atomic_store, namespace_ref=None): self._a = atomic_store; self._ns = namespace_ref
    def attested_namespace(self):
        """The OPAQUE namespace ref the binding owner attests for this store (supplied; code only compares it with the gate's). None = unattested: the publisher holds every fresh path."""
        return self._ns
    def commit(self, event_id, payload): return self._a.publish(event_id, {"event_id": event_id, "payload": payload})
    def readback(self, event_id):
        r = self._a.read(event_id); return None if r is None else r["payload"]


class ResolvedModel:
    """What a SUPPLIED model-resolution boundary returns for ONE requested opaque generation reference: an immutable pair (echoed reference, run callable). The publisher itself asks the boundary for EXACTLY the event-time reference the historical resolution named and refuses anything that is not a `ResolvedModel` echoing it. PRECISE GUARANTEE: the publisher never selects a model from an ambient/current default and never trusts a label carried by a bare callable. NOT a guarantee: that the callable behind the echoed label really is that generation's model; that is provider provenance (unqualified, source/provider supplied). The echo is an assertion by the resolver, not proof."""
    __slots__ = ("generation_ref", "run")
    def __init__(self, generation_ref, fn):
        if not (type(generation_ref) is str and generation_ref and callable(fn)): raise Refusal("generation_ref", code="SHADOW_MODEL_BINDING_INVALID")
        object.__setattr__(self, "generation_ref", generation_ref); object.__setattr__(self, "run", fn)
    def __setattr__(self, n, v): raise Refusal(n, code="SHADOW_MODEL_BINDING_IMMUTABLE")
    def __delattr__(self, n): raise Refusal(n, code="SHADOW_MODEL_BINDING_IMMUTABLE")


# Release of a claim is allowed ONLY when the publisher itself knows no effect was attempted (pre-effect refusals); NEVER because a port raised, even a typed Refusal (the common Refusal class means only 'typed negative outcome', not 'nothing was written'), and never because a readback was absent. These outcomes mean an effect may exist or the state is unknown: the claim stays HELD (no lease/takeover is defined here).
_KEEP_HELD = frozenset({"SHADOW_PUBLICATION_OUTCOME_UNKNOWN", "SHADOW_TERMINAL_OUTCOME_UNKNOWN", "SHADOW_EVENT_DECISION_UNKNOWN", "SHADOW_TERMINAL_CONFLICT", "SHADOW_SINK_DIFFERENT_PAYLOAD", "SHADOW_EVENT_CLAIM_UNKNOWN"})


class ShadowPublisher:
    def __init__(self, ledger, *, schedule=None, fence=None, event_id=None, model_resolver=None, sink=None, historical_eligibility=None, terminal_store=None, event_gate=None, worker_id=None, attempt_id=None):
        if not isinstance(ledger, ShadowLedger): raise Refusal("ledger", code="SHADOW_PUBLISHER_LEDGER_INVALID")
        for n, f in (("fence", fence), ("event_id", event_id), ("model_resolver", model_resolver), ("attempt_id", attempt_id)):
            if f is not None and not callable(f): raise Refusal(n, code="SHADOW_PUBLISHER_SLOT_INVALID")
        if sink is not None and not (callable(getattr(sink, "commit", None)) and callable(getattr(sink, "readback", None))): raise Refusal("sink", code="SHADOW_SINK_NOT_IDEMPOTENT_INTERFACE")
        if historical_eligibility is not None and not callable(historical_eligibility): raise Refusal("historical_eligibility", code="SHADOW_PUBLISHER_SLOT_INVALID")
        if terminal_store is not None and not (callable(getattr(terminal_store, "commit", None)) and callable(getattr(terminal_store, "readback", None))): raise Refusal("terminal_store", code="SHADOW_TERMINAL_STORE_NOT_IDEMPOTENT_INTERFACE")
        if event_gate is not None and not all(callable(getattr(event_gate, m, None)) for m in ("claim", "decide", "release", "adopt", "bind_generation", "read")): raise Refusal("event_gate", code="SHADOW_EVENT_GATE_INTERFACE_INVALID")
        if worker_id is not None and not (type(worker_id) is str and worker_id): raise Refusal("worker_id", code="SHADOW_WORKER_ID_INVALID")
        self._gate, self._wid, self._aid = event_gate, worker_id, attempt_id or (lambda: "")      # `attempt_id` is only an AUDIT LABEL; uniqueness never depends on it
        self._l, self._sched, self._fence, self._eid, self._mres, self._sink = ledger, schedule, fence, event_id, model_resolver, sink; self._pending = {}; self._hist, self._term = historical_eligibility, terminal_store
    def declare_schedule(self):
        if self._sched is None: raise Refusal("schedule", code="SHADOW_SCHEDULE_HELD")
        items = list(self._sched)
        if not all(isinstance(x, tuple) and len(x) == 2 and all(isinstance(y, str) and y for y in x) for x in items): raise Refusal("schedule", code="SHADOW_SCHEDULE_MALFORMED")
        for k, t in items: self._l.expect(k, t)                    # BEFORE any disposition; idempotent
        return len(items)
    def _need(self):
        for n, f in (("fence", self._fence), ("event_id", self._eid), ("model_resolver", self._mres), ("sink", self._sink), ("event_gate", self._gate), ("worker_id", self._wid)):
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
        return v[2]                                                                                          # the EVENT-TIME generation reference named by the historical resolution (opaque)
    def _model_for(self, eid, gen):
        """Ask the SUPPLIED model-resolution boundary for exactly `gen`; anything but an immutable ResolvedModel echoing `gen` refuses before any model call."""
        try: m = self._mres(gen)
        except Exception: raise Refusal(eid, code="SHADOW_MODEL_RESOLUTION_FAILED")
        if type(m) is not ResolvedModel or m.generation_ref != gen: raise Refusal(eid, code="SHADOW_MODEL_NOT_BOUND_TO_HISTORICAL_GENERATION")
        return m
    def _terminal_commit(self, k, t, eid, out, detail, ctx):
        """ML V1.16 s18/s32.C: a non-PUBLISHED terminal is committed to the SUPPLIED idempotent terminal store BEFORE the in-memory ledger records it, so a fresh ledger cannot re-decide it. Held without a store (never recorded in memory only)."""
        if self._term is None: raise Refusal("terminal_store", code="SHADOW_TERMINAL_STORE_HELD")
        ctx["eff"] = True                                                                                  # an attempted effect: from here the claim is never released by this publisher (absence is not finality)
        try: self._term.commit(eid, out, detail)
        except Exception:
            try: got = self._term.readback(eid)
            except Exception: raise Refusal(eid, code="SHADOW_TERMINAL_OUTCOME_UNKNOWN")
            if got is None: raise                                                                          # an absent readback is only an OBSERVATION, not proof of final non-commit: the claim stays HELD
            if got != (out, detail): raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")
    def _claim(self, gid, tok, key):
        try: rec = self._gate.claim(gid, tok, key)
        except Exception: raise Refusal(gid, code="SHADOW_EVENT_CLAIM_UNKNOWN")                            # a claim that may or may not have landed: no effect follows
        if not (type(rec) is tuple and len(rec) == 3 and type(rec[0]) is str and rec[0] and (rec[1] is None or rec[1] in DISPOSITIONS) and type(rec[2]) is bool): raise Refusal(gid, code="SHADOW_EVENT_GATE_MALFORMED")
        return rec
    def _decide(self, gid, tok, out):
        try: rec = self._gate.decide(gid, tok, out)
        except Exception: raise Refusal(gid, code="SHADOW_EVENT_DECISION_UNKNOWN")                         # the effect may have landed: evidence is kept, a later delivery adopts it from the store
        if rec != out: raise Refusal(gid, code="SHADOW_TERMINAL_CONFLICT")
    def _recorded_key(self, gid):
        """The ORIGINAL opaque effect key persisted at the protected boundary BEFORE any effect, read from the logical-slot record WITHOUT asking the current id derivation. -> None when there is no record or the claim was RELEASED (a clean pre-effect exit: the caller derives a fresh key). A decided or ACTIVE record MUST carry an unambiguous original key: a missing key, a claim/decision key disagreement or a malformed record is HELD (never guessed from a newly supplied id, never inferred from a matching outcome, never rewritten). No governed legacy-recovery path exists, so none is used."""
        try: rec = self._gate.read(gid)
        except Exception: raise Refusal(gid, code="SHADOW_EVENT_CLAIM_UNKNOWN")
        if rec is None: return None
        ok = lambda v: v is None or (type(v) is str and v)
        if not (isinstance(rec, dict) and rec.get("state") in ("ACTIVE", "RELEASED", None) and ok(rec.get("claim_key")) and ok(rec.get("decision_key")) and (rec.get("decision") is None or rec["decision"] in DISPOSITIONS)): raise Refusal(gid, code="SHADOW_EVENT_GATE_MALFORMED")
        ck, dk = rec["claim_key"], rec["decision_key"]
        if ck is not None and dk is not None and ck != dk: raise Refusal(gid, code="SHADOW_EVENT_KEY_DISAGREEMENT_HELD")
        if rec["decision"] is not None:
            if dk is None: raise Refusal(gid, code="SHADOW_EVENT_ORIGINAL_KEY_MISSING_HELD")
            return dk
        if dk is not None: raise Refusal(gid, code="SHADOW_EVENT_GATE_MALFORMED")                          # a key-bearing decision field without a decision
        if rec["state"] == "ACTIVE":
            if ck is None: raise Refusal(gid, code="SHADOW_EVENT_ORIGINAL_KEY_MISSING_HELD")
            return ck
        return None
    def _adopt(self, gid, out, key):
        """Evidence of `out` ALREADY EXISTS in a store (landed effect, any attempt): bind the SAME disposition to the shared decision. It never authorizes a NEW effect, so it needs no ownership; a different decision is a conflict."""
        try: rec = self._gate.adopt(gid, out, key)
        except Exception: raise Refusal(gid, code="SHADOW_EVENT_DECISION_UNKNOWN")
        if rec != out: raise Refusal(gid, code="SHADOW_TERMINAL_CONFLICT")
    def _own_fresh(self, gid, tok, key):
        """No evidence of any effect exists: take exclusive ownership for THIS ATTEMPT (unique token per invocation, not the worker id) BEFORE any model/sink/terminal effect. Same worker id, another attempt, or an unknown/abandoned prior attempt = HELD."""
        owner, dec, acquired = self._claim(gid, tok, key)
        if dec is not None: raise Refusal(gid, code="SHADOW_EVENT_DECISION_NOT_EVIDENCED")                 # decided but the evidence is unreadable/absent: never recomputed
        if not (acquired and owner == tok): raise Refusal(gid, code="SHADOW_EVENT_OWNED_ELSEWHERE")        # only an ACQUISITION receipt owns; an echoed (replayed) owner token is not one
    def _bind(self, gid, tok, gen):
        try: self._gate.bind_generation(gid, tok, gen)
        except Exception: raise Refusal(gid, code="SHADOW_EVENT_BIND_UNKNOWN")                             # no effect yet: a clean refusal (release attempted)
    def _bind_record(self, gid, eid):
        """ONE prediction-record id -> ONE logical slot across workers AND fresh ledgers, through the shared conditional authority, BEFORE any model/sink/terminal effect. A different slot already holding the id is a clean refusal (no effect attempted); an unreadable result is unknown (also pre-effect). The binding is never released."""
        try: owner = self._gate.bind_record(eid, gid)
        except Exception: raise Refusal(eid, code="SHADOW_EVENT_ID_BINDING_UNKNOWN")
        if owner != gid: raise Refusal(eid, code="SHADOW_EVENT_ID_CONFLICT")
    def _check_bound(self, gid, eid):
        """Landed evidence for `eid` may be adopted by slot `gid` only if the shared authority says `eid` belongs to `gid`. Missing binding (legacy / never bound) or another slot's binding: HELD, nothing adopted, nothing guessed, nothing created."""
        try: owner = self._gate.record_slot(eid)
        except Exception: raise Refusal(eid, code="SHADOW_EVENT_ID_BINDING_UNKNOWN")
        if owner is None: raise Refusal(eid, code="SHADOW_EVENT_ID_BINDING_MISSING_HELD")
        if owner != gid: raise Refusal(eid, code="SHADOW_EVENT_ID_CONFLICT")
        try: n = self._gate.record_namespace(eid); cur = self._gate.namespace_ref()
        except Exception: raise Refusal(eid, code="SHADOW_EVENT_ID_BINDING_UNKNOWN")
        if n is None: raise Refusal(eid, code="SHADOW_EVENT_ID_NAMESPACE_PROVENANCE_UNAVAILABLE_HELD")           # the namespace under which the id was bound is unknown: hold, never guess
        if cur != n: raise Refusal(eid, code="SHADOW_EVENT_CHANNEL_NAMESPACE_MISMATCH_HELD")
        self._channels_present(n)                                                                                # RECOVERY: the evidence channels must be the namespace the binding was made under (channel provenance only; today's lifecycle/eligibility is NOT consulted and no outcome is rewritten)
    def _need_namespace(self):
        """An EMPTY readback proves nothing about old, unbound history. A fresh effect path is allowed only when (1) the gate was attested QUALIFIED for an opaque namespace ref and (2) the sink AND the terminal store each PRESENT that same ref (`attested_namespace()`). What code checks: presence and equality of the three opaque refs on every fresh path, before any claim/binding/model/effect. What code cannot check (provider/owner assertions, see `qualify_isolated`): that a store's presented ref is truthful, that the namespace was empty or quiescent, that the listing was complete. A missing accessor or any mismatch (sink-only, terminal-only or pair substitution) is HELD. No migration, freshness proof, adoption of unbound legacy evidence or takeover is invented."""
        try: ref = self._gate.namespace_ref()
        except Exception: raise Refusal("namespace", code="SHADOW_EVENT_ID_BINDING_UNKNOWN")
        if not (isinstance(ref, str) and ref): raise Refusal("namespace", code="SHADOW_EVENT_ID_NAMESPACE_UNQUALIFIED_HELD")
        self._channels_present(ref)
    def _channels_present(self, ref):
        for name, ch in (("sink", self._sink), ("terminal_store", self._term)):
            if ch is None: continue                                                                              # an absent terminal store is refused by its own hold (SHADOW_TERMINAL_STORE_HELD) before any effect
            fn = getattr(ch, "attested_namespace", None)
            if not callable(fn): raise Refusal(name, code="SHADOW_EVENT_CHANNEL_NAMESPACE_UNATTESTED_HELD")
            try: got = fn()
            except Exception: raise Refusal(name, code="SHADOW_EVENT_ID_BINDING_UNKNOWN")
            if got != ref: raise Refusal(name, code="SHADOW_EVENT_CHANNEL_NAMESPACE_MISMATCH_HELD")
    def _release(self, gid, tok):
        try: self._gate.release(gid, tok)
        except Exception: return False                                                                     # a release that fails leaves the claim HELD (fail-closed)
        return True
    def _finalize(self, k, t, eid, out, detail, tok, ctx):
        """Non-PUBLISHED terminal: EVERY ledger constraint is validated (read-only) BEFORE the terminal-store effect (R51 duty extended to the store), then store, then ledger."""
        self._l.check_record(k, t, eid, out, detail, tok); self._terminal_commit(k, t, eid, out, detail, ctx); self._decide(_gid(k, t), tok, out); self._l.record(k, t, eid, out, detail, tok); return out
    def _recover_terminal(self, k, t, eid):
        """A non-PUBLISHED terminal already in the supplied store is recorded and returned with NO model/sink effect; an unreadable store is UNKNOWN (never 'no terminal')."""
        if self._term is None: raise Refusal("terminal_store", code="SHADOW_TERMINAL_STORE_HELD")          # no store = an earlier non-PUBLISHED terminal is UNKNOWABLE, never proof that none exists: held before any model/publication effect
        try: got = self._term.readback(eid)
        except Exception: raise Refusal(eid, code="SHADOW_TERMINAL_OUTCOME_UNKNOWN")
        if got is None: return None
        if not (type(got) is tuple and len(got) == 2 and got[0] in ("MODEL_ABSTAINED", "LIFECYCLE_FENCED") and type(got[1]) is str): raise Refusal(eid, code="SHADOW_TERMINAL_STORE_MALFORMED")
        return got
    def _recover(self, logical_key, trigger_id):
        """READ-ONLY re-evidence of one slot against the CURRENT authoritative original key: landed PUBLISHED evidence or a durable non-publication terminal is adopted through the strict checks (original-key binding, shared id binding, namespace, payload hash, two-terminal conflict, complete-row
        ledger record). Never calls the model, never writes the sink/terminal store, never claims, never retries. -> (adopted outcome | None when NOTHING is evidenced (absent evidence is not a decision), the original key read NOW (or the derived key on a fresh slot), whether it was bound). Raises Refusal on unreadable/malformed/conflicting evidence (fail-closed)."""
        slot = (logical_key, trigger_id)
        rk = self._recorded_key(_gid(logical_key, trigger_id))                                             # the logical slot (s18/s32.C) is read FIRST; the current id derivation is NOT consulted when an original key is recorded
        bound = rk is not None; eid = rk if bound else self._eid(logical_key, trigger_id)               # s28.D record key may differ with the generation; a new key is derived only on the fresh / released-clean path
        st, got = self._readback(eid)                                                                      # R52: HISTORICAL publication is resolved BEFORE the current fence is consulted: a committed event (earlier unknown outcome, restart, fresh ledger) is recorded PUBLISHED and never re-decided from today's fence (the fence is current lifecycle state, annotated separately, not a rewrite of what was durably published, p323/324/327)
        if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # an unresolved receipt is neither "published" nor "never published": it cannot be FENCED either
        if got is not None:
            self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", ADOPT)                                # read-only ledger constraints first (e.g. a shared global event id is a conflict, not an adoption)
            if not bound: raise Refusal(eid, code="SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD")                 # landed evidence with NO original-key binding (no record, or a released claim) is foreign/ambiguous: held, never adopted
            self._check_bound(_gid(logical_key, trigger_id), eid)
            if self._recover_terminal(logical_key, trigger_id, eid) is not None: raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")          # s32.C: two different terminals for one logical event
            pend = self._pending.get(slot)
            if pend is not None and pend[1] != _h(got): raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")
            self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", ADOPT); self._adopt(_gid(logical_key, trigger_id), "PUBLISHED", eid); self._l.record(logical_key, trigger_id, eid, "PUBLISHED", "", ADOPT); self._pending.pop(slot, None); return "PUBLISHED", eid, bound
        prior = self._recover_terminal(logical_key, trigger_id, eid)
        if prior is not None:
            self._l.check_record(logical_key, trigger_id, eid, prior[0], prior[1], ADOPT)
            if not bound: raise Refusal(eid, code="SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD")
            self._check_bound(_gid(logical_key, trigger_id), eid)
        if prior is not None:                                                                              # s32.C: ONE terminal per logical event survives a fresh ledger; a PUBLISHED sink record for the same id is a two-terminal conflict
            self._l.check_record(logical_key, trigger_id, eid, prior[0], prior[1], ADOPT); self._adopt(_gid(logical_key, trigger_id), prior[0], eid); self._l.record(logical_key, trigger_id, eid, prior[0], prior[1], ADOPT); return prior[0], eid, bound
        return None, eid, bound
    def trigger(self, logical_key, trigger_id):
        self._need(); slot = (logical_key, trigger_id)
        kind, cur = self._l.slot_state(logical_key, trigger_id)                                           # ledger-owned, locked, detached snapshot (no access to the mutable maps)
        if kind == "ABSENT": raise Refusal("%s/%s" % slot, code="SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")
        if kind == "TERMINAL": return cur[1]                                                                 # terminal exists: a retry calls neither model nor sink
        out, eid, bound = self._recover(logical_key, trigger_id)
        if out is not None: return out
        self._need_namespace()
        gid = _gid(logical_key, trigger_id); tok = "%s#%s#%s" % (self._wid, self._aid(), uuid.uuid4().hex)   # capability MINTED INTERNALLY per invocation: neither the worker id nor a caller label is ever an acquisition
        try: self._own_fresh(gid, tok, eid)
        except Refusal as e:
            if e.code != "SHADOW_EVENT_DECISION_NOT_EVIDENCED": raise
            out, _, _ = self._recover(logical_key, trigger_id)                                                  # R57: the shared decision became visible AFTER our earlier empty observation (a writer committed, decided and recorded in between): ONE bounded read-only re-evidence against the CURRENT original key through the same strict checks; no model, no write, no takeover, no loop
            if out is None: raise                                                                               # decided but the evidence is still absent: never recomputed, never trusted on the decision string alone
            return out
        ctx = {"eff": False}                                                    # cross-disposition AND cross-attempt exclusivity: first CAS claim wins; nothing below runs for a loser
        try:
            self._bind_record(gid, eid)                                                                     # still pre-effect: a loser of the id arbitration is released clean and runs no model/sink/terminal
            return self._owned(logical_key, trigger_id, eid, slot, gid, tok, ctx)
        except BaseException as e:
            if not ctx["eff"] and not (isinstance(e, Refusal) and e.code in _KEEP_HELD):
                if self._release(gid, tok) and ctx.get("prov"): self._l.discard_provisional(slot[0], slot[1], ctx["prov"], tok)      # R57: a CLEAN pre-effect exit leaves no durable trace, so the same-process view must not keep a marker a fresh ledger would not have
            raise
    def _owned(self, logical_key, trigger_id, eid, slot, gid, tok, ctx):
        if self._fenced(logical_key, trigger_id): return self._finalize(logical_key, trigger_id, eid, "LIFECYCLE_FENCED", "", tok, ctx)          # genuine fence BEFORE any first commit: no model, no sink write
        gen = self._eligible(logical_key, trigger_id, eid); self._bind(gid, tok, gen); model = self._model_for(eid, gen)                                                       # s31.B/s32.A: no model call unless historical eligibility is proven
        verdict = model.run(slot)
        if not (isinstance(verdict, tuple) and len(verdict) == 2 and verdict[0] in ("PUBLISH", "ABSTAIN")): raise Refusal("model", code="SHADOW_MODEL_VERDICT_MALFORMED")
        if verdict[0] == "ABSTAIN":
            self._l.provisional_abstain(logical_key, trigger_id, eid, tok); ctx["prov"] = eid
            out = "LIFECYCLE_FENCED" if self._fenced(logical_key, trigger_id) else "MODEL_ABSTAINED"
            return self._finalize(logical_key, trigger_id, eid, out, str(verdict[1]), tok, ctx)
        if self._fenced(logical_key, trigger_id): return self._finalize(logical_key, trigger_id, eid, "LIFECYCLE_FENCED", "", tok, ctx)          # fence after compute, before the commit
        self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", tok)                           # R51: every ledger constraint is known BEFORE the side effect (sealed key, global event id, provisional, terminal)
        h = _h(verdict[1]); self._pending[slot] = (eid, h)
        ctx["eff"] = True
        try: self._sink.commit(eid, verdict[1])                                                            # commit FIRST; PUBLISHED is recorded only after it is known to have landed
        except Exception:
            st, got = self._readback(eid)
            if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # slot stays UNKNOWN (pending kept)
            if got is None: raise                                                                              # absent NOW is not final non-commit: a pending write may still land; the claim stays HELD
            if _h(got) != h: raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")
        self._decide(gid, tok, "PUBLISHED"); self._l.record(logical_key, trigger_id, eid, "PUBLISHED", "", tok); self._pending.pop(slot, None); return "PUBLISHED"
