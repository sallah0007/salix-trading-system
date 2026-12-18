"""R65/R66: strict-default Gateway tests give the same result in every command-line order (regression for the interleaved-package collection that skipped the conftest autouse fixture).
R66 negative control: a TEMPORARY COPY of the test tree (no fixed checkout file is written or deleted) in which the strict module keeps its ORIGINAL name (so the conftest STRICT marker applies) but loses its module-level fixture import. Both exact results are checked from the JUnit report: selected ALONE every test passes; selected INTERLEAVED exactly the settlement-route test fails with DID NOT RAISE Refusal and nothing else fails or errors. Collection errors, crashes and unrelated failures are rejected."""
import os, pathlib, shutil, subprocess, sys, tempfile, unittest
import xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[2]
STRICT = "tests/trk_stage_a/test_r56_step1_rev1_five_decisions.py"
OTHER = "tests/test_registration_atomicity.py"
PLAIN = "tests/trk_stage_a/test_r36_status_decoder.py"
TARGET = "test_without_the_settlement_route_a_fresh_governed_identity_holds_and_only_a_scoped_legacy_fixture_decides_as_before"
IMPORT = "from ._strict_default import strict_governed_default  # noqa: F401"
def run(cwd, args, junit=None, pythonpath=None):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1"); env["PYTHONPATH"] = os.pathsep.join(pythonpath or [str(cwd)])
    a = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *args] + (["--junitxml=" + str(junit)] if junit else [])
    return subprocess.run(a, cwd=str(cwd), capture_output=True, text=True, env=env, timeout=600)
def results(xml):
    out = {"pass": [], "fail": [], "error": [], "skip": []}
    for tc in ET.parse(xml).getroot().iter("testcase"):
        kids = {c.tag: c for c in tc}; tag = "error" if "error" in kids else "fail" if "failure" in kids else "skip" if "skipped" in kids else "pass"
        out[tag].append((tc.get("classname"), tc.get("name"), (kids.get("failure") if "failure" in kids else kids.get("error")).get("message") if tag in ("fail", "error") else ""))
    return out
class Order(unittest.TestCase):
    def test_alone_normal_and_interleaved_orders_all_pass(self):
        for order in ((STRICT,), (PLAIN, STRICT), (PLAIN, OTHER, STRICT), (OTHER, PLAIN, STRICT), (STRICT, OTHER, PLAIN), (PLAIN, OTHER, STRICT, PLAIN)):
            r = run(ROOT, order, pythonpath=[str(ROOT)]); self.assertEqual(r.returncode, 0, (order, r.stdout[-600:]))
    def test_without_the_module_fixture_only_the_interleaved_order_fails_and_exactly_there(self):
        src = (ROOT / STRICT).read_text(); self.assertIn(IMPORT, src)
        with tempfile.TemporaryDirectory(prefix="r66_order_") as td:
            tmp = pathlib.Path(td); shutil.copytree(ROOT / "tests", tmp / "tests", ignore=shutil.ignore_patterns("__pycache__", "*.pyc")); pp = [str(tmp), str(ROOT)]
            f = tmp / STRICT; self.assertEqual(f.name, "test_r56_step1_rev1_five_decisions.py"); self.assertTrue((tmp / "tests/trk_stage_a/conftest.py").is_file())
            # harness control: the UNMODIFIED copy passes in the interleaved order inside the temp tree
            ctl = run(tmp, (PLAIN, OTHER, STRICT), tmp / "ctl.xml", pp); self.assertEqual(ctl.returncode, 0, ctl.stdout[-500:]); c = results(tmp / "ctl.xml"); self.assertEqual((c["fail"], c["error"]), ([], [])); n_total = len(c["pass"]) + len(c["skip"])
            f.write_text(src.replace(IMPORT, "pass"))                                                  # only the temp copy is edited
            alone = run(tmp, (STRICT,), tmp / "alone.xml", pp); a = results(tmp / "alone.xml")
            self.assertEqual(alone.returncode, 0, alone.stdout[-500:]); self.assertEqual((a["fail"], a["error"]), ([], [])); self.assertTrue(any(TARGET == n for _, n, _ in a["pass"]))      # ALONE: passes (the conftest fixture applies)
            inter = run(tmp, (PLAIN, OTHER, STRICT), tmp / "inter.xml", pp); i = results(tmp / "inter.xml")
            self.assertEqual(inter.returncode, 1, inter.stdout[-500:]); self.assertEqual(i["error"], [])                                  # no collection error / crash / setup error
            self.assertEqual([n for _, n, _ in i["fail"]], [TARGET]); self.assertIn("DID NOT RAISE", i["fail"][0][2]); self.assertIn("Refusal", i["fail"][0][2])      # INTERLEAVED: exactly the named failure
            self.assertEqual(len(i["pass"]) + len(i["fail"]) + len(i["skip"]), n_total)                    # the same tests were collected as in the control
        self.assertFalse(tmp.exists())
        self.assertEqual((ROOT / STRICT).read_text(), src)                                                  # the checkout file was neither written nor deleted
if __name__ == "__main__": unittest.main()
