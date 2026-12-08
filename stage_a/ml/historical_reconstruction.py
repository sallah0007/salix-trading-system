"""A07 Step 2 (MASTER duty ML Core V1.16 p313 (both proofs, no current-generation fallback) and p361 (test families), p309-311; historical detail p541, p548-553, p1589, p1637-1650 is cited as supporting text only, its explicit incorporation per p459 is a Manager decision; Manager comment 7505844400): the CALLER-side step that turns the journal-backed historical-eligibility DECISION (tracker.historical_eligibility.Decision, produced over the lifecycle journal by tracker.lifecycle_eligibility) into the two proof tokens the registry reconstruction requires, so a redelivered / resumed / backlog event is reconstructed ONLY through the registry and never resolved against the currently authoritative generation.
What this owns: the exact, fail-closed mapping Decision -> (CURRENT_READ_FRESHNESS, HISTORICAL_SLICE_COMPLETENESS) and the single call to `GenerationRegistry.reconstruct_for_event`. Nothing else: it selects no generation, has no `latest/current` option, publishes nothing, and its result is never AUTHORITATIVE (the registry keeps it a CANDIDATE: the lifecycle closure producer and the operational carrier are source-owned and unbound).
Mapping (fail closed): READY => PASS/PASS. A freshness reason (CURRENT_READ_FRESHNESS_FAIL, INDEX_BASIS_*, NO_LEDGER_ENTRIES, LIFECYCLE_*) => freshness FAIL; a slice reason (HISTORICAL_SLICE_COMPLETENESS_FAIL*, closure producer unbound) => slice FAIL; an EPOCH_* reason (epoch not recorded / after the basis) cannot be attributed to either proof and fails BOTH (review 7506404138); only the two governed no-eligible reasons (NO_ELIGIBLE_GENERATION / AMBIGUOUS_ELIGIBLE_GENERATIONS) leave both proofs PASS (the registry then answers MISSED / NOT_PROVABLY_RECONSTRUCTABLE); ANY other reason, or READY carrying reasons, or a non-Decision, fails BOTH proofs. MISSED versus QUARANTINED is not source-defined and stays the registry's typed HELD value.

Handoff binding (Manager checkpoint-3 review 7506950729; ML Core V1.16 master duty p310/p313: same-snapshot request, reconstruction only from authoritative lifecycle history): the journal decision is minted ONLY by `decide_redelivered(journal, event, ...)` for ONE event (event time is derived from the event, never supplied) and travels as a `BoundDecision` carrying that event. `reconstruct_redelivered` refuses a decision bound to another event/scope and never lets the registry select a generation of its own: a journal NO_ELIGIBLE/AMBIGUOUS/malformed decision issues NO candidate even if the registry holds one local candidate; a journal READY generation must be the SAME generation the registry reconstructs, else HELD. Proof completeness (tokens) is distinguished from eligibility (generation). The exact production carrier and caller remain with the ML source/operating roles.
"""
from dataclasses import dataclass
from ..errors import Refusal
from ..tracker import historical_eligibility as H
from ..tracker import lifecycle_eligibility as LE
from . import generation_lifecycle as GL

_FRESH = ("CURRENT_READ_FRESHNESS_FAIL", "INDEX_BASIS_", "NO_LEDGER_ENTRIES", "LIFECYCLE_")
_SLICE = ("HISTORICAL_SLICE_COMPLETENESS_FAIL",)
_NO_ELIGIBLE = ("NO_ELIGIBLE_GENERATION", "AMBIGUOUS_ELIGIBLE_GENERATIONS")

@dataclass(frozen=True)
class BoundDecision:
    event: object; event_time: int; decision: object; _mint: object = None
_MINT = object()
def _event_time(event):
    if not isinstance(event, GL.EventIdentity) or type(event.forecast_ts) is not int or type(event.knowledge_boundary) is not int or not isinstance(event.instrument_id, str) or not event.instrument_id: raise Refusal("event identity", code="ML_EVENT_IDENTITY_INCOMPLETE")
    return min(event.forecast_ts, event.knowledge_boundary)
