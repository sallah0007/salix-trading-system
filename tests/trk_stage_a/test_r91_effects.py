"""R91 items C and D (SIM; CODER_AUTHORED_EXECUTION). BASELINES on R90 (reproduced before repair): (C) Stop from after_consume then retry gave cumulative registry effects [1,1] then [2,2]; `effects()` reported only the last registry; changing only row_id to row-b produced a second pair. (D) after a successful consume a foreign-model readback, a raising readback, consumer_h1 ELIGIBILITY_AS_OF_T=999 and feature_view={} all REPLAYED as success; renaming the evidence key with '-z' read VERIFIED and a retry made a fresh pair; a body row_id change alone read VERIFIED; extra model_id='alien', effects True / 1.0 and qualified=0 were accepted; an array record raised AttributeError. REPAIR: real prepared effects (links + generation issue snapshots) are written ONCE, put-if-absent, under an identity derived from the ACTUAL row/dataset/generation/event/operation, then a commit marker; every record is validated with a closed field set, exact types and recomputed values; read() is pure and never a retry. GUARANTEES NOT GIVEN (named): the R56 dataset/generation registries are in-memory objects with no durable store, so a crash between the REAL consume and the prepared put loses the staged objects (nothing durable, nothing visible) and a retry re-stages; the platform has no transaction across the issuer role and the production registries; durable visibility is the commit record only."""
import copy, json, os, subprocess, sys, tempfile, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M
from .r91_world import world, feed, cold, snap, changed, go, code, RB, PAIR
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class Stop(Exception): pass
def fx(f): return sorted(k for k in f.issuer_store._d if k.startswith(M.PFX))
def effect_keys(f): return [k for k in fx(f) if "/effect/" in k]
def counted(c):
    saved = []; orig = c.registries
    def reg(issued): r = orig(issued); saved.append(r); return r
    c.registries = reg; return lambda: [sum(len(r[2]._links) for r in saved), sum(len(r[0]._issued) for r in saved)]
