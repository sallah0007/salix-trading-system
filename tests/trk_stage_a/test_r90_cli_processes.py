"""R90 item E (SIM; CODER_AUTHORED_EXECUTION). REAL OS PROCESSES (subprocess; not threads) publishing into ONE destination. Each child runs `sim_feed.main(["x","resume",...])` through a tiny launcher that installs a named barrier (a file wait) or a hard crash (os._exit) at an existing HOOKS point; the launcher is test scaffolding and the CLI itself is unchanged. LIMITS: one machine/filesystem; O_EXCL atomicity on the host filesystem is assumed (not proven for network filesystems); a crash between claim and commit leaves a partial claim that holds every later process (by design: no auto-recovery, no clobber)."""
import json, os, shutil, subprocess, sys, tempfile, time, unittest
from stage_a.candidate_s3a import sim_feed as F, sim_authority as AU
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAUNCH = '''import os, sys, time, json
sys.path.insert(0, %r)
from stage_a.candidate_s3a import sim_feed as F
point, mode, flag = sys.argv[1], sys.argv[2], sys.argv[3]
def hook():
    if mode == "crash": os._exit(9)
    if mode == "wait":
        open(flag + ".at", "w").write("1"); t = time.time()
        while not os.path.exists(flag + ".go") and time.time() - t < 60: time.sleep(0.02)
if mode != "none": F.HOOKS[point] = hook
sys.exit(F.main(["x"] + sys.argv[4:]))
''' % ROOT
def start(t, point, mode, flag, *argv): return subprocess.Popen([sys.executable, "-B", "-c", LAUNCH, point, mode, flag, *argv], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
def last(p, timeout=120):
    o, e = p.communicate(timeout=timeout)
    try: return p.returncode, json.loads(o.strip().splitlines()[-1])
    except Exception: return p.returncode, {"stdout": o[-200:], "stderr": e[-300:]}
class Proc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(); cls.d = os.path.join(cls.t, "run"); p = start(cls.t, "x", "none", "x", "run", cls.d); assert last(p)[0] == 0
        img = F.load_images(json.load(open(os.path.join(cls.d, "images.json")))); log = AU.DurableAuthority.read_log(F._mk(img["authority"])); cls.auth = (str(log[-1][0]["epoch"]), log[-1][1])
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.t, ignore_errors=True)
    def src(self, cut): return os.path.join(self.d, cut)
    def tr(self, s): return json.load(open(os.path.join(s, "expected.json")))["witness_hash"]
    def snap(self, d): return {n: open(os.path.join(d, n), "rb").read() for n in sorted(os.listdir(d))} if os.path.isdir(d) else None
    def test_1_two_real_processes_one_destination_exactly_one_winner_no_clobber_in_both_orders(self):
        for cut in ("cut_legFW_done", "cut_recorded"):
            for order in ("late_first", "second_first"):
                s = self.src(cut); out = os.path.join(tempfile.mkdtemp(dir=self.t), "OUT"); flag = os.path.join(self.t, "f%s%s" % (cut, order)); args = ["resume", s, out, *self.auth, self.tr(s)]
                a = start(self.t, "before_claim", "wait", flag, *args)
                for _ in range(1500):
                    if os.path.exists(flag + ".at"): break
                    time.sleep(0.02)
                self.assertTrue(os.path.exists(flag + ".at"), "first child never reached the barrier")
                b = start(self.t, "before_claim", "none", flag, *args)
                if order == "second_first": rb = last(b); open(flag + ".go", "w").write("1"); ra = last(a)
                else: open(flag + ".go", "w").write("1"); ra = last(a); rb = last(b)
                rcs = sorted((ra[0], rb[0])); self.assertEqual(rcs, [0, 1], (cut, order, ra, rb)); winner = ra if ra[0] == 0 else rb; loser = rb if ra[0] == 0 else ra
                self.assertIn(loser[1].get("code"), ("SIM_FEED_OUT_CLAIMED_HELD", "SIM_FEED_OUT_EXISTS_HELD")); self.assertEqual(sorted(os.listdir(out)), [".claim", "expected.json", "images.json", "witness.json"])      # exactly one coherent generation, no tmp leftovers
                pid_witness = open(os.path.join(out, ".claim")).read(); self.assertTrue(pid_witness.endswith(":" + self.tr(s))); exp = json.load(open(os.path.join(out, "expected.json"))); self.assertEqual(exp["witness_hash"], winner[1]["witness_hash"])      # the files on disk are the WINNER's
                rr = last(start(self.t, "x", "none", "x", "reopen", out, winner[1]["witness_hash"])); self.assertEqual((rr[0], rr[1]["read_status"]), (0, "COMPLETE_VERIFIED"))
    def test_2_a_real_crash_after_the_claim_leaves_a_partial_claim_that_holds_every_later_process_and_clobbers_nothing(self):
        s = self.src("cut_recorded"); out = os.path.join(self.t, "CRASH"); args = ["resume", s, out, *self.auth, self.tr(s)]
        p = start(self.t, "after_claim", "crash", "x", *args); rc, _ = last(p); self.assertEqual(rc, 9); self.assertEqual(sorted(os.listdir(out)), [".claim"]); before = self.snap(out)      # a REAL hard exit after the claim write
        r1 = last(start(self.t, "x", "none", "x", *args)); r2 = last(start(self.t, "x", "none", "x", *args))
        for r in (r1, r2): self.assertEqual((r[0], r[1].get("code")), (1, "SIM_FEED_OUT_EXISTS_HELD"))
        self.assertEqual(self.snap(out), before)
    def test_3_a_process_killed_hard_before_the_claim_leaves_the_destination_unused_and_a_retry_succeeds(self):
        s = self.src("cut_recorded"); out = os.path.join(self.t, "KILLED"); args = ["resume", s, out, *self.auth, self.tr(s)]
        p = start(self.t, "before_claim", "crash", "x", *args); rc, _ = last(p); self.assertEqual(rc, 9); self.assertFalse(os.path.exists(os.path.join(out, ".claim")))
        self.assertEqual(sorted(os.listdir(out)) if os.path.isdir(out) else [], [])      # nothing partial
        r = last(start(self.t, "x", "none", "x", *args)); self.assertEqual(r[0], 0); self.assertEqual(sorted(os.listdir(out)), [".claim", "expected.json", "images.json", "witness.json"])
    def test_4_the_source_generation_is_byte_identical_after_every_process_outcome(self):
        s = self.src("cut_legFW_done"); b = self.snap(s); out = os.path.join(self.t, "SRC"); last(start(self.t, "x", "none", "x", "resume", s, out, *self.auth, self.tr(s))); self.assertEqual(self.snap(s), b)
    def test_5_a_destination_with_a_foreign_claim_is_not_overwritten_by_a_real_process_even_with_a_valid_authority(self):
        s = self.src("cut_recorded"); out = os.path.join(self.t, "FOREIGN"); os.makedirs(out); open(os.path.join(out, "images.json"), "w").write("{}"); b = self.snap(out)
        r = last(start(self.t, "x", "none", "x", "resume", s, out, *self.auth, self.tr(s))); self.assertEqual((r[0], r[1].get("code")), (1, "SIM_FEED_OUT_EXISTS_HELD")); self.assertEqual(self.snap(out), b)
if __name__ == "__main__": unittest.main()
