"""TR-06 / D8: the SUPPLIED verified request-classification source port (Build Plan 3.1 router sits at Tracker<->Composer; its source-owned mapping from the governed request to a classification is NOT defined in any source read).
This module defines NO mapping, predicate or default. It only validates what a SUPPLIED source returns, fail-closed: the result must be a `VerifiedRequestClassification` of exactly this type, bound to EXACTLY this package's order_id and request_id,
carry the exact expected classification string, and name a non-empty source_ref. Anything else (None, raise, foreign object, str-subclass, mismatch, stale order/request) keeps the route HELD. A supplied source is not a qualified provider and
a pass is not acceptance; the pipeline outcome records that in `limits`. The caller's quant_feature_requested flag is never evidence here."""
from dataclasses import dataclass

@dataclass(frozen=True)
class VerifiedRequestClassification:
    order_id: str
    request_id: str
    classification: str
    source_ref: str

def _exact_str(x): return type(x) is str and bool(x.strip())      # exact str, never blank/whitespace-only (a blank source_ref is not a source reference)

def verify_supplied_classification(source, pkg, expected):
    """-> (ok, source_ref, reason). Never raises; every failure is a stable reason string."""
    try: v = source(pkg)
    except Exception: return False, None, "CLASSIFICATION_SOURCE_RAISED"
    if v is None: return False, None, "CLASSIFICATION_SOURCE_NO_ANSWER"
    if type(v) is not VerifiedRequestClassification: return False, None, "CLASSIFICATION_SOURCE_FOREIGN_RESULT"
    if not (_exact_str(v.order_id) and _exact_str(v.request_id) and _exact_str(v.classification) and _exact_str(v.source_ref)): return False, None, "CLASSIFICATION_SOURCE_FIELD_TYPE"
    if v.order_id != pkg.order_id or v.request_id != pkg.request_id: return False, None, "CLASSIFICATION_SOURCE_BOUND_TO_OTHER_REQUEST"
    if v.classification != expected: return False, None, "CLASSIFICATION_SOURCE_CONTRADICTS_ADAPTER:" + v.classification
    return True, v.source_ref, ""
