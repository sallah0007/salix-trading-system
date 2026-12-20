"""R118 item 1 (R117/6; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 76d12096: after open, removing the CREATED marker or raising its fence by 1 at published0/published1 (paired fw and solo ml) was NOT held: all eight resumes consumed and four minted 22 despite the damage. CAUSE: the creation marker, binding and continuity were verified only in `DurableAttemptTime.__init__`; `mint` re-checked only the witness high-water and floor, and `RowAcceptor.accept` never re-verified the source before an effect. WHY MISSED: every R116/R117 damage test damaged the files BEFORE the child opened (construction held it). FIX: `DurableAttemptTime.verify()` (marker bytes == binding, state binding, continuity) at mint and at the start of every accept, before any effect, even without a mint."""
import json, os, subprocess, sys, tempfile, unittest
from stage_a.candidate_s3a import sim_attempt_time as ATM
from .test_r117_time_witness import child, last, wnames, tfile

CODE = "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"
EXPECT = {"remove_created": CODE, "fence_plus1": "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD"}
def damaged(k, lab, how):
    d = tempfile.mkdtemp(); rc, c, err = child("cut", k, lab, d); assert rc == 0, err
    t0 = open(tfile(d)).read(); w0 = {n: open(os.path.join(d, "witness", n), "rb").read() for n in wnames(d)}
    rc, r, err = child("resume", k, lab, d, R118_DAMAGE=how); assert rc == 0, err
    return d, c, r, t0, w0

class Marker(unittest.TestCase):
    def test_1_a_marker_damaged_after_open_is_held_before_any_effect_paired_and_solo_at_published0_and_published1(self):
        for k in ("fw", "ml"):
            for lab in ("published0", "published1"):
                for how, want in EXPECT.items():
                    d, c, r, t0, w0 = damaged(k, lab, how)
                    self.assertEqual((r["code"], r["mints"], r["store_same"]), (want, [], True), (k, lab, how, r))
                    self.assertEqual(open(tfile(d)).read(), t0, "the time file did not advance: nothing minted"); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED")
    def test_2_the_undamaged_control_completes_and_the_old_defect_is_named(self):
        for k in ("fw", "ml"):
            d = tempfile.mkdtemp(); rc, c, err = child("cut", k, "published1", d); rc, r, err = child("resume", k, "published1", d)
            self.assertEqual((rc, r["code"], r["status"]), (0, None, "COMPLETE_VERIFIED"), (k, r))
if __name__ == "__main__": unittest.main()

class DirectMint(unittest.TestCase):
    def test_3_a_direct_mint_over_a_source_whose_creation_marker_is_gone_is_held_and_advances_nothing(self):
        import os, tempfile
        from stage_a.candidate_s3a import sim_attempt_time as ATM
        from stage_a.errors import Refusal
        d = tempfile.mkdtemp(); path = os.path.join(d, "t.json"); w = ATM.FileWitness(os.path.join(d, "w")); t = ATM.DurableAttemptTime(ATM.FileBackend(path), start=100, fence=1000, witness=w)
        self.assertEqual(t.mint(), 101); marker = [w._p(ATM.DurableAttemptTime.CREATED)]; self.assertTrue(os.path.exists(marker[0]), marker); os.remove(marker[0]); before = ATM.FileBackend(path).read(ATM.DurableAttemptTime.KEY)
        try: t.mint(); got = None
        except Refusal as e: got = e.code
        self.assertEqual(got, "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"); self.assertEqual(ATM.FileBackend(path).read(ATM.DurableAttemptTime.KEY), before, "a held mint advances nothing")

class NoVerify(unittest.TestCase):
    def test_4_a_source_that_declares_itself_durable_but_cannot_be_re_proven_is_held_before_any_mint(self):
        from stage_a.tracker import row_acceptance as RA
        from stage_a.errors import Refusal
        from . import test_r116_time_source as T
        W = T.W
        class P:
            SIM_DURABLE = True
            def __init__(self): self.minted = []
            def mint(self): self.minted.append(1); return 500
        s, js, rows, out, _a = W.rig(); h = out[0][1].row_hash; p = P(); a = RA.RowAcceptor(js, rows, W.T, p, W.CP())
        try: W.acc(a, h); c = None
        except Refusal as e: c = e.code
        self.assertEqual((c, p.minted), ("ATTEMPT_TIME_SOURCE_VERIFY_NOT_AVAILABLE_HELD", []))
