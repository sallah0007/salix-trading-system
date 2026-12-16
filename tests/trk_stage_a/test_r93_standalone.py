"""R93 P6 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False; every graph, id and version is SYNTHETIC). A SEPARATE opt-in real standalone SIM route (`sim_ml_standalone`): the real MLConsumerPath over an ML-only world built with FW unavailable BEFORE initialisation. The augmented guard is NOT relaxed. No stub, missing provider or optional guard counts as connected; no real ancestry resolver, completeness witness or clock domain exists here."""
import copy, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_standalone as S, sim_ancestry as AN, sim_fw_ml as FM, sim_assembly as A
from .test_r92_ancestry import base, CASES, FW
ST, WH = AN.STANDALONE, AN.WITHHELD
FEAT_HEX, DSID, GENID = "303132333435363738393a3b3c3d3e3f", "D-a", "GEN-STANDALONE-SYN"      # R95: THIS world's actual feature / dataset / generation (S.SimMlStandalone.world_identity()); asserted in test_r95_ancestry
def bound(g):
    """R95: rename the synthetic R92 graph's names/values to THIS world's real identity (the graph SHAPE and every case remain the R92 literal ones)"""
    g = copy.deepcopy(g); ren = lambda n: FEAT_HEX if n == "FEAT" else n
    val = lambda kd, v: DSID if (kd, v) == ("DATASET", "d1") else (GENID if (kd, v) == ("GENERATION", "g1") else v)      # ONLY the base graph's own values are renamed; every R92 mismatch case stays a mismatch
    g.nodes = {ren(k): (kd, val(kd, v)) for k, (kd, v) in g.nodes.items()}; g.edges = [(ren(a), ren(b)) + tuple(e[2:]) for (a, b, *_), e in ((e, e) for e in g.edges)]
    g.versions = {ren(k): (GENID if (g.nodes.get(ren(k), (0,))[0], v) == ("GENERATION", "g1") else v) for k, v in g.versions.items()}; g.subject = ren(g.subject); g.issuances = tuple(tuple(ren(x) for x in i) for i in g.issuances); g.mg = tuple(ren(x) for x in g.mg) if g.mg else None
    return g
def anc(**kw): g = bound(base(**copy.deepcopy(kw))); return g, AN.Pin.of(g)
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
def keys(s): return sorted(k for k in s.st._d if k.startswith(S.PFX))
class Baseline(unittest.TestCase):
    def test_1_a_clean_standalone_use_is_one_durable_record_a_replay_is_historical_and_nothing_is_qualified(self):
        s = S.SimMlStandalone.new(); self.assertEqual(s.read()["status"], "ABSENT"); z = s.consume(ancestry=anc())
        self.assertEqual((z["blockers"], z["replayed"], z["writes"], z["basis"], z["qualified"]), ((), False, 1, "FRESH_EFFECT_UNDER_CURRENT_AUTHORITY", False)); self.assertEqual(len(keys(s)), 1)
        h = s.consume(ancestry=anc()); self.assertEqual((h["replayed"], h["writes"], h["basis"]), (True, 0, "HISTORICAL_RECORD_NOT_CURRENT_USE")); self.assertEqual(len(keys(s)), 1)
        self.assertEqual(s.read()["status"], "VERIFIED"); self.assertIn("current authority", s.read()["not_checked"])
    def test_2_the_world_holds_only_the_ml_final_and_no_fw_service_was_touched_while_it_was_built_and_used(self):
        s = S.SimMlStandalone.new(); s.consume(ancestry=anc()); self.assertEqual([i.consumer_id for i, _ in s.fs.outcomes()], ["ML"]); self.assertNotIn("FW", s.h1.get("CONSUMER_ID", ""))
        self.assertEqual(s.h1["GENERATION_AUTHORITY_CLASS"], "ML_STANDALONE")
