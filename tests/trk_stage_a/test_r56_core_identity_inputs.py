"""R56 BATCH 50 (B05/B13 owning Core; Coder finding; clears no gate): quarantine / advance_epoch / fail-closed context-missing refuse non-identity-string inputs BEFORE any journal commit; before the repair a list/tuple reason was committed and poisoned every later replay."""
import unittest
from stage_a.errors import Refusal
from .test_r24_core import mk, code

class CoreIdentityInputs(unittest.TestCase):
    def test_bad_identity_inputs_commit_nothing_the_core_still_replays_and_the_same_core_then_takes_genuine_input(self):
        c = mk(); head = c._j.head() if hasattr(c, "_j") else None
        for subj, reason in ((None, "r"), ("S", None), ("", "r"), ("S", ""), ("  ", "r"), (5, "r"), ("S", 5), ("S", ["x"]), (("a",), "r"), ("S", b"r")):
            self.assertEqual(code(c.quarantine, subj, reason), "QUARANTINE_INPUT_INVALID", (subj, reason))
        for key in (None, "", " ", 5, ["k"], b"k"): self.assertEqual(code(c.advance_epoch, key, 1), "EPOCH_KEY_INVALID", key)
        for subj in (None, "", ["s"], 5): self.assertEqual(code(c.fail_closed_missing_context_metadata, subj), "QUARANTINE_INPUT_INVALID", subj)
        self.assertTrue(c.retry_allowed("S"))                                  # replay still works: nothing poisonous was committed
        if head is not None: self.assertEqual(c._j.head(), head)
        c.quarantine("S", "r"); self.assertFalse(c.retry_allowed("S")); self.assertIsNone(code(c.clear_reason, "S", "r", "certifier", "creator")); self.assertEqual(code(c.clear_reason, "S", "r", "certifier", "creator"), "REASON_NOT_OPEN")   # SAME core: genuine input restores the real lifecycle
        c.advance_epoch("k", 1); self.assertEqual(code(c.advance_epoch, "k", 1), "EPOCH_NOT_ADVANCING"); c.advance_epoch("k", 2)
    def test_unrelated_subject_is_unaffected_by_a_refused_quarantine(self):
        c = mk(); c.quarantine("A", "r"); self.assertEqual(code(c.quarantine, "B", ["x"]), "QUARANTINE_INPUT_INVALID"); self.assertFalse(c.retry_allowed("A")); self.assertTrue(c.retry_allowed("B"))
if __name__ == "__main__": unittest.main()
