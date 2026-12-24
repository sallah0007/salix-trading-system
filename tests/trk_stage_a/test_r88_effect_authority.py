"""R88 items 4-5 (SIM; CODER_AUTHORED_EXECUTION). R87 BASELINE (Manager reproduction, recorded before repair): revoking the program at the `recorded` cut still ISSUED on the original run (issuer 0 -> 1, COMPLETE_VERIFIED) and the resumed run issued too; DENIED rights there issued on the original but the resumed run held and the pure read said CORRUPT; at `issued` a denied right made the historical read CORRUPT; early denied resumes wrote Core journal records before holding. FIX: fresh evidence equality is NOT permission. Every NEW effect (pipeline, recording, issuance) needs the JOINT current state (program, ceiling, rights) at ONE instant under the route's serialization, re-checked after the effect; the pure read never consults current permission and reports `current_use` separately."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_authority as AU
from . import test_r87_authority as T
RA, RC = T.RA, T.RC
LABELS = [c for c in ("planned", "admitted0", "derived0", "committed0", "accepted0", "published0", "admitted1", "derived1", "committed1", "accepted1", "published1", "finalFW_before_receipt", "legFW_done", "finalML_before_receipt", "legML_done", "recorded", "issued", "final")]
CHANGES = {"program revoked": lambda f: f.w.auth.mutate_program(RA, revoked=True), "rights denied": lambda f: f.w.auth.set_rights("DENIED", "r88-denied"), "ceiling revoked": lambda f: f.w.auth.mutate_ceiling(RC, revoked=True)}
def spy(g):
    n = {"issue": 0, "record": 0, "admit": 0}
    import stage_a.candidate_s3a.sim_recording as REC, stage_a.candidate_s3a.sim_fw_ml as FM
    o_i, o_r, o_a = FM.SimPredictiveIssuer.issue, g.rec.save_from_route, g.w.admit
    def i(s, *a, **k): n["issue"] += 1; return o_i(s, *a, **k)
    def r(*a, **k): n["record"] += 1; return o_r(*a, **k)
    def ad(*a, **k): n["admit"] += 1; return o_a(*a, **k)
    FM.SimPredictiveIssuer.issue = i; g.rec.save_from_route = r; g.w.admit = ad
    return n, (lambda: setattr(FM.SimPredictiveIssuer, "issue", o_i))
def run(change, at):
    f = F.Feed.new()
    def st(label):
        if label == at: change(f)
        f.cut(label)
    try: f.run(stages=st)
    except Refusal as e: f.held = e.code
    return f
def clean():
    f = run(lambda f: None, "planned"); f.cut("final"); return f
class T88(unittest.TestCase):
    def test_1_baseline_reproduced_original_run_no_longer_issues_after_a_revocation_at_recorded(self):
        for name in CHANGES:
            f = run(CHANGES[name], "recorded"); self.assertEqual(len(f.images()["issuer"]), 0, name); self.assertTrue(getattr(f, "held", "").startswith("SIM_EFFECT_"), (name, getattr(f, "held", None)))
    def test_2_all_cuts_resume_holds_every_new_effect_with_zero_writes_and_no_spy_hits(self):
        for name, ch in CHANGES.items():
            f = clean()                                              # the clean world (cuts taken once, plus the final)
            for label in LABELS:
                if label not in [c[0] for c in f.cuts]: continue
                g = T.open_cut(f, label); ch(g); before = copy.deepcopy(g.images()); n, undo = spy(g)
                try:
                    try: g.resume(g.w.auth.evidence()); got = None
                    except Refusal as e: got = e.code
                finally: undo()
                complete = g.read()["status"] == "COMPLETE_VERIFIED" and label in ("issued", "final")
                if label in ("issued", "final"): self.assertIsNone(got, (name, label)); self.assertEqual((n["issue"], n["record"], n["admit"]), (0, 0, 0), (name, label)); self.assertEqual(g.images(), before, (name, label))     # nothing left to do: a no-op, never a false denial
                else:
                    self.assertTrue(got and (got.startswith("SIM_EFFECT_") or got.startswith("CAND_") or got.startswith("SIM_STRICT_")), (name, label, got)); self.assertEqual((n["issue"], n["record"]), (0, 0), (name, label))
                    if label in ("planned", "admitted0", "derived0", "committed0", "accepted0", "published0", "admitted1", "derived1", "committed1", "accepted1", "published1"): self.assertEqual(g.images(), before, (name, label, "early cut: a denied resume writes NOTHING (R87 added Core records and a seq0 rowtx head before holding)"))
    def test_3_unrelated_scope_and_clean_controls_are_not_falsely_denied(self):
        f = clean()
        for label in ("recorded", "legML_done", "planned"):
            g = T.open_cut(f, label); self.assertEqual(g.w.auth.effect_state()[1], ()); g.resume(g.w.auth.evidence()); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", label)
    def test_4_historical_read_is_separate_from_current_use(self):
        f = clean(); g = T.open_cut(f, "final"); g.w.auth.set_rights("DENIED", "late"); rd = g.read()
        self.assertEqual(rd["status"], "COMPLETE_VERIFIED"); self.assertEqual(rd["fields"]["current_use"], ["SIM_EFFECT_RIGHTS_NOT_ALLOWED_HELD"]); self.assertEqual(rd["problems"], [])
    def test_5_the_authority_moving_during_an_effect_is_held_and_aba_is_a_new_epoch(self):
        f = F.Feed.new(); e0 = f.w.auth.evidence()
        def move(): f.w.auth.mutate_program(RA, revoked=True); f.w.auth.mutate_program(RA, revoked=False)      # revoke then restore: same CONTENT, new epoch
        try: f._effect("x", move)
        except Refusal as e: self.assertTrue(e.code in ("SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD", "SIM_EFFECT_AUTHORITY_MOVED_DURING_EFFECT_HELD"), e.code)
        else: self.fail("ABA inside an effect accepted")
        self.assertEqual(f.w.auth.evidence(), e0)
    def test_6_effect_state_is_joint_each_term_decides_alone(self):
        for name, ch in CHANGES.items():
            f = F.Feed.new(); ch(f); self.assertEqual(len(f.w.auth.effect_state()[1]), 1, name)
        f = F.Feed.new(); self.assertEqual(f.w.auth.effect_state()[1], ())
if __name__ == "__main__": unittest.main()
