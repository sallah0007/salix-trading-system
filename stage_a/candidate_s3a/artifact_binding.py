"""R78/R79 CANDIDATE-ONLY artifact binding for the strict scalar path. Sources (Coder reading, this pass): Parent V1.2 overlay section 2 (programs, step/projection/invariant/Health programs and resource-ceiling records are governed artifacts referenced ONLY by typed REF + immutable content hash/version; no separate registry; admission/currentness through the existing governed intake/currentness principles), section 3 (opcode exactness), section 25 (every program ref binds immutable content identity/hash; the operator-set version is bound exactly) and Typed Annex V1.2 overlay B/C (REF + exact hash/version mandatory; no second registry).
This module invents NO governed id, numbering, hash rule, class acceptance, registry or deployment. It reuses the existing `schema.encoding.Ref` and the discipline of `tracker.typed_program_runtime._program` (the echoed ref must be the requested one; a pinned target hash must equal the resolved identity; the same resolver is asked again at use). The resolver is a SUPPLIED port; the identity bytes are the resolver owner's assertion: the HASH RULE for program bytes is UNSETTLED in the sources read and is therefore NOT recomputed here (reported as `UNBOUND_SOURCE_VALUE`). What IS bound: the exact canonical bytes, byte for byte, that the resolver returns for the ref are the bytes certified and evaluated. R79: every resolver answer is copied into an immutable snapshot at validation (exact echo types, ceiling values as a sorted tuple), and the at-use read is compared with the certified snapshot, so an answer object that is mutated in place or returned twice cannot change what was certified. R79 also adds the SUPPLIED typed resource-ceiling REF binding (`bind_typed`): a pinned ceiling REF (type/id/version/hash) with its own resolver, role expectations, exact linkage to the program artifact and to the supplied values, and a second read of BOTH at use (Parent V1.2 overlay section 2 and Typed Annex V1.2 overlay C, Coder reading: typed RESOURCE_CEILING_REF with immutable hash/version, currentness and the seven bounds). Candidate; unadopted; unqualified."""
from dataclasses import dataclass
from ..errors import Refusal
from ..schema.encoding import Ref
from ..composer.expression import ceilings as DC

def _bad(d, c): raise Refusal(str(d)[:80], code=c)
def _utf8(text, code):
    """R80: the REF target id is bytes while the declaration/ceiling names are text; text that cannot be encoded (a lone surrogate) is a controlled Refusal, never an escaping UnicodeEncodeError."""
    try: return text.encode("utf-8")
    except UnicodeEncodeError: _bad("text", code)

@dataclass(frozen=True)
class ResolvedProgramArtifact:
    """What a SUPPLIED resolver answers for a program ref: the echoed ref fields, the identity bytes it asserts, the canonical program bytes, its currentness/revocation, and the resource-ceiling identity/values and operator-set version it holds for the artifact. `ceiling_target_version`/`ceiling_identity` (R79, optional) are the program artifact's own pin of the ceiling REF it was admitted under; required on the typed path. Exact types are checked by `check_resolved`."""
    ref_type: str; target_id: bytes; target_version: bytes; identity: bytes; program_bytes: bytes; current: bool; revoked: bool; ceiling_ref: str; ceiling_values: dict; operator_set_version: str
    ceiling_target_version: object = None; ceiling_identity: object = None

@dataclass(frozen=True)
class ResolvedCeilingArtifact:
    """What a SUPPLIED ceiling resolver answers for a pinned RESOURCE_CEILING_REF: echoed ref fields, asserted identity, currentness/revocation and the seven bound values."""
    ref_type: str; target_id: bytes; target_version: bytes; identity: bytes; current: bool; revoked: bool; values: dict

@dataclass(frozen=True)
class Snap:
    """Immutable detached copy of one validated resolver answer (R79): nothing in it aliases the resolver's object."""
    kind: str; ref_type: str; target_id: bytes; target_version: bytes; identity: bytes; program_bytes: object; ceiling_ref: object; ceiling_items: tuple; operator_set_version: object; ceiling_target_version: object; ceiling_identity: object

