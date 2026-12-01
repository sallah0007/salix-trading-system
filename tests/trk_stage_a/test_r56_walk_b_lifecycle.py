"""B11 walk gaps (coordination/lifecycle_framework): survived the FULL suite as author mutants. Supplied TEST policy; no source graph implied."""
import unittest
from tracker_component.journal_port import HeadMismatch
from stage_a.errors import Refusal
from stage_a.coordination.lifecycle_framework import LifecycleFramework as LF
from .test_r38_lifecycle_framework import J, POL, OK, code


class LifecycleGaps(unittest.TestCase):
    def test_non_policy_object_is_refused_none_and_real_policy_construct(self):
        self.assertEqual(code(LF, J(), "not-a-policy"), "LIFECYCLE_POLICY_INVALID")
        self.assertEqual(code(LF, J(), {"states": ("A",)}), "LIFECYCLE_POLICY_INVALID")
        LF(J()); LF(J(), POL, OK)                                        # positive controls

    def test_foreign_record_kind_in_the_journal_refuses_replay_and_state(self):
        j = J(); f = LF(j, POL, OK); f.apply("s", "t1", None, "A", "good")
        j.append(j.head(), "SOMETHING_ELSE", {"subject": "s", "to": "B", "transition_id": "x"})
        self.assertEqual(code(f.state_of, "s"), "LIFECYCLE_UNKNOWN_RECORD_KIND")
        self.assertEqual(code(f.apply, "s", "t2", "A", "B", "good"), "LIFECYCLE_UNKNOWN_RECORD_KIND")

    def test_append_head_mismatch_after_validation_is_a_stale_head_refusal_writing_nothing(self):
        j = J()
        class Racy:
            def __init__(s, j): s._j = j
            def append(s, head, kind, body): raise HeadMismatch(head, s._j.head())
            def __getattr__(s, n): return getattr(s._j, n)
        f = LF(Racy(j), POL, OK)
        self.assertEqual(code(f.apply, "s", "t1", None, "A", "good"), "LIFECYCLE_STALE_HEAD")
        self.assertEqual(j.head().seq, 0)
        self.assertEqual(LF(j, POL, OK).apply("s", "t1", None, "A", "good") is not None, True)       # same transition lands on a quiet journal
