"""R40: the ACTUAL separated tracker-materializer / tracker-verifier / tracker-acceptance handlers (run INSIDE `worker_child` processes by the `ProcessSupervisor`), as opposed to the marker handlers of the process harness. Reference-only IPC: the job carries governing (name, hash) refs; every input is re-read from the SHARED store by canonical ref and RE-HASHED; nothing rides in the message.
  materialize ("manifest", mh)                                    : re-read manifest bytes, independent digest must equal mh, certify, `StatefulMaterializer.materialize` (the real library), write the materialization record write-if-absent (a differing duplicate is an IntegrityFailure) + a pointer `sep/mat-by-manifest/<mh>`;
  verify      ("materialization", matH) ("declared", mh)          : re-read the record, bind matH, run the real independent `verify_materialization`; ONLY a PASS writes `sep/verification/<result_hash>` + pointer; any other status raises (never recorded as acceptance input);
  accept      ("verification", rh) ("materialization", matH) ("acceptin", mh) : re-read both, bind them to each other and to the stored acceptance input, then call the REAL `TrackerPipeline._accept` (claim/witness check, fence check before and at commit, CAS append, unknown-commit recovery, idempotent replay).
Shared state is ONE directory (`SALIX_SEP_ROOT`) through the labelled TEST adapter `FileObjectStore`, wrapped in `SimulationStore` (physical SIM isolation); the QUALIFIED path stays held. `SALIX_SEP_CRASH_ONCE_DIR` is a TEST hook: after the effect and BEFORE the reply the process exits once per job (crash-after-effect). No principal, host, deployment or provider is created or claimed; the claims trust anchor is read from a TEST object `sep/anchor`, not a governed source."""
import json, os, types
from ..errors import Refusal, IntegrityFailure
from ..storage.byte_primitives import canonical_bytes, domain_hash
from ..storage.file_object_store import FileObjectStore
from ..storage.authority_class import SimulationStore, approve_test_adapter
from ..storage.keys import artifact_key
from ..identifiers import FeatureKey, Scope
from ..composer.expression.manifest import Manifest
from ..tracker.verification.independent_encoding import parse
from ..tracker.verification.independent_hashing import manifest_digest, materialization_digest
from ..tracker.verification.independent_encoding import enc_bytes
from ..tracker.verification.verification_result import make_result, split_levels, PASS, SCOPE_MATERIALIZATION
from ..tracker.verification.stateful_verifier import verify_materialization, probe_for
from ..tracker.materialization.stateful_materializer import StatefulMaterializer
from ..tracker.quant_certification import certify
approve_test_adapter(FileObjectStore)
def _store(): return SimulationStore(FileObjectStore(os.environ["SALIX_SEP_ROOT"]))
def K(kind, h): return "sep/%s/%s" % (kind, h)
def _ref(job, name):
    v = [h for n, h in job.governing_refs if n == name]
    if len(v) != 1 or not isinstance(v[0], str) or not v[0]: raise Refusal(name, code="SEP_JOB_REF_MISSING_OR_DUPLICATE")
    return v[0]
def _load(raw, code):
    """Strict typed parse of a retained JSON object BEFORE any lossy conversion: invalid UTF-8, malformed JSON, duplicate keys, floats and NaN/Infinity are all one typed refusal (never a decode exception)."""
    try:
        if type(raw) is not bytes: raise ValueError("not bytes")
        return parse(raw)
    except (ValueError, TypeError, RecursionError): raise Refusal("retained evidence", code=code)
def _load_canonical(raw, code):
    """`_load`, then the stored bytes must be EXACTLY what the canonical writer produces for the parsed value (`canonical_bytes`): a trailing LF, re-spacing, re-ordering or any other re-encoding of the same value is a different byte string and is refused before it is relied on."""
    v = _load(raw, code)
    try: ok = canonical_bytes(v) == raw
    except (ValueError, TypeError, RecursionError): ok = False
    if not ok: raise Refusal("retained evidence", code="SEP_EVIDENCE_NOT_CANONICAL_BYTES")
    return v
def _hex_ref(raw, code):
    """A retained pointer is exactly 64 lowercase hex characters of ASCII; anything else (0xff, a short or foreign string) is a typed refusal."""
    try: v = raw.decode("ascii")
    except (UnicodeDecodeError, AttributeError): raise Refusal("pointer", code=code)
    if len(v) != 64 or any(c not in "0123456789abcdef" for c in v): raise Refusal("pointer", code=code)
    return v
def _opt_ref(job, name):
    v = [h for n, h in job.governing_refs if n == name]
    if len(v) > 1 or (v and not (isinstance(v[0], str) and v[0])): raise Refusal(name, code="SEP_JOB_REF_MISSING_OR_DUPLICATE")
    return v[0] if v else None
