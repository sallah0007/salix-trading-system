"""Pure candidate consistency checkers (spec 2.1, 4.1, 9.6). No I/O, no authority.

Every result carries `label`: candidate structural/synthetic consistency ONLY. A consistency pass is never acceptance, qualification or governance, and
an authority check is HELD (the official validators always refuse), so no trace here ever reports "authenticated".
"""
from dataclasses import dataclass, field
from typing import Tuple

from . import LABEL
from .objects import (Companion, ContentRequest, Envelope, EvidenceObject, OperationBinding, OperationEvidence, Package, Visibility, decode_origin_attest,
                      decode_result, delivery_digest, origin_attest, result_digest, sha, Found, Stale)
from .wire import Basis, BasisVector, CodecError, PolicyRef, Scope, token64

HELD = "HELD"
INPUT_ABSENT_HELD = "INPUT_ABSENT_HELD"


# ---------------------------------------------------------------- 4.1 basis relations
def _entries(v):
    """Legacy raw reader, kept ONLY for the unvalidated callers that predate the typed snapshot; every comparison in this module goes through `_typed_entries`."""
    if v is None: return ()
    return v.entries if isinstance(v, BasisVector) else tuple(v)

def _typed_entries(v):
    """ONE immutable snapshot of a basis vector for a relation (satisfies / fork scan): (tuple_of_exact_Basis, None), (None, "ABSENT") for None, or (None, code). Only an exact BasisVector (exact tuple/list `entries`), an exact list or an exact tuple is a vector; every entry is an exact `Basis` with exact field types. An iterator, set, dict, str, int or a stateful container is NOT_A_VECTOR and is never iterated. Order and uniqueness are NOT judged here (a conflicting duplicate is a FORK, found by the fork scan before anything else)."""
    if v is None: return None, "ABSENT"
    es = v.entries if type(v) is BasisVector else v
    if type(es) not in (tuple, list): return None, "NOT_A_VECTOR"
    es = tuple(es)
    if len(es) == 0: return None, "EMPTY"
    if not all(type(e) is Basis for e in es): return None, "FOREIGN_ENTRY"
    if not all(type(e.journal_id) is bytes and type(e.head_hash) is bytes and type(e.epoch) is int and type(e.seq) is int for e in es): return None, "MALFORMED_ENTRY_TYPE"
    if len(es) > 8: return None, "TOO_MANY_ENTRIES"          # wire bound: BasisVector carries 1..8 entries
    if not all(len(e.head_hash) == 32 and 0 <= e.epoch < 2 ** 64 and 0 <= e.seq < 2 ** 64 for e in es): return None, "ENTRY_OUT_OF_WIRE_BOUNDS"
    try:
        for e in es: token64(e.journal_id)          # the EXISTING wire profile (character set and 1..64), not a length test: b"J1\n", b"bad/journal" and NUL are not journal ids
    except CodecError: return None, "ENTRY_OUT_OF_WIRE_BOUNDS"          # the helper paths enforce the same bounds the codec does: an entry that could not be encoded is not a vector
    return es, None

def _relation_pair(act, req):
    """Typed snapshots for satisfies: (act_entries, req_entries, refusal). None is the legitimate 'no requirement' / 'no basis'."""
    q, why = _typed_entries(req)
    if why not in (None, "ABSENT"): return None, None, "req:" + why
    a, why = _typed_entries(act)
    if why not in (None, "ABSENT"): return None, None, "act:" + why
    for name, es in (("act", a), ("req", q)):
        if es is not None and not _unique_ids(es): return None, None, name + ":DUPLICATE_JOURNAL"
    return a, q, None

def _unique_ids(es): return len({e.journal_id for e in es}) == len(es)

