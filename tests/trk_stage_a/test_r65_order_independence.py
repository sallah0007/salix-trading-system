"""R65: strict-default Gateway tests give the same result in every command-line order (regression for the interleaved-package collection that skipped the conftest autouse fixture). The control proves the check can fail: running a strict module WITHOUT its module-level fixture, in the interleaved order, is detected."""
import pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
STRICT = "tests/trk_stage_a/test_r56_step1_rev1_five_decisions.py"
OTHER = "tests/test_registration_atomicity.py"
PLAIN = "tests/trk_stage_a/test_r36_status_decoder.py"
def run(*args, env_extra=None):
    import os
    env = dict(os.environ, **(env_extra or {})); env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *args], cwd=str(ROOT), capture_output=True, text=True, env=env)
class Order(unittest.TestCase):
    def test_alone_normal_and_interleaved_orders_all_pass(self):
        for order in ((STRICT,), (PLAIN, STRICT), (PLAIN, OTHER, STRICT), (OTHER, PLAIN, STRICT), (STRICT, OTHER, PLAIN), (PLAIN, OTHER, STRICT, PLAIN)):
            r = run(*order); self.assertEqual(r.returncode, 0, (order, r.stdout[-600:]))
    def test_without_the_module_fixture_the_interleaved_order_fails(self):
        """Negative control: the conftest fixture alone is NOT sufficient in the interleaved order (this is the defect); a copy of the strict module that drops the module-level fixture must fail there."""
        src = (ROOT / STRICT).read_text(); self.assertIn("strict_governed_default", src)
        tmp = ROOT / "tests/trk_stage_a/test_r65_tmp_nofixture_strict.py"
        try:
            tmp.write_text(src.replace("from ._strict_default import strict_governed_default  # noqa: F401", "pass"))
            r = run(PLAIN, OTHER, str(tmp.relative_to(ROOT))); self.assertNotEqual(r.returncode, 0, r.stdout[-400:])
        finally:
            if tmp.exists(): tmp.unlink()
if __name__ == "__main__": unittest.main()
