"""R92 G (SIM; CODER_AUTHORED_EXECUTION). OLD-ASSERTION -> NEW-TEST MAP for ALL TEN cases of the R90 `test_r90_persistence.py` (deleted in R91 because 8 of its 10 cases asserted the old TWO-KEY issuer layout `consume/<id>` + `desk`; the R91 layout is `desk` + `effect/<id>/prepared` + `effect/<id>/commit`, three keys). Recover with `git show 4cba8256:tests/trk_stage_a/test_r90_persistence.py`. Every R90 invariant is recovered below against the CURRENT layout; each intentional change is stated at its test.
 1 test_1 exact role deltas (two issuer keys, nothing in any other role)      -> Roles.test_1   [CHANGED: three issuer keys desk+prepared+commit; the invariant 'only the issuer role, only these keys' is kept]
 2 test_2 cold world, ONE new Gateway, VERIFIED + replay with zero writes       -> Cold.test_2    [kept; the old read() dict equality becomes status/missing/problems]
 3 test_3 cold FIRST consume = a new effect written once, then replayed cold     -> Cold.test_3    [CHANGED: three writes]
 4 test_4 new effects need current authority; history and replay do not          -> Authority.test_4 (+ test_r92_authority.test_6) [kept; R91's throw on the completed replay is the repaired defect]
 5 test_5 tampered / swapped / missing records typed, never blessed              -> Tamper.test_5  [CHANGED: fields live in prepared.decision/effects/request and the commit]
 6 test_6 missing desk / evidence / issuance: INCOMPLETE or held, repaired once  -> Prefix.test_6  [CHANGED: prefix (desk, prepared) is INCOMPLETE and completed once; loss AFTER the commit is held, never completed by guessing]
 7 test_7 a foreign-history issuer role swapped in is not accepted               -> Tamper.test_7  [kept]
 8 test_8 every cut resumes to exactly one effect, a second resume writes nothing -> Cuts.test_8    [CHANGED: four cut names; each cut is repeated TWICE and under live and cold handles]
 9 test_9 ack loss + repeated reads are pure (INDEPENDENT of the key layout)      -> Cuts.test_9    [kept; the ack is lost on EACH of the three durable writes]
10 test_10 the cold replay still needs the current accepted basis (INDEPENDENT of the key layout) -> Basis.test_10 [kept; plus a contradictory accepted basis]
"""
import copy, json, unittest
from stage_a.errors import UnknownCommit
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M
from .r91_world import world, feed, cold, snap, changed, go, code, RB, PAIR
class Stop(Exception): pass
def issuer(f): return sorted(k for k in f.images()["issuer"] if k.startswith(M.PFX))
def warm(consume=True, learned=False):
    f, c = world(learned)
    if consume: go(c)
    return f, c
class Roles(unittest.TestCase):
    def test_1_exact_role_deltas_only_the_issuer_role_and_exactly_the_three_keys(self):
        f = feed(False); a = snap(f); c = M.SimFwMlConsume(f); b0 = snap(f); self.assertEqual(changed(a, b0), {})      # building the composition writes NOTHING durable
        c.issue(); b1 = snap(f); go(c); d = changed(b1, snap(f)); self.assertEqual(list(d), ["issuer"]); self.assertEqual(len(d["issuer"]), 3); self.assertTrue(all(k.startswith(M.PFX) for k in d["issuer"]))
        self.assertEqual(sorted(k.split("/")[-1] for k in d["issuer"]), ["commit", "desk", "prepared"]); b2 = snap(f); z = go(c); self.assertEqual((z.replayed, changed(b2, snap(f))), (True, {}))
class Cold(unittest.TestCase):
    def test_2_a_cold_world_with_one_new_gateway_verifies_and_replays_with_zero_writes(self):
        f, c = warm(); g, c2 = cold(f); self.assertIsNot(c2.gw, c.gw); self.assertIs(c2.gw, g.w.o["B"][1].gateway); b = snap(g)      # ONE new Gateway, the Feed's own
        r = c2.read(); self.assertEqual((r["status"], r["missing"], r["problems"]), ("VERIFIED", [], [])); z = go(c2); self.assertEqual((z.blockers, z.replayed, z.qualified, changed(b, snap(g))), ((), True, False, {}))
        g2, c3 = cold(g); self.assertEqual(c3.read()["status"], "VERIFIED")      # a second reopen
    def test_3_the_first_consume_on_a_cold_world_is_a_new_effect_written_once_then_replayed_cold(self):
        f, c = warm(consume=False); c.issue(); g, c2 = cold(f); b = snap(g); self.assertEqual(c2.read()["missing"], ["desk", "effect"]); z = go(c2); d = changed(b, snap(g))
        self.assertEqual((z.replayed, list(d), len(d["issuer"])), (False, ["issuer"], 3)); self.assertEqual(c2.effects(), (1, 1)); g2, c3 = cold(g); self.assertEqual(c3.read()["status"], "VERIFIED"); self.assertTrue(go(c3).replayed)