class Once(unittest.TestCase):
    def test_1_manager_probe_stop_after_the_prepared_effects_then_retry_is_cumulative_1_1_and_the_retry_writes_only_the_commit(self):
        f, c = world(); tot = counted(c)
        def stop(): raise Stop()
        M.HOOKS["after_consume"] = stop
        try: go(c)
        except Stop: pass
        finally: M.HOOKS.clear()
        self.assertEqual((tot(), c.read()["status"], c.read()["missing"], len(effect_keys(f))), ([1, 1], "INCOMPLETE", ["commit"], 1))      # the REAL prepared effects are durable; the commit is not
        z = go(c); self.assertEqual((tot(), z.replayed, z.writes, c.effects(), c.read()["status"]), ([1, 1], False, 1, (1, 1), "VERIFIED"))      # the retry completes with ONE commit write and no second real consume
        z2 = go(c); self.assertEqual((tot(), z2.replayed, z2.writes), ([1, 1], True, 0))
    def test_2_every_interruption_point_ends_in_exactly_one_effect_and_one_record_set_and_a_repeat_writes_nothing(self):
        for point, durable_before in (("before_consume", 0), ("before_adopt", 0), ("after_consume", 1), ("after_commit", 2)):
            f, c = world()
            def stop(): raise Stop()
            M.HOOKS[point] = stop
            try: go(c)
            except Stop: pass
            finally: M.HOOKS.clear()
            self.assertEqual(len(effect_keys(f)), durable_before, point); self.assertEqual(c.effects(), (1, 1) if point == "after_commit" else (0, 0), point)
            g, c2 = cold(f); z = go(c2); self.assertEqual(c2.effects(), (1, 1), point); self.assertEqual(len(effect_keys(g)), 2, point); b = snap(g); z2 = go(c2); self.assertEqual((z2.replayed, z2.writes, changed(b, snap(g))), (True, 0, {}), point); self.assertEqual(c2.read()["status"], "VERIFIED", point)
    def test_3_ack_loss_after_the_commit_replays_and_a_fresh_success_makes_exactly_three_new_records(self):
        f, c = world(); b = snap(f); z = go(c); d = changed(b, snap(f)); self.assertEqual((z.writes, list(d), len(d["issuer"])), (3, ["issuer"], 3)); self.assertEqual(sorted(k.split("/")[-1] for k in d["issuer"]), ["commit", "desk", "prepared"])
        b = snap(f); z2 = go(c); self.assertEqual((z2.replayed, z2.writes, changed(b, snap(f))), (True, 0, {}))
    def test_4_the_identity_comes_from_the_actual_row_not_the_label_row_b_is_a_conflict_and_a_different_actual_row_is_a_different_identity(self):
        f, c = world(); go(c); b = snap(f); self.assertEqual(code(go, c, row_id="row-b"), "SIM_ML_CONSUME_REQUEST_DIFFERS_FROM_THE_FROZEN_ONE_HELD:row_id"); self.assertEqual((c.effects(), changed(b, snap(f))), ((1, 1), {}))
        g = feed(True, steps=(("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21)), op="OP-2", ret="RET-2", approval_ids=["C-2", "P-2"]); c2 = M.SimFwMlConsume(g); go(c2)
        self.assertEqual((c.identity()[0] != c2.identity()[0], c.effects(), c2.effects()), (True, (1, 1), (1, 1)))
    def test_5_two_handles_racing_on_one_world_leave_exactly_one_committed_effect(self):
        f, c = world(); c2 = M.SimFwMlConsume(f); out = {}; bar = threading.Barrier(2)
        def run(n, cc):
            bar.wait(5)
            try: z = go(cc); out[n] = (z.replayed, z.writes)
            except Refusal as e: out[n] = e.code
        ts = [threading.Thread(target=run, args=(i, cc)) for i, cc in enumerate((c, c2))]; [t.start() for t in ts]; [t.join(60) for t in ts]
        self.assertEqual(len(effect_keys(f)), 2); self.assertEqual(c.effects(), (1, 1)); self.assertEqual(sorted(v[1] if type(v) is tuple else -1 for v in out.values()), [0, 3])      # one wrote the three records, the other found them (or wrote none)
    def test_6_effects_are_re_observed_by_identity_in_a_new_process_with_no_retained_object(self):
        f, c = world(); go(c); t = tempfile.mkdtemp(); json.dump(F.dump_images(f.images()), open(os.path.join(t, "images.json"), "w")); open(os.path.join(t, "anchors.json"), "w").write(f.anchors.to_json())
        script = ("import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r)\nfrom tests.trk_stage_a import conftest\nfrom stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_learned as LN\nfrom tests.trk_stage_a.r91_world import RB\n"
                  "d = sys.argv[1]; im = F.load_images(json.load(open(d + '/images.json'))); an = LN.AnchorLedger.from_json(open(d + '/anchors.json').read()); g = F.Feed.compose(im, an); c = M.SimFwMlConsume(g); r = c.read()\n"
                  "z = c.consume(readback=RB(), accepted_upstream=c.learned_basis()); print(json.dumps([r['status'], list(c.effects()), z.replayed, z.writes]))\n") % (ROOT, os.path.join(ROOT, "tests"))
        p = subprocess.run([sys.executable, "-B", "-c", script, t], cwd=ROOT, capture_output=True, text=True, timeout=300); self.assertEqual(json.loads(p.stdout.strip().splitlines()[-1]), ["VERIFIED", [1, 1], True, 0], p.stderr[-300:])
        os.remove(os.path.join(t, "anchors.json")); open(os.path.join(t, "anchors.json"), "w").write("{}")      # an EMPTY independent anchor ledger: the same cold history can no longer prove its construction
        p = subprocess.run([sys.executable, "-B", "-c", script, t], cwd=ROOT, capture_output=True, text=True, timeout=300); self.assertNotEqual(p.returncode, 0)
def mutate_commit(f, fn, part="commit"):
    g, c = cold(f); st = g.issuer_store; k = [k for k in st._d if k.endswith("/" + part)][0]; body = json.loads(st._d[k][0]); nb = fn(body)
    if nb is None: del st._d[k]
    else: st._d[k] = ((nb if isinstance(nb, bytes) else M._dump(nb)), st._d[k][1])
    return g, c
class Strict(unittest.TestCase):
    def setUp(self):
        self.f, self.c = world(); go(self.c)
    def test_1_after_success_each_contradictory_request_is_rejected_not_replayed_and_a_read_is_unchanged(self):
        c = self.c; fr = c.read(); b = snap(self.f)
        foreign = lambda fid, v, ev: dict(FEATURE=(fid, v), EVENT=ev, UPSTREAM_MODEL_ID="MODEL-X", UPSTREAM_GENERATION_ID="GEN-X", CAUSAL_FOR_EVALUATED_FORECAST=True)
        for name, kw, want in (("foreign readback", dict(readback=foreign), "SIM_ML_CONSUME_READBACK_CHANGED_BEFORE_ADOPTION_HELD"), ("raising readback", dict(readback=lambda *a: 1 / 0), "SIM_ML_CONSUME_READBACK_RAISED_BEFORE_ADOPTION_HELD"),
                               ("h1 999", dict(consumer_h1=dict(c.h1ml, ELIGIBILITY_AS_OF_T=999)), "SIM_ML_CONSUME_H1_DIFFERS_FROM_THE_GATEWAY_PIN_HELD"), ("view {}", dict(feature_view={}), "SIM_ML_CONSUME_REQUEST_DIFFERS_FROM_THE_FROZEN_ONE_HELD:view"),
                               ("other basis", dict(accepted_upstream=lambda: ("MODEL-B", "GEN-B")), "SIM_ML_CONSUME_ACCEPTED_BASIS_CHANGED_BEFORE_ADOPTION_HELD")):
            self.assertEqual(code(go, c, **kw), want, name)
        self.assertEqual((c.read(), changed(b, snap(self.f))), (fr, {}))      # a historical read is pure and the frozen evidence is preserved
    def test_2_manager_mutations_of_the_committed_record_are_each_inconsistent_and_a_retry_never_makes_a_fresh_pair(self):
        for name, fn, part, want in (("alien field", lambda b: dict(b, model_id="alien"), "prepared", "shape"), ("row_id label", lambda b: dict(b, request=dict(b["request"], row_id="row-q")), "prepared", "commit.prepared_sha"),
                                     ("qualified 0", lambda b: dict(b, qualified=0), "prepared", "prepared.qualified"), ("effects True", lambda b: dict(b, effects=True), "prepared", "prepared.effects"),
                                     ("effects 1.0 counts", lambda b: dict(b, effects=dict(b["effects"], links=1.0)), "prepared", "prepared.effects"), ("array", lambda b: [b], "prepared", "shape"),
                                     ("not json", lambda b: b"\xff{", "prepared", "SIM_ML_COMPOSITION_PERSISTED_RECORD_MALFORMED_HELD"), ("commit array", lambda b: [b], "commit", "commit.shape"), ("commit key", lambda b: dict(b, key="0" * 64), "commit", "commit.key"),
                                     ("desk", lambda b: dict(b, h1_fw_sha="0" * 64), "desk", "desk")):
            g, c = mutate_commit(self.f, fn, part) if part != "desk" else self.mut_desk(fn); r = c.read(); self.assertEqual(r["status"], "INCONSISTENT", name); self.assertTrue(any(want in p for p in r["problems"]), (name, r["problems"])); b = snap(g)
            e0 = c.effects(); e = code(go, c); self.assertTrue(e is not None and not e.startswith("SIM_ML_CONSUME_ROW"), (name, e)); self.assertEqual((changed(b, snap(g)), c.effects()), ({}, e0), name)      # typed hold (never AttributeError), no write, no second pair
    def mut_desk(self, fn):
        g, c = cold(self.f); k = M.PFX + "desk"; g.issuer_store._d[k] = (M._dump(fn(json.loads(g.issuer_store._d[k][0]))), g.issuer_store._d[k][1]); return g, c
    def test_3_a_key_renamed_to_another_name_is_not_this_history_and_a_retry_does_not_mint_a_second_pair(self):
        g, c = cold(self.f); st = g.issuer_store
        for k in [k for k in list(st._d) if "/effect/" in k]:
            parts = k.split("/"); parts[-2] += "-z"; st._d["/".join(parts)] = st._d.pop(k)
        r = c.read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertTrue(any("effect_key_is_not_this_history" in p for p in r["problems"]), r["problems"])
        b = snap(g); e = code(go, c); self.assertTrue(e is not None, e); self.assertEqual(changed(b, snap(g)), {})      # held with a typed code; no second pair is minted from a renamed history
    def test_4_incomplete_prefix_versus_loss_after_commitment(self):
        g, c = mutate_commit(self.f, lambda b: None, "commit"); r = c.read(); self.assertEqual((r["status"], r["missing"], r["problems"]), ("INCOMPLETE", ["commit"], [])); z = go(c); self.assertEqual((z.writes, c.read()["status"]), (1, "VERIFIED"))      # an incomplete PREFIX is completed once
        g, c = mutate_commit(self.f, lambda b: None, "prepared"); r = c.read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("prepared_lost_after_commit", r["problems"]); b = snap(g)
        self.assertEqual(code(go, c), "SIM_ML_COMPOSITION_PREPARED_LOST_AFTER_COMMIT_HELD"); self.assertEqual(changed(b, snap(g)), {})      # loss AFTER commitment is never repaired by guessing
        g, c = cold(self.f); del g.issuer_store._d[M.PFX + "desk"]; r = c.read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("desk_lost_after_prepared", r["problems"])
    def test_5_each_part_is_checked_individually_desk_association_construction_issuance_rights_and_effects(self):
        def pre(fn): return mutate_commit(self.f, lambda b: fn(b), "prepared")
        cases = {"association": lambda b: dict(b, desk=dict(b["desk"], association=dict(b["desk"]["association"], h1_sha="0" * 64))), "construction": lambda b: dict(b, decision=dict(b["decision"], construction=dict(b["decision"]["construction"], verification_hash="0" * 64))),
                 "issuance": lambda b: dict(b, decision=dict(b["decision"], issuance_id="X")), "rights authority epoch": lambda b: dict(b, decision=dict(b["decision"], authority=[99, "0" * 64])), "effects issue": lambda b: dict(b, effects=dict(b["effects"], issues=[dict(b["effects"]["issues"][0], request_id="other")])),
                 "effects link": lambda b: dict(b, effects=dict(b["effects"], links=[["D-a", "other"]])), "event time": lambda b: dict(b, decision=dict(b["decision"], event_time=1))}
        for name, fn in cases.items():
            g, c = pre(fn); r = c.read(); self.assertEqual(r["status"], "INCONSISTENT", name); self.assertTrue(r["problems"], name)
if __name__ == "__main__": unittest.main()
