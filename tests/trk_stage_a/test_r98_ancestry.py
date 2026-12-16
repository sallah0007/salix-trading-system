"""R98 items 11 + 12 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False; every id synthetic).
Item 12: in STRICT INTEGRATED simulation (`strict_integrated = True`, opt-in; the older optional demonstrations are untouched) every applicable content-carrying learned link needs evidence, on BOTH the augmented path and the ML-only standalone path. The expected graph and pin are built here by a SEPARATE literal builder and carried (`origin="CARRIED"`); `Pin.of(candidate)` alone is refused.
Item 11: the ancestry source is re-read inside EVERY final read (fresh and prepared-retry), so a withdrawal or swap after any callback holds; a harmless detached-copy mutation is distinguished from loss of the authoritative evidence."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ancestry as AN, sim_ml_composition as M, sim_ml_standalone as S
from .r91_world import world, go, snap, changed
from .test_r92_provider import ledger_for, prov
from .test_r92_ancestry import base, CASES, bind, world_of
from .r97_connected import Connected
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
def expected(c, kind="direct", **o):
    """the INDEPENDENT builder: this world's literal graph written out node by node (it does not call base()/bind()); the pin is CARRIED from it"""
    w = world_of(c); s, gen, ds = w["subject"], w["generation"], w["dataset"]
    nodes = {s: ("FEATURE", w["version"]), "GEN": ("GENERATION", gen), "MODEL": ("MODEL", "m1"), "DS": ("DATASET", ds), "FWR": ("FW_RESULT", "f1")}
    edges = [("GEN", s, "LEARNED_DERIVED_MODEL_EDGE", True), ("MODEL", "GEN", "MODEL_GENERATION_INPUT_EDGE", True), ("DS", "MODEL", "DATASET_SOURCE_EDGE", True)]
    versions = {s: w["version"], "GEN": gen, "MODEL": "m1"}; iss = [("MODEL", "GEN")]
    if kind == "direct": edges.append(("FWR", s, "FW_PREDICTIVE_EDGE", True))
    if kind in ("indirect", "mixed"):
        nodes.update(G0=("GENERATION", "g0"), M0=("MODEL", "m0")); edges += [("FWR", "M0", "FW_PREDICTIVE_EDGE", True), ("M0", "G0", "MODEL_GENERATION_INPUT_EDGE", True), ("G0", "MODEL", "LEARNED_DERIVED_MODEL_EDGE", True)]
        versions.update(G0="g0", M0="m0"); iss.append(("M0", "G0"))
    if kind == "mixed": edges.append(("DS", s, "DATASET_SOURCE_EDGE", True))
    g = AN.Graph(s, nodes, edges, declared="ML_FW_AUGMENTED", issuances=iss, versions=versions, model_generation=("MODEL", "GEN"))
    for a, v in o.items(): setattr(g, a, v)
    return g, AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED")
def aug():
    f, c = world(True); c.strict_integrated = True; return f, c
def run(c, anc, **k):
    if type(anc) is tuple: anc = AN.AuthoritativeSource(*anc).get      # R100 item 14: a STRICT consumer needs a bound fenced source; the R98 fixtures carried a tuple (unfenced) which a strict run now refuses (see test_r100_strict)
    kw = dict(ancestry=anc); kw.update(k); return go(c, **kw)
class Independent(unittest.TestCase):
    def test_1_the_independent_builder_agrees_with_the_fixture_graph_for_the_direct_case(self):
        f, c = aug(); g, p = expected(c, "direct"); h = bind(c, base(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])))
        self.assertEqual(g.digest(), h.digest()); self.assertEqual(p.origin, "CARRIED"); self.assertEqual(AN.Pin.of(h).origin, "DERIVED_FROM_CANDIDATE")
    def test_2_fully_evidenced_direct_indirect_and_mixed_chains_pass_and_fw_taint_is_kept(self):
        for kind in ("direct", "indirect", "mixed"):
            f, c = aug(); g, p = expected(c, kind); self.assertEqual(AN.integrated_problems(g, p), [], kind)
            z = run(c, (g, p)); self.assertEqual((z.blockers, c.effects(), c.read()["status"]), ((), (1, 1), "VERIFIED"), kind)
            self.assertEqual(AN.classify(g, p)[0] if isinstance(AN.classify(g, p), tuple) else AN.classify(g, p), AN.AUGMENTED, kind)      # FW taint: reaches the subject through the learned parents
    def test_3_the_candidate_made_pin_alone_is_refused_before_any_write(self):
        f, c = aug(); g, _ = expected(c, "direct"); b = snap(f); out = code(run, c, (g, AN.Pin.of(g)))
        self.assertTrue(out and "ANCESTRY_INTEGRATED_HELD" in out and "PIN_NOT_INDEPENDENTLY_CARRIED" in out, out); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}))
        f2, c2 = world(True); self.assertFalse(c2.strict_integrated); g2, _ = expected(c2, "direct"); self.assertIsNone(code(run, c2, (g2, AN.Pin.of(g2))))      # the older optional demonstration is NOT flipped
