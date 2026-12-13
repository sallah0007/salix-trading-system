"""Candidate content-addressed evidence store over the existing test object-store adapters, physically isolated under NAMESPACE.

Writes ONLY immutable content objects and first-writer pointers. It writes no C/N authority journal, consumes no claim and advances nothing.
Reads validate key/content hashes and refuse missing or corrupt objects (fail closed).
"""
import re
from .objects import EntryPreimage, EvidenceObject, OperationBinding, OperationEvidence, Package, delivery_digest, sha
from .wire import CodecError

NAMESPACE = "r57-registry-candidate-synthetic/"

class StoreError(Exception):
    def __init__(self, code, detail=""): super().__init__("%s %s" % (code, detail)); self.code = code

_HEX64 = re.compile(r"\A[0-9a-f]{64}\Z")
_BUILD = re.compile(r"\A[\x21-\x2e\x30-\x7e]{1,256}\Z")      # candidate store profile: printable ASCII, no space, no "/" (the key separator); NOT an identifier authority

def _hex64(x, what):
    if type(x) is not str or not _HEX64.match(x): raise StoreError("MALFORMED_KEY", what)
    return x
def _bytes(x, what):
    if type(x) is not bytes: raise StoreError("MALFORMED_TYPE", what)
    return x
def _hash(x, what):
    if type(x) is not bytes or len(x) != 32: raise StoreError("MALFORMED_HASH256", what)
    return x
def _build_id(x):
    if type(x) is not str or not _BUILD.match(x): raise StoreError("MALFORMED_KEY", "build_id")
    return x

def build_id_key(build_id):
    """Explicit conversion from OperationBinding.build_id (bytes, length 1..256, any octets, spec 9.7) to this test adapter's key profile (printable ASCII, no space, no "/").
    A candidate ADAPTER constraint, not an adopted identifier policy: a build id outside the profile is REFUSED (never escaped, normalised or hashed into a different identity)."""
    if type(build_id) is not bytes or not 1 <= len(build_id) <= 256: raise StoreError("MALFORMED_KEY", "build_id must be bytes of length 1..256")
    try: text = build_id.decode("ascii")
    except UnicodeDecodeError: raise StoreError("UNREPRESENTABLE_BUILD_ID", "non-ASCII octets: refused, not normalised")
    if not _BUILD.match(text): raise StoreError("UNREPRESENTABLE_BUILD_ID", "outside the adapter key profile: refused, not normalised")
    return text

