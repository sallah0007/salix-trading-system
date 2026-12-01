"""R56 (SIFP Durable Coordination Addendum s3: accepted AND rejected transitions preserved): ClaimService opt-in SUPPLIED rejected-transition sink.
The record is an INTERNAL candidate dict (AUTHORITATIVE=False); carrier, readback, retention, time and policy are supplied/held; no wire format or field name is claimed.
Real ObjectStoreJournal + InMemoryObjectStore are used for the epoch cases (unit aid, not a provider qualification)."""
import pytest
from stage_a.errors import StaleFence as RealStaleFence
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.storage.object_store import InMemoryObjectStore
from tracker_component.journal_port import InMemoryJournal
from tracker_component.order import ConstructionOrder, TrustAnchor
from tracker_component.claims import ClaimService, Refusal
from tracker_identity.models import LookupOutcome

BIND = "b" * 64
ANCHOR = TrustAnchor(frozenset({"MANAGER_ROLE_1"}), BIND)
ABS = LookupOutcome.ABSENT


def mk(journal=None, sink=None):
    j = journal if journal is not None else InMemoryJournal()
    return j, ClaimService(j, ANCHOR, rejected_transition_sink=sink)


def order(oid="O1", subj="S1"): return ConstructionOrder(oid, subj, BIND, "MANAGER_ROLE_1", None)


def test_no_sink_changes_nothing_and_accepted_transitions_are_not_sent_to_the_sink():
    j, s = mk()
    s.issue_order(order()); s.reserve(subject_key="S1", request_id="R1", order_id="O1", lookup_outcome=ABS)
    with pytest.raises(Refusal) as e: s.consume("CLAIM:NOPE", "x")
    assert e.value.code == "CLAIM_NOT_FOUND"
    got = []; j2, s2 = mk(sink=got.append)
    s2.issue_order(order()); c = s2.reserve(subject_key="S1", request_id="R1", order_id="O1", lookup_outcome=ABS); s2.consume(c["claim_id"], "id-1")
    assert got == []                                                   # accepted transitions: nothing recorded here


def test_rejected_attempt_at_head_is_recorded_then_refusal_propagates_unchanged_and_nothing_is_appended():
    got = []; j, s = mk(sink=got.append)
    s.issue_order(order()); c = s.reserve(subject_key="S1", request_id="R1", order_id="O1", lookup_outcome=ABS)
    s.revoke_order("O1", "why"); head = j.head()
    with pytest.raises(Refusal) as e: s.consume(c["claim_id"], "id-1")
    assert e.value.code == "ORDER_REVOKED" and j.head() == head
    (r,) = got
    assert (r["transition"], r["result"], r["code"], r["stage"], r["claim_id"], r["AUTHORITATIVE"]) == ("CONSUME", "REJECTED", "ORDER_REVOKED", "AT_HEAD", c["claim_id"], False)
    assert r["head_seq"] == head.seq and r["journal_epoch"] is None   # InMemoryJournal has no epoch


def test_pre_validation_refusal_is_labelled_and_has_no_head():
    got = []; j, s = mk(sink=got.append); s.issue_order(order())
    with pytest.raises(Refusal): s.reserve(subject_key="S1", request_id="R1", order_id="O1", lookup_outcome=LookupOutcome.INCOMPLETE_LOOKUP)
    (r,) = got
    assert (r["transition"], r["code"], r["stage"], r["head_seq"], r["order_id"], r["request_id"], r["subject_key"]) == ("RESERVE", "INCOMPLETE_LOOKUP", "PRE_VALIDATION", None, "O1", "R1", "S1")


def test_each_public_transition_records_its_own_name():
    got = []; j, s = mk(sink=got.append)
    for call in (lambda: s.issue_order(order()), lambda: s.issue_order(order()), lambda: s.attach_provenance("NO", {}), lambda: s.revoke_order("NO", "r"), lambda: s.release("CLAIM:NO", "r")):
        try: call()
        except Refusal: pass
    assert [r["transition"] for r in got] == ["ISSUE_ORDER", "ATTACH_PROVENANCE", "REVOKE_ORDER", "RELEASE"] and got[0]["code"] == "ORDER_ID_EXISTS"


