"""R95 Checkpoint A (SIM; CODER_AUTHORED_EXECUTION; qualified False). STANDALONE ISOLATION from FW infrastructure, proved in SEPARATE cold interpreters (`python -B -I`, a MetaPathFinder that raises ImportError for the blocked packages BEFORE the first import). No runtime process-wide substitution is used anywhere.
DATED INVERSION (16 Dec 2026): R94 `ColdImportBarrier` pinned the failing chains ml/consumer_path:13 -> ml/receiver:11 -> fw.lanes and sim_assembly:16 -> tracker/composition:16 -> fw.receiver. R95 extracted the neutral `stage_a/shared/consumer_lanes.py` (source-preserved; `fw/lanes.py` re-exports the SAME objects) and made the FW-only imports lazy on the actual FW branches (composition.deliver, augmented_desk, sim_fw_ml). The expectation is therefore INVERTED here: the blocked cases now import and OPERATE; the R94 pinning tests were removed in the same change."""
import os, shutil, subprocess, sys, tempfile, unittest
ROOT = os.getcwd()
PRE = "import sys, importlib.abc\nsys.path.insert(0, %r)\nsys.path.insert(0, %r)\nsys.path.append(%r)\nBLOCK = %r\nclass B(importlib.abc.MetaPathFinder):\n    def find_spec(self, name, path, target=None):\n        if any(name == b or name.startswith(b + '.') for b in BLOCK): raise ImportError('BLOCKED_FW_ONLY:' + name)\nsys.meta_path.insert(0, B())\n"
def run(body, block=(), root=None):
    root = root or ROOT; src = PRE % (root, os.path.join(ROOT, "tests"), ROOT, list(block)) + body
    p = subprocess.run([sys.executable, "-B", "-I", "-c", src], capture_output=True, text=True, cwd=root); return (p.stdout.strip().splitlines() or [""])[-1] if p.returncode == 0 else "RC%d:%s" % (p.returncode, (p.stderr.strip().splitlines() or [""])[-1][:160])
IMPORT = "import stage_a.candidate_s3a.sim_ml_standalone as S\nprint('IMPORT_OK')\n"
OPERATE = ("import stage_a.candidate_s3a.sim_ml_standalone as S, stage_a.candidate_s3a.sim_ancestry as AN\n"
           "def anc():\n    g = AN.Graph('303132333435363738393a3b3c3d3e3f', {'303132333435363738393a3b3c3d3e3f': ('FEATURE', '1'), 'GEN': ('GENERATION', 'GEN-STANDALONE-SYN'), 'MODEL': ('MODEL', 'm1'), 'DS': ('DATASET', 'D-a')}, [('GEN', '303132333435363738393a3b3c3d3e3f', 'LEARNED_DERIVED_MODEL_EDGE', True), ('MODEL', 'GEN', 'MODEL_GENERATION_INPUT_EDGE', True), ('DS', 'MODEL', 'DATASET_SOURCE_EDGE', True)], declared='ML_STANDALONE', issuances=[('MODEL', 'GEN')], versions={'303132333435363738393a3b3c3d3e3f': '1', 'GEN': 'GEN-STANDALONE-SYN', 'MODEL': 'm1'}, model_generation=('MODEL', 'GEN'))\n    return g, AN.Pin.of(g)\n"
           "s = S.SimMlStandalone.new(); a = s.consume(ancestry=anc()); r = s.read(); b = s.consume(ancestry=anc())\n"
           "fw = sorted(m for m in sys.modules if m == 'stage_a.fw' or m.startswith('stage_a.fw.'))\nprint('OPERATED', a['writes'], r['status'], b['writes'], b['replayed'], fw)\n")
class Cold(unittest.TestCase):
    def test_1_control_imports_with_nothing_blocked(self): self.assertEqual(run(IMPORT), "IMPORT_OK")
    def test_2_inverted_the_standalone_module_imports_with_fw_lanes_fw_receiver_or_the_whole_fw_package_blocked(self):
        for blk in (("stage_a.fw.lanes",), ("stage_a.fw.receiver",), ("stage_a.fw",), ("stage_a.fw.lanes", "stage_a.fw.receiver", "stage_a.fw.return_lineage", "stage_a.fw.outcome_desk")): self.assertEqual(run(IMPORT, blk), "IMPORT_OK", blk)
    def test_3_the_world_builds_routes_consumes_reads_and_replays_cold_with_no_fw_module_ever_loaded(self):
        self.assertEqual(run(OPERATE, ("stage_a.fw",)), "OPERATED 1 VERIFIED 0 True []")
    def test_4_the_block_is_a_real_control_importing_an_fw_module_under_it_fails(self): self.assertTrue(run("import stage_a.fw.receiver\nprint('LEAK')\n", ("stage_a.fw",)).startswith("RC1:ImportError: BLOCKED_FW_ONLY:stage_a.fw"))
