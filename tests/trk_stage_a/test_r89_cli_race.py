"""R89 item 8 (SIM; CODER_AUTHORED_EXECUTION). BASELINE on R88 code BEFORE repair (Manager; reproduced here with the named barrier): two `resume` processes for the SAME source and OUT, the first paused just after the existence check, the second finishing, then the first released: BOTH exited 0 and wrote generation 1 into OUT (the last writer clobbered the first; only the last hash reopened). Repair: EXCLUSIVE publication (`O_CREAT|O_EXCL` claim in OUT before any write): one winner, a typed loser (`SIM_FEED_OUT_CLAIMED_HELD`) that writes nothing, a partial generation holds for every later process. The barrier seam `HOOKS` is a test seam inside the CLI function (in-process threads); the generation write itself is the same code a separate process runs."""
import contextlib, io, json, os, shutil, tempfile, threading, unittest
from stage_a.candidate_s3a import sim_feed as F, sim_authority as AU
def run_main(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = F.main(["x"] + argv)
    try: return rc, json.loads(buf.getvalue().strip().splitlines()[-1])
    except Exception: return rc, {}
class Race(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(); cls.d = os.path.join(cls.t, "run"); run_main(["run", cls.d])
        img = F.load_images(json.load(open(os.path.join(cls.d, "images.json")))); log = AU.DurableAuthority.read_log(F._mk(img["authority"])); cls.auth = (str(log[-1][0]["epoch"]), log[-1][1])
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.t, ignore_errors=True); F.HOOKS.clear()
    def race(self, src, point, order):
        out = os.path.join(tempfile.mkdtemp(dir=self.t), "OUT"); tr = json.load(open(os.path.join(src, "expected.json")))["witness_hash"]; res = {}; at, rel = threading.Event(), threading.Event()
        def hook():
            if threading.current_thread().name == "first": at.set(); rel.wait(20)
        F.HOOKS.clear(); F.HOOKS[point] = hook
        def go(name): res[name] = run_main(["resume", src, out, *self.auth, tr])
        a = threading.Thread(target=go, args=("first",), name="first"); b = threading.Thread(target=go, args=("second",), name="second"); a.start(); at.wait(20)
        if order == "second_finishes_first": b.start(); b.join(60); rel.set(); a.join(60)
        else: rel.set(); a.join(60); b.start(); b.join(60)
        F.HOOKS.clear(); return out, res
    def test_1_exactly_one_winner_a_typed_loser_and_the_winners_generation_is_intact_in_both_orders_from_both_cuts(self):
        for cut in ("cut_legFW_done", "cut_recorded"):
            src = os.path.join(self.d, cut)
            for point in ("after_out_check", "before_claim"):
                for order in ("second_finishes_first", "first_finishes_first"):
                    out, res = self.race(src, point, order); rcs = sorted(r[0] for r in res.values()); self.assertEqual(rcs, [0, 1], (cut, point, order, res))
                    win = [n for n, r in res.items() if r[0] == 0][0]; lose = [n for n, r in res.items() if r[0] == 1][0]; self.assertIn(res[lose][1].get("code"), ("SIM_FEED_OUT_CLAIMED_HELD", "SIM_FEED_OUT_EXISTS_HELD"), (cut, point, order, res))
                    rr, rd = run_main(["reopen", out, res[win][1]["witness_hash"]]); self.assertEqual((rr, rd["read_status"]), (0, "COMPLETE_VERIFIED"), (cut, point, order))      # the winner's own anchor reopens its own generation
    def test_2_a_partial_generation_holds_every_later_process_and_nothing_is_clobbered(self):
        src = os.path.join(self.d, "cut_recorded"); out = os.path.join(self.t, "partial"); os.makedirs(out); open(os.path.join(out, ".claim"), "w").write("crashed")
        rc, r = run_main(["resume", src, out, *self.auth]); self.assertEqual((rc, r["code"]), (1, "SIM_FEED_OUT_EXISTS_HELD")); self.assertEqual(os.listdir(out), [".claim"])
    def test_3_the_source_directory_is_never_modified_by_a_race(self):
        src = os.path.join(self.d, "cut_legFW_done"); before = {n: open(os.path.join(src, n), "rb").read() for n in os.listdir(src)}; self.race(src, "after_out_check", "second_finishes_first"); self.assertEqual({n: open(os.path.join(src, n), "rb").read() for n in os.listdir(src)}, before)
if __name__ == "__main__": unittest.main()
