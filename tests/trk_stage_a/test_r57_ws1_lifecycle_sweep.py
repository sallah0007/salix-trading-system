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


# -- ONE-basis views, authorizes, retry path (Manager review findings 1 and 2; D-E) -------------------------------------------------------------
def count_basis(svc):
    n = []; orig = svc._basis
    def b(): n.append(1); return orig()
    svc._basis = b; return n


def fire_on_first_basis(svc, fn):
    orig = svc._basis; done = []
    def b():
        if not done: done.append(1); fn()
        return orig()
    svc._basis = b


def final_args(): return dict(package_id="P1", package_hash="ph", report_id="R1", report_hash="h1", verdict="ACCEPT_FOR_REGISTRY", build_id="B1", order_id="O1", claim_id="CLAIM:C1", creation_request_id="C1", origin_grant="I")


@pytest.mark.parametrize("act,expect", [("release", "FENCED"), ("final", "FENCED"), ("reject", "REJECTED"), ("none", "ADMITTED")])
def test_attempt_effective_state_is_read_from_one_basis_under_a_second_service_interleaving(act, expect):
    j, s = live(); s2 = ReplicaLifecycle(j, ANCHOR)
    acts = {"release": lambda: s2.release("CLAIM:C1", "x"), "final": lambda: s2.dispose(**final_args()), "reject": lambda: s2.reject_attempt("B1", "x"), "none": lambda: None}
    fire_on_first_basis(s, acts[act]); n = count_basis(s)
    assert s.attempt_effective_state("B1") == expect and len(n) == 1                  # a landing that the pinned basis includes is never missed; ONE basis only
    assert ReplicaLifecycle(j, ANCHOR).attempt_effective_state("B1") == expect      # cold-service control


def test_gate_reads_verification_and_lifecycle_from_one_basis():
    from stage_a.composer.build_gate import accept_build_start
    from stage_a.errors import Refusal as GateRefusal
    j, s = live(); n = count_basis(s)
    with pytest.raises(GateRefusal, match="CARRIES_NO_CONSTRAINTS"): accept_build_start(s, "O1", {})      # healthy control reaches the constraint checks
    assert len(n) == 1, "verification and lifecycle state must share ONE basis"


def test_gate_sees_a_grant_revocation_that_lands_before_settle_and_an_expiry_that_lands_with_an_unrelated_append():
    from stage_a.composer.build_gate import accept_build_start
    from stage_a.errors import Refusal as GateRefusal
    from tests.trk_stage_a.test_r48_replica_lifecycle import Boom, FaultJournal
    j, s = live(FaultJournal()); s2 = ReplicaLifecycle(j, ANCHOR)
    def revoke_without_settle():
        j.fail_kind = "ORDER_REVOKED"
        with pytest.raises(Boom): s2.revoke_grant("ISS1", "issuer")
        j.fail_kind = None
    fire_on_first_basis(s, revoke_without_settle)
    assert "ORDER_REVOKED" not in kinds(j)
    with pytest.raises(GateRefusal, match="ORDER_NOT_VERIFIED:ORDER_REVOKED_BY_GRANT"): accept_build_start(s, "O1", {})
    j2 = InMemoryJournal(); t = ReplicaLifecycle(j2, ANCHOR); from tracker_component.order import ConstructionOrder
    t.issue_order(ConstructionOrder("O1", "S1", "b" * 64, "ISS1", 3)); t2 = ReplicaLifecycle(j2, ANCHOR)
    fire_on_first_basis(t, lambda: [order(t2, oid="X%d" % i, subj="Y%d" % i) for i in range(5)])      # unrelated appends advance seq beyond valid_until_seq
    with pytest.raises(GateRefusal, match="ORDER_NOT_VERIFIED:ORDER_EXPIRED"): accept_build_start(t, "O1", {})


@pytest.mark.parametrize("how,expect", [("open", "CARRIES_NO_CONSTRAINTS"), ("bound", "CARRIES_NO_CONSTRAINTS"), ("released", "CARRIES_NO_CONSTRAINTS"), ("consumed", "ORDER_NOT_OPEN|ORDER_NOT_VERIFIED"),
                                         ("final", "ORDER_NOT_VERIFIED:ORDER_NOT_OPEN"), ("review", "ORDER_NOT_VERIFIED:ORDER_NOT_OPEN"), ("revoked", "ORDER_NOT_VERIFIED:ORDER_REVOKED")])