ACCEPTIN_FIELDS = frozenset(("manifest_hash", "operation", "request_id", "attempt_id", "instrument", "timeframe", "feature_id", "feature_version", "cert_hash", "report_hash"))
def operation_id(request_id, attempt_id, manifest_hash):
    """The operation-bound id of one acceptance: derived by the CALLER and re-derived by the CHILD from the staged input's own request, attempt and manifest."""
    return domain_hash("SALIX_SEP_OPERATION_V1", canonical_bytes({"request_id": request_id, "attempt_id": attempt_id, "manifest_hash": manifest_hash}))
def acceptin_digest(payload):
    """Digest of the WHOLE canonical staged acceptance input; the caller derives it from what it staged and carries it in the reference-only accept job, so a later change to ANY staged field is a mismatch the child sees before it spends or appends."""
    return domain_hash("SALIX_SEP_ACCEPTIN_DIGEST_V1", canonical_bytes(payload))
def _get(store, key, code):
    g = store.get(key)
    if g is None: raise Refusal(key, code=code)
    return g[0]
def _put_once(store, key, data):
    if not store.put_if_absent(key, data):
        g = store.get(key)
        if g is None or g[0] != data: raise IntegrityFailure("%s holds different bytes" % key)
def _crash_after_effect(job):
    d = os.environ.get("SALIX_SEP_CRASH_ONCE_DIR")
    if d:
        m = os.path.join(d, job.job_id + ".crashed")
        if not os.path.exists(m): open(m, "w").close(); os._exit(9)
def materialize(job):
    store = _store(); mh = _ref(job, "manifest"); raw = _get(store, artifact_key(mh), "SEP_MANIFEST_ABSENT")
    if manifest_digest(raw) != mh: raise Refusal(mh, code="SEP_MANIFEST_HASH_MISMATCH")
    p = parse(raw); m = Manifest.from_dict(p); probe = probe_for(raw); cert = certify(m, probe)
    if cert.status != "CERTIFIED": raise Refusal(mh, code="SEP_CERTIFICATION_NOT_CERTIFIED")
    rec = StatefulMaterializer(store).materialize(m, probe)
    if rec["manifest_hash"] != mh: raise Refusal(mh, code="SEP_MATERIALIZED_MANIFEST_DIFFERS")
    _put_once(store, K("materialization", rec["materialization_hash"]), canonical_bytes(rec)); _put_once(store, K("mat-by-manifest", mh), rec["materialization_hash"].encode()); _crash_after_effect(job)
def verify(job):
    store = _store(); matH = _ref(job, "materialization"); mh = _ref(job, "declared"); rec = _load_canonical(_get(store, K("materialization", matH), "SEP_MATERIALIZATION_ABSENT"), "SEP_MATERIALIZATION_MALFORMED")
    if rec.get("materialization_hash") != matH or rec.get("manifest_hash") != mh: raise Refusal(matH, code="SEP_MATERIALIZATION_REF_MISMATCH")
    declared = _load_canonical(_get(store, K("declared", mh), "SEP_DECLARED_ABSENT"), "SEP_DECLARED_MALFORMED")
    ver = verify_materialization(store_get=lambda k: (lambda g: None if g is None else g[0])(store.get(k)), record=rec, declared={k: declared[k] for k in ("manifest_hash", "graph_hash", "program_hash")}, expect_scope_key=declared["scope_key"])
    if ver.status != "PASS": raise Refusal(",".join(ver.reasons), code="SEP_VERIFICATION_NOT_PASS")
    _put_once(store, K("verification", ver.result_hash), canonical_bytes(_receipt(ver, matH))); _put_once(store, K("ver-by-mat", matH), ver.result_hash.encode()); _crash_after_effect(job)
RECEIPT_ENCODING = "R41_CANDIDATE_VERIFICATION_RECEIPT_V1"          # CANDIDATE encoding of the verifier's typed result so a consumer can re-derive its hash; not a normative byte format
def _receipt(ver, matH):
    return {"encoding": RECEIPT_ENCODING, "result_hash": ver.result_hash, "materialization_hash": matH, "status": ver.status, "scope": ver.scope, "subject": [list(x) for x in ver.subject], "checks": [[a, bool(b)] for a, b in ver.checks], "reasons": list(ver.reasons)}
def _exact_eq(a, b):
    """Type-exact structural equality of two parsed JSON values (a bool is not an int, a str is not a bool, a list is not a dict)."""
    if type(a) is not type(b): return False
    if type(a) is list: return len(a) == len(b) and all(_exact_eq(x, y) for x, y in zip(a, b))
    if type(a) is dict: return set(a) == set(b) and all(_exact_eq(a[k], b[k]) for k in a)
    return a == b
