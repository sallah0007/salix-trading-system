"""R103 S3 trace claims (B14-B16 B21 B23 TR-07/11/13-15; SIM; CODER_AUTHORED_EXECUTION; NOT a Tracker readiness claim).
FOUND on R102 (Manager, reproduced: `test_r102_trace.in_process('connected', (M.SimFwMlConsume, '_put', testput))` with a `testput` that sets `cond=None` only for keys ending '/commit'): `tools/r102_trace.py` logged PUT on wrapper ENTRY, before delegation, and `guard_seen` never reset; one insertion condition was removed (Health rechecks 5 -> 4) and every flag and test_3 assertion still passed.
R103: `tools/r103_trace.py` records, for each effect put, the ATTEMPT (PUT), the OUTCOME (PUT_RESULT: CREATED / NOT_CREATED / REFUSED:<code>) and the exact READBACK (PUT_READBACK: EQUAL / DIFFERS / ABSENT), and pairs each effect with ITS OWN checks (`PAIR` lines): the window's guard counted from the last WINDOW_OPEN (never carried over), the Health re-decision and (augmented) Feed prerequisite counted INSIDE the put (the insertion condition). Zero effect puts is VACUOUS (EFFECT_PAIRING_ALL_OK False). The R101/R102 traces are preserved as dated snapshots (their tests tolerate only named relocations). NAMED LIMIT: the trace shows what ran in this process on SIM stores; it proves no production behaviour."""
import contextlib, importlib.util, io, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); EV = os.path.join(ROOT, "tools", "evidence")
def tool(*args, cold=False):
    cmd = [sys.executable, "-B", "-I", os.path.join(EV, "r103_cold_block_fw.py")] if cold else [sys.executable, "-B", os.path.join(ROOT, "tools", "r103_trace.py"), *args]
    return subprocess.run(cmd, cwd=ROOT, env={**os.environ, "PYTHONPATH": ROOT}, capture_output=True, text=True, check=True).stdout
def committed(name): return open(os.path.join(EV, name)).read()
def in_process(mode, *patches):
    spec = importlib.util.spec_from_file_location("r103_trace_ctl", os.path.join(ROOT, "tools", "r103_trace.py")); T = importlib.util.module_from_spec(spec); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]; spec.loader.exec_module(T)
    undo = []
    try:
        for obj, attr, new in patches: undo.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, new)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): T.order_main(mode)
        return buf.getvalue()
    finally:
        for obj, attr, real in reversed(undo): setattr(obj, attr, real)
def flags(t): return {l.split("\t")[0]: l.split("\t")[1] for l in t.splitlines() if l.startswith("EFFECT_")}
class Regenerated(unittest.TestCase):
    def test_1_every_committed_r103_evidence_file_is_the_current_runtime_byte_for_byte(self):
        for args, name in ((("connected",), "r103_connected_trace.tsv"), (("standalone",), "r103_standalone_trace.tsv"), (("order-connected",), "r103_connected_order.tsv"), (("order-standalone",), "r103_standalone_order.tsv")): self.assertEqual(tool(*args), committed(name), name)
        self.assertEqual(tool(cold=True), committed("r103_standalone_cold_order.tsv"), "cold")
    def test_2_each_effect_put_is_paired_with_its_own_outcome_readback_and_inside_checks(self):
        t = committed("r103_connected_order.tsv"); pairs = [l.split("\t") for l in t.splitlines() if l.startswith("PAIR\t")]
        self.assertEqual([p[3].rsplit("/", 1)[1] for p in pairs], ["desk", "prepared", "commit"]); self.assertTrue(all(p[-1] == "ok=True" and p[-2] == "readback=EQUAL" and p[-3] == "result=CREATED" for p in pairs))
        self.assertTrue(all(p[6] == "recheck_inside=1" and p[8] == "feed_inside=1" for p in pairs), "each put carries ITS OWN insertion condition")
        s = committed("r103_standalone_order.tsv"); self.assertIn("EFFECT_PAIRING_ALL_OK\tTrue", s); self.assertTrue(committed("r103_standalone_cold_order.tsv").rstrip().endswith("FW_MODULES_LOADED\t0"))
