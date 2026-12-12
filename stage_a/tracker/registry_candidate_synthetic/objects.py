"""Candidate objects and byte codecs (spec 5, 9.2, 9.3, 9.5, 9.7). Candidate encodings only; positional; strict decode (truncation, trailing bytes, order, bounds)."""
import hashlib
from dataclasses import dataclass
from typing import Optional, Tuple

from .wire import (enum, Basis, BasisSlot, BasisVector, CodecError, PolicyRef, Proof, Reader, Scope, ScopeHeads, bstr, enc_scope_list, hash256, id128,
                   lst, name64, opaque128, read_scope_list, token64, u8, u16, u32, u64, version_id, _sorted_unique)

D_ENTRY = b"SALIX_R57_ENTRY_PREIMAGE_V1"; D_BINDING = b"SALIX_R57_OPERATION_BINDING_V1"; D_OPEV = b"SALIX_R57_OPERATION_EVIDENCE_V1"
D_CCRB = b"SALIX_R57_S2_CONTENT_REQUEST_V1"; D_VIS = b"SALIX_R57_S2_VISIBILITY_V1"; D_RESULT = b"SALIX_R57_S2_RESULT"; D_DELIV = b"SALIX_R57_S2_DELIVERY_V1"
D_DELIV_DIGEST = b"SALIX_R57_S2_DELIVERY_DIGEST"; D_ATTEST = b"SALIX_R57_S2_ORIGIN_ATTEST_V1"; D_COMP = b"SALIX_R57_S2_COMPANION_V1"; D_EVID = b"SALIX_R57_S2_EVIDENCE_V1"
OPERATION_TYPES = (b"ACCEPT_NEW", b"REUSE_EXISTING", b"REJECT_INTAKE")

def sha(*p): return hashlib.sha256(b"".join(p)).digest()

def _domain(r, d, ver=1, versioned=True):
    if r.bstr() != d: raise CodecError("MALFORMED_DOMAIN", d.decode())
    if versioned and r.u16() != ver: raise CodecError("MALFORMED_VERSION", d.decode())

def _entry_ref(b):
    if not isinstance(b, (bytes, bytearray)) or not 1 <= len(b) <= 512: raise CodecError("MALFORMED_BOUND", "ENTRY_REF 1..512")
    return bytes(b)


# ---------------------------------------------------------------- identity and operation objects
@dataclass(frozen=True)
class EntryPreimage:
    feature_id: bytes; feature_version: bytes; instrument: bytes; timeframe: bytes; subject_key: bytes
    manifest_hash: bytes; graph_hash: bytes; program_hash: bytes
    def encode(self):
        return (bstr(D_ENTRY) + u16(1) + id128(self.feature_id) + bstr(version_id(self.feature_version)) + bstr(self.instrument, 1, 64) + bstr(self.timeframe, 1, 64)
                + bstr(self.subject_key, 1, 256) + hash256(self.manifest_hash) + hash256(self.graph_hash) + hash256(self.program_hash))
    @property
    def binding_hash(self): return sha(self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_ENTRY)
        o = EntryPreimage(r.fixed(16), version_id(r.bstr(1, 128)), r.bstr(1, 64), r.bstr(1, 64), r.bstr(1, 256), r.fixed(32), r.fixed(32), r.fixed(32)); r.done(); return o

@dataclass(frozen=True)
class OperationBinding:
    operation_type: bytes; operation_id: bytes; request_id: bytes; order_id: bytes; build_id: bytes; claim_id: bytes
    grant_generation: int; config_generation: int; reservation_generation: int; subject_key: bytes; namespace: bytes; package_hash: bytes
    def encode(self):
        if self.operation_type not in OPERATION_TYPES: raise CodecError("MALFORMED_TAG", "operation_type")
        return (bstr(D_BINDING) + bstr(self.operation_type) + bstr(self.operation_id, 1, 256) + bstr(self.request_id, 1, 256) + bstr(self.order_id, 1, 256)
                + bstr(self.build_id, 1, 256) + bstr(self.claim_id, 0, 256) + u64(self.grant_generation) + u64(self.config_generation) + u64(self.reservation_generation)
                + bstr(self.subject_key, 1, 256) + bstr(self.namespace, 1, 256) + hash256(self.package_hash))
    @property
    def digest(self): return sha(self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_BINDING, versioned=False); t = r.bstr()
        if t not in OPERATION_TYPES: raise CodecError("MALFORMED_TAG", "operation_type")
        o = OperationBinding(t, r.bstr(1, 256), r.bstr(1, 256), r.bstr(1, 256), r.bstr(1, 256), r.bstr(0, 256), r.u64(), r.u64(), r.u64(), r.bstr(1, 256), r.bstr(1, 256), r.fixed(32))
        r.done(); return o

