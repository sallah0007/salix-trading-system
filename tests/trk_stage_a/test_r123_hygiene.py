"""R123 L13 (SIM; CODER_AUTHORED_EXECUTION): repository hygiene. The root file `accept` (SQLite, 20480 bytes, tables `kv` and `inputs`, 2 kv rows, 0 inputs; first committed in 455eddc) was generated scratch from a worker run (DurableObjectStore schema; the exact command is INSUFFICIENT_EVIDENCE) and is removed and ignored; workers refuse a relative database path."""
import os, subprocess, unittest
from tests.trk_stage_a import r122_proc as P
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class Hygiene(unittest.TestCase):
    def test_1_no_tracked_sqlite_scratch_file_in_the_repository(self):
        try: files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
        except (OSError, subprocess.CalledProcessError): return
        bad = [f for f in files if f and os.path.exists(os.path.join(ROOT, f)) and open(os.path.join(ROOT, f), "rb").read(16) == b"SQLite format 3\x00"]
        self.assertEqual(bad, [])
    def test_2_a_worker_refuses_a_relative_database_path(self):
        with self.assertRaises(ValueError): P.open_store("accept", False)
        self.assertFalse(os.path.exists(os.path.join(os.getcwd(), "accept")))
if __name__ == "__main__": unittest.main()
