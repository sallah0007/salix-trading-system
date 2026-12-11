"""R57 WS1: whole-lifecycle sweep of the selected R7 invariants (isolated replica scope, candidate semantics; R4 G3 / R5 are reached only through R7 s3/s9).
Covers: review pauses acceptance (R7 s3), review resolution cannot revive a closed claim (s5), a fenced reservation is not rewritable and reads FENCED (s3),
report identity is bound once across packages (s2/s5), and a package's own order/claim/creation references are verified against the admitted attempt (s4).
Each refusal writes NOTHING. Controls keep the valid paths. Local candidate tests only: no provider, principal or clock is exercised."""
import pytest
from tracker_component.journal_port import InMemoryJournal
from tracker_component.claims import ClaimService, Refusal
from tracker_component.lifecycle import ReplicaLifecycle
from tests.trk_stage_a.test_r57_terminal_order_semantics import (ANCHOR, order, claim, admit, disp, review, kinds, no_write)


def live(j=None):
    j = j or InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s); return j, s


# -- review pauses acceptance (R7 s3) ----------------------------------------------------------------------------
def test_pending_review_pauses_final_on_another_package_and_the_consume_witness_until_decided():
    j, s = live(); disp(s)                                                         # P1 REVIEW_REQUIRED, undecided
    no_write(j, lambda: disp(s, pkg="P2", rid="R2", rh="h2", ph="p2", verdict="ACCEPT_FOR_REGISTRY"), "ORDER_REVIEW_PENDING")
    no_write(j, lambda: disp(s, pkg="P2", rid="R2", rh="h2", ph="p2", verdict="REUSE_EXISTING"), "ORDER_REVIEW_PENDING")
    plain = ClaimService(j, ANCHOR)                                                # the base service on the SAME journal
    no_write(j, lambda: plain.consume("CLAIM:C1", "ID"), "ORDER_REVIEW_PENDING")
    no_write(j, lambda: s.consume("CLAIM:C1", "ID"), "ORDER_REVIEW_PENDING")
    disp(s, pkg="P3", rid="R3", rh="h3", ph="p3")                                  # control: a further REVIEW_REQUIRED is not an acceptance
    review(s)                                                                      # P1 decided; P3 is still pending
    no_write(j, lambda: plain.consume("CLAIM:C1", "ID"), "ORDER_REVIEW_PENDING")
    review(s, pkg="P3", ph="p3", prior="h3")
    assert disp(s, rid="R9", rh="h9", verdict="ACCEPT_FOR_REGISTRY", prior="h1")["verdict"] == "ACCEPT_FOR_REGISTRY"      # control: the reviewed package's own successor resumes
    assert plain.consume("CLAIM:C1", "ID")["state"] == "CONSUMED"


def test_a_rejected_attempt_no_longer_pends_so_a_corrective_attempt_is_not_deadlocked():
    j, s = live(); disp(s); s.reject_attempt("B1", "x")                            # review moot once the attempt is rejected (s29 corrective path)
    assert admit(s, bid="B2", parent="B1")["reservation_generation"] == 2
    assert disp(s, pkg="P2", rid="R2", rh="h2", ph="p2", verdict="ACCEPT_FOR_REGISTRY", bid="B2")["verdict"] == "ACCEPT_FOR_REGISTRY"


def test_no_review_pending_means_consume_is_unchanged():
    j, s = live(); assert ClaimService(j, ANCHOR).consume("CLAIM:C1", "ID")["state"] == "CONSUMED"


# -- review resolution cannot revive a closed claim (R7 s5) ---------------------------------------------------------
@pytest.mark.parametrize("closer", ["release", "revoke_order"])
def test_review_decision_refuses_on_a_closed_order_and_writes_nothing(closer):
    j, s = live(); disp(s)
    review_args = dict(pkg="P1", ph="ph", prior="h1")
    if closer == "release": s.release("CLAIM:C1", "clean close")
    else: s.revoke_order("O1", "x")
    no_write(j, lambda: review(s, **review_args), "CLAIM_NOT_BOUND|ORDER_REVOKED|REVOKED")