def test_build_gate_starts_only_on_a_live_order(how, expect):
    from stage_a.composer.build_gate import accept_build_start
    from stage_a.errors import Refusal as GateRefusal
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s)
    if how != "open": claim(s)
    if how == "released": s.release("CLAIM:C1", "INTAKE_FAILED")                    # a standalone release is a retry, NOT a closed order (the pipeline releases on every failed intake)
    if how == "consumed": s.consume("CLAIM:C1", "ID")
    if how in ("final", "review"): admit(s); disp(s, verdict="ACCEPT_FOR_REGISTRY" if how == "final" else "REVIEW_REQUIRED")
    if how == "revoked": s.revoke_order("O1", "x")
    with pytest.raises(GateRefusal, match=expect) as ei: accept_build_start(s, "O1", {})
    assert not ((how in ("open", "bound", "released")) ^ ("CARRIES_NO_CONSTRAINTS" in ei.value.code))
    class NoView:
        verified_order = staticmethod(s.verified_order)
    with pytest.raises(GateRefusal, match="NEEDS_CLAIM_AUTHORITY"): accept_build_start(NoView(), "O1", {})


def test_order_lifecycle_state_labels_at_one_basis():
    j, s = live(); assert s.order_lifecycle_state("O1") == "OPEN"
    disp(s); assert s.order_lifecycle_state("O1") == "REVIEW_PENDING"
    review(s); assert s.order_lifecycle_state("O1") == "OPEN"
    j2 = InMemoryJournal(); t = ReplicaLifecycle(j2, ANCHOR); order(t); claim(t); t.consume("CLAIM:C1", "ID"); assert t.order_lifecycle_state("O1") == "ACCEPTED"
    j3, u = live(); disp(u, verdict="REUSE_EXISTING"); assert u.order_lifecycle_state("O1") == "ACCEPTED"
    j4, v = live(); v.revoke_grant("BG1", "builder"); assert v.order_lifecycle_state("O1") == "REVOKED"
    with pytest.raises(Refusal, match="NO_ORDER"): v.order_lifecycle_state("NOPE")


# -- D-E: an audit-only (or review-paused) order supplies no fresh authorisation although its claim row is BOUND ------------------------------
def test_authorizes_is_false_for_a_final_or_review_paused_order_and_keeps_its_controls():
    j, s = live(); plain = ClaimService(j, ANCHOR)
    assert s.authorizes("S1", "C1") is True and plain.authorizes("S1", "C1") is True      # control: healthy non-final order
    disp(s); assert s.authorizes("S1", "C1") is False                                       # review pause (R7 s3), same refusal logic as consume
    review(s); assert s.authorizes("S1", "C1") is True
    disp(s, rid="R9", rh="h9", verdict="ACCEPT_FOR_REGISTRY", prior="h1")
    assert s.claim("CLAIM:C1")["state"] == "BOUND" and s.authorizes("S1", "C1") is False and plain.authorizes("S1", "C1") is False and ReplicaLifecycle(j, ANCHOR).authorizes("S1", "C1") is False
    assert s.current_disposition("P1")["verdict"] == "ACCEPT_FOR_REGISTRY" and s.claim_order_snapshot("S1", "C1")["claim"]["state"] == "BOUND"      # history and readback preserved
    j2 = InMemoryJournal(); t = ClaimService(j2, ANCHOR); order(t); claim(t); assert t.authorizes("S1", "C1") is True      # pipeline-style order with no attempts: unchanged
    t.consume("CLAIM:C1", "ID"); assert t.authorizes("S1", "C1") is False


# -- the pipeline retry path: a standalone release is NOT an order close; a fenced reservation neither blocks nor pends -------------------------------
def test_retry_after_standalone_release_admits_a_corrective_attempt_and_a_fenced_review_does_not_pend():
    j, s = live(); disp(s)                                                                   # B1 REVIEW_REQUIRED, undecided
    s.release("CLAIM:C1", "INTAKE_FAILED:review")
    assert s.attempt_effective_state("B1") == "FENCED" and s.order_lifecycle_state("O1") == "OPEN"
    claim(s, rid="C2")
    assert admit(s, bid="B2", cid="CLAIM:C2", rid="C2", parent="B1")["reservation_generation"] == 2        # the fenced B1 does not block the fresh claim
    no_write(j, lambda: s.reject_attempt("B1", "late"), "CLAIM_NOT_BOUND")
    assert s.revoke_order("O1", "x") is not None                                            # a standalone release is not terminal: revocation still applies (W6 withdrawn)


def test_state_snapshot_carries_the_order_state_from_the_same_head_and_the_plain_snapshot_shape_is_unchanged():
    j, s = live(); snap = s.claim_order_snapshot_state("S1", "C1"); plain = s.claim_order_snapshot("S1", "C1")
    assert snap["order_state"] == "OPEN" and set(plain) == {"head_seq", "head_hash", "claim", "order"} and plain["head_seq"] == snap["head_seq"]
    disp(s); assert s.claim_order_snapshot_state("S1", "C1")["order_state"] == "REVIEW_PENDING"
    review(s); disp(s, rid="R9", rh="h9", verdict="ACCEPT_FOR_REGISTRY", prior="h1")
    assert s.claim_order_snapshot_state("S1", "C1")["order_state"] == "ACCEPTED" and s.claim("CLAIM:C1")["state"] == "BOUND"


