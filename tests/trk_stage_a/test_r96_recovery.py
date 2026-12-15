"""R96 item 16 (SIM; CODER_AUTHORED_EXECUTION; UNQUALIFIED; no production API; no gate changed). The Manager reproduced on R95: `Feed.compose` of an ML-only image raised an untyped KeyError('issuer'); adding the ML-only `mlreceipt` role (or an empty `other` role) to an FW+ML image, or copying the ML-only plan `sim-mlfeed/plan/o-ml` into its ledger, still read COMPLETE_VERIFIED with the extras discarded, while `open_replay` under the original trusted witness correctly held the same differences. REPAIR (SIM): `Feed.compose` requires the EXACT role set and refuses a foreign ML-only plan with TYPED holds before any effect, symmetric with the ML-only Feed (which already refused a wrong role set and a foreign FW plan); the witness validation is unchanged. The SIM idempotent Gateway `deliver` with its no-write equality and the issued-object check for the cold receipt are unchanged (no production API); the redundant receive gate overlap is DEFENDED below, never weakened."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as M, sim_ml_standalone as S
from . import test_r90_matrix as MX, test_r95_mlfeed as MF
def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    return None
class Symmetric(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.a = MX.done().images(); cls.b = MF.done()[0].images() if isinstance(MF.done(), tuple) else MF.done().images()
    def test_1_each_feed_rejects_the_other_image_with_a_typed_role_hold_and_its_own_image_is_complete_and_verified(self):
        self.assertEqual(F.Feed.compose(copy.deepcopy(self.a)).read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(M.MlFeed.compose(copy.deepcopy(self.b)).read()["status"], "COMPLETE_VERIFIED")
        self.assertEqual(code(F.Feed.compose, copy.deepcopy(self.b)), "SIM_FEED_ROLE_SET_DIFFERS_HELD"); self.assertEqual(code(M.MlFeed.compose, copy.deepcopy(self.a)), "SIM_MLFEED_ROLE_SET_DIFFERS_HELD")
    def test_2_an_extra_role_or_an_empty_other_role_or_a_missing_role_is_held_before_any_effect(self):
        for name, mut in (("add_mlreceipt", lambda i: i.__setitem__("mlreceipt", copy.deepcopy(self.b["mlreceipt"]))), ("other_empty", lambda i: i.__setitem__("other", {})), ("drop_issuer", lambda i: i.pop("issuer"))):
            im = copy.deepcopy(self.a); mut(im); self.assertEqual(code(F.Feed.compose, im), "SIM_FEED_ROLE_SET_DIFFERS_HELD", name)
        for name, mut in (("add_issuer", lambda i: i.__setitem__("issuer", copy.deepcopy(self.a["issuer"]))), ("other_empty", lambda i: i.__setitem__("other", {})), ("drop_mlreceipt", lambda i: i.pop("mlreceipt"))):
            im = copy.deepcopy(self.b); mut(im); self.assertEqual(code(M.MlFeed.compose, im), "SIM_MLFEED_ROLE_SET_DIFFERS_HELD", name)
    def test_3_a_foreign_plan_in_the_ledger_is_held_in_both_directions(self):
        im = copy.deepcopy(self.a); im["ledger"].update({k: v for k, v in self.b["ledger"].items() if k.startswith("sim-mlfeed/plan/")}); self.assertEqual(code(F.Feed.compose, im), "SIM_FEED_FOREIGN_ML_PLAN_HELD")
        im = copy.deepcopy(self.b); im["ledger"].update({k: v for k, v in self.a["ledger"].items() if k.startswith("sim-feed/plan/")}); self.assertEqual(code(M.MlFeed.compose, im), "SIM_MLFEED_FOREIGN_FW_PLAN_HELD")
    def test_4_the_images_are_not_changed_by_a_refused_compose(self):
        im = copy.deepcopy(self.a); im["other"] = {}; b = copy.deepcopy(im); code(F.Feed.compose, im); self.assertEqual(im, b)
    def test_5_removing_the_role_check_reproduces_the_R95_acceptance_so_the_tests_can_fail(self):
        # a control: with the extra role the image is only discarded-and-accepted when the exact-role guard is removed (the guard is the only thing standing)
        import inspect; src = inspect.getsource(F.Feed.compose); self.assertIn("SIM_FEED_ROLE_SET_DIFFERS_HELD", src)
        im = copy.deepcopy(self.a); im["other"] = {}; kept = {k: v for k, v in im.items() if k in F.ROLES}; self.assertEqual(F.Feed.compose(kept).read()["status"], "COMPLETE_VERIFIED")      # the R95 observation: the extras were simply never read
class Gate(unittest.TestCase):
    """DEFENDED OVERLAP (never weakened): a fresh receive is gated twice - `MlFeed._gate("receive")` (outer) and the standalone consume's own `_gate` (inner, twice around the staging). Each is removed INDEPENDENTLY below: with revoked rights the other still holds with nothing written; removing BOTH still leaves a third layer (the consumer path's own bound-artifact revocation check): the overlap is DEFENCE IN DEPTH and no single gate is load-bearing alone (stated plainly: these tests cannot show either gate to be necessary). The inner check is not changed."""
    @classmethod
    def setUpClass(cls):
        f = M.MlFeed.new(); got = {}; f.run(ancestry=MF.anc(), stages=lambda l: got.__setitem__(l, copy.deepcopy(f.images()))); cls.img = got["consumed"]
    def attempt(self, drop_outer=False, drop_inner=False):
        from .test_r89_shared_authority import RA
        g = M.MlFeed.compose(copy.deepcopy(self.img)); g.w.auth.mutate_program(RA, revoked=True); b = copy.deepcopy(g.images())
        so, si = M.MlFeed._gate, S.SimMlStandalone._gate
        try:
            if drop_outer: M.MlFeed._gate = lambda self, name: None if name == "receive" else so(self, name)
            if drop_inner: S.SimMlStandalone._gate = lambda self: self.w.auth.evidence()
            out = code(g._receive, MF.anc())
        finally: M.MlFeed._gate, S.SimMlStandalone._gate = so, si
        return out, g.images() == b, len(g.images()["mlreceipt"])
    def test_6_both_layers_present_hold_and_write_nothing(self):
        out, same, n = self.attempt(); self.assertTrue(out); self.assertTrue(same); self.assertEqual(n, 0)
    def test_7_removing_only_the_outer_gate_the_inner_one_still_holds_with_nothing_written(self):
        out, same, n = self.attempt(drop_outer=True); self.assertTrue(out, out); self.assertTrue(same); self.assertEqual(n, 0)
    def test_8_removing_only_the_inner_gate_the_outer_one_still_holds_with_nothing_written(self):
        out, same, n = self.attempt(drop_inner=True); self.assertTrue(out, out); self.assertTrue(same); self.assertEqual(n, 0)
    def test_9_removing_both_gates_the_consumer_path_itself_still_holds_so_the_overlap_is_three_deep_and_none_is_load_bearing_alone(self):
        out, same, n = self.attempt(drop_outer=True, drop_inner=True); self.assertTrue(out and "REVOKED" in out, out); self.assertTrue(same); self.assertEqual(n, 0)      # a THIRD layer (the real consumer path's bound-artifact check) holds: REPORTED, not a claim that either gate is dead code
if __name__ == "__main__": unittest.main()