class Authority(unittest.TestCase):
    def test_4_fresh_use_needs_current_authority_a_revoked_history_is_still_readable_and_replayable(self):
        from .test_r91_adoption import act_revoke
        f, c = warm(consume=False); c.issue(); g, c2 = cold(f); act_revoke(g, c2, None); b = snap(g); out = code(go, c2); self.assertTrue(out and out.startswith("SIM_"), out); self.assertEqual((c2.effects(), changed(b, snap(g))), ((0, 0), {}))
        f2, c1 = warm(); g2, c3 = cold(f2); act_revoke(g2, c3, None); self.assertEqual(c3.read()["status"], "VERIFIED"); z = go(c3); self.assertEqual((z.replayed, z.writes), (True, 0))      # fresh vs revoked history
class Tamper(unittest.TestCase):
    def mutate(self, f, key_part, fn, recompute=True):
        g, c = cold(f); st = g.issuer_store; pk = [k for k in st._d if k.endswith("/prepared")][0]; ck = pk.replace("/prepared", "/commit"); dk = M.PFX + "desk"
        tgt = {"desk": dk, "prepared": pk, "commit": ck}[key_part]; body = json.loads(st._d[tgt][0]); st._d[tgt] = (M._dump(fn(body)), st._d[tgt][1])
        if recompute and key_part == "prepared": com = json.loads(st._d[ck][0]); com["prepared_sha"] = M._d(M._canon(json.loads(st._d[pk][0]))); st._d[ck] = (M._dump(com), st._d[ck][1])      # the commit hash is made CONSISTENT: only an independent recomputation can refuse
        return g, c
    def test_5_tampered_records_are_typed_never_blessed_and_never_overwritten(self):
        f, c = warm()
        cases = (("desk forecast ref", "desk", lambda d: dict(d, fw_binding_digest="0" * 64)), ("desk h1", "desk", lambda d: dict(d, h1_fw_sha="0" * 64)),
                 ("decision time", "prepared", lambda d: dict(d, decision=dict(d["decision"], forecast_time=61))), ("decision float time", "prepared", lambda d: dict(d, decision=dict(d["decision"], forecast_time=float(d["decision"]["forecast_time"])))),
                 ("decision dataset", "prepared", lambda d: dict(d, decision=dict(d["decision"], dataset="D-foreign"))), ("decision generation", "prepared", lambda d: dict(d, decision=dict(d["decision"], generation_id="GEN-X"))),
                 ("effects", "prepared", lambda d: dict(d, effects=dict(d["effects"], links=d["effects"]["links"] * 2))), ("qualified", "prepared", lambda d: dict(d, qualified=True)),
                 ("commit sha", "commit", lambda d: dict(d, prepared_sha="0" * 64)), ("commit key", "commit", lambda d: dict(d, key="x" * 64)))
        for label, part, fn in cases:
            g, c2 = self.mutate(f, part, fn); rd = c2.read(); self.assertEqual(rd["status"], "INCONSISTENT", label); self.assertTrue(rd["problems"], label); self.assertEqual(c2.effects(), (0, 0), label); b = snap(g)
            self.assertTrue(code(go, c2), label); self.assertEqual(changed(b, snap(g)), {}, label)      # held, nothing written over the tampered record
    def test_7_a_foreign_history_issuer_role_swapped_in_is_not_accepted(self):
        f, c = warm(); alt = F.Feed.new(steps=(("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21)), config={"fw_ml": "ML_FW_AUGMENTED"}); alt.run(); ca = M.SimFwMlConsume(alt); ca.issue(); go(ca)
        im = copy.deepcopy(f.images()); im["issuer"] = copy.deepcopy(alt.images()["issuer"]); e = code(lambda: F.Feed.compose(im, f.anchors)); h = None
        if e is None: g = F.Feed.compose(copy.deepcopy(im), f.anchors); h = code(go, M.SimFwMlConsume(g)); self.assertNotEqual(M.SimFwMlConsume(g).read()["status"], "VERIFIED")
        self.assertTrue(e or h, (e, h))      # the cross-store seal or the composition refuses the swapped issuer role
class Prefix(unittest.TestCase):
    def drop(self, f, part):
        g, c = cold(f); st = g.issuer_store; k = [k for k in st._d if k.endswith(part)][0]; del st._d[k]; return g, c
    def test_6_prefix_is_incomplete_and_completed_once_but_loss_after_the_commit_is_held(self):
        f, c = warm(); g, c2 = self.drop(f, "/commit"); self.assertEqual((c2.read()["status"], c2.read()["missing"]), ("INCOMPLETE", ["commit"])); b = snap(g); z = go(c2); d = changed(b, snap(g)); self.assertEqual((z.replayed, [k.split("/")[-1] for k in d["issuer"]]), (False, ["commit"])); self.assertEqual(c2.effects(), (1, 1))      # prefix: ONLY the commit is written, once
        g, c2 = self.drop(f, "/prepared"); self.assertEqual(c2.read()["status"], "INCONSISTENT"); self.assertIn("prepared_lost_after_commit", c2.read()["problems"]); b = snap(g); self.assertEqual(code(go, c2), "SIM_ML_COMPOSITION_PREPARED_LOST_AFTER_COMMIT_HELD"); self.assertEqual(changed(b, snap(g)), {})
        g, c2 = self.drop(f, "/desk"); self.assertEqual(c2.read()["status"], "INCONSISTENT"); self.assertIn("desk_lost_after_prepared", c2.read()["problems"]); b = snap(g); self.assertTrue(code(go, c2)); self.assertEqual(changed(b, snap(g)), {}); self.assertEqual(c2.effects(), (0, 0))
        g, c2 = cold(f); st = g.issuer_store
        for k in [k for k in list(st._d) if not k.startswith(M.PFX)]: del st._d[k]
        self.assertIn("SIM_ML_CONSUME_NO_ISSUANCE_HELD", c2.read()["problems"])      # the issuance is gone: nothing can be recomputed, so the evidence is not blessed
class Cuts(unittest.TestCase):
    def run_cut(self, name, learned=False):
        f, c = world(learned); c.issue()
        def stop(): raise Stop()
        M.HOOKS[name] = stop
        try: go(c)
        except Stop: pass
        finally: M.HOOKS.pop(name, None)
        return f, c
    def test_8_every_cut_resumes_to_exactly_one_effect_and_all_cuts_repeat_twice_live_and_cold(self):
        for name, want in (("before_consume", 0), ("before_adopt", 0), ("after_consume", 2), ("after_commit", 3)):
            for handle in ("cold", "live"):
                f, c = self.run_cut(name); g, c2 = cold(f) if handle == "cold" else (f, c); self.assertEqual(len(issuer(g)), want, (name, handle)); self.assertNotEqual(c2.read()["status"] if handle == "cold" else "x", "INCONSISTENT")
                z = go(c2); self.assertEqual((z.blockers, c2.effects(), len(issuer(g))), ((), (1, 1), 3), (name, handle)); b = snap(g)
                for _ in range(2): z2 = go(c2); self.assertEqual((z2.replayed, changed(b, snap(g))), (True, {}), (name, handle))      # the repeat writes nothing, twice
                self.assertEqual(c2.read()["status"], "VERIFIED", (name, handle))
    def test_9_a_lost_ack_on_each_durable_write_replays_and_repeated_reads_are_pure(self):
        for n in (1, 2, 3):
            f, c = world(False); c.issue(); st = f.issuer_store; orig = st.put_if_absent; cnt = {"n": 0}
            def lose(k, b, orig=orig, cnt=cnt, n=n):
                r = orig(k, b); cnt["n"] += 1
                if cnt["n"] == n: raise UnknownCommit("ack lost")
                return r
            st.put_if_absent = lose
            try: out = code(lambda: go(c))
            except UnknownCommit: out = "UNKNOWN"
            finally: st.put_if_absent = orig
            g, c2 = cold(f); b = snap(g)
            for _ in range(3): c2.read()
            self.assertEqual(changed(b, snap(g)), {}, n); z = go(c2); self.assertEqual((c2.read()["status"], c2.effects()), ("VERIFIED", (1, 1)), n)      # the exact retry finishes it exactly once whatever write lost its ack
class Basis(unittest.TestCase):
    def test_10_the_cold_replay_still_requires_the_current_accepted_basis_and_a_contradictory_basis_is_held(self):
        f, c = warm(); g, c2 = cold(f); b = snap(g)
        for label, acc in (("other pair", lambda: ("MODEL-B", "GEN-B")), ("none", lambda: None), ("raises", lambda: 1 / 0), ("bool pair", lambda: (True, False))):
            out = code(go, c2, accepted_upstream=acc); self.assertTrue(out and ("ACCEPTED_BASIS" in out or "REPLAY_BASIS" in out), (label, out))
        self.assertEqual(changed(b, snap(g)), {}); self.assertTrue(go(c2).replayed)      # the genuine basis still replays
if __name__ == "__main__": unittest.main()
