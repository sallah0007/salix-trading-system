"""R57 TR-06/D8: the SUPPLIED verified request-classification source port. Absent source keeps the qualified NO_QUANT route HELD (unchanged); a supplied source lifts it ONLY for an exact, bound, correctly typed answer.
Synthetic fixtures only: a supplied source here is a test double, NOT a qualified provider and not the governed source-owned mapping (which is still undefined)."""
import unittest
from dataclasses import replace
from stage_a.tracker.request_classification_source import VerifiedRequestClassification as V
from stage_a.errors import Refusal
from .fixtures import package
from stage_a.tracker.pipeline import TrackerPipeline
from stage_a.tracker.registry import FeatureJournalSet
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from tracker_component.claims import ClaimService
from stage_a.clocks import FixedClock
from stage_a.observability import EventSink
from .fixtures import ANCHOR

def qualified(source=None):
    s = InMemoryObjectStore(); cj = ObjectStoreJournal(s, "claims", "w"); cj.acquire_epoch()
    kw = {} if source is None else {"classification_source": source}
    return TrackerPipeline(store=s, claims=ClaimService(cj, ANCHOR), journals=FeatureJournalSet(s, "w"), clock=FixedClock(), events=EventSink(), simulation=False, **kw)
def pk(): return replace(package(None, quant=False, request_record=None), order_id="ORD-X", request_id="REQ-X")
GOOD = lambda p: V(p.order_id, p.request_id, "NO_QUANT_FEATURE", "SRC-REF-1")

class ClassificationSourcePort(unittest.TestCase):
    def test_absent_source_keeps_hold(self):
        o = qualified().run(pk()); self.assertEqual(o.classification, "CLASSIFICATION_UNRESOLVED_HELD"); self.assertFalse(o.accepted_ok)
    def test_exact_bound_answer_lifts_hold_and_is_labelled_unqualified(self):
        o = qualified(GOOD).run(pk()); self.assertEqual(o.classification, "NO_QUANT_FEATURE"); self.assertFalse(o.simulation)
        self.assertEqual(o.classification_source_ref, "SRC-REF-1"); lim = dict(o.limits)["NO_QUANT_CLASSIFICATION"]
        self.assertTrue(lim.startswith("SUPPLIED_CLASSIFICATION_SOURCE_NOT_QUALIFIED:")); self.assertFalse(o.accepted_ok)
    def test_every_malformed_or_mismatched_answer_stays_held_with_stable_reason(self):
        class S(str): pass
        cases = {
            "no answer": (lambda p: None, "CLASSIFICATION_SOURCE_NO_ANSWER"),
            "raises": (lambda p: (_ for _ in ()).throw(RuntimeError("x")), "CLASSIFICATION_SOURCE_RAISED"),
            "foreign object": (lambda p: ("ORD-X", "REQ-X", "NO_QUANT_FEATURE", "r"), "CLASSIFICATION_SOURCE_FOREIGN_RESULT"),
            "other order": (lambda p: V("ORD-OTHER", p.request_id, "NO_QUANT_FEATURE", "r"), "CLASSIFICATION_SOURCE_BOUND_TO_OTHER_REQUEST"),
            "other request": (lambda p: V(p.order_id, "REQ-OTHER", "NO_QUANT_FEATURE", "r"), "CLASSIFICATION_SOURCE_BOUND_TO_OTHER_REQUEST"),
            "says quant": (lambda p: V(p.order_id, p.request_id, "QUANT_FEATURE", "r"), "CLASSIFICATION_SOURCE_CONTRADICTS_ADAPTER:QUANT_FEATURE"),
            "empty ref": (lambda p: V(p.order_id, p.request_id, "NO_QUANT_FEATURE", ""), "CLASSIFICATION_SOURCE_FIELD_TYPE"),
            "blank ref": (lambda p: V(p.order_id, p.request_id, "NO_QUANT_FEATURE", "   \t\n"), "CLASSIFICATION_SOURCE_FIELD_TYPE"),
            "blank order": (lambda p: V(" ", p.request_id, "NO_QUANT_FEATURE", "r"), "CLASSIFICATION_SOURCE_FIELD_TYPE"),
            "str subclass": (lambda p: V(S(p.order_id), p.request_id, "NO_QUANT_FEATURE", "r"), "CLASSIFICATION_SOURCE_FIELD_TYPE"),
        }
        for name, (src, why) in cases.items():
            o = qualified(src).run(pk())
            self.assertEqual(o.classification, "CLASSIFICATION_UNRESOLVED_HELD", name); self.assertEqual(o.failures[0][1], why, name); self.assertIsNone(o.classification_source_ref, name)
    def test_governed_lineage_still_wins_over_a_supplied_source(self):
        # a caller flag/source cannot erase governed requested-build lineage: the lineage check runs BEFORE the source is consulted
        from unittest import mock
        pl = qualified(GOOD)
        with mock.patch.object(pl._claims, "lineage", return_value=("L1",)):
            o = pl.run(pk())
        self.assertEqual(o.classification, "FAILED_REQUESTED_BUILD"); self.assertIn("NO_QUANT_FLAG_CONTRADICTS_GOVERNED_LINEAGE", o.failures[0][1])
    def test_invalid_port_refused_at_construction(self):
        with self.assertRaises(Refusal) as c: qualified(object())
        self.assertEqual(c.exception.code, "PIPELINE_CLASSIFICATION_SOURCE_PORT_INVALID")
    def test_simulation_route_unchanged_and_never_sets_source_ref(self):
        from .fixtures import Rig
        o = Rig(simulation=True).pipe.run(package(None, quant=False, request_record=None))
        self.assertEqual(o.classification, "NO_QUANT_FEATURE"); self.assertIsNone(o.classification_source_ref); self.assertIn("CALLER_FLAG_NOT_SOURCE_VERIFIED", dict(o.limits)["NO_QUANT_CLASSIFICATION"])

