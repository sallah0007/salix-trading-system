"""R56 B17 (Blueprint p9566 = Universal Funnel V2 p162, carried by V3 p106 / V4 p49; V3 p69-72 independent implementation): replay evidence must bind the COMPOSER code SHA + environment AND the EVALUATOR code SHA + environment for THIS run.
OPTIONAL SUPPLIED readback `source(subject) -> dict|None` on the EXISTING VerificationResult -> pipeline route. `subject` is a plain dict naming the ACTUAL run (attempt, build, manifest, verification result hash, materialization hash); the record must ECHO exactly that subject (same run/subject/build) and carry the four provenance fields as non-empty strings.
Missing record = HELD (opted-in path only); malformed/foreign/moving/raising evidence refuses BEFORE acceptance. The record is read ONCE, only an exact plain dict is accepted, and it is deep-copied before use.
NOT claimed: attestation. Strings, function identities and presence are NOT proof of what actually ran; no canonical layout, hash rule, codec, default value or currentness is adopted; real build/deploy identity attestation, the source-owner principal and the actual environment INSTANCES stay HELD. The evaluator-differs-from-composer rule is a CANDIDATE reading of the independence requirement (V3 p69-72, V2 p162) and is a difference check on opaque strings only."""
import copy
PROVENANCE_KEYS = ("composer_code_sha", "composer_environment", "evaluator_code_sha", "evaluator_environment")
SUBJECT_KEYS = ("attempt_id", "build_id", "manifest_hash", "verification_hash", "materialization_hash")

def subject_of(pkg, rec, ver):
    bo = pkg.build_output if isinstance(pkg.build_output, dict) else {}
    return {"attempt_id": pkg.attempt_id, "build_id": bo.get("BUILDER_BUILD_ID"), "manifest_hash": rec["manifest_hash"], "verification_hash": ver.result_hash, "materialization_hash": rec["materialization_hash"]}

def check_run_provenance(subject, source):
    """Returns a list of failure codes (empty = the supplied record is consistent with THIS run). Pure: no journal effect."""
    if any(not isinstance(subject.get(k), str) or not subject[k] for k in SUBJECT_KEYS): return ["RUN_PROVENANCE_SUBJECT_NOT_DERIVABLE_HELD"]            # e.g. a package carrying no build id: the relation cannot be stated, never defaulted
    try: rec = source(dict(subject))
    except Exception: return ["RUN_PROVENANCE_SOURCE_RAISED"]
    if rec is None: return ["RUN_PROVENANCE_HELD:NO_RECORD"]
    if type(rec) is not dict: return ["RUN_PROVENANCE_MALFORMED"]
    try: rec = copy.deepcopy(rec)
    except Exception: return ["RUN_PROVENANCE_MALFORMED"]
    miss = [k for k in PROVENANCE_KEYS if k not in rec or rec[k] in (None, "")]
    if miss: return ["RUN_PROVENANCE_HELD:MISSING:" + ",".join(miss)]
    if any(type(rec[k]) is not str for k in PROVENANCE_KEYS) or any(k in rec and type(rec[k]) is not str for k in SUBJECT_KEYS): return ["RUN_PROVENANCE_MALFORMED"]
    foreign = [k for k in SUBJECT_KEYS if rec.get(k) != subject[k]]
    if foreign: return ["RUN_PROVENANCE_FOREIGN_TO_THIS_RUN:" + ",".join(foreign)]
    if rec["evaluator_code_sha"] == rec["composer_code_sha"]: return ["RUN_PROVENANCE_EVALUATOR_NOT_INDEPENDENT_OF_COMPOSER"]
    return []