OPEV_FIELDS = ("operation_binding_digest", "entry_binding_hash", "package_hash", "report_hash", "certification_hash", "verification_hash", "materialization_hash",
               "s2_result_digest", "s2_delivery_digest", "lookup_binding_digest", "pins_digest")

@dataclass(frozen=True)
class OperationEvidence:
    operation_binding_digest: bytes; entry_binding_hash: bytes; package_hash: bytes; report_hash: bytes; certification_hash: bytes; verification_hash: bytes
    materialization_hash: bytes; s2_result_digest: bytes; s2_delivery_digest: bytes; lookup_binding_digest: bytes; pins_digest: bytes
    def encode(self): return bstr(D_OPEV) + b"".join(hash256(getattr(self, f)) for f in OPEV_FIELDS)
    @property
    def evidence_digest(self): return sha(self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_OPEV, versioned=False); o = OperationEvidence(*[r.fixed(32) for _ in OPEV_FIELDS]); r.done(); return o


# ---------------------------------------------------------------- visibility and content request
@dataclass(frozen=True)
class Visibility:
    cls: int                         # 0 NONE_DETERMINED, 1 FULL_REGISTRY, 2 RESTRICTED_SCOPES
    policy: PolicyRef
    scopes: Tuple[Scope, ...] = ()
    def encode(self):
        enum(self.cls, (0, 1, 2), "visibility class")
        if (self.cls == 2) != (len(self.scopes) > 0): raise CodecError("MALFORMED_BOUND", "visible_scopes only for class 2 and then 1..64")
        return bstr(D_VIS) + u16(1) + u8(self.cls) + self.policy.encode() + enc_scope_list(self.scopes, 0, 64, "visible_scopes")
    @property
    def digest(self): return sha(self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_VIS); c = r.u8()
        if c not in (0, 1, 2): raise CodecError("MALFORMED_TAG", "visibility class")
        p = PolicyRef.read(r); sc = read_scope_list(r, 0, 64, "visible_scopes"); r.done()
        if (c == 2) != (len(sc) > 0): raise CodecError("MALFORMED_BOUND", "visible_scopes only for class 2 and then 1..64")
        return Visibility(c, p, sc)

@dataclass(frozen=True)
class ContentRequest:
    """CCRB: selector, scope_requirement, basis_mode, min_basis ONLY (no request id, challenge or reader)."""
    selector_kind: int                    # 1 by_ref, 2 by_identity, 3 by_content_identity
    selector: tuple                       # kind-specific fields
    lookup_era_scope: int                 # 1 ERA_1_ONLY, 2 ALL_ERAS
    required_scopes: Tuple[Scope, ...]
    search_policy: PolicyRef
    basis_at: Optional[BasisVector] = None    # None = CURRENT
    min_basis: Optional[BasisVector] = None
    def encode(self):
        k = enum(self.selector_kind, (1, 2, 3), "selector kind")
        if k == 1: (ref,) = self.selector; sel = u8(1) + bstr(_entry_ref(ref))
        elif k == 2:
            fid, ver, sc = self.selector; sel = u8(2) + id128(fid) + bstr(version_id(ver)) + (u8(0) if sc is None else u8(1) + sc.encode())
        elif k == 3:
            dg, content, sch = self.selector; sel = u8(3) + hash256(dg) + bstr(content, 0, 65536, "content_bytes") + sch.encode()
        else: raise CodecError("MALFORMED_TAG", "selector kind")
        enum(self.lookup_era_scope, (1, 2), "lookup_era_scope")
        req = u8(self.lookup_era_scope) + enc_scope_list(self.required_scopes, 1, 64, "required_scopes") + self.search_policy.encode()
        mode = u8(1) if self.basis_at is None else u8(2) + self.basis_at.encode()
        mb = u8(0) if self.min_basis is None else u8(1) + self.min_basis.encode()
        return bstr(D_CCRB) + u16(1) + sel + req + mode + mb
    @property
    def digest(self): return sha(self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_CCRB); k = r.u8()
        if k == 1: sel = (_entry_ref(r.bstr(1, 512)),)
        elif k == 2:
            fid = r.fixed(16); ver = version_id(r.bstr(1, 128)); hs = r.u8()
            if hs not in (0, 1): raise CodecError("MALFORMED_TAG", "has_scope")
            sel = (fid, ver, Scope.read(r) if hs else None)
        elif k == 3: sel = (r.fixed(32), r.bstr(0, 65536, "content_bytes"), PolicyRef.read(r))
        else: raise CodecError("MALFORMED_TAG", "selector kind")
        era = r.u8()
        if era not in (1, 2): raise CodecError("MALFORMED_TAG", "lookup_era_scope")
        sc = read_scope_list(r, 1, 64, "required_scopes"); pol = PolicyRef.read(r); m = r.u8()
        if m == 1: at = None
        elif m == 2: at = BasisVector.read(r)
        else: raise CodecError("MALFORMED_TAG", "basis_mode")
        p = r.u8()
        if p == 0: mb = None
        elif p == 1: mb = BasisVector.read(r)
        else: raise CodecError("MALFORMED_TAG", "min_basis present")
        r.done(); return ContentRequest(k, sel, era, sc, pol, at, mb)


