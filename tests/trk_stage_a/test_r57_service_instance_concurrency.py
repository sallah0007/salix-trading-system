"""R57 follow-up (Manager findings 1): ONE ClaimService/ReplicaLifecycle instance used from two threads. Synthetic in-memory journal, candidate replica scope only.
Before the fix an instance shared receipt depth/pinned/writes and ONE mutable projection across callers: (a) a refused call made while another call on the same instance was paused at append lost its rejection receipt
(it looked nested); (b) a second call advanced the shared projection over the first call's durable record, so the first caller got ProjectionDrift although both records were durable.
The contract now enforced: every public operation and read of an instance is serialised by one re-entrant lock (nested calls and sinks on the same thread stay re-entrant); separate instances over one journal remain
independent and race only through the journal's CAS (the existing cross-instance behaviour)."""
import threading
import pytest
from tracker_component.journal_port import InMemoryJournal
from tracker_component.claims import ClaimService, Refusal
from tracker_component.lifecycle import ReplicaLifecycle
from tracker_component.order import ConstructionOrder, TrustAnchor

BIND = "b" * 64
ANCHOR = TrustAnchor(frozenset({"ISS1", "ISS2"}), BIND)


class PausingJournal(InMemoryJournal):
    """Test port: the FIRST append is durable, then the caller is parked until released (the window between 'durable' and 'applied to the caller's projection')."""
    def __init__(self):
        super().__init__(); self.armed = False; self.parked = threading.Event(); self.release = threading.Event()
    def append(self, expected_head, kind, body):
        rec = super().append(expected_head, kind, body)
        if self.armed:
            self.armed = False; self.parked.set(); assert self.release.wait(10)
        return rec


def order(oid, subj): return ConstructionOrder(oid, subj, BIND, "ISS1", None)


def run(fn, out):
    def w():
        try: out.append(("ok", fn()))
        except BaseException as e: out.append(("err", e))
    t = threading.Thread(target=w); t.start(); return t


@pytest.mark.parametrize("cls", [ClaimService, ReplicaLifecycle])
def test_two_valid_orders_from_two_threads_on_one_instance_both_succeed_and_read_back_cold(cls):
    j = PausingJournal(); s = cls(j, ANCHOR); j.armed = True
    a, b = [], []
    ta = run(lambda: s.issue_order(order("O1", "S1")), a)
    assert j.parked.wait(10)                                           # A's record is durable; A is parked before applying it
    tb = run(lambda: s.issue_order(order("O2", "S2")), b)
    tb.join(0.3)                                                       # serialised: B waits for A (the old code let B run and advance the shared projection)
    j.release.set(); ta.join(10); tb.join(10)
    assert [x[0] for x in a] == ["ok"] and [x[0] for x in b] == ["ok"], (a, b)       # old code: A raised ProjectionDrift
    cold = cls(j, ANCHOR)
    assert cold.order("O1") is not None and cold.order("O2") is not None
    s.verify_projection(); cold.verify_projection()
    assert [r.kind for r in j.read_from(1)] == ["ORDER_ISSUED", "ORDER_ISSUED"]


def test_a_refusal_made_while_another_call_is_parked_still_gets_its_receipt_and_the_valid_call_gets_none():
    got = []; j = PausingJournal(); s = ReplicaLifecycle(j, ANCHOR, rejected_transition_sink=got.append); j.armed = True
    a, b = [], []
    ta = run(lambda: s.issue_order(order("O1", "S1")), a)
    assert j.parked.wait(10)
    tb = run(lambda: s.revoke_grant("G9", "not-a-role"), b); tb.join(0.3)
    j.release.set(); ta.join(10); tb.join(10)
    assert a[0][0] == "ok" and b[0][0] == "err" and isinstance(b[0][1], Refusal)
    assert [(r["transition"], r["stage"]) for r in got] == [("REVOKE_GRANT", "PRE_VALIDATION")], got      # old code: no receipt (the refused call looked nested)
    assert got[0]["journal_writes"] == 0                                                                   # writes of the OTHER call are not attributed to it


def test_a_read_on_the_same_instance_while_a_write_is_parked_cannot_make_the_writer_drift():
    j = PausingJournal(); s = ReplicaLifecycle(j, ANCHOR); j.armed = True; a, b = [], []
    ta = run(lambda: s.issue_order(order("O1", "S1")), a); assert j.parked.wait(10)
    tb = run(lambda: s.order("O1"), b); tb.join(0.3)
    j.release.set(); ta.join(10); tb.join(10)
    assert a[0][0] == "ok" and b[0][0] == "ok", (a, b)              # old code: the read synced the shared projection over the parked writer's record and the writer drifted


def test_nested_calls_stay_reentrant_and_cross_instance_calls_are_not_serialised_by_the_lock():
    got = []; j = InMemoryJournal(); s = ReplicaLifecycle(j, ANCHOR, rejected_transition_sink=got.append)
    s.issue_order(order("O1", "S1"))
    s.reserve(subject_key="S1", request_id="C1", order_id="O1", lookup_outcome=__import__("tracker_identity.models", fromlist=["LookupOutcome"]).LookupOutcome.ABSENT)
    with pytest.raises(Refusal): s.revoke_grant("G1", "bad-role")
    assert len(got) == 1 and got[0]["transition"] == "REVOKE_GRANT"
    s2 = ReplicaLifecycle(j, ANCHOR); assert s._lock is not s2._lock     # one lock per instance: separate instances still race only through the journal CAS


def test_every_public_operation_and_read_of_both_classes_is_serialised():
    import inspect
    missing = []
    for cls in (ClaimService, ReplicaLifecycle):
        for name, fn in inspect.getmembers(cls, inspect.isfunction):
            if name.startswith("_"): continue
            if not getattr(fn, "__serialized__", False): missing.append("%s.%s" % (cls.__name__, name))
    assert missing == [], "public methods that bypass the instance lock: %s" % missing