def satisfies_checked(act, req):
    """Lower bound only: per required journal present, same epoch, act.seq >= req.seq, equal hash when equal seq. No ancestry, no provider integrity. TYPED: returns (bool, refusal). A refusal (not-a-vector, malformed entry, duplicate journal ids in either vector - never last-wins) is (False, code). No requirement (req None) is (True, None) whatever act is; a requirement with no basis is (False, None)."""
    a, q, why = _relation_pair(act, req)
    if why is not None: return False, why
    if q is None: return True, None
    if a is None: return False, None
    m = {e.journal_id: e for e in a}
    for r in q:
        e = m.get(r.journal_id)
        if e is None or e.epoch != r.epoch or e.seq < r.seq: return False, None
        if e.seq == r.seq and e.head_hash != r.head_hash: return False, None
    return True, None

def satisfies(act, req): return satisfies_checked(act, req)[0]

def _snapshot(v):
    """ONE immutable snapshot of a basis vector for an exact comparison, taken before anything is validated or compared: (tuple, None) or (None, code). Only an exact `BasisVector` (whose `entries` is an exact tuple or list), an exact list or an exact tuple is a vector; None is ABSENT; a generator/iterator, set, dict, str, int or any other container is NOT_A_VECTOR (an iterator would be consumed by the first reader and a second reader would see it empty). Nothing is caught except the explicit type test: a genuine programming error elsewhere still raises."""
    if v is None: return None, "ABSENT"
    es = v.entries if type(v) is BasisVector else v
    if type(es) not in (tuple, list): return None, "NOT_A_VECTOR"
    return tuple(es), None

def _snapshot_refusal(es):
    if len(es) == 0: return "EMPTY"
    if not all(type(e) is Basis for e in es): return "FOREIGN_ENTRY"
    if not all(type(e.journal_id) is bytes and type(e.head_hash) is bytes and type(e.epoch) is int and type(e.seq) is int for e in es): return "MALFORMED_ENTRY_TYPE"
    try: BasisVector(es).encode()
    except CodecError as e: return "MALFORMED:" + e.code
    return None

def basis_vector_refusal(v):
    """Typed, non-raising validation of a basis vector for an EXACT comparison, by the SAME rules the wire encode applies (1..8 entries, strictly ascending unique journal ids, exact `bytes` ids and 32-byte hashes, exact `int` epoch and seq in uint64) over ONE snapshot (`_snapshot`). Returns None when comparable, else a stable code: ABSENT, NOT_A_VECTOR, EMPTY, FOREIGN_ENTRY, MALFORMED_ENTRY_TYPE, or MALFORMED:<codec code>."""
    es, why = _snapshot(v)
    return why if es is None else _snapshot_refusal(es)

def _well_formed_vector(v): return basis_vector_refusal(v) is None

def exact_heads_compare(cur, expected):
    """P9 as a TYPED result: (equal, refusal). Each side is snapshotted ONCE; the SAME snapshot is validated and compared, so equality is never claimed over anything that was not compared. `refusal` is None when both vectors were comparable (then `equal` is the exact journal/epoch/seq/hash comparison for every expected journal; surplus journals in `cur` are not compared - the fork scan is separate), else 'cur:<code>' / 'expected:<code>' for the first vector that was not comparable. An unusable vector is never 'equal'."""
    snaps = []
    for name, v in (("cur", cur), ("expected", expected)):
        es, why = _snapshot(v)
        if es is not None: why = _snapshot_refusal(es)
        if why is not None: return False, name + ":" + why
        snaps.append(es)
    c = {e.journal_id: e for e in snaps[0]}
    return all(c.get(q.journal_id) == q for q in snaps[1]), None

def exact_heads_equal(cur, expected):
    """Boolean view of `exact_heads_compare` (P9): an absent, empty, duplicate, foreign or codec-malformed vector on either side is False, never a throw and never 'equal' (two missing vectors prove nothing)."""
    return exact_heads_compare(cur, expected)[0]

def is_fork_pair(a, b):
    return a.journal_id == b.journal_id and a.epoch == b.epoch and a.seq == b.seq and a.head_hash != b.head_hash