def check_ref(ref, code="CAND_BOUND_PROGRAM_REF"):
    if type(ref) is not Ref or type(ref.ref_type) is not str or not ref.ref_type or type(ref.target_id) is not bytes or not ref.target_id or type(ref.target_version) is not bytes or not ref.target_version: _bad("ref", code + "_INVALID")
    if type(ref.target_hash) is not bytes or len(ref.target_hash) != 32: _bad("hash", code + "_NOT_PINNED")             # REF + exact hash/version is mandatory
    return Ref(ref.ref_type, ref.target_id, ref.target_version, ref.target_hash)            # detached copy of the pin

def _items(d, malformed):
    if type(d) is not dict: _bad("values", malformed)
    it = tuple(sorted(d.items(), key=lambda kv: (type(kv[0]) is not str, str(kv[0]))))        # ONE read of the container, then everything is checked on the copy
    if any(type(k) is not str or type(v) is not int for k, v in it) or set(k for k, _ in it) != set(DC.CEILING_KEYS): _bad("values", malformed)
    return it

def check_resolved(got, ref, kind="PROGRAM"):
    c = "CAND_BOUND_" + ("" if kind == "PROGRAM" else "CEILING_")
    mal = c + "RESOLVED_MALFORMED"
    if type(got) is not (ResolvedProgramArtifact if kind == "PROGRAM" else ResolvedCeilingArtifact): _bad(type(got).__name__, mal)
    rt, tid, tv, ident, cur, rev = got.ref_type, got.target_id, got.target_version, got.identity, got.current, got.revoked          # each attribute read once
    if type(rt) is not str or type(tid) is not bytes or type(tv) is not bytes or type(ident) is not bytes or len(ident) != 32 or type(cur) is not bool or type(rev) is not bool: _bad("types", mal)         # echoes are exact types on EVERY read (a bytearray never equals-by-value past this line)
    if kind == "PROGRAM":
        pb, cr, osv, cv, ctv, ci = got.program_bytes, got.ceiling_ref, got.operator_set_version, got.ceiling_values, got.ceiling_target_version, got.ceiling_identity
        if type(pb) is not bytes or type(cr) is not str or type(osv) is not str or not osv or (ctv is not None and type(ctv) is not bytes) or (ci is not None and (type(ci) is not bytes or len(ci) != 32)): _bad("types", mal)
        items = _items(cv, mal)
    else: pb = cr = osv = ctv = ci = None; items = _items(got.values, mal)
    if (rt, tid, tv) != (ref.ref_type, ref.target_id, ref.target_version): _bad("echo", c + "RESOLVED_REF_MISMATCH")
    if ident != ref.target_hash: _bad("hash", c + "HASH_MISMATCH")
    if rev is not False: _bad("revoked", c + "ARTIFACT_REVOKED")
    if cur is not True: _bad("current", c + "ARTIFACT_NOT_CURRENT")
    return Snap(kind, rt, tid, tv, ident, pb, cr, items, osv, ctv, ci)

def resolve(resolver, ref, kind="PROGRAM"):
    try: got = resolver(ref)
    except Refusal: raise
    except Exception as e: _bad(type(e).__name__, "CAND_BOUND_" + ("" if kind == "PROGRAM" else "CEILING_") + "RESOLVER_RAISED")
    return check_resolved(got, ref, kind)

def _supplied_items(ceiling_values): return _items(ceiling_values, "CAND_BOUND_CEILING_VALUES_DIFFER")