def test_review_decision_on_a_live_claim_is_the_control():
    j, s = live(); disp(s); assert review(s)["review_generation"] == 1


# -- a fenced reservation is audit-only and reads FENCED (R7 s3) -------------------------------------------------------
@pytest.mark.parametrize("closer", ["release", "revoke_order", "grant", "final"])
def test_reject_attempt_refuses_once_the_reservation_is_fenced_and_readback_says_fenced(closer):
    j, s = live()
    assert s.attempt_effective_state("B1") == "ADMITTED"
    if closer == "release": s.release("CLAIM:C1", "x")
    elif closer == "revoke_order": s.revoke_order("O1", "x")
    elif closer == "grant": s.revoke_grant("BG1", "builder"); s.settle()
    else: disp(s, verdict="ACCEPT_FOR_REGISTRY")
    assert s.attempt_effective_state("B1") == "FENCED" and s.attempt("B1")["state"] == "ADMITTED"      # history row unchanged, effective view fails closed
    no_write(j, lambda: s.reject_attempt("B1", "late"), "CLAIM_NOT_BOUND|ORDER_|REVOKED|TERMINAL")
    assert ReplicaLifecycle(j, ANCHOR).attempt_effective_state("B1") == "FENCED"       # cold restart derives the same view


def test_grant_revocation_derives_the_fence_in_the_same_call_so_reads_fenced_and_refuses_reject():
    j, s = live(); s.revoke_grant("BG1", "builder")
    assert s.attempt_effective_state("B1") == "FENCED"
    no_write(j, lambda: s.reject_attempt("B1", "x"), "CLAIM_NOT_BOUND|REVOKED")


def test_live_attempt_can_still_be_rejected_and_unknown_or_rejected_read_correctly():
    j, s = live()
    assert s.reject_attempt("B1", "x")["state"] == "REJECTED" and s.attempt_effective_state("B1") == "REJECTED" and s.attempt_effective_state("NOPE") is None


# -- report identity is bound once (R7 s2/s5) ---------------------------------------------------------------------------
def test_report_id_and_hash_cannot_be_rebound_to_another_package():
    j, s = live(); disp(s)
    no_write(j, lambda: disp(s, pkg="P2", rid="R1", rh="hX", ph="p2"), "REPORT_ID_REBOUND_TO_DIFFERENT_BYTES")
    no_write(j, lambda: disp(s, pkg="P2", rid="R2", rh="h1", ph="p2"), "REPORT_HASH_REUSED")
    assert disp(s)["report_id"] == "R1"                                               # control: exact replay in the owning package stays idempotent
    assert disp(s, pkg="P2", rid="R2", rh="h2", ph="p2")["package_id"] == "P2"        # control: distinct id and hash is fine


