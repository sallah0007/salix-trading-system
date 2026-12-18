"""R114 item 9 (#restart74; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False): a stored principal final whose durable parent record is gone is held BEFORE any sibling effect (use / row / issue / receipt) for paired FW, paired ML and solo ML; the converse still completes; the same in a REAL fresh OS process (fsync'd bytes, os._exit in the cutting child); and a crash between the principal-final write and the parent write is a specific durable hold, never a fabricated parent."""
import copy, json, os, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.gateway import response_issue as RI
from stage_a.candidate_s3a import sim_recording as REC
from . import test_r112_recovery as R
from .test_r107_source import run, code, Stop
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOLD = 'SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD'
CASES = (('fw', 'legFW_done'), ('fw', None), ('ml', None))      # paired FW (after the FW leg), paired FW (after the whole FW cut), solo ML
def child(phase, k, label, d, *extra):
    env = {x: os.environ[x] for x in ("PATH", "HOME", "LANG") if x in os.environ}; env["PYTHONPATH"] = ROOT
    p = subprocess.run([sys.executable, "-B", "-m", "tests.trk_stage_a.r114_restart_child", phase, k, label or "-", d, *extra], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
    return p.returncode, [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")], p.stderr[-300:]

class InProcess(unittest.TestCase):
    def test_1_a_cleared_parent_store_holds_the_resume_before_any_sibling_effect(self):
        for k, lab in CASES:
            with R.legacy_off():
                env = R.Env(k)
                with env.active():
                    f, sp, box = R.cut(k, env, lab); env.store._d.clear(); g = R.reopen(k, env, box, env.sp())
                    img0, st0, led0 = copy.deepcopy(g.images()), dict(env.store._d), copy.deepcopy(g.r.ledger.op_get(g.op))
                    self.assertEqual(code(R.resume, g, k), HOLD, (k, lab))
                    self.assertEqual(g.images(), img0, "no store, row, issue, receipt or use changed anywhere (%s %s)" % (k, lab)); self.assertEqual(env.store._d, st0); self.assertEqual(g.r.ledger.op_get(g.op), led0)
                    self.assertNotEqual(g.read()['status'], 'COMPLETE_VERIFIED')
    def test_2_the_converse_with_the_parent_store_intact_still_completes(self):
        for k, lab in CASES:
            with R.legacy_off():
                env = R.Env(k)
                with env.active():
                    f, sp, box = R.cut(k, env, lab); g = R.reopen(k, env, box, env.sp()); self.assertIsNone(code(R.resume, g, k), (k, lab)); self.assertEqual(g.read()['status'], 'COMPLETE_VERIFIED', (k, lab))

class RealProcess(unittest.TestCase):
    def test_3_a_real_cut_with_os_exit_then_a_fresh_interpreter_holds_with_nothing_written_and_the_converse_completes(self):
        for k, lab in CASES:
            with tempfile.TemporaryDirectory() as d:
                rc, out, err = child("cut", k, lab, d); self.assertEqual(rc, 0, err); self.assertTrue(out and out[0]["cut"], (k, lab)); self.assertTrue(os.path.getsize(os.path.join(d, "box.pkl")) > 0 and os.path.getsize(os.path.join(d, "store.pkl")) > 0)
                rc, out, err = child("resume", k, lab, d, "clear"); self.assertEqual(rc, 0, err); o = out[-1]
                self.assertEqual((o["code"], o["images_unchanged"], o["store_before"], o["store_after"]), (HOLD, True, [], []), (k, lab)); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED")
                rc, out, err = child("resume", k, lab, d); self.assertEqual(rc, 0, err); o = out[-1]; self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), (k, lab))

class SettleCut(unittest.TestCase):
    """the crash lies INSIDE sp.settle after the principal final is durable and BEFORE the parent write"""
    def crash(self, k):
        real = RI.ResponseIssuer.issue
        def boom(self_, request_id, *a, **kw):
            if str(request_id).startswith('parent'): raise Stop()
            return real(self_, request_id, *a, **kw)
        RI.ResponseIssuer.issue = boom
        try:
            env = R.Env(k)
            with env.active():
                sp = env.sp(); f = env.adopt(R.v6(k, sp)); box = {}
                try: run(f, k)
                except Stop: pass
                finally: RI.ResponseIssuer.issue = real
                box['img'] = copy.deepcopy(f.images()); box['w'] = REC.HistoricalWitness.capture('W-settle', f.rec._astore, include_current=True)
                return env, sp, box
        finally: RI.ResponseIssuer.issue = real
    def test_4_a_crash_between_the_principal_final_and_the_parent_write_is_a_specific_hold_and_no_parent_is_fabricated(self):
        for k in ('fw', 'ml'):
            with R.legacy_off():
                env, sp, box = self.crash(k)
                with env.active():
                    self.assertFalse([x for x in env.store._d if 'parent' in x], "the cut happened before ANY parent was written (%s)" % k)
                    g = R.reopen(k, env, box, env.sp()); img0, st0 = copy.deepcopy(g.images()), dict(env.store._d)
                    self.assertEqual(code(R.resume, g, k), HOLD, k); self.assertEqual(g.images(), img0); self.assertEqual(env.store._d, st0, "nothing fabricated, nothing written"); self.assertNotEqual(g.read()['status'], 'COMPLETE_VERIFIED')
                    self.assertEqual(code(R.resume, g, k), HOLD, "the hold is stable on a repeat, not consumed")
    def test_5_the_issue_patch_is_restored(self):
        self.assertTrue(RI.ResponseIssuer.issue.__name__ == 'issue', "the monkeypatch of ResponseIssuer.issue was restored in finally")