class CandidateEvidenceStore:
    def __init__(self, backend):
        self._b = backend; self.writes = 0
    def _k(self, kind, ident): return NAMESPACE + kind + "/" + ident
    def _put_content(self, kind, digest_hex, data, check):
        _bytes(data, kind); _hex64(digest_hex, kind)
        if sha(data).hex() != digest_hex: raise StoreError("KEY_CONTENT_MISMATCH", kind)
        check(data)
        key = self._k(kind, digest_hex)
        if self._b.put_if_absent(key, data): self.writes += 1; return "CREATED"
        got = self._b.get(key)
        if got is None: raise StoreError("OBJECT_VANISHED", kind)
        if got[0] == data: return "IDEMPOTENT"
        raise StoreError("CONFLICT_DIFFERENT_CONTENT", kind)
    def _get_content(self, kind, digest_hex, check):
        _hex64(digest_hex, kind); got = self._b.get(self._k(kind, digest_hex))
        if got is None: raise StoreError("MISSING", kind)
        if type(got[0]) is not bytes: raise StoreError("CORRUPT", kind)
        if sha(got[0]).hex() != digest_hex: raise StoreError("CORRUPT", kind)
        check(got[0]); return got[0]
    def put_entry_preimage(self, data): return self._put_content("entry-preimage", sha(_bytes(data, "entry-preimage")).hex(), data, EntryPreimage.decode)
    def get_entry_preimage(self, binding_hash_hex): return self._get_content("entry-preimage", binding_hash_hex, EntryPreimage.decode)
    def put_operation_evidence(self, data): return self._put_content("operation-evidence", sha(_bytes(data, "operation-evidence")).hex(), data, OperationEvidence.decode)
    def get_operation_evidence(self, evidence_digest_hex): return self._get_content("operation-evidence", evidence_digest_hex, OperationEvidence.decode)
    def put_s2_evidence(self, operation_binding_digest, data):
        """Keyed by the OPERATION BINDING digest (first writer wins), not by content: the object must name that same binding."""
        _hash(operation_binding_digest, "operation_binding_digest"); _bytes(data, "s2-evidence")
        try: ev = EvidenceObject.decode(data)
        except CodecError as e: raise StoreError("MALFORMED", e.code)
        if ev.operation_binding_digest != operation_binding_digest: raise StoreError("KEY_CONTENT_MISMATCH", "s2-evidence")
        key = self._k("s2-evidence", operation_binding_digest.hex())
        if self._b.put_if_absent(key, data): self.writes += 1; return "CREATED"
        got = self._b.get(key)
        if got is None: raise StoreError("OBJECT_VANISHED", "s2-evidence")
        if got[0] == data: return "IDEMPOTENT"
        raise StoreError("CONFLICT_DIFFERENT_CONTENT", "s2-evidence")
    def get_s2_evidence(self, operation_binding_digest):
        _hash(operation_binding_digest, "operation_binding_digest"); got = self._b.get(self._k("s2-evidence", operation_binding_digest.hex()))
        if got is None: raise StoreError("MISSING", "s2-evidence")
        if type(got[0]) is not bytes: raise StoreError("CORRUPT", "s2-evidence")
        try: ev = EvidenceObject.decode(got[0])
        except CodecError as e: raise StoreError("CORRUPT", e.code)
        if ev.operation_binding_digest != operation_binding_digest: raise StoreError("CORRUPT", "s2-evidence key/content")
        return got[0]
    def _pointer_value(self, got):
        if type(got[0]) is not bytes or len(got[0]) != 32: raise StoreError("CORRUPT", "attempt-evidence pointer")
        return got[0]
    def freeze_attempt_pointer(self, build_id, evidence_digest):
        """First writer wins. Returns (winner_digest, created). The value must be exactly 32 raw bytes of type bytes (HASH256), on write AND on read."""
        _build_id(build_id); _hash(evidence_digest, "evidence_digest")
        key = self._k("attempt-evidence", build_id)
        if self._b.put_if_absent(key, evidence_digest): self.writes += 1; return evidence_digest, True
        got = self._b.get(key)
        if got is None: raise StoreError("OBJECT_VANISHED", "attempt-evidence")
        return self._pointer_value(got), False
    def freeze_attempt_pointer_checked(self, build_id, evidence_digest):
        """The freeze step that must not outrun its S2: the pointer is written ONLY when the operation-evidence object is stored and the S2 evidence stored for its operation binding IS the delivery that evidence names (result and delivery digests, the delivery
        recomputed from the stored package). An orphan S2 left by an earlier crashed attempt whose delivery differs (a changed challenge gives a different envelope, hence a different delivery digest) is a HELD refusal: nothing is overwritten and the pointer is not
        advanced. The exact retry (same S2 bytes, same evidence) freezes normally. First-writer-wins is unchanged. This is a candidate store rule over supplied bytes, not an atomic commit (I-ATOM-1 held)."""
        _build_id(build_id); _hash(evidence_digest, "evidence_digest")
        try: oe = OperationEvidence.decode(self.get_operation_evidence(evidence_digest.hex()))
        except CodecError as e: raise StoreError("CORRUPT", e.code)
        ev = EvidenceObject.decode(self.get_s2_evidence(oe.operation_binding_digest))
        try: sdd = delivery_digest(Package.decode(ev.delivery_package_bytes).envelope_bytes)
        except CodecError as e: raise StoreError("CORRUPT", e.code)
        if not (ev.result_digest == oe.s2_result_digest and ev.s2_delivery_digest == oe.s2_delivery_digest == sdd): raise StoreError("S2_EVIDENCE_NOT_THE_FROZEN_INPUT_HELD", "stored S2 differs from the delivery the evidence names; nothing overwritten, pointer not advanced")
        return self.freeze_attempt_pointer(build_id, evidence_digest)
    def freeze_attempt_pointer_after_checks(self, binding_bytes, evidence_digest, originating_evidence):
        """TESTS-ONLY (R57 amendment 3): a candidate checked-freeze path with NO production caller; only tests call it, and nothing outside this module may. The CHECKED freeze path: the low-level `freeze_attempt_pointer` / `freeze_attempt_pointer_checked` are NOT a full freeze (they accept an empty canonical query, a foreign package, or any build id). Here the build key is DERIVED from the held operation binding (never supplied) and the whole available Trace B consistency check (binding, package hash, canonical query bytes and digest, result/delivery/companion digests, origin, read-class rules, frozen-evidence match) runs over the STORED S2 and operation evidence BEFORE any pointer is written. Any hold or refusal leaves no pointer and overwrites nothing. Candidate consistency only: B9-B11 authority checks stay HELD, this grants nothing, and it is not an atomic commit (I-ATOM-1 held)."""
        from .checkers import trace_b                       # lazy: checkers never imports the store, so the module graph stays one-way
        if type(binding_bytes) is not bytes: raise StoreError("MALFORMED_KEY", "binding_bytes must be bytes")
        _hash(evidence_digest, "evidence_digest")
        try: key = build_id_key(OperationBinding.decode(binding_bytes).build_id)
        except CodecError as e: raise StoreError("CORRUPT", e.code)
        oe_bytes = self.get_operation_evidence(evidence_digest.hex())
        try: oe = OperationEvidence.decode(oe_bytes)
        except CodecError as e: raise StoreError("CORRUPT", e.code)
        r = trace_b(binding_bytes=binding_bytes, expected_operation_binding_digest=sha(binding_bytes), s2_evidence_bytes=self.get_s2_evidence(oe.operation_binding_digest), operation_evidence_bytes=oe_bytes, frozen_pointer_value=evidence_digest, originating_evidence=originating_evidence)
        if not r.ok: raise StoreError("FREEZE_CHECK_FAILED:" + str(r.code), "the consistency checks did not pass; no pointer written")
        return self.freeze_attempt_pointer_checked(key, evidence_digest)
    def read_attempt_pointer(self, build_id):
        _build_id(build_id); got = self._b.get(self._k("attempt-evidence", build_id))
        if got is None: return None
        return self._pointer_value(got)
    def orphans(self, referenced_evidence_digests):
        """Operation-evidence objects no frozen pointer refers to (partial writes are visible as orphans, never as authority)."""
        out = []
        for k in self._b.list_prefix(self._k("operation-evidence", "")):
            if bytes.fromhex(k.rsplit("/", 1)[1]) not in referenced_evidence_digests: out.append(k)
        return out