def fork_scan_checked(*vectors):
    """BASIS_FORK across EVERY compared pair (all entries of all supplied vectors), over ONE typed snapshot of each vector. Returns (fork, refusal): fork is (journal_id, epoch, seq) or None; refusal is None or 'vector[i]:<code>' for a vector that could not be snapshotted (then fork is None and the caller MUST treat it as a refusal, never as 'no fork')."""
    flat = []
    for i, v in enumerate(vectors):
        es, why = _typed_entries(v)
        if why == "ABSENT": continue
        if why is not None: return None, "vector[%d]:%s" % (i, why)
        flat.extend(es)
    for i, a in enumerate(flat):
        for b in flat[i + 1:]:
            if is_fork_pair(a, b): return (a.journal_id, a.epoch, a.seq), None
    return None, None

def fork_scan(*vectors):
    """Fail-closed wrapper: a fork tuple, ('MALFORMED', refusal) for an unusable vector (truthy, never None), else None."""
    fork, bad = fork_scan_checked(*vectors)
    return ("MALFORMED", bad) if bad is not None else fork


# ---------------------------------------------------------------- results
@dataclass
class Result:
    consistency: str = "PASS"            # PASS / FAIL / HOLD
    code: str = ""
    authority: str = HELD                # never anything but HELD in this candidate
    held: list = field(default_factory=list)
    label: str = LABEL
    @property
    def ok(self): return self.consistency == "PASS"

def _fail(code, held=()): return Result("FAIL", code, HELD, list(held))
def _hold(code, held=()): return Result("HOLD", code, HELD, list(held))
def _dedupe(*lists):
    out = []
    for l in lists:
        for x in l:
            if x not in out: out.append(x)
    return out
def _wrong_type(**inputs):
    """Byte-valued inputs must be exact bytes: a wrong type is a labelled FAIL, not an uncaught TypeError from a decoder. Only types are checked here; a programming error elsewhere still raises."""
    for k, v in inputs.items():
        if type(v) is not bytes: return k
    return None
def _hash32(x): return type(x) is bytes and len(x) == 32
def _need(**inputs):
    for k, v in inputs.items():
        if v is None: return _hold(INPUT_ABSENT_HELD + ":" + k)
    return None


# ---------------------------------------------------------------- R0 and P1-P9
def r0(committed, operation_binding_digest, evidence_digest, read_authorized):
    """Recorded-result branch. `committed` = None or (recorded_binding_digest, recorded_evidence_digest, recorded_result).
    Requires CURRENT read authorization: the supplied value must be an exact bool and is only a DIAGNOSTIC input (a True is never authentication and is never consumed)."""
    if type(read_authorized) is not bool: return ("MALFORMED_READ_AUTHORIZATION", None)      # truthy strings, ints and objects never authorize; None is not "False"
    if not (_hash32(operation_binding_digest) and _hash32(evidence_digest)): return ("MALFORMED_DIGEST", None)      # None == None must never look like a matching record: both supplied digests are exact 32-byte `bytes`
    if committed is None: return ("NOT_RECORDED", None)
    if type(committed) is not tuple or len(committed) != 3 or not (_hash32(committed[0]) and _hash32(committed[1])): return ("MALFORMED_COMMITTED_RECORD", None)
    if read_authorized is not True: return ("UNAUTHORIZED", None)
    b, e, res = committed
    if b != operation_binding_digest or e != evidence_digest: return ("OP_ID_CONFLICT", None)
    return ("RECORDED_RESULT", res)

