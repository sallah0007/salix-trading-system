"""Non-transitive speculation (Annex V1.2 §A; Q21). Effective speculative depth > 1 over the dependency closure fails
closed BEFORE a candidate exists."""
from dataclasses import dataclass
from typing import Tuple
from ..errors import Refusal

CANONICAL_ONLY, ONE_HOP = "CANONICAL_ONLY", "ONE_HOP_NON_SPECULATIVE_SOURCE_STAGE"

@dataclass(frozen=True)
class StagedCandidate:
    candidate_id: str
    input_speculation_class: str
    transitive_speculation_depth: int
    staged_inputs: Tuple[str, ...] = ()        # ids of staged candidates used as inputs
    all_content_inputs_publishable: bool = True

def admit(candidate: StagedCandidate, known: dict):
    """known: candidate_id -> StagedCandidate (already admitted). Raises Refusal; returns candidate."""
    c = candidate
    if type(c) is not StagedCandidate or type(c.candidate_id) is not str or not c.candidate_id or type(c.input_speculation_class) is not str or type(c.transitive_speculation_depth) is not int \
            or type(c.staged_inputs) is not tuple or any(type(x) is not str or not x for x in c.staged_inputs) or type(c.all_content_inputs_publishable) is not bool:
        raise Refusal("malformed staged candidate", code="STAGED_CANDIDATE_MALFORMED")               # R56: exact types (a bool depth, a list/str inputs or a non-bool flag is a contradiction, never coerced)
    if c.transitive_speculation_depth not in (0, 1):
        raise Refusal("depth must be 0 or 1", code="DEPTH_OUT_OF_RANGE")
    if c.input_speculation_class not in (CANONICAL_ONLY, ONE_HOP):
        raise Refusal(c.input_speculation_class, code="UNKNOWN_SPECULATION_CLASS")
    if c.input_speculation_class == CANONICAL_ONLY and c.staged_inputs:
        raise Refusal("CANONICAL_ONLY cannot reference staged inputs", code="STAGED_INPUT_UNDECLARED")
    if c.input_speculation_class == ONE_HOP and not c.staged_inputs:
        raise Refusal("ONE_HOP without a staged input", code="ONE_HOP_NO_INPUT")
    if c.input_speculation_class == ONE_HOP and len(c.staged_inputs) != 1:
        raise Refusal("ONE_HOP names %d staged sources" % len(c.staged_inputs), code="ONE_HOP_NOT_EXACTLY_ONE_STAGED_SOURCE")        # Parent p25: ONE non-speculative staged candidate (no resource/state counting invented)
    if c.input_speculation_class == CANONICAL_ONLY and not c.all_content_inputs_publishable:
        raise Refusal(c.candidate_id, code="CANDIDATE_CONTENT_INPUTS_NOT_PUBLISHABLE")                       # a CANONICAL_ONLY candidate has no staged input, so the flag False is self-contradictory; never rewritten to true. For ONE_HOP the flag has NO governing carrier meaning here (Parent p23-25 / Annex p27 permit ONE non-canonical staged input); only the SOURCE's own flag/depth0 is enforced below
    for sid in c.staged_inputs:
        src = known.get(sid)
        if src is None:
            raise Refusal(sid, code="STAGED_INPUT_UNKNOWN")           # fail closed on the unread
        if src.transitive_speculation_depth != 0 or not src.all_content_inputs_publishable:
            raise Refusal(sid, code="SPECULATIVE_SOURCE_NOT_ELIGIBLE")
    if c.staged_inputs and c.transitive_speculation_depth != 1:
        raise Refusal("a candidate consuming a staged input is itself depth 1", code="DEPTH_UNDERSTATED")
    if c.candidate_id in known:
        raise Refusal(c.candidate_id, code="DUPLICATE_CANDIDATE")
    return c

def effective_depth(candidate_id, known):
    """Independent recomputation over the closure (cycle-safe): used to cross-check declared depth."""
    seen = set()
    def go(i):
        if i in seen: raise Refusal(i, code="CYCLE")
        seen.add(i)
        c = known[i]
        d = max([go(s) for s in c.staged_inputs], default=-1) + 1 if c.staged_inputs else 0
        seen.discard(i)
        return d
    return go(candidate_id)

def directly_dependent(failed_id, known):
    """Parent V1.2 s1: 'Rejected/failed speculative input invalidates only directly dependent staged work PROVEN BY LINEAGE; it does not authorize recursive speculative fan-out.'
    Returns the sorted tuple of candidate ids whose OWN declared `staged_inputs` name `failed_id` - ONE hop, never transitive. `known` must be a dict of exact StagedCandidate values keyed by their own id; an unknown failed id is HELD (STAGED_INPUT_UNKNOWN), a malformed entry is refused, and if any dependent is itself a staged source of another candidate the closure is depth > 1 (already forbidden by `admit`) and is REFUSED (SPECULATIVE_CLOSURE_DEPTH_EXCEEDED) rather than silently followed or silently truncated.
    A pure lineage read: it invalidates nothing itself and no production caller exists (the owning invalidation action/record is not defined by the source read, so none is invented)."""
    if type(failed_id) is not str or not failed_id or type(known) is not dict: raise Refusal("failed input", code="STAGED_INVALIDATION_INPUT_MALFORMED")
    for k, c in known.items():
        if type(c) is not StagedCandidate or c.candidate_id != k or type(c.staged_inputs) is not tuple or any(type(x) is not str or not x for x in c.staged_inputs): raise Refusal(str(k), code="STAGED_CANDIDATE_MALFORMED")
    if failed_id not in known: raise Refusal(failed_id, code="STAGED_INPUT_UNKNOWN")
    deps = tuple(sorted(i for i, c in known.items() if failed_id in c.staged_inputs))
    for d in deps:
        if any(d in c.staged_inputs for c in known.values()): raise Refusal(d, code="SPECULATIVE_CLOSURE_DEPTH_EXCEEDED")
    return deps
