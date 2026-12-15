"""R94 P1 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False). A prepared completion proves JOINT program/ceiling/rights at one defined effect instant under the fence (not only at an earlier gate), and a recorded commit/prepared authority epoch must be historically ELIGIBLE (membership of the durable log is not enough). Exact committed history with a later revocation stays historical (zero writes)."""
import threading, unittest
from stage_a.candidate_s3a import sim_ml_composition as M, sim_assembly as A, sim_authority as AU
from .r91_world import go, cold, snap, changed, code
from .test_r91_adoption import act_revoke, act_revoke_restore
from .test_r91_effects import mutate_commit
from .test_r92_authority import fresh
from .test_r93_authority import crash_at, world
def prepared():
    f, c = world(True); crash_at(c, "after_consume"); g, c2 = cold(f); return g, c2
def hooked(c, name, fn):
    M.HOOKS[name] = fn
    try: return code(go, c)
    finally: M.HOOKS.clear()
class Fence(unittest.TestCase):
    def test_1_a_revocation_after_the_attempt_gate_and_before_the_fence_is_held_with_nothing_written(self):
        g, c = prepared(); b = snap(g); out = hooked(c, "after_gate", lambda: act_revoke(g, c, None)); self.assertTrue(out and "REVOKED" in out, out)
        self.assertEqual((c.effects(), changed(b, snap(g), ignore=("authority",))), ((0, 0), {})); self.assertEqual(c.read()["status"], "INCOMPLETE")
    def test_2_a_revoke_then_restore_after_the_gate_is_an_aba_held_before_any_write_and_a_fresh_retry_then_completes_once(self):
        g, c = prepared(); b = snap(g); out = hooked(c, "after_gate", lambda: act_revoke_restore(g, c, None)); self.assertEqual(out, "SIM_ML_CONSUME_AUTHORITY_MOVED_SINCE_THE_ATTEMPT_GATE_HELD")
        self.assertEqual((c.effects(), changed(b, snap(g), ignore=("authority",))), ((0, 0), {})); self.assertEqual(code(go, c), "SIM_EFFECT_AUTHORITY_MOVED_SINCE_LAST_CHECK_HELD")      # the same handle keeps its own in-run epoch rule; a cold handle with fresh evidence proceeds
        g2, c2 = cold(g); h = go(c2); self.assertEqual((h.replayed, c2.effects(), c2.read()["status"]), (False, (1, 1), "VERIFIED"))
    def test_3_a_correct_restoration_before_a_new_retry_is_permitted_once_freshly_checked(self):
        g, c = prepared(); act_revoke(g, c, None); self.assertTrue("REVOKED" in (code(go, c) or "")); self.assertEqual(c.effects(), (0, 0)); g.w.auth.mutate_program(A.B79.RA, revoked=False)
        h = go(c); self.assertEqual((h.replayed, c.effects(), c.read()["status"]), (False, (1, 1), "VERIFIED"))
    def test_4_a_real_second_thread_revoking_inside_the_fence_waits_the_commit_is_made_under_the_checked_epoch_and_later_history_stays_historical(self):
        g, c = prepared(); th = []
        def start():
            t = threading.Thread(target=lambda: act_revoke(g, c, None)); t.start(); th.append(t)      # blocks on the coordinator until the fence is released
        M.HOOKS["before_adopt"] = start
        try: h = go(c)
        finally: M.HOOKS.clear()
        th[0].join(); self.assertEqual((h.replayed, c.effects(), c.read()["status"]), (False, (1, 1), "VERIFIED")); b = snap(g); z = go(c); self.assertEqual((z.replayed, z.writes, changed(b, snap(g))), (True, 0, {}))
        self.assertEqual(z.basis, "HISTORICAL_RECORD_NOT_CURRENT_USE")
    def test_5_a_cold_handle_after_the_revocation_holds_and_the_committed_history_with_a_later_revocation_replays_with_zero_writes(self):
        f, c = world(True); crash_at(c, "after_commit"); act_revoke(f, c, None); g, c2 = cold(f); b = snap(g); z = go(c2); self.assertEqual((z.replayed, z.writes, changed(b, snap(g))), (True, 0, {}))
        f2, c3 = world(True); crash_at(c3, "after_consume"); act_revoke(f2, c3, None); g2, c4 = cold(f2); self.assertTrue("REVOKED" in (code(go, c4) or "")); self.assertEqual(c4.effects(), (0, 0))
