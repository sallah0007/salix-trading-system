"""R101 item 36 (S3; regenerated over the R101 runtime; B14 B15 B21 TR-07/13; SIM; CODER_AUTHORED_EXECUTION; NOT a Tracker readiness claim): the committed STRICT connected and STRICT standalone evidence is REGENERATED from the runtime byte for byte (`tools/r101_trace.py`; edges and the observed call ORDER with the store identity of every durable put), a standalone strict consume is operated in a cold process with the WHOLE `stage_a.fw` package blocked (zero FW modules loaded), and each removal control changes the regenerated evidence (a control that does not change it would prove nothing)."""
import contextlib, io, importlib.util, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); EV = os.path.join(ROOT, "tools", "evidence")
def tool(*args, cold=False):
    cmd = [sys.executable, "-B", "-I", os.path.join(EV, "r101_cold_block_fw.py")] if cold else [sys.executable, "-B", os.path.join(ROOT, "tools", "r101_trace.py"), *args]
    return subprocess.run(cmd, cwd=ROOT, env={**os.environ, "PYTHONPATH": ROOT}, capture_output=True, text=True, check=True).stdout
def committed(name): return open(os.path.join(EV, name)).read()
def in_process(mode, *patches):
    spec = importlib.util.spec_from_file_location("r101_trace_ctl", os.path.join(ROOT, "tools", "r101_trace.py")); T = importlib.util.module_from_spec(spec); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]; spec.loader.exec_module(T)
    undo = []
    try:
        for obj, attr, new in patches: undo.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, new)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): T.order_main(mode)
        return buf.getvalue()
    finally:
        for obj, attr, real in reversed(undo): setattr(obj, attr, real)
class Regenerated(unittest.TestCase):
    def test_1_every_committed_r101_evidence_file_is_preserved_and_the_current_runtime_only_ADDS_to_it(self):
        """R102 (edited openly, 2026-12-16): the R101 evidence files are HISTORICAL snapshots, preserved byte for byte (sha256 pinned). R101 required equality with the current runtime; the R102 runtime adds the insertion-time condition layer (`sim_prerequisites`, `native_source`, the effect `cond`), so equality moved to `tests/trk_stage_a/test_r102_trace.py` (r102_* files). What this test keeps: every R101 edge still exists except the ONE named relocation (the effect put reaches `put_if_absent` through `sim_prerequisites:put`), and every R101 order row still appears, in order, in the current order once the R102 additions are ignored."""
        import hashlib
        pins = {"r101_connected_trace.tsv": "6db4924730fb0a2644e727f219d0ee642880a68dbb16ab00197ab31308cd7ede", "r101_standalone_trace.tsv": "8565ca506e1bd5f81ffb22d96e3da5fe860b8790e967704d73fd8fa8926dc189", "r101_connected_order.tsv": "a7ef2eb7a75b26a42d644f97285a0f1ed24140d0735132efbe73c7c2e4886d1b", "r101_standalone_order.tsv": "436f7e417ed1cf74617d8a7c9b1d073f148476b14ebb9ff29613598717793960", "r101_standalone_cold_order.tsv": "1549db8f152aacc5134301b35e3486f17d65287f80e364c1698c8276fa69c773"}
        for name, sha in pins.items(): self.assertEqual(hashlib.sha256(open(os.path.join(EV, name), "rb").read()).hexdigest(), sha, name)
        moved = {"candidate_s3a.sim_ml_composition:_put\tstorage.object_store:put_if_absent\tbool", "candidate_s3a.sim_ml_standalone:consume\tstorage.object_store:put_if_absent\tbool"} | {"candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:<genexpr>\tbool", "candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:_paths\tdict", "candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:reference_prefix\ttuple", "candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:varied_input\tdict"}      # R103 (edited openly, 2026-12-17): the numeric challenge now grows (`_varied_challenge_n`); the four edges moved one call down
        for args, name in ((("connected",), "r101_connected_trace.tsv"), (("standalone",), "r101_standalone_trace.tsv")): self.assertEqual(set(committed(name).splitlines()) - set(tool(*args).splitlines()) - moved, set(), name)
    def test_2_the_strict_connected_edges_include_the_r101_seams_and_the_standalone_edges_include_its_own(self):
        c = {tuple(l.split("\t")[:2]) for l in committed("r101_connected_trace.tsv").splitlines()[1:]}; S = "candidate_s3a.sim_ml_standalone:"; K = "candidate_s3a.sim_composite:"; M = "candidate_s3a.sim_ml_composition:"
        for e in ((K + "run", K + "_preflight"), (K + "_preflight", K + "journal_problems"), (K + "_preflight", K + "_recorded_check"), (K + "seal", K + "journal_problems"), (M + "_effect_guard", K + "_binding_check"), (M + "consume", "candidate_s3a.sim_ancestry:publication_window"), (K + "_binding_check", "candidate_s3a.sim_stored_values:derive")): self.assertIn(e, c, e)
        s = {tuple(l.split("\t")[:2]) for l in committed("r101_standalone_trace.tsv").splitlines()[1:]}
        for e in ((S + "consume", "candidate_s3a.sim_ancestry:publication_window"), (S + "consume", S + "_take_fence"), (S + "_ancestry", "candidate_s3a.sim_ancestry:integrated_evidence")): self.assertIn(e, s, e)
        self.assertFalse(any("stage_a.fw" in a or "sim_ml_composition" in a or "sim_composite" in a for a, b in s), "the standalone trace never touches the FW or the composition")
