"""R57 Batch 1: executed LEGACY characterizations for vectors W-01..W-05 and W-10 (CODER_AUTHORED_EXECUTION on the unmodified replica lifecycle; code behaviour only; qualifies nothing).
They pin what today's `ReplicaLifecycle` does after a claim is consumed without a D3/final. They do NOT define the proposed SPENT labels (no classifier exists; relabelling is a blocked prerequisite)."""
import pytest
from tests.trk_stage_a.test_r57_terminal_order_semantics import (ABS, ANCHOR, BIND, ConstructionOrder, InMemoryJournal, ReplicaLifecycle, Refusal, admit, claim, kinds, order)

def consumed():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); admit(s); s.consume("CLAIM:C1", "REF1"); return j, s

def test_W01_consume_without_d3_then_reserve_same_subject_is_subject_already_claimed():
    j, s = consumed(); order(s, oid="O2", subj="S1"); n = len(kinds(j))
    with pytest.raises(Refusal, match="SUBJECT_ALREADY_CLAIMED"): claim(s, oid="O2", subj="S1", rid="C2")
    assert len(kinds(j)) == n

def test_W02_consume_without_d3_then_replace_creation_is_refused():
    j, s = consumed(); order(s, oid="O2", subj="S1"); n = len(kinds(j))
    with pytest.raises(Refusal, match="OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE"): s.replace_creation(old_creation_id="C1", new_creation_id="C2", subject_key="S1", order_id="O2", lookup_outcome=ABS)
    assert len(kinds(j)) == n

def test_W03_consumed_claim_cannot_be_released():
    j, s = consumed(); n = len(kinds(j))
    with pytest.raises(Refusal, match="CLAIM_NOT_BOUND"): s.release("CLAIM:C1", "x")
    assert len(kinds(j)) == n and s.claim("CLAIM:C1")["state"] == "CONSUMED"

def test_W04_after_expiry_reserve_is_refused_order_expired():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); s.issue_order(ConstructionOrder("O1", "S1", BIND, "ISS1", 10)); claim(s); admit(s); s.consume("CLAIM:C1", "REF1")
    other = ReplicaLifecycle(j, ANCHOR)
    for i in range(10): order(other, oid="X%d" % i, subj="Y%d" % i)
    with pytest.raises(Refusal, match="ORDER_EXPIRED"): s.reserve(subject_key="S1", request_id="C1", order_id="O1", lookup_outcome=ABS)

def test_W05_released_control_with_a_linked_replacement_is_permitted():
    j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR); order(s); claim(s); s.release("CLAIM:C1", "x"); order(s, oid="O2", subj="S1")
    r = s.replace_creation(old_creation_id="C1", new_creation_id="C2", subject_key="S1", order_id="O2", lookup_outcome=ABS); assert r["state"] == "BOUND" and r["claim_id"] == "CLAIM:C2"

def test_W10_order_state_of_a_consumed_unaccepted_claim_is_labelled_ACCEPTED_today_observation_only():
    j, s = consumed(); assert s.order_lifecycle_state("O1") == "ACCEPTED"          # the proposed reading SPENT is NOT implemented and not made here: a Manager-settled relabel with a consumer audit is its prerequisite