# ---------------------------------------------------------------- the eight S2 variants (result_bytes = tag || body || slot)
def _ref_state(ref, st): return bstr(_entry_ref(ref)) + bstr(name64(st))
def _read_ref_state(r): return (_entry_ref(r.bstr(1, 512)), name64(r.bstr(1, 64)))

def _heads_journals(h): return {j for _, j in h.items}
def _slot_journals(s): return {e.journal_id for e in s.vector.entries} if s.vector is not None else set()

@dataclass(frozen=True)
class Found:
    entry_ref: bytes; governed_state: bytes; chain: Tuple[Tuple[bytes, bytes], ...]; scope_heads: ScopeHeads
    TAG = 1; VISIBILITY = (1, 2)
    def body(self): return bstr(_entry_ref(self.entry_ref)) + bstr(name64(self.governed_state)) + lst([_ref_state(a, b) for a, b in self.chain], 0, 32, "chain_evidence") + self.scope_heads.encode()
@dataclass(frozen=True)
class NearMatch:
    candidates: Tuple[Tuple[bytes, bytes, Tuple[bytes, ...]], ...]
    TAG = 2; VISIBILITY = (1, 2)
    def body(self):
        _sorted_unique([c[0] for c in self.candidates], "NEAR_MATCH candidates")
        out = []
        for ref, st, dims in self.candidates:
            _sorted_unique(list(dims), "differing_dimensions")
            out.append(_ref_state(ref, st) + lst([bstr(name64(d)) for d in dims], 1, 16, "differing_dimensions"))
        return lst(out, 1, 32, "candidates")
@dataclass(frozen=True)
class AbsentComplete:
    lookup_era_scope: int; searched_scopes: Tuple[Scope, ...]; scope_heads: ScopeHeads; lookup_complete: int
    TAG = 3; VISIBILITY = (1, 2)
    def body(self):
        enum(self.lookup_era_scope, (2,), "ABSENT_COMPLETE lookup_era_scope (ALL_ERAS)"); enum(self.lookup_complete, (1,), "ABSENT_COMPLETE lookup_complete")
        return u8(2) + enc_scope_list(self.searched_scopes, 1, 64, "searched_scopes") + self.scope_heads.encode() + u8(1)
@dataclass(frozen=True)
class Incomplete:
    reasons: Tuple[bytes, ...]
    TAG = 4; VISIBILITY = (1, 2)
    def body(self):
        _sorted_unique(list(self.reasons), "reasons"); return lst([bstr(name64(x)) for x in self.reasons], 1, 16, "reasons")
@dataclass(frozen=True)
class Conflict:
    reason: bytes; candidates: Tuple[Tuple[bytes, bytes], ...]
    TAG = 5; VISIBILITY = (1, 2)
    def body(self):
        _sorted_unique([c[0] for c in self.candidates], "CONFLICT candidates")
        if self.reason == b"TWO_SURVIVORS" and len(self.candidates) < 2: raise CodecError("MALFORMED_BOUND", "TWO_SURVIVORS needs at least 2 candidates (spec 9.3)")
        return bstr(name64(self.reason)) + lst([_ref_state(a, b) for a, b in self.candidates], 1, 32, "candidates")
