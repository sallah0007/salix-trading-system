"""R57 D-B/D-C source-to-design package: CHARACTERISATION of today's final-disposition vs claim-consumption seams (candidate replica scope, nothing is coupled).
These tests pin FACTS the design package relies on; they are not a specification of the proposed behaviour and must be rewritten, not relaxed, when a coupling is authorised.
`ReplicaLifecycle.dispose` has no non-test caller, and the production pipeline consumes through `ClaimService.consume` only, so these windows are reachable only by a future wiring."""
import pytest
from tracker_component.journal_port import InMemoryJournal
from tracker_component.lifecycle import ReplicaLifecycle
from tracker_component.order import ConstructionOrder
from tests.trk_stage_a.test_r57_terminal_order_semantics import ANCHOR, BIND, admit, claim, disp, final, kinds, order, Refusal


def test_a_final_disposition_carries_no_result_reference_and_leaves_the_claim_bound_but_not_authorizing():
    j, s = final()
    assert "result_ref" not in j.read_from(1)[-1].body() and s.claim("CLAIM:C1")["state"] == "BOUND"      # legacy shape: every existing final record lacks a result reference
    assert s.order_lifecycle_state("O1") == "ACCEPTED" and s.authorizes("S1", "C1") is False


def test_consume_after_a_final_accepts_any_reference_first_writer_wins():
    j, s = final()
    assert s.consume("CLAIM:C1", "ANY-REF")["state"] == "CONSUMED"                                          # nothing ties the consumed reference to the accepted result
    assert s.consumed_record("CLAIM:C1").body()["identity_ref"] == "ANY-REF"
    with pytest.raises(Refusal, match="CLAIM_NOT_BOUND"): s.consume("CLAIM:C1", "OTHER")


@pytest.mark.parametrize("how", ["grant", "expiry"])
def test_a_claim_is_stranded_bound_when_the_grant_is_revoked_or_the_order_expires_after_a_final(how):
    if how == "grant":
        j, s = final(); s.revoke_grant("ISS1", "issuer")
    else:
        j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); s.issue_order(ConstructionOrder("O1", "S1", BIND, "ISS1", 10)); claim(s); admit(s); disp(s, verdict="ACCEPT_FOR_REGISTRY")
        other = ReplicaLifecycle(j, ANCHOR)
        for i in range(10): order(other, oid="X%d" % i, subj="Y%d" % i)
    assert s.order_lifecycle_state("O1") == "ACCEPTED" and s.claim("CLAIM:C1")["state"] == "BOUND"          # accepted history is immutable ...
    with pytest.raises(Refusal, match="ORDER_REVOKED_BY_GRANT|ORDER_EXPIRED"): s.consume("CLAIM:C1", "ID1")  # ... yet the separately governed consume can never complete
    with pytest.raises(Refusal, match="ORDER_TERMINAL_FINAL_DISPOSITION"): s.release("CLAIM:C1", "x")
    assert s.authorizes("S1", "C1") is False and "CLAIM_CONSUMED" not in kinds(j)


def test_a_dispose_retry_of_a_superseded_report_returns_the_CURRENT_disposition_not_the_recorded_original():
    # Correction (Manager review of 71580ae6): `dispose` does not always return the recorded original result. The old report stays readable through report_readback; a repeated dispose of R1 after R2 returns R2 and writes nothing.
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s)
    r1 = disp(s); from tests.trk_stage_a.test_r57_terminal_order_semantics import review; review(s)
    r2 = disp(s, rid="R2", rh="h2", verdict="REUSE_EXISTING", prior="h1"); n = len(kinds(j))
    again = disp(s)                                                                                          # exact R1 arguments
    assert again["report_id"] == "R2" and again["report_id"] != r1["report_id"] and len(kinds(j)) == n
    assert s.report_readback("P1", "h1")["report_id"] == "R1" and s.current_disposition("P1")["report_id"] == "R2"
    assert disp(s, rid="R2", rh="h2", verdict="REUSE_EXISTING", prior="h1")["report_id"] == "R2"             # the current report's own exact retry returns itself


def test_exact_replay_is_inconsistent_across_operations_today():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s)
    claim(s); admit(s); disp(s); disp(s)                                                  # reserve/admit and a CURRENT-report dispose retry return the recorded result (a superseded report's retry returns the current one, see the test above) ...
    assert kinds(j).count("CLAIM_BOUND") == 1 and kinds(j).count("ATTEMPT_ADMITTED") == 1 and kinds(j).count("REPORT_DISPOSITION") == 1
    with pytest.raises(Refusal, match="ORDER_ID_EXISTS"): order(s)                                          # ... issue_order and consume refuse a replay instead
    j2 = InMemoryJournal(); u = ReplicaLifecycle(j2, ANCHOR); order(u); claim(u); u.consume("CLAIM:C1", "ID")
    with pytest.raises(Refusal, match="CLAIM_NOT_BOUND"): u.consume("CLAIM:C1", "ID")                      # an exact consume replay refuses (the pipeline witness check relies on reading the record instead)
