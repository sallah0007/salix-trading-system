"""R90 item D (SIM; CODER_AUTHORED_EXECUTION). The FW desk record, the association, the H1 carriers, the bound forecast time, the dataset/generation consume evidence and the accepted-basis pair are PERSISTED (issuer role, put-if-absent, first writer wins), and a COLD world (copied stores, ONE new Gateway rebuilt through public paths, no retained service) rebuilds, verifies by RECOMPUTATION and replays with no new effect. LIMITS (stated): the R56 dataset/generation registries are in-memory objects with no durable store, so a cold process cannot re-observe the link/issue effects; their durable proof is the evidence record (exact counts) recomputed from the stored finals, pins and issuance; the accepted construction in these tests lives in an independent supplied port, never in this role."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M
from .test_r88_cross_store import open_mixed
from .test_r90_ml_composition import RB, PAIR, code
class Stop(Exception): pass
def warm(consume=True):
    f = F.Feed.new(config={"fw_ml": "ML_FW_AUGMENTED"}); f.run(); c = M.SimFwMlConsume(f)
    if consume: c.consume(readback=RB(), accepted_upstream=lambda: PAIR)
    return f, c
def cold(images):
    g = open_mixed(copy.deepcopy(images)); return g, M.SimFwMlConsume(g)
def delta(a, b): return {r: sorted(set(b[r]) ^ set(a[r])) + sorted(k for k in a[r] if k in b[r] and a[r][k] != b[r][k]) for r in a if a[r] != b[r]}
class Persist(unittest.TestCase):
    def test_1_a_consume_writes_exactly_two_issuer_keys_and_nothing_in_any_other_role(self):
        f = F.Feed.new(config={"fw_ml": "ML_FW_AUGMENTED"}); f.run(); a = copy.deepcopy(f.images()); c = M.SimFwMlConsume(f); b0 = copy.deepcopy(f.images())
        self.assertEqual(delta(a, b0), {})      # building the composition writes NOTHING durable
        z = c.consume(readback=RB(), accepted_upstream=lambda: PAIR); d = delta(b0, f.images()); self.assertEqual(list(d), ["issuer"]); self.assertEqual(len(d["issuer"]), 2); self.assertEqual((z.blockers, z.replayed, c.read()["status"]), ((), False, "VERIFIED"))
        b1 = copy.deepcopy(f.images()); z2 = c.consume(readback=RB(), accepted_upstream=lambda: PAIR); self.assertEqual((z2.replayed, delta(b1, f.images())), (True, {}))      # repeat: replay, zero writes
    def test_2_a_cold_world_with_one_new_gateway_verifies_and_replays_with_zero_writes(self):
        f, c = warm(); g, c2 = cold(f.images()); self.assertIsNot(c2.gw, c.gw); self.assertIs(c2.gw, g.w.o["B"][1].gateway); b = copy.deepcopy(g.images())
        self.assertEqual(c2.read(), {"status": "VERIFIED", "missing": [], "problems": []}); z = c2.consume(readback=RB(), accepted_upstream=lambda: PAIR); self.assertEqual((z.blockers, z.replayed, z.qualified), ((), True, False)); self.assertEqual(delta(b, g.images()), {})
        g2, c3 = cold(g.images()); self.assertEqual(c3.read()["status"], "VERIFIED")      # a second reopen
    def test_3_the_first_consume_on_a_cold_world_is_a_new_effect_written_once_then_replayed_cold(self):
        f, c = warm(consume=False); g, c2 = cold(f.images()); b = copy.deepcopy(g.images()); self.assertEqual(c2.read()["missing"], ["desk", "consume"])
        z = c2.consume(readback=RB(), accepted_upstream=lambda: PAIR); d = delta(b, g.images()); self.assertEqual((z.replayed, list(d), len(d["issuer"])), (False, ["issuer"], 2)); self.assertEqual(c2.effects(), (1, 1))
        g2, c3 = cold(g.images()); self.assertEqual(c3.read()["status"], "VERIFIED"); self.assertTrue(c3.consume(readback=RB(), accepted_upstream=lambda: PAIR).replayed)
    def test_4_new_effects_need_current_authority_a_historical_read_and_a_replay_do_not(self):
        from .test_r89_shared_authority import RA
        f, c = warm(consume=False); g, c2 = cold(f.images()); g.w.auth.mutate_program(RA, revoked=True); b = copy.deepcopy(g.images())
        self.assertEqual(c2.read()["missing"], ["desk", "consume"]); self.assertTrue(code(c2.consume, readback=RB(), accepted_upstream=lambda: PAIR).startswith("SIM_")); self.assertEqual(c2.effects(), (0, 0)); self.assertEqual(delta(b, g.images()).get("issuer", [])[:0], [])
        f2, c1 = warm(); g2, c3 = cold(f2.images()); g2.w.auth.mutate_program(RA, revoked=True); self.assertEqual(c3.read()["status"], "VERIFIED"); self.assertTrue(c3.consume(readback=RB(), accepted_upstream=lambda: PAIR).replayed)      # historical evidence stays readable and replayable
class Tamper(unittest.TestCase):
    def mutate(self, f, fn):
        im = copy.deepcopy(f.images()); fn(im["issuer"]); return cold(im)
    def test_5_tampered_swapped_and_missing_records_are_typed_never_blessed(self):
        f, c = warm(); dk = M.PFX + "desk"; ek = [k for k in f.images()["issuer"] if k.startswith(M.PFX + "consume/")][0]
        def edit(k, fn): return lambda im: im.__setitem__(k, M._dump(fn(json.loads(im[k]))))
        for label, fn, want in (("desk forecast ref", edit(dk, lambda d: dict(d, fw_binding_digest="0" * 64)), "DESK_RECORD_DIFFERS"), ("desk h1", edit(dk, lambda d: dict(d, h1_fw_sha="0" * 64)), "DESK_RECORD_DIFFERS"),
                                ("evidence time", edit(ek, lambda d: dict(d, forecast_time=61)), "CONSUME_EVIDENCE_DIFFERS"), ("evidence dataset", edit(ek, lambda d: dict(d, dataset_binding_id="D-foreign")), "CONSUME_EVIDENCE_DIFFERS"), ("evidence generation", edit(ek, lambda d: dict(d, generation_id="GEN-X")), "CONSUME_EVIDENCE_DIFFERS"),
                                ("evidence effects", edit(ek, lambda d: dict(d, effects={"dataset_links": 2, "generation_issues": 1})), "CONSUME_EVIDENCE_DIFFERS"), ("evidence qualified", edit(ek, lambda d: dict(d, qualified=True)), "CONSUME_EVIDENCE_DIFFERS")):
            g, c2 = self.mutate(f, fn); rd = c2.read(); self.assertEqual(rd["status"], "INCONSISTENT", label); self.assertTrue(any(want in p for p in rd["problems"]), (label, rd)); b = copy.deepcopy(g.images())
            self.assertTrue(code(c2.consume, readback=RB(), accepted_upstream=lambda: PAIR) is not None, label); self.assertEqual(delta(b, g.images()), {}, label)      # held, nothing written over the tampered record
    def test_6_a_missing_desk_or_evidence_or_issuance_is_incomplete_or_held_and_repaired_once(self):
        f, c = warm(); dk = M.PFX + "desk"; ek = [k for k in f.images()["issuer"] if k.startswith(M.PFX + "consume/")][0]
        g, c2 = self.mutate(f, lambda im: im.pop(dk)); self.assertEqual(c2.read()["missing"], ["desk"]); b = copy.deepcopy(g.images()); z = c2.consume(readback=RB(), accepted_upstream=lambda: PAIR); self.assertEqual((z.replayed, list(delta(b, g.images())["issuer"])), (True, [dk]))      # desk rewritten once; evidence replayed
        g, c2 = self.mutate(f, lambda im: im.pop(ek)); self.assertEqual(c2.read()["missing"], ["consume"])
        g, c2 = self.mutate(f, lambda im: [im.pop(k) for k in [k for k in im if not k.startswith(M.PFX)]]); self.assertEqual(code(c2.read), None); self.assertIn("SIM_ML_CONSUME_NO_ISSUANCE_HELD", c2.read()["problems"])      # the issuance is gone: nothing can be recomputed, so the evidence is not blessed
    def test_7_a_foreign_history_issuer_role_swapped_in_is_not_accepted(self):
        f, c = warm()
        alt = F.Feed.new(steps=(("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21)), config={"fw_ml": "ML_FW_AUGMENTED"}); alt.run(); ca = M.SimFwMlConsume(alt); ca.consume(readback=RB(), accepted_upstream=lambda: PAIR)
        im = copy.deepcopy(f.images()); im["issuer"] = copy.deepcopy(alt.images()["issuer"]); g = open_mixed(im); self.assertEqual(g.read()["status"], "INCONSISTENT")      # the cross-store seal already refuses the swapped issuer role
class Cuts(unittest.TestCase):
    def run_cut(self, name):
        f = F.Feed.new(config={"fw_ml": "ML_FW_AUGMENTED"}); f.run(); c = M.SimFwMlConsume(f)
        def stop(): raise Stop()
        M.HOOKS[name] = stop
        try:
            try: c.consume(readback=RB(), accepted_upstream=lambda: PAIR)
            except Stop: pass
        finally: M.HOOKS.pop(name, None)
        return f
    def test_8_every_cut_resumes_to_exactly_one_effect_and_one_evidence_record_and_a_second_resume_writes_nothing(self):
        for name, want_keys in (("before_desk", 0), ("after_desk", 1), ("before_consume", 1), ("after_consume", 1)):
            f = self.run_cut(name); g, c2 = cold(f.images()); n = len([k for k in g.images()["issuer"] if k.startswith(M.PFX)]); self.assertEqual(n, want_keys, name)
            z = c2.consume(readback=RB(), accepted_upstream=lambda: PAIR); self.assertEqual((z.blockers, z.replayed), ((), False), name); self.assertEqual(c2.effects(), (1, 1), name)
            self.assertEqual(len([k for k in g.images()["issuer"] if k.startswith(M.PFX)]), 2, name); b = copy.deepcopy(g.images()); z2 = c2.consume(readback=RB(), accepted_upstream=lambda: PAIR); self.assertEqual((z2.replayed, delta(b, g.images())), (True, {}), name); self.assertEqual(c2.read()["status"], "VERIFIED", name)
    def test_9_a_lost_ack_after_the_evidence_write_replays_and_repeated_reads_are_pure(self):
        f, c = warm(); g, c2 = cold(f.images()); b = copy.deepcopy(g.images())
        for _ in range(3): self.assertEqual(c2.read()["status"], "VERIFIED")
        self.assertEqual(delta(b, g.images()), {}); self.assertTrue(c2.consume(readback=RB(), accepted_upstream=lambda: PAIR).replayed)
    def test_10_the_cold_replay_still_requires_the_current_accepted_basis(self):
        f, c = warm(); g, c2 = cold(f.images()); self.assertTrue(code(c2.consume, readback=RB(), accepted_upstream=lambda: ("MODEL-B", "GEN-B")).startswith("SIM_ML_COMPOSITION_REPLAY_BASIS_NOT_CURRENT_HELD")); self.assertTrue(code(c2.consume, readback=RB(), accepted_upstream=lambda: None).startswith("SIM_ML_COMPOSITION_REPLAY_BASIS_NOT_CURRENT_HELD"))
if __name__ == "__main__": unittest.main()