@dataclass(frozen=True)
class Stale:
    required_basis: BasisVector
    TAG = 6; VISIBILITY = (1, 2)
    def body(self): return self.required_basis.encode()
@dataclass(frozen=True)
class Unauthorized:
    TAG = 7; VISIBILITY = (0,)
    def body(self): return b""
@dataclass(frozen=True)
class Unavailable:
    retryable: int
    TAG = 8; VISIBILITY = (0,)
    def body(self):
        enum(self.retryable, (0, 1), "retryable")
        return u8(self.retryable)

VARIANT_TAGS = {c.TAG: c for c in (Found, NearMatch, AbsentComplete, Incomplete, Conflict, Stale, Unauthorized, Unavailable)}

def check_result_consistency(variant, slot):
    """Rules shared by EVERY codec path that carries a (variant, basis slot) pair: result_bytes encode/decode AND the companion encode/decode."""
    absent_slot = variant.TAG in (7, 8)
    if absent_slot != (slot.vector is None): raise CodecError("MALFORMED_SLOT", "slot presence is wrong for tag %d" % variant.TAG)
    if variant.TAG in (1, 3) and _heads_journals(variant.scope_heads) != _slot_journals(slot): raise CodecError("MALFORMED_CONSISTENCY", "scope_heads journals differ from the basis vector's")
    if variant.TAG == 3 and tuple(s.key() for s in variant.searched_scopes) != tuple(s.key() for s, _ in variant.scope_heads.items): raise CodecError("MALFORMED_CONSISTENCY", "searched_scopes differ from scope_heads")

def encode_result(variant, slot):
    """result_bytes = UINT8 tag || body || BASIS_SLOT, with the per-variant slot rule and the SCOPE_HEADS/slot journal-set rule enforced."""
    check_result_consistency(variant, slot); body = variant.body()
    return u8(variant.TAG) + body + slot.encode()

def read_variant_body(r, tag):
    if tag == 1:
        ref = _entry_ref(r.bstr(1, 512)); st = name64(r.bstr(1, 64)); n = r.count(0, 32, "chain_evidence"); ch = tuple(_read_ref_state(r) for _ in range(n)); return Found(ref, st, ch, ScopeHeads.read(r))
    if tag == 2:
        n = r.count(1, 32, "candidates"); cs = []
        for _ in range(n):
            ref, st = _read_ref_state(r); m = r.count(1, 16, "differing_dimensions"); dims = tuple(name64(r.bstr(1, 64)) for _ in range(m)); _sorted_unique(list(dims), "differing_dimensions"); cs.append((ref, st, dims))
        _sorted_unique([c[0] for c in cs], "NEAR_MATCH candidates"); return NearMatch(tuple(cs))
    if tag == 3:
        era = r.u8(); sc = read_scope_list(r, 1, 64, "searched_scopes"); h = ScopeHeads.read(r); lc = r.u8()
        if era != 2 or lc != 1: raise CodecError("MALFORMED_TAG", "ABSENT_COMPLETE era/complete")
        return AbsentComplete(era, sc, h, lc)
    if tag == 4:
        n = r.count(1, 16, "reasons"); rs = tuple(name64(r.bstr(1, 64)) for _ in range(n)); _sorted_unique(list(rs), "reasons"); return Incomplete(rs)
    if tag == 5:
        reason = name64(r.bstr(1, 64)); n = r.count(1, 32, "candidates"); cs = tuple(_read_ref_state(r) for _ in range(n)); _sorted_unique([c[0] for c in cs], "CONFLICT candidates")
        if reason == b"TWO_SURVIVORS" and len(cs) < 2: raise CodecError("MALFORMED_BOUND", "TWO_SURVIVORS needs at least 2 candidates (spec 9.3)")
        return Conflict(reason, cs)
    if tag == 6: return Stale(BasisVector.read(r))
    if tag == 7: return Unauthorized()
    if tag == 8:
        v = r.u8()
        if v not in (0, 1): raise CodecError("MALFORMED_TAG", "retryable")
        return Unavailable(v)
    raise CodecError("MALFORMED_UNKNOWN_TAG", "variant tag %r" % tag)