def bind(resolver, ref, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl):
    """Resolve once and bind EVERYTHING to the supplied actual values; returns the detached immutable snapshot. Order: ref shape, declaration PROGRAM_REF, resolver, echo/hash/revocation/currentness, bytes, ceiling identity and values, operator-set version."""
    ref = check_ref(ref)
    if not callable(resolver): _bad("resolver", "CAND_BOUND_RESOLVER_MISSING")
    if type(operator_set_version) is not str or not operator_set_version: _bad("operator_set_version", "CAND_BOUND_OPERATOR_SET_VERSION_REQUIRED")
    if type(decl) is not dict or type(decl.get("PROGRAM_REF")) is not str or _utf8(decl["PROGRAM_REF"], "CAND_BOUND_TEXT_NOT_UTF8_ENCODABLE") != ref.target_id: _bad("PROGRAM_REF", "CAND_BOUND_DECLARATION_PROGRAM_REF_DIFFERS")      # candidate convention (unadopted): the declaration's PROGRAM_REF text is the REF target id as UTF-8
    got = resolve(resolver, ref)
    if got.program_bytes != program_bytes: _bad("bytes", "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED")
    if got.ceiling_ref != ceiling_ref: _bad("ceiling_ref", "CAND_BOUND_CEILING_REF_DIFFERS")
    if got.ceiling_items != _supplied_items(ceiling_values): _bad("ceiling_values", "CAND_BOUND_CEILING_VALUES_DIFFER")
    if got.operator_set_version != operator_set_version: _bad("operator_set_version", "CAND_BOUND_OPERATOR_SET_VERSION_DIFFERS")
    return got

def same_at_use(resolver, ref, first):
    """Currentness at USE (the `_same` discipline of typed_program_runtime): the resolver is asked again immediately before evaluation and the fresh, detached, re-validated answer is compared with the CERTIFIED snapshot; any change refuses."""
    now = resolve(resolver, ref, first.kind)
    if now != first: _bad("changed", "CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE" if first.kind == "PROGRAM" else "CAND_BOUND_CEILING_CHANGED_BEFORE_USE")
    return now

def bind_typed(program_resolver, program_ref, ceiling_resolver, ceiling_pin, expected_program_type, expected_ceiling_type, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl):
    """R79: bind the program artifact AND the supplied pinned RESOURCE_CEILING_REF. Role expectations are SUPPLIED types (distinct and non-empty); the program REF and the ceiling pin must each carry their own role's type. The ceiling resolution must echo/identify/version/currentness-check as exactly as the program's, the program artifact's own ceiling pin (version, identity, text) must name this exact ceiling REF, and the ceiling's seven values must equal both the supplied values and the program artifact's. Returns (program snapshot, ceiling snapshot)."""
    if type(expected_program_type) is not str or type(expected_ceiling_type) is not str or not expected_program_type or not expected_ceiling_type or expected_program_type == expected_ceiling_type: _bad("expected", "CAND_BOUND_ROLE_EXPECTATION_REQUIRED")
    pref = check_ref(program_ref); cpin = check_ref(ceiling_pin, "CAND_BOUND_CEILING_PIN")
    if pref.ref_type != expected_program_type or cpin.ref_type != expected_ceiling_type: _bad("role", "CAND_BOUND_REF_TYPE_ROLE_MISMATCH")
    if not callable(ceiling_resolver): _bad("resolver", "CAND_BOUND_CEILING_RESOLVER_MISSING")
    psnap = bind(program_resolver, pref, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl)
    if type(ceiling_ref) is not str or _utf8(ceiling_ref, "CAND_BOUND_TEXT_NOT_UTF8_ENCODABLE") != cpin.target_id: _bad("ceiling_ref", "CAND_BOUND_CEILING_PIN_DIFFERS_FROM_DECLARED_REF")          # candidate convention: the declared ceiling ref text is the pinned REF target id as UTF-8
    if (psnap.ceiling_target_version, psnap.ceiling_identity) != (cpin.target_version, cpin.target_hash): _bad("link", "CAND_BOUND_CEILING_LINK_DIFFERS")          # the program artifact's own pin of its ceiling REF
    csnap = resolve(ceiling_resolver, cpin, "CEILING")
    if csnap.ceiling_items != psnap.ceiling_items or csnap.ceiling_items != _supplied_items(ceiling_values): _bad("values", "CAND_BOUND_CEILING_VALUES_DIFFER")
    return psnap, csnap