class _Trip:
    def __getattr__(self, n): raise AssertionError("NO_QUANT route touched " + n)
class OwningEntryPointAndIssuedIds(unittest.TestCase):
    """The consumer of a Tracker outcome is Composition.accept_and_publish: a NO_QUANT outcome is NOT an acceptance there (kind != CANONICAL_ACCEPTED), so even a supplied-source NO_QUANT_FEATURE cannot publish, materialize or change status. Synthetic fixtures only."""
    def _comp(self, pl):
        from stage_a.tracker.composition import Composition
        return Composition(pipeline=pl, journals=pl._journals, store=pl._store, core=_Trip(), path=_Trip(), gateway_factory=lambda proj: (_ for _ in ()).throw(AssertionError("gateway built")))
    def test_a_supplied_no_quant_never_becomes_an_acceptance_or_publication_at_the_composition_entry_point(self):
        pl = qualified(GOOD); co = self._comp(pl); before = sorted(pl._store.list_prefix(""))
        r = co.accept_and_publish(pk(), None, None, sequence=1, now=1, max_age=1)
        self.assertEqual(r.status, "NOT_ACCEPTED"); self.assertEqual(r.outcome.classification, "NO_QUANT_FEATURE"); self.assertFalse(r.outcome.accepted_ok); self.assertIsNone(getattr(r, "feature_key", None))
        self.assertEqual(sorted(pl._store.list_prefix("")), before)      # nothing written by the NO_QUANT route; core/path are tripwires that fail on ANY use
    def test_a_governed_issued_or_revoked_order_cannot_be_declared_no_quant_by_a_supplied_source(self):
        from tracker_component.claims import ConstructionOrder
        for revoke in (False, True):
            pl = qualified(GOOD); pl._claims.issue_order(ConstructionOrder("ORD-X", "XAUUSD/H4/mom3", "SRC-BINDING-1", "MANAGER"))      # SYNTHETIC issued order for exactly the package's order id
            if revoke: pl._claims.revoke_order("ORD-X", "synthetic")
            o = pl.run(pk()); self.assertEqual(o.classification, "FAILED_REQUESTED_BUILD", revoke); self.assertIn("NO_QUANT_FLAG_CONTRADICTS_GOVERNED_LINEAGE:ORDER_" + ("REVOKED" if revoke else "ISSUED"), o.failures[0][1]); self.assertIsNone(o.classification_source_ref)
    def test_a_stale_source_answer_for_another_request_after_a_new_request_is_not_reused(self):
        seen = {}
        def src(p):
            seen.setdefault("first", V(p.order_id, p.request_id, "NO_QUANT_FEATURE", "SRC-1")); return seen["first"]      # a cached answer replayed for every later package
        pl = qualified(src); self.assertEqual(pl.run(pk()).classification, "NO_QUANT_FEATURE")
        other = replace(pk(), request_id="REQ-Y"); o = pl.run(other); self.assertEqual(o.classification, "CLASSIFICATION_UNRESOLVED_HELD"); self.assertEqual(o.failures[0][1], "CLASSIFICATION_SOURCE_BOUND_TO_OTHER_REQUEST")
    def test_unbound_source_with_no_source_keeps_the_real_route_held_and_the_label_unqualified(self):
        o = qualified().run(pk()); self.assertEqual(o.classification, "CLASSIFICATION_UNRESOLVED_HELD"); self.assertIn("NO_QUANT_NOT_VERIFIED_NO_SOURCE_OWNED_REQUEST_CLASSIFICATION_MAPPING", o.failures[0][1])