def test_binding_readback_holds_an_accepted_or_review_paused_order_and_still_agrees_for_a_healthy_one():
    from tracker_identity.models import LookupOutcome
    from stage_a.tracker.construction_binding import ConstructionAuthorityBinding as B, PrincipalSourceAdmission as PA, RELATION_AGREES, RELATION_UNKNOWN
    from tests.trk_stage_a.fixtures import Rig, package
    rig = Rig(simulation=False); p = package(); a = rig.issue(p)
    rig.claims.reserve(subject_key=a.subject_key, request_id="REQ-1", order_id="ORD-1", lookup_outcome=LookupOutcome.ABSENT)
    lc = ReplicaLifecycle(rig.claims._j, rig.claims._anchor)                          # the lifecycle ledger over the SAME journal as the pipeline's claim authority
    lc.admit_attempt(build_id="B1", order_id="ORD-1", claim_id="CLAIM:REQ-1", creation_request_id="REQ-1", builder_grant="BG1")
    kw = dict(package_id="P1", package_hash="ph", build_id="B1", order_id="ORD-1", claim_id="CLAIM:REQ-1", creation_request_id="REQ-1")
    b = B(rig.claims, PA("REC-1", "principal-1"), lambda snap, adm: set(snap) == {"head_seq", "head_hash", "claim", "order"}); v = {"content_key_composite": a.subject_key, "request_id": "REQ-1"}
    assert b.relation_status(v)[0] == RELATION_AGREES                                 # healthy control; the supplied relation still sees the unchanged shape
    lc.dispose(report_id="R1", report_hash="h1", verdict="REVIEW_REQUIRED", origin_grant="I", **kw)
    r = b.relation_status(v); assert (r[0], r[1]) == (RELATION_UNKNOWN, "ORDER_NOT_OPEN:REVIEW_PENDING")
    lc.record_review(prior_report_hash="h1", expected_review_generation=0, decision="D", origin_grant="R", decision_evidence_hash="e", **{k: x for k, x in kw.items() if k != "package_id" or True})
    lc.dispose(report_id="R2", report_hash="h2", verdict="REUSE_EXISTING", origin_grant="I", prior_report_hash="h1", **kw)
    r = b.relation_status(v); assert (r[0], r[1]) == (RELATION_UNKNOWN, "ORDER_NOT_OPEN:ACCEPTED") and b.resolver(v) is False


def test_labels_and_attempt_state_see_grant_revocation_before_settle_and_expiry_from_unrelated_appends_at_one_basis():
    from tests.trk_stage_a.test_r48_replica_lifecycle import Boom, FaultJournal
    from tracker_component.order import ConstructionOrder
    j, s = live(FaultJournal()); s2 = ReplicaLifecycle(j, ANCHOR)
    j.fail_kind = "ORDER_REVOKED"
    with pytest.raises(Boom): s2.revoke_grant("ISS1", "issuer")
    j.fail_kind = None; assert "ORDER_REVOKED" not in kinds(j)                        # the grant is revoked, the order row is not yet (no settle)
    n = count_basis(s); assert s.order_lifecycle_state("O1") == "REVOKED" and len(n) == 1
    assert s.attempt_effective_state("B1") == "FENCED"
    j2 = InMemoryJournal(); t = ReplicaLifecycle(j2, ANCHOR); t.issue_order(ConstructionOrder("O1", "S1", "b" * 64, "ISS1", 3))
    t2 = ReplicaLifecycle(j2, ANCHOR); assert t.order_lifecycle_state("O1") == "OPEN"
    for i in range(5): order(t2, oid="X%d" % i, subj="Y%d" % i)                        # unrelated appends push seq beyond valid_until_seq
    n = count_basis(t); assert t.order_lifecycle_state("O1") == "EXPIRED" and len(n) == 1
    from tests.trk_stage_a.test_r48_replica_lifecycle import BIND
    j3 = InMemoryJournal(); u = ReplicaLifecycle(j3, ANCHOR); u.issue_order(ConstructionOrder("O1", "S1", BIND, "ISS1", 6)); claim(u); admit(u)
    u2 = ReplicaLifecycle(j3, ANCHOR); assert u.attempt_effective_state("B1") == "ADMITTED"
    for i in range(6): order(u2, oid="Z%d" % i, subj="W%d" % i)
    assert u.attempt_effective_state("B1") == "FENCED"                                  # expiry is evaluated at the pinned head for an attempt too
