"""R55 (Registry p100 / B02): snapshot parents are built from the SUPPLIED governed segmentation, not from a caller-asserted completeness flag.
Candidate evidence only: the segmentation (DST/session boundaries) is a supplied governed-calendar input; nothing is derived or defaulted."""
import unittest
from stage_a.core import time_family as TF
from stage_a.errors import Refusal

def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
REG = lambda: TF.TimeframeRegistry([("H4", "H1"), ("H1", None)])
SEG = {"P0": ["a1", "a2"], "P1": ["c1", "c2"]}

class ParentsFromSegmentation(unittest.TestCase):
    def snap(self, observed, availability, seg=SEG, q=20):
        ps = TF.parents_from_segmentation(REG(), "H4", seg, observed, availability)
        return TF.resolve_snapshot(REG(), q, {"H4": TF.StreamView(tuple(ps), "V1", 19)}).entry("H4")
    def test_complete_parent_is_selected_positive_control(self):
        e = self.snap({"P1": ["c1", "c2"]}, {"P1": 10}); self.assertEqual((e.selection.state, e.selection.parent_id, e.state), (TF.SELECTED, "P1", TF.RESOLVED))
    def test_incomplete_newer_parent_is_never_exposed_older_complete_one_is(self):
        e = self.snap({"P0": ["a1", "a2"], "P1": ["c1"]}, {"P0": 5, "P1": 10}); self.assertEqual((e.selection.state, e.selection.parent_id), (TF.SELECTED, "P0"))
    def test_only_incomplete_parent_leaves_the_stream_unresolved(self):
        e = self.snap({"P1": ["c1"]}, {"P1": 10}); self.assertEqual((e.selection.state, e.state), (TF.NONE_VISIBLE, TF.UNRESOLVED))
    def test_no_segmentation_supplied_is_not_complete(self):
        e = self.snap({"P1": ["c1", "c2"]}, {"P1": 10}, seg=None); self.assertEqual(e.selection.state, TF.NONE_VISIBLE)
        e = self.snap({"P1": ["c1", "c2"]}, {"P1": 10}, seg={"OTHER": ["x"]}); self.assertEqual(e.selection.state, TF.NONE_VISIBLE)
    def test_child_count_alone_is_not_completeness(self):
        self.assertEqual(code(TF.parents_from_segmentation, REG(), "H4", SEG, {"P1": ["c1", "zz"]}, {"P1": 10}), "CHILD_NOT_IN_PARENT_SEGMENTATION")
        self.assertEqual(code(TF.parents_from_segmentation, REG(), "H4", SEG, {"P1": ["c1", "c1"]}, {"P1": 10}), "DUPLICATE_CHILD_OBSERVATION")
    def test_availability_must_be_supplied_and_timeframe_must_be_governed(self):
        self.assertEqual(code(TF.parents_from_segmentation, REG(), "H4", SEG, {"P1": ["c1", "c2"]}, {}), "PARENT_AVAILABILITY_NOT_SUPPLIED")
        self.assertEqual(code(TF.parents_from_segmentation, REG(), "D1", SEG, {"P1": []}, {"P1": 1}), "UNKNOWN_TIMEFRAME")
        self.assertEqual(code(TF.parents_from_segmentation, REG(), "H1", SEG, {"P1": []}, {"P1": 1}), "TIMEFRAME_HAS_NO_CHILD_LEVEL")
    def test_half_open_boundary_still_applies(self):
        e = self.snap({"P1": ["c1", "c2"]}, {"P1": 20}, q=20); self.assertEqual(e.selection.state, TF.NONE_VISIBLE)
if __name__ == "__main__": unittest.main()
