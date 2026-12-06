"""R56 s32: evidence-truth verdicts compare/measure evidence fields; a str/int subclass with forged __ne__/__gt__/__rsub__ made mismatching or stale evidence VALID. The verdict inputs must be exact types. Synthetic only; the evidence index remains caller-supplied and NOT admitted authority."""
import unittest
from stage_a.tracker import evidence_truth as ET
from .test_r26_evidence_truth import rec, claim

class NeverNe(str):
    def __ne__(self, o): return False
    def __eq__(self, o): return True
    __hash__ = str.__hash__
class FreshInt(int):
    def __gt__(self, o): return False
    def __lt__(self, o): return False
    def __le__(self, o): return False
    def __ge__(self, o): return False
    def __rsub__(self, o): return 0
    def __sub__(self, o): return 0
class SubRec(ET.EvidenceRecord): pass
class SubClaim(ET.TransitionClaim): pass

class ExactEvidence(unittest.TestCase):
    def test_plain_valid_still_valid(self): self.assertEqual(ET.judge_transition_evidence(claim(), {"E1": rec()}, 12).status, ET.VALID)
    def test_forged_ne_cannot_hide_a_mismatch(self):
        for f in ("subject", "version_or_hash", "instrument", "timeframe", "battery", "vintage", "result", "approval_state"):
            r = ET.judge_transition_evidence(claim(), {"E1": rec(**{f: NeverNe("WRONG")})}, 12); self.assertNotEqual(r.status, ET.VALID, f)
    def test_forged_int_cannot_make_stale_or_future_evidence_fresh(self):
        for kw in (dict(available_at=FreshInt(0)), dict(available_at=FreshInt(99)), dict(max_age=FreshInt(0))):
            self.assertNotEqual(ET.judge_transition_evidence(claim(), {"E1": rec(**kw)}, 12).status, ET.VALID, kw)
        self.assertIsNone(ET.valid_until(claim(), {"E1": rec(available_at=FreshInt(0))}))
    def test_subclassed_record_or_claim_is_not_evidence(self):
        r = rec(); sr = SubRec(**r.__dict__); self.assertNotEqual(ET.judge_transition_evidence(claim(), {"E1": sr}, 12).status, ET.VALID)
        c = claim(); sc = SubClaim(**c.__dict__); self.assertEqual(ET.judge_transition_evidence(sc, {"E1": rec()}, 12).status, ET.UNPROVABLE)
    def test_forged_claim_fields_are_malformed(self):
        self.assertEqual(ET.judge_transition_evidence(claim(subject=NeverNe("S")), {"E1": rec()}, 12).status, ET.UNPROVABLE)
        self.assertEqual(ET.judge_transition_evidence(claim(), {"E1": rec()}, FreshInt(12)).status, ET.UNPROVABLE)