def decide_redelivered(journal, event, **kw):
    """The only mint of a BoundDecision: the real journal-backed decision for exactly this event's causal time."""
    if "event_time" in kw: raise Refusal("event_time", code="ML_HISTORICAL_EVENT_TIME_IS_DERIVED_FROM_THE_EVENT")
    t = _event_time(event); return BoundDecision(event, t, LE.reconstruct(journal, event_time=t, **kw), _MINT)

def proof_tokens(decision):
    if type(decision) is not H.Decision or type(decision.reasons) is not tuple or not all(type(r) is str for r in decision.reasons) or type(decision.generation_id) is not str: return "FAIL", "FAIL"
    rs = decision.reasons
    if decision.status == H.READY: return ("PASS", "PASS") if not rs and decision.generation_id else ("FAIL", "FAIL")
    if decision.status != H.MISSED or not rs or decision.generation_id: return "FAIL", "FAIL"
    fresh = "FAIL" if any(r.startswith(_FRESH) for r in rs) else "PASS"
    sl = "FAIL" if any(r.startswith(_SLICE) or r == LE.CLOSURE_HELD for r in rs) else "PASS"
    if any(not (r.startswith(_FRESH) or r.startswith(_SLICE) or r == LE.CLOSURE_HELD or r in _NO_ELIGIBLE) for r in rs): return "FAIL", "FAIL"
    if any(r in _NO_ELIGIBLE for r in rs) and len(rs) != 1: return "FAIL", "FAIL"
    return fresh, sl

def _held(why): return GL.Reconstruction(GL.HELD_MISSED_OR_QUARANTINED, None, why)
def reconstruct_redelivered(registry, event, bound):
    """The ONLY redelivery/resume/backlog resolution path: the original governed decision, under both proofs, bound to this event and to ONE generation; never the current generation, never a registry-chosen one."""
    if not callable(getattr(registry, "reconstruct_for_event", None)): raise Refusal("registry", code="ML_HISTORICAL_RECONSTRUCTION_REGISTRY_REQUIRED")
    if type(bound) is not BoundDecision or bound._mint is not _MINT: return _held("DECISION_NOT_BOUND_TO_AN_EVENT")
    if bound.event != event or bound.event_time != _event_time(event): return _held("DECISION_BOUND_TO_A_DIFFERENT_EVENT_OR_SCOPE")
    d = bound.decision; fresh, sl = proof_tokens(d)
    if (fresh, sl) != ("PASS", "PASS"): return _held("CURRENT_READ_FRESHNESS_AND_HISTORICAL_SLICE_COMPLETENESS_NOT_BOTH_PASS")
    if d.status == H.MISSED:      # proofs hold and the journal proves there is NO single eligible generation: no candidate may be issued from registry-local state
        return GL.Reconstruction(GL.MISSED if d.reasons == ("NO_ELIGIBLE_GENERATION",) else GL.NOT_PROVABLY_RECONSTRUCTABLE, None, d.reasons[0])
    x = registry.reconstruct_for_event(event, fresh, sl)
    if x.outcome != GL.RECONSTRUCTED_CANDIDATE: return _held("JOURNAL_AND_REGISTRY_GENERATION_DISAGREE")
    m = registry.manifest_of(x.manifest_id) if callable(getattr(registry, "manifest_of", None)) else None      # ML Core p310 binds MANIFEST_ID and GENERATION_ID separately: the manifest id is NOT the generation id
    if m is None or getattr(m, "manifest_id", None) != x.manifest_id or type(getattr(m, "generation_id", None)) is not str or m.generation_id != d.generation_id: return _held("JOURNAL_AND_REGISTRY_GENERATION_DISAGREE")      # compare the manifest's OWN immutable generation_id with the journal-selected generation; no governed identity relation exists in source to map otherwise
    return x
