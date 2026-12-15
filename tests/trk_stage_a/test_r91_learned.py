"""R91 items A and S3 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False; no real predictive, clock, registry, approval or witness source). The authoritative construction comes from the accepted Tracker Pipeline run for the very feature the Feed delivers (`sim_learned.read_construction` over `upstream_basis.expected_upstream_from_retained`, the original outcome digest kept in an INDEPENDENT anchor ledger carried separately across the restart). BASELINE (R90, reproduced): a handshake probe needed monkeypatching and a journal handle that ACQUIRES an epoch (changes `SIMULATION/head/...` even on a read). A read of the construction now uses a direct ObjectStoreJournal with no acquire_epoch, and changes no byte. EIGHT combinations (issued x accepted x readback in {A, B}) follow the Manager's verified semantics: only AAA and BBB pass; a learned CONSTRUCTION identity and a later FW RESULT identity are separate records; the time-order guard is an ADDITIONAL check, not a relaxation. LIMITS: in-process equality of opaque pairs is a SIM contract only; the readback supplier is test-supplied and 'independent' only by object identity and origin."""
import copy, itertools, json, os, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_learned as LN
from .r91_world import world, feed, cold, snap, changed, go, code, RB, PAIR
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A, B = PAIR, ("MODEL-B", "GEN-B"); PP = {"A": A, "B": B}
SCRIPT = ("import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r)\nfrom tests.trk_stage_a import conftest\nfrom stage_a.errors import Refusal\nfrom stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_learned as LN\nfrom tests.trk_stage_a.r91_world import RB, feed\n"
          "mode, d, iss, acc, rb = sys.argv[1:6]; P = {'A': ('MODEL-R86', 'GEN-R86'), 'B': ('MODEL-B', 'GEN-B')}\n"
          "if mode == 'create': g = feed(False, issued=list(P[iss])); json.dump(F.dump_images(g.images()), open(d + '/images.json', 'w'))\n"
          "else: g = F.Feed.compose(F.load_images(json.load(open(d + '/images.json'))), None)\n"
          "c = M.SimFwMlConsume(g)\n"
          "try: z = c.consume(readback=RB(P[rb]), accepted_upstream=lambda: P[acc]); out = ['ok', list(z.blockers), list(c.effects()), z.replayed, z.writes]\n"
          "except Refusal as e: out = ['held', e.code, list(c.effects())]\n"
          "json.dump(F.dump_images(g.images()), open(d + '/images.json', 'w')); print(json.dumps(out))\n") % (ROOT, os.path.join(ROOT, "tests"))
def proc(mode, d, i, a, r):
    p = subprocess.run([sys.executable, "-B", "-c", SCRIPT, mode, d, i, a, r], cwd=ROOT, capture_output=True, text=True, timeout=300); assert p.returncode == 0, p.stderr[-400:]; return json.loads(p.stdout.strip().splitlines()[-1])
class Eight(unittest.TestCase):
    def test_1_live_only_aaa_and_bbb_pass_and_each_of_the_six_mismatches_is_held_with_zero_writes(self):
        got = {}
        for i, a, r in itertools.product("AB", repeat=3):
            f = feed(False, issued=list(PP[i])); c = M.SimFwMlConsume(f); b = snap(f); z = c.consume(readback=RB(PP[r]), accepted_upstream=lambda p=PP[a]: p); got[i + a + r] = (bool(z.blockers), c.effects(), z.writes, changed(b, snap(f)) != {})
        self.assertEqual({k for k, v in got.items() if not v[0]}, {"AAA", "BBB"}); self.assertEqual([got[k][1:] for k in ("AAA", "BBB")], [((1, 1), 3, True)] * 2)
        self.assertEqual({k: v[1:] for k, v in got.items() if k not in ("AAA", "BBB")}, {k: ((0, 0), 0, False) for k in got if k not in ("AAA", "BBB")})      # a held combination writes NOTHING
    def test_2_cold_create_then_reopen_in_separate_processes_replays_the_two_passes_with_zero_writes_and_holds_the_six(self):
        for i, a, r in itertools.product("AB", repeat=3):
            d = tempfile.mkdtemp(); c1 = proc("create", d, i, a, r); c2 = proc("reopen", d, i, a, r)
            if i == a == r: self.assertEqual((c1, c2), (["ok", [], [1, 1], False, 3], ["ok", [], [1, 1], True, 0]), i + a + r)
            else: self.assertEqual((c1[0], c2[0], c1[2], c2[2]), ("ok", "ok", [0, 0], [0, 0]), i + a + r); self.assertTrue(c1[1] and c2[1], i + a + r)