class Controls(unittest.TestCase):
    def test_3_the_manager_repro_one_condition_removed_for_the_commit_put_now_fails_the_pairing(self):
        from stage_a.candidate_s3a import sim_ml_composition as M
        real = M.SimFwMlConsume._put
        def testput(self, key, body, cond=None):
            if key.endswith("/commit") and getattr(self, "_effect_binding", None) is not None: cond = None
            return real(self, key, body, cond)
        t = in_process("connected", (M.SimFwMlConsume, "_put", testput)); f = flags(t)
        self.assertEqual(f["EFFECT_PAIRING_ALL_OK"], "False"); self.assertEqual(f["EFFECT_PUTS_GUARDED_BEFORE"], "False")
        bad = [l for l in t.splitlines() if l.startswith("PAIR\t") and l.endswith("ok=False")]; self.assertEqual(len(bad), 1); self.assertIn("/commit", bad[0]); self.assertIn("recheck_inside=0", bad[0])
    def test_4_zero_puts_a_guard_after_the_put_a_stale_guard_from_an_earlier_window_and_an_unreadable_put_do_not_pass(self):
        spec = importlib.util.spec_from_file_location("r103_trace_pair", os.path.join(ROOT, "tools", "r103_trace.py")); T = importlib.util.module_from_spec(spec); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]; spec.loader.exec_module(T)
        G, H, F = ("CALL", "sim_ml_standalone:_gate", "", ""), ("CALL", "sim_health_watch:recheck", "", ""), ("CALL", "sim_ml_composition:_feed_prerequisite", "", "")
        ok = [("WINDOW_OPEN", "sim_ancestry", "", "", 1), G + (1,), ("PUT", "standalone", "K", "d", 1), H + (1,), ("PUT_RESULT", "standalone", "K", "CREATED", 1), ("PUT_READBACK", "standalone", "K", "EQUAL", 1), ("WINDOW_CLOSE", "sim_ancestry", "", "", 1)]
        f = lambda rows: {l.split("\t")[0]: l.split("\t")[1] for l in T.pairing(rows) if l.startswith("EFFECT_")}
        self.assertEqual(f(ok)["EFFECT_PAIRING_ALL_OK"], "True")
        self.assertEqual(f([])["EFFECT_PAIRING_ALL_OK"], "False"); self.assertEqual(f([])["EFFECT_PUTS_NONZERO"], "False")
        late = [ok[0], ok[2], ok[1], ok[3], ok[4], ok[5], ok[6]]; self.assertEqual(f(late)["EFFECT_PAIRING_ALL_OK"], "False", "a guard after the attempt is not a guard before it")
        stale = [("WINDOW_OPEN", "sim_ancestry", "", "", 1), G + (1,), ("WINDOW_CLOSE", "sim_ancestry", "", "", 1)] + [("WINDOW_OPEN", "sim_ancestry", "", "", 1)] + ok[2:]; self.assertEqual(f(stale)["EFFECT_PAIRING_ALL_OK"], "False", "a guard of an earlier window never carries over")
        for res in ("NOT_CREATED:False", "REFUSED:SIM_X"): self.assertEqual(f(ok[:4] + [("PUT_RESULT", "standalone", "K", res, 1)] + ok[5:])["EFFECT_PAIRING_ALL_OK"], "False", res)
        self.assertEqual(f(ok[:5] + [("PUT_READBACK", "standalone", "K", "DIFFERS", 1)] + ok[6:])["EFFECT_PAIRING_ALL_OK"], "False")
        self.assertEqual(f(ok[:2] + [ok[2]] + ok[4:])["EFFECT_PAIRING_ALL_OK"], "False", "an attempt with no insertion condition inside it is unpaired")
    def test_5_removing_each_check_one_at_a_time_changes_the_regenerated_order_or_fails_the_pairing(self):
        from stage_a.candidate_s3a import sim_ml_composition as M, sim_health_watch as HW, sim_ancestry as AN
        base = committed("r103_connected_order.tsv")
        for patches in (((M.SimFwMlConsume, "_insertion_cond", lambda self, ev0: None),), ((M.SimFwMlConsume, "_feed_prerequisite", lambda self: None),), ((AN, "publication_window", lambda a: contextlib.nullcontext()),)):
            out = in_process("connected", *patches); self.assertNotEqual(out, base, patches[0][1])
        no_re = in_process("connected", (HW.HealthWatch, "recheck", lambda self, *a, **k: None)); self.assertNotEqual(no_re, base)
if __name__ == "__main__": unittest.main()
