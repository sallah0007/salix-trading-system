"""R120 items 1/4 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Damage inside the acceptance CAS window: paired FW and solo ML at published0, file-backed source and FileWitness, accepted 21, mint 22. At the head `put_if_match` of the row journal (after the last `verify()`), the creation marker is removed or its fence raised by 1, then UnknownCommit is injected BEFORE or AFTER the real conditional write (or none). FOUND on 6f45bb4f: the path returned the accepted record 22 (the 4 none/after cases per Python reported the refusal only LATER, by a following step). REPAIR (partial): the proof is repeated after the publication and after an UnknownCommit resolved to our own record, and the damage is refused AT the commit with a named code. NAMED LIMIT, NOT CLOSED: the marker and the journal head are different stores, so the publication is not atomic with the proof; the record 22 stays in the chain in the none/after cases (asserted below as the limit so a future atomic design flips it on purpose). Owner of the atomic design: Manager."""
import os, tempfile, unittest
from .test_r117_time_witness import child
W = {"remove_created": "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "fence_plus1": "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD"}
class CasWindow(unittest.TestCase):
    def test_1_the_commit_refuses_with_a_named_code_and_no_parent_is_produced_after_a_write_inside_the_window(self):
        n = 0
        for k in ("fw", "ml"):
            for how, inner in W.items():
                for fault in ("none", "after"):
                    d = tempfile.mkdtemp(); rc, c, err = child("cut", k, "published0", d); self.assertEqual(rc, 0, err)
                    rc, r, err = child("resume", k, "published0", d, R120_CAS_DAMAGE=how, R120_CAS_FAULT=fault); self.assertEqual(rc, 0, err); tag = (k, how, fault, r)
                    self.assertEqual(r["code"], "ATTEMPT_TIME_SOURCE_DAMAGED_INSIDE_THE_COMMIT_WINDOW_HELD:" + inner, tag); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED", tag)
                    self.assertIn(22, [x.get("time") for x in r["records"]], (tag, "NAMED LIMIT: the published record is not rolled back; the proof is not atomic with the CAS")); n += 1
        self.assertEqual(n, 8)
    def test_2_a_loss_before_the_write_leaves_only_the_earlier_row_and_no_parent(self):
        for k in ("fw", "ml"):
            for how, inner in W.items():
                d = tempfile.mkdtemp(); rc, c, err = child("cut", k, "published0", d); rc, r, err = child("resume", k, "published0", d, R120_CAS_DAMAGE=how, R120_CAS_FAULT="before")
                self.assertEqual(r["code"], inner, (k, how, r)); self.assertEqual([x.get("time") for x in r["records"]], [21, None], (k, how, r)); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED")
    def test_3_control_the_undamaged_path_completes(self):
        for k in ("fw", "ml"):
            d = tempfile.mkdtemp(); child("cut", k, "published0", d); rc, r, err = child("resume", k, "published0", d); self.assertEqual((rc, r["code"], r["status"]), (0, None, "COMPLETE_VERIFIED"), (k, r))
if __name__ == "__main__": unittest.main()
