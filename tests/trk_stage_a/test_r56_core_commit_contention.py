"""B-group walk gap (core/tracker_core._commit): persistent HeadMismatch exhausts the bounded retry and refuses CORE_COMMIT_CONTENTION
with no record landed; a single transient mismatch is retried and commits (positive control). Supplied journal wrapper, no invented norm."""
import unittest
from tracker_component.journal_port import HeadMismatch
from stage_a.errors import Refusal
from .test_r24_core import mk, adm


class _Racy:
    def __init__(self, j, fail_n): self._j, self.fail_n, self.calls = j, fail_n, 0
    def append(self, head, kind, body):
        self.calls += 1
        if self.fail_n is None or self.calls <= self.fail_n: raise HeadMismatch(head, self._j.head())
        return self._j.append(head, kind, body)
    def __getattr__(self, n): return getattr(self._j, n)


def _racy_core(fail_n):
    c = mk(); w = _Racy(c._j, fail_n); c._j = w; return c, w


class CommitContention(unittest.TestCase):
    def test_persistent_head_mismatch_refuses_after_bounded_attempts_and_lands_nothing(self):
        c, w = _racy_core(None)
        with self.assertRaises(Refusal) as e: adm(c)
        self.assertEqual(e.exception.code, "CORE_COMMIT_CONTENTION")
        self.assertEqual(w.calls, 8)
        w.fail_n = 0                                              # contention over: the same operation is not marked as done
        self.assertEqual(c.observations_for("XAUUSD"), [])

    def test_transient_mismatch_is_retried_and_commits(self):
        c, w = _racy_core(2)
        self.assertTrue(adm(c)); self.assertEqual(w.calls, 3)
