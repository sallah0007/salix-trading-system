"""R57 step 2C (#408, Manager disposition 22:09): Parent section-37 non-contamination cases A-H, CANDIDATE REVIEW TESTS at simulation scope (the frozen adjunct grants no implementation authority; this clears no gate).
Cases whose normal candidate interface already has a sufficient test are REUSED: the map below is checked so it cannot rot (a renamed/removed test fails here). A, B, D are additionally exercised directly through the
lane classifier (the normal interface for hidden baseline+quant objects and explicit confluence). Nothing here selects a science value or adopts new wording."""
import importlib, unittest
from stage_a.errors import Refusal
from stage_a.fw import lanes as L
B1, B2, Q = b"B1", b"B2", b"Q"
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
def M(i, deps, **k): return L.ConsumerManifest(i, "FW", tuple(deps), **k)

class Direct(unittest.TestCase):
    def test_A_baseline_isolation_a_baseline_only_consumer_stays_baseline_whatever_quant_manifests_exist(self):
        g = {"q": M("q", (Q,)), "qb": M("qb", (B1, Q), includes_baseline_dependencies=True)}
        b = M("b", (B1, B2)); self.assertEqual(L.classify(b, Q, {**g, "b": b}), L.BASELINE)
    def test_B_quant_isolation_a_quant_ancestor_hidden_in_the_closure_refuses_instead_of_passing_as_baseline(self):
        inner = M("inner", (Q,)); outer = M("outer", (B1,), derived_from="inner", artifact_closure_features=(Q,))
        self.assertEqual(code(L.classify, outer, Q, {"inner": inner, "outer": outer}), "HIDDEN_QUANT_ANCESTOR")
    def test_D_confluence_is_explicit_only_a_declared_baseline_lane_cannot_hide_baseline_plus_quant_and_vice_versa(self):
        both = M("c", (B1, Q), includes_baseline_dependencies=True); self.assertEqual(L.classify(both, Q, {"c": both}), L.CONFLUENCE)
        for lie in (L.BASELINE, L.MODEL_SPECIFIC):
            self.assertEqual(code(L.classify, M("c", (B1, Q), includes_baseline_dependencies=True, declared_lane=lie), Q, {}), "LANE_MISDECLARED", lie)
        only_q = M("m", (Q,)); self.assertEqual(L.classify(only_q, Q, {"m": only_q}), L.MODEL_SPECIFIC)
        self.assertEqual(code(L.classify, M("m", (Q,), declared_lane=L.CONFLUENCE), Q, {}), "LANE_MISDECLARED")

# case -> (module, test name) of the sufficient EXISTING normal-interface test; verified to exist
REUSED = {
 "A baseline isolation": ("test_r12_blast_radius", "test_ob2_unrelated_baseline_is_not_blocked_while_quant_consumer_is"),
 "B quant isolation": ("test_boundaries", "test_ob2_failed_quant_lane_does_not_block_unrelated_binding"),
 "C consumer isolation": ("test_r42_consumer_path", "test_unknown_ancestry_is_denied_and_the_unrelated_baseline_is_delivered_to_both_the_fw_receiver_and_the_ml_row_builder_a"),
 "E ordering": ("test_r29_intake_order", "test_dependents_blocked_and_unrelated_baseline_positive_and_required_unknown_fails_closed"),
 "F delivery": ("test_r41_separated_caller", "test_r53_separated_child_acceptance_then_BOTH_FW_and_ML_deny_the_unknown_ancestry_feature_and_the_unrelated_BASE_deli"),
 "G health containment": ("test_r35_health_adapters", "test_an_unrelated_subject_with_its_own_real_observation_is_unaffected"),
 "H blast radius": ("test_r12_blast_radius", "test_a_cycle_elsewhere_does_not_contaminate_a_resolved_consumer"),
 "H replay storm": ("test_boundaries", "test_replay_storm_does_not_starve_unrelated_head"),
}
class Map(unittest.TestCase):
    def test_every_reused_case_still_exists_and_is_a_real_test(self):
        for case, (mod, name) in REUSED.items():
            m = importlib.import_module("tests.trk_stage_a." + mod)
            names = list(dir(m)) + [n for c in dir(m) if isinstance(getattr(m, c), type) for n in dir(getattr(m, c))]
            hits = [n for n in names if n.startswith("test_") and n.startswith(name[:70])]
            self.assertTrue(hits, (case, mod, name))
if __name__ == "__main__": unittest.main()
