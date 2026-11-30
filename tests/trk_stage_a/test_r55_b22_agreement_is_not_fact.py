"""R55 B22 (Registry p363 'Two AIs agreeing != governed fact'; p357 no direct mutation): any number of agreeing review findings from distinct reviewers/implementations is RECORDED only. The existing positive control proved one finding mutates no health state; this adds the agreement case over EVERY replayed state key except the findings list and the task binding. Candidate evidence: it cannot show that no OTHER consumer reads findings as fact (named limit; no consumer exists in this repository: checked by grep in the closeout)."""
import unittest
from . import test_r25_defects as D
class AgreementIsNotFact(unittest.TestCase):
    def setUp(self): self.h = D.B22ReviewerCarrier("test_positive_records_finding_and_is_idempotent_and_mutates_nothing_else")      # reuse the fixtures without re-collecting the base class tests
    def mk(self): return self.h.mk()
    def carrier(self, **k): return self.h.carrier(**k)
    def test_two_agreeing_findings_from_distinct_reviewers_change_nothing_but_the_findings_list(self):
        c = self.mk(); before = {k: v for k, v in c._replay().items() if k not in ("findings", "tasks", "plane")}
        c.accept_review_finding(self.carrier(finding_id="F1", reviewer_role="CODER", implementation="MODEL", model_version="m-1"))
        c.accept_review_finding(self.carrier(finding_id="F2", reviewer_role="MANAGER_AI", implementation="MODEL2", model_version="m-2", author="other"))
        st = c._replay(); self.assertEqual(len(st["findings"]), 2); self.assertEqual({k: v for k, v in st.items() if k not in ("findings", "tasks", "plane")}, before)
    def test_the_control_can_fail_when_a_finding_leaks_into_state(self):
        c = self.mk(); before = {k: v for k, v in c._replay().items() if k not in ("findings", "tasks", "plane")}
        c.quarantine("S", "R")                                                                       # a real state mutation must be visible to the same comparison
        self.assertNotEqual({k: v for k, v in c._replay().items() if k not in ("findings", "tasks", "plane")}, before)
if __name__ == "__main__": unittest.main()
