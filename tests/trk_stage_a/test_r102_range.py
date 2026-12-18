"""R102 S2 market / recording inputs (B01-B03 D7 D13 D14 D17 TR-03/10/12; SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False; NO governed cutoff is invented and NO source is substituted).
FOUND on R101 `a3a1d274` (tools/evidence/r102_repro_range.py): with `n = 2**62` an `extras` row `(1, 'Px', 1., 1., n, 'ORIGINAL_AS_OBSERVED')` was accepted by BOTH `Feed.new(...).run()` and `MlFeed.new(config=...).run(ancestry=...)` and read COMPLETE_VERIFIED, while `p4 = [1., 1., n, 'H4']` was held; steps `[('P1', 110., 3., 8, 20), ('P2', 990., 3., n, n+1)]` passed `check_steps` and were held only for the snapshot scope (a different and later reason); with `n = 10**5000` all three raised a raw `ValueError` from an integer-to-text conversion.
R102: ONE SIM range (`sim_feed.INT_LIMIT = 2**62`, NOT a governed cutoff) applies to every integer time / availability / fence field (extras, p4, save, rights, approval, step availability and fence, and the stored plan on restore), compared before any conversion or write. Wrong types (bool, float, str, None), negatives and over-range values are typed holds in the Feed, the ML-only Feed and the restore path; `n-1` is accepted by the validator. The supported same-timeframe causal links (P4, P2) are re-exercised here through BOTH Feeds beside the range checks; the H1 -> H4 `close` mapping stays unmapped and held."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as SF
from . import r91_world as R, test_r95_mlfeed as L, test_r99_new_effect as W
F = R.F; N = SF.INT_LIMIT
def go(make):
    try: x = make(); x.run(); return x.read()["status"]
    except Refusal as e: return "HELD:" + e.code
    except Exception as e: return "RAW:" + type(e).__name__
def feed(cfg=None, steps=None): return go(lambda: F.Feed.new(steps or F.STEPS, cfg))
def mlfeed(cfg=None, steps=None):
    try: x = L.M.MlFeed.new(steps or F.STEPS, config=cfg); x.run(ancestry=L.anc()); return x.read()["status"]
    except Refusal as e: return "HELD:" + e.code
    except Exception as e: return "RAW:" + type(e).__name__
BAD = (N, N + 1, 10 ** 5000, -1, True, 1.0, "1", None)
FIELDS = {"extras_time": lambda v: {"extras": [(1, "Px", 1., 1., v, "ORIGINAL_AS_OBSERVED")]}, "p4_time": lambda v: {"p4": [1., 1., v, "H4"]}, "save_0": lambda v: {"save": [v, 10]}, "save_1": lambda v: {"save": [10, v]},
          "rights_through": lambda v: {"rights_through": v}, "approval_t": lambda v: {"approval_t": v}}
class Boundaries(unittest.TestCase):
    def test_1_every_over_range_negative_and_wrong_typed_integer_field_is_a_typed_hold_in_both_feeds_never_a_raw_error_or_a_success(self):
        for name, mk in FIELDS.items():
            for v in BAD:
                cfg = mk(v)
                for who, run in (("feed", feed), ("mlfeed", mlfeed)):
                    got = run(cfg); self.assertTrue(got.startswith("HELD:"), (name, type(v).__name__, who, got))
    def test_2_the_extras_time_manager_case_is_held_where_R101_read_COMPLETE_VERIFIED(self):
        cfg = {"extras": [(1, "Px", 1., 1., N, "ORIGINAL_AS_OBSERVED")]}; self.assertEqual(feed(cfg), "HELD:SIM_FEED_CONFIG_MALFORMED_HELD"); self.assertEqual(mlfeed(cfg), "HELD:SIM_MLFEED_CONFIG_MALFORMED_HELD")
    def test_3_n_minus_one_passes_the_validator_for_every_field_and_a_plain_in_range_value_still_runs(self):
        for name, mk in FIELDS.items():
            if name == "save_0": continue      # the pair relation save[1] >= save[0] is checked separately
            SF.check_cfg(mk(N - 1))
        self.assertEqual(feed({"extras": [(1, "Px", 1., 1., 5, "ORIGINAL_AS_OBSERVED")]}), "COMPLETE_VERIFIED"); self.assertEqual(mlfeed({"extras": [(1, "Px", 1., 1., 5, "ORIGINAL_AS_OBSERVED")]}), "COMPLETE_VERIFIED")
    def test_4_steps_availability_and_fence_use_the_same_range_and_are_held_by_the_step_validator_itself(self):
        for n in (N - 1, N, N + 1, 10 ** 5000):
            st = (("P1", 110., 3., 8, 20), ("P2", 990., 3., n, n + 1))
            try: SF.check_steps(st); got = "OK"
            except Refusal as e: got = e.code
            self.assertEqual(got, "OK" if n + 1 < N else "SIM_FEED_STEPS_MALFORMED_HELD", n if n < N else "big"); self.assertTrue(feed(None, st).startswith("HELD:"), "a valid-shaped plan with times near the limit is held by the snapshot scope, not by a raw error")
        for bad in (True, 1.5, "8", None, -1):
            with self.assertRaises(Refusal): SF.check_steps((("P1", 110., 3., bad, 20), ("P2", 990., 3., 10, 21)))
    def test_5_float_boundaries_remain_finite_binary64_only(self):
        for v in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(Refusal): SF.check_steps((("P1", v, 3., 8, 20), ("P2", 990., 3., 10, 21)))
            with self.assertRaises(Refusal): SF.check_cfg({"p4": [v, 1., 5, "H4"]})
        SF.check_cfg({"p4": [1.7976931348623157e308, -1.7976931348623157e308, 5, "H4"]})
class Restore(unittest.TestCase):
    def test_6_a_stored_plan_with_an_over_range_or_over_long_integer_is_a_typed_hold_on_restore_not_a_raw_error(self):
        w, src = W.states()["valid"]
        for what in ("approval_t", "save", "step_fence"):
            img = copy.deepcopy(W.IMG); k = next(x for x in img["ledger"] if x.startswith("sim-feed/plan/")); raw = img["ledger"][k]
            for lit in (str(N), "1" + "0" * 5000):
                b = raw.replace(b'"approval_t":10', b'"approval_t":' + lit.encode()) if what == "approval_t" else raw.replace(b'"save":[10,10]', b'"save":[10,' + lit.encode() + b']') if what == "save" else raw.replace(b',20]', b',' + lit.encode() + b']', 1)
                self.assertNotEqual(b, raw, what); img["ledger"][k] = b
                try: W.F.Feed.compose(img, historical=w, witness_source=src); got = "OPENED"
                except Refusal as e: got = e.code
                except Exception as e: got = "RAW:" + type(e).__name__
                self.assertTrue(got.startswith("SIM_") and got != "OPENED", (what, lit[:6], got))
class CausalBothFeeds(unittest.TestCase):
    def test_7_the_p4_and_p2_links_are_changed_and_invariant_through_both_consumers_with_the_unmapped_seam_named(self):
        from . import test_r101_causal as C
        a, b = C.run(p4=[1., 1., 5, "H4"]), C.run(p4=[2., 1., 5, "H4"])
        self.assertEqual((a["bits"], a["sv"], a["rb"]), (b["bits"], b["sv"], b["rb"]), "invariant legs"); self.assertNotEqual((a["ids"], a["commit"], a["view"]), (b["ids"], b["commit"], b["view"]), "changed legs")
        self.assertEqual(mlfeed({"p4": [1., 1., 5, "H4"]}), "COMPLETE_VERIFIED"); self.assertEqual(mlfeed({"p4": [2., 1., 5, "H4"]}), "COMPLETE_VERIFIED")
        self.assertFalse(any("close" in k for k in vars(SF) if k.lower().startswith("h1_to_h4")), "no H1/H4 -> H4 close mapping exists in the SIM")
class Controls(unittest.TestCase):
    def test_8_removal_control_with_the_R101_validator_limits_the_over_range_extras_time_is_accepted_again(self):
        keep = SF.INT_LIMIT; SF.INT_LIMIT = 10 ** 6000
        try: got = feed({"extras": [(1, "Px", 1., 1., N, "ORIGINAL_AS_OBSERVED")]})
        finally: SF.INT_LIMIT = keep
        self.assertFalse(got.startswith("HELD:SIM_FEED_CONFIG_MALFORMED"), got)
if __name__ == "__main__": unittest.main()
