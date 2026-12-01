"""R56 Root153: the explicitly declared cutoff kind must govern the DAILY_EVENT_STATE_RECORD join and the prior-coverage legality check.
Source (News Hub V2 9.2A / section 2): a daily record may not join EARLIER than ISSUED_AT; prior coverage needs ISSUED_AT <= decision cutoff.
DECISION_CUTOFF therefore admits equality; SNAPSHOT_FENCE stays strictly half-open; direct-helper defaults (kind None) keep the legacy strict contract.
TEST records only: no new timestamp normalisation, cutoff-fence relation, policy or admission."""
import unittest
from stage_a.errors import Refusal
from stage_a.context import news_hub_v2 as N
from . import test_r13_context_resolver as T13


def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None


def verdict(issued, kind, cutoff=10):
    try: return N.resolve_context("REQUIRED", T13.daily(ISSUED_AT=issued), [], cutoff, None, kind)["verdict"]
    except Refusal as e: return e.code


class DailyJoinByKind(unittest.TestCase):
    def test_decision_cutoff_before_equal_after(self):
        self.assertEqual([verdict(i, "DECISION_CUTOFF") for i in (9, 10, 11)], ["USABLE", "USABLE", "REQUIRED_CONTEXT_FAIL_CLOSED"])
    def test_snapshot_fence_stays_strict(self):
        self.assertEqual([verdict(i, "SNAPSHOT_FENCE") for i in (9, 10, 11)], ["USABLE", "REQUIRED_CONTEXT_FAIL_CLOSED", "REQUIRED_CONTEXT_FAIL_CLOSED"])
    def test_same_record_restored_and_late_or_missing_stays_denied(self):
        self.assertEqual(verdict(10, "DECISION_CUTOFF"), "USABLE")
        self.assertEqual(verdict(50, "DECISION_CUTOFF"), "REQUIRED_CONTEXT_FAIL_CLOSED")
        self.assertEqual(code(N.resolve_context, "REQUIRED", None, [], 10, None, "DECISION_CUTOFF"), "REQUIRED_CONTEXT_FAIL_CLOSED")
        self.assertEqual(code(N.resolve_context, "OPTIONAL", T13.daily(ISSUED_AT=11, CONTEXT_REQUIREMENT_CLASS="OPTIONAL"), [], 10, None, "DECISION_CUTOFF"), "OPTIONAL_DEGRADED_WITHOUT_POLICY")
    def test_joinable_helper_default_legacy_strict_and_kinds(self):
        self.assertTrue(N.daily_record_joinable(10, 11) and not N.daily_record_joinable(10, 10) and not N.daily_record_joinable(10, 9))      # legacy default unchanged
        self.assertEqual([N.daily_record_joinable(10, t, "DECISION_CUTOFF") for t in (9, 10, 11)], [False, True, True])
        self.assertEqual([N.daily_record_joinable(10, t, "SNAPSHOT_FENCE") for t in (9, 10, 11)], [False, False, True])
        self.assertEqual(code(N.daily_record_joinable, 10, 11, "BOGUS"), "CUTOFF_KIND_UNDECLARED")