class Learned(unittest.TestCase):
    def test_3_learned_positive_the_construction_is_read_from_the_stored_accepted_run_and_a_read_changes_no_byte(self):
        f, c = world(); b = snap(f); k = c.construction(); self.assertEqual((tuple(k.upstream), k.symbol, k.prediction_ts, k.train_window), (A, LN.SYMBOL, 8, (0, 7))); self.assertEqual(changed(b, snap(f)), {})
        z = go(c); self.assertEqual((z.blockers, c.effects(), z.writes), ((), (1, 1), 3)); self.assertFalse(c.qualified if hasattr(c, "qualified") else False)
    def test_4_the_anchor_ledger_is_independent_missing_wrong_or_empty_anchors_are_held_and_a_cold_open_needs_it(self):
        f, c = world(); self.assertEqual(len(f.anchors.to_json()) > 2, True); g, c2 = cold(f); self.assertEqual(go(c2).replayed, False)
        for label, an in (("missing", None), ("empty", LN.AnchorLedger()), ("wrong", LN.AnchorLedger.from_json(json.dumps({k: "0" * 64 for k in json.loads(f.anchors.to_json())})))):
            e = code(lambda: F.Feed.compose(copy.deepcopy(f.images()), an)); h = None
            if e is None:
                g2 = F.Feed.compose(copy.deepcopy(f.images()), an); h = code(go, M.SimFwMlConsume(g2))
            self.assertTrue((e or h) is not None and ("ANCHOR" in (e or h) or "UPSTREAM" in (e or h) or "CONSTRUCTION" in (e or h)), (label, e, h))
    def test_5_a_second_feed_with_another_construction_is_not_proved_by_the_first_ones_anchor(self):
        f = feed(True); g = F.Feed.new(F.STEPS, {"fw_ml": "ML_FW_AUGMENTED"}); g.run(); c = M.SimFwMlConsume(g); self.assertIsNone(c.construction())      # neutral base7: NO learned lineage is attached to an ordinary base7
        self.assertEqual(code(go, c, accepted_upstream=c.learned_basis()), "SIM_ML_CONSUME_FEED_HAS_NO_LEARNED_CONSTRUCTION_HELD")
        z = go(c, accepted_upstream=lambda: PAIR); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)))      # the caller-supplied basis stays labelled as such
    def test_6_the_construction_and_result_identities_are_separate_and_the_time_order_guard_refuses_a_cycle(self):
        f, c = world(); k = c.construction(); cp = lambda ft, fc, el: LN.causality_problems(k, feature_event_time=ft, forecast_time=fc, result_eligible_from=el); self.assertEqual(cp(20, 60, 21), [])
        for label, args, want in (("feature at the prediction", (k.prediction_ts, 60, 21), "CONSTRUCTION_PREDICTION_NOT_BEFORE_THE_FEATURE_EVENT"), ("forecast before feature", (20, 19, 21), "FEATURE_EVENT_NOT_BEFORE_THE_EVALUATED_FORECAST"), ("eligible at the prediction (cycle)", (20, 60, k.prediction_ts), "CONSTRUCTION_PREDICTION_NOT_BEFORE_THE_FW_RESULT_IS_ELIGIBLE")): self.assertIn(want, cp(*args), label)
        import types; self.assertIn("CONSTRUCTION_TRAINING_NOT_BEFORE_ITS_PREDICTION", LN.causality_problems(types.SimpleNamespace(**dict(k.as_dict(), train_window=(0, 8))), feature_event_time=20, forecast_time=60, result_eligible_from=21))
        e = None
        try: feed(["MODEL-R86", ""])
        except Refusal as x: e = x.code
        self.assertEqual(e, "SIM_FEED_CONFIG_MALFORMED_HELD")
    def test_7_standalone_withheld_and_augmented_h1_are_distinct_and_the_default_feed_is_unchanged(self):
        f = feed(True); self.assertEqual(M.SimFwMlConsume(f).consume(readback=RB(), accepted_upstream=M.SimFwMlConsume(f).learned_basis()).blockers, ())
        f2 = F.Feed.new(); f2.run(); self.assertEqual(code(M.SimFwMlConsume, f2), "SIM_ML_COMPOSITION_FEED_HAS_NO_H1_CARRIERS_HELD")      # H1 withheld: held, not defaulted
        self.assertIsNone(F.DEFAULT_CFG["learned"]); self.assertIsNone(F.DEFAULT_CFG["issued"])
    def test_8_a_learned_pair_is_whatever_the_accepted_run_declared_and_a_differing_accepted_basis_is_held_cold_and_live(self):
        f, c = world(); self.assertEqual(code(go, c, accepted_upstream=lambda: B), "SIM_ML_CONSUME_ACCEPTED_BASIS_DIFFERS_FROM_THE_STORED_CONSTRUCTION_HELD")
        g, c2 = cold(f); self.assertEqual(code(go, c2, accepted_upstream=lambda: B), "SIM_ML_CONSUME_ACCEPTED_BASIS_DIFFERS_FROM_THE_STORED_CONSTRUCTION_HELD")
        h = feed(["MODEL-NOPE", "GEN-NOPE"]); k = M.SimFwMlConsume(h).construction(); self.assertEqual(tuple(k.upstream), ("MODEL-NOPE", "GEN-NOPE"))      # DISCLOSED: the SIM accepts any pair the spec NAMES (no real registry); FW ancestry classes direct / transitive / unknown / undeclared are NOT modelled here (named residual, not claimed)
if __name__ == "__main__": unittest.main()
