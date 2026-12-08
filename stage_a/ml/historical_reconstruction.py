"""A07 Step 2 (MASTER duty ML Core V1.16 p313 (both proofs, no current-generation fallback) and p361 (test families), p309-311; historical detail p541, p548-553, p1589, p1637-1650 is cited as supporting text only, its explicit incorporation per p459 is a Manager decision; Manager comment 7505844400): the CALLER-side step that turns the journal-backed historical-eligibility DECISION (tracker.historical_eligibility.Decision, produced over the lifecycle journal by tracker.lifecycle_eligibility) into the two proof tokens the registry reconstruction requires, so a redelivered / resumed / backlog event is reconstructed ONLY through the registry and never resolved against the currently authoritative generation.
What this owns: the exact, fail-closed mapping Decision -> (CURRENT_READ_FRESHNESS, HISTORICAL_SLICE_COMPLETENESS) and the single call to `GenerationRegistry.reconstruct_for_event`. Nothing else: it selects no generation, has no `latest/current` option, publishes nothing, and its result is never AUTHORITATIVE (the registry keeps it a CANDIDATE: the lifecycle closure producer and the operational carrier are source-owned and unbound).
Mapping (fail closed): READY => PASS/PASS. A freshness reason (CURRENT_READ_FRESHNESS_FAIL, INDEX_BASIS_*, NO_LEDGER_ENTRIES, LIFECYCLE_*) => freshness FAIL; a slice reason (HISTORICAL_SLICE_COMPLETENESS_FAIL*, closure producer unbound) => slice FAIL; an EPOCH_* reason (epoch not recorded / after the basis) cannot be attributed to either proof and fails BOTH (review 7506404138); only the two governed no-eligible reasons (NO_ELIGIBLE_GENERATION / AMBIGUOUS_ELIGIBLE_GENERATIONS) leave both proofs PASS (the registry then answers MISSED / NOT_PROVABLY_RECONSTRUCTABLE); ANY other reason, or READY carrying reasons, or a non-Decision, fails BOTH proofs. MISSED versus QUARANTINED is not source-defined and stays the registry's typed HELD value."""
from ..errors import Refusal
from ..tracker import historical_eligibility as H
from ..tracker import lifecycle_eligibility as LE

_FRESH = ("CURRENT_READ_FRESHNESS_FAIL", "INDEX_BASIS_", "NO_LEDGER_ENTRIES", "LIFECYCLE_")
_SLICE = ("HISTORICAL_SLICE_COMPLETENESS_FAIL",)
_NO_ELIGIBLE = ("NO_ELIGIBLE_GENERATION", "AMBIGUOUS_ELIGIBLE_GENERATIONS")

def proof_tokens(decision):
    if type(decision) is not H.Decision or type(decision.reasons) is not tuple or not all(type(r) is str for r in decision.reasons): return "FAIL", "FAIL"
    rs = decision.reasons
    if decision.status == H.READY: return ("PASS", "PASS") if not rs else ("FAIL", "FAIL")
    if decision.status != H.MISSED: return "FAIL", "FAIL"
    fresh = "FAIL" if any(r.startswith(_FRESH) for r in rs) else "PASS"
    sl = "FAIL" if any(r.startswith(_SLICE) or r == LE.CLOSURE_HELD for r in rs) else "PASS"
    if any(not (r.startswith(_FRESH) or r.startswith(_SLICE) or r == LE.CLOSURE_HELD or r in _NO_ELIGIBLE) for r in rs): return "FAIL", "FAIL"
    return fresh, sl

def reconstruct_redelivered(registry, event, decision):
    """The ONLY redelivery/resume/backlog resolution path: the original governed decision from the registry, under both proofs; never the current generation."""
    if not callable(getattr(registry, "reconstruct_for_event", None)): raise Refusal("registry", code="ML_HISTORICAL_RECONSTRUCTION_REGISTRY_REQUIRED")
    fresh, sl = proof_tokens(decision)
    return registry.reconstruct_for_event(event, fresh, sl)
