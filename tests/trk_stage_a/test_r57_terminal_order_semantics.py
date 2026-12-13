"""R57 Segment D: ONE terminal-order rule (selected R7 s3/s5, isolated replica scope, candidate semantics) across every entry point.
An order holding a FINAL (ACCEPT_FOR_REGISTRY | REUSE_EXISTING) report disposition is audit-only: nothing may relabel it (revoke, abandon, release, replace) and nothing new may be recorded for it
(attempt, review, report), whichever service object or journal view is used. Exact readback and replay stay; the consume path stays separately governed. Authority is NOT widened: a final order with a
revoked grant still verifies as revoked. Local candidate tests only: no provider, principal, clock or qualification is exercised."""
import pytest
from tracker_component.journal_port import InMemoryJournal, HeadMismatch
from tracker_component.order import ConstructionOrder, TrustAnchor
from tracker_component.claims import ClaimService, Refusal
from tracker_component.lifecycle import ReplicaLifecycle
from tracker_identity.models import LookupOutcome

BIND = "b" * 64
ANCHOR = TrustAnchor(frozenset({"ISS1", "ISS2"}), BIND)
ABS = LookupOutcome.ABSENT
ROLE = {"issuer": "ISS1", "builder": "BG1"}


def kinds(j): return [r.kind for r in j.read_from(1)]
def order(s, oid="O1", subj="S1", by="ISS1"): s.issue_order(ConstructionOrder(oid, subj, BIND, by, None))
def claim(s, oid="O1", subj="S1", rid="C1"): return s.reserve(subject_key=subj, request_id=rid, order_id=oid, lookup_outcome=ABS)
def admit(s, bid="B1", oid="O1", cid="CLAIM:C1", rid="C1", g="BG1", parent=None):
    return s.admit_attempt(build_id=bid, order_id=oid, claim_id=cid, creation_request_id=rid, builder_grant=g, correction_parent=parent)
def disp(s, rid="R1", rh="h1", verdict="REVIEW_REQUIRED", prior=None, pkg="P1", ph="ph", origin="INTAKE1", bid="B1"):
    return s.dispose(package_id=pkg, package_hash=ph, report_id=rid, report_hash=rh, verdict=verdict, build_id=bid, order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", origin_grant=origin, prior_report_hash=prior)
def review(s, pkg="P1", ph="ph", prior="h1", gen=0): return s.record_review(package_id=pkg, package_hash=ph, prior_report_hash=prior, build_id="B1", order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", expected_review_generation=gen, decision="APPROVE_REVERIFY", origin_grant="REV1", decision_evidence_hash="e1")


def final(verdict="ACCEPT_FOR_REGISTRY", journal=None):
    j = journal or InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s); disp(s, verdict=verdict); return j, s


def no_write(j, f, match):
    n = len(kinds(j))
    with pytest.raises(Refusal, match=match): f()
    assert len(kinds(j)) == n, "an audit-only path appended %s" % kinds(j)[n:]


@pytest.mark.parametrize("verdict", ["ACCEPT_FOR_REGISTRY", "REUSE_EXISTING"])
@pytest.mark.parametrize("role", ["issuer", "builder"])
def test_grant_revocation_after_final_writes_only_the_grant_and_keeps_accepted_history(verdict, role):
    j, s = final(verdict); before = s.current_disposition("P1"); n = len(kinds(j))
    assert s.revoke_grant(ROLE[role], role) == []                      # nothing settled
    assert kinds(j)[n:] == ["GRANT_REVOKED"]                           # no ORDER_REVOKED, no CLAIM_ABANDONED
    assert s.current_disposition("P1") == before and s.report_readback("P1", "h1") == before and s.claim("CLAIM:C1")["state"] == "BOUND"
    assert s.settle() == [] and len(kinds(j)) == n + 1                 # repeat is a no-op
    with pytest.raises(Refusal, match="ORDER_REVOKED_BY_GRANT"): s.verified_order("O1")      # fail closed: new authority is NOT granted to a final order
    assert s.authorizes("S1", "C1") is False


def test_unrelated_non_final_order_under_the_same_issuer_is_still_revoked_and_abandoned():
    j, s = final(); order(s, "O3", "S3"); claim(s, "O3", "S3", "C3"); n = len(kinds(j))
    s.revoke_grant("ISS1", "issuer")
    assert kinds(j)[n:] == ["GRANT_REVOKED", "ORDER_REVOKED", "CLAIM_ABANDONED"]       # only O3; O1 (final) untouched
    assert s.claim("CLAIM:C1")["state"] == "BOUND" and s.claim("CLAIM:C3")["state"] == "ABANDONED"


@pytest.mark.parametrize("service", [ReplicaLifecycle, ClaimService])
def test_direct_revoke_and_release_refuse_through_both_service_entry_points(service):
    j, _ = final(); b = service(j, ANCHOR)
    no_write(j, lambda: b.revoke_order("O1", "x"), "ORDER_TERMINAL_AUDIT_ONLY")
    no_write(j, lambda: b.release("CLAIM:C1", "x"), "ORDER_TERMINAL_FINAL_DISPOSITION")


def test_non_final_direct_revoke_and_release_still_work():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s); disp(s)          # REVIEW_REQUIRED only
    assert s.release("CLAIM:C1", "x")["state"] == "RELEASED"
    j2 = InMemoryJournal(); s2 = ReplicaLifecycle(j2, ANCHOR); order(s2); claim(s2)
    s2.revoke_order("O1", "x"); assert "ORDER_REVOKED" in kinds(j2)


