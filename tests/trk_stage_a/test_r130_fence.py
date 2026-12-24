"""R130 line 3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on 2f367b47: a second OS process appended Gold 109 against 104 between the last check and the durable put (paired: parentML written then held at the receipt; solo: standalone written and ML used, COMPLETE_VERIFIED). Root cause: the tick check was a precheck (`pe(k, "LEG")`, `_pre_effect_ticks`) outside the gateway writer; the in-writer live check (`SimIntent.commit_gate`) and the standalone put never read the journal; and nothing ordered an append of the depended-on instrument against the effect. Repair: the journal gives a per-instrument cross-process fence (advisory flock, no clock); the coordinator hold of a leg, of `_effect` and of the standalone put also takes it; the offers are re-verified FIELD BY FIELD inside it. Linearization (stated): a conflict that commits BEFORE the fence is taken holds the effect with zero writes; a conflict offered while it is held WAITS and lands after the effect (a later fact, ordered after it: later stages are held by the same check). An append of another instrument is never delayed."""
import os, subprocess, sys, tempfile, threading, time, unittest
from . import test_r129_intake as I
from .test_r129_intake import trial, J, KW, TICKS, tk, disp
from stage_a.candidate_s3a import sim_feed as F, sim_intent as SI, sim_ml_standalone as MS
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHILD = "import sys; from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T; j = T(sys.argv[1], create=False); print('READY', flush=True); print(j.append(sys.argv[2], int(sys.argv[3]), 1000, float(sys.argv[4]), 140.0, 100.0, 20.0, 2, False, volume=19, time_s=1, provider='P', server='SRVP', epoch='epP'), flush=True)"
def child(j, ins, seq, bid):
    env = dict(os.environ, PYTHONPATH=ROOT); p = subprocess.Popen([sys.executable, "-B", "-c", CHILD, j.path, ins, str(seq), str(bid)], cwd=ROOT, env=env, stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "READY"; return p
def done(p, timeout):
    """R132 item 7: ONE bounded reader. `child` has already consumed READY through the buffered text wrapper, and `communicate` reads the raw descriptor, so output the wrapper had already buffered (a child that finished before the parent read READY) was LOST and the row came back empty. Here the remaining output is read through the SAME wrapper in one thread, the wait is bounded by `timeout`, and a non-zero exit status is part of the returned text (never an empty string)."""
    box = []; t = threading.Thread(target=lambda: box.append(p.stdout.read()), daemon=True); t.start(); t.join(timeout)
    if t.is_alive(): return None
    try: rc = p.wait(timeout=10)
    except subprocess.TimeoutExpired: return None
    out = (box[0] if box else "").strip(); return out if rc == 0 else ("EXIT%d %s" % (rc, out)).strip()
class Race(unittest.TestCase):
    def test_1_a_conflict_offered_by_another_process_while_the_fence_is_held_waits_and_lands_after_the_effect_on_both_routes(self):
        for k, mode in (("fw", "gate"), ("ml", "gate"), ("ml", "standalone")):
            j = J(); seen = {}; real = F.Feed._tick_verify_effect
            def spy(self_):
                if getattr(self_._tj._TL, "held", None) and "p" not in seen:
                    seen["p"] = child(j, "XAUUSD", 1, 109.0); time.sleep(0.6); seen["blocked"] = seen["p"].poll() is None; seen["conflicts_inside"] = j.stats()["conflicts"]; seen["q"] = child(j, "EURUSD", 9, 1.3); seen["t0"] = time.monotonic(); seen["other"] = done(seen["q"], 90); seen["other_s"] = round(time.monotonic() - seen["t0"], 2)
                return real(self_)
            F.Feed._tick_verify_effect = spy
            try: o = trial(k, j)
            finally: F.Feed._tick_verify_effect = real
            self.assertTrue(seen.get("blocked"), (k, mode, "the append of the depended-on instrument waits while the effect holds the fence")); self.assertEqual(seen["conflicts_inside"], 0, (k, mode)); self.assertEqual((seen["other"] or "").split()[-1:], ["STORED"], ("an unrelated instrument is never delayed", seen["other"], seen.get("other_s")))
            self.assertEqual((done(seen["p"], 20) or "").split()[-1:], ["CONFLICT"], (k, mode, "it lands AFTER the effect as a recorded conflict")); self.assertEqual(j.stats()["conflicts"], 1)
    def test_2_a_conflict_committed_before_the_fence_holds_the_write_with_zero_physical_effect_on_both_routes(self):
        for k in ("fw", "ml"):
            j = J(); real = SI.SimIntent.before_effect; hit = []
            def late(self_, *a):
                r = real(self_, *a)
                if not hit: hit.append(1); j.append("XAUUSD", 1, 1000, 109.0, 140.0, 100.0, 20.0, 2, False, **KW)      # after every precheck, before the writer's own gate
                return r
            SI.SimIntent.before_effect = late
            try: o = trial(k, j)
            finally: SI.SimIntent.before_effect = real
            self.assertTrue(hit, k); self.assertIn("SIM_FEED_TICK_CAPTURE_HELD", o["code"] or "", (k, o["code"])); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", k); self.assertEqual((o["stages"], o["finals"]), ([], []), (k, "no dispatch, receipt, use or PARENT (the gateway final) was physically written"))
    def test_3_the_standalone_put_is_held_when_the_conflict_commits_just_before_its_guard(self):
        j = J(); real = MS.HOOKS.get("before_consume"); hit = []
        def inj():
            if not hit: hit.append(1); j.append("XAUUSD", 2, 1000, 131.0, 140.0, 100.0, 20.0, 2, False, **KW)      # in-process, outside the fence: committed BEFORE the standalone writer takes it
        MS.HOOKS["before_consume"] = inj
        try: o = trial("ml", j)
        finally:
            if real is None: MS.HOOKS.pop("before_consume", None)
            else: MS.HOOKS["before_consume"] = real
        self.assertTrue(hit); self.assertEqual((o["solo"], ("ML", "used") in o["stages"]), (0, False), "no standalone record and no use"); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED"); self.assertIn("SIM_FEED_TICK_CAPTURE_HELD", o["code"] or "")
    def test_5_at_the_standalone_put_a_second_process_waits_and_the_written_record_is_followed_by_a_held_use(self):
        j = J(); real = MS.HOOKS.get("before_write"); seen = {}
        def inj():
            if "p" not in seen: seen["p"] = child(j, "XAUUSD", 1, 109.0); time.sleep(0.6); seen["blocked"] = seen["p"].poll() is None; seen["inside"] = j.stats()["conflicts"]
        MS.HOOKS["before_write"] = inj
        try: o = trial("ml", j)
        finally:
            if real is None: MS.HOOKS.pop("before_write", None)
            else: MS.HOOKS["before_write"] = real
        self.assertTrue(seen["blocked"]); self.assertEqual(seen["inside"], 0); self.assertEqual((done(seen["p"], 20) or "").split()[-1:], ["CONFLICT"])
        self.assertEqual(o["solo"], 1, "justified at its own instant: the conflict was ordered after it"); self.assertEqual(j.stats()["conflicts"], 1)
    def test_4_the_fence_is_released_when_the_holder_dies_and_a_same_thread_append_is_refused_not_deadlocked(self):
        j = J()
        with j.fence({"XAUUSD"}):
            try: j.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW); got = None
            except Exception as e: got = getattr(e, "code", None)
            self.assertEqual(got, "SIM_TICK_JOURNAL_FENCED_BY_EFFECT_SAME_THREAD"); self.assertEqual(j.append("EURUSD", 1, 1000, 1.1, 140.0, 100.0, 20.0, 2, False, **KW), "STORED", "another instrument is free")
        code = "import os, sys; from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T; j = T(sys.argv[1], create=False); c = j.fence({'XAUUSD'}); c.__enter__(); print('HELD', flush=True); os._exit(0)"
        p = subprocess.Popen([sys.executable, "-B", "-c", code, j.path], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), stdout=subprocess.PIPE, text=True); self.assertEqual(p.stdout.readline().strip(), "HELD"); p.wait(10)
        t0 = time.monotonic(); self.assertEqual(j.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW), "STORED"); self.assertLess(time.monotonic() - t0, 5, "a dead holder never blocks: the OS released its lock")
if __name__ == "__main__": unittest.main()
