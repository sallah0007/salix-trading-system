"""PUBLISHABLE / WITHDRAWN status transitions. Publication status is eligibility evidence only: nothing here calls,
signals or bypasses a Gateway, FW, ML or Health component, and no delivery occurs."""
from dataclasses import dataclass
from tracker_component.journal_port import HeadMismatch
from ..errors import Refusal, StaleFence
from ..coordination import transition_record as T
from ..replay import replay
from ..storage.authority_class import require_qualified
from .verification.verification_result import SCOPE_MATERIALIZATION

@dataclass(frozen=True)
class PublicationRecord:
    namespace: str
    feature_version: str
    seq: int
    record_hash: str
    delivered: bool = False          # structurally constant: publication is not delivery

def _commit(journal, namespace, build, retries=3):
    for _ in range(retries):
        head = journal.head()
        recs = journal.read_from(1)
        states = replay(namespace, recs)
        kind, body = build(states)
        try:
            if not journal.epoch_is_current():
                raise StaleFence("fence lost before commit")
            return journal.append(head, kind, body)
        except HeadMismatch:
            continue
    raise Refusal("head race exhausted", code="FENCE_RACE_EXHAUSTED")

def publish(journal, feature_key, verification, provenance_store=None, require_independence=False, provenance_anchor=None) -> PublicationRecord:
    if provenance_store is None and (require_independence or provenance_anchor is not None):
        raise Refusal("provenance store", code="RUN_PROVENANCE_STORE_REQUIRED_HELD")        # an explicitly required gate is never silently disabled by a missing store
    if require_independence and provenance_anchor is None:
        raise Refusal("provenance anchor", code="RUN_PROVENANCE_ANCHOR_REQUIRED_HELD")      # relying on stored independence evidence needs the ORIGINAL anchor: the evidence record's own check only detects corruption. require_independence=False/no anchor stays the explicitly UNANCHORED self-consistency mode
    if provenance_anchor is not None and not callable(provenance_anchor): raise Refusal("provenance_anchor", code="RUN_PROVENANCE_ANCHOR_PORT_INVALID")
    require_qualified(journal, "publication")          # a simulated record can never become ordinary PUBLISHABLE eligibility
    verification.require_pass(SCOPE_MATERIALIZATION)
    ns, ver = feature_key.namespace(), feature_key.feature_version
    def build(states):
        st = states.get(ver)
        if st is None:
            raise Refusal(ver, code="NOT_ACCEPTED")
        if st.status != T.CANONICAL_ACCEPTED:
            raise Refusal("status %s" % st.status, code="ILLEGAL_TRANSITION")
        if st.accepted_body["verification_hash"] != verification.result_hash:
            raise Refusal("verification differs from the one accepted", code="VERIFICATION_NOT_THE_ACCEPTED_ONE")
        if provenance_store is not None:                  # R56 B17 OPTIONAL: the stored composer/evaluator evidence must name THIS accepted run (HELD when absent, refused when foreign/corrupt/false) BEFORE the PUBLISHABLE record is appended
            from .run_provenance import read_evidence
            exp = None
            if provenance_anchor is not None:
                try: exp = provenance_anchor(dict(st.accepted_body))      # OPTIONAL SUPPLIED readback of the ORIGINAL evidence digest, held outside the evidence record
                except Exception: raise Refusal("anchor", code="RUN_PROVENANCE_ANCHOR_HELD:SOURCE_RAISED")
            read_evidence(provenance_store, st.accepted_body, require_independence=require_independence, expected_digest=exp, anchor_required=provenance_anchor is not None)
        return T.PUBLISHABLE, {"feature_key": feature_key.key(), "feature_version": ver,
                               "accepted_seq": st.accepted_seq, "accepted_hash": st.accepted_hash,
                               "verification_hash": verification.result_hash}
    rec = _commit(journal, ns, build)
    return PublicationRecord(ns, ver, rec.seq, rec.record_hash)

def withdraw(journal, feature_key, reason: str):
    ns, ver = feature_key.namespace(), feature_key.feature_version
    def build(states):
        st = states.get(ver)
        if st is None:
            raise Refusal(ver, code="NOT_ACCEPTED")
        return T.WITHDRAWN, {"feature_key": feature_key.key(), "feature_version": ver, "reason": reason}
    return _commit(journal, ns, build)
