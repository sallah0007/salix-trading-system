"""R56: INTERNAL CANDIDATE evidence of the FW/ML carried-upstream decision (BuildPlan s14A: CARRIED_UPSTREAM_STATE is recorded as carried evidence and never overwrites the subject's LOCAL_STATE).
A frozen record of the decision the owning delivery body just computed (exact consumer kind/manifest id, consumed feature id/version, supplier use, impact verdict/failed subject/via/reason). NOT a normative wire/schema/status, hash, time, principal or authority; it carries no
LOCAL_STATE and never mutates one; a supplied sink is evidence only (not durable/custodied/admitted Health). Real sink/custody/profile/time/principal/codec instances remain HELD."""
from dataclasses import dataclass
from typing import Tuple
from ..errors import Refusal

NOT_EVALUATED = "NOT_EVALUATED"


@dataclass(frozen=True)
class CarriedEvidenceRecord:
    AUTHORITATIVE = False
    consumer_kind: str
    consumer_manifest_id: str
    feature_id: bytes
    feature_version: str
    use: str
    verdict: str
    failed_subject: bytes
    via: Tuple[bytes, ...]
    reason: str


def record_decision(sink, kind, consumer_manifest_id, entry, use, impact):
    """Called by the owning delivery body AFTER the supplier decided and BEFORE any Gateway effect. A supplied sink that is not callable or raises refuses (the opted-in delivery does not proceed); None sink is the caller's choice and never reaches here."""
    if not callable(sink): raise Refusal("sink", code="CARRIED_EVIDENCE_SINK_UNUSABLE_HELD")
    try:
        rec = CarriedEvidenceRecord(kind, consumer_manifest_id, bytes(entry.feature_id), str(entry.feature_version), str(use),
                                    NOT_EVALUATED if impact is None else str(impact.verdict), b"" if impact is None else bytes(impact.failed_subject),
                                    () if impact is None else tuple(impact.via), "" if impact is None else str(impact.reason))
    except Exception: raise Refusal("record", code="CARRIED_EVIDENCE_RECORD_MALFORMED_HELD")
    try: sink(rec)
    except Exception: raise Refusal("sink", code="CARRIED_EVIDENCE_SINK_RAISED")
