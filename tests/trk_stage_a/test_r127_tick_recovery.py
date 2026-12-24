"""R127 item 3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Counterexamples reproduced on bf9c92c3: (a) append('XAUUSD',1,1000,102,103,102,1.0) then re-appending the fields READ BACK (102.0 ...) returned CONFLICT because the identity hashed JSON-typed numbers while the column coerces to REAL; (b) a backup with bid 102->109, time 1000->5000, volume 1->999 or flags 0->7 kept the same digest and the original retry said RETRY; (c) text ' 1', NaN, bool, infinite volume, negative flags, string backfill and 2**62 times were stored or accepted. Repair: one lossless identity (float.hex of the finite float), typed holds before writes, digest and every read recomputed from the actual fields, a trusted prior manifest, and a bounded time range. Synthetic sequences do not prove real coverage; no broker/rights/volume authority."""
import os, sqlite3, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a.sim_tick_journal import TickJournal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def J(): return TickJournal(os.path.join(tempfile.mkdtemp(), "t.db"))
def code(f, *a):
    try: f(*a); return None
    except Refusal as e: return e.code
class Recovery(unittest.TestCase):
    def test_1_int_float_and_read_back_fields_are_one_event_and_a_changed_field_is_a_conflict(self):
        j = J(); self.assertEqual(j.append("XAUUSD", 1, 1000, 102, 103, 102, 1.0), "STORED"); r = j.ticks("XAUUSD")[0]
        self.assertIs(r["backfill"], False)
        self.assertEqual(j.append("XAUUSD", 1, 1000, r["bid"], r["ask"], r["last"], r["volume_real"], r["flags"], r["backfill"]), "RETRY")
        self.assertEqual(j.append("XAUUSD", 1, 1000, 102.0, 103.0, 102.0, 1), "RETRY"); self.assertEqual(j.append("XAUUSD", 1, 1000, 102.5, 103, 102, 1.0), "CONFLICT")
        self.assertEqual(j.append("XAUUSD", 1, 1000, 102, 103, 102, 1.0, 0, True), "RETRY", "a backfill-only change is the same event"); self.assertEqual(j.stats()["provenance_differs"], 1); self.assertFalse(j.ticks("XAUUSD")[0]["backfill"], "the first capture provenance stays")
    def test_2_the_retry_and_conflict_survive_two_fresh_processes(self):
        j = J(); j.append("XAUUSD", 1, 1000, 102, 103, 102, 1.0)
        for want, args in (("RETRY", "102.0,103.0,102.0,1"), ("CONFLICT", "109,103,102,1.0")):
            for _ in range(2):
                p = subprocess.run([sys.executable, "-B", "-c", "import sys; from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T; print(T(sys.argv[1]).append('XAUUSD',1,1000,*[float(x) for x in sys.argv[2].split(',')]))", j.path, args], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, timeout=120); self.assertEqual(p.stdout.strip(), want)
    def test_3_a_backup_changed_in_any_one_field_differs_from_the_trusted_manifest_and_refuses_the_retry_and_reads(self):
        j = J(); j.append("XAUUSD", 1, 1000, 102, 103, 102, 1.0); j.append("XAUUSD", 3, 1002, 102, 103, 102, 2.0); trusted = j.manifest(); self.assertEqual(trusted["gaps"], {"XAUUSD": [(2, 2)]}); self.assertEqual(j.verify(trusted), [])
        for col, val in (("bid", 109), ("time_msc", 5000), ("volume_real", 999), ("flags", 7)):
            d = os.path.join(tempfile.mkdtemp(), "b.db"); self.assertEqual(j.backup(d), j.digest()); c = sqlite3.connect(d); c.execute("UPDATE ticks SET %s=? WHERE src_seq=1" % col, (val,)); c.commit(); c.close(); t = TickJournal(d)
            self.assertNotEqual(t.digest(), j.digest(), col); self.assertIn("digest", t.verify(trusted), col)
            self.assertEqual(code(t.append, "XAUUSD", 1, 1000, 102, 103, 102, 1.0), "SIM_TICK_JOURNAL_ROW_DIGEST_MISMATCH", col); self.assertEqual(code(t.ticks, "XAUUSD"), "SIM_TICK_JOURNAL_ROW_DIGEST_MISMATCH", col); self.assertEqual(code(t.summary, "XAUUSD", 0, 10 ** 6), "SIM_TICK_JOURNAL_ROW_DIGEST_MISMATCH", col)
        d = os.path.join(tempfile.mkdtemp(), "b.db"); j.backup(d); self.assertEqual(TickJournal(d).verify(trusted), [], "the untampered restore matches the trusted manifest")
    def test_4_malformed_values_are_typed_holds_before_any_write(self):
        j = J(); base = dict(bid=1.0, ask=2.0, last=0.0, volume_real=1.0, flags=0, backfill=False, time_msc=1000)
        for bad in (dict(bid=" 1"), dict(bid="x"), dict(bid=float("nan")), dict(ask=True), dict(volume_real=float("inf")), dict(volume_real=float("nan")), dict(flags=-1), dict(backfill="no"), dict(backfill=1), dict(time_msc=2 ** 62), dict(time_msc=-1), dict(volume_real=-1.0)):
            a = dict(base, **bad); self.assertTrue((code(j.append, "XAUUSD", 50, a["time_msc"], a["bid"], a["ask"], a["last"], a["volume_real"], a["flags"], a["backfill"]) or "").startswith("SIM_TICK_JOURNAL_"), bad)
        self.assertEqual(j.ticks("XAUUSD"), []); self.assertEqual(j.stats()["captured"], 0)
    def test_5_a_time_just_below_the_bound_is_stored_and_visible_in_the_default_read(self):
        j = J(); j.append("XAUUSD", 1, (1 << 53) - 1, 1.0, 2.0, 0.0, 1.0); self.assertEqual(len(j.ticks("XAUUSD")), 1)
if __name__ == "__main__": unittest.main()
