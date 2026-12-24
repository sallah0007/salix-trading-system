"""R101 items 24 and 25 (S2; B05 B17 B19 B22 B24 D1 D2 TR-02; SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False).
FOUND on R100 (tools/evidence/r101_repro_before.txt sections 24 and 25): `check_cfg` returned the caller's own `learned` and `issued` lists, so a change to them at planned / admitted0 / legFW_done / legML_done left the warm run COMPLETE_VERIFIED while the cold read said INCONSISTENT; `p4` and `extras` accepted nan / inf / overflow floats, so six malformed configs ran to augmented (1,1) / standalone COMPLETE_VERIFIED.
R101: the checked configuration OWNS immutable (tuple) copies of `learned` and `issued` (the caller's lists are never aliased), and nonfinite floats in `p4` / `extras` and integers beyond 2**62 are typed holds BEFORE any write, on every route (Feed, standalone MlFeed, the plan restore route, which calls the same `check_cfg`). A genuinely missing required H4 (p4 None) was already a typed hold and is pinned here. Valid boundary values (zero times, negative prices) stay accepted. Fresh worlds; every patch restored in `finally`."""
import copy, json, math, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_ml_composition as M
from . import r91_world as R
from . import test_r95_mlfeed as RF
nan, inf = float("nan"), float("inf")
def cfg0(**kw): return dict(dict(fw_ml="ML_FW_AUGMENTED", learned=list(R.LEARNED), issued=list(R.LEARNED), approval_ids=["C-R86", "P-R86"]), **kw)
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
class Ownership(unittest.TestCase):
    def test_1_the_config_never_aliases_the_callers_lists(self):
        c = cfg0(); f = F.Feed.new(F.STEPS, c)
        for k in ("learned", "issued", "approval_ids"): self.assertIsNot(f.cfg[k], c[k], k); self.assertEqual(tuple(f.cfg[k]), tuple(c[k])); self.assertNotIsInstance(f.cfg[k], list, k)
    def test_2_a_caller_change_at_every_stage_cannot_reach_the_run_and_warm_equals_cold(self):
        for label in ("planned", "admitted0", "legFW_done", "legML_done"):
            c = cfg0(); f = F.Feed.new(F.STEPS, c); f.run(lambda lab: (c["issued"].__setitem__(0, "CHANGED") if lab == label else None))
            self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", label); g = R.cold(f)[0]; self.assertEqual(g.read()["status"], f.read()["status"], "warm and cold agree: " + label); self.assertEqual(tuple(g.cfg["issued"]), tuple(R.LEARNED), label)
    def test_3_a_change_before_run_after_construction_and_to_learned_cannot_reach_the_run(self):
        c = cfg0(); f = F.Feed.new(F.STEPS, c); c["issued"][0] = "CHANGED"; c["learned"][1] = "CHANGED"; f.run(); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(R.cold(f)[0].read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(tuple(f.cfg["learned"]), tuple(R.LEARNED))
    def test_4_the_standalone_mlfeed_has_no_learned_or_issued_keys_and_holds_them_typed(self):
        for k in ("learned", "issued"): self.assertEqual(code(lambda: MF.MlFeed.new(config={k: list(R.LEARNED)})), "SIM_MLFEED_FW_CONFIG_KEY_NOT_APPLICABLE_HELD", k)
        c = dict(approval_ids=["C-X", "P-X"]); m = MF.MlFeed.new(config=c); c["approval_ids"][0] = "CHANGED"; self.assertEqual(tuple(m.cfg["approval_ids"]), ("C-X", "P-X"))
    def test_5_the_restore_route_returns_owned_tuples_from_the_stored_plan(self):
        c = cfg0(); f = F.Feed.new(F.STEPS, c); f.run(); g = R.cold(f)[0]
        for k in ("learned", "issued"): self.assertIsInstance(g.cfg[k], tuple, k); self.assertNotIn(g.cfg[k], (c[k],))
    def test_6_removal_control_the_aliasing_defect_returns_without_the_copy(self):
        real = F.check_cfg
        def alias(cfg):
            out = real(cfg)
            if cfg is not None:
                out = dict(out); out["issued"] = cfg.get("issued", out["issued"]); out["learned"] = cfg.get("learned", out["learned"])
            return out
        F.check_cfg = alias
        try: c = cfg0(); f = F.Feed.new(F.STEPS, c); self.assertIs(f.cfg["issued"], c["issued"], "the control really aliases (the assertion in test_1 can fail)")
        finally: F.check_cfg = real
class Nonfinite(unittest.TestCase):
    CASES = {"p4_nan": dict(p4=[nan, 1., 5, "H4"]), "p4_inf": dict(p4=[1., -inf, 5, "H4"]), "required_p4_nan": dict(p4=[nan, 1., 5, "H4"], required=["H4"]), "extras_inf": dict(extras=[(1, "Px", inf, 1., 5, "ORIGINAL_AS_OBSERVED")]), "extras_nan_second": dict(extras=[(1, "Px", 1., nan, 5, "CORRECTED")]), "p4_overflow": dict(p4=[1e308 * 10, 1., 5, "H4"]), "int_overflow": dict(save=[2 ** 70, 2 ** 70])}
    def test_1_every_nonfinite_or_overflow_input_is_a_typed_hold_before_any_write_on_both_routes(self):
        for name, case in self.CASES.items():
            c = cfg0(**case); got = code(F.Feed.new, F.STEPS, c); self.assertTrue(got and ("NONFINITE" in got or "MALFORMED" in got), (name, got)); self.assertIn("SIM_FEED_CONFIG_", got, name)
            got2 = code(lambda: MF.MlFeed.new(config=dict(case))); self.assertTrue(got2 and ("NONFINITE" in got2 or "MALFORMED" in got2), (name, got2))
    def test_2_the_precise_reason_names_the_nonfinite_value_not_a_generic_malformed(self):
        for name in ("p4_nan", "p4_inf", "p4_overflow", "extras_inf", "extras_nan_second"): self.assertIn("NONFINITE_VALUE", code(F.Feed.new, F.STEPS, cfg0(**self.CASES[name])), name)
    def test_3_the_restore_route_holds_a_stored_plan_carrying_nan_or_inf(self):
        c = cfg0(); f = F.Feed.new(F.STEPS, c); f.run(); key = next(k for k in f.ledger_store._d if "sim-feed/plan/" in k); raw, *rest = f.ledger_store._d[key]
        pl = json.loads(raw); pl["config"]["p4"][0] = "NaN"; text = json.dumps(pl).replace('"NaN"', "NaN"); self.assertIn("NaN", text)
        self.assertEqual(code(lambda: F.check_cfg(json.loads(text)["config"])), "SIM_FEED_CONFIG_NONFINITE_VALUE_HELD")
        self.assertEqual(code(lambda: MF.check_cfg(json.loads(text)["config"])) is not None, True)
    def test_4_a_required_h4_that_is_missing_holds_with_its_own_typed_reason_on_both_consumers(self):
        c = cfg0(p4=None, required=["H4"]); self.assertEqual(code(lambda: F.Feed.new(F.STEPS, c).run()), "SIM_REQUIRED_TIMEFRAME_VIEW_MISSING_HELD")
        self.assertEqual(code(lambda: MF.MlFeed.new(config=dict(p4=None, required=["H4"])).run(ancestry=RF.anc())), "SIM_REQUIRED_TIMEFRAME_VIEW_MISSING_HELD")
    def test_5_valid_boundary_values_and_allowed_negatives_still_run(self):
        for case in (dict(p4=[-1.5, 0.0, 0, "H4"]), dict(p4=[1e300, -1e300, 5, "H4"]), dict(p4=[0.0, -0.0, 5, "H4"])):
            f = F.Feed.new(F.STEPS, cfg0(**case)); f.run(); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", case)
        self.assertEqual(F.check_cfg(dict(extras=[(0, "Px", -2.5, 0.0, 0, "CORRECTED")]))["extras"][0][2], -2.5)      # a negative finite price passes the CONFIG check; whether a given extra bar resolves is the chain's own (unchanged) decision
    def test_6_removal_control_without_the_finite_check_a_nan_p4_is_accepted(self):
        src = open(F.__file__).read(); self.assertIn("SIM_FEED_CONFIG_NONFINITE_VALUE_HELD", src); real = F.math.isfinite; F.math.isfinite = lambda x: True
        try: got = code(F.check_cfg, dict(p4=[nan, 1., 5, "H4"]))
        finally: F.math.isfinite = real
        self.assertIsNone(got, "with isfinite disabled the nan config is accepted: the guard is what rejects it")
if __name__ == "__main__": unittest.main()
