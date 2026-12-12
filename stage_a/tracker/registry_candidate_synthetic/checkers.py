"""Pure candidate consistency checkers (spec 2.1, 4.1, 9.6). No I/O, no authority.

Every result carries `label`: candidate structural/synthetic consistency ONLY. A consistency pass is never acceptance, qualification or governance, and
an authority check is HELD (the official validators always refuse), so no trace here ever reports "authenticated".
"""
from dataclasses import dataclass, field
from typing import Tuple

from . import LABEL
from .objects import (Companion, ContentRequest, Envelope, EvidenceObject, OperationBinding, OperationEvidence, Package, Visibility, decode_origin_attest,
                      decode_result, delivery_digest, origin_attest, result_digest, sha, Found, Stale)
from .wire import BasisVector, CodecError

HELD = "HELD"
INPUT_ABSENT_HELD = "INPUT_ABSENT_HELD"


# ---------------------------------------------------------------- 4.1 basis relations
def _entries(v):
    if v is None: return ()
    return v.entries if isinstance(v, BasisVector) else tuple(v)

def satisfies(act, req):
    """Lower bound only: per required journal present, same epoch, act.seq >= req.seq, equal hash when equal seq. No ancestry, no provider integrity."""
    a = {e.journal_id: e for e in _entries(act)}
    for q in _entries(req):
        e = a.get(q.journal_id)
        if e is None or e.epoch != q.epoch or e.seq < q.seq: return False
        if e.seq == q.seq and e.head_hash != q.head_hash: return False
    return True

def exact_heads_equal(cur, expected):
    """P9: journal, epoch, seq AND hash equal for every expected journal. Equality of supplied values only."""
    c = {e.journal_id: e for e in _entries(cur)}
    return all(c.get(q.journal_id) == q for q in _entries(expected))

def is_fork_pair(a, b):
    return a.journal_id == b.journal_id and a.epoch == b.epoch and a.seq == b.seq and a.head_hash != b.head_hash

def fork_scan(*vectors):
    """BASIS_FORK across EVERY compared pair (all entries of all supplied vectors). Must run before any STALE decision."""
    flat = [e for v in vectors for e in _entries(v)]
    for i, a in enumerate(flat):
        for b in flat[i + 1:]:
            if is_fork_pair(a, b): return (a.journal_id, a.epoch, a.seq)
    return None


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
def _need(**inputs):
    for k, v in inputs.items():
        if v is None: return _hold(INPUT_ABSENT_HELD + ":" + k)
    return None


# ---------------------------------------------------------------- R0 and P1-P9
def r0(committed, operation_binding_digest, evidence_digest, read_authorized):
    """Recorded-result branch. `committed` = None or (recorded_binding_digest, recorded_evidence_digest, recorded_result).
    Requires CURRENT read authorization: the supplied value must be an exact bool and is only a DIAGNOSTIC input (a True is never authentication and is never consumed)."""
    if type(read_authorized) is not bool: return ("MALFORMED_READ_AUTHORIZATION", None)      # truthy strings, ints and objects never authorize; None is not "False"
    if committed is None: return ("NOT_RECORDED", None)
    if read_authorized is not True: return ("UNAUTHORIZED", None)
    b, e, res = committed
    if b != operation_binding_digest or e != evidence_digest: return ("OP_ID_CONFLICT", None)
    return ("RECORDED_RESULT", res)

P_NAMES = ("P1_ORIGINATING_EVIDENCE", "P2_GENERATIONS", "P3_ORDER_LIVE", "P4_CLAIM_BOUND_ATTEMPT_ADMITTED", "P5_NO_REVIEW_PENDING", "P6_FROZEN_POINTER_AND_UNCOMMITTED", "P7_RESERVED", "P8_RESERVED", "P9_HEADS_EXACT")

def p1_p9(state):
    """DIAGNOSTIC over SUPPLIED values. This is NOT an atomicity proof: values can change between this read and any effect (I-ATOM-1 held).
    `state` is a dict of supplied booleans/values; missing keys are failures (fail closed)."""
    need = ("originating_evidence_ok", "generations_ok", "order_live", "claim_bound_attempt_admitted", "no_review_pending", "frozen_pointer_matches", "operation_uncommitted",
            "heads_exact")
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
    vectors = [slot.vector, query.min_basis, query.basis_at, getattr(variant, "required_basis", None)]
    if fork_scan(*vectors) is not None: return "BASIS_FORK", held
    if variant.TAG == 6:
        if variant.required_basis != query.min_basis: return "STALE_REQUIRED_BASIS_NOT_MIN_BASIS", held
        if satisfies(slot.vector, variant.required_basis): return "STALE_BUT_SATISFIED", held
    elif slot.vector is not None and query.min_basis is not None and not satisfies(slot.vector, query.min_basis): return "MIN_BASIS_NOT_SATISFIED", held
    if variant.TAG == 3:
        if tuple(x.key() for x in variant.searched_scopes) != tuple(x.key() for x in query.required_scopes): return "SEARCHED_SCOPES_NOT_REQUEST", held
        if query.lookup_era_scope != 2: return "ABSENCE_NOT_ALL_ERAS", held
    return None, held


# ---------------------------------------------------------------- traces
def _pkg(pkg_bytes):
    p = Package.decode(pkg_bytes); return p, Envelope.decode(p.envelope_bytes)

def trace_a(*, own_query: ContentRequest, own_request_id, own_challenge, own_reader_digest, package_bytes, visibility_bytes, result_bytes):
    """A current decision: consistency only. Authority (I-PROOF-1 delivery_proof) is HELD. Every input is explicit; absent means HOLD."""
    h = [("delivery_proof_I-PROOF-1", HELD)]
    miss = _need(own_query=own_query, own_request_id=own_request_id, own_challenge=own_challenge, own_reader_digest=own_reader_digest,
                 package_bytes=package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes)
    if miss: return miss
    bad = _wrong_type(package_bytes=package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes)
    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)
    try:
        pkg, env = _pkg(package_bytes); vis = Visibility.decode(visibility_bytes); variant, slot = decode_result(result_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    if env.delivery_mode != 1 or pkg.origin_proof is not None: return _fail("A1_MODE_NOT_CURRENT", h)
    if (env.request_id, env.challenge, env.reader_context_digest) != (own_request_id, own_challenge, own_reader_digest): return _fail("A2_ENVELOPE_BINDING_MISMATCH", h)
    crd = sha(own_query.encode())                                  # A3: derived from OWN query bytes, never from the responder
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
    bad = _wrong_type(binding_bytes=binding_bytes, s2_evidence_bytes=s2_evidence_bytes, operation_evidence_bytes=operation_evidence_bytes)
    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)
    try:
        OperationBinding.decode(binding_bytes); ev = EvidenceObject.decode(s2_evidence_bytes); oe = OperationEvidence.decode(operation_evidence_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
    obd = sha(binding_bytes)
    if not (obd == expected_operation_binding_digest == ev.operation_binding_digest == oe.operation_binding_digest): return _fail("OPERATION_BINDING_MISMATCH", h)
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
    if ev.origin_attest_bytes != origin_attest(obd, sdd): return _fail("ORIGIN_MISMATCH", h)
    try: comp = Companion.decode(ev.companion_bytes)
    except CodecError as e: return _fail("MALFORMED:" + e.code, h)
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
    bad = _wrong_type(binding_bytes=binding_bytes, replay_package_bytes=replay_package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes,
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