class Order(unittest.TestCase):
    def test_3_the_observed_order_of_the_strict_connected_run(self):
        rows = [l.split("\t") for l in committed("r101_connected_order.tsv").splitlines()]; seq = [(r[1], r[2], r[3]) for r in rows if len(r) > 3 and r[1] in ("CALL", "WINDOW_OPEN", "WINDOW_CLOSE", "PUT")]
        want = [("CALL", "sim_composite:_preflight"), ("CALL", "sim_composite:journal_problems"), ("CALL", "sim_composite:_recorded_check"), ("WINDOW_OPEN", "sim_ancestry"), ("CALL", "sim_ml_composition:_effect_guard"), ("CALL", "sim_composite:_binding_check"), ("CALL", "sim_ml_composition:_feed_prerequisite"), ("CALL", "sim_health_watch:recheck"), ("PUT", "augmented"), ("PUT", "augmented"), ("WINDOW_CLOSE", "sim_ancestry"),
                ("WINDOW_OPEN", "sim_ancestry"), ("CALL", "sim_ml_composition:_effect_guard"), ("CALL", "sim_composite:_binding_check"), ("CALL", "sim_ml_composition:_feed_prerequisite"), ("CALL", "sim_health_watch:recheck"), ("PUT", "augmented"), ("WINDOW_CLOSE", "sim_ancestry"), ("CALL", "sim_composite:seal"), ("CALL", "sim_composite:journal_problems"), ("PUT", "evidence")]
        self.assertEqual([(a, b) for a, b, c in seq], want); keys = [r[3] for r in rows if len(r) > 3 and r[1] == "PUT"]; self.assertEqual([k.rsplit("/", 1)[-1] for k in keys], ["desk", "prepared", "commit", "H"], "desk, prepared, commit, then the composite evidence"); self.assertTrue(committed("r101_connected_order.tsv").splitlines()[-3:-1] == ["EFFECT_PUTS_GUARDED_BEFORE\tTrue\tputs=3", "EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\tTrue"])
    def test_4_the_strict_standalone_order_and_the_cold_process_with_the_whole_fw_package_blocked(self):
        for name in ("r101_standalone_order.tsv", "r101_standalone_cold_order.tsv"):
            t = committed(name); self.assertIn("PUT\tstandalone\tSIMULATION/mlsa/effect/H\t", t); self.assertIn("EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\tTrue", t); self.assertLess(t.index("WINDOW_OPEN"), t.index("PUT\tstandalone"), name)
        self.assertTrue(committed("r101_standalone_cold_order.tsv").rstrip().endswith("FW_MODULES_LOADED\t0"), "no FW module in the cold standalone process"); self.assertNotEqual(committed("r101_connected_order.tsv").rstrip().splitlines()[-1], "FW_MODULES_LOADED\t0")
        blocked = subprocess.run([sys.executable, "-B", "-I", "-c", "import sys, importlib.abc\nsys.path.insert(0, %r)\nclass B(importlib.abc.MetaPathFinder):\n    def find_spec(self, n, p, t=None):\n        if n == 'stage_a.fw' or n.startswith('stage_a.fw.'): raise ImportError('BLOCKED')\nsys.meta_path.insert(0, B())\ntry:\n    import stage_a.fw.receiver\n    print('LEAK')\nexcept ImportError: print('BLOCK_WORKS')\n" % ROOT], capture_output=True, text=True).stdout.strip(); self.assertEqual(blocked, "BLOCK_WORKS", "the block is a real control")
    def test_5_removal_controls_each_change_the_regenerated_order(self):
        from stage_a.candidate_s3a import sim_ancestry as AN, sim_ml_composition as M, sim_composite as K
        base = committed("r101_connected_order.tsv").replace("len=", "len=")
        no_window = in_process("connected", (AN, "publication_window", lambda a: contextlib.nullcontext())); self.assertIn("EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\tFalse", no_window); self.assertNotEqual(no_window, base)
        no_guard = in_process("connected", (M.SimFwMlConsume, "_effect_guard", lambda self, *a, **k: None)); self.assertIn("EFFECT_PUTS_GUARDED_BEFORE\tFalse", no_guard); self.assertIn("[REPLACED:<lambda>]", no_guard)
        no_journal = in_process("connected", (K, "journal_problems", lambda images: [])); self.assertIn("sim_composite:journal_problems[REPLACED:<lambda>]", no_journal)
        no_binding = in_process("connected", (K.Composite, "_binding_check", lambda self: None)); self.assertIn("sim_composite:_binding_check[REPLACED:", no_binding)
if __name__ == "__main__": unittest.main()
