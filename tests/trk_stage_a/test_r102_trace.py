"""R102 item 36 (S3; regenerated over the R102 runtime; B14-B16 B21 B23 TR-07/11/13-15; SIM; CODER_AUTHORED_EXECUTION; NOT a Tracker readiness claim): the committed STRICT connected and STRICT standalone evidence is REGENERATED from the runtime byte for byte (`tools/r102_trace.py`) and the observed ORDER shows the R102 insertion-time conditions running INSIDE the store call, immediately before each effect put (after the publication window opens, before the put). The R101 files are preserved (test_r101_trace)."""
import contextlib, io, importlib.util, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); EV = os.path.join(ROOT, "tools", "evidence")
def tool(*args, cold=False):
    cmd = [sys.executable, "-B", "-I", os.path.join(EV, "r102_cold_block_fw.py")] if cold else [sys.executable, "-B", os.path.join(ROOT, "tools", "r102_trace.py"), *args]
    return subprocess.run(cmd, cwd=ROOT, env={**os.environ, "PYTHONPATH": ROOT}, capture_output=True, text=True, check=True).stdout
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
    def test_1_every_committed_r102_evidence_file_is_the_current_runtime_byte_for_byte(self):
        for args, name in ((("connected",), "r102_connected_trace.tsv"), (("standalone",), "r102_standalone_trace.tsv"), (("order-connected",), "r102_connected_order.tsv"), (("order-standalone",), "r102_standalone_order.tsv")): self.assertEqual(tool(*args), committed(name), name)
        self.assertEqual(tool(cold=True), committed("r102_standalone_cold_order.tsv"), "cold")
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