def test_replace_creation_cannot_recreate_a_final_lineage_even_with_a_non_bound_claim_row():
    j, s = final(); order(s, "O2", "S1")
    no_write(j, lambda: s.replace_creation(old_creation_id="C1", new_creation_id="C2", subject_key="S1", order_id="O2", lookup_outcome=ABS), "OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE")
    # the release route that would have produced a RELEASED row is closed: replace is only reachable for a genuinely unsuccessful lineage
    j2 = InMemoryJournal(); s2 = ReplicaLifecycle(j2, ANCHOR); order(s2); claim(s2); admit(s2); disp(s2)
    s2.release("CLAIM:C1", "x"); order(s2, "O2", "S1"); assert s2.replace_creation(old_creation_id="C1", new_creation_id="C2", subject_key="S1", order_id="O2", lookup_outcome=ABS)["state"] == "BOUND"


def test_no_new_report_or_review_for_any_package_once_the_order_is_audit_only():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s)
    disp(s); disp(s, pkg="P2", rid="R2", rh="h2", ph="p2")                    # control: two pending packages are fine BEFORE any final
    review(s); review(s, pkg="P2", ph="p2", prior="h2")                       # R57 WS1: undecided reviews would pause the final (R7 s3), so both are resolved first
    disp(s, pkg="P3", rid="R3", rh="h3", ph="p3", verdict="ACCEPT_FOR_REGISTRY")
    no_write(j, lambda: disp(s, pkg="P4", rid="R4", rh="h4", ph="p4"), "ORDER_TERMINAL_FINAL_DISPOSITION")                              # new REVIEW_REQUIRED package
    no_write(j, lambda: review(s), "ORDER_TERMINAL_FINAL_DISPOSITION")                                                                  # review of pending P1
    no_write(j, lambda: disp(s, rid="R5", rh="h5", verdict="ACCEPT_FOR_REGISTRY", prior="h1"), "ORDER_TERMINAL_FINAL_DISPOSITION|ATTEMPT_ALREADY_HAS_FINAL")
    assert s.current_disposition("P3")["verdict"] == "ACCEPT_FOR_REGISTRY"


