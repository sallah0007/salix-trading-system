"""R78 CANDIDATE-ONLY artifact binding for the strict scalar path. Sources (Coder reading, this pass): Parent V1.2 overlay section 2 (programs, step/projection/invariant/Health programs and resource-ceiling records are governed artifacts referenced ONLY by typed REF + immutable content hash/version; no separate registry; admission/currentness through the existing governed intake/currentness principles), section 3 (opcode exactness), section 25 (every program ref binds immutable content identity/hash; the operator-set version is bound exactly) and Typed Annex V1.2 overlay B/C (REF + exact hash/version mandatory; no second registry).
This module invents NO governed id, numbering, hash rule, class acceptance, registry or deployment. It reuses the existing `schema.encoding.Ref` and the discipline of `tracker.typed_program_runtime._program` (the echoed ref must be the requested one; a pinned target hash must equal the resolved identity; the same resolver is asked again at use). The resolver is a SUPPLIED port; the identity bytes are the resolver owner's assertion: the HASH RULE for program bytes is UNSETTLED in the sources read and is therefore NOT recomputed here (reported as `UNBOUND_SOURCE_VALUE`). What IS bound: the exact canonical bytes, byte for byte, that the resolver returns for the ref are the bytes certified and evaluated. Candidate; unadopted; unqualified."""
from dataclasses import dataclass
from ..errors import Refusal
from ..schema.encoding import Ref
from ..composer.expression import ceilings as DC

def _bad(d, c): raise Refusal(str(d)[:80], code=c)

@dataclass(frozen=True)
class ResolvedProgramArtifact:
    """What a SUPPLIED resolver answers for a program ref: the echoed ref fields, the identity bytes it asserts, the canonical program bytes, its currentness/revocation, and the resource-ceiling identity/values and operator-set version it holds for the artifact. Exact types are checked by `check_resolved`."""
    ref_type: str; target_id: bytes; target_version: bytes; identity: bytes; program_bytes: bytes; current: bool; revoked: bool; ceiling_ref: str; ceiling_values: dict; operator_set_version: str

def check_ref(ref):
    if type(ref) is not Ref or type(ref.ref_type) is not str or not ref.ref_type or type(ref.target_id) is not bytes or not ref.target_id or type(ref.target_version) is not bytes or not ref.target_version: _bad("ref", "CAND_BOUND_PROGRAM_REF_INVALID")
    if type(ref.target_hash) is not bytes or len(ref.target_hash) != 32: _bad("hash", "CAND_BOUND_PROGRAM_REF_NOT_PINNED")             # REF + exact hash/version is mandatory

def check_resolved(got, ref):
    if type(got) is not ResolvedProgramArtifact: _bad(type(got).__name__, "CAND_BOUND_RESOLVED_MALFORMED")
    if (type(got.identity) is not bytes or len(got.identity) != 32 or type(got.program_bytes) is not bytes or type(got.current) is not bool or type(got.revoked) is not bool
            or type(got.ceiling_ref) is not str or type(got.operator_set_version) is not str or not got.operator_set_version or type(got.ceiling_values) is not dict
            or any(type(k) is not str or type(v) is not int for k, v in got.ceiling_values.items())): _bad("types", "CAND_BOUND_RESOLVED_MALFORMED")
    if (got.ref_type, got.target_id, got.target_version) != (ref.ref_type, ref.target_id, ref.target_version): _bad("echo", "CAND_BOUND_RESOLVED_REF_MISMATCH")
    if got.identity != ref.target_hash: _bad("hash", "CAND_BOUND_HASH_MISMATCH")
    if got.revoked is not False: _bad("revoked", "CAND_BOUND_ARTIFACT_REVOKED")
    if got.current is not True: _bad("current", "CAND_BOUND_ARTIFACT_NOT_CURRENT")
    return got

def resolve(resolver, ref):
    try: got = resolver(ref)
    except Refusal: raise
    except Exception as e: _bad(type(e).__name__, "CAND_BOUND_RESOLVER_RAISED")
    return check_resolved(got, ref)

def bind(resolver, ref, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl):
    """Resolve once and bind EVERYTHING to the supplied actual values; returns the detached resolved snapshot. Order: ref shape, declaration PROGRAM_REF, resolver, echo/hash/revocation/currentness, bytes, ceiling identity and values, operator-set version."""
    check_ref(ref)
    if not callable(resolver): _bad("resolver", "CAND_BOUND_RESOLVER_MISSING")
    if type(operator_set_version) is not str or not operator_set_version: _bad("operator_set_version", "CAND_BOUND_OPERATOR_SET_VERSION_REQUIRED")
    if type(decl) is not dict or type(decl.get("PROGRAM_REF")) is not str or decl["PROGRAM_REF"].encode("utf-8") != ref.target_id: _bad("PROGRAM_REF", "CAND_BOUND_DECLARATION_PROGRAM_REF_DIFFERS")      # candidate convention (unadopted): the declaration's PROGRAM_REF text is the REF target id as UTF-8
    got = resolve(resolver, ref)
    if got.program_bytes != program_bytes: _bad("bytes", "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED")
    if got.ceiling_ref != ceiling_ref: _bad("ceiling_ref", "CAND_BOUND_CEILING_REF_DIFFERS")
    if got.ceiling_values != ceiling_values or {k: type(v) for k, v in got.ceiling_values.items()} != {k: type(v) for k, v in ceiling_values.items()}: _bad("ceiling_values", "CAND_BOUND_CEILING_VALUES_DIFFER")
    if got.operator_set_version != operator_set_version: _bad("operator_set_version", "CAND_BOUND_OPERATOR_SET_VERSION_DIFFERS")
    return got

def same_at_use(resolver, ref, first):
    """Currentness at USE (the `_same` discipline of typed_program_runtime): the resolver is asked again immediately before evaluation; a changed identity, bytes, ceilings, operator-set version, or a revoked/not-current answer refuses."""
    now = resolve(resolver, ref)
    if (now.identity, now.program_bytes, now.ceiling_ref, now.ceiling_values, now.operator_set_version) != (first.identity, first.program_bytes, first.ceiling_ref, first.ceiling_values, first.operator_set_version): _bad("changed", "CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE")
    return now
