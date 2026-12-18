"""R92 C (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False). Manager-reproduced on R91 and repaired here: (1) the commit marker's authority was only shape-checked ([-1,''], [999,'0'*64], [old,'f'*64] all read VERIFIED and replayed): it now needs EXACT membership in the durable authority log and may not predate the prepared decision's epoch; (2) prepared.decision.forecast_time=60.0 (a float) with a recomputed commit hash read VERIFIED (60.0 == 60 in Python): decision fields are compared TYPED; (3) a missing desk read INCONSISTENT while `effects()` still reported (1,1): counts are now reported only from a VERIFIED history; (4) a completed request's exact replay after the program was revoked threw SIM_EFFECT_PROGRAM_REVOKED_HELD although the cold read was VERIFIED: the CHOSEN SEMANTICS are -- pure history (`read`) never needs current authority and reports its evidence level; an exact replay of a COMMITTED request (zero writes, `replayed=True`) is HISTORICAL and needs none; every FRESH effect (a new request, or completing a prepared-but-uncommitted record) still needs current authority (no relaxation). The two request labels `row_id` and `readback_digest` stay SELF-CONSISTENT ONLY in a pure read (labelled in `read()['evidence']`): the identity derives from the actual row and the exact retry refuses a different label. NOT proved: a production authority issuer, durability beyond this process model, multi-store atomicity."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_composition as M, sim_assembly as A
from .r91_world import world, cold, snap, changed, go, code, RB, PAIR
from .test_r91_effects import mutate_commit
from .test_r91_adoption import act_revoke, act_revoke_restore
def crash_after_prepared(c):
    def boom(): raise OSError("process exit after the prepared record")
    M.HOOKS["after_consume"] = boom
    try: go(c)
    except OSError: pass
    finally: M.HOOKS.clear()
def fresh(learned=True):
    f, c = world(learned); go(c); return f, c
class Commit(unittest.TestCase):
    def test_1_a_commit_authority_that_is_not_in_the_durable_log_is_inconsistent_unusable_and_not_replayed(self):
        for label, auth in (("negative", [-1, ""]), ("far_epoch", [999, "0" * 64]), ("old_epoch_wrong_digest", [1, "f" * 64]), ("bool_epoch", [True, "0" * 64])):
            f, c = fresh(); g, c2 = mutate_commit(f, lambda b, a=auth: dict(b, authority=a)); r = c2.read()
            self.assertEqual(r["status"], "INCONSISTENT", label); self.assertTrue(any("authority" in p for p in r["problems"]), (label, r["problems"])); self.assertEqual(c2.effects(), (0, 0), label)
            b = snap(g); self.assertTrue((code(go, c2) or "").startswith("SIM_ML_COMPOSITION_COMMIT_INVALID_HELD"), label); self.assertEqual(changed(b, snap(g)), {}, label)      # held, nothing written
        f, c = fresh(); g, c2 = cold(f); self.assertEqual((c2.read()["status"], c2.effects()), ("VERIFIED", (1, 1)))      # the untouched control
    def test_2_a_commit_older_than_its_prepared_decision_is_inconsistent_and_a_later_epoch_after_a_prepared_retry_is_legitimate(self):
        f, c = world(True); crash_after_prepared(c)
        self.assertEqual(c.read()["status"], "INCOMPLETE"); act_revoke_restore(f, c, None)      # authority moved between the prepared record and the commit (+2 epochs)
        g, c2 = cold(f); z = go(c2); self.assertEqual((c2.read()["status"], c2.effects()), ("VERIFIED", (1, 1)))      # the retry completes it ONCE under the NEWER epoch
        com = [k for k in g.issuer_store._d if k.endswith("/commit")][0]; body = json.loads(g.issuer_store._d[com][0]); pre = json.loads(g.issuer_store._d[com.replace("/commit", "/prepared")][0])
        self.assertGreater(body["authority"][0], pre["decision"]["authority"][0])
        lg = AU_log(g); self.assertGreaterEqual(len(lg), 3); st = g.issuer_store; pk = [k for k in st._d if k.endswith("/prepared")][0]; ck = pk.replace("/prepared", "/commit")
        pre2 = json.loads(st._d[pk][0]); pre2["decision"]["authority"] = lg[-1]; st._d[pk] = (M._dump(pre2), st._d[pk][1]); com = json.loads(st._d[ck][0]); com["authority"] = lg[0]; com["prepared_sha"] = M._d(M._canon(pre2)); st._d[ck] = (M._dump(com), st._d[ck][1])
        r = c2.read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("commit.authority_older_than_the_prepared_decision", r["problems"])      # both are REAL log members (and the hash is recomputed): only the ORDER is wrong
def AU_log(g):
    from stage_a.candidate_s3a import sim_authority as AU
    return [[e[0]["epoch"], e[1]] for e in AU.DurableAuthority.read_log(g.authority_store)]
class Typed(unittest.TestCase):
    def test_3_a_float_decision_time_with_a_recomputed_commit_hash_is_not_verified(self):
        f, c = fresh(); g, c2 = cold(f); st = g.issuer_store; pk = [k for k in st._d if k.endswith("/prepared")][0]; ck = pk.replace("/prepared", "/commit"); pre = json.loads(st._d[pk][0])
        pre["decision"]["forecast_time"] = float(pre["decision"]["forecast_time"]); st._d[pk] = (M._dump(pre), st._d[pk][1]); com = json.loads(st._d[ck][0]); com["prepared_sha"] = M._d(M._canon(pre)); st._d[ck] = (M._dump(com), st._d[ck][1])
        r = c2.read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("prepared.decision.forecast_time", r["problems"]); self.assertEqual(c2.effects(), (0, 0))      # R91: VERIFIED and replayed (a 61 was held, 60.0 was not)
        b = snap(g); self.assertTrue(code(go, c2)); self.assertEqual(changed(b, snap(g)), {})
class Evidence(unittest.TestCase):
    def test_4_row_label_and_readback_digest_are_self_consistent_only_and_the_retry_refuses_them(self):
        for field, val in (("row_id", "foreign"), ("readback_digest", "0" * 64)):
            f, c = fresh(); g, c2 = cold(f); st = g.issuer_store; pk = [k for k in st._d if k.endswith("/prepared")][0]; ck = pk.replace("/prepared", "/commit"); pre = json.loads(st._d[pk][0]); pre["request"][field] = val
            st._d[pk] = (M._dump(pre), st._d[pk][1]); com = json.loads(st._d[ck][0]); com["prepared_sha"] = M._d(M._canon(pre)); st._d[ck] = (M._dump(com), st._d[ck][1]); r = c2.read()
            self.assertEqual(r["status"], "VERIFIED", field); self.assertIn("request.row_id (a caller label; the identity derives from the actual row)", r["evidence"]["SELF_CONSISTENT_ONLY"]); self.assertTrue(any("readback_digest" in x for x in r["evidence"]["SELF_CONSISTENT_ONLY"]))      # LABELLED, not claimed as independent
            b = snap(g); self.assertTrue(code(go, c2), field); self.assertEqual(changed(b, snap(g)), {}, field)      # the original retry is refused and writes nothing
    def test_5_a_missing_desk_is_inconsistent_and_effects_is_not_reported_as_usable(self):
        f, c = fresh(); g, c2 = cold(f); st = g.issuer_store; del st._d[M.PFX + "desk"]; r = c2.read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertEqual(c2.effects(), (0, 0)); self.assertEqual(r["effects"], (1, 1))      # the raw read() field is a CLAIM from the record; effects() is the safe accessor
class Replay(unittest.TestCase):
    def test_6_pure_history_and_exact_replay_survive_a_later_revocation_but_every_fresh_effect_does_not(self):
        f, c = fresh(); g, c2 = cold(f); act_revoke(g, c2, None); b = snap(g)
        self.assertEqual((c2.read()["status"], c2.effects()), ("VERIFIED", (1, 1)))      # pure history: no current authority needed
        z = go(c2); self.assertEqual((z.replayed, z.writes, changed(b, snap(g))), (True, 0, {}))      # an exact replay of a COMPLETED request: historical, labelled, zero writes (R90 test_4 expectation; R91 threw SIM_EFFECT_PROGRAM_REVOKED_HELD)
        f2, c3 = world(True); act_revoke(f2, c3, None); b2 = snap(f2); out = code(go, c3); self.assertTrue(out and "REVOKED" in out, out); self.assertEqual((c3.effects(), changed(b2, snap(f2))), ((0, 0), {}))      # a FRESH effect still needs current authority
        f3, c4 = world(True); crash_after_prepared(c4)
        self.assertEqual(c4.read()["status"], "INCOMPLETE"); act_revoke(f3, c4, None); g3, c5 = cold(f3); b3 = snap(g3); out = code(go, c5); self.assertTrue(out and "REVOKED" in out, out); self.assertEqual(changed(b3, snap(g3)), {})      # completing a PREPARED record is a fresh effect: held under revocation
    def test_7_removing_the_historical_replay_rule_restores_the_r91_throw_so_the_test_can_fail(self):
        f, c = fresh(); g, c2 = cold(f); act_revoke(g, c2, None); orig = c2._decision; c2._decision = lambda issued, accepted, *, authority=True: orig(issued, accepted, authority=True)
        out = code(go, c2); self.assertTrue(out and "REVOKED" in out, out)
if __name__ == "__main__": unittest.main()