def _check_bindings(store, rh, matH, mh, rec, ver):
    """The acceptor does NOT rerun the verifier/materializer; it independently re-derives (hash arithmetic only) that what it was handed is the exact content-addressed record, artifact and receipt, and that the verifier handler (not the caller) linked this receipt to this materialization."""
    why = lambda c: Refusal(rh, code=c)
    if not isinstance(rec, dict) or materialization_digest(rec, enc_bytes) != matH or rec.get("materialization_hash") != matH: raise why("SEP_ACCEPT_RECORD_NOT_CONTENT_ADDRESSED")
    if rec.get("manifest_hash") != mh or rec.get("object_key") != "artifact/" + mh: raise why("SEP_ACCEPT_REFS_DO_NOT_BIND")
    art = store.get(artifact_key(mh))
    if art is None or manifest_digest(art[0]) != mh: raise why("SEP_ACCEPT_ARTIFACT_NOT_CONTENT_ADDRESSED")
    if not (isinstance(ver, dict) and set(ver) == {"encoding", "result_hash", "materialization_hash", "status", "scope", "subject", "checks", "reasons"} and ver["encoding"] == RECEIPT_ENCODING and ver["result_hash"] == rh and ver["materialization_hash"] == matH): raise why("SEP_ACCEPT_RECEIPT_MALFORMED_OR_MISADDRESSED")
    # R57 amendment 3 items 2-3: TYPED checks first (no lossy bool()/dict() conversion), then a FAITHFUL re-encoding of the re-derived result must equal the stored receipt exactly
    subj, chks, rsn = ver["subject"], ver["checks"], ver["reasons"]
    if not (type(ver["status"]) is str and type(ver["scope"]) is str and type(subj) is list and type(chks) is list and type(rsn) is list): raise why("SEP_ACCEPT_RECEIPT_MALFORMED_OR_MISADDRESSED")
    if not all(type(x) is list and len(x) == 2 and type(x[0]) is str for x in subj) or len({x[0] for x in subj}) != len(subj): raise why("SEP_ACCEPT_RECEIPT_SUBJECT_NOT_A_UNIQUE_KEYED_LIST")
    if not all(type(x) is list and len(x) == 2 and type(x[0]) is str and type(x[1]) is bool for x in chks): raise why("SEP_ACCEPT_RECEIPT_CHECK_NOT_A_NAMED_BOOL")
    if not all(type(x) is str for x in rsn): raise why("SEP_ACCEPT_RECEIPT_REASON_NOT_STRING")
    try: res = make_result(ver["status"], ver["scope"], {k: v for k, v in subj}, [(a, b) for a, b in chks], rsn)
    except Exception: raise why("SEP_ACCEPT_RECEIPT_MALFORMED_OR_MISADDRESSED")
    if res.result_hash != rh: raise why("SEP_ACCEPT_RECEIPT_HASH_NOT_REDERIVED")
    if not _exact_eq(ver, _receipt(res, matH)): raise why("SEP_ACCEPT_RECEIPT_NOT_THE_CANONICAL_ENCODING")
    sub = dict(res.subject)
    if res.status != PASS or res.scope != SCOPE_MATERIALIZATION or split_levels(res) != ("PASS", "PASS") or not all(ok for _, ok in res.checks): raise why("SEP_ACCEPT_RECEIPT_NOT_A_COMPLETE_PASS")
    if sub.get("materialization_hash") != matH or sub.get("graph_hash") != rec.get("graph_hash") or sub.get("program_hash") != rec.get("program_hash") or sub.get("record_manifest_hash") != mh: raise why("SEP_ACCEPT_RECEIPT_SUBJECT_DIFFERS_FROM_RECORD")
    mlink = store.get(K("mat-by-manifest", mh))          # BOTH producer links are checked here, by the child before it spends and by the caller on readback
    if mlink is None or _hex_ref(mlink[0], "SEP_ACCEPT_MATERIALIZATION_NOT_LINKED_BY_MATERIALIZER_HANDLER") != matH: raise why("SEP_ACCEPT_MATERIALIZATION_NOT_LINKED_BY_MATERIALIZER_HANDLER")
    link = store.get(K("ver-by-mat", matH))
    if link is None or _hex_ref(link[0], "SEP_ACCEPT_RECEIPT_NOT_LINKED_BY_VERIFIER_HANDLER") != rh: raise why("SEP_ACCEPT_RECEIPT_NOT_LINKED_BY_VERIFIER_HANDLER")
    dg = _load_canonical(_get(store, K("declared", mh), "SEP_DECLARED_ABSENT"), "SEP_DECLARED_MALFORMED")          # R57 amendment 5 item 4: the staged DECLARATION is read at THIS boundary too (the verify child read it earlier): canonical writer bytes, exact fields, and equal to the record the verified receipt bound
    if not (type(dg) is dict and set(dg) == {"manifest_hash", "graph_hash", "program_hash", "scope_key"} and all(type(v) is str and v for v in dg.values())): raise why("SEP_ACCEPT_DECLARED_NOT_EXACT")
    if dg["manifest_hash"] != mh or dg["graph_hash"] != rec.get("graph_hash") or dg["program_hash"] != rec.get("program_hash") or dg["scope_key"] != rec.get("feature_key"): raise why("SEP_ACCEPT_DECLARED_DIFFERS_FROM_RECORD")
