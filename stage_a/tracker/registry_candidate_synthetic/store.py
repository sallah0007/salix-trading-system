"""Candidate content-addressed evidence store over the existing test object-store adapters, physically isolated under NAMESPACE.

Writes ONLY immutable content objects and first-writer pointers. It writes no C/N authority journal, consumes no claim and advances nothing.
Reads validate key/content hashes and refuse missing or corrupt objects (fail closed).
"""
from .objects import EntryPreimage, EvidenceObject, OperationBinding, OperationEvidence, sha
from .wire import CodecError

NAMESPACE = "r57-registry-candidate-synthetic/"

class StoreError(Exception):
    def __init__(self, code, detail=""): super().__init__("%s %s" % (code, detail)); self.code = code

class CandidateEvidenceStore:
    def __init__(self, backend):
        self._b = backend; self.writes = 0
    def _k(self, kind, ident): return NAMESPACE + kind + "/" + ident
    def _put_content(self, kind, digest_hex, data, check):
        if sha(data).hex() != digest_hex: raise StoreError("KEY_CONTENT_MISMATCH", kind)
        check(data)
        key = self._k(kind, digest_hex)
        if self._b.put_if_absent(key, data): self.writes += 1; return "CREATED"
        got = self._b.get(key)
        if got is None: raise StoreError("OBJECT_VANISHED", kind)
        if got[0] == data: return "IDEMPOTENT"
        raise StoreError("CONFLICT_DIFFERENT_CONTENT", kind)
    def _get_content(self, kind, digest_hex, check):
        got = self._b.get(self._k(kind, digest_hex))
        if got is None: raise StoreError("MISSING", kind)
        if sha(got[0]).hex() != digest_hex: raise StoreError("CORRUPT", kind)
        check(got[0]); return got[0]
    def put_entry_preimage(self, data): return self._put_content("entry-preimage", sha(data).hex(), data, EntryPreimage.decode)
    def get_entry_preimage(self, binding_hash_hex): return self._get_content("entry-preimage", binding_hash_hex, EntryPreimage.decode)
    def put_operation_evidence(self, data): return self._put_content("operation-evidence", sha(data).hex(), data, OperationEvidence.decode)
    def get_operation_evidence(self, evidence_digest_hex): return self._get_content("operation-evidence", evidence_digest_hex, OperationEvidence.decode)
    def put_s2_evidence(self, operation_binding_digest, data):
        """Keyed by the OPERATION BINDING digest (first writer wins), not by content: the object must name that same binding."""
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
        got = self._b.get(self._k("s2-evidence", operation_binding_digest.hex()))
        if got is None: raise StoreError("MISSING", "s2-evidence")
        try: ev = EvidenceObject.decode(got[0])
        except CodecError as e: raise StoreError("CORRUPT", e.code)
        if ev.operation_binding_digest != operation_binding_digest: raise StoreError("CORRUPT", "s2-evidence key/content")
        return got[0]
    def freeze_attempt_pointer(self, build_id, evidence_digest):
        """First writer wins. Returns (winner_digest, created)."""
        if len(evidence_digest) != 32: raise StoreError("MALFORMED", "evidence_digest")
        key = self._k("attempt-evidence", build_id)
        if self._b.put_if_absent(key, evidence_digest): self.writes += 1; return evidence_digest, True
        got = self._b.get(key)
        if got is None: raise StoreError("OBJECT_VANISHED", "attempt-evidence")
        if len(got[0]) != 32: raise StoreError("CORRUPT", "attempt-evidence pointer")
        return got[0], False
    def read_attempt_pointer(self, build_id):
        got = self._b.get(self._k("attempt-evidence", build_id))
        if got is None: return None
        if len(got[0]) != 32: raise StoreError("CORRUPT", "attempt-evidence pointer")
        return got[0]
    def orphans(self, referenced_evidence_digests):
        """Operation-evidence objects no frozen pointer refers to (partial writes are visible as orphans, never as authority)."""
        out = []
        for k in self._b.list_prefix(self._k("operation-evidence", "")):
            if bytes.fromhex(k.rsplit("/", 1)[1]) not in referenced_evidence_digests: out.append(k)
        return out