def decode_result(b):
    r = Reader(b); tag = r.u8(); v = read_variant_body(r, tag); slot = BasisSlot.read(r); r.done(); check_result_consistency(v, slot); return v, slot

def result_digest(content_request_digest, visibility_digest, result_bytes):
    return sha(bstr(D_RESULT), hash256(content_request_digest), hash256(visibility_digest), result_bytes)


# ---------------------------------------------------------------- delivery
@dataclass(frozen=True)
class Envelope:
    result_digest: bytes; request_id: bytes; challenge: bytes; reader_context_digest: bytes; visibility_bytes: bytes
    delivery_mode: int; read_class: int; slot: BasisSlot
    original_operation_binding_digest: Optional[bytes] = None; original_request_id: Optional[bytes] = None
    original_result_digest: Optional[bytes] = None; original_s2_delivery_digest: Optional[bytes] = None
    def _tail(self):
        enum(self.delivery_mode, (1, 2), "delivery_mode")
        t = (self.original_operation_binding_digest, self.original_request_id, self.original_result_digest, self.original_s2_delivery_digest)
        if self.delivery_mode == 1:
            if any(x is not None for x in t): raise CodecError("MALFORMED_FORBIDDEN_FIELD", "mode 1 forbids original_* fields")
            return b""
        if self.delivery_mode == 2:
            if any(x is None for x in t): raise CodecError("MALFORMED_MISSING_FIELD", "mode 2 requires every original_* field")
            return hash256(t[0]) + bstr(opaque128(t[1])) + hash256(t[2]) + hash256(t[3])
        raise CodecError("MALFORMED_TAG", "delivery_mode must be 1 or 2")
    def encode(self):
        enum(self.read_class, (1, 2, 3), "read_class"); enum(self.delivery_mode, (1, 2), "delivery_mode")
        Visibility.decode(self.visibility_bytes)
        return (bstr(D_DELIV) + u16(1) + hash256(self.result_digest) + bstr(opaque128(self.request_id)) + bstr(self.challenge, 16, 64, "challenge") + hash256(self.reader_context_digest)
                + bstr(self.visibility_bytes, 1, 8192) + u8(self.delivery_mode) + u8(self.read_class) + self.slot.encode() + self._tail())
    @property
    def digest(self): return sha(bstr(D_DELIV_DIGEST), self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_DELIV); rd = r.fixed(32); rid = opaque128(r.bstr(1, 128)); ch = r.bstr(16, 64, "challenge"); rc = r.fixed(32)
        vb = r.bstr(1, 8192); Visibility.decode(vb); mode = r.u8(); rcl = r.u8()
        if mode not in (1, 2): raise CodecError("MALFORMED_TAG", "delivery_mode")
        if rcl not in (1, 2, 3): raise CodecError("MALFORMED_TAG", "read_class")
        sl = BasisSlot.read(r)
        t = (None, None, None, None)
        if mode == 2: t = (r.fixed(32), opaque128(r.bstr(1, 128)), r.fixed(32), r.fixed(32))
        r.done(); return Envelope(rd, rid, ch, rc, vb, mode, rcl, sl, *t)

def delivery_digest(envelope_bytes): return sha(bstr(D_DELIV_DIGEST), envelope_bytes)

@dataclass(frozen=True)
class Package:
    envelope_bytes: bytes; delivery_proof: Proof; origin_proof: Optional[Proof] = None
    def encode(self):
        mode = Envelope.decode(self.envelope_bytes).delivery_mode
        if (self.origin_proof is not None) != (mode == 2): raise CodecError("MALFORMED_ORIGIN", "has_origin must be 1 iff delivery_mode is 2")
        return bstr(self.envelope_bytes, 1, 1 << 20) + self.delivery_proof.encode() + (u8(0) if self.origin_proof is None else u8(1) + self.origin_proof.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); env = r.bstr(1, 1 << 20); dp = Proof.read(r); h = r.u8()
        if h not in (0, 1): raise CodecError("MALFORMED_TAG", "has_origin")
        op = Proof.read(r) if h else None; r.done()
        if (h == 1) != (Envelope.decode(env).delivery_mode == 2): raise CodecError("MALFORMED_ORIGIN", "has_origin must be 1 iff delivery_mode is 2")
        return Package(env, dp, op)

