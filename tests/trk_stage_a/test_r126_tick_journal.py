"""R126 item 2 (tick part; SIM synthetic only; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 asked to PROVE that original native ticks survive quiet and burst periods independent of 15-minute delivery, same-ms distinct events, true retry, gaps/backfill, second/minute readback, tick count vs volume, audit capacity vs capture, backup restore, and Gold + EURUSD concurrently without leakage. Early finding: `stage_a` had NO native tick journal to test (searched), so `sim_tick_journal` is new SIM design material with no broker, rights or volume authority. Real MT5 server, rights, history, 2742 long H1 intervals and 42 equal H1/H4 pairs need independent source evidence: NOT BUILT. IC Markets is not used."""
import os, subprocess, sys, tempfile, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a.sim_tick_journal import TickJournal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def J(**k): return TickJournal(os.path.join(tempfile.mkdtemp(), "t.db"), **k)
T0 = 1_700_000_000
class Journal(unittest.TestCase):
    def test_1_same_millisecond_distinct_events_are_all_kept_and_a_true_retry_is_a_no_op(self):
        j = J(); ms = T0 * 1000 + 5
        self.assertEqual([j.append("XAUUSD", i, ms, 2000.0 + i, 2000.5 + i, 0.0, 1.0, 0) for i in range(5)], ["STORED"] * 5)
        self.assertEqual(j.append("XAUUSD", 2, ms, 2002.0, 2002.5, 0.0, 1.0, 0), "RETRY"); self.assertEqual(len(j.ticks("XAUUSD")), 5); self.assertEqual(j.stats()["retries"], 1)
        self.assertEqual(j.append("XAUUSD", 9, ms, 2000.0, 2000.5, 0.0, 1.0, 0), "STORED", "same price and ms but another source sequence is another event"); self.assertEqual(len(j.ticks("XAUUSD")), 6)
    def test_2_the_same_source_sequence_with_other_content_is_a_conflict_that_keeps_the_original(self):
        j = J(); j.append("XAUUSD", 1, T0 * 1000, 1.0, 2.0, 0.0, 1.0); self.assertEqual(j.append("XAUUSD", 1, T0 * 1000, 1.5, 2.0, 0.0, 1.0), "CONFLICT")
        self.assertEqual(j.ticks("XAUUSD")[0]["bid"], 1.0); self.assertEqual(j.stats()["conflicts"], 1)
    def test_3_quiet_and_burst_periods_are_kept_independent_of_any_fifteen_minute_delivery(self):
        j = J(); j.append("EURUSD", 0, T0 * 1000, 1.1, 1.1001, 0.0, 1.0)      # one quiet tick in the first quarter hour
        for i in range(1, 2001): j.append("EURUSD", i, (T0 + 1500) * 1000 + i % 1000, 1.1 + i * 1e-6, 1.1002, 0.0, 1.0)      # a burst of 2000 ticks within one second, a later quarter hour
        self.assertEqual(len(j.read_second("EURUSD", T0 + 1500)), 2000); self.assertEqual(len(j.ticks("EURUSD", T0 * 1000, (T0 + 900) * 1000)), 1); self.assertEqual(len(j.ticks("EURUSD")), 2001)
    def test_4_second_and_minute_readbacks_are_exact_windows(self):
        j = J()
        for i, ms in enumerate((59_999, 60_000, 60_999, 61_000, 119_999, 120_000)): j.append("XAUUSD", i, ms, 1.0, 2.0, 0.0, 1.0)
        self.assertEqual([x["time_msc"] for x in j.read_second("XAUUSD", 60)], [60_000, 60_999]); self.assertEqual([x["time_msc"] for x in j.read_minute("XAUUSD", 1)], [60_000, 60_999, 61_000, 119_999])
    def test_5_tick_count_and_actual_volume_are_two_different_numbers(self):
        j = J(); [j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, v, 24) for i, v in enumerate((0.0, 2.5, 0.0, 10.0))]      # R128: trade ticks carry LAST|VOLUME
        self.assertEqual(j.summary("XAUUSD", 0, 10 ** 6), {"tick_count": 4, "volume": 12.5, "trade_ticks": 4, "non_trade_ticks": 0})
    def test_6_gaps_are_listed_and_a_backfill_fills_them_in_time_order(self):
        j = J()
        for i in (0, 1, 4, 5): j.append("XAUUSD", i, 1000 + i * 10, 1.0, 2.0, 0.0, 1.0)
        self.assertEqual(j.gaps("XAUUSD"), [(2, 3)]); [j.append("XAUUSD", i, 1000 + i * 10, 1.0, 2.0, 0.0, 1.0, backfill=True) for i in (2, 3)]
        self.assertEqual(j.gaps("XAUUSD"), []); t = j.ticks("XAUUSD"); self.assertEqual([x["src_seq"] for x in t], [0, 1, 2, 3, 4, 5]); self.assertEqual([x["backfill"] for x in t], [0, 0, 1, 1, 0, 0])
    def test_7_capacity_is_an_explicit_hold_not_a_silent_drop_and_capture_counters_are_separate(self):
        j = J(capacity=3); [j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in range(3)]
        with self.assertRaises(Refusal) as c: j.append("XAUUSD", 3, 1003, 1.0, 2.0, 0.0, 1.0)
        self.assertEqual(c.exception.code, "SIM_TICK_JOURNAL_CAPACITY_HELD"); s = j.stats(); self.assertEqual((s["captured"], s["stored"], s["audit_capacity"], s["dropped"]), (3, 3, 3, 0))
    def test_8_backup_restores_to_the_same_ordered_digest_and_a_tampered_restore_differs(self):
        j = J(); [j.append("XAUUSD" if i % 2 else "EURUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in range(20)]
        dest = os.path.join(tempfile.mkdtemp(), "b.db"); self.assertEqual(j.backup(dest), j.digest()); r = TickJournal(dest); r.append("XAUUSD", 99, 5000, 1.0, 2.0, 0.0, 1.0); self.assertNotEqual(r.digest(), j.digest())
    def test_9_gold_and_eurusd_written_concurrently_with_reused_ids_and_equal_values_do_not_leak(self):
        j = J()
        def w(inst): [j.append(inst, i, T0 * 1000 + i // 3, 1.0, 2.0, 0.0, 1.0) for i in range(200)]      # the SAME source sequences, times and values for both instruments
        th = [threading.Thread(target=w, args=(x,)) for x in ("XAUUSD", "EURUSD")]; [t.start() for t in th]; [t.join() for t in th]
        self.assertEqual((len(j.ticks("XAUUSD")), len(j.ticks("EURUSD"))), (200, 200)); self.assertEqual(j.stats()["conflicts"], 0); self.assertEqual(j.gaps("XAUUSD"), []); self.assertEqual(j.gaps("EURUSD"), [])
    def test_10_two_fresh_os_processes_read_the_same_digest_after_restart(self):
        j = J(); [j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in range(30)]
        for _ in range(2):
            p = subprocess.run([sys.executable, "-B", "-c", "import sys; from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T; print(T(sys.argv[1]).digest())", j.path], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, timeout=120); self.assertEqual(p.stdout.strip(), j.digest())
    def test_11_malformed_ticks_are_refused(self):
        j = J()
        for bad in (dict(src_seq=-1), dict(time_msc=True), dict(volume_real=-1.0), dict(src_seq="1")):
            a = dict(instrument="XAUUSD", src_seq=1, time_msc=1000, bid=1.0, ask=2.0, last=0.0, volume_real=1.0); a.update(bad)
            with self.assertRaises(Refusal): j.append(**a)
if __name__ == "__main__": unittest.main()