def test_admission_ordinary_and_lease_refuse_a_new_attempt_but_exact_replay_stays_idempotent():
    j, s = final(); calls = []
    class Port:
        clock_domain_ref, config_generation = "DOM1", 7
        def append_if_head_and_before(self, *a): calls.append(a); raise AssertionError("port must not be reached")
    no_write(j, lambda: admit(s, bid="B2", parent="B1"), "ORDER_TERMINAL_FINAL_DISPOSITION")
    no_write(j, lambda: s.lease_admit_attempt(port=Port(), deadline_ref={"clock_domain_ref": "DOM1", "config_generation": 7, "deadline": 10}, build_id="B2", order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", builder_grant="BG1", correction_parent="B1"), "ORDER_TERMINAL_FINAL_DISPOSITION")
    assert calls == []
    n = len(kinds(j)); assert admit(s)["build_id"] == "B1" and len(kinds(j)) == n      # exact replay of the ORIGINAL admission returns the recorded attempt, no write
    no_write(j, lambda: s.reject_attempt("B1", "late"), "ORDER_TERMINAL_FINAL_DISPOSITION")


@pytest.mark.parametrize("verdict", ["ACCEPT_FOR_REGISTRY", "REUSE_EXISTING"])
def test_cold_restart_and_second_service_object_see_the_same_terminal_state(verdict):
    j, s = final(verdict); n = len(kinds(j))
    for svc in (ReplicaLifecycle(j, ANCHOR), ClaimService(j, ANCHOR)):                  # fresh projections rebuilt from the one owning journal
        no_write(j, lambda: svc.revoke_order("O1", "x"), "ORDER_TERMINAL_AUDIT_ONLY")
        no_write(j, lambda: svc.release("CLAIM:C1", "x"), "ORDER_TERMINAL_FINAL_DISPOSITION")
    r = ReplicaLifecycle(j, ANCHOR); assert r.settle() == []; r.verify_projection()      # rebuilt projection equals journal replay
    assert True and r.current_disposition("P1")["verdict"] == verdict and len(kinds(j)) == n


def test_consume_path_stays_separately_governed_and_authorizes_fails_closed_for_a_final_order():
    j, s = final(); assert s.authorizes("S1", "C1") is False              # D-E (Manager decision): an audit-only final order supplies no fresh authorisation although its claim is still BOUND
    assert s.claim("CLAIM:C1")["state"] == "BOUND"                        # history/readback preserved; the separately governed consume path stays reachable
    assert s.consume("CLAIM:C1", "ID1")["state"] == "CONSUMED"
    j2, s2 = final(); s2.revoke_grant("ISS1", "issuer")
    no_write(j2, lambda: s2.consume("CLAIM:C1", "ID1"), "ORDER_REVOKED_BY_GRANT")      # SOURCE-UNDEFINED SEAM (see trace): not guessed open


class Race(InMemoryJournal):
    """Test port: just before appending `kind`, runs a competing operation on the SAME journal (another service object), so this append loses the CAS and its builder must re-read."""
    kind = hook = None
    def append(self, expected_head, kind, body):
        if kind == self.kind and self.hook is not None:
            h, self.hook = self.hook, None; h()
        return super().append(expected_head, kind, body)


def test_race_final_lands_first_then_revoke_loses():
    j = Race(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s)
    other = ReplicaLifecycle(j, ANCHOR); j.kind, j.hook = "ORDER_REVOKED", lambda: disp(other, verdict="ACCEPT_FOR_REGISTRY")
    with pytest.raises(Refusal, match="ORDER_TERMINAL_AUDIT_ONLY"): s.revoke_order("O1", "x")
    assert "ORDER_REVOKED" not in kinds(j) and s.current_disposition("P1")["verdict"] == "ACCEPT_FOR_REGISTRY"


def test_race_revoke_lands_first_then_final_loses():
    j = Race(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s)
    other = ReplicaLifecycle(j, ANCHOR); j.kind, j.hook = "REPORT_DISPOSITION", lambda: other.revoke_order("O1", "x")
    with pytest.raises(Refusal, match="ORDER_REVOKED"): disp(s, verdict="ACCEPT_FOR_REGISTRY")
    assert "REPORT_DISPOSITION" not in kinds(j)


def test_race_final_lands_first_then_reject_loses():
    j = Race(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s)
    other = ReplicaLifecycle(j, ANCHOR); j.kind, j.hook = "ATTEMPT_REJECTED", lambda: disp(other, verdict="REUSE_EXISTING")
    with pytest.raises(Refusal, match="ORDER_TERMINAL_FINAL_DISPOSITION"): s.reject_attempt("B1", "x")
    assert s.attempt("B1")["state"] == "ADMITTED"


def test_race_final_lands_first_then_release_loses():
    j = Race(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s)
    other = ReplicaLifecycle(j, ANCHOR); j.kind, j.hook = "CLAIM_RELEASED", lambda: disp(other, verdict="ACCEPT_FOR_REGISTRY")
    with pytest.raises(Refusal, match="ORDER_TERMINAL_FINAL_DISPOSITION"): s.release("CLAIM:C1", "x")
    assert s.claim("CLAIM:C1")["state"] == "BOUND"