def accept(job):
    from tracker_component.claims import ClaimService
    from tracker_component.order import TrustAnchor
    from ..coordination.object_store_journal import ObjectStoreJournal
    from ..tracker.registry import FeatureJournalSet
    from ..tracker.pipeline import TrackerPipeline
    from ..clocks import FixedClock
    from ..observability import EventSink
    store = _store(); rh, matH, aid = _ref(job, "verification"), _ref(job, "materialization"), _ref(job, "acceptin")
    rec = _load_canonical(_get(store, K("materialization", matH), "SEP_MATERIALIZATION_ABSENT"), "SEP_MATERIALIZATION_MALFORMED"); ver = _load_canonical(_get(store, K("verification", rh), "SEP_VERIFICATION_ABSENT"), "SEP_VERIFICATION_MALFORMED")
    ai_raw = _get(store, K("acceptin", aid), "SEP_ACCEPTIN_ABSENT"); ai = _load_canonical(ai_raw, "SEP_ACCEPTIN_MALFORMED"); a = _load_canonical(_get(store, "sep/anchor", "SEP_ANCHOR_ABSENT"), "SEP_ANCHOR_MALFORMED")
    if not isinstance(ai, dict) or not isinstance(a, dict): raise Refusal(aid, code="SEP_ACCEPTIN_MALFORMED")
    dig = _opt_ref(job, "acceptdigest")
    if "operation" in ai or dig is not None:
        # BOUND (operation) input, the only form the caller stages: EVERY field is present and typed, the key is RE-DERIVED from the input's own request, attempt and manifest, and the whole canonical payload equals the digest the caller derived and carried in the job. Checked BEFORE any claim spend or journal append. No privileged-access or atomicity claim is made.
        if set(ai) != ACCEPTIN_FIELDS or not all(type(v) is str and v for v in ai.values()): raise Refusal(aid, code="SEP_ACCEPTIN_FIELDS_NOT_EXACT")
        if operation_id(ai["request_id"], ai["attempt_id"], ai["manifest_hash"]) != aid or ai["operation"] != aid: raise Refusal(aid, code="SEP_ACCEPTIN_NOT_BOUND_TO_ITS_KEY")
        if dig is None: raise Refusal(aid, code="SEP_ACCEPTIN_DIGEST_REF_MISSING")          # a bound input with no caller digest is NEVER downgraded to the unchecked legacy form
        if acceptin_digest(ai) != dig: raise Refusal(aid, code="SEP_ACCEPTIN_DIFFERS_FROM_THE_CALLER_DERIVED_DIGEST")
        mh = ai["manifest_hash"]
    else:
        # LEGACY input (handler-level tests only; scoped, never produced by the caller): keyed by the manifest hash, no operation field, no digest. It cannot be reached by stripping the digest from a bound input: a bound input names an operation.
        if not all(isinstance(ai.get(k), str) and ai[k] for k in ("request_id", "attempt_id", "instrument", "timeframe", "feature_id", "feature_version", "cert_hash", "report_hash")) or ai.get("manifest_hash", aid) != aid: raise Refusal(aid, code="SEP_ACCEPTIN_FIELDS_NOT_EXACT")
        mh = aid
    _check_bindings(store, rh, matH, mh, rec, ver)
    fk = FeatureKey(Scope(ai["instrument"], ai["timeframe"]), ai["feature_id"], ai["feature_version"])
    if fk.key() != rec["feature_key"]: raise Refusal(fk.key(), code="SEP_ACCEPT_FEATURE_DIFFERS_FROM_MATERIALIZATION")
    cj = ObjectStoreJournal(store, "claims", "claims-writer"); cj.acquire_epoch()
    pipe = TrackerPipeline(store=store, claims=ClaimService(cj, TrustAnchor(frozenset(a["issuers"]), a["binding"])), journals=FeatureJournalSet(store, "tracker-1"), clock=FixedClock(), events=EventSink(), simulation=True)
    pipe._accept(types.SimpleNamespace(request_id=ai["request_id"], attempt_id=ai["attempt_id"]), types.SimpleNamespace(feature_key=fk), types.SimpleNamespace(cert_hash=ai["cert_hash"]), rec, types.SimpleNamespace(result_hash=rh), {"FINAL_REPORT_HASH": ai["report_hash"]}); _crash_after_effect(job)