class InFlightLineage(unittest.TestCase):
    """TR-06/D8. A synthetic classification read can overlap a real claims write."""

    def exercise(self, change, composed):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        from tracker_component.claims import ConstructionOrder

        entered, resume = Event(), Event()

        def source(pkg):
            entered.set()
            if not resume.wait(10):
                raise TimeoutError("classification reader did not resume")
            return GOOD(pkg)

        pl = qualified(source)
        pkg = pk()
        writer = ClaimService(pl._claims._j, ANCHOR)
        co = OwningEntryPointAndIssuedIds()._comp(pl) if composed else None

        def run():
            if co is None:
                return pl.run(pkg)
            result = co.accept_and_publish(pkg, None, None, sequence=1, now=1, max_age=1)
            self.assertEqual(result.status, "NOT_ACCEPTED")
            self.assertIsNone(result.feature_key)
            return result.outcome

        def snapshot():
            return {k: pl._store.get(k) for k in pl._store.list_prefix("")}

        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(run)
            try:
                self.assertTrue(entered.wait(10))
                oid = "OTHER" if change in ("unrelated", "claim") else pkg.order_id
                subject = "XAUUSD/H4/mom3"
                writer.issue_order(ConstructionOrder(oid, subject, "SRC-BINDING-1", "MANAGER"))
                if change == "revoke":
                    writer.revoke_order(oid, "synthetic")
                if change == "claim":
                    writer.reserve(subject_key=subject, request_id=pkg.request_id,
                                   order_id=oid, lookup_outcome=pkg.lookup_outcome)
                if change == "failed":
                    bad = package(order_id=oid, request_id=pkg.request_id,
                                  attempt_id="ATT-FAILED", declared_manifest_hash="0" * 64)
                    failed = pl.run(bad)
                    self.assertEqual(failed.classification, "FAILED_REQUESTED_BUILD")
                    self.assertIn(("HASH_BINDING", "DECLARED_HASH_NOT_RECOMPUTED_HASH"), failed.failures)
                before = snapshot()
            finally:
                resume.set()
            out = pending.result(timeout=10)

        self.assertEqual(snapshot(), before)
        self.assertFalse(out.accepted_ok)
        if change == "unrelated":
            self.assertEqual(out.classification, "NO_QUANT_FEATURE")
            self.assertEqual(out.classification_source_ref, "SRC-REF-1")
            return
        reason = {"issue": "ORDER_ISSUED", "failed": "ORDER_ISSUED",
                  "revoke": "ORDER_REVOKED", "claim": "REQUEST_CLAIM_EXISTS"}[change]
        self.assertEqual(out.classification, "FAILED_REQUESTED_BUILD")
        self.assertIn(("CLASSIFICATION", "NO_QUANT_FLAG_CONTRADICTS_GOVERNED_LINEAGE:" + reason), out.failures)
        self.assertIsNone(out.classification_source_ref)
        self.assertFalse(pl._events.of_kind("NO_QUANT_FEATURE"))
        self.assertEqual(run().classification, out.classification)

    def test_lineage_changes_during_read(self):
        for composed in (False, True):
            for change in ("issue", "revoke", "claim", "failed", "unrelated"):
                with self.subTest(composed=composed, change=change):
                    self.exercise(change, composed)

    def test_unavailable_second_read_holds_instead_of_confirming_no_quant(self):
        from unittest.mock import patch
        for unreadable in (OSError("unavailable"), None, "", [None]):
            with self.subTest(unreadable=unreadable):
                pl = qualified(GOOD)
                with patch.object(pl._claims, "lineage", side_effect=[[], unreadable]):
                    out = pl.run(pk())
                self.assertEqual(out.classification, "CLASSIFICATION_UNRESOLVED_HELD")
                self.assertIsNone(out.classification_source_ref)
                self.assertFalse(pl._events.of_kind("NO_QUANT_FEATURE"))

if __name__ == "__main__": unittest.main()
