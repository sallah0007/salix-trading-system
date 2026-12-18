"""R97 item 10 (SIM; CODER_AUTHORED_EXECUTION; every identity SYNTHETIC; UNQUALIFIED; no real ancestry resolver, completeness witness, policy or authority is appointed). The Manager reproduced on R96 that (a) an edge Boolean 'False' (string) or 1 (int) was COERCED to true by `sim_ancestry._record`/`world_problem` while the raw
`closure.derive` rejects it; (b) removing the issuances only held, but `model_generation=None` AND `issuances=()`, or `('DS','GEN')` / `('GEN','MODEL')` with `issuances=(mg,)`, passed; (c) a MODEL node changed to FEATURE and an omitted GEN version passed on the ML-only route; (d) a STRICT provider with a learned basis passed a bad flag, a wrong pair and an OMITTED
ancestry. R97: `structure_problems` validates the EXACT Boolean before any coercion, node CLASSES and DIRECTION of the learned classes, that `mg` and every issuance is a real live MODEL->GENERATION link, and that the subject's OWN producing pair carries an issuance and node versions; the strict-run requirement is opt-in per composition
(`require_ancestry_when_strict`; the older optional demonstrations stay PARTIAL). LEGITIMATE upstream and mixed indirect ancestry is preserved (an issuance is required only for the subject's own producing pair: a named limit). The independent world/pin binding (R96) is separate from structural validity."""
import copy, unittest
from stage_a.candidate_s3a import sim_ml_feed as M, sim_ancestry as AN
from .test_r93_standalone import anc
from .test_r92_ancestry import feed_world, base as base92, CASES, consume as consume92
from .test_r95_mlfeed import code
from .r91_world import world, go, snap, changed
from .test_r92_provider import ledger_for, prov
def total(f): return sum(len(v) for v in f.images().values())
def repin(g): return g, AN.Pin.of(g)
def edit(g, fn):
    g = copy.deepcopy(g); fn(g); return g
def set_content(v):
    def f(g): g.edges = [(a, b, c, v) if c == "MODEL_GENERATION_INPUT_EDGE" else (a, b, c, d) for a, b, c, d in g.edges]
    return f
def issuances(v):
    def f(g): g.issuances = v
    return f
def mgset(mg, iss):
    def f(g): g.mg = mg; g.issuances = iss
    return f
BADS = {"string_False": set_content("False"), "string_True": set_content("True"), "int_1": set_content(1), "int_0": set_content(0), "none": set_content(None), "float": set_content(1.0)}
STRUCT = {"remove_issuances_only": (issuances(()), ("NO_ISSUANCE_FOR_THE_MODEL_GENERATION_PAIR",)), "mg_none_and_no_issuances": (mgset(None, ()), ("MODEL_GENERATION_PAIR_MISSING", "NO_ISSUANCE_FOR_THE_MODEL_GENERATION_PAIR")),
          "mg_ds_gen": (mgset(("DS", "GEN"), (("DS", "GEN"),)), ("MODEL_GENERATION_PAIR_NOT_A_LINK", "ISSUANCE_NOT_A_LINK")), "mg_gen_model": (mgset(("GEN", "MODEL"), (("GEN", "MODEL"),)), ("MODEL_GENERATION_PAIR_NOT_A_LINK", "ISSUANCE_NOT_A_LINK")),
          "model_is_a_feature": (lambda g: g.nodes.__setitem__("MODEL", ("FEATURE", "m1")), ("EDGE_ROLE_OR_DIRECTION",)), "gen_version_omitted": (lambda g: g.versions.pop("GEN"), ("PRODUCING_NODE_VERSION_MISSING",))}

