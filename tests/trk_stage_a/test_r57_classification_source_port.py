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
if __name__ == "__main__": unittest.main()