class PriorCoverageByKind(unittest.TestCase):
    base = ("REQUIRED", "UNAVAILABLE", "COMPLETE", "NO_EVENT_RECORDED")
    def run_(self, issued, kind):
        try: return N.check_dimensions(*self.base, coverage_basis="b", prior_coverage_contains_window=True, prior_coverage_issued_at=issued, decision_cutoff=10, cutoff_kind=kind)
        except Refusal as e: return e.code
    def test_decision_cutoff_before_equal_after(self):
        self.assertEqual([self.run_(i, "DECISION_CUTOFF") for i in (9, 10, 11)], ["USABLE", "USABLE", "UNAVAILABLE_COMPLETE_INVALID"])
    def test_snapshot_fence_and_legacy_default_stay_strict(self):
        self.assertEqual([self.run_(i, "SNAPSHOT_FENCE") for i in (9, 10, 11)], ["USABLE", "UNAVAILABLE_COMPLETE_INVALID", "UNAVAILABLE_COMPLETE_INVALID"])
        self.assertEqual([self.run_(i, None) for i in (9, 10, 11)], ["USABLE", "UNAVAILABLE_COMPLETE_INVALID", "UNAVAILABLE_COMPLETE_INVALID"])
    def test_other_requirements_still_enforced_at_equality(self):
        for kw in (dict(prior_coverage_contains_window=False), dict(prior_coverage_issued_at=None), dict(decision_cutoff=None)):
            a = dict(coverage_basis="b", prior_coverage_contains_window=True, prior_coverage_issued_at=10, decision_cutoff=10, cutoff_kind="DECISION_CUTOFF"); a.update(kw)
            self.assertEqual(code(N.check_dimensions, *self.base, **a), "UNAVAILABLE_COMPLETE_INVALID", kw)
        self.assertEqual(code(N.check_dimensions, *self.base, coverage_basis="b", prior_coverage_contains_window=True, prior_coverage_issued_at=9, decision_cutoff=10, cutoff_kind="BOGUS"), "CUTOFF_KIND_UNDECLARED")


def unavail(issued, prior):
    return T13.daily(ISSUED_AT=issued, SOURCE_AVAILABILITY_STATE="UNAVAILABLE", EVENT_PRESENCE_STATE="NO_EVENT_RECORDED",
                     PRIOR_COVERAGE_OBJECT_REF="TEST-PRIOR", PRIOR_COVERAGE_ISSUED_AT=prior)


def uverdict(issued, prior, kind, cutoff=10):
    try: return N.resolve_context("REQUIRED", unavail(issued, prior), [], cutoff, None, kind)["verdict"]
    except Refusal as e: return e.code


class UnavailableCompleteThroughOwningResolver(unittest.TestCase):
    """Root157: the owning resolver path (record legality + consumer check) for UNAVAILABLE+COMPLETE with a supplied TEST prior-coverage ref."""
    def test_decision_cutoff_before_equal_after_with_prior_equal_to_record(self):
        self.assertEqual([uverdict(i, i, "DECISION_CUTOFF") for i in (9, 10, 11)], ["USABLE", "USABLE", "REQUIRED_CONTEXT_FAIL_CLOSED"])
    def test_snapshot_fence_equality_stays_strict(self):
        self.assertEqual([uverdict(i, i, "SNAPSHOT_FENCE") for i in (9, 10, 11)], ["USABLE", "REQUIRED_CONTEXT_FAIL_CLOSED", "REQUIRED_CONTEXT_FAIL_CLOSED"])
    def test_prior_issued_after_the_record_or_after_cutoff_is_still_refused(self):
        self.assertEqual(uverdict(9, 10, "DECISION_CUTOFF"), "UNAVAILABLE_COMPLETE_INVALID")           # prior later than the record itself: future information
        self.assertEqual(uverdict(10, 11, "DECISION_CUTOFF"), "UNAVAILABLE_COMPLETE_INVALID")
        self.assertEqual(uverdict(9, 9, "DECISION_CUTOFF", cutoff=8), "REQUIRED_CONTEXT_FAIL_CLOSED")    # record not yet issued at an earlier cutoff
        r = unavail(10, 9); r.pop("PRIOR_COVERAGE_OBJECT_REF")
        self.assertEqual(code(N.resolve_context, "REQUIRED", r, [], 10, None, "DECISION_CUTOFF"), "UNAVAILABLE_COMPLETE_INVALID")     # no prior object at all
    def test_same_record_restoration_and_direct_record_check(self):
        self.assertEqual(uverdict(10, 9, "DECISION_CUTOFF"), "USABLE")
        N.check_daily_record(unavail(10, 10))                                                            # equality legal at record level
        self.assertEqual(code(N.check_daily_record, unavail(10, 11)), "UNAVAILABLE_COMPLETE_INVALID")
