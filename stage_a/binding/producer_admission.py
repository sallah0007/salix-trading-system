"""Seven-field producer binding ADMISSION against a SUPPLIED authoritative lookup (C25 register: 'Missing is UNSATISFIED'). Different object from Composer 27/28 BUILD_OUTPUT_PACKAGE conformance: a producer binding names the producer interface a payload field comes from;
a build-output package is evidence about one build. Neither passing implies the other.
Admission here is EXACT EQUALITY, field by field, between the presented record and the record a supplied `authority(scope, interface_id, version)` returns for that exact key (None -> UNSATISFIED_NO_AUTHORITY_RECORD). It does not parse `validity/supersession` (no grammar in any source
read): the authority record is the only judge, and an authority record whose validity/supersession differs from the presented one is a mismatch, never a pass. Nothing supplies the authority here: the lookup is a SOURCE-OWNED input (governed Drive record is Manager-only), so every
decision is labelled `qualified=False` and `authority_source_ref` must be supplied and is echoed, never defaulted."""
import copy
from dataclasses import dataclass
from ..errors import Refusal
from .producer_binding import check_shape, SEVEN_FIELDS
ADMITTED_AGAINST_SUPPLIED_AUTHORITY, UNSATISFIED = "ADMITTED_AGAINST_SUPPLIED_AUTHORITY", "UNSATISFIED"

@dataclass(frozen=True)
class AdmissionDecision:
    status: str; reason: str; authority_source_ref: str; qualified: bool = False

def admit(rec, authority, authority_source_ref) -> AdmissionDecision:
    if not (isinstance(authority_source_ref, str) and authority_source_ref.strip()) or not callable(authority): raise Refusal("authority", code="PRODUCER_ADMISSION_AUTHORITY_NOT_SUPPLIED")
    try: check_shape(rec)
    except Refusal as e: return AdmissionDecision(UNSATISFIED, "SHAPE:" + e.code, authority_source_ref)
    orig = copy.deepcopy(rec)                                                  # R55 (review of #170/#172): pin the COMPLETE validated binding BEFORE any external lookup. Structured fields carry nested containers, so the callback must never see (or be able to change) the caller's live objects or the copy compared below
    try: a = authority(copy.deepcopy(orig["scope"]), copy.deepcopy(orig["interface_id"]), copy.deepcopy(orig["version"]))      # detached, per-argument copies: a callback mutating its inputs changes nothing we compare
    except Exception: return AdmissionDecision(UNSATISFIED, "AUTHORITY_LOOKUP_RAISED", authority_source_ref)                  # a raising authority admits nothing (safe failure; no grammar of errors invented)
    if a is None: return AdmissionDecision(UNSATISFIED, "UNSATISFIED_NO_AUTHORITY_RECORD", authority_source_ref)
    try: a = copy.deepcopy(a); check_shape(a)
    except Refusal as e: return AdmissionDecision(UNSATISFIED, "AUTHORITY_RECORD_MALFORMED:" + e.code, authority_source_ref)      # a malformed authority answer admits nothing
    except Exception: return AdmissionDecision(UNSATISFIED, "AUTHORITY_RECORD_MALFORMED:UNCOPYABLE", authority_source_ref)
    diff = [f for f in SEVEN_FIELDS if orig[f] != a[f]]                       # EXACT original validated binding vs the detached answer
    return AdmissionDecision(UNSATISFIED, "FIELD_MISMATCH:" + ",".join(diff), authority_source_ref) if diff else AdmissionDecision(ADMITTED_AGAINST_SUPPLIED_AUTHORITY, "", authority_source_ref)
