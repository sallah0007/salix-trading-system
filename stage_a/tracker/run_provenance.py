"""R56 B17 (Blueprint p9566 = Universal Funnel V2 p162, carried by V3 p106 / V4 p49; V3 p69-72 independent implementation): replay evidence must bind the COMPOSER code SHA + environment AND the EVALUATOR code SHA + environment for THIS run.
OPTIONAL SUPPLIED readback `source(subject) -> dict|None` on the EXISTING VerificationResult -> pipeline route. `subject` is a plain dict naming the ACTUAL run (attempt, build, manifest, verification result hash, materialization hash); the record must ECHO exactly that subject (same run/subject/build) and carry the four provenance fields as non-empty strings.
Missing record = HELD (opted-in path only); malformed/foreign/moving/raising evidence refuses BEFORE acceptance. The record is read ONCE, only an exact plain dict is accepted, and it is deep-copied before use.
NOT claimed: attestation. Strings, function identities and presence are NOT proof of what actually ran; no canonical layout, hash rule, codec, default value or currentness is adopted; real build/deploy identity attestation, the source-owner principal and the actual environment INSTANCES stay HELD. INDEPENDENCE (UFV4 p70 'implementation-independent evaluator path', p71 'no reuse of Builder core routines'): NO equality or inequality between the two supplied code identities is enforced (separate implementations may share a repository/build SHA, and different SHAs do not prove independent core operations). The source-defined relationship is carried ONLY by a second OPTIONAL SUPPLIED relation readback `independence_source(subject_with_identities) -> dict|None` bound to THIS run and BOTH identities: evaluator_implementation_independent must be exactly True and builder_core_routines_reused exactly False. Without that source the relation is simply NOT claimed.
ANCHOR: a record's own content check only detects corruption (anyone can recompute it). The ORIGINAL evidence digest is therefore returned on the outcome (`provenance_evidence_digest`) and publish may compare against an OPTIONAL SUPPLIED anchor readback held OUTSIDE the evidence record; absent/malformed/raising anchor = HELD/refused, no caller-selected checksum is its own authority.
EVIDENCE LINKAGE: the checked record (and the independence record when supplied) is persisted as a content-checked record under `run-provenance/<verification_hash>` in the EXISTING ObjectStore BEFORE acceptance; `read_evidence` re-reads it against an ACCEPTED body (same attempt/manifest/verification/materialization) so a later publish/consume can refuse a missing, foreign or drifted record. Journal bodies and replay.py are UNCHANGED (historical bodies preserved); the SUPPLIED layout here is a labelled test/representation choice, not a normative wire format."""
import copy, hashlib, json
from ..errors import Refusal
PROVENANCE_KEYS = ("composer_code_sha", "composer_environment", "evaluator_code_sha", "evaluator_environment")
SUBJECT_KEYS = ("attempt_id", "build_id", "manifest_hash", "verification_hash", "materialization_hash")

def subject_of(pkg, rec, ver):
    bo = pkg.build_output if isinstance(pkg.build_output, dict) else {}
    return {"attempt_id": pkg.attempt_id, "build_id": bo.get("BUILDER_BUILD_ID"), "manifest_hash": rec["manifest_hash"], "verification_hash": ver.result_hash, "materialization_hash": rec["materialization_hash"]}

INDEP_FIELDS = ("evaluator_implementation_independent", "builder_core_routines_reused")
def _read_once(source, arg):
    try: rec = source(arg)
    except Exception: return None, "SOURCE_RAISED"
    if rec is None: return None, "HELD:NO_RECORD"
    if type(rec) is not dict: return None, "MALFORMED"
    try: return copy.deepcopy(rec), None
    except Exception: return None, "MALFORMED"

def check_run_provenance(subject, source, independence_source=None):
    """Returns (failure codes, checked evidence dict|None). Empty codes = consistent with THIS run. Pure: no journal/store effect."""
    if any(not isinstance(subject.get(k), str) or not subject[k] for k in SUBJECT_KEYS): return ["RUN_PROVENANCE_SUBJECT_NOT_DERIVABLE_HELD"], None            # e.g. a package carrying no build id: the relation cannot be stated, never defaulted
    rec, err = _read_once(source, dict(subject))
    if err: return ["RUN_PROVENANCE_" + err], None
    miss = [k for k in PROVENANCE_KEYS if k not in rec or rec[k] in (None, "")]
    if miss: return ["RUN_PROVENANCE_HELD:MISSING:" + ",".join(miss)], None
    if any(type(rec[k]) is not str for k in PROVENANCE_KEYS) or any(k in rec and type(rec[k]) is not str for k in SUBJECT_KEYS): return ["RUN_PROVENANCE_MALFORMED"], None
    foreign = [k for k in SUBJECT_KEYS if rec.get(k) != subject[k]]
    if foreign: return ["RUN_PROVENANCE_FOREIGN_TO_THIS_RUN:" + ",".join(foreign)], None
    ev = {"subject": dict(subject), "provenance": {k: rec[k] for k in PROVENANCE_KEYS}, "independence": None}
    if independence_source is not None:
        arg = dict(subject, **{k: rec[k] for k in ("composer_code_sha", "evaluator_code_sha")})
        ind, err = _read_once(independence_source, arg)
        if err: return ["RUN_INDEPENDENCE_" + err], None
        if any(type(ind.get(k)) is not bool for k in INDEP_FIELDS) or any(k in ind and type(ind[k]) is not str for k in SUBJECT_KEYS + ("composer_code_sha", "evaluator_code_sha")): return ["RUN_INDEPENDENCE_MALFORMED"], None
        foreign = [k for k in arg if ind.get(k) != arg[k]]
        if foreign: return ["RUN_INDEPENDENCE_FOREIGN_TO_THIS_RUN_OR_IMPLEMENTATIONS:" + ",".join(foreign)], None
        if ind["evaluator_implementation_independent"] is not True or ind["builder_core_routines_reused"] is not False: return ["RUN_INDEPENDENCE_RELATION_FALSE"], None
        ev["independence"] = {k: ind[k] for k in INDEP_FIELDS}
    return [], ev