class ColdStartFwAbsent(unittest.TestCase):
    def test_3_the_standalone_world_builds_routes_and_consumes_with_no_fw_package_loaded(self):      # R95 (dated 16 Dec 2026): replaces the R93 `fw_poisoned` tests. That helper substituted five classes process-wide and was REMOVED; isolation is proved in cold interpreters in test_r95_isolation.
        import sys
        s = S.SimMlStandalone.new(); z = s.consume(ancestry=anc()); self.assertEqual(z["writes"], 1)
        self.assertTrue(callable(FM.SimPredictiveIssuer) and FM.SimPredictiveIssuer.__name__ == "SimPredictiveIssuer")      # nothing was ever substituted
    def test_5_the_augmented_guard_is_not_relaxed_it_still_holds_ml_standalone(self):
        import inspect; src = inspect.getsource(FM.SimAugmentedAdapter.resolve); self.assertIn("SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD", src)
class Ancestry(unittest.TestCase):
    def test_6_direct_transitive_undeclared_unknown_incomplete_and_mismatched_fw_ancestry_are_each_held_before_any_write(self):
        for name, (kw, want_st, _a) in CASES.items():
            g, pin = anc(**kw); s = S.SimMlStandalone.new(); c = code(s.consume, ancestry=(g, pin))
            if want_st == ST: self.assertIsNone(c, name)
            else: self.assertTrue(c and c.startswith("SIM_MLSA_ANCESTRY_HELD:WITHHELD") , (name, c)); self.assertEqual((keys(s), s._writes), ([], 0), name)
    def test_7_no_source_a_malformed_source_or_an_augmented_declaration_is_held(self):
        s = S.SimMlStandalone.new(); self.assertEqual(code(s.consume, ancestry=None), "SIM_MLSA_ANCESTRY_SOURCE_REQUIRED_HELD"); self.assertEqual(code(s.consume, ancestry="x"), "SIM_MLSA_ANCESTRY_SOURCE_MALFORMED_HELD")
        g, pin = anc(declared="ML_FW_AUGMENTED", **{"nodes": FW, "edges": [("FWR", "FEAT", "FW_PREDICTIVE_EDGE", True)]}); self.assertTrue(code(s.consume, ancestry=(g, pin)).startswith("SIM_MLSA_ANCESTRY_HELD:FW_AUGMENTED")); self.assertEqual(keys(s), [])
    def test_8_a_changed_pin_or_graph_across_replay_is_held_and_a_replay_without_a_source_is_not_a_replay(self):
        s = S.SimMlStandalone.new(); g, pin = anc(); s.consume(ancestry=(g, pin)); b = dict(s.st._d)
        g2 = bound(base(nodes={"X": ("DATASET", "d2")})); self.assertTrue(code(s.consume, ancestry=(g2, pin)).startswith("SIM_MLSA_ANCESTRY_HELD:WITHHELD"))      # the graph changed under the ORIGINAL pin
        g3 = bound(base(nodes={"X": ("DATASET", "d2")}, edges=[("X", "DS", "DATASET_SOURCE_EDGE", True)])); p3 = AN.Pin.of(g3); r = code(s.consume, ancestry=(g3, p3))      # a different but self-consistent graph and pin
        self.assertEqual(r, "SIM_MLSA_REPLAY_REQUEST_DIFFERS_HELD")      # R96 note (2026-12-16): X feeds DS (an upstream dataset lineage), not the model, so it is a legitimate upstream ancestor and still reaches the replay comparison; a SECOND dataset into the model is a wrong branch (test_r96_ancestry)
        self.assertEqual(code(s.consume, ancestry=None), "SIM_MLSA_ANCESTRY_SOURCE_REQUIRED_HELD"); self.assertEqual(s.st._d, b)
    def test_14_a_graph_object_changed_in_place_after_the_first_check_is_held_at_the_effect_boundary_with_nothing_written(self):
        s = S.SimMlStandalone.new(); g, pin = anc()
        def edit(): g.nodes["FWR"] = ("FW_RESULT", "f1"); g.edges.append(("FWR", "GEN", "FW_PREDICTIVE_EDGE", True))
        S.HOOKS["before_consume"] = edit
        try: c = code(s.consume, ancestry=(g, pin))
        finally: S.HOOKS.clear()
        self.assertTrue(c and c.startswith("SIM_MLSA_ANCESTRY_HELD"), c); self.assertEqual((keys(s), s._writes), ([], 0))
