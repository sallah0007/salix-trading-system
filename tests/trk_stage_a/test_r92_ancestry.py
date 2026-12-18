"""R92 B (SIM; CODER_AUTHORED_EXECUTION; every graph, id and version is SYNTHETIC; no resolver, witness or policy is appointed). The pinned synthetic ancestry graph is classified by THREE independent derivations (closure.derive, a separate oracle, the independently carried pin) and then exercised through the REAL consume of the Feed's own Gateway and final store (ML_STANDALONE vs ML_FW_AUGMENTED vs withheld; live, cold, retry). Expected classes below are LITERALS written independently of the code under test."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ancestry as AN
from . import test_r90_ml_composition as T90
from .r91_world import snap, changed, RB, PAIR, code, cold
CN, ST, AU, WH = "CONTENT", AN.STANDALONE, AN.AUGMENTED, AN.WITHHELD
def base(**o):
    nodes = {"FEAT": ("FEATURE", "1"), "GEN": ("GENERATION", "g1"), "MODEL": ("MODEL", "m1"), "DS": ("DATASET", "d1")}
    edges = [("GEN", "FEAT", "LEARNED_DERIVED_MODEL_EDGE", True), ("MODEL", "GEN", "MODEL_GENERATION_INPUT_EDGE", True), ("DS", "MODEL", "DATASET_SOURCE_EDGE", True)]
    kw = dict(declared="ML_STANDALONE", issuances=[("MODEL", "GEN")], versions={"FEAT": "1", "GEN": "g1", "MODEL": "m1"}, model_generation=("MODEL", "GEN")); extra_nodes = o.pop("nodes", {}); extra_edges = o.pop("edges", []); drop = o.pop("drop", ()); kw.update(o)
    nodes.update(extra_nodes); edges = [e for e in edges if (e[0], e[1]) not in drop] + extra_edges
    return AN.Graph("FEAT", nodes, edges, **kw)
FW = {"FWR": ("FW_RESULT", "f1")}
CASES = {   # name: (graph kwargs, declared standalone class, declared augmented class)   LITERAL expectations
    "neutral": (dict(), ST, WH),
    "direct_fw": (dict(nodes=FW, edges=[("FWR", "FEAT", "FW_PREDICTIVE_EDGE", True)]), WH, AU),
    "indirect_through_learned_parents": (dict(nodes=dict(FW, G0=("GENERATION", "g0"), M0=("MODEL", "m0")), edges=[("FWR", "M0", "FW_PREDICTIVE_EDGE", True), ("M0", "G0", "MODEL_GENERATION_INPUT_EDGE", True), ("G0", "MODEL", "LEARNED_DERIVED_MODEL_EDGE", True)]), WH, AU),
    "unrelated_generation": (dict(nodes={"G9": ("GENERATION", "g9")}, model_generation=("MODEL", "G9"), issuances=[("MODEL", "G9")]), WH, WH),
    "missing_edge": (dict(missing=("GEN->MODEL",)), WH, WH),
    "unresolved_edge": (dict(unresolved=("X",)), WH, WH),
    "unknown_edge_class": (dict(edges=[("DS", "GEN", "UNKNOWN", True)]), WH, WH),
    "undeclared_fw": (dict(nodes=FW, edges=[("FWR", "GEN", "FW_PREDICTIVE_EDGE", True)]), WH, AU),
    "cycle": (dict(edges=[("FEAT", "DS", "FEATURE_DEPENDENCY", True)]), WH, WH),
    "wrong_version": (dict(versions={"FEAT": "1", "GEN": "g2", "MODEL": "m1"}), WH, WH),
    "contradictory_edges": (dict(edges=[("GEN", "FEAT", "FW_PREDICTIVE_EDGE", True)]), WH, WH),
    "mixed_ancestry": (dict(nodes=FW, edges=[("FWR", "MODEL", "FW_PREDICTIVE_EDGE", True), ("DS", "FEAT", "DATASET_SOURCE_EDGE", True)]), WH, AU),
    "self_asserted_model_no_issuance": (dict(issuances=[]), WH, WH),
}
class Classify(unittest.TestCase):
    def test_1_every_case_matches_the_literal_expectation_under_both_declarations(self):
        for name, (kw, want_st, want_au) in CASES.items():
            for declared, want in (("ML_STANDALONE", want_st), ("ML_FW_AUGMENTED", want_au)):
                g = base(declared=declared, **copy.deepcopy(kw)); pin = AN.Pin.of(g); cls, why, ev = AN.classify(g, pin); self.assertEqual(cls, want, (name, declared, why))
                if want == WH: self.assertTrue(why, (name, declared))      # a withheld answer always names its reason
    def test_2_an_independent_pin_is_required_a_changed_graph_or_a_self_made_pin_is_withheld(self):
        g = base(); self.assertEqual(AN.classify(g, None)[0], WH); pin = AN.Pin.of(g); g2 = base(nodes={"X": ("DATASET", "d2")}); self.assertEqual(AN.classify(g2, pin)[0], WH); self.assertIn("GRAPH_DIFFERS_FROM_THE_PINNED_DIGEST", AN.classify(g2, pin)[1])
        self.assertEqual(AN.classify(g, AN.Pin(g.digest(), "OTHER", g.versions))[0], WH); self.assertEqual(AN.classify(g, pin)[0], ST)
    def test_3_the_oracle_and_the_closure_derivation_are_each_a_protection_removing_both_restores_the_undeclared_pass(self):
        kw = CASES["undeclared_fw"][0]; g = base(**copy.deepcopy(kw)); pin = AN.Pin.of(g); self.assertEqual(AN.classify(g, pin)[0], WH)
        orig_o, orig_d = AN.oracle, AN.CL.derive
        try:
            AN.oracle = lambda gg: (orig_o(gg)[0], False, False); self.assertEqual(AN.classify(g, pin)[0], WH)      # the closure derivation alone still withholds (OVERLAPPING protections, disclosed)
            AN.CL.derive = lambda r: type("V", (), {"reasons": (), "derived_fw_taint": False})(); self.assertEqual(AN.classify(g, pin)[0], ST)      # both removed: the undeclared FW ancestry is wrongly STANDALONE -> the cases CAN fail
        finally: AN.oracle, AN.CL.derive = orig_o, orig_d
        self.assertEqual(AN.classify(g, pin)[0], WH)
def feed_world(cls):
    return T90.world(cls)
def world_of(c):
    """R96 (dated 2026-12-16): THIS world's own feature / version / dataset / generation (the augmented composition now binds the ancestry to them, as the standalone route does since R95)"""
    return {"subject": bytes(c.entry.feature_id).hex(), "version": str(c.entry.feature_version), "dataset": c.mlid.manifest_or_dataset_binding_id, "generation": c._issued().result.generation_id}