def same_at_use_typed(program_resolver, program_ref, ceiling_resolver, ceiling_pin, psnap, csnap):
    a = same_at_use(program_resolver, program_ref, psnap); b = same_at_use(ceiling_resolver, ceiling_pin, csnap); return a, b


@dataclass(frozen=True)
class JointResolved:
    """R80: ONE answer of a SUPPLIED joint source that holds BOTH the program artifact and the resource-ceiling artifact: the two resolved artifacts, the joint source's version token and its decision sequence number. The joint source's consistency is its OWN claim (labelled, not verified here): no atomicity across unrelated authorities is claimed or invented."""
    program: object; ceiling: object; joint_version: object; decision_seq: object

@dataclass(frozen=True)
class JointSnap:
    psnap: object; csnap: object; joint_version: bytes; decision_seq: int

def _read_joint(joint_resolver, pref, cpin):
    try: got = joint_resolver(pref, cpin)
    except Refusal: raise
    except Exception as e: _bad(type(e).__name__, "CAND_JOINT_RESOLVER_RAISED")
    if type(got) is not JointResolved: _bad(type(got).__name__, "CAND_JOINT_RESOLVED_MALFORMED")
    jv, seq, prog, ceil = got.joint_version, got.decision_seq, got.program, got.ceiling                                 # each attribute read once
    if jv is None or seq is None or prog is None or ceil is None: _bad("proof", "CAND_JOINT_PROOF_MISSING_HELD")          # a missing version/sequence/artifact is HELD, never defaulted
    if type(jv) is not bytes or not jv or type(seq) is not int or seq < 0: _bad("proof", "CAND_JOINT_RESOLVED_MALFORMED")
    return jv, seq, prog, ceil

def bind_joint(joint_resolver, program_ref, ceiling_pin, expected_program_type, expected_ceiling_type, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl):
    """R80: bind from ONE joint answer. Every `bind_typed` check runs on the two artifacts of that single answer (echo, identity, version, currentness, revocation, linkage, bytes, values, operator set), plus the joint proof must be present."""
    if not callable(joint_resolver): _bad("resolver", "CAND_JOINT_RESOLVER_MISSING")
    pref = check_ref(program_ref); cpin = check_ref(ceiling_pin, "CAND_BOUND_CEILING_PIN")
    jv, seq, prog, ceil = _read_joint(joint_resolver, pref, cpin)
    psnap, csnap = bind_typed(lambda r: prog, pref, lambda r: ceil, cpin, expected_program_type, expected_ceiling_type, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl)
    return JointSnap(psnap, csnap, jv, seq)

def same_at_use_joint(joint_resolver, program_ref, ceiling_pin, first):
    """R80: the joint source is asked ONCE more immediately before evaluation; both artifacts of that single answer are re-validated (currentness/revocation) and the answer must be the certified one: same joint version, a sequence not older, equal program and ceiling snapshots. Both approvals are therefore proved as of ONE decision (the final answer)."""
    pref = check_ref(program_ref); cpin = check_ref(ceiling_pin, "CAND_BOUND_CEILING_PIN")
    jv, seq, prog, ceil = _read_joint(joint_resolver, pref, cpin)
    p = check_resolved(prog, pref, "PROGRAM"); c = check_resolved(ceil, cpin, "CEILING")
    if seq < first.decision_seq: _bad("seq", "CAND_JOINT_PROOF_STALE")
    if jv != first.joint_version or p != first.psnap or c != first.csnap: _bad("changed", "CAND_JOINT_CHANGED_BEFORE_USE")
    return JointSnap(p, c, jv, seq)
