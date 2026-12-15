"""R96 items 14 + 15 (SIM; CODER_AUTHORED_EXECUTION; every identity SYNTHETIC; UNQUALIFIED; no real ancestry resolver, completeness witness, policy or authority is appointed). The Manager reproduced on R95 that an ancestry whose CONNECTED dataset/generation is another value, with the original value parked on a DISCONNECTED node and the graph re-pinned, was accepted by the ML-only Feed (seven roles, 1 receipt, COMPLETE_VERIFIED); that a graph mutated after the plan made the run succeed and read() INCONSISTENT; and (augmented, composition) that a graph renamed wholly to OTHER subject / other-dataset / other-gen was accepted with (1,1) VERIFIED. REPAIR (SIM): the binding is on the CONTENT relationships of the subject (sim_ancestry.world_problem: exactly one generation into the subject, the dataset source(s) of its model(s) exactly the world's, no unconnected dataset/generation node, versions agree) and on the INDEPENDENT world identity on BOTH paths; the admitted ancestry is deep-copied at entry and the copy is used through the receipt, and the plan digests are verified immediately before the receive effect. A legitimate upstream learned-parent chain (extra generations / datasets further up) is still accepted. LIMIT: a synthetic graph is not a completeness witness; a reachable branch the graph does not show is invisible to it."""
import copy, unittest
from stage_a.candidate_s3a import sim_ml_feed as M, sim_ancestry as AN, sim_ml_standalone as S
from .test_r93_standalone import anc, FEAT_HEX, DSID, GENID, bound, base
from .test_r92_ancestry import feed_world, base as base92, CASES, FW, consume as consume92, bind as bind92, world_of
from .test_r95_mlfeed import code, opened
def total(f): return sum(len(v) for v in f.images().values())
def repin(g): return g, AN.Pin.of(g)
def swap(kind, value, outside=True, version=True):
    g, p = anc(); g = copy.deepcopy(g); n = next(k for k, v in g.nodes.items() if v[0] == kind); orig = g.nodes[n]
    g.nodes[n] = (kind, value)
    if version and n in g.versions: g.versions[n] = value
    if outside: g.nodes["outside"] = orig; 
    if outside and version and n in g.versions: g.versions["outside"] = orig[1]
    return repin(g)