def bind(c, g):
    """rename ONLY the R92 base graph's own literal names/values (FEAT / d1 / g1) to the world's; every R92 mismatch case stays a mismatch (a different dataset / generation keeps its own value)"""
    w = world_of(c); g = copy.deepcopy(g); ren = lambda n: w["subject"] if n == "FEAT" else n
    val = lambda kd, v: w["dataset"] if (kd, v) == ("DATASET", "d1") else (w["generation"] if (kd, v) == ("GENERATION", "g1") else v)
    g.nodes = {ren(k): (kd, val(kd, v)) for k, (kd, v) in g.nodes.items()}; g.edges = [(ren(e[0]), ren(e[1])) + tuple(e[2:]) for e in g.edges]
    g.versions = {ren(k): (w["generation"] if v == "g1" else v) for k, v in g.versions.items()}; g.subject = ren(g.subject); g.issuances = tuple(tuple(ren(x) for x in i) for i in g.issuances); g.mg = tuple(ren(x) for x in g.mg) if g.mg else None
    return g
def consume(c, anc, **k):
    if anc is not None: g = bind(c, anc[0]); anc = (g, AN.Pin.of(g))      # R96: bound to the world, re-pinned (every R92 case used Pin.of(g))
    kw = dict(readback=RB(), accepted_upstream=lambda: PAIR, ancestry=anc); kw.update(k); return c.consume(**kw)