def origin_attest(operation_binding_digest, s2_delivery_digest):
    return bstr(D_ATTEST) + hash256(operation_binding_digest) + hash256(s2_delivery_digest)
def decode_origin_attest(b):
    r = Reader(b)
    if r.bstr() != D_ATTEST: raise CodecError("MALFORMED_DOMAIN", "ORIGIN_ATTEST_V1")
    o = (r.fixed(32), r.fixed(32)); r.done(); return o


# ---------------------------------------------------------------- companion and evidence object
@dataclass(frozen=True)
class Derived:
    state_class: int; terminal_by_source: int; derivation_policy: PolicyRef     # 1..3 ; 1..2
    def encode(self):
        enum(self.state_class, (1, 2, 3), "state_class"); enum(self.terminal_by_source, (1, 2), "terminal_by_source")
        return u8(self.state_class) + u8(self.terminal_by_source) + self.derivation_policy.encode()

@dataclass(frozen=True)
class Companion:
    operation_binding_digest: bytes; result_digest: bytes; s2_delivery_digest: bytes; read_class: int; visibility_digest: bytes
    variant: object; slot: BasisSlot; derived: Optional[Derived] = None
    def encode(self):
        if (self.derived is not None) != (self.variant.TAG == 1): raise CodecError("MALFORMED_DERIVED", "a derived block exists for FOUND only")
        check_result_consistency(self.variant, self.slot); enum(self.read_class, (1, 2, 3), "read_class")
        return (bstr(D_COMP) + u16(1) + hash256(self.operation_binding_digest) + hash256(self.result_digest) + hash256(self.s2_delivery_digest) + u8(self.variant.TAG)
                + u8(self.read_class) + hash256(self.visibility_digest) + self.variant.body() + self.slot.encode() + (b"" if self.derived is None else self.derived.encode()))
    @property
    def digest(self): return sha(self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_COMP); obd, rd, sdd = r.fixed(32), r.fixed(32), r.fixed(32); tag = r.u8(); rcl = r.u8(); vd = r.fixed(32)
        enum(rcl, (1, 2, 3), "read_class"); v = read_variant_body(r, tag); sl = BasisSlot.read(r); check_result_consistency(v, sl); d = None
        if tag == 1:
            sc, tb = r.u8(), r.u8()
            if sc not in (1, 2, 3) or tb not in (1, 2): raise CodecError("MALFORMED_TAG", "derived")
            d = Derived(sc, tb, PolicyRef.read(r))
        r.done(); return Companion(obd, rd, sdd, rcl, vd, v, sl, d)

@dataclass(frozen=True)
class EvidenceObject:
    operation_binding_digest: bytes; canonical_content_request_bytes: bytes; content_request_digest: bytes; visibility_bytes: bytes; result_bytes: bytes
    result_digest: bytes; delivery_package_bytes: bytes; s2_delivery_digest: bytes; origin_attest_bytes: bytes; origin_proof: Proof
    companion_bytes: bytes; report_companion_digest: bytes
    def encode(self):
        return (bstr(D_EVID) + u16(1) + hash256(self.operation_binding_digest) + bstr(self.canonical_content_request_bytes, 0, 131072) + hash256(self.content_request_digest)
                + bstr(self.visibility_bytes, 0, 8192) + bstr(self.result_bytes, 0, 1 << 20) + hash256(self.result_digest) + bstr(self.delivery_package_bytes, 0, 1 << 20)
                + hash256(self.s2_delivery_digest) + bstr(self.origin_attest_bytes, 0, 4096) + self.origin_proof.encode() + bstr(self.companion_bytes, 0, 1 << 20)
                + hash256(self.report_companion_digest))
    @property
    def digest(self): return sha(self.encode())
    @staticmethod
    def decode(b):
        r = Reader(b); _domain(r, D_EVID); o = EvidenceObject(r.fixed(32), r.bstr(0, 131072), r.fixed(32), r.bstr(0, 8192), r.bstr(0, 1 << 20), r.fixed(32), r.bstr(0, 1 << 20), r.fixed(32),
                                                            r.bstr(0, 4096), Proof.read(r), r.bstr(0, 1 << 20), r.fixed(32)); r.done(); return o