def test_stale_epoch_rejection_is_recorded_with_the_holding_writers_epoch_and_rebuilt_writer_records_its_own():
    st = InMemoryObjectStore(); j1 = ObjectStoreJournal(st, "ns", "w1"); j1.acquire_epoch()
    got1 = []; s1 = ClaimService(j1, ANCHOR, rejected_transition_sink=got1.append); s1.issue_order(order())
    j2 = ObjectStoreJournal(st, "ns", "w2"); j2.acquire_epoch()
    with pytest.raises(RealStaleFence): s1.revoke_order("O1", "late")
    assert len(got1) == 1 and got1[0]["code"] == "STALE_FENCE" and got1[0]["journal_epoch"] == 1 and got1[0]["transition"] == "REVOKE_ORDER"
    assert j2.head().seq == 1                                           # the fenced attempt appended nothing
    got2 = []; s2 = ClaimService(j2, ANCHOR, rejected_transition_sink=got2.append)
    with pytest.raises(Refusal): s2.consume("CLAIM:NO", "x")
    assert got2[0]["journal_epoch"] == 2


def test_failing_sink_refuses_closed_and_non_refusal_errors_are_not_recorded():
    def down(r): raise RuntimeError("sink down")
    j, s = mk(sink=down); s.issue_order(order()); head = j.head()
    with pytest.raises(Refusal) as e: s.consume("CLAIM:NO", "x")
    assert e.value.code == "REJECTION_SINK_RAISED" and j.head() == head
    got = []; j2, s2 = mk(sink=got.append)
    with pytest.raises(TypeError): s2.consume()                       # a programming error is not a rejected transition
    assert got == []


# ---- Root163: classification is by the typed contract, never by class spelling ----------------------------------------------------------------------------------
class StaleFence(Exception):                      # UNRELATED type that merely shares the real class's NAME; no `code`, not a JournalWriteRejected
    pass


class UnrelatedJournal(InMemoryJournal):
    def append(self, *a, **k): raise StaleFence("adapter fault")


def test_same_name_unrelated_exception_is_not_recorded_and_propagates_unchanged():
    got = []; j = UnrelatedJournal(); s = ClaimService(j, ANCHOR, rejected_transition_sink=got.append); head = j.head()
    with pytest.raises(StaleFence) as e: s.issue_order(order())
    assert type(e.value) is StaleFence and got == [] and j.head() == head


def test_genuine_journal_stale_fence_is_recorded_exact_code_no_append_and_real_journal_restoration_issues():
    st = InMemoryObjectStore(); j1 = ObjectStoreJournal(st, "ns", "w1"); j1.acquire_epoch()
    got = []; s1 = ClaimService(j1, ANCHOR, rejected_transition_sink=got.append)
    j2 = ObjectStoreJournal(st, "ns", "w2"); j2.acquire_epoch(); h = j2.head()
    with pytest.raises(RealStaleFence) as e: s1.issue_order(order())
    assert e.value.code == "STALE_FENCE" and [r["code"] for r in got] == ["STALE_FENCE"] and j2.head() == h
    got2 = []; s2 = ClaimService(InMemoryJournal(), ANCHOR, rejected_transition_sink=got2.append)
    assert s2.issue_order(order()) is not None and got2 == []                                         # real-journal restoration: accepted, nothing recorded


def test_real_stale_fence_type_carries_the_marker_and_claimservice_refusal_still_recorded():
    from stage_a.errors import StaleFence as Real
    from tracker_component.journal_port import JournalWriteRejected
    assert issubclass(Real, JournalWriteRejected) and not issubclass(StaleFence, JournalWriteRejected)
    got = []; j, s = mk(sink=got.append)
    with pytest.raises(Refusal): s.consume("CLAIM:NO", "x")
    assert [r["code"] for r in got] == ["CLAIM_NOT_FOUND"]