P_NAMES = ("P1_ORIGINATING_EVIDENCE", "P2_GRANT_GENERATION", "P3_CONFIG_GENERATION", "P4_RESERVATION_GENERATION", "P5_ORDER_LIVE", "P6_CLAIM_BOUND_ATTEMPT_ADMITTED", "P7_NO_REVIEW_PENDING", "P8_FROZEN_POINTER_AND_UNCOMMITTED", "P9_HEADS_EXACT")
# supplied-state key -> the spec 2.1 predicate it diagnoses (P8 is TWO conditions in one row: the frozen pointer equality and no committed result)
P_OF_KEY = {"originating_evidence_ok": "P1_ORIGINATING_EVIDENCE", "grant_generation_ok": "P2_GRANT_GENERATION", "config_generation_ok": "P3_CONFIG_GENERATION", "reservation_generation_ok": "P4_RESERVATION_GENERATION",
            "order_live": "P5_ORDER_LIVE", "claim_bound_attempt_admitted": "P6_CLAIM_BOUND_ATTEMPT_ADMITTED", "no_review_pending": "P7_NO_REVIEW_PENDING", "frozen_pointer_matches": "P8_FROZEN_POINTER_AND_UNCOMMITTED",
            "operation_uncommitted": "P8_FROZEN_POINTER_AND_UNCOMMITTED", "heads_exact": "P9_HEADS_EXACT"}

def p1_p9(state):
    """DIAGNOSTIC over SUPPLIED values. This is NOT an atomicity proof: values can change between this read and any effect (I-ATOM-1 held).
    `state` is a dict of supplied booleans/values; missing keys are failures (fail closed)."""
    need = tuple(P_OF_KEY)
    if type(state) is not dict: return False, list(need)
    out = {k: (state.get(k) is True) for k in need}
    return all(out.values()), [k for k, v in out.items() if not v]


# ---------------------------------------------------------------- shared structural validation (pure; used by Traces A, B and C)
def validate_result_against_query(query, vis, variant, slot):
    """Internally-legal (query, visibility, variant, basis slot) combination, independent of authority. Returns (failure_code or None, held list).
    Order matters: the BASIS_FORK scan over EVERY compared pair runs before any STALE or minimum-basis decision."""
    held = []
    if (vis.cls == 0) != (variant.TAG in (7, 8)): return "VISIBILITY_CLASS_VARIANT", held
    if variant.TAG not in (7, 8):
        if vis.cls == 2:                                                   # necessary condition only: every requested scope must lie inside the visible scopes
            visible = {x.key() for x in vis.scopes}
            if not all(x.key() in visible for x in query.required_scopes): return "VISIBILITY_INSUFFICIENT_FOR_QUERY", held
        held.append(("visibility_policy_sufficiency_beyond_scope_coverage", HELD))      # what the opaque visibility_policy means is not specified: named HOLD, never a PASS-by-silence
    names = ("slot.vector", "query.min_basis", "query.basis_at", "variant.required_basis")
    vectors = [slot.vector, query.min_basis, query.basis_at, getattr(variant, "required_basis", None)]
    snaps = []                                                       # ONE snapshot per vector, used by the fork scan AND by every satisfies decision below
    for n, v in zip(names, vectors):
        es, why = _typed_entries(v)
        if why not in (None, "ABSENT"): return "BASIS_VECTOR_NOT_COMPARABLE:" + n + ":" + why, held
        snaps.append(None if es is None else BasisVector(es))
    fork, bad = fork_scan_checked(*snaps)
    if bad is not None: return "BASIS_VECTOR_NOT_COMPARABLE:" + bad, held
    if fork is not None: return "BASIS_FORK", held
    for n, v in zip(names, snaps):
        if v is not None and not _unique_ids(v.entries): return "BASIS_VECTOR_NOT_COMPARABLE:" + n + ":DUPLICATE_JOURNAL", held
    sv, qmin, _qat, req_b = snaps
    if variant.TAG == 6:
        if req_b != qmin: return "STALE_REQUIRED_BASIS_NOT_MIN_BASIS", held
        if satisfies(sv, req_b): return "STALE_BUT_SATISFIED", held
    elif sv is not None and qmin is not None and not satisfies(sv, qmin): return "MIN_BASIS_NOT_SATISFIED", held
    if variant.TAG == 1:
        refs = [r for r, _ in variant.chain]
        if len(set(refs)) != len(refs): return "FOUND_CHAIN_REPEATS_REF", held                      # a supersession chain that revisits a ref (1 -> 2 -> 1) is not a chain
        if query.selector_kind == 1 and query.selector[0] != variant.entry_ref and query.selector[0] not in refs: return "FOUND_NOT_THE_REQUESTED_REF", held     # a by_ref query is answered by THAT ref or a chain that contains it, never by an unrelated entry
        held.append(("by_ref_chain_direction_and_by_identity_match_semantics", HELD))             # which end of a chain a by_ref query may land on, and how by_identity/by_content_identity select a FOUND entry, are not specified: named HOLD
    if variant.TAG == 3:
        if tuple(x.key() for x in variant.searched_scopes) != tuple(x.key() for x in query.required_scopes): return "SEARCHED_SCOPES_NOT_REQUEST", held
        if query.lookup_era_scope != 2: return "ABSENCE_NOT_ALL_ERAS", held
    return None, held


