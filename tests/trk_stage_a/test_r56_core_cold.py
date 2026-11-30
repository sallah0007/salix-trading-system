"""R56: Tracker Core COLD reconstruction across SEPARATE OS processes over one FileObjectStore directory (the Core is a pure replay of its journal). Shared: ONLY the directory. Candidate/SIM; the Core's evidence stays caller-asserted (never qualified). Distinguishes an OS-worker restart from the same-process `TrackerCore(c1._j)` replays of test_r24_core."""
import json, os, pathlib, subprocess, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
def child(mode, d):
    r = subprocess.run([sys.executable, "-m", "tests.trk_stage_a.r56_core_child", str(d), mode], capture_output=True, text=True, cwd=str(ROOT), env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: raise AssertionError((r.stdout[-300:], r.stderr[-600:]))
class CoreCold(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name) / "s"; self.addCleanup(self.t.cleanup)
    def test_a_new_process_replays_the_same_core_state_and_the_old_writer_is_not_needed(self):
        a = child("write", self.d); self.assertTrue(a["ok"], a); b = child("read", self.d); self.assertTrue(b["ok"], b)
        self.assertEqual((b["again"], b["conflict"], b["state"]), ("IDEMPOTENT_REPEAT", "CONFLICT_QUARANTINED", a["state"]))                  # the observation, its payload identity and the verification came back from disk only
        self.assertNotEqual(b["state_unknown"], b["state"])                                                          # a subject never recorded is not healthy by default
    def test_a_replayed_core_is_the_same_on_a_second_cold_read_and_tampered_journal_bytes_refuse(self):
        child("write", self.d); r1 = child("read", self.d); r2 = child("read", self.d); self.assertEqual({k: r1[k] for k in ("state", "state_unknown")}, {k: r2[k] for k in ("state", "state_unknown")})
        t = child("tamper", self.d); self.assertEqual((t["ok"], t.get("exc")), (False, "IntegrityFailure"), t)                    # a flipped stored byte must not replay as the same healthy Core
    def test_an_empty_directory_is_an_empty_core_not_a_copy_of_another(self):
        child("write", self.d); other = pathlib.Path(self.t.name) / "o"; b = child("read", other); self.assertTrue(b["ok"], b); self.assertNotEqual(b["again"], "IDEMPOTENT_REPEAT")
