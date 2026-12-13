"""R57 TR-06/D8 independent review of the lineage recheck after a SUPPLIED no-quant classification (Manager draft PR411). The recheck is a SECOND OBSERVATION, not atomic fencing: a write landing after it is not prevented. SIMULATION fixtures only; the supplied source here is a test double. Challenges the draft's tests: a restarted writer on a NEW journal object, the claims journal (not only the store) unchanged by the held run, outcome/report parity with the first-read rejection, an unrelated-request control, malformed FIRST reads and tuple answers, and the composition path."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from tracker_component.claims import ClaimService, ConstructionOrder
from .fixtures import ANCHOR
from .test_r57_classification_source_port import qualified, pk, GOOD, OwningEntryPointAndIssuedIds

class InFlight(unittest.TestCase):
    def run_with(self, change, composed=False, restarted=False, request="REQ-X"):
        entered, resume = Event(), Event()
        def source(pkg):
            entered.set(); assert resume.wait(10); return GOOD(pkg)
        pl = qualified(source); pkg = pk(); store = pl._store
        if restarted: cj2 = ObjectStoreJournal(store, "claims", "w-restarted"); cj2.acquire_epoch(); writer = ClaimService(cj2, ANCHOR)          # a NEW journal object and writer epoch over the same bytes
        else: writer = ClaimService(pl._claims._j, ANCHOR)
        co = OwningEntryPointAndIssuedIds()._comp(pl) if composed else None
        def go(): return pl.run(pkg) if co is None else co.accept_and_publish(pkg, None, None, sequence=1, now=1, max_age=1)
        head = lambda: {k: store.get(k) for k in store.list_prefix("")}
        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(go)
            try:
                self.assertTrue(entered.wait(10)); change(writer, pkg)
                before = head()
            finally: resume.set()
            res = pending.result(timeout=10)
        self.assertEqual(head(), before)          # the held/rejected run wrote nothing at all (claims journal included: it lives in the same store)
        return pl, pkg, (res if co is None else res.outcome), res
    def issue(self, w, pkg): w.issue_order(ConstructionOrder(pkg.order_id, "XAUUSD/H4/mom3", "SRC-BINDING-1", "MANAGER"))
    def test_a_restarted_writer_on_a_new_journal_object_is_seen_by_the_recheck_in_both_entry_points(self):
        for composed in (False, True):
            with self.subTest(composed=composed):
                _pl, _pkg, out, res = self.run_with(self.issue, composed=composed, restarted=True)
                self.assertEqual(out.classification, "FAILED_REQUESTED_BUILD"); self.assertIsNone(out.classification_source_ref)
                if composed: self.assertEqual(res.status, "NOT_ACCEPTED"); self.assertIsNone(res.feature_key)
    def test_the_recheck_rejection_equals_the_first_read_rejection_on_the_same_final_state(self):
        pl, pkg, out, _ = self.run_with(self.issue)
        again = pl.run(pkg)          # the retry: now the FIRST read rejects
        self.assertEqual((out.classification, out.failures, out.report, out.accepted_ok), (again.classification, again.failures, again.report, again.accepted_ok))
        self.assertEqual(out.admission.failed, [x for x in again.admission.failed][:len(out.admission.failed)])
        self.assertEqual(len(pl._events.of_kind("INTAKE_REJECTED")), 2); self.assertFalse(pl._events.of_kind("NO_QUANT_FEATURE"))
    def test_an_unrelated_request_claim_and_an_unrelated_order_do_not_hold_or_reject(self):
        def other(w, pkg):
            w.issue_order(ConstructionOrder("OTHER", "XAUUSD/H4/mom3", "SRC-BINDING-1", "MANAGER")); w.reserve(subject_key="XAUUSD/H4/mom3", request_id="REQ-OTHER", order_id="OTHER", lookup_outcome=pkg.lookup_outcome)
        for composed in (False, True):
            with self.subTest(composed=composed):
                _pl, _pkg, out, _ = self.run_with(other, composed=composed); self.assertEqual(out.classification, "NO_QUANT_FEATURE"); self.assertEqual(out.classification_source_ref, "SRC-REF-1")
    def test_a_write_AFTER_the_recheck_is_not_prevented_this_is_not_fencing(self):
        pl = qualified(GOOD); pkg = pk(); real = pl._claims.lineage; n = []
        def lineage(o, r=""):
            out = real(o, r); n.append(1)
            if len(n) == 2: self.issue(ClaimService(pl._claims._j, ANCHOR), pkg)          # lands right after the recheck read
            return out
        with patch.object(pl._claims, "lineage", side_effect=lineage): o = pl.run(pkg)
        self.assertEqual(o.classification, "NO_QUANT_FEATURE")          # documented limit: a second observation only
        self.assertEqual(pl.run(pkg).classification, "FAILED_REQUESTED_BUILD")

class Malformed(unittest.TestCase):
    BAD = (None, 5, "ORDER_ISSUED", [None], [1], {"ORDER_ISSUED"}, object())
    def test_a_malformed_FIRST_read_holds_and_is_never_read_as_empty_or_as_characters(self):
        for bad in self.BAD:
            with self.subTest(bad=repr(bad)[:30]):
                for src in (None, GOOD):
                    pl = qualified(src)
                    with patch.object(pl._claims, "lineage", return_value=bad): o = pl.run(pk())
                    self.assertEqual(o.classification, "CLASSIFICATION_UNRESOLVED_HELD"); self.assertEqual(o.failures[0][1], "CLASSIFICATION_LINEAGE_READ_MALFORMED"); self.assertIsNone(o.classification_source_ref); self.assertFalse(pl._events.of_kind("NO_QUANT_FEATURE"))
    def test_a_malformed_or_raising_RECHECK_holds_with_its_own_reason(self):
        for bad in (OSError("x"), None, 5, "ORDER_ISSUED", [None], {"x"}):
            with self.subTest(bad=repr(bad)[:30]):
                pl = qualified(GOOD)
                with patch.object(pl._claims, "lineage", side_effect=[[], bad]): o = pl.run(pk())
                self.assertEqual((o.classification, o.failures[0][1]), ("CLASSIFICATION_UNRESOLVED_HELD", "CLASSIFICATION_LINEAGE_RECHECK_UNAVAILABLE"))
    def test_tuple_answers_are_valid_reads_on_both_reads_and_a_tuple_recheck_conflict_rejects(self):
        pl = qualified(GOOD)
        with patch.object(pl._claims, "lineage", side_effect=[(), ("ORDER_REVOKED",)]): o = pl.run(pk())
        self.assertEqual(o.classification, "FAILED_REQUESTED_BUILD"); self.assertIn(("CLASSIFICATION", "NO_QUANT_FLAG_CONTRADICTS_GOVERNED_LINEAGE:ORDER_REVOKED"), o.failures)
    def test_controls_empty_reads_still_confirm_and_the_recheck_happens_exactly_once_and_only_after_a_successful_answer(self):
        pl = qualified(GOOD); n = []; real = pl._claims.lineage
        with patch.object(pl._claims, "lineage", side_effect=lambda *a: (n.append(1), real(*a))[1]): o = pl.run(pk())
        self.assertEqual((o.classification, len(n)), ("NO_QUANT_FEATURE", 2))
        for src in (lambda p: None, lambda p: (_ for _ in ()).throw(RuntimeError("x"))):          # a source that does not answer never reaches the recheck
            pl = qualified(src); n.clear(); real = pl._claims.lineage
            with patch.object(pl._claims, "lineage", side_effect=lambda *a: (n.append(1), real(*a))[1]): o = pl.run(pk())
            self.assertEqual((o.classification, len(n)), ("CLASSIFICATION_UNRESOLVED_HELD", 1))
    def test_the_simulation_route_has_no_source_to_overlap_and_reads_lineage_once(self):
        from .fixtures import Rig, package
        rig = Rig(simulation=True); n = []; real = rig.pipe._claims.lineage
        with patch.object(rig.pipe._claims, "lineage", side_effect=lambda *a: (n.append(1), real(*a))[1]): o = rig.pipe.run(package(None, quant=False, request_record=None))
        self.assertEqual((o.classification, len(n)), ("NO_QUANT_FEATURE", 1))
if __name__ == "__main__": unittest.main()

class RaisingReads(unittest.TestCase):
    """Manager 13 Dec item C: a RAISING read is an ordinary error path, and the two reads deliberately differ in SHAPE, not in safety. The established pipeline contract is that an exception from an
    internal service read (ClaimService / journal / store) PROPAGATES to the caller (compare verified_order in _admission_of), while a SUPPLIED port is contained as a typed outcome. The first
    lineage read is an internal read, so it propagates exactly as it did before TR-06; the recheck runs after a supplied port already answered and is held as a typed outcome. Both are
    fail-closed: no NO_QUANT outcome, no publication, no write, and a retry after recovery gets the correct answer. This is documented, not a defect."""
    def head(self, pl): return {k: pl._store.get(k) for k in pl._store.list_prefix("")}
    def test_a_raising_FIRST_read_propagates_unchanged_writes_nothing_and_a_retry_recovers_in_both_entry_points(self):
        for src in (None, GOOD):
            for composed in (False, True):
                with self.subTest(source=src is not None, composed=composed):
                    pl = qualified(src); before = self.head(pl); co = OwningEntryPointAndIssuedIds()._comp(pl) if composed else None
                    with patch.object(pl._claims, "lineage", side_effect=OSError("claims journal down")):
                        with self.assertRaises(OSError):
                            pl.run(pk()) if co is None else co.accept_and_publish(pk(), None, None, sequence=1, now=1, max_age=1)
                    self.assertEqual(self.head(pl), before); self.assertFalse(pl._events.of_kind("NO_QUANT_FEATURE"))
                    again = pl.run(pk()); self.assertEqual(again.classification, "NO_QUANT_FEATURE" if src else "CLASSIFICATION_UNRESOLVED_HELD")
    def test_a_raising_SUPPLIED_source_is_contained_as_a_typed_hold_while_the_internal_first_read_propagates(self):
        def raising_source(pkg): raise OSError("source down")
        o = qualified(raising_source).run(pk())
        self.assertEqual(o.classification, "CLASSIFICATION_UNRESOLVED_HELD"); self.assertIsNone(o.classification_source_ref)          # a supplied port that raises is contained
    def test_a_raising_RECHECK_is_held_with_its_own_reason_and_writes_nothing(self):
        pl = qualified(GOOD); real = pl._claims.lineage; n = []
        def lineage(o, r=""):
            n.append(1)
            if len(n) == 2: raise OSError("claims journal down after the supplied answer")
            return real(o, r)
        before = self.head(pl)
        with patch.object(pl._claims, "lineage", side_effect=lineage): o = pl.run(pk())
        self.assertEqual((o.classification, o.failures), ("CLASSIFICATION_UNRESOLVED_HELD", [("CLASSIFICATION", "CLASSIFICATION_LINEAGE_RECHECK_UNAVAILABLE")])); self.assertEqual(self.head(pl), before)