# ---------------------------------------------------------------- traces
def _pkg(pkg_bytes):
    p = Package.decode(pkg_bytes); return p, Envelope.decode(p.envelope_bytes)

def _query_shape_defect(q):
    """Exact-type shape of an own query BEFORE it is encoded: containers are exact tuple/list, vectors are exact BasisVector with exact tuple/list entries, scopes exact Scope. Returns a field name or None. Nothing is iterated that could be stateful."""
    for n in ("min_basis", "basis_at"):
        v = getattr(q, n, None)
        if v is not None and (type(v) is not BasisVector or _typed_entries(v)[1] is not None): return n          # a request carries an exact BasisVector (a bare list has no encoding)
    rs = getattr(q, "required_scopes", None)
    if type(rs) not in (tuple, list) or not all(type(x) is Scope for x in rs): return "required_scopes"
    sel = getattr(q, "selector", None)
    if type(sel) not in (tuple, list): return "selector"
    sk = getattr(q, "selector_kind", None)
    if type(sk) is not int: return "selector_kind"          # an out-of-range INTEGER kind keeps its established codec refusal (MALFORMED_TAG)
    sel = tuple(sel)          # one immutable snapshot; arity and nested types per kind BEFORE any field is encoded
    if sk == 1 and not (len(sel) == 1 and type(sel[0]) is bytes): return "selector"
    if sk == 2 and not (len(sel) == 3 and type(sel[0]) is bytes and type(sel[1]) is bytes and (sel[2] is None or type(sel[2]) is Scope)): return "selector"
    if sk == 3 and not (len(sel) == 3 and type(sel[0]) is bytes and type(sel[1]) is bytes and type(sel[2]) is PolicyRef): return "selector"
    if type(getattr(q, "search_policy", None)) is not PolicyRef: return "search_policy"
    return None