class HistoricalEligibility(unittest.TestCase):
    def _case(self, act):
        f, c = fresh(); act(f); log = AU.DurableAuthority.read_log(f.authority_store); g, c2 = mutate_commit(f, lambda b: dict(b, authority=[len(log), log[-1][1]])); return g, c2
    def test_6_a_commit_authority_at_a_genuinely_disallowed_epoch_is_inconsistent_with_no_verified_effect_and_no_repair_write(self):
        acts = {"program_revoked": lambda f: act_revoke(f, None, None), "ceiling_not_current": lambda f: f.w.auth.mutate_ceiling(A.B79.RC, current=False), "rights_denied": lambda f: f.w.auth.set_rights("DENIED", "r94-denied")}
        for name, act in acts.items():
            g, c = self._case(act); r = c.read(); self.assertEqual(r["status"], "INCONSISTENT", name); self.assertTrue(any("commit.commit_authority_epoch_not_eligible" in p for p in r["problems"]), (name, r["problems"])); self.assertEqual(c.effects(), (0, 0), name)
            b = snap(g); out = code(go, c); self.assertTrue(out and out.startswith("SIM_ML_COMPOSITION_COMMIT_INVALID_HELD"), (name, out)); self.assertEqual(changed(b, snap(g)), {}, name)
    def test_7_a_wrong_digest_is_held_and_the_unmodified_epoch_one_replay_still_works_in_all_three_worlds(self):
        for act in (lambda f: act_revoke(f, None, None), lambda f: f.w.auth.mutate_ceiling(A.B79.RC, current=False), lambda f: f.w.auth.set_rights("DENIED", "r94-denied")):
            f, c = fresh(); act(f); g, c2 = mutate_commit(f, lambda b: dict(b, authority=[2, "0" * 64])); self.assertEqual(c2.read()["status"], "INCONSISTENT"); self.assertEqual(c2.effects(), (0, 0))
            f, c = fresh(); act(f); g, c2 = cold(f); z = go(c2); self.assertEqual((z.replayed, z.writes, c2.effects()), (True, 0, (1, 1)))
    def test_8_a_prepared_decision_epoch_that_was_not_eligible_is_inconsistent_and_never_completed(self):
        f, c = world(True); crash_at(c, "after_consume"); act_revoke(f, c, None); log = AU.DurableAuthority.read_log(f.authority_store)
        g, c2 = mutate_commit(f, lambda b: dict(b, decision=dict(b["decision"], authority=[len(log), log[-1][1]])), part="prepared"); r = c2.read()
        self.assertEqual(r["status"], "INCONSISTENT"); self.assertTrue(any("decision.authority_epoch_not_eligible" in p for p in r["problems"]), r["problems"]); b = snap(g); self.assertTrue(code(go, c2)); self.assertEqual(changed(b, snap(g)), {})
class Removals(unittest.TestCase):
    def test_9_each_guard_is_a_protection_removing_it_restores_the_unsafe_pass(self):
        orig = M.SimFwMlConsume._same_epoch; M.SimFwMlConsume._same_epoch = staticmethod(lambda a, b: None)
        try:
            g, c = prepared(); self.assertIsNone(hooked(c, "after_gate", lambda: act_revoke_restore(g, c, None))); self.assertEqual(c.effects(), (1, 1))      # the ABA passes when the epoch comparison is removed
        finally: M.SimFwMlConsume._same_epoch = staticmethod(orig)
        og = M.SimFwMlConsume._joint_now; M.SimFwMlConsume._joint_now = lambda self, name: self.f.w.auth.evidence()
        try:
            g, c = prepared(); self.assertTrue(hooked(c, "after_gate", lambda: act_revoke(g, c, None)))      # OVERLAP (disclosed): the epoch comparison alone still holds a revocation (it changes the epoch)
            M.SimFwMlConsume._same_epoch = staticmethod(lambda a, b: None); g, c = prepared(); self.assertIsNone(hooked(c, "after_gate", lambda: act_revoke(g, c, None))); self.assertTrue(any(k.endswith("/commit") for k in g.issuer_store._d)); self.assertEqual(c.read()["status"], "INCONSISTENT")      # both removed: the reproduced defect, a commit WRITTEN under a revoked epoch (the read-side eligibility now names it instead of reading VERIFIED)
        finally: M.SimFwMlConsume._joint_now = og; M.SimFwMlConsume._same_epoch = staticmethod(orig)
        oe = M.SimFwMlConsume._eligible; M.SimFwMlConsume._eligible = lambda self, a, P, name: None
        try:
            g, c = HistoricalEligibility()._case(lambda f: act_revoke(f, None, None)); self.assertEqual((c.read()["status"], c.effects()), ("VERIFIED", (1, 1)))      # the reproduced defect: a revoked epoch reads VERIFIED
        finally: M.SimFwMlConsume._eligible = oe
        g, c = prepared(); self.assertTrue(hooked(c, "after_gate", lambda: act_revoke(g, c, None))); self.assertEqual(c.effects(), (0, 0))      # restored: held again
if __name__ == "__main__": unittest.main()