class Classify(unittest.TestCase):
    def test_1_a_non_boolean_edge_flag_is_malformed_never_coerced_in_both_declarations(self):
        for declared in ("ML_STANDALONE", "ML_FW_AUGMENTED"):
            kw = copy.deepcopy(CASES["direct_fw"][0]) if declared == "ML_FW_AUGMENTED" else {}
            for name, fn in BADS.items():
                g = edit(base92(declared=declared, **kw), fn); cls, why, ev = AN.classify(g, AN.Pin.of(g)); self.assertEqual((cls, why), (AN.WITHHELD, ["EDGE_MALFORMED"]), (declared, name))
                self.assertEqual(AN.structure_problems(g), ["EDGE_MALFORMED"], name)
        g = edit(base92(), set_content(False)); self.assertEqual(AN.classify(g, AN.Pin.of(g))[0], AN.WITHHELD)      # the literal False was already held (the edge is not live: the pair is not a link)
    def test_2_the_issuance_and_role_cases_the_manager_passed_are_each_withheld_with_a_named_reason(self):
        for name, (fn, tags) in STRUCT.items():
            for declared, kw in (("ML_STANDALONE", {}), ("ML_FW_AUGMENTED", copy.deepcopy(CASES["direct_fw"][0]))):
                g = edit(base92(declared=declared, **kw), fn); cls, why, ev = AN.classify(g, AN.Pin.of(g)); self.assertEqual(cls, AN.WITHHELD, (name, declared)); self.assertTrue(set(tags) <= set(why), (name, declared, why))
    def test_3_legitimate_upstream_and_mixed_ancestry_is_preserved_and_the_removal_controls_can_fail(self):
        for name in ("neutral", "indirect_through_learned_parents", "mixed_ancestry", "direct_fw"):
            kw, want_st, want_au = CASES[name]
            for declared, want in (("ML_STANDALONE", want_st), ("ML_FW_AUGMENTED", want_au)):
                g = base92(declared=declared, **copy.deepcopy(kw)); self.assertEqual(AN.classify(g, AN.Pin.of(g))[0], want, (name, declared))
        g = edit(base92(), lambda g: (g.nodes.__setitem__("UP", ("DATASET", "d0")), g.edges.append(("UP", "DS", "DATASET_SOURCE_EDGE", True)))); self.assertEqual(AN.classify(g, AN.Pin.of(g))[0], AN.STANDALONE)      # upstream dataset lineage
        saved = AN.structure_problems
        try:
            AN.structure_problems = lambda g: []      # neutralised: the structural protection removed ALONE
            base_g = lambda fn: edit(base92(), fn)
            passed = sorted(n for n, (fn, _) in STRUCT.items() if AN.classify(base_g(fn), AN.Pin.of(base_g(fn)))[0] != AN.WITHHELD)
            self.assertEqual(passed, ["gen_version_omitted", "mg_ds_gen", "mg_gen_model", "mg_none_and_no_issuances", "model_is_a_feature"])      # exactly the Manager's R96 passes; remove_issuances_only is held by the older pair check (overlap, disclosed)
            self.assertEqual(sorted(n for n, fn in BADS.items() if AN.classify(base_g(fn), AN.Pin.of(base_g(fn)))[0] != AN.WITHHELD), ["float", "int_1", "string_False", "string_True"])      # the coerced flags
        finally: AN.structure_problems = saved
        g = edit(base92(), STRUCT["mg_ds_gen"][0]); self.assertEqual(AN.classify(g, AN.Pin.of(g))[0], AN.WITHHELD)      # restored

class Routes(unittest.TestCase):
    def test_4_ml_only_every_structural_defect_is_a_typed_hold_before_any_write_with_the_pin_re_derived(self):
        for name, fn in list(BADS.items()) + [(k, v[0]) for k, v in STRUCT.items()]:
            g, p = anc(); g = copy.deepcopy(g); fn(g); f = M.MlFeed.new(); b = total(f); c = code(f.run, ancestry=repin(g))
            self.assertTrue(c and "ANCESTRY" in c and "HELD" in c, (name, c)); self.assertEqual(total(f), b, name); self.assertEqual(f.images()["mlreceipt"], {}, name)
    def test_5_augmented_every_structural_defect_is_held_before_both_effects_and_the_valid_case_is_unchanged(self):
        f, c = feed_world("ML_FW_AUGMENTED"); g = base92(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])); self.assertIsNone(code(consume92, c, repin(g))); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))
        for name, fn in list(BADS.items()) + [(k, v[0]) for k, v in STRUCT.items()]:
            f, c = feed_world("ML_FW_AUGMENTED"); g = edit(base92(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])), fn); out = code(consume92, c, repin(g)); self.assertTrue(out and "HELD" in out, (name, out)); self.assertEqual(c.effects(), (0, 0), name)
    def test_6_a_strict_provider_run_requires_ancestry_when_the_integrated_flag_is_set_and_the_default_stays_partial(self):
        f, c = world(True); L, ver = ledger_for(c); c.require_ancestry_when_strict = True; b = snap(f); out = code(go, c, readback=prov(L, ver)); self.assertEqual(out, "SIM_ML_CONSUME_ANCESTRY_REQUIRED_FOR_A_STRICT_RUN_HELD"); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}))
        f, c = world(True); L, ver = ledger_for(c); z = go(c, readback=prov(L, ver)); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)))      # DEFAULT (optional demonstration): omitted ancestry still passes: LABELLED PARTIAL, not a claim
        f, c = world(True); L, ver = ledger_for(c); c.require_ancestry_when_strict = True; g = edit(base92(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])), BADS["string_False"]); out = code(consume92, c, repin(g), readback=prov(L, ver)); self.assertTrue(out and "HELD" in out, out); self.assertEqual(c.effects(), (0, 0))
    def test_7_a_changed_pin_or_an_omitted_graph_on_recovery_is_held_and_the_original_still_resumes(self):
        g, p = anc(); f = M.MlFeed.new(); f.run(ancestry=(g, p)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
        h = M.MlFeed.compose(copy.deepcopy(f.images())); b = total(h); bad = copy.deepcopy(g); BADS["int_1"](bad); self.assertTrue(code(h.resume, h.w.auth.evidence(), ancestry=repin(bad))); self.assertEqual(total(h), b)
        self.assertIsNotNone(code(h.resume, h.w.auth.evidence(), ancestry=None)); self.assertEqual(total(h), b); self.assertEqual(h.resume(h.w.auth.evidence(), ancestry=(g, p))["receive"], 0)
if __name__ == "__main__": unittest.main()