def trace_a(*, own_query: ContentRequest, own_request_id, own_challenge, own_reader_digest, package_bytes, visibility_bytes, result_bytes):
    """A current decision: consistency only. Authority (I-PROOF-1 delivery_proof) is HELD. Every input is explicit; absent means HOLD."""
    h = [("delivery_proof_I-PROOF-1", HELD)]
    miss = _need(own_query=own_query, own_request_id=own_request_id, own_challenge=own_challenge, own_reader_digest=own_reader_digest,
                 package_bytes=package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes)
    if miss: return miss
    bad = _wrong_type(own_request_id=own_request_id, own_challenge=own_challenge, own_reader_digest=own_reader_digest, package_bytes=package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes)
    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)
    if type(own_query) is not ContentRequest: return _fail("MALFORMED:MALFORMED_TYPE:own_query", h)
    q_why = _query_shape_defect(own_query)
    if q_why: return _fail("MALFORMED:MALFORMED_TYPE:own_query." + q_why, h)
    try:
        own_query_bytes = own_query.encode()                          # ONE encoding, over a shape that holds no iterator or stateful container; an out-of-profile own query (e.g. selector_kind=55) is a labelled FAIL, never an escaped exception
        own_query = ContentRequest.decode(own_query_bytes)            # the SAME canonical request is used for the digest AND every check below
        if own_query.encode() != own_query_bytes: return _fail("MALFORMED:QUERY_NOT_CANONICAL", h)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    try:
        pkg, env = _pkg(package_bytes); vis = Visibility.decode(visibility_bytes); variant, slot = decode_result(result_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    if env.delivery_mode != 1 or pkg.origin_proof is not None: return _fail("A1_MODE_NOT_CURRENT", h)
    if (env.request_id, env.challenge, env.reader_context_digest) != (own_request_id, own_challenge, own_reader_digest): return _fail("A2_ENVELOPE_BINDING_MISMATCH", h)
    crd = sha(own_query_bytes)                                      # A3: derived from OWN query bytes, never from the responder
    if env.visibility_bytes != visibility_bytes: return _fail("A4_VISIBILITY_BYTES_MISMATCH", h)   # bytes to bytes
    vd = sha(visibility_bytes)                                      # digests to digests below
    if result_digest(crd, vd, result_bytes) != env.result_digest: return _fail("A5_RESULT_DIGEST_MISMATCH", h)
    if env.slot != slot: return _fail("A6_SLOT_MISMATCH", h)
    if env.read_class != 1 or own_query.basis_at is not None: return _fail("A6_READ_CLASS_OR_MODE", h)
    code, extra = validate_result_against_query(own_query, vis, variant, slot)
    if code: return _fail(code, h + extra)
    return Result("PASS", "A_CANDIDATE_CONSISTENT", HELD, h + extra)


def trace_b(*, binding_bytes, expected_operation_binding_digest, s2_evidence_bytes, operation_evidence_bytes, frozen_pointer_value, originating_evidence):
    """B stored-evidence verification. Absent input = HOLD. Hash recomputation is NOT authentication: B9-B11 are HELD."""
    h = [("B9_original_mode1_delivery_proof_I-PROOF-1", HELD), ("B10_origin_proof_I-AUTH-1", HELD), ("B11_originating_evidence_I-AUTH-1", HELD)]
    miss = _need(binding_bytes=binding_bytes, expected_operation_binding_digest=expected_operation_binding_digest, s2_evidence_bytes=s2_evidence_bytes,
                 operation_evidence_bytes=operation_evidence_bytes, frozen_pointer_value=frozen_pointer_value, originating_evidence=originating_evidence)
    if miss: return miss
    bad = _wrong_type(binding_bytes=binding_bytes, expected_operation_binding_digest=expected_operation_binding_digest, frozen_pointer_value=frozen_pointer_value, s2_evidence_bytes=s2_evidence_bytes,
                      operation_evidence_bytes=operation_evidence_bytes)
    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)
    try:
        binding = OperationBinding.decode(binding_bytes); ev = EvidenceObject.decode(s2_evidence_bytes); oe = OperationEvidence.decode(operation_evidence_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    obd = sha(binding_bytes)
    if not (obd == expected_operation_binding_digest == ev.operation_binding_digest == oe.operation_binding_digest): return _fail("OPERATION_BINDING_MISMATCH", h)
    if binding.package_hash != oe.package_hash: return _fail("PACKAGE_HASH_MISMATCH", h)           # the frozen evidence names the package THIS operation binding names (a rebuilt pointer over a foreign package is not the operation's evidence)
    if not ev.canonical_content_request_bytes: return _fail("QUERY_BYTES_ABSENT", h)
    crd = sha(ev.canonical_content_request_bytes)
    if crd != ev.content_request_digest: return _fail("QUERY_DIGEST_MISMATCH", h)
    try: stored_query = ContentRequest.decode(ev.canonical_content_request_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    vd = sha(ev.visibility_bytes)
    rd = result_digest(crd, vd, ev.result_bytes)
    if not (rd == ev.result_digest == oe.s2_result_digest): return _fail("RESULT_DIGEST_MISMATCH", h)
    try:
        pkg, env = _pkg(ev.delivery_package_bytes); vis = Visibility.decode(ev.visibility_bytes); variant, slot = decode_result(ev.result_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    sdd = delivery_digest(pkg.envelope_bytes)
    if not (sdd == ev.s2_delivery_digest == oe.s2_delivery_digest): return _fail("DELIVERY_DIGEST_MISMATCH", h)
    if env.delivery_mode != 1 or pkg.origin_proof is not None: return _fail("B5_ORIGINAL_NOT_MODE1", h)
    if env.result_digest != rd or env.visibility_bytes != ev.visibility_bytes or env.slot != slot: return _fail("B5_ENVELOPE_MISMATCH", h)
    code, extra = validate_result_against_query(stored_query, vis, variant, slot); h = h + extra
    if code: return _fail(code, h)
    if env.read_class == 3: return _fail("B5_ORIGINAL_READ_CLASS_IS_REPLAY", h)                    # class 3 is the replay class (trace C requires it with mode 2); an original mode-1 delivery cannot carry it
    if env.read_class == 1 and stored_query.basis_at is not None: return _fail("B5_CURRENT_READ_CLASS_WITH_AT_QUERY", h)      # the same mode/basis rule trace A applies (A6), now also on the stored evidence
    if env.read_class == 2: h = h + [("read_class_2_semantics_not_specified_no_freshness_claimed", HELD)]
    if ev.origin_attest_bytes != origin_attest(obd, sdd): return _fail("ORIGIN_MISMATCH", h)
    try: comp = Companion.decode(ev.companion_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    if comp.derived is not None: h = h + [("companion_derived_block_not_independently_bound", HELD)]     # state_class / terminal_by_source / derivation_policy are not bound by any independent field: a regenerated companion with a different flag verifies by its own digest, so it is NEVER read as bound
    if (comp.operation_binding_digest, comp.result_digest, comp.s2_delivery_digest, comp.visibility_digest) != (obd, rd, sdd, vd) or comp.read_class != env.read_class: return _fail("COMPANION_MISMATCH", h)
    if comp.variant.TAG != variant.TAG or comp.variant.body() != variant.body() or comp.slot != slot: return _fail("COMPANION_MISMATCH", h)
    if sha(ev.companion_bytes) != ev.report_companion_digest: return _fail("COMPANION_MISMATCH", h)
    if oe.evidence_digest != frozen_pointer_value: return _fail("FROZEN_POINTER_MISMATCH", h)
    return Result("PASS", "B_CANDIDATE_CONSISTENT", HELD, h)


def trace_c(*, binding_bytes, supplied_crd, replay_request_id, replay_challenge, replay_reader_digest, replay_package_bytes, visibility_bytes, result_bytes,
            s2_evidence_bytes, operation_evidence_bytes, frozen_pointer_value, originating_evidence, read_authorized):
    """C historical replay. Every input explicit; absent = HOLD. Calls B. Result is historical evidence only and satisfies no CURRENT decision."""
    h = [("C11_replay_delivery_proof_I-PROOF-1", HELD), ("C12_origin_proof_I-AUTH-1", HELD), ("C13_trace_B_authority", HELD), ("C14_current_read_authorization_supplied_diagnostic_boolean_is_not_authentication", HELD)]
    miss = _need(binding_bytes=binding_bytes, supplied_crd=supplied_crd, replay_package_bytes=replay_package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes,
                 s2_evidence_bytes=s2_evidence_bytes, operation_evidence_bytes=operation_evidence_bytes, frozen_pointer_value=frozen_pointer_value,
                 originating_evidence=originating_evidence, replay_request_id=replay_request_id, replay_challenge=replay_challenge, replay_reader_digest=replay_reader_digest,
                 read_authorized=read_authorized)
    if miss: return miss
    if type(read_authorized) is not bool: return _fail("MALFORMED_DIAGNOSTIC_INPUT:read_authorized", h)       # absent (HOLD), denied (below) and supplied-True are three different states
    if read_authorized is False: return _fail("UNAUTHORIZED", h)
    bad = _wrong_type(binding_bytes=binding_bytes, supplied_crd=supplied_crd, replay_request_id=replay_request_id, replay_challenge=replay_challenge, replay_reader_digest=replay_reader_digest,
                      frozen_pointer_value=frozen_pointer_value, replay_package_bytes=replay_package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes,
                      s2_evidence_bytes=s2_evidence_bytes, operation_evidence_bytes=operation_evidence_bytes)
    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)
    b = trace_b(binding_bytes=binding_bytes, expected_operation_binding_digest=sha(binding_bytes), s2_evidence_bytes=s2_evidence_bytes,
                operation_evidence_bytes=operation_evidence_bytes, frozen_pointer_value=frozen_pointer_value, originating_evidence=originating_evidence)
    h = _dedupe(h, b.held)                                          # B's named holds (including the visibility-policy HOLD) survive into C, on PASS and on every later FAIL
    if not b.ok: return Result(b.consistency, "C4_TRACE_B:" + b.code, HELD, h)
    try: _pkg(replay_package_bytes)
    except CodecError as e:
        if e.code == "MALFORMED_ORIGIN": return _fail("UNPROVEN_ORIGIN", h)
        return _fail("MALFORMED:" + e.code, h)
    try:
        pkg, env = _pkg(replay_package_bytes); ev = EvidenceObject.decode(s2_evidence_bytes); oe = OperationEvidence.decode(operation_evidence_bytes)
        _, orig_env = _pkg(ev.delivery_package_bytes); variant, slot = decode_result(result_bytes)
        vis = Visibility.decode(visibility_bytes); stored_query = ContentRequest.decode(ev.canonical_content_request_bytes)      # every replay-supplied and stored parse sits inside this one handler
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    obd = sha(binding_bytes)
    if (env.request_id, env.challenge, env.reader_context_digest) != (replay_request_id, replay_challenge, replay_reader_digest): return _fail("C1_REPLAY_BINDING_MISMATCH", h)
    if env.delivery_mode != 2 or pkg.origin_proof is None: return _fail("C2_NOT_MODE2", h)
    if not (env.original_operation_binding_digest == obd == oe.operation_binding_digest): return _fail("OPERATION_BINDING_MISMATCH", h)
    if not (env.original_s2_delivery_digest == ev.s2_delivery_digest == oe.s2_delivery_digest): return _fail("ORIGIN_MISMATCH", h)
    if not (env.original_result_digest == env.result_digest == ev.result_digest): return _fail("C6_RESULT_DIGEST_MISMATCH", h)
    if env.original_request_id != orig_env.request_id: return _fail("REQUEST_ID_MISMATCH", h)
    if env.visibility_bytes != ev.visibility_bytes or env.slot != slot or result_bytes != ev.result_bytes: return _fail("C8_VISIBILITY_OR_SLOT_MISMATCH", h)
    if env.read_class != 3: return _fail("C8_READ_CLASS", h)
    code, extra = validate_result_against_query(stored_query, vis, variant, slot); h = _dedupe(h, extra)
    if code: return _fail(code, h)
    if supplied_crd != ev.content_request_digest: return _fail("QUERY_DIGEST_MISMATCH", h)
    if result_digest(supplied_crd, sha(visibility_bytes), result_bytes) != env.result_digest: return _fail("C10_RESULT_DIGEST_MISMATCH", h)
    return Result("PASS", "C_CANDIDATE_HISTORICAL_CONSISTENT_NOT_FRESH", HELD, h)