# -- package relation (R7 s4) ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("bad", [dict(order_id="O9"), dict(claim_id="CLAIM:C9"), dict(creation_request_id="C9")])
def test_package_references_must_match_the_admitted_attempt_for_report_and_review(bad):
    j, s = live()
    kw = dict(package_id="P1", package_hash="ph", report_id="R1", report_hash="h1", verdict="REVIEW_REQUIRED", build_id="B1", order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", origin_grant="INTAKE1")
    no_write(j, lambda: s.dispose(**dict(kw, **bad)), "ATTEMPT_BINDING_MISMATCH")
    assert s.dispose(**kw)["report_id"] == "R1"                                         # control: exact refs
    rv = dict(package_id="P1", package_hash="ph", prior_report_hash="h1", build_id="B1", order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", expected_review_generation=0, decision="D", origin_grant="REV1", decision_evidence_hash="e")
    no_write(j, lambda: s.record_review(**dict(rv, **bad)), "ATTEMPT_BINDING_MISMATCH")
    assert s.record_review(**rv)["review_generation"] == 1


# -- a CLOSED order is audit-only and is not relabelled REVOKED (R7 s3/s5); the build gate starts work only on a live order -------------
def closed():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); s.release("CLAIM:C1", "clean close"); return j, s


def test_clean_close_is_not_relabelled_revoked_by_direct_revoke_or_grant_revocation():
    j, s = closed()
    assert s.order_lifecycle_state("O1") == "CLOSED"
    no_write(j, lambda: s.revoke_order("O1", "late"), "ORDER_TERMINAL_CLOSED")
    n = len(kinds(j)); s.revoke_grant("ISS1", "issuer")
    assert kinds(j)[n:] == ["GRANT_REVOKED"], kinds(j)[n:]                              # the grant fact is recorded; the closed order is NOT relabelled
    assert s.order_lifecycle_state("O1") == "CLOSED" and ClaimService(j, ANCHOR).order_lifecycle_state("O1") == "CLOSED"


def test_revocation_still_applies_to_nonterminal_orders_controls():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); order(s, oid="O2", subj="S2")
    assert s.order_lifecycle_state("O1") == "OPEN"                                      # no claim yet: still nonterminal
    s.revoke_order("O1", "x"); assert s.order_lifecycle_state("O1") == "REVOKED"
    claim(s, oid="O2", subj="S2", rid="C2"); s.revoke_grant("ISS1", "issuer"); assert s.claim("CLAIM:C2")["state"] == "ABANDONED" and s.order_lifecycle_state("O2") == "REVOKED"


def test_order_lifecycle_state_accepted_for_consumed_and_final_and_unknown_order_refuses():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); s.consume("CLAIM:C1", "ID"); assert s.order_lifecycle_state("O1") == "ACCEPTED"
    j2, s2 = live(); disp(s2, verdict="REUSE_EXISTING"); assert s2.order_lifecycle_state("O1") == "ACCEPTED"
    with pytest.raises(Refusal, match="NO_ORDER"): s.order_lifecycle_state("NOPE")


@pytest.mark.parametrize("how,expect", [("open", "COMPOSER_BUILD_ORDER_CARRIES_NO_CONSTRAINTS"), ("bound", "COMPOSER_BUILD_ORDER_CARRIES_NO_CONSTRAINTS"), ("closed", "ORDER_TERMINAL:CLOSED"),
                                         ("consumed", "ORDER_TERMINAL:ACCEPTED"), ("final", "ORDER_TERMINAL:ACCEPTED"), ("revoked", "ORDER_NOT_VERIFIED:ORDER_REVOKED|ORDER_TERMINAL:REVOKED")])
def test_build_gate_starts_only_on_a_live_order(how, expect):
    from stage_a.composer.build_gate import accept_build_start
    from stage_a.errors import Refusal as GateRefusal
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s)
    if how in ("bound", "consumed", "closed", "final"): claim(s)
    if how == "closed": s.release("CLAIM:C1", "x")
    if how == "consumed": s.consume("CLAIM:C1", "ID")
    if how == "final": admit(s); disp(s, verdict="ACCEPT_FOR_REGISTRY")
    if how == "revoked": s.revoke_order("O1", "x")
    with pytest.raises(GateRefusal, match=expect): accept_build_start(s, "O1", {})
    class NoState:                                                                       # an authority that cannot say whether the order is terminal cannot start a build
        verified_order = staticmethod(s.verified_order) if how in ("open", "bound") else staticmethod(lambda o: s._verify_order(o, None, 0))
    if how in ("open", "bound"):
        with pytest.raises(GateRefusal, match="NEEDS_CLAIM_AUTHORITY"): accept_build_start(NoState(), "O1", {})


def test_a_fresh_claim_after_clean_close_makes_the_order_nonterminal_again_so_revocation_still_applies():
    j, s = closed()
    claim(s, rid="C2")                                                                   # R4 G3: a fresh claim after release is allowed on a new complete lookup (source scope as candidate)
    assert s.claim("CLAIM:C2")["state"] == "BOUND" and s.order_lifecycle_state("O1") == "OPEN"
    s.revoke_order("O1", "x"); assert s.order_lifecycle_state("O1") == "REVOKED"