class Identity(unittest.TestCase):
    def test_5_the_compatibility_exports_are_the_same_objects_and_the_old_import_paths_still_work(self):
        self.assertEqual(run("from stage_a.fw import lanes as L\nfrom stage_a.shared import consumer_lanes as N\nfrom stage_a.ml import receiver as R\nfrom stage_a.tracker import health_wiring as HW\nprint(L.ConsumerManifest is N.ConsumerManifest, L.classify is N.classify, L.BASELINE == N.BASELINE, R.ConsumerManifest is N.ConsumerManifest, R.classify is N.classify, HW.LN is N)\n"), "True True True True True True")
    def test_6_positive_augmented_behaviour_with_the_dependencies_restored_loads_the_fw_branch_lazily_and_completes(self):
        self.assertEqual(run("from trk_stage_a import r91_world as W\nf, c = W.world(True)\nr = W.go(c)\nprint('AUGMENTED_DONE', 'stage_a.fw.receiver' in sys.modules)\n"), "AUGMENTED_DONE True")
class Removal(unittest.TestCase):
    def test_7_restoring_the_old_fw_import_in_a_scratch_copy_breaks_the_cold_import_so_the_test_can_fail(self):
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(ROOT, "stage_a"), os.path.join(tmp, "stage_a"), ignore=shutil.ignore_patterns("__pycache__"))
            p = os.path.join(tmp, "stage_a", "ml", "receiver.py"); s = open(p).read(); self.assertIn("from ..shared.consumer_lanes import", s)
            open(p, "w").write(s.replace("from ..shared.consumer_lanes import", "from ..fw.lanes import"))
            self.assertTrue(run(IMPORT, ("stage_a.fw.lanes",), root=tmp).startswith("RC1:ImportError: BLOCKED_FW_ONLY:stage_a.fw.lanes"))
            p = os.path.join(tmp, "stage_a", "tracker", "composition.py"); s = open(p).read()
            open(p, "w").write(s.replace("from ..gateway import contracts as G\n", "from ..gateway import contracts as G\nfrom ..fw import receiver as FWR\n", 1))
            self.assertTrue(run(IMPORT, ("stage_a.fw.receiver",), root=tmp).startswith("RC1:ImportError: BLOCKED_FW_ONLY:stage_a.fw"))
        finally: shutil.rmtree(tmp, ignore_errors=True)
class Concurrent(unittest.TestCase):
    """The Manager reproduction: two standalone starts overlapping while another user of the SAME interpreter runs the augmented path. R94 changed five FW symbols process-wide during and after the starts (fresh augmented world -> FW_SERVICE_UNAVAILABLE_FOR_STANDALONE; saved worlds CORRUPT/INCONSISTENT). R95: nothing is substituted, so identities, fresh success and the saved read are unchanged throughout."""
    def symbols(self):
        from stage_a.candidate_s3a import sim_fw_ml as FM, sim_ml_composition  # noqa: F401
        from stage_a.ml import augmented_desk as AD
        from stage_a.candidate_s3a.sim_fixtures import fx_r50_h1_augmented as A50
        return (FM.SimPredictiveIssuer, FM.SimAugmentedAdapter, FM.SimForecastDecisions, AD.AugmentedDesk, A50.FWML)
    def test_8_overlapping_standalone_starts_change_no_symbol_and_never_disturb_a_concurrent_augmented_world(self):
        import threading
        from . import r91_world as W
        from stage_a.candidate_s3a import sim_ml_standalone as S, sim_assembly as A
        from .test_r93_standalone import anc
        f, c = W.world(True); W.go(c); saved0 = f.read()["status"]; ids = self.symbols()
        gate, inside, errs, res = threading.Event(), [threading.Event(), threading.Event()], [], {}
        orig = A.RouteWorld.setUp; seen = {"n": 0}; lk = threading.Lock()
        def paused(self_):
            with lk: k = seen["n"]; seen["n"] += 1
            if k < 2: inside[k].set(); gate.wait(10)
            return orig(self_)
        A.RouteWorld.setUp = paused
        def start(k):
            try: s = S.SimMlStandalone.new(); res[k] = (s.consume(ancestry=anc())["writes"], s.read()["status"])
            except Exception as e: errs.append(repr(e))
        ts = [threading.Thread(target=start, args=(k,)) for k in (0, 1)]
        try:
            for t in ts: t.start()
            inside[0].wait(10); inside[1].wait(10)
            self.assertEqual(self.symbols(), ids)      # DURING both starts
            f2, c2 = W.world(True); W.go(c2); self.assertEqual(f2.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(f.read()["status"], saved0)
            gate.set()
            for t in ts: t.join(60)
        finally: A.RouteWorld.setUp = orig; gate.set()
        self.assertEqual(errs, []); self.assertEqual(sorted(res.values()), [(1, "VERIFIED"), (1, "VERIFIED")]); self.assertEqual(self.symbols(), ids)      # AFTER
        f3, c3 = W.world(True); W.go(c3); self.assertEqual((f.read()["status"], f3.read()["status"]), (saved0, "COMPLETE_VERIFIED"))
if __name__ == "__main__": unittest.main()
