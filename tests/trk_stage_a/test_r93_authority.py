"""R93 P1/P2 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False). The Manager accepted the R92 historical semantics for the SIM only: an exact replay of an ALREADY COMMITTED request with verified history and an unchanged request, zero writes and a LABELLED historical result may survive a current revocation; new work and the completion of a prepared record need CURRENT joint validity at the effect boundary (under the fence or as a hold); a historical output is never a current use. This file adds the combinations R92 did not drive: revoked + ABA + forged authority + missing desk + float time + changed readback, and an interruption before and after the commit marker. The independent anchor and prefix-rollback controls stay in test_r91_adoption / test_r90_*."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_composition as M
from .r91_world import world, cold, snap, changed, go, code, RB, PAIR
from .test_r91_effects import mutate_commit
from .test_r91_adoption import act_revoke, act_revoke_restore
from .test_r92_authority import crash_after_prepared, fresh
def crash_at(c, name):
    def boom(): raise OSError("process exit at " + name)
    M.HOOKS[name] = boom
    try: go(c)
    except OSError: pass
    finally: M.HOOKS.clear()
class Label(unittest.TestCase):
    def test_1_a_historical_replay_is_labelled_and_a_fresh_effect_is_labelled_fresh_and_neither_is_qualified(self):
        f, c = world(True); z = go(c); self.assertEqual((z.replayed, z.basis, z.qualified), (False, "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY", False))
        g, c2 = cold(f); act_revoke(g, c2, None); h = go(c2); self.assertEqual((h.replayed, h.writes, h.basis, h.qualified), (True, 0, "HISTORICAL_RECORD_NOT_CURRENT_USE", False))
        self.assertIn("current authority", c2.read()["evidence"]["NOT_CHECKED_BY_A_PURE_READ"])      # the pure read never claims current authority
class Interruption(unittest.TestCase):
    def test_2_a_cut_after_the_commit_marker_is_history_a_cut_before_it_is_a_prepared_record_that_needs_current_authority(self):
        f, c = world(True); crash_at(c, "after_commit"); g, c2 = cold(f); self.assertEqual(c2.read()["status"], "VERIFIED"); act_revoke(g, c2, None); b = snap(g)
        h = go(c2); self.assertEqual((h.replayed, h.writes, changed(b, snap(g))), (True, 0, {}))      # committed before the cut: historical, nothing written
        f2, c3 = world(True); crash_at(c3, "after_consume"); self.assertEqual(c3.read()["status"], "INCOMPLETE"); act_revoke(f2, c3, None); g2, c4 = cold(f2); b2 = snap(g2)
        out = code(go, c4); self.assertTrue(out and "REVOKED" in out, out); self.assertEqual((changed(b2, snap(g2)), c4.effects()), ({}, (0, 0)))
    def test_3_after_a_cut_a_revoke_then_restore_is_a_current_valid_state_so_the_completion_runs_once_under_the_later_epoch_and_aba_after_the_commit_leaves_history_readable(self):
        # my first expectation (held) was WRONG and is withdrawn: across a restart the restored state IS current joint validity, the commit authority is the later epoch (the R92 rule: not older than the prepared decision), so the completion is a legitimate fresh effect; the in-run ABA (test_4) is what the fence holds
        f, c = world(True); crash_at(c, "after_consume"); act_revoke_restore(f, c, None); g, c2 = cold(f); self.assertEqual(c2.read()["status"], "INCOMPLETE"); h = go(c2); self.assertEqual((h.replayed, h.basis, c2.effects(), c2.read()["status"]), (False, "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY", (1, 1), "VERIFIED"))
        f2, c3 = fresh(); g2, c4 = cold(f2); act_revoke_restore(g2, c4, None); self.assertEqual(c4.read()["status"], "VERIFIED"); h = go(c4); self.assertEqual((h.replayed, h.writes), (True, 0))
    def test_4_an_aba_inside_the_effect_window_is_held_before_any_write(self):
        f, c = world(True); b = snap(f)
        def aba(): act_revoke_restore(f, c, None)
        M.HOOKS["before_adopt"] = aba
        try: out = code(go, c)
        finally: M.HOOKS.clear()
        self.assertIsNotNone(out, "an ABA between staging and the adoption must hold"); self.assertEqual(c.effects(), (0, 0))
class Forged(unittest.TestCase):
    def test_5_a_forged_commit_authority_or_a_missing_desk_stays_inconsistent_under_revocation_and_is_never_replayed(self):
        for label, fn in (("forged epoch", lambda b: dict(b, authority=[999, "0" * 64])), ("missing desk", None)):
            f, c = fresh()
            if fn is not None: g, c2 = mutate_commit(f, fn)
            else:
                g, c2 = cold(f)
                for k in [k for k in list(g.issuer_store._d) if k.endswith("/desk") or k == M.PFX + "desk"]: del g.issuer_store._d[k]
            act_revoke(g, c2, None); self.assertEqual(c2.read()["status"], "INCONSISTENT", label); self.assertEqual(c2.effects(), (0, 0), label)
            b = snap(g); out = code(go, c2); self.assertIsNotNone(out, label); self.assertEqual(changed(b, snap(g)), {}, label)
class Changed(unittest.TestCase):
    def test_6_a_changed_readback_is_not_an_exact_replay_and_is_refused_under_revocation_with_zero_writes(self):
        f, c = fresh(); g, c2 = cold(f); act_revoke(g, c2, None); b = snap(g)
        out = code(go, c2, readback=RB(UPSTREAM_GENERATION_ID=PAIR[1] + "x")); self.assertIsNotNone(out); self.assertEqual(changed(b, snap(g)), {}); self.assertEqual(c2.effects(), (1, 1))
        h = go(c2); self.assertEqual((h.replayed, h.writes), (True, 0))      # the unchanged exact request is still the same history
    def test_7_a_float_forecast_time_in_the_prepared_decision_is_not_verified_even_when_the_commit_hash_is_recomputed(self):
        f, c = fresh()
        g, c2 = cold(f); k = [k for k in g.issuer_store._d if k.endswith("/prepared")][0]; import json
        body = json.loads(g.issuer_store._d[k][0]); body["decision"]["forecast_time"] = float(body["decision"]["forecast_time"]); g.issuer_store._d[k] = (M._dump(body), g.issuer_store._d[k][1])
        self.assertNotEqual(c2.read()["status"], "VERIFIED"); self.assertEqual(c2.effects(), (0, 0))
if __name__ == "__main__": unittest.main()
