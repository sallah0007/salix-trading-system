"""R56 Stage 2: Health expectation / profile registry do not trust caller-supplied equality. Pre-fix: an assertion whose state was a forged-__eq__ str subclass was accepted and returned as the resolved expectation (NOT_EXPECTED); a forged-__eq__ subject matched a different subject and returned EXPECTED."""
import unittest
from stage_a.errors import Refusal
from stage_a.health import expectation as X

class Forged(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__

def resolved(subject="sub", state="EXPECTED"): return lambda ref: X.ResolvedExpectation("ref", subject, state, 1, 100, True, True, False)

class ExpectationExactTypes(unittest.TestCase):
    def test_positive_control(self):
        a = X.ExpectationAssertion("sub", "EXPECTED", 1, 100, "ref"); self.assertEqual(X.expectation_for([a], "sub", 50, resolved()), ("EXPECTED", ""))
    def test_forged_assertion_fields_are_refused(self):
        for args in ((Forged("sub"), "EXPECTED", 1, 100, "ref"), ("sub", Forged("NOT_EXPECTED"), 1, 100, "ref"), ("sub", "EXPECTED", 1, 100, Forged("ref"))):
            with self.subTest(args):
                with self.assertRaises(Refusal): X.ExpectationAssertion(*args)
    def test_forged_query_subject_is_refused(self):
        a = X.ExpectationAssertion("sub", "EXPECTED", 1, 100, "ref")
        with self.assertRaises(Refusal): X.expectation_for([a], Forged("other"), 50, resolved())
    def test_forged_resolver_payload_is_not_a_match(self):
        a = X.ExpectationAssertion("sub", "EXPECTED", 1, 100, "ref")
        bad = lambda ref: X.ResolvedExpectation("ref", Forged("anything"), "EXPECTED", 1, 100, True, True, False)
        self.assertEqual(X.expectation_for([a], "sub", 50, bad)[0], "EXPECTATION_UNKNOWN")

    def test_resolved_window_must_be_integer_timestamps(self):
        # Root225: True/1.0 compare equal to 1 but are not timestamps; pre-fix these matched and returned EXPECTED.
        a = X.ExpectationAssertion("sub", "EXPECTED", 1, 100, "ref")
        for vf, vu in ((True, 100), (1, 100.0), (1.0, 100.0)):
            with self.subTest((vf, vu)):
                r = lambda ref, vf=vf, vu=vu: X.ResolvedExpectation("ref", "sub", "EXPECTED", vf, vu, True, True, False)
                self.assertEqual(X.expectation_for([a], "sub", 50, r)[0], "EXPECTATION_UNKNOWN")
        diff = lambda ref: X.ResolvedExpectation("ref", "sub", "EXPECTED", 2, 100, True, True, False)
        self.assertEqual(X.expectation_for([a], "sub", 50, diff)[0], "EXPECTATION_UNKNOWN")          # genuine different window
        self.assertEqual(X.expectation_for([a], "sub", 50, resolved())[0], "EXPECTED")                   # restoration

if __name__ == "__main__": unittest.main()