class Consume(unittest.TestCase):
    """SCOPE (stated): the composition's real consume (MLConsumerPath on the Feed's Gateway/final store, `SimFwMlConsume`) accepts ONLY the ML_FW_AUGMENTED generation class (the pre-existing `SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD`); a standalone ML consumer reaches the Gateway through the Feed's own `run()` leg (Composition.deliver_ml, covered by test_r81_fw_ml_matrix/R86-R91 feed tests). The standalone class is therefore proven by the classifier (above) and by the held cross-class cases here; no standalone consume path is invented."""
    def test_1_valid_augmented_passes_and_binds_the_ancestry_into_the_durable_record(self):
        f, c = feed_world("ML_FW_AUGMENTED"); g = base(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])); pin = AN.Pin.of(g); z = consume(c, (g, pin))
        self.assertEqual((z.blockers, c.effects(), c.read()["status"]), ((), (1, 1), "VERIFIED")); self.assertEqual(z.evidence["request"]["ancestry"], {"class": AN.AUGMENTED, "graph": bind(c, g).digest(), "pin": AN.Pin.of(bind(c, g)).digest, "subject": world_of(c)["subject"]})      # R96: the world-bound graph
        f2, c2 = feed_world("ML_FW_AUGMENTED"); n = consume(c2, None); self.assertNotIn("ancestry", n.evidence["request"])      # no source supplied: the pre-R92 record, unchanged
    def test_2_every_withheld_or_mismatched_case_is_held_before_both_effects_with_the_bytes_unchanged_and_unaffected_scope_still_works(self):
        for name, spec in CASES.items():
            want = spec[2]; f, c = feed_world("ML_FW_AUGMENTED"); g = base(declared="ML_FW_AUGMENTED", **copy.deepcopy(spec[0])); pin = AN.Pin.of(g); b = snap(f); out = code(consume, c, (g, pin))
            if want == AU: self.assertIsNone(out, name); self.assertEqual(c.effects(), (1, 1), name); continue
            self.assertTrue(out and "SIM_ML_CONSUME_ANCESTRY_HELD" in out, (name, out)); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}), name)
            ok = base(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])); self.assertIsNone(code(consume, c, (ok, AN.Pin.of(ok)))); self.assertEqual(c.effects(), (1, 1), name)      # the refused attempt held nothing collaterally
    def test_3_a_standalone_graph_cannot_feed_the_augmented_consumer(self):
        f, c = feed_world("ML_FW_AUGMENTED"); g = base(); out = code(consume, c, (g, AN.Pin.of(g))); self.assertTrue(out and "ANCESTRY_HELD:STANDALONE" in out, out); self.assertEqual(c.effects(), (0, 0))
    def test_4_a_standalone_feed_is_held_by_the_pre_existing_class_gate_whatever_the_ancestry_says(self):
        f, c = feed_world("ML_STANDALONE"); g = base(); self.assertEqual(code(consume, c, (g, AN.Pin.of(g))), "SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD"); self.assertEqual(c.effects(), (0, 0))
    def test_5_cold_and_retry_the_ancestry_is_part_of_the_frozen_request(self):
        f, c = feed_world("ML_FW_AUGMENTED"); g = base(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])); pin = AN.Pin.of(g); consume(c, (g, pin)); g2, c2 = cold(f); b = snap(g2)
        self.assertEqual(code(consume, c2, None), "SIM_ML_CONSUME_ANCESTRY_REQUIRED_FOR_THE_FROZEN_REQUEST_HELD")      # a retry that omits the ancestry source is not a replay
        other = base(declared="ML_FW_AUGMENTED", nodes=dict(FW, X=("DATASET", "d2")), edges=[("FWR", "FEAT", "FW_PREDICTIVE_EDGE", True)]); self.assertIn("ANCESTRY", code(consume, c2, (other, AN.Pin.of(other))) or "")      # a different graph: held
        self.assertEqual(changed(b, snap(g2)), {}); z = consume(c2, (g, pin)); self.assertEqual((z.replayed, c2.effects(), changed(b, snap(g2))), (True, (1, 1), {}))      # the exact retry replays with zero writes
    def test_6_removing_the_ancestry_check_lets_an_undeclared_fw_graph_through_so_the_test_can_fail(self):
        f, c = feed_world("ML_FW_AUGMENTED"); g = base(declared="ML_STANDALONE", **copy.deepcopy(CASES["undeclared_fw"][0])); self.assertIn("ANCESTRY_HELD", code(consume, c, (g, AN.Pin.of(g))) or ""); c._ancestry_check = lambda a: None; consume(c, (g, AN.Pin.of(g))); self.assertEqual(c.effects(), (1, 1))
if __name__ == "__main__": unittest.main()