class Negatives(unittest.TestCase):
    CASES_ = {
        "indirect_without_versions": lambda c: expected(c, "indirect", versions={"GEN": world_of(c)["generation"], "MODEL": "m1", world_of(c)["subject"]: world_of(c)["version"]}),
        "indirect_without_issuance": lambda c: expected(c, "indirect", issuances=(("MODEL", "GEN"),)),
        "unknown_node_kind": lambda c: expected(c, "direct", nodes=dict(expected(c)[0].nodes, X=("WIDGET", "x"))),
        "disconnected_node": lambda c: expected(c, "direct", nodes=dict(expected(c)[0].nodes, Z=("DATASET", "z"))),
        "mg_not_the_producing_pair": lambda c: expected(c, "direct", mg=("MODEL", "G0")),
        "issuance_without_learned_link": lambda c: expected(c, "direct", edges=[e for e in expected(c)[0].edges if e[2] != "LEARNED_DERIVED_MODEL_EDGE"]),
        "malformed_flag": lambda c: expected(c, "direct", edges=[e[:3] + ("yes",) if e[2] == "FW_PREDICTIVE_EDGE" else e for e in expected(c)[0].edges]),
        "generation_version_differs": lambda c: expected(c, "direct", versions={world_of(c)["subject"]: world_of(c)["version"], "GEN": "g2", "MODEL": "m1"}),
    }
    def test_1_each_negative_is_held_before_writes_on_the_augmented_path_with_the_bytes_unchanged(self):
        for name, mk in self.CASES_.items():
            f, c = aug(); g, p = mk(c); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); b = snap(f); out = code(run, c, (g, p))
            self.assertTrue(out and "ANCESTRY" in out, (name, out)); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}), name)
            g2, p2 = expected(c, "direct"); self.assertIsNone(code(run, c, (g2, p2)), name); self.assertEqual(c.effects(), (1, 1), name)      # nothing collateral was held
    def test_2_the_same_negatives_are_held_on_the_ml_only_standalone_path(self):
        from .test_r93_standalone import bound
        for name in ("indirect_without_versions", "indirect_without_issuance", "unknown_node_kind", "disconnected_node", "issuance_without_learned_link"):
            s = S.SimMlStandalone.new(); s.strict_integrated = True; g = bound(base()); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); self.assertEqual(AN.integrated_problems(g, p), [], "the clean standalone base passes")
            if name == "indirect_without_versions": g.nodes.update(G0=("GENERATION", "g0"), M0=("MODEL", "m0")); g.edges += [("M0", "G0", "MODEL_GENERATION_INPUT_EDGE", True), ("G0", "MODEL", "LEARNED_DERIVED_MODEL_EDGE", True)]
            if name == "indirect_without_issuance": g.nodes.update(G0=("GENERATION", "g0"), M0=("MODEL", "m0")); g.versions.update(G0="g0", M0="m0"); g.edges += [("M0", "G0", "MODEL_GENERATION_INPUT_EDGE", True), ("G0", "MODEL", "LEARNED_DERIVED_MODEL_EDGE", True)]
            if name == "unknown_node_kind": g.nodes["X"] = ("WIDGET", "x")
            if name == "disconnected_node": g.nodes["Z"] = ("DATASET", "z")
            if name == "issuance_without_learned_link": g.edges = [e for e in g.edges if e[2] != "LEARNED_DERIVED_MODEL_EDGE"]
            p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); out = code(s.consume, ancestry=AN.AuthoritativeSource(g, p).get); self.assertTrue(out and "SIM_MLSA_ANCESTRY" in out, (name, out)); self.assertEqual(len(S.SimMlStandalone.keys(s) if hasattr(S.SimMlStandalone, "keys") else [k for k in s.st._d if k.startswith(S.PFX)]), 0, name)
    def test_3_standalone_isolation_is_preserved_the_strict_standalone_path_runs_cold_with_the_whole_fw_package_blocked(self):
        from .test_r95_isolation import run as cold
        body = ("import stage_a.candidate_s3a.sim_ml_standalone as S, stage_a.candidate_s3a.sim_ancestry as AN\nF = '303132333435363738393a3b3c3d3e3f'\n"
                "g = AN.Graph(F, {F: ('FEATURE', '1'), 'GEN': ('GENERATION', 'GEN-STANDALONE-SYN'), 'MODEL': ('MODEL', 'm1'), 'DS': ('DATASET', 'D-a')}, [('GEN', F, 'LEARNED_DERIVED_MODEL_EDGE', True), ('MODEL', 'GEN', 'MODEL_GENERATION_INPUT_EDGE', True), ('DS', 'MODEL', 'DATASET_SOURCE_EDGE', True)], declared='ML_STANDALONE', issuances=[('MODEL', 'GEN')], versions={F: '1', 'GEN': 'GEN-STANDALONE-SYN', 'MODEL': 'm1'}, model_generation=('MODEL', 'GEN'))\n"
                "p = AN.Pin(g.digest(), F, g.versions, origin='CARRIED'); s = S.SimMlStandalone.new(); s.strict_integrated = True; a = s.consume(ancestry=AN.AuthoritativeSource(g, p).get)\n"
                "fw = sorted(m for m in sys.modules if m == 'stage_a.fw' or m.startswith('stage_a.fw.'))\nprint('STRICT_OPERATED', a['writes'], fw)\n")
        self.assertEqual(cold(body, ("stage_a.fw",)), "STRICT_OPERATED 1 []")
