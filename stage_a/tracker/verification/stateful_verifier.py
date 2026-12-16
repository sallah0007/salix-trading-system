"""Independent verification of a materialization record against the bytes actually stored.
Imports only stdlib and this verifier's own independent modules. A static test asserts that."""
from .independent_encoding import enc_bytes, parse
from .independent_hashing import manifest_digest, graph_digest, program_digest, materialization_digest
from .independent_traversal import (stored_structure_violations, type_violations, structure_violations, extracted_ops, extracted_caps, reference_evaluate,
                                    RefEvalError, bits, make_probe)
from .verification_result import _issue_result, PASS, FAIL, INSUFFICIENT_EVIDENCE, SCOPE_MATERIALIZATION

_REC_KEYS = {"feature_key", "feature_version", "instrument", "timeframe", "object_key", "manifest_hash",
             "graph_hash", "program_hash", "byte_length", "probe_batch", "probe_incremental", "materialization_hash"}

# The producer's recorded probe-error taxonomy (re-declared here from the written protocol, NOT imported from the materializer): ONLY these two categories are admissible as a probe result.
# Any other reference diagnostic (an internal fail-closed signal such as an unclassified/mixed outcome, a bad constant, an unknown opcode) is never a comparable category: it can never PASS.
_ADMISSIBLE_PROBE_ERRORS = ("NON_FINITE", "DOMAIN_FAILURE")

def _probe_result_wellformed(v):
    """A recorded probe result is EITHER a list of exact 16-hex-digit binary64 strings / None, OR exactly {"error": <admissible category>}."""
    if type(v) is dict:
        return set(v) == {"error"} and type(v["error"]) is str and v["error"] in _ADMISSIBLE_PROBE_ERRORS
    return type(v) is list and all(x is None or (type(x) is str and len(x) == 16 and all(c in "0123456789abcdef" for c in x)) for x in v)

def probe_for(manifest_bytes: bytes):
    """The probe the materializer must run. Authored here, derived only from the stored manifest bytes."""
    p = parse(manifest_bytes)
    return make_probe(p["inputs"])

_REC_STR = ("feature_key", "feature_version", "instrument", "timeframe", "object_key", "manifest_hash", "graph_hash", "program_hash", "materialization_hash")
def record_shape_problems(record):
    """R103: the exact field set and TYPES of a materialization record, checked BEFORE any indexing, split, concatenation, hashing or lookup (a malformed record from a producer is a typed FAIL, never an IndexError/AttributeError/TypeError that leaves a claim bound). The feature key must be exactly four non-empty segments."""
    if type(record) is not dict: return ["record_not_a_dict"]
    if set(record) != _REC_KEYS: return ["record_field_set"]
    out = [k for k in _REC_STR if type(record[k]) is not str or not record[k]]
    if type(record["byte_length"]) is not int or record["byte_length"] < 0: out.append("byte_length")
    if not out:
        parts = record["feature_key"].split("/")
        if len(parts) != 4 or not all(parts): out.append("feature_key_shape")
    return ["record_field_types:" + ",".join(out)] if out else []

