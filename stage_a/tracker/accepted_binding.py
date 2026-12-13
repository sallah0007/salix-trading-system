"""Exact binding of a claimed accepted record to ONE operation (R57 engineering). Used by the separated caller (to SELECT the record) and by Composition (to GUARD an accept_fn outcome before any effect).
A record is bound only when exactly one CANONICAL_ACCEPTED record exists for the key and version, it carries the operation's own key, manifest, attempt and (where supplied) verification, certification, report and claim-witness
references, and (for a claimed record) its sequence and hash equal the claim. Wrong, missing and ambiguous are distinct typed refusals; nothing is inferred from position, ordering or counts."""
from ..errors import Refusal

def _norm(v): return v

def bind_accepted(journal, *, feature_key, manifest_hash, attempt_id, claimed=None, expect=None):
    """Returns (record, body). `expect` maps body field -> exact str the operation holds (verification_hash, certification_hash, safe_intake_report_hash, claim_witness, materialization_hash); a field whose expected value is None is not checked."""
    key, version = feature_key.key(), feature_key.feature_version
    cands = []
    for r in journal.read_from(1):
        if r.kind != "CANONICAL_ACCEPTED": continue
        b = r.body()
        if b.get("feature_version") == version or b.get("feature_key") == key: cands.append((r, b))
    if not cands: raise Refusal(key, code="ACCEPTED_RECORD_MISSING")
    if len(cands) != 1: raise Refusal("%s: %d accepted records" % (key, len(cands)), code="ACCEPTED_RECORD_AMBIGUOUS")
    r, b = cands[0]
    want = {"feature_key": key, "feature_version": version, "manifest_hash": manifest_hash, "attempt_id": attempt_id}
    want.update({k: v for k, v in (expect or {}).items() if v is not None})
    for k, v in want.items():
        if type(b.get(k)) is not str or b.get(k) != v: raise Refusal(k, code="ACCEPTED_RECORD_BINDING_MISMATCH")
    if claimed is not None and (getattr(claimed, "seq", None) != r.seq or getattr(claimed, "record_hash", None) != r.record_hash or getattr(claimed, "kind", None) != "CANONICAL_ACCEPTED"):
        raise Refusal(key, code="ACCEPTED_RECORD_IS_NOT_THE_CLAIMED_ONE")
    return r, b
