"""R124 L13 (CODER_AUTHORED_EXECUTION): a survivor of the R123 removal pass. `association_exact` compares TYPED: 1, 1.0 and True are three different values, also inside a nested intent / authority; untyped == would accept all of them."""
import unittest
from tracker_component.claims import association_exact
def ctx(n=1): return {"intent": {"n": n, "tags": ["a", n]}, "authority": {"issued_by": "O", "valid_until_seq": n}, "note": "x"}
class Typed(unittest.TestCase):
    def test_1_the_exact_retry_matches_and_a_numerically_equal_other_type_does_not(self):
        self.assertTrue(association_exact(dict(ctx(1)), ctx(1)))
        for other in (1.0, True):
            self.assertFalse(association_exact(dict(ctx(other)), ctx(1)), repr(other)); self.assertFalse(association_exact(dict(ctx(1)), ctx(other)), repr(other))
        self.assertFalse(association_exact({**ctx(1), "authority": {"issued_by": "O", "valid_until_seq": 1.0}}, ctx(1)))
        self.assertFalse(association_exact({**ctx(1), "intent": {"n": 1, "tags": ["a", 1.0]}}, ctx(1)))
if __name__ == "__main__": unittest.main()
