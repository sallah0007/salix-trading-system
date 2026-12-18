"""R95 S2 P6 same-version foreign ancestry (SIM; CODER_AUTHORED_EXECUTION). Reproduced on 76c8400d: in a fresh `SimMlStandalone.new()`, `AN.Graph('OTHER',{'OTHER':('FEATURE','1')},[],declared='ML_STANDALONE',versions={'OTHER':'1'},issuances=[],model_generation=None)` with its OWN `Pin.of(g)` and `expected` None / {} / {'version':'1'} wrote once, read VERIFIED and replayed. R95: the required identity (feature id, version, dataset, generation) is derived from the WORLD (`world_identity()`); neither a self-pin nor an optional `expected` can supply it; a graph missing the dataset or generation binding is held before any effect."""
import copy, unittest
from stage_a.candidate_s3a import sim_ml_standalone as S, sim_ancestry as AN
from .test_r93_standalone import anc, code, keys, base, bound, FEAT_HEX, DSID, GENID
def foreign(**kw): g = AN.Graph("OTHER", {"OTHER": ("FEATURE", "1")}, [], declared="ML_STANDALONE", versions={"OTHER": "1"}, issuances=[], model_generation=None); return g, AN.Pin.of(g)
class Foreign(unittest.TestCase):
    def test_1_the_world_identity_is_the_actual_feature_dataset_generation(self):
        s = S.SimMlStandalone.new(); self.assertEqual(s.world_identity(), {"subject": FEAT_HEX, "version": "1", "dataset": DSID, "generation": GENID}); self.assertEqual(FEAT_HEX, bytes(s.entry.feature_id).hex())
    def test_2_the_same_version_foreign_graph_is_held_before_any_effect_whatever_expected_says(self):
        for exp in (None, {}, {"version": "1"}, {"subject": "OTHER", "version": "1"}):
            s = S.SimMlStandalone.new(); c = code(s.consume, ancestry=foreign(), expected=exp); self.assertEqual(c, "SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD", exp); self.assertEqual((keys(s), s._writes), ([], 0), exp)
    def test_3_a_foreign_graph_cannot_replay_a_genuine_record_or_be_read_as_it(self):
        s = S.SimMlStandalone.new(); s.consume(ancestry=anc()); b = dict(s.st._d)
        self.assertEqual(code(s.consume, ancestry=foreign()), "SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD"); self.assertEqual(s.st._d, b); self.assertEqual(s.read()["status"], "VERIFIED"); self.assertEqual(s.consume(ancestry=anc())["writes"], 0)
    def test_4_correct_subject_with_a_swapped_or_missing_dataset_or_generation_is_held_before_effect(self):
        for how in ("dataset_swapped", "generation_swapped", "dataset_missing", "generation_missing", "subject_swapped"):
            g, _ = anc(); g = copy.deepcopy(g)
            if how == "dataset_swapped": g.nodes["DS"] = ("DATASET", "D-other")
            elif how == "generation_swapped": g.nodes["GEN"] = ("GENERATION", "GEN-other"); g.versions["GEN"] = "GEN-other"
            elif how == "dataset_missing": del g.nodes["DS"]; g.edges = [e for e in g.edges if "DS" not in e[:2]]
            elif how == "generation_missing": g.nodes = {k: v for k, v in g.nodes.items() if v[0] != "GENERATION"}
            else: g.nodes[FEAT_HEX[::-1]] = g.nodes.pop(FEAT_HEX); g.subject = FEAT_HEX[::-1]; g.versions[FEAT_HEX[::-1]] = g.versions.pop(FEAT_HEX); g.edges = [(a if a != FEAT_HEX else FEAT_HEX[::-1], b if b != FEAT_HEX else FEAT_HEX[::-1]) + tuple(e[2:]) for e in g.edges for a, b in [e[:2]]]
            s = S.SimMlStandalone.new(); c = code(s.consume, ancestry=(g, AN.Pin.of(g))); self.assertTrue(c is not None, how); self.assertEqual((keys(s), s._writes), ([], 0), (how, c))
    def test_5_a_renamed_augmented_graph_with_a_matching_pin_is_still_held(self):
        g, _ = anc(declared="ML_FW_AUGMENTED", **{"nodes": {"FWR": ("FW_RESULT", "f1")}, "edges": [("FWR", "FEAT", "FW_PREDICTIVE_EDGE", True)]}); g = copy.deepcopy(g); g.nodes[FEAT_HEX + "x"] = g.nodes[FEAT_HEX]
        s = S.SimMlStandalone.new(); self.assertTrue(code(s.consume, ancestry=(g, AN.Pin.of(g))).startswith("SIM_MLSA_ANCESTRY_HELD:")); self.assertEqual(keys(s), [])
    def test_6_removal_control_without_the_world_binding_the_foreign_graph_writes_again(self):
        orig = S.SimMlStandalone.world_identity
        S.SimMlStandalone.world_identity = lambda self: {"subject": "OTHER", "version": "1", "dataset": None, "generation": None}
        try:
            s = S.SimMlStandalone.new(); c = code(s.consume, ancestry=foreign())
            self.assertNotEqual(c, None)      # dataset/generation bindings still hold: the guard is the PAIR (subject AND dataset AND generation)
        finally: S.SimMlStandalone.world_identity = orig
        s = S.SimMlStandalone.new(); self.assertEqual(code(s.consume, ancestry=foreign()), "SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD")
if __name__ == "__main__": unittest.main()
