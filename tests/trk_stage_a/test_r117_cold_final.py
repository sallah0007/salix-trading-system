"""R117 item 7 (09; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R116 (reproduced on 8fb50586): a durable issued parent whose delivered[0][2], outcome_bind[0][1] or outcome_bind[-1][1] was zeroed (the record check re-computed) was held only AFTER the feed re-admitted its children: 9/9 late holds CHANGED state (images, store, ledger, mints, witness); three also added the parent ML at the FW-done cut. WHY R116 missed it: its test_3b asserted only the late code and omitted the same-state assertion; the claim that cold data is unreadable was wrong (the feed's own final store holds the finals). FIX: `SettledParent._cold_final_check` reads the stored finals from `final_store` with the independent identity (`identity_of(side, sub) == ident`, `outcome_for(ident)`) and compares the record's sub_ids, outcome_bind and delivered values BEFORE any admission."""
import copy, unittest
from unittest.mock import patch
from stage_a.gateway import response_issue as RI
from stage_a.candidate_s3a import sim_settled_parent as SP
from . import test_r112_recovery as R
from .test_r116_population import edit, snap, zero_d, zero_o, CUTS, DECL
from .test_r107_source import code

NEW = "SIM_SETTLED_PARENT_COLD_FINAL_DIFFERS_FROM_THE_RECORD_HELD"
def zero_o_last(rec): rec["outcome_bind"][-1][1] = "00" * 32
EDITS = {"delivered_0": zero_d, "outcome_bind_0": zero_o, "outcome_bind_last": zero_o_last}

class Cold(unittest.TestCase):
    def _case(self, k, lab, fn):
        with R.legacy_off():
            env = R.Env(k)
            with env.active():
                f, sp, box = R.cut(k, env, lab); ps = [x[len("issue/package/"):] for x in env.store._d if x.startswith("issue/package/")]; self.assertTrue(ps, (k, lab))
                for p in ps: edit(env, p, fn)
                g = R.reopen(k, env, box, env.sp()); s0 = snap(g, env); c = code(R.resume, g, k); s1 = snap(g, env)
                return c, g.read()["status"], s0 == s1, (k, lab)
    def test_1_nine_edits_are_held_before_any_effect_with_identical_state(self):
        n = 0
        for k, lab in CUTS:
            for name, fn in EDITS.items():
                c, st, same, tag = self._case(k, lab, fn); n += 1
                self.assertEqual((c, same), (NEW, True), (tag, name, c, "held PRE-effect, state identical")); self.assertNotEqual(st, "COMPLETE_VERIFIED", (tag, name))
        self.assertEqual(n, 9)
    def test_2_the_unedited_control_completes_at_every_cut(self):
        for k, lab in CUTS: self.assertEqual(self._case(k, lab, lambda r: None)[:2], (None, "COMPLETE_VERIFIED"), (k, lab))
    def test_3_removing_the_check_returns_to_the_nine_late_changes_and_restoring_it_protects_again(self):
        with patch.object(SP.SettledParent, "_cold_final_check", lambda self, g, side, sd: None):
            late = [self._case(k, lab, fn) for k, lab in CUTS for fn in EDITS.values()]
        self.assertTrue(all(c != NEW for c, _s, _same, _t in late), "without the check the new code is never raised")
        self.assertEqual(sum(1 for _c, _s, same, _t in late if not same), 9, "9/9 late holds changed state (the R116 defect)")
        again = [self._case(k, lab, fn) for k, lab in CUTS for fn in EDITS.values()]
        self.assertEqual([(c, same) for c, _s, same, _t in again], [(NEW, True)] * 9)
    def test_4_a_malformed_empty_parent_is_held_before_any_effect(self):
        def empty(env, p): env.store._d["issue/package/" + p] = (b"{}",) + tuple(env.store._d["issue/package/" + p][1:]) if isinstance(env.store._d["issue/package/" + p], tuple) else b"{}"
        for k, lab in CUTS:
            with R.legacy_off():
                env = R.Env(k)
                with env.active():
                    f, sp, box = R.cut(k, env, lab); ps = [x[len("issue/package/"):] for x in env.store._d if x.startswith("issue/package/")]
                    for p in ps: empty(env, p)
                    g = R.reopen(k, env, box, env.sp()); s0 = snap(g, env); c = code(R.resume, g, k); s1 = snap(g, env)
                    self.assertEqual((c, s0 == s1), ("SIM_SETTLED_PARENT_STORED_MEMBERSHIP_DIFFERS_FROM_THE_DECLARED_HELD", True), (k, lab, c))      # the membership check (empty sub_ids) holds before the self-check
    def test_5_a_changed_horizon_or_interval_is_held_pre_effect_at_published1_and_legFW_done(self):
        for k, lab in (("fw", "published1"), ("ml", "published1"), ("fw", "legFW_done")):
            for kw in (dict(horizon="h2"), dict(interval=(0, 64))):
                with R.legacy_off():
                    A = R.Env(k)
                    with A.active(): f, sp, box = R.cut(k, A, lab)
                    B = R.Env(k, **kw); B.store._d.update(copy.deepcopy(A.store._d)); B.time_backend = A.time_backend; B.time_witness = A.time_witness
                    with B.active():
                        g = R.reopen(k, B, box, B.sp()); s0 = snap(g, B); c = code(R.resume, g, k); s1 = snap(g, B)
                        self.assertEqual((c, s0 == s1), ("SIM_SETTLED_PARENT_REGISTERED_REQUEST_DIFFERS_FROM_THE_RECORDED_ONE_HELD", True), (k, lab, kw, c))
if __name__ == "__main__": unittest.main()
