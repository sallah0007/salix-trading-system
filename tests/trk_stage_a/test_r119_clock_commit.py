"""R119 item 1 (R118 item 1 residual; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 0d7d13fd: with the durable source verified at open, at accept() entry and at the start of mint(), a creation marker removed (or its fence raised by 1) AFTER the bound `_time.mint` returned (22) and BEFORE the acceptance CAS was not seen: the acceptance was committed under the damaged proof. CAUSE: `RowAcceptor.accept` re-proved the source only before the mint, so a mint that returned and a commit that followed were separated by an unproved window; R118 tests damaged only BEFORE the resume. FIX: the durable source is re-proven immediately before the append, a spent mint stays spent and is never re-minted, and nothing is accepted."""
import os, tempfile, unittest
from .test_r117_time_witness import child, last, wnames, tfile
from .test_r118_time_marker import EXPECT

class AfterMint(unittest.TestCase):
    def test_1_a_marker_damaged_after_the_mint_returned_is_held_before_the_commit_paired_and_solo_at_published0(self):
        n = 0
        for k in ("fw", "ml"):
            for lab in ("published0",):      # published1 is an idempotent replay: no mint happens, so no after-mint window exists (control below)
                for how, want in EXPECT.items():
                    d = tempfile.mkdtemp(); rc, c, err = child("cut", k, lab, d); self.assertEqual(rc, 0, err)
                    rc, r, err = child("resume", k, lab, d, R119_DAMAGE_AFTER_MINT=how); self.assertEqual(rc, 0, err)
                    self.assertEqual(r["code"], want, (k, lab, how, r)); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED", (k, lab, how))
                    self.assertEqual([x for x in r["records"] if "time" in x], [x for x in c["records"] if "time" in x], (k, lab, how, "no accepted row (no accepted time) is added under an invalid proof")); n += 1
        self.assertEqual(n, 4)
    def test_3_an_idempotent_replay_at_published1_mints_nothing_so_the_after_mint_hook_never_fires(self):
        for k in ("fw", "ml"):
            d = tempfile.mkdtemp(); child("cut", k, "published1", d); rc, r, err = child("resume", k, "published1", d, R119_DAMAGE_AFTER_MINT="remove_created")
            self.assertEqual((rc, r["mints"], r["status"]), (0, [], "COMPLETE_VERIFIED"), (k, r))
    def test_2_the_undamaged_control_completes(self):
        for k in ("fw", "ml"):
            d = tempfile.mkdtemp(); child("cut", k, "published1", d); rc, r, err = child("resume", k, "published1", d)
            self.assertEqual((rc, r["code"], r["status"]), (0, None, "COMPLETE_VERIFIED"), (k, r))
if __name__ == "__main__": unittest.main()
