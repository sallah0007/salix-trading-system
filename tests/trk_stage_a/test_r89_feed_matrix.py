"""R89 items 5/6 (SIM; CODER_AUTHORED_EXECUTION). BASELINES on the R88 code BEFORE repair (Manager): (a) `Feed.new((STEPS[0], ['P2',990.,3.,19,21]))` with the nested list changed 19->10 at legML_done: plan and observation still 19, yet 993 was saved at 10 and issued; the reverse (10->19) blocked a valid run; (b) a direct `save_from_route` with `inputs_available` absent/0/10 accepted original 19 data saved as of 10; (c) zero and one step raised IndexError; a duplicate third step issued before INCONSISTENT. Repair: steps and config are validated and detached at ingress; the true availability is read from the PINNED derivation; explicit required/extras SIM inputs. All inputs are SYNTHETIC SIM parameters, not governed defaults."""
import math, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F
S0 = F.STEPS[0]
def code(fn):
    try: fn()
    except Refusal as e: return e.code
def done(steps=F.STEPS, cfg=None):
    f = F.Feed.new(steps, cfg); f.run(); return f
def key(f): r = f.read(); return (r["status"], tuple(f.values), r["fields"]["issuance"])
class Steps(unittest.TestCase):
    def test_1_a_mutable_nested_step_changed_after_submission_cannot_change_the_run_either_way(self):
        ctl = key(done((S0, ("P2", 990.0, 3.0, 10, 21)))); lst = ["P2", 990.0, 3.0, 10, 21]; f = F.Feed.new((S0, lst)); lst[3] = 19; f.run(); self.assertEqual(key(f), ctl); self.assertEqual(f.plan()["steps"][1][3], 10)
        lst = ["P2", 990.0, 3.0, 19, 21]; outer = [list(S0), lst]; g = F.Feed.new(outer); lst[3] = 10; outer.append(["P3", 1.0, 1.0, 1, 22]); self.assertEqual(code(lambda: g.run()), "SIM_RECORDING_ORIGINAL_BEFORE_INPUTS_AVAILABLE_HELD"); self.assertEqual(g.plan()["steps"][1][3], 19)

    def test_2_unsupported_or_malformed_steps_are_typed_holds_before_any_effect(self):
        bad = {"zero": (), "one": (S0,), "three": (S0, ("P2", 990.0, 3.0, 10, 21), ("P3", 1.0, 1.0, 11, 22)), "dup bar": (S0, ("P1", 990.0, 3.0, 10, 21)), "nan": (S0, ("P2", math.nan, 3.0, 10, 21)), "inf": (S0, ("P2", math.inf, 3.0, 10, 21)), "bool": (S0, ("P2", 990.0, 3.0, True, 21)), "int value": (S0, ("P2", 990, 3.0, 10, 21)),
               "avail==fence": (S0, ("P2", 990.0, 3.0, 21, 21)), "avail after fence": (S0, ("P2", 990.0, 3.0, 22, 21)), "fences not increasing": (S0, ("P2", 990.0, 3.0, 10, 20)), "availability decreasing": (S0, ("P2", 990.0, 3.0, 7, 21)), "neg": (S0, ("P2", 990.0, 3.0, -1, 21)), "short": (S0, ("P2", 990.0, 3.0, 10)), "str": "ab", "None": None, "empty bar": (S0, ("", 990.0, 3.0, 10, 21))}
        for n, st in bad.items():
            c = code(lambda: F.Feed.new(st)); self.assertTrue(c in ("SIM_FEED_STEPS_MALFORMED_HELD", "SIM_FEED_STEPS_SHAPE_UNSUPPORTED_HELD"), (n, c))
    def test_3_just_inside_the_half_open_fence_passes_and_equality_is_refused_up_front(self):
        self.assertEqual(done((S0, ("P2", 990.0, 3.0, 20, 21)), {"save": [21, 21], "approval_t": 21, "rights_through": 24}).read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(code(lambda: F.Feed.new((S0, ("P2", 990.0, 3.0, 21, 21)))), "SIM_FEED_STEPS_MALFORMED_HELD")
    def test_4_config_is_frozen_and_validated(self):
        f = F.Feed.new()
        with self.assertRaises(TypeError): f.cfg["save"] = (0, 0)
        c = {"save": [10, 10], "required": ["H4"]}; g = F.Feed.new(F.STEPS, c); c["save"][0] = 99; c["required"].append("H9"); self.assertEqual(g.cfg["save"], (10, 10)); self.assertEqual(g.cfg["required"], ("H4",))
        for bad in ({"required": ["H9"]}, {"required": ["H4", "H4"]}, {"extras": [[2, "P1", 1.0, 1.0, 1, "ORIGINAL_AS_OBSERVED"]]}, {"extras": [[0, "P1", 1.0, 1.0, 1, "UNKNOWN"]]}, {"extras": "x"}):
            self.assertEqual(code(lambda: F.Feed.new(F.STEPS, bad)), "SIM_FEED_CONFIG_MALFORMED_HELD", bad)
class Inputs(unittest.TestCase):
    def test_5_h4_required_h1_only_and_a_missing_required_h4(self):
        both = done(F.STEPS, {"required": ["H4"]}); only = done(F.STEPS, {"p4": None}); self.assertEqual((both.read()["status"], only.read()["status"]), ("COMPLETE_VERIFIED", "COMPLETE_VERIFIED"))
        f = F.Feed.new(F.STEPS, {"required": ["H4"], "p4": None}); c = code(lambda: f.run()); self.assertTrue(c and "REQUIRED_TIMEFRAME_VIEW_MISSING" in c, c)
        im = f.images(); self.assertEqual((len(im["issuer"]), len(im["derived"])), (0, 0))
    def test_6_duplicates_and_late_corrections_never_rewrite_the_original_view_or_the_decided_outputs(self):
        ctl = key(done()); ORIG, CORR = "ORIGINAL_AS_OBSERVED", "CORRECTED"
        for n, ex in {"same repeat": [[0, "P1", 110.0, 3.0, 8, ORIG]], "same repeat of the later bar": [[1, "P2", 990.0, 3.0, 10, ORIG]]}.items():
            self.assertEqual(key(done(F.STEPS, {"extras": ex})), ctl, n)
        g = done(F.STEPS, {"extras": [[1, "P1", 113.0, 3.0, 9, CORR]]}); self.assertEqual((key(g)[0], key(g)[1]), (ctl[0], ctl[1])); self.assertNotEqual(key(g)[2], ctl[2])      # same outputs, DIFFERENT provenance (the later view saw a correction): distinct issuance identity
        for n, ex in {"conflicting duplicate before the view": [[0, "P1", 111.0, 3.0, 8, ORIG]], "late earlier-availability correction": [[0, "P1", 112.0, 3.0, 6, CORR]], "conflicting later bar": [[1, "P2", 991.0, 3.0, 10, ORIG]]}.items():
            f = F.Feed.new(F.STEPS, {"extras": ex}); c = code(lambda: f.run()); self.assertTrue(c and (c.startswith("SNAPSHOT_") or c == "SIM_FEED_SELECTED_MEMBER_DIFFERS_FROM_THE_PLANNED_STEP_HELD"), (n, c)); im = f.images(); self.assertEqual((len(im["issuer"]), len(im["derived"])), (0, 0), n)     # held BEFORE any consumer/recording effect
    def test_7_cold_open_carries_required_and_extras_and_replays_complete(self):
        f = done(F.STEPS, {"required": ["H4"], "extras": [[0, "P1", 110.0, 3.0, 8, "ORIGINAL_AS_OBSERVED"]]}); g = F.Feed.compose(f.images()); self.assertEqual(g.cfg["required"], ("H4",)); self.assertEqual(len(g.cfg["extras"]), 1); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(key(g)[2], key(f)[2])
class Recording(unittest.TestCase):
    def test_8_direct_save_takes_the_true_availability_from_the_pinned_derivation(self):
        f = F.Feed.new((S0, ("P2", 990.0, 3.0, 19, 21)), {"save": [19, 22], "approval_t": 10, "rights_through": 24})
        try: f.run()
        except Refusal: pass
        d = f.r.derive(21); self.assertEqual(d.selected.available_asof, 19)
        fid, sv, fver = f.rec.route_identity(f.r, d)
        from stage_a.candidate_s3a.sim_fixtures import fx_r83_recording_policy as RP
        ap = (RP.ap("CALCULATE", 10, "C-x", fid, source_view=sv, formula_version=fver), RP.ap("PERSIST_DERIVED", 10, "P-x", fid, source_view=sv, formula_version=fver))
        for claim in (None, 0, 10):
            c = code(lambda: f.rec.save_from_route(f.r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 22, approvals=ap, inputs_available=claim)); self.assertTrue(c in ("SIM_RECORDING_ORIGINAL_BEFORE_INPUTS_AVAILABLE_HELD", "SIM_RECORDING_AVAILABILITY_CLAIM_CONTRADICTS_THE_PINNED_DERIVATION_HELD"), (claim, c)); self.assertEqual(len(f.images()["derived"]), 0)
if __name__ == "__main__": unittest.main()