# ---- evidence linkage over the EXISTING ObjectStore (SUPPLIED labelled layout; not a normative wire format)
def evidence_key(verification_hash, attempt_id): return "run-provenance/%s/%s" % (verification_hash, hashlib.sha256(attempt_id.encode()).hexdigest()[:32])      # per ACTUAL run (verification hash + attempt): an orphan from a failed attempt cannot block a genuine fresh attempt that shares the verification hash
def evidence_bytes(ev):
    body = json.dumps(ev, sort_keys=True, separators=(",", ":")); return json.dumps({"body": ev, "check": hashlib.sha256(body.encode()).hexdigest()}, sort_keys=True, separators=(",", ":")).encode()
def evidence_digest(ev): return hashlib.sha256(evidence_bytes(ev)).hexdigest()          # existing sha256 over the existing record bytes; the ORIGINAL digest is returned on the outcome so an ANCHOR OUTSIDE this store can hold it
def store_evidence(store, ev):
    k = evidence_key(ev["subject"]["verification_hash"], ev["subject"]["attempt_id"]); b = evidence_bytes(ev)
    try: landed = store.put_if_absent(k, b)
    except Exception:                                  # unknown commit (Blueprint p812-817): resolve by ObjectStore READBACK, never guess
        try: g = store.get(k)
        except Exception: raise Refusal(k, code="RUN_PROVENANCE_PERSIST_UNKNOWN_HELD")
        if g is None: raise Refusal(k, code="RUN_PROVENANCE_PERSIST_FAILED")                    # genuinely absent: nothing landed (original evidence is never written/deleted to make a retry pass)
        if g[0] != b: raise Refusal(k, code="RUN_PROVENANCE_RECORD_DIFFERS_FROM_STORED")
        return
    if not landed:
        g = store.get(k)
        if g is None or g[0] != b: raise Refusal(k, code="RUN_PROVENANCE_RECORD_DIFFERS_FROM_STORED")
def read_evidence(store, accepted_body, *, require_independence=False, expected_digest=None, anchor_required=False):
    """Re-reads the stored evidence of an ACCEPTED run and checks it names exactly that run. HELD when absent, refused when corrupt/foreign. Never defaults."""
    k = evidence_key(accepted_body["verification_hash"], accepted_body["attempt_id"]); g = store.get(k)
    if g is None: raise Refusal(k, code="RUN_PROVENANCE_EVIDENCE_HELD:NOT_STORED")
    try:
        d = json.loads(g[0]); ev = d["body"]; ok = d["check"] == hashlib.sha256(json.dumps(ev, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        sub = ev["subject"]; prov = ev["provenance"]; assert isinstance(sub, dict) and isinstance(prov, dict) and all(k2 in prov for k2 in PROVENANCE_KEYS)
    except Exception: raise Refusal(k, code="RUN_PROVENANCE_EVIDENCE_CORRUPT")
    if not ok: raise Refusal(k, code="RUN_PROVENANCE_EVIDENCE_CORRUPT")
    if any(sub.get(f) != accepted_body.get(f) for f in ("attempt_id", "manifest_hash", "verification_hash", "materialization_hash")): raise Refusal(k, code="RUN_PROVENANCE_EVIDENCE_NOT_THIS_ACCEPTED_RUN")
    if require_independence and ev.get("independence") is None: raise Refusal(k, code="RUN_INDEPENDENCE_EVIDENCE_HELD:NOT_STORED")
    if ev.get("independence") is not None and (ev["independence"].get("evaluator_implementation_independent") is not True or ev["independence"].get("builder_core_routines_reused") is not False): raise Refusal(k, code="RUN_INDEPENDENCE_RELATION_FALSE")
    if expected_digest is not None or anchor_required:
        if type(expected_digest) is not str or not expected_digest: raise Refusal(k, code="RUN_PROVENANCE_ANCHOR_HELD:NO_EXPECTED_DIGEST")             # an opted-in anchor with nothing to compare is HELD, never skipped
        if evidence_digest(ev) != expected_digest: raise Refusal(k, code="RUN_PROVENANCE_EVIDENCE_DIFFERS_FROM_ANCHORED_ORIGINAL")                      # a self-consistent replacement (own recomputed check) is not the original evidence
    return ev
