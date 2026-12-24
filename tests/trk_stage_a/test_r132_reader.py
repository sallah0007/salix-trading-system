"""R132 item 7 (SIM test infrastructure; CODER_AUTHORED_EXECUTION; `qualified` False): Race.test_1 FLAKE reproduced deterministically by TB74: when the child finishes BEFORE the parent's `readline` returns READY, the text wrapper has already buffered the child's result and `communicate()` (which reads the raw descriptor) returns an EMPTY string. The fix is a single bounded reader through the same wrapper with the exit status checked. This file reproduces the loss with the OLD reader as a control and proves the new reader keeps the value, reports a non-zero exit and still honours the timeout."""
import subprocess, sys, time, unittest
from .test_r130_fence import done
CODE = "import sys; print('READY', flush=True); print('EURUSD seq9 bid1.3 STORED', flush=True); sys.exit(int(sys.argv[1]))"
def spawn(rc, settle=1.0):
    p = subprocess.Popen([sys.executable, "-B", "-c", CODE, str(rc)], stdout=subprocess.PIPE, text=True); time.sleep(settle)      # FORCE the child to finish before the parent reads READY
    assert p.stdout.readline().strip() == "READY"; return p
def old_done(p, timeout):
    try: return p.communicate(timeout=timeout)[0].strip()
    except subprocess.TimeoutExpired: return None
class Reader(unittest.TestCase):
    def test_1_control_the_old_reader_loses_the_buffered_result_when_the_child_finished_first(self):
        self.assertEqual(old_done(spawn(0), 15), "")      # the reproduced defect (empty row)
    def test_2_the_single_bounded_reader_keeps_the_value_and_the_exit_status_is_checked(self):
        self.assertEqual(done(spawn(0), 15), "EURUSD seq9 bid1.3 STORED"); self.assertEqual(done(spawn(9), 15), "EXIT9 EURUSD seq9 bid1.3 STORED")
    def test_3_a_child_that_has_not_finished_is_read_after_it_does_and_a_hung_child_times_out_to_none(self):
        p = subprocess.Popen([sys.executable, "-B", "-c", "import time,sys; print('READY', flush=True); time.sleep(1.5); print('LATE', flush=True)"], stdout=subprocess.PIPE, text=True); self.assertEqual(p.stdout.readline().strip(), "READY"); self.assertEqual(done(p, 30), "LATE")
        q = subprocess.Popen([sys.executable, "-B", "-c", "import time; print('READY', flush=True); time.sleep(60)"], stdout=subprocess.PIPE, text=True); self.assertEqual(q.stdout.readline().strip(), "READY")
        try: self.assertIsNone(done(q, 1))
        finally: q.kill(); q.wait()
if __name__ == "__main__": unittest.main()
