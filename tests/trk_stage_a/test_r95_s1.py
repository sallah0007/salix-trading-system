"""R95 S1 (SIM; CODER_AUTHORED_EXECUTION; supplied-only, UNQUALIFIED; NO award, no certificate promoted, no corpus edited). Manager finding: five repeated-trivial-input CATEGORY LABELS gave an identical digest for distinct populations. ACTUAL CORPUS IDENTIFIED (read, `test_r86_calc_controls.corpus24`): 24 cases over exactly FIVE category labels (signed_zero 7, boundary 5, subnormal 5, overflow 4, domain_failure 3), no two cases share (inputs, expect). The digest (`sim_golden._identity` / `typed_program_runtime`: domain_hash over (id, category, inputs, expect) per case) is an IDENTITY of the supplied tuples, never a measure of independence: it differs when ANY of id/category/inputs/expect differs, and it is equal exactly when the tuples are equal. The Manager's identical-digest observation is therefore reproducible here only for tuples that are identical; a population of five labels over ONE repeated trivial input with distinct ids has distinct digests but an EFFECTIVE input count of 1. This test pins both facts and the effective-input count; it validates nothing about the Manager's own population (not supplied): that population must be identified and validated independently before any future qualification."""
import unittest
from stage_a.candidate_s3a import sim_golden as G
from . import test_r86_calc_controls as C
LABELS = ("signed_zero", "boundary", "subnormal", "overflow", "domain_failure")
def effective(vs): return len({repr((v["inputs"], v["expect"])) for v in vs})
class Corpus(unittest.TestCase):
    def test_1_the_actual_corpus_has_five_labels_and_no_repeated_input_expect_pair(self):
        vs = C.corpus24(); self.assertEqual((len(vs), sorted({v["category"] for v in vs}), effective(vs)), (24, sorted(LABELS), 24))
    def test_2_the_identity_changes_with_any_single_field_and_is_equal_only_for_equal_tuples(self):
        vs = C.corpus24(); base = G._identity(vs)
        self.assertIsNotNone(base)
        import copy
        for field, val in (("id", "x"), ("category", "boundary_x"), ("inputs", [0.0, 0.0]), ("expect", "00")):
            m = copy.deepcopy(vs); m[0][field] = val; self.assertNotEqual(G._identity(m), base, field)
        self.assertEqual(G._identity(copy.deepcopy(vs)), base)
    def test_3_five_labels_over_one_repeated_trivial_input_have_distinct_digests_but_one_effective_input(self):
        triv = lambda ids: [{"id": "t%s%d" % (c[0], i), "category": c, "inputs": [1.0, 1.0], "expect": "3ff0000000000000"} for i, c in enumerate(ids)]
        a, b = triv(LABELS), triv(tuple(reversed(LABELS)))
        self.assertEqual((effective(a), effective(b)), (1, 1)); self.assertNotEqual(G._identity(a), G._identity(b))      # distinct digests; yet independence (effective inputs) is 1 for both: the digest is never evidence of independence
        self.assertLess(effective(a), effective(C.corpus24()))
if __name__ == "__main__": unittest.main()
