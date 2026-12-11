"""R57 Segment E: candidate rejection-EVIDENCE plumbing across the whole ReplicaLifecycle public surface, over the EXISTING optional `rejected_transition_sink` pattern.
A receipt is an INTERNAL, non-authoritative, bounded, detached candidate dict handed to a SUPPLIED sink before the refusal propagates. Nothing is appended to the journal, nothing becomes registration/authority/
availability/a disposition, retention and custody are supplied and unqualified, and this is not the R7 authenticated authoritative-audit operation. In-memory journals and a list sink only (unit aids)."""
import pytest
from tracker_component.journal_port import InMemoryJournal, JournalWriteRejected
from tracker_component.order import ConstructionOrder, TrustAnchor
from tracker_component.claims import Refusal
from tracker_component.lifecycle import ReplicaLifecycle
from tracker_identity.models import LookupOutcome

BIND = "b" * 64
ANCHOR = TrustAnchor(frozenset({"ISS1", "ISS2"}), BIND)
ABS = LookupOutcome.ABSENT


def kinds(j): return [r.kind for r in j.read_from(1)]
def order(s, oid="O1", subj="S1", by="ISS1"): s.issue_order(ConstructionOrder(oid, subj, BIND, by, None))
def claim(s, oid="O1", subj="S1", rid="C1"): return s.reserve(subject_key=subj, request_id=rid, order_id=oid, lookup_outcome=ABS)
def admit(s, bid="B1", oid="O1", cid="CLAIM:C1", rid="C1", g="BG1", parent=None):
    return s.admit_attempt(build_id=bid, order_id=oid, claim_id=cid, creation_request_id=rid, builder_grant=g, correction_parent=parent)
