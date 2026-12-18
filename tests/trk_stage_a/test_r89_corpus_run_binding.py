"""R89 item 11 (SIM; supplied-only; CODER_AUTHORED_EXECUTION; UNQUALIFIED; the governed certificate and independent assurance are unchanged). Manager observation reproduced: two different supplied test POPULATIONS (a clean implementation pair, and mutated pairs) over the SAME corpus share one `corpus_identity`, because that digest covers only the supplied vectors. Added: `impl_fingerprints` and `run_binding` (corpus identity + both implementation fingerprints + verdict) so candidate evidence for the exact corpus, expected bits, program versions and verdict is distinct from the corpus-only digest. Limits: a fingerprint covers the callback code bytes/constants/defaults, NOT captured closure state or external versions; it identifies, it does not certify."""
import unittest
from stage_a.tracker import typed_program_runtime as TR
from . import test_r56_typed_program_runtime as P56, test_r86_calc_controls as C, test_r88_calc_corpus24 as K
class T(unittest.TestCase):
    def test_1_populations_over_one_corpus_share_the_corpus_identity_but_not_the_run_binding(self):
        c = C.corpus24(); clean = TR.golden_corpus_evidence(c, P56.impl_a, P56.impl_b); n = 0
        for name in K.KILL:
            for t, a, b in K.placements(name):
                ev = TR.golden_corpus_evidence(c, a, b); self.assertEqual(ev["corpus_identity"], clean["corpus_identity"], (name, t))      # REPRODUCED: the supplied-only digest cannot tell the populations apart
                self.assertNotEqual(ev["run_binding"], clean["run_binding"], (name, t)); n += 1
        self.assertEqual(n, 12); self.assertEqual(clean["labels"], ("CANDIDATE_EVIDENCE", "NOT_THE_GOVERNED_CERTIFICATE", "NO_ASSURANCE_AWARDED"))
    def test_2_the_run_binding_moves_with_corpus_labels_expected_bits_and_the_verdict(self):
        c = C.corpus24(); base = TR.golden_corpus_evidence(c, P56.impl_a, P56.impl_b)["run_binding"]
        d = [dict(v) for v in c]; d[0] = dict(d[0], id=d[0]["id"] + "x"); self.assertNotEqual(TR.golden_corpus_evidence(d, P56.impl_a, P56.impl_b)["run_binding"], base)
        d = [dict(v) for v in c]; d[-1] = dict(d[-1], expect=("OK", bytes(8))); self.assertNotEqual(TR.golden_corpus_evidence(d, P56.impl_a, P56.impl_b)["run_binding"], base)
        self.assertEqual(TR.golden_corpus_evidence(c, P56.impl_a, P56.impl_b)["run_binding"], base)      # deterministic
    def test_2b_two_clean_pairs_with_the_same_verdict_and_corpus_still_differ_in_the_run_binding(self):
        c = C.corpus24(); wrapped = lambda i: P56.impl_a(i)      # behaviourally identical, different code
        e1 = TR.golden_corpus_evidence(c, P56.impl_a, P56.impl_b); e2 = TR.golden_corpus_evidence(c, wrapped, P56.impl_b)
        self.assertEqual((e1["gate_status"], e1["corpus_identity"]), (e2["gate_status"], e2["corpus_identity"])); self.assertNotEqual(e1["impl_fingerprints"], e2["impl_fingerprints"]); self.assertNotEqual(e1["run_binding"], e2["run_binding"])
    def test_3_a_missing_corpus_or_a_non_callable_pair_binds_nothing(self):
        self.assertIsNone(TR.golden_corpus_evidence([], P56.impl_a, P56.impl_b)["run_binding"]); self.assertIsNone(TR.golden_corpus_evidence(C.corpus24(), P56.impl_a, 5)["run_binding"])
if __name__ == "__main__": unittest.main()
