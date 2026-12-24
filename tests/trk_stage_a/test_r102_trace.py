"""R102 item 36 (S3; regenerated over the R102 runtime; B14-B16 B21 B23 TR-07/11/13-15; SIM; CODER_AUTHORED_EXECUTION; NOT a Tracker readiness claim): the committed STRICT connected and STRICT standalone evidence is REGENERATED from the runtime byte for byte (`tools/r102_trace.py`) and the observed ORDER shows the R102 insertion-time conditions running INSIDE the store call, immediately before each effect put (after the publication window opens, before the put). The R101 files are preserved (test_r101_trace)."""
import contextlib, io, importlib.util, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); EV = os.path.join(ROOT, "tools", "evidence")
def tool(*args, cold=False):
    cmd = [sys.executable, "-B", "-I", os.path.join(EV, "r102_cold_block_fw.py")] if cold else [sys.executable, "-B", os.path.join(ROOT, "tools", "r102_trace.py"), *args]
    return subprocess.run(cmd, cwd=ROOT, env={**os.environ, "PYTHONPATH": ROOT}, capture_output=True, text=True, check=True).stdout
def tool103(*args): return subprocess.run([sys.executable, "-B", os.path.join(ROOT, "tools", "r103_trace.py"), *args], cwd=ROOT, env={**os.environ, "PYTHONPATH": ROOT}, capture_output=True, text=True, check=True).stdout
def committed(name): return open(os.path.join(EV, name)).read()
def in_process(mode, *patches):
    spec = importlib.util.spec_from_file_location("r102_trace_ctl", os.path.join(ROOT, "tools", "r102_trace.py")); T = importlib.util.module_from_spec(spec); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]; spec.loader.exec_module(T)
    undo = []
    try:
        for obj, attr, new in patches: undo.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, new)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): T.order_main(mode)
        return buf.getvalue()
    finally:
        for obj, attr, real in reversed(undo): setattr(obj, attr, real)
class Regenerated(unittest.TestCase):
    def test_1_every_committed_r102_evidence_file_is_preserved_and_the_current_runtime_only_ADDS_to_it(self):
        """R103 (edited openly, 2026-12-17): the R102 evidence files are HISTORICAL snapshots, preserved byte for byte (sha256 pinned). R102 required byte equality with the current runtime; the R103 runtime adds per-effect PUT_RESULT / PUT_READBACK lines to the ORDER trace and moves four numeric edges (the independent challenge now grows), so equality moved to `tests/trk_stage_a/test_r103_trace.py` (r103_* files). Previous purpose kept: every R102 call EDGE still exists in the current runtime (except the named relocation), and every R102 ORDER line (CALL / WINDOW / PUT) is still present in order in the current order trace."""
        import hashlib
        pins = {'r102_connected_trace.tsv': 'c879de085060f3a494281ed9e0ac1a28a5cbf5df9992c0d60e809f44ec395b11', 'r102_standalone_trace.tsv': '221908e1d07a05aef24ffae316978c081b7b74874595af688c77c88948ec6d5c', 'r102_connected_order.tsv': '1df940c94c055c52065a9841dfa0468068dadd0982e01ab25c92d4e4cf1d4823', 'r102_standalone_order.tsv': '76b090cd169cafd04592bdbc8627312247a4c27dec0572590f1c80e0ad207d79', 'r102_standalone_cold_order.tsv': '682861308f2398f47648043767a2a49217e629616847d040e3ab661073d2bcaf'}
        for name, sha in pins.items(): self.assertEqual(hashlib.sha256(open(os.path.join(EV, name), "rb").read()).hexdigest(), sha, name)
        moved = {"candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:<genexpr>\tbool", "candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:_paths\tdict", "candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:reference_prefix\ttuple", "candidate_s3a.sim_numeric:_varied_challenge\tcandidate_s3a.sim_numeric:varied_input\tdict"}
        for args, name in ((("connected",), "r102_connected_trace.tsv"), (("standalone",), "r102_standalone_trace.tsv")): self.assertEqual(set(committed(name).splitlines()) - set(tool103(*args).splitlines()) - moved, set(), name)
        for kind in ("connected", "standalone"):
            old = [l.split("\t")[1:5] for l in committed("r102_%s_order.tsv" % kind).splitlines() if l[:3].isdigit() and not l.split("\t")[1].startswith("PUT_")]; new = [l.split("\t")[1:5] for l in tool103("order-" + kind).splitlines() if l[:3].isdigit() and not l.split("\t")[1].startswith("PUT_")]
            self.assertEqual([(a, b, c) for a, b, c, d in old if a != "PUT"], [(a, b, c) for a, b, c, d in new if a != "PUT"], kind + ": the CALL / WINDOW order of R102 is unchanged")
    def test_2_the_new_edges_exist_and_the_put_goes_through_the_condition_layer(self):
        c = {tuple(l.split("\t")[:2]) for l in committed("r102_connected_trace.tsv").splitlines()[1:]}; M = "candidate_s3a.sim_ml_composition:"; Q = "candidate_s3a.sim_prerequisites:"; A = "candidate_s3a.sim_ancestry:"
        for e in ((M + "consume", M + "_insertion_cond"), (M + "_put", Q + "put"), (Q + "put", M + "cond"), (Q + "put", "storage.object_store:put_if_absent"), (A + "require_exclusion", A + "native_source")): self.assertIn(e, c, e)
        self.assertNotIn((M + "_put", "storage.object_store:put_if_absent"), c, "the effect put is never reached around the layer")
        s = {tuple(l.split("\t")[:2]) for l in committed("r102_standalone_trace.tsv").splitlines()[1:]}; self.assertIn(("candidate_s3a.sim_ml_standalone:consume", Q + "put"), s); self.assertFalse(any("stage_a.fw" in a or "sim_ml_composition" in a or "sim_composite" in a for a, b in s), "the standalone trace never touches the FW or the composition")