def disp(s, rid="R1", rh="h1", verdict="REVIEW_REQUIRED", prior=None, pkg="P1", ph="ph", origin="INTAKE1", bid="B1"):
    return s.dispose(package_id=pkg, package_hash=ph, report_id=rid, report_hash=rh, verdict=verdict, build_id=bid, order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", origin_grant=origin, prior_report_hash=prior)


def rig(journal=None, final=False, sink=True):
    got = []; j = journal if journal is not None else InMemoryJournal()
    s = ReplicaLifecycle(j, ANCHOR, rejected_transition_sink=got.append if sink else None)
    order(s); claim(s); admit(s)
    if final: disp(s, verdict="ACCEPT_FOR_REGISTRY")
    got.clear(); return j, s, got


def one(got, transition, code, stage):
    assert len(got) == 1, got
    r = got[0]
    assert (r["transition"], r["result"], r["code"], r["stage"], r["AUTHORITATIVE"]) == (transition, "REJECTED", code, stage, False)
    return r


def test_no_sink_preserves_behaviour_and_records_nothing():
    j, s, _ = rig(final=True, sink=False)
    n = len(kinds(j))
    for f in (lambda: admit(s, bid="B2", parent="B1"), lambda: s.reject_attempt("B1", "x"), lambda: disp(s, pkg="P2", rid="R2", rh="h2", ph="p2")):
        with pytest.raises(Refusal, match="ORDER_TERMINAL_FINAL_DISPOSITION"): f()
    assert len(kinds(j)) == n


def test_late_output_after_final_is_recorded_per_operation_with_distinguishing_refs_and_writes_nothing():
    j, s, got = rig(final=True); n = len(kinds(j)); proj = s.current_disposition("P1")
    with pytest.raises(Refusal): disp(s, pkg="P2", rid="R2", rh="h2", ph="p2")
    r = one(got, "DISPOSE", "ORDER_TERMINAL_FINAL_DISPOSITION", "AT_HEAD"); got.clear()
    assert (r["package_id"], r["report_id"], r["report_hash"], r["verdict"], r["build_id"], r["origin_grant"], r["journal_writes"]) == ("P2", "R2", "h2", "REVIEW_REQUIRED", "B1", "INTAKE1", 0)
    assert isinstance(r["head_seq"], int)
    with pytest.raises(Refusal): s.record_review(package_id="P1", package_hash="ph", prior_report_hash="h1", build_id="B1", order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", expected_review_generation=0, decision="D", origin_grant="REV1", decision_evidence_hash="e")
    r = one(got, "RECORD_REVIEW", "FINAL_DISPOSITION_EXISTS", "AT_HEAD"); got.clear(); assert (r["package_id"], r["build_id"], r["origin_grant"], r["prior_report_hash"]) == ("P1", "B1", "REV1", "h1")
    with pytest.raises(Refusal): admit(s, bid="B2", parent="B1")
    r = one(got, "ADMIT_ATTEMPT", "ORDER_TERMINAL_FINAL_DISPOSITION", "AT_HEAD"); got.clear()
    assert (r["build_id"], r["order_id"], r["claim_id"], r["creation_request_id"], r["builder_grant"], r["correction_parent"]) == ("B2", "O1", "CLAIM:C1", "C1", "BG1", "B1")
    with pytest.raises(Refusal): s.reject_attempt("B1", "late")
    r = one(got, "REJECT_ATTEMPT", "ORDER_TERMINAL_FINAL_DISPOSITION", "AT_HEAD"); got.clear(); assert r["build_id"] == "B1"
    assert len(kinds(j)) == n and s.current_disposition("P1") == proj and s.current_disposition("P2") is None      # evidence only: no registration, no new disposition, no new journal record
    s.verify_projection()


def test_lease_admission_pre_validation_vs_pinned_head_and_the_port_is_never_reached():
    j, s, got = rig(final=True); calls = []
    class Port:
        clock_domain_ref, config_generation = "DOM1", 7
        def append_if_head_and_before(self, *a): calls.append(a); raise AssertionError("port reached")
    ref = {"clock_domain_ref": "DOM1", "config_generation": 7, "deadline": 10}
    kw = dict(build_id="B2", order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", builder_grant="BG1", correction_parent="B1")
    with pytest.raises(Refusal): s.lease_admit_attempt(port=None, deadline_ref=ref, **kw)
    r = one(got, "LEASE_ADMIT_ATTEMPT", "LEASE_EFFECT_REFUSED_TIME_PRIMITIVE_UNQUALIFIED", "PRE_VALIDATION"); got.clear(); assert r["head_seq"] is None and r["build_id"] == "B2"
    with pytest.raises(Refusal): s.lease_admit_attempt(port=Port(), deadline_ref=ref, **kw)
    r = one(got, "LEASE_ADMIT_ATTEMPT", "ORDER_TERMINAL_FINAL_DISPOSITION", "AT_HEAD"); assert calls == [] and isinstance(r["head_seq"], int)
    assert "deadline_ref" not in r and "port" not in r and not any(isinstance(v, (dict, list, tuple)) or hasattr(v, "append_if_head_and_before") for v in r.values())


def test_pre_validation_codes_for_grant_and_verdict_and_lineage_operations():
    j, s, got = rig()
    with pytest.raises(Refusal): s.revoke_grant("G9", "bogus")
    r = one(got, "REVOKE_GRANT", "GRANT_ROLE_UNKNOWN", "PRE_VALIDATION"); got.clear(); assert (r["grant_id"], r["role"]) == ("G9", "bogus")
    with pytest.raises(Refusal): disp(s, verdict="REJECT")
    r = one(got, "DISPOSE", "VERDICT_NOT_ADMITTED_HERE", "PRE_VALIDATION"); got.clear(); assert r["verdict"] == "REJECT" and r["head_seq"] is None
    order(s, "O2", "S1")
    with pytest.raises(Refusal): s.replace_creation(old_creation_id="C1", new_creation_id="C2", subject_key="S1", order_id="O2", lookup_outcome=LookupOutcome.INCOMPLETE_LOOKUP)
    r = one(got, "REPLACE_CREATION", "INCOMPLETE_LOOKUP", "PRE_VALIDATION"); assert (r["old_creation_id"], r["new_creation_id"], r["order_id"], r["subject_key"]) == ("C1", "C2", "O2", "S1")


def test_lineage_replacement_of_a_final_lineage_is_a_recorded_refusal_not_a_replacement():
    j, s, got = rig(final=True); order(s, "O2", "S1"); n = len(kinds(j)); got.clear()
    with pytest.raises(Refusal): s.replace_creation(old_creation_id="C1", new_creation_id="C2", subject_key="S1", order_id="O2", lookup_outcome=ABS)
    r = one(got, "REPLACE_CREATION", "OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE", "AT_HEAD"); assert r["journal_writes"] == 0 and len(kinds(j)) == n


class FailKind(InMemoryJournal):
    """Test port: a typed JournalWriteRejected (or an UNTYPED error) when appending `kind`."""
    kind = None; exc = JournalWriteRejected
    def append(self, expected_head, kind, body):
        if kind == self.kind: raise self.exc("rejected %s" % kind)
        return super().append(expected_head, kind, body)


def test_typed_journal_write_rejection_is_recorded_and_an_untyped_error_is_not():
    j = FailKind(); j2, s, got = None, *rig(journal=j)[1:]
    j.kind = "REPORT_DISPOSITION"
    with pytest.raises(JournalWriteRejected): disp(s)
    r = one(got, "DISPOSE", "JournalWriteRejected", "AT_HEAD"); assert r["journal_writes"] == 0 and "REPORT_DISPOSITION" not in kinds(j)
    got.clear(); j.exc = RuntimeError
    with pytest.raises(RuntimeError): disp(s)
    assert got == []                                                       # a programming/adapter error is not a rejected transition


def test_partial_effect_is_visible_not_reported_as_success_and_nested_calls_add_no_receipt():
    # revoke_grant -> settle: the grant record is durable, then the order revocation write is rejected: ONE receipt for the outer op, via SETTLE, journal_writes == 1
    j = FailKind(); _, s, got = rig(journal=j); j.kind = "ORDER_REVOKED"
    with pytest.raises(JournalWriteRejected): s.revoke_grant("ISS1", "issuer")
    r = one(got, "REVOKE_GRANT", "JournalWriteRejected", "AT_HEAD"); assert r["via"] == "SETTLE" and r["journal_writes"] == 1 and r["grant_id"] == "ISS1"
    assert "GRANT_REVOKED" in kinds(j) and "ORDER_REVOKED" not in kinds(j)
    # replace_creation -> reserve: LINEAGE_REPLACED durable, then the claim write is rejected: ONE receipt (not also RESERVE)
    j = FailKind(); _, s, got = rig(journal=j); s.release("CLAIM:C1", "x"); order(s, "O2", "S1"); got.clear(); j.kind = "CLAIM_BOUND"
    with pytest.raises(JournalWriteRejected): s.replace_creation(old_creation_id="C1", new_creation_id="C2", subject_key="S1", order_id="O2", lookup_outcome=ABS)
    r = one(got, "REPLACE_CREATION", "JournalWriteRejected", "AT_HEAD"); assert r["via"] == "RESERVE" and r["journal_writes"] == 1 and "LINEAGE_REPLACED" in kinds(j)


class Race(InMemoryJournal):
    """Test port: before appending `kind`, a competing service appends on the SAME journal (`always` = every attempt), so this append loses the CAS."""
    kind = other = None; always = False; n = 0
    def append(self, expected_head, kind, body):
        if kind == self.kind and self.other is not None and (self.always or self.n == 0):
            self.n += 1; self.other(self.n)
        return super().append(expected_head, kind, body)


def test_cas_retry_race_yields_one_final_refusal_receipt_with_the_last_pinned_head():
    j = Race(); _, s, got = rig(journal=j); other = ReplicaLifecycle(j, ANCHOR)
    j.kind, j.other = "ATTEMPT_REJECTED", lambda i: disp(other, verdict="REUSE_EXISTING")      # competitor finalises between our basis and our append
    stale = j.head().seq
    with pytest.raises(Refusal, match="ORDER_TERMINAL_FINAL_DISPOSITION"): s.reject_attempt("B1", "x")
    r = one(got, "REJECT_ATTEMPT", "ORDER_TERMINAL_FINAL_DISPOSITION", "AT_HEAD")
    assert r["head_seq"] == j.head().seq > stale and r["journal_writes"] == 0                 # the retry basis, not the stale first one; no per-retry success


def test_exhausted_race_is_one_receipt():
    j = Race(); _, s, got = rig(journal=j); other = ReplicaLifecycle(j, ANCHOR)
    j.kind, j.always, j.other = "ATTEMPT_REJECTED", True, lambda i: order(other, "OX%d" % i, "SX%d" % i)
    with pytest.raises(Refusal, match="FENCE_RACE_EXHAUSTED"): s.reject_attempt("B1", "x")
    r = one(got, "REJECT_ATTEMPT", "FENCE_RACE_EXHAUSTED", "AT_HEAD"); assert r["journal_writes"] == 0 and s.attempt("B1")["state"] == "ADMITTED"


def test_exact_replay_and_reads_record_nothing_and_a_successful_operation_never_emits():
    j, s, got = rig(); disp(s); n = len(kinds(j))
    disp(s); admit(s); s.revoke_grant("ISS2", "issuer"); s.revoke_grant("ISS2", "issuer")      # replays + an unrelated grant: successes
    s.current_disposition("P1"); s.report_readback("P1", "h1"); s.attempt("B1"); s.parent_of("C1"); s.settle()
    assert got == [] and len(kinds(j)) == n + 1                                               # only GRANT_REVOKED(ISS2) was a new effect


def test_sink_failure_preserves_the_failure_and_implies_no_effect():
    def down(r): raise RuntimeError("sink down")
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR, rejected_transition_sink=down); order(s); claim(s); admit(s); disp(s, verdict="ACCEPT_FOR_REGISTRY"); n = len(kinds(j))
    with pytest.raises(Refusal) as e: disp(s, pkg="P2", rid="R2", rh="h2", ph="p2")
    assert e.value.code == "REJECTION_SINK_RAISED" and e.value.original_code == "ORDER_TERMINAL_FINAL_DISPOSITION" and "ORDER_TERMINAL_FINAL_DISPOSITION" in str(e.value)
    assert len(kinds(j)) == n and s.current_disposition("P2") is None


def test_receipts_are_bounded_scalar_detached_and_independent_of_the_journal_state():
    j, s, got = rig(final=True)
    with pytest.raises(Refusal): disp(s, pkg="P" + "x" * 300, rid="R2", rh="h2", ph="p2")      # an oversized reference is omitted, never truncated into a different id
    r = got.pop(); assert "package_id" not in r and r["report_id"] == "R2"
    with pytest.raises(Refusal): disp(s, pkg="P2", rid="R3", rh="h3", ph="p2")
    r = got.pop(); r["code"] = "TAMPERED"; r["build_id"] = "TAMPERED"; r.clear()               # the sink owner mutating its copy changes nothing in the service
    with pytest.raises(Refusal): disp(s, pkg="P2", rid="R3", rh="h3", ph="p2")
    assert got[-1]["code"] == "ORDER_TERMINAL_FINAL_DISPOSITION" and got[-1]["build_id"] == "B1"
    assert all(isinstance(v, (str, int, type(None), bool)) for v in got[-1].values())


def test_base_claim_service_receipts_unchanged_by_the_new_fields():
    # the existing R56 base-service contract (keys, stages) still holds; journal_writes is additive
    from tracker_component.claims import ClaimService
    got = []; j = InMemoryJournal(); b = ClaimService(j, ANCHOR, rejected_transition_sink=got.append); b.issue_order(ConstructionOrder("O1", "S1", BIND, "ISS1", None))
    with pytest.raises(Refusal): b.consume("CLAIM:NO", "x")
    r = one(got, "CONSUME", "CLAIM_NOT_FOUND", "AT_HEAD"); assert r["claim_id"] == "CLAIM:NO" and r["journal_writes"] == 0 and "via" not in r


def test_non_scalar_caller_objects_are_never_aliased_or_copied_into_a_receipt():
    j, s, got = rig(); bad_id = {"nested": ["x"]}
    with pytest.raises(Refusal, match="BUILD_ID_REQUIRED"): admit(s, bid=bad_id, parent=True)
    r = one(got, "ADMIT_ATTEMPT", "BUILD_ID_REQUIRED", "AT_HEAD")
    assert "build_id" not in r and "correction_parent" not in r               # dict and bool are omitted, not stored by reference
    assert all(not isinstance(v, (dict, list, tuple, set)) for v in r.values())