class MlOnly(unittest.TestCase):
    def test_1_the_r95_swap_with_the_original_parked_on_a_disconnected_node_is_held_before_any_write(self):
        for kind, other in (("DATASET", "OTHER-DS"), ("GENERATION", "OTHER-GEN")):
            for outside in (True, False):
                f = M.MlFeed.new(); b = total(f); c = code(f.run, ancestry=swap(kind, other, outside)); self.assertTrue(c and "ANCESTRY" in c and "HELD" in c, (kind, outside, c)); self.assertEqual(total(f), b, (kind, outside))      # zero writes
                self.assertEqual(f.images()["mlreceipt"], {})
    def test_2_edges_removed_a_second_dataset_into_the_model_and_an_administrative_edge_are_held_and_a_legitimate_upstream_chain_is_not(self):
        g, p = anc(); g = copy.deepcopy(g); g.edges = []; f = M.MlFeed.new(); b = total(f); self.assertTrue(code(f.run, ancestry=repin(g)) and total(f) == b)
        g, p = anc(); g = copy.deepcopy(g); g.nodes["DS2"] = ("DATASET", "D-second"); g.edges = list(g.edges) + [("DS2", "MODEL", "DATASET_SOURCE_EDGE", True)]; f = M.MlFeed.new(); b = total(f); c = code(f.run, ancestry=repin(g)); self.assertEqual(c, "SIM_MLSA_ANCESTRY_DATASET_NOT_THIS_ROW_HELD"); self.assertEqual(total(f), b)      # an EXTRA reachable branch into the same model
        g, p = anc(); g = copy.deepcopy(g); g.edges = [(a, bb, "ADMINISTRATIVE_NON_CONTENT_EDGE", False) if (a, bb) == ("DS", "MODEL") else (a, bb, c_, d) for a, bb, c_, d in g.edges]; f = M.MlFeed.new(); b = total(f); c = code(f.run, ancestry=repin(g)); self.assertTrue(c and "HELD" in c, c); self.assertEqual(total(f), b)      # an administrative edge never connects
        g, p = anc(); g = copy.deepcopy(g); g.nodes["UP"] = ("DATASET", "D-upstream"); g.edges = list(g.edges) + [("UP", "DS", "DATASET_SOURCE_EDGE", True)]; f = M.MlFeed.new(); f.run(ancestry=repin(g)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")      # an upstream lineage is legitimate
    def test_3_a_graph_object_mutated_after_the_plan_does_not_change_what_the_run_uses_and_the_receipt_stays_consistent(self):
        g, p = anc(); f = M.MlFeed.new()
        def stages(label):
            if label == "planned": g.nodes["outside"] = ("DATASET", "other-dataset"); p.digest = g.digest()      # the Manager's mutation of the CALLER's objects
        f.run(ancestry=(g, p), stages=stages); rd = f.read(); self.assertEqual(rd["status"], "COMPLETE_VERIFIED", rd["problems"]); self.assertEqual(len(f.images()["mlreceipt"]), 1)
        h = M.MlFeed.compose(copy.deepcopy(f.images())); self.assertEqual(h.read()["status"], "COMPLETE_VERIFIED")
        w0 = total(h); g0, p0 = anc(); self.assertEqual(h.resume(h.w.auth.evidence(), ancestry=(g0, p0))["receive"], 0); self.assertEqual(total(h), w0)      # a cold resume with the ORIGINAL ancestry writes nothing
        self.assertTrue(code(h.resume, h.w.auth.evidence(), ancestry=(g, p)))      # the mutated caller object is not the planned one
    def test_4_removing_the_connected_binding_lets_the_swap_through_so_the_test_can_fail(self):
        saved = AN.world_problem; AN.world_problem = lambda g, want: None      # neutralised
        try:
            f = M.MlFeed.new(); f.run(ancestry=swap("DATASET", "OTHER-DS", True)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(len(f.images()["mlreceipt"]), 1)      # R95 behaviour reproduced when the check is neutralised
        finally: AN.world_problem = saved
class Augmented(unittest.TestCase):
    def go(self, g, **o):
        pass
    def mk(self): return base92(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0]))
    def rename(self, g, mapping_nodes=None, feat=None, ds=None, gen=None):
        g = copy.deepcopy(g)
        if feat: ren = lambda n: feat if n == "FEAT" else n; g.nodes = {ren(k): v for k, v in g.nodes.items()}; g.edges = [(ren(e[0]), ren(e[1])) + tuple(e[2:]) for e in g.edges]; g.versions = {ren(k): v for k, v in g.versions.items()}; g.subject = ren(g.subject)
        if ds: g.nodes = {k: (kd, ds if kd == "DATASET" else v) for k, (kd, v) in g.nodes.items()}
        if gen: g.nodes = {k: (kd, gen if kd == "GENERATION" else v) for k, (kd, v) in g.nodes.items()}; g.versions = {k: (gen if v == "g1" else v) for k, v in g.versions.items()}
        return g
    def test_5_each_foreign_identity_swap_on_the_actual_augmented_caller_is_held_before_both_effects(self):
        for name, kw in (("subject", dict(feat="OTHER")), ("dataset", dict(ds="other-dataset")), ("generation", dict(gen="other-gen")), ("all", dict(feat="OTHER", ds="other-dataset", gen="other-gen"))):
            f, c = feed_world("ML_FW_AUGMENTED"); g = self.rename(self.mk(), **kw); b = copy.deepcopy(f.images())
            # NOTE: consume92 renames the R92 base literals to this world's identity; a FOREIGN value stays foreign (only FEAT/d1/g1 are renamed)
            out = code(consume92, c, (g, AN.Pin.of(g))); self.assertTrue(out and "ANCESTRY_WORLD_HELD" in out, (name, out)); self.assertEqual((c.effects(), f.images() == b), ((0, 0), True), name)
    def test_6_the_valid_world_bound_case_is_unchanged_and_a_direct_call_with_a_self_pinned_foreign_graph_is_held(self):
        from .r91_world import RB, PAIR
        f, c = feed_world("ML_FW_AUGMENTED"); g = self.mk(); self.assertIsNone(code(consume92, c, (g, AN.Pin.of(g)))); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))
        f3, c3 = feed_world("ML_FW_AUGMENTED"); gf = self.mk()      # the composition called DIRECTLY (no world renaming): the R92 literals FEAT/d1/g1 are a foreign identity
        got = code(c3.consume, readback=RB(), accepted_upstream=lambda: PAIR, ancestry=(gf, AN.Pin.of(gf))); self.assertTrue(got and "ANCESTRY_WORLD_HELD" in got, got); self.assertEqual(c3.effects(), (0, 0))
    def test_7_removing_the_world_binding_lets_a_foreign_augmented_graph_through_so_the_test_can_fail(self):
        saved = AN.world_problem; AN.world_problem = lambda g, want: None
        try:
            f, c = feed_world("ML_FW_AUGMENTED"); g = self.rename(self.mk(), feat="OTHER", ds="other-dataset", gen="other-gen"); self.assertIsNone(code(consume92, c, (g, AN.Pin.of(g)))); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))      # R95 behaviour
        finally: AN.world_problem = saved
if __name__ == "__main__": unittest.main()
