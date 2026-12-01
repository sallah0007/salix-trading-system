"""R56 BATCH 45 (MLCore p997/p998; Contract 605-611 / 2614; Root213): retention + readback of the ORIGINAL CHECKED upstream basis of a learned-derived construction, on the EXISTING acceptance -> delivery path, mirroring the run-provenance convention (run_provenance.py): the basis that `admit`'s supplied metadata readback CHECKED (pinned before any callback) is persisted as a content-checked record in the EXISTING ObjectStore BEFORE acceptance, and `read_basis` re-reads it against an ACCEPTED body (same attempt / manifest / verification / materialization hashes). The consumer-side expected upstream can then come from this stored original instead of a receiver-chosen tuple, and survives NEW pipeline/gateway instances over the same store.
CANDIDATE / UNADMITTED: the key family `upstream-basis/...` and the record shape mirror the existing B17 convention and are NOT a new canonical carrier, hash domain, wire or schema; no GENERATION==VERSION inference; opaque values; the real metadata owner / custody instances stay HELD. A stored basis proves only what the checked package carried when accepted (not provenance of the upstream model itself). Orphans from a run that failed after persistence are keyed per ACTUAL run (verification + attempt), so they cannot block a genuine run, and a consumer only accepts a record that names the ACCEPTED body."""
import copy, hashlib, json
from ..errors import Refusal
from .run_provenance import evidence_bytes, evidence_digest, subject_of
def digest_of(r): return evidence_digest(r)      # existing sha256 over the existing record bytes (B17); no new hash domain
SUBJECT_KEYS = ("attempt_id", "manifest_hash", "verification_hash", "materialization_hash")
def basis_key(verification_hash, attempt_id): return "upstream-basis/%s/%s" % (verification_hash, hashlib.sha256(attempt_id.encode()).hexdigest()[:32])
def record_of(pkg, rec, ver, basis):
    s = subject_of(pkg, rec, ver); return {"subject": {k: s[k] for k in SUBJECT_KEYS}, "basis": copy.deepcopy(basis)}
def store_basis(store, r):
    k = basis_key(r["subject"]["verification_hash"], r["subject"]["attempt_id"])
    try: b = evidence_bytes(r)
    except Exception: raise Refusal(k, code="UPSTREAM_BASIS_NOT_STORABLE")
    try: landed = store.put_if_absent(k, b)
    except Exception:
        try: g = store.get(k)
        except Exception: raise Refusal(k, code="UPSTREAM_BASIS_PERSIST_UNKNOWN_HELD")
        if g is None: raise Refusal(k, code="UPSTREAM_BASIS_PERSIST_FAILED")
        if g[0] != b: raise Refusal(k, code="UPSTREAM_BASIS_DIFFERS_FROM_STORED")
        return
    if not landed:
        g = store.get(k)
        if g is None or g[0] != b: raise Refusal(k, code="UPSTREAM_BASIS_DIFFERS_FROM_STORED")
def read_basis(store, accepted_body, *, with_digest=False):
    """HELD when absent, refused when corrupt or naming another run. Returns the stored checked basis dict (and, with_digest, the digest of the stored record). The record's own check detects corruption only: a self-consistent same-run REPLACEMENT passes it, so reliance on the ORIGINAL needs the anchor (see `expected_upstream_from_retained`)."""
    k = basis_key(accepted_body["verification_hash"], accepted_body["attempt_id"]); g = store.get(k)
    if g is None: raise Refusal(k, code="UPSTREAM_BASIS_HELD:NOT_STORED")
    try:
        d = json.loads(g[0]); r = d["body"]; ok = d["check"] == hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest(); sub = r["subject"]; basis = r["basis"]; assert isinstance(sub, dict) and isinstance(basis, dict)
    except Exception: raise Refusal(k, code="UPSTREAM_BASIS_CORRUPT")
    if not ok: raise Refusal(k, code="UPSTREAM_BASIS_CORRUPT")
    if any(sub.get(f) != accepted_body.get(f) for f in SUBJECT_KEYS): raise Refusal(k, code="UPSTREAM_BASIS_NOT_THIS_ACCEPTED_RUN")
    return (basis, digest_of(r)) if with_digest else basis
def expected_upstream_from_retained(store, journal, feature_key, *, anchor):
    """The consumer-side EXPECTED (upstream_model_id, upstream_generation_id) for the feature, read from the stored checked basis of its ACCEPTED run (journal replay -> accepted body -> `read_basis`) and ANCHORED to the ORIGINAL: `anchor(feature_key, accepted_body) -> digest str` is a SUPPLIED readback held OUTSIDE this store (e.g. the digest the pipeline outcome returned at acceptance, B17 convention); the stored record's digest must equal it, so a self-consistent same-run replacement (own recomputed check) is refused. Reliance on the stored original REQUIRES the anchor: absent/raising/malformed = HELD, differing = refused. A caller-provided replacement digest is not custody proof (the anchor's custody instance stays HELD). HELD when the feature is not accepted or no basis is stored; refuses a corrupt/foreign record or a basis lacking either id. Opaque; no VERSION==GENERATION inference."""
    from ..replay import replay
    if not callable(anchor): raise Refusal(feature_key.key(), code="UPSTREAM_BASIS_ANCHOR_HELD:NOT_SUPPLIED")
    ns = feature_key.namespace(); recs = journal.read_from(1) if journal.head().seq else []
    st = replay(ns, list(recs)).get(feature_key.feature_version)
    if st is None or st.accepted_body is None: raise Refusal(feature_key.key(), code="UPSTREAM_BASIS_HELD:FEATURE_NOT_ACCEPTED")
    body = st.accepted_body
    try: want = anchor(feature_key, body)
    except Exception: raise Refusal(feature_key.key(), code="UPSTREAM_BASIS_ANCHOR_HELD:READBACK_RAISED")
    if not (isinstance(want, str) and want): raise Refusal(feature_key.key(), code="UPSTREAM_BASIS_ANCHOR_HELD:MISSING_OR_MALFORMED")
    b, got = read_basis(store, body, with_digest=True)
    if got != want: raise Refusal(feature_key.key(), code="UPSTREAM_BASIS_DIFFERS_FROM_ANCHORED_ORIGINAL")
    mid, gid = b.get("UPSTREAM_MODEL_ID"), b.get("UPSTREAM_GENERATION_ID")
    if not (isinstance(mid, str) and mid and isinstance(gid, str) and gid): raise Refusal(feature_key.key(), code="UPSTREAM_BASIS_INCOMPLETE")
    return (mid, gid)