def verify_materialization(*, store_get, record: dict, declared: dict, expect_scope_key: str):
    """store_get(key)->bytes|None.  declared = hashes the producer (Composer) declared for the same attempt.
    expect_scope_key = 'INSTRUMENT/TIMEFRAME/FEATURE_ID/VERSION' the verifier was asked about."""
    checks, reasons = [], []
    def chk(name, ok, why=""):
        checks.append((name, bool(ok)))
        if not ok:
            reasons.append("%s%s" % (name, (":" + why) if why else ""))
        return ok
    subject = {"expect_scope_key": expect_scope_key, "record_manifest_hash": str(record.get("manifest_hash")) if type(record) is dict else "NOT_A_RECORD"}

    if not chk("record_field_set", isinstance(record, dict) and set(record) == _REC_KEYS):
        return _issue_result(FAIL, SCOPE_MATERIALIZATION, subject, checks, reasons)
    _shape = record_shape_problems(record)      # R103: types and shape BEFORE any use; recorded ONLY on failure (the PASS check profile is unchanged)
    if _shape:
        chk("record_field_types", False, _shape[0])
        return _issue_result(FAIL, SCOPE_MATERIALIZATION, subject, checks, reasons)
    chk("materialization_hash_recomputed", materialization_digest(record, enc_bytes) == record["materialization_hash"])      # a free-form hash label is never verified identity
    raw = store_get(record["object_key"])
    if not chk("artifact_present", raw is not None):
        return _issue_result(INSUFFICIENT_EVIDENCE, SCOPE_MATERIALIZATION, subject, checks, reasons)
    chk("object_key_is_content_address", record["object_key"] == "artifact/" + record["manifest_hash"])
    chk("byte_length", len(raw) == record["byte_length"])
    try:
        p = parse(raw)
    except Exception as e:
        chk("artifact_parses", False, str(e))
        return _issue_result(FAIL, SCOPE_MATERIALIZATION, subject, checks, reasons)
    top = {"schema", "feature_id", "feature_version", "instrument", "timeframe", "inputs", "nodes", "output",
           "fit_refs", "declared_opcodes", "declared_capabilities"}
    if not chk("manifest_field_set", isinstance(p, dict) and set(p) == top):
        return _issue_result(FAIL, SCOPE_MATERIALIZATION, subject, checks, reasons)
    stored = stored_structure_violations(p)                                  # typed refusal BEFORE any traversal or digest walk: a malformed stored structure is a FAIL with codes, never an exception and never a PASS
    if stored:                                                               # recorded ONLY on failure: the PASS check profile (PASS_PROFILE) and every valid result are unchanged
        chk("stored_structure_valid", False, ",".join(stored[:8]))
        return _issue_result(FAIL, SCOPE_MATERIALIZATION, subject, checks, reasons)
    chk("artifact_is_canonical_bytes", enc_bytes(p) == raw)
    chk("manifest_hash_recomputed", manifest_digest(raw) == record["manifest_hash"])
    chk("graph_hash_recomputed", graph_digest(p, enc_bytes) == record["graph_hash"])
    chk("program_hash_recomputed", program_digest(p, enc_bytes) == record["program_hash"])
    chk("declared_manifest_hash", declared.get("manifest_hash") == manifest_digest(raw))
    chk("declared_graph_hash", declared.get("graph_hash") == graph_digest(p, enc_bytes))
    chk("declared_program_hash", declared.get("program_hash") == program_digest(p, enc_bytes))
    key = "%s/%s/%s/%s" % (p["instrument"], p["timeframe"], p["feature_id"], p["feature_version"])
    chk("identity_binding_artifact_vs_request", key == expect_scope_key, key)
    chk("identity_binding_record_vs_request",
        "%s/%s/%s/%s" % (record["instrument"], record["timeframe"], record["feature_key"].split("/")[-2], record["feature_version"]) == expect_scope_key
        and record["feature_key"] == expect_scope_key)
    sv = structure_violations(p)
    chk("structure_sound", not sv, ",".join(sv))
    if sv:
        return _issue_result(FAIL, SCOPE_MATERIALIZATION, subject, checks, reasons)
    tv = type_violations(p)
    if tv:
        chk("stored_types_sound", False, ",".join(tv))
        return _issue_result(FAIL, SCOPE_MATERIALIZATION, subject, checks, reasons)
    chk("opcode_declaration_equals_extracted", p["declared_opcodes"] == extracted_ops(p))
    chk("capability_declaration_equals_extracted", p["declared_capabilities"] == extracted_caps(p))
    # numeric equivalence on the verifier's own probe, bit-exact, for both materializer paths
    probe = probe_for(raw)
    try:
        ref = [bits(x) for x in reference_evaluate(p, probe)]
    except RefEvalError as e:
        ref = {"error": str(e)}
    ref_ok = not isinstance(ref, dict) or ref["error"] in _ADMISSIBLE_PROBE_ERRORS
    chk("reference_outcome_admissible", ref_ok, "" if ref_ok else "reference diagnostic %r is not an admissible probe category" % (ref["error"],))     # an internal / unclassified reference error is never comparable, whatever the record says
    for name in ("probe_batch", "probe_incremental"):
        got = record[name]
        wf = chk("probe_result_wellformed_" + name, _probe_result_wellformed(got), "" if _probe_result_wellformed(got) else "not an admissible producer receipt")
        comparable = wf and ref_ok          # an outcome is compared ONLY when the producer's receipt is admissible AND the reference outcome is a comparable category: otherwise no admissible comparison occurred, so the numeric check (the L2 recomputation) can never be True
        if isinstance(ref, dict):
            chk("equivalence_" + name, comparable and got == ref, "reference refused; materializer=%r" % (got,))
        else:
            chk("equivalence_" + name, comparable and isinstance(got, list) and got == ref)
    status = PASS if all(ok for _, ok in checks) else FAIL
    subject["graph_hash"] = record["graph_hash"]
    subject["program_hash"] = record["program_hash"]
    subject["materialization_hash"] = record["materialization_hash"]
    return _issue_result(status, SCOPE_MATERIALIZATION, subject, checks, reasons)