class Order(unittest.TestCase):
    def test_3_the_conditions_run_inside_the_window_immediately_before_each_effect_put(self):
        rows = [l.split("\t") for l in committed("r102_connected_order.tsv").splitlines() if len(l.split("\t")) > 3]; seq = [(r[1], r[2]) for r in rows if r[1] in ("CALL", "WINDOW_OPEN", "WINDOW_CLOSE", "PUT")]
        for i, (k, n) in enumerate(seq):
            if k == "PUT" and n == "augmented": self.assertEqual([x for x in seq[i - 3:i]], [("CALL", "sim_composite:_binding_check"), ("CALL", "sim_ml_composition:_feed_prerequisite"), ("CALL", "sim_health_watch:recheck")], i)
        self.assertIn("EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\tTrue", committed("r102_connected_order.tsv"))
    def test_4_standalone_and_the_cold_process_with_the_fw_blocked(self):
        for name in ("r102_standalone_order.tsv", "r102_standalone_cold_order.tsv"):
            t = committed(name); self.assertIn("PUT\tstandalone\tSIMULATION/mlsa/effect/H\t", t); self.assertIn("EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\tTrue", t); self.assertLess(t.index("WINDOW_OPEN"), t.index("PUT\tstandalone"), name)
        self.assertTrue(committed("r102_standalone_cold_order.tsv").rstrip().endswith("FW_MODULES_LOADED\t0"))
    def test_5_removal_controls_each_change_the_regenerated_order(self):
        from stage_a.candidate_s3a import sim_ancestry as AN, sim_ml_composition as M
        base = committed("r102_connected_order.tsv")
        no_cond = in_process("connected", (M.SimFwMlConsume, "_insertion_cond", lambda self, ev0: None)); self.assertNotEqual(no_cond, base)
        no_window = in_process("connected", (AN, "publication_window", lambda a: contextlib.nullcontext())); self.assertIn("EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\tFalse", no_window)
if __name__ == "__main__": unittest.main()