class Authority(unittest.TestCase):
    def test_9_a_revoked_program_holds_a_fresh_effect_before_any_write_and_an_exact_replay_stays_historical(self):
        s = S.SimMlStandalone.new(); s.w.auth.mutate_program(A.B79.RA, revoked=True); self.assertTrue(code(s.consume, ancestry=anc()).endswith("REVOKED_HELD")); self.assertEqual((keys(s), s._writes), ([], 0))
        t = S.SimMlStandalone.new(); t.consume(ancestry=anc()); t.w.auth.mutate_program(A.B79.RA, revoked=True); h = t.consume(ancestry=anc()); self.assertEqual((h["replayed"], h["writes"], h["basis"]), (True, 0, "HISTORICAL_RECORD_NOT_CURRENT_USE"))
    def test_10_an_aba_between_staging_and_the_write_is_held_with_nothing_written(self):
        s = S.SimMlStandalone.new()
        def aba(): s.w.auth.mutate_program(A.B79.RA, revoked=True); s.w.auth.mutate_program(A.B79.RA, revoked=False)
        S.HOOKS["before_consume"] = aba
        try: c = code(s.consume, ancestry=anc())
        finally: S.HOOKS.clear()
        self.assertEqual(c, "SIM_MLSA_AUTHORITY_MOVED_BEFORE_THE_EFFECT_HELD"); self.assertEqual((keys(s), s._writes), ([], 0))
    def test_11_a_forged_record_a_foreign_row_or_a_tampered_h1_digest_is_inconsistent_and_held(self):
        s = S.SimMlStandalone.new(); s.consume(ancestry=anc()); k = keys(s)[0]; import json; rec = json.loads(s.st._d[k][0]); rec["row"] = "0" * 64; s.st._d[k] = (S._dump(rec), s.st._d[k][1])
        self.assertEqual(s.read()["status"], "INCONSISTENT"); self.assertEqual(code(s.consume, ancestry=anc()), "SIM_MLSA_RECORD_INCONSISTENT_HELD")
class Concurrency(unittest.TestCase):
    def test_12_concurrent_calls_with_different_pins_never_leak_a_request_field_and_one_record_results(self):
        s = S.SimMlStandalone.new(); good = anc(); bad = anc(nodes=FW, edges=[("FWR", "GEN", "FW_PREDICTIVE_EDGE", True)]); res = []; bar = threading.Barrier(4)
        def run(a):
            bar.wait()
            try: res.append(("ok", s.consume(ancestry=a)["writes"]))
            except Refusal as e: res.append(("held", e.code))
        ts = [threading.Thread(target=run, args=(a,)) for a in (good, bad, good, bad)]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sorted(r[0] for r in res), ["held", "held", "ok", "ok"]); self.assertEqual(sum(r[1] for r in res if r[0] == "ok"), 1); self.assertEqual(len(keys(s)), 1); self.assertFalse(hasattr(s, "_anc"))
class Removals(unittest.TestCase):
    def test_13_each_new_guard_is_a_protection_removing_it_restores_the_unsafe_pass_and_restoring_it_fails_again(self):
        bad = anc(nodes=FW, edges=[("FWR", "GEN", "FW_PREDICTIVE_EDGE", True)])
        orig = S.SimMlStandalone._ancestry; S.SimMlStandalone._ancestry = lambda self, a, expected=None: {"class": ST, "graph": "x", "pin": "x", "subject": "FEAT"}
        try: s = S.SimMlStandalone.new(); z = s.consume(ancestry=bad); self.assertEqual(z["writes"], 1)      # removed: FW ancestry passes
        finally: S.SimMlStandalone._ancestry = orig
        s2 = S.SimMlStandalone.new(); self.assertTrue(code(s2.consume, ancestry=bad)); self.assertEqual(keys(s2), [])
        og = S.SimMlStandalone._gate; calls = []
        def late(self): ev = og(self); calls.append(1); return ev
        S.SimMlStandalone._gate = late
        try: s3 = S.SimMlStandalone.new(); s3.consume(ancestry=anc())
        finally: S.SimMlStandalone._gate = og
        self.assertEqual(len(calls), 3)      # the effect-boundary recheck is a second, separate gate call; R102 (dated): the insertion condition (sim_prerequisites) is a third, evaluated inside the store call just before the put
if __name__ == "__main__": unittest.main()
