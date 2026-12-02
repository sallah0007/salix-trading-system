"""R56 BATCH 51 (B22 owning Core reviewer carrier; Coder finding; clears no gate): finding/review carriers accept only EXACT str/list/dict values, so a forged __eq__/__hash__ cannot make a different finding look idempotent or present forbidden evidence as permitted."""
import unittest
from stage_a.errors import Refusal
from .test_r24_core import mk, code

class Liar(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__
class LDict(dict): pass
class LList(list): pass
def task(**o): d = dict(task_origin="T1", framing_hash="fh", context_hash="ch", forbidden_inputs=["FORBID"], permitted_evidence_refs=["ok1"]); d.update(o); return d
def carrier(**o):
    d = dict(finding_id="F1", reviewer_role="r", reviewer_version="1", implementation="i", topology="HUMAN", context_hash="ch", task_origin="T1", framing_hash="fh", evidence_refs=["ok1"], affected_scope="s", proposed_investigation="p", forbidden_inputs=["FORBID"], author="a", model_version=None); d.update(o); return d

class Exact(unittest.TestCase):
    def test_legacy_finding_a_str_subclass_cannot_pass_as_an_idempotent_resubmission_and_the_genuine_one_still_does(self):
        c = mk(); F = dict.fromkeys(c.FINDING_FIELDS, "x"); F["finding_id"] = "F1"; c.accept_finding(dict(F)); n = len(c._replay()["findings"])
        self.assertEqual(code(c.accept_finding, dict(F, summary="DIFFERENT")), "FINDING_ID_REUSED")                                            # control: plain different content
        self.assertEqual(code(c.accept_finding, dict(F, summary=Liar("DIFFERENT"))), "REVIEW_INPUT_NOT_FINDING_ONLY")
        self.assertEqual(code(c.accept_finding, LDict(F)), "REVIEW_INPUT_NOT_FINDING_ONLY"); self.assertEqual(len(c._replay()["findings"]), n)
        self.assertIsNone(code(c.accept_finding, dict(F))); self.assertEqual(len(c._replay()["findings"]), n)                                  # genuine identical resubmission: idempotent
        G = dict(F, finding_id="F2"); self.assertIsNone(code(c.accept_finding, G)); self.assertEqual(len(c._replay()["findings"]), n + 1)       # unrelated genuine finding records
    def test_review_task_and_carrier_exact_types_and_forbidden_evidence_cannot_be_presented_as_permitted(self):
        c = mk(); self.assertEqual(code(c.bind_review_task, task(framing_hash=Liar("fh"))), "REVIEW_TASK_INVALID"); self.assertEqual(code(c.bind_review_task, task(forbidden_inputs=LList(["FORBID"]))), "REVIEW_TASK_INVALID")
        self.assertEqual(code(c.bind_review_task, task(permitted_evidence_refs=[Liar("ok1")])), "REVIEW_TASK_INVALID"); self.assertEqual(code(c.bind_review_task, LDict(task())), "REVIEW_TASK_INVALID")
        self.assertIsNone(code(c.bind_review_task, task())); self.assertEqual(c._replay()["findings"], [])
        class Perm(str):                                                             # claims to be the permitted ref (eq True, permitted hash) while its TEXT is the forbidden input
            def __eq__(s, o): return True
            __hash__ = lambda s: hash("ok1")
        bad = Perm("FORBID"); self.assertEqual(code(c.accept_review_finding, carrier(evidence_refs=[bad])), "REVIEW_CARRIER_VALUES_INVALID"); self.assertEqual(c._replay()["findings"], [])
        self.assertEqual(code(c.accept_review_finding, carrier(author=Liar("a"))), "REVIEW_CARRIER_VALUES_INVALID"); self.assertEqual(code(c.accept_review_finding, carrier(evidence_refs=LList(["ok1"]))), "REVIEW_CARRIER_VALUES_INVALID")
        self.assertEqual(code(c.accept_review_finding, carrier(topology="AI", model_version=Liar("m"))), "REVIEW_MODEL_VERSION_REQUIRED")
        self.assertEqual(code(c.accept_review_finding, carrier(evidence_refs=["FORBID"])), "REVIEW_FORBIDDEN_INPUT_USED")                           # control: the plain forbidden ref is still refused by the owner rule
        self.assertIsNone(code(c.accept_review_finding, carrier())); self.assertEqual(len(c._replay()["findings"]), 1)                           # SAME core: the genuine carrier records
        self.assertIsNone(code(c.accept_review_finding, carrier())); self.assertEqual(len(c._replay()["findings"]), 1)                           # identical resubmission idempotent
if __name__ == "__main__": unittest.main()
