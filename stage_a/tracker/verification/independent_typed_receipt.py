"""Verify the optional SIM typed PASS against its request using verifier-owned encoding.

The digest checks internal consistency. The supplied mapping and evaluator identities
still require independent qualification. No program or provider authority is inferred.
"""
import hashlib
from .independent_encoding import enc_bytes

_CHECKS = (
    "STATE_SCHEMA_PROGRAM_STATE_TYPES",
    "PARAMETER_SCHEMA_PROGRAM_PARAMETERS",
    "INPUT_DEPENDENCIES_PROGRAM_INPUTS",
    "INVARIANT_PROGRAMS_TYPECHECK",
    "OPERATORS_IN_SHARED_EVALUATOR_SET",
    "PARAMETER_GENERATION_REFIT_RULE_VALID",
    "HEALTH_PROFILE_METRIC_DEFINITIONS_VALID",
    "STEP_CLASS_SET_TRANSITION_PROGRAM_REFS_ONE_TO_ONE",
    "STEP_CLASSIFIER_RETURNS_ONLY_DECLARED_CLASSES",
    "PROJECTION_PROGRAMS_EMIT_ONLY_DECLARED_PROJECTIONS",
    "GOLDEN_VECTORS_TWO_IMPLEMENTATIONS_BIT_EXACT",
)


def _digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def matches_typed_pass(result, expression, typed):
    """Use the row's own typed hash where available, in addition to the expression."""
    if not _digest(expression) or not _digest(typed):
        return False
    try:
        ex, th = result.expression_manifest_hash, result.typed_manifest_hash
        status, checks, digest = result.status, result.checks, result.cert_hash
        if result.qualified is not False or type(status) is not str or status != "PASS":
            return False
        if not (_digest(ex) and ex == expression and _digest(th) and th == typed and _digest(digest)):
            return False
        if type(checks) is not tuple or len(checks) != len(_CHECKS):
            return False
        for check, name in zip(checks, _CHECKS):
            if type(check) is not tuple or any(type(v) is not str for v in check) or check != (name, "PASS", ""):
                return False
        body = dict(expression_manifest_hash=ex, typed_manifest_hash=th, status=status, checks=checks)
        return hashlib.sha256(b"SALIX_TYPED_CERTIFICATION_CANDIDATE_V1\x00" + enc_bytes(body)).hexdigest() == digest
    except Exception:
        return False