class Withdrawal(unittest.TestCase):
    """item 11: the check/use gap of a prepared retry (and of a fresh run)"""
    def test_1_a_withdrawal_inside_the_adoption_hook_holds_a_fresh_run(self):
        f, c = aug(); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p)      # R100 item 14: the fenced source (a strict consumer refuses a tuple); the withdrawal edits the SOURCE's evidence
        def hook(): g2, p2 = src.get(); g2.edges.clear(); src.replace(g2, p2)
        M.HOOKS["before_adopt"] = hook
        try: out = code(run, c, src.get)
        finally: M.HOOKS.clear()
        self.assertTrue(out and "ANCESTRY" in out, out); self.assertEqual(c.effects(), (0, 0))
    def test_2_a_withdrawal_or_swap_after_the_crash_holds_the_prepared_retry_and_a_restored_source_completes_once(self):
        for how in ("withdraw", "swap"):
            u = Connected(); M.HOOKS["after_consume"] = lambda: (_ for _ in ()).throw(RuntimeError("crash"))
            try:
                try: u.run()
                except RuntimeError: pass
            finally: M.HOOKS.clear()
            self.assertEqual(u.c.effects(), (0, 0)); g, p = u.graph()
            src = AN.AuthoritativeSource(g, p)
            def hook(how=how, src=src):
                g2, p2 = src.get()
                if how == "withdraw": g2.edges.clear()
                else: g2.versions["GEN"] = "swapped"
                src.replace(g2, p2)
            M.HOOKS["before_adopt"] = hook
            try: out = code(u.run, ancestry=src.get)
            finally: M.HOOKS.clear()
            self.assertTrue(out and "ANCESTRY" in out, (how, out)); self.assertEqual(u.c.effects(), (0, 0), how)
            ok = u.run(); self.assertEqual((ok.blockers, u.c.effects()), ((), (1, 1)), how); again = u.run(); self.assertEqual(u.c.effects(), (1, 1), how)      # exactly one effect after the resume; a replay adds none
    def test_3_a_detached_copy_mutation_is_harmless_but_loss_of_the_authoritative_evidence_holds(self):
        f, c = aug(); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p)
        g1, p1 = src.get(); g1.edges.clear(); g1.versions.clear()      # a caller mutating its own detached copy
        z = run(c, src.get); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)))
        f2, c2 = aug(); g2, p2 = expected(c2, "direct"); src2 = AN.AuthoritativeSource(g2, p2); M.HOOKS["before_adopt"] = src2.drop
        try: out = code(run, c2, src2.get)
        finally: M.HOOKS.clear()
        self.assertTrue(out and "SOURCE_LOST" in out, out); self.assertEqual(c2.effects(), (0, 0))
        f3, c3 = aug(); g3, p3 = expected(c3, "direct"); src3 = AN.AuthoritativeSource(g3, p3); sw, pw = expected(c3, "direct", versions={"x": "y"}); M.HOOKS["before_adopt"] = lambda: src3.replace(sw, pw)
        try: out = code(run, c3, src3.get)
        finally: M.HOOKS.clear()
        self.assertTrue(out and "ANCESTRY" in out, out); self.assertEqual(c3.effects(), (0, 0))
    def test_4_the_check_can_fail_freezing_the_first_ancestry_check_lets_the_withdrawal_through(self):
        f, c = aug(); g, p = expected(c, "direct"); keep = M.SimFwMlConsume._ancestry_check; first = []
        def frozen(self, a):
            if not first: first.append(keep(self, a))
            return first[0]      # DELIBERATE BREAK: later checks (the final-read revalidations) reuse the first answer
        M.SimFwMlConsume._ancestry_check = frozen; M.HOOKS["before_adopt"] = lambda: g.edges.clear()
        try: out = code(run, c, (g, p))
        finally: M.HOOKS.clear(); M.SimFwMlConsume._ancestry_check = keep
        self.assertIsNone(out); self.assertEqual(c.effects(), (1, 1))      # with the revalidation neutralised the withdrawn graph is USED, so test_1 / test_2 above can fail
if __name__ == "__main__": unittest.main()
