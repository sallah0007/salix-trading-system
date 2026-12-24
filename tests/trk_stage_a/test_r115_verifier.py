"""R115 item 6 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the cross-interpreter fingerprint check judges EVERY run. Six injections that the R114 test passed silently are each a problem here; real interpreters and one real failing child are also exercised."""
import os, stat, sys, tempfile, unittest
from . import r115_interp as I
H = "a" * 64; G = "b" * 64
def run(py="python3.13", i=0, rc=0, version="3.13", digest=H, raw=None): return dict(py=py, run=i, rc=rc, version=version, digest=digest, raw=raw or "")
OK = [run("python3.12", 0, version="3.12", digest=G), run("python3.12", 1, version="3.12", digest=G), run("python3.13", 0), run("python3.13", 1)]
class Judge(unittest.TestCase):
    def test_1_a_clean_set_has_no_problem(self): self.assertEqual(I.judge(OK), [])
    def test_2_six_injections_each_a_problem(self):
        inj = {
            "child exits 9 while the alias of the same interpreter succeeds": [run("python3.13", 0), run("python3.13", 1), run(sys.executable, 0, rc=9, version=None, digest=None), run(sys.executable, 1, rc=9, version=None, digest=None)],
            "one of two runs exits 9": OK[:3] + [run("python3.13", 1, rc=9, version=None, digest=None)],
            "exit 0 with empty or malformed output": OK[:3] + [run("python3.13", 1, version=None, digest=None, raw="")],
            "a digest that is not 64 hex": OK[:3] + [run("python3.13", 1, digest="zz")],
            "same version, two different digests (unstable)": OK[:3] + [run("python3.13", 1, digest=G)],
            "python3.12 alias is really 3.13": [run("python3.12", 0), run("python3.12", 1), run("python3.13", 0), run("python3.13", 1)],
        }
        for name, runs in inj.items(): self.assertNotEqual(I.judge(runs), [], name)
        self.assertTrue(any(p.startswith("EXIT:") for p in I.judge(inj["child exits 9 while the alias of the same interpreter succeeds"])))
    def test_3_the_cross_version_control_and_run_counts(self):
        same = [run("python3.12", 0, version="3.12"), run("python3.12", 1, version="3.12"), run("python3.13", 0), run("python3.13", 1)]; self.assertIn("CROSS_VERSION_CONTROL_FAILED:digests_equal_across_versions", I.judge(same))
        self.assertIn("TOO_FEW_RUNS:3.13", I.judge([run("python3.13", 0)])); self.assertEqual(I.judge([]), ["NO_RUNS"])
class Real(unittest.TestCase):
    def test_4_the_real_interpreters_agree_and_every_exit_code_is_zero(self):
        runs = I.collect(); self.assertEqual(I.judge(runs), [], runs); self.assertTrue(all(r["rc"] == 0 for r in runs)); self.assertTrue(all(len(r["digest"]) == 64 for r in runs)); self.assertIn("%d.%d" % sys.version_info[:2], {r["version"] for r in runs})
    def test_5_a_real_child_that_exits_nine_is_a_failure_not_a_skip(self):
        d = tempfile.mkdtemp(); fake = os.path.join(d, "python3.99"); open(fake, "w").write("#!/bin/sh\nexit 9\n"); os.chmod(fake, 0o755)
        runs = I.launch(fake) + I.launch(sys.executable); pr = I.judge(runs); self.assertTrue(any(x.startswith("EXIT:%s" % fake) for x in pr), pr); self.assertTrue(all(r["rc"] == 9 for r in runs if r["py"] == fake))
