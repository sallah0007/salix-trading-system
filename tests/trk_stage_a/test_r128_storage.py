"""R128 items 3/4 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no broker/rights/volume authority). Reproduced on 1adc85a9 (TB74 and own reruns): two bid-only updates carrying last volume 20 summed to 40; capacity=2 then Gold 3 and EURUSD 1 raised a hold but fresh readers showed dropped=0, gaps empty and NO pending offer; reusing a backup destination after moving the source aside created an empty source and overwrote the good copy; an older snapshot erased an intervening conflict; deleting the conflict row alone or changing one eid alone passed verify(trusted); a time moved outside the query window returned zero before verification; bid -0.0 was stored both ways; stats and COUNT were read in separate transactions (captured 1 / stored 2). Why the R127 tests missed these: they tampered rows only inside the read window and never compared conflicts, counters or provenance; stats were never read concurrently; backups were only made to fresh paths; capacity tests asserted the raised hold but not what a fresh reader can retrieve. Repair: durable pending + incident before the hold, a single-transaction manifest, whole-instrument verification before windowing, immutable published generations with a caller-held anchor, recovery that creates the target only after full verification, trade volume separated from tick count."""
import os, sqlite3, subprocess, sys, tempfile, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a.sim_tick_journal import TickJournal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def tmp(): return tempfile.mkdtemp()
def J(**k): return TickJournal(os.path.join(tmp(), "t.db"), **k)
def code(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
class Volume(unittest.TestCase):
    def test_1_two_bid_only_updates_with_a_stale_volume_are_not_forty_and_a_flagged_trade_is_counted_once(self):
        j = J(); j.append("XAUUSD", 1, 1000, 104.0, 104.1, 100.0, 20.0, 2); j.append("XAUUSD", 2, 1001, 105.0, 105.1, 100.0, 20.0, 2)
        s = j.summary("XAUUSD", 0, 10 ** 6); self.assertEqual((s["tick_count"], s["volume"], s["trade_ticks"], s["non_trade_ticks"]), (2, 0, 0, 2))
        j.append("XAUUSD", 3, 1002, 105.0, 105.1, 100.0, 20.0, 2 | 8 | 16); s = j.summary("XAUUSD", 0, 10 ** 6); self.assertEqual((s["tick_count"], s["volume"], s["trade_ticks"]), (3, 20.0, 1))
    def test_2_raw_time_integer_volume_provenance_and_unknown_volume_are_kept_and_never_invented(self):
        j = J(); j.append("XAUUSD.r", 7, 1700000000123, 1.0, 2.0, 0.0, 3.0, 24, volume=3, time_s=1700000000, provider="SIM-P", server="SIM-S", epoch="E1")
        r = j.ticks("XAUUSD.r")[0]; self.assertEqual((r["time_s"], r["volume"], r["time_msc"], r["src_seq"]), (1700000000, 3, 1700000000123, 7)); j.append("XAUUSD.r", 8, 1700000000124, 1.0, 2.0, 0.0, 0.0, 0); self.assertIsNone(j.ticks("XAUUSD.r")[1]["volume"], "an unknown integer volume stays unknown")
        self.assertEqual(j.append("XAUUSD.r", 7, 1700000000123, 1.0, 2.0, 0.0, 3.0, 24, volume=3, time_s=1700000000, provider="OTHER", server="SIM-S", epoch="E1"), "RETRY"); self.assertEqual(j.stats()["provenance_differs"], 1)
        self.assertEqual(j.append("XAUUSD.r", 7, 1700000000123, 1.0, 2.0, 0.0, 3.0, 24, volume=4, time_s=1700000000), "CONFLICT", "the integer volume is part of the identity")
    def test_3_negative_zero_is_a_typed_hold(self):
        j = J(); self.assertEqual(code(j.append, "XAUUSD", 1, 1000, -0.0, 1.0, 0.0, 1.0), "SIM_TICK_JOURNAL_NUMBER_MALFORMED"); self.assertEqual(j.stats()["stored"], 0)
class Capacity(unittest.TestCase):
    def full(self):
        j = J(capacity=2); j.append("XAUUSD", 1, 1000, 1.0, 2.0, 0.0, 1.0); j.append("XAUUSD", 2, 1001, 1.0, 2.0, 0.0, 1.0)
        self.assertEqual(code(j.append, "XAUUSD", 3, 1002, 1.0, 2.0, 0.0, 1.0), "SIM_TICK_JOURNAL_CAPACITY_HELD"); self.assertEqual(code(j.append, "EURUSD", 1, 1000, 1.1, 1.2, 0.0, 1.0), "SIM_TICK_JOURNAL_CAPACITY_HELD"); return j
    def test_4_a_held_offer_is_durably_pending_with_an_incident_for_a_fresh_reader_and_no_zero_is_inferred(self):
        j = self.full(); r = TickJournal(j.path, 2, create=False); s = r.stats(); self.assertEqual((s["stored"], s["pending"], s["incidents"], s["dropped"]), (2, 2, 2, 0))
        w = r.window("XAUUSD", 0, 10 ** 6); self.assertEqual((w["coverage"], w["pending"], w["tick_count"]), ("GAPS", [3], 2)); w = r.window("EURUSD", 0, 10 ** 6); self.assertEqual((w["coverage"], w["tick_count"], w["pending"]), ("GAPS", 0, [1]), "an empty window with a pending offer is not zero")
        p = subprocess.run([sys.executable, "-B", "-c", "import sys; from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T; print(T(sys.argv[1], create=False).stats()['pending'])", j.path], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, timeout=120); self.assertEqual(p.stdout.strip(), "2")
    def test_5_drain_stores_each_pending_offer_exactly_once_in_either_arrival_order(self):
        for order in ("drain_then_live", "live_then_drain"):
            j = self.full()
            self.assertEqual(j.drain_pending(), 0, "no room: nothing stored, nothing lost"); self.assertEqual(j.stats()["pending"], 2)
            if order == "drain_then_live":
                self.assertEqual(j.drain_pending(capacity=4), 2); self.assertEqual(j.append("XAUUSD", 3, 1002, 1.0, 2.0, 0.0, 1.0), "RETRY")
            else:
                j.capacity = 4; self.assertEqual(j.append("XAUUSD", 3, 1002, 1.0, 2.0, 0.0, 1.0), "RETRY", "a live arrival of a pending event is a retry, not a second row"); self.assertEqual(j.drain_pending(), 2)
            s = j.stats(); self.assertEqual((s["stored"], s["pending"], s["dropped"]), (4, 0, 0), order); self.assertEqual(len(j.ticks("XAUUSD")), 3, order); self.assertEqual(len(j.ticks("EURUSD")), 1, order)
    def test_6_a_pending_offer_with_other_content_is_a_conflict_not_an_overwrite(self):
        j = self.full(); self.assertEqual(j.append("XAUUSD", 3, 1002, 9.0, 2.0, 0.0, 1.0), "CONFLICT"); self.assertEqual(j.stats()["conflicts"], 1)
    def test_7_declared_expected_range_gives_head_tail_and_interior_coverage(self):
        j = J(); j.declare_expected("XAUUSD", 1, 6)
        for q in (2, 3, 5): j.append("XAUUSD", q, 1000 + q, 1.0, 2.0, 0.0, 1.0)
        w = j.window("XAUUSD", 0, 10 ** 6); self.assertEqual((w["coverage"], w["missing"]), ("GAPS", [(1, 1), (4, 4), (6, 6)]))
        for q in (1, 4, 6): j.append("XAUUSD", q, 1000 + q, 1.0, 2.0, 0.0, 1.0, backfill=True)
        w = j.window("XAUUSD", 0, 10 ** 6); self.assertEqual((w["coverage"], w["missing"], w["tick_count"]), ("COMPLETE", [], 6))
class Isolation(unittest.TestCase):
    def test_8_three_instruments_and_a_suffix_written_concurrently_do_not_leak_and_one_conflict_stays_in_its_instrument(self):
        j = J(); names = ("XAUUSD", "EURUSD", "USDJPY", "XAUUSD.r")
        def w(n): [j.append(n, i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in range(60)]
        th = [threading.Thread(target=w, args=(n,)) for n in names]; [t.start() for t in th]; [t.join() for t in th]
        self.assertEqual(j.append("USDJPY", 5, 1005, 9.0, 2.0, 0.0, 1.0), "CONFLICT")
        for n in names: self.assertEqual(len(j.ticks(n)), 60, n); self.assertEqual(j.gaps(n), [], n)
        m = j.manifest(); self.assertEqual(m["stats"]["conflicts"], 1)
    def test_9_a_manifest_taken_while_a_writer_runs_is_one_consistent_snapshot(self):
        j = J(); stop = []
        def w():
            i = 0
            while not stop: j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0); i += 1
        t = threading.Thread(target=w); t.start()
        try:
            for _ in range(40):
                s = j.manifest()["stats"]; self.assertEqual(s["captured"], s["stored"], s)
        finally: stop.append(1); t.join()
class Recovery(unittest.TestCase):
    def seeded(self):
        j = J(); [j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in (1, 2, 4)]; j.append("XAUUSD", 2, 1002, 9.0, 2.0, 0.0, 1.0); return j
    def test_10_a_conflict_keeps_both_payloads_and_deleting_it_or_one_eid_is_detected_against_the_trusted_manifest(self):
        j = self.seeded(); trusted = j.manifest(); self.assertEqual(j.verify(trusted), [])
        c = sqlite3.connect(j.path); self.assertEqual(c.execute("SELECT COUNT(*) FROM conflicts WHERE offered_payload IS NOT NULL").fetchone()[0], 1); c.execute("DELETE FROM conflicts"); c.commit(); c.close(); self.assertIn("conflicts", j.verify(trusted))
        j = self.seeded(); trusted = j.manifest(); c = sqlite3.connect(j.path); c.execute("UPDATE ticks SET eid='x' WHERE src_seq=1"); c.commit(); c.close(); self.assertTrue(j.verify(trusted)); self.assertIn("row_mismatches", j.verify(trusted))
    def test_11_a_field_moved_outside_the_query_window_still_fails_verification_before_any_result(self):
        j = self.seeded(); c = sqlite3.connect(j.path); c.execute("UPDATE ticks SET time_msc=999999 WHERE src_seq=4"); c.commit(); c.close()
        self.assertEqual(code(j.ticks, "XAUUSD", 0, 1500), "SIM_TICK_JOURNAL_ROW_DIGEST_MISMATCH"); self.assertEqual(code(j.window, "XAUUSD", 0, 1500), "SIM_TICK_JOURNAL_ROW_DIGEST_MISMATCH")
    def test_12_backup_never_overwrites_and_a_missing_source_is_never_created_empty(self):
        j = self.seeded(); dest = os.path.join(tmp(), "b.db"); d1 = j.backup(dest); before = open(dest, "rb").read()
        self.assertEqual(code(j.backup, dest), "SIM_TICK_JOURNAL_BACKUP_DESTINATION_EXISTS"); self.assertEqual(open(dest, "rb").read(), before)
        aside = j.path + ".aside"; os.rename(j.path, aside); self.assertEqual(code(j.backup, dest), "SIM_TICK_JOURNAL_BACKUP_DESTINATION_EXISTS")
        self.assertEqual(code(j.backup, dest + "2"), "SIM_TICK_JOURNAL_SOURCE_MISSING"); self.assertFalse(os.path.exists(j.path), "no empty source was created"); self.assertFalse(os.path.exists(dest + "2")); self.assertEqual(code(TickJournal, j.path, None, False), "SIM_TICK_JOURNAL_SOURCE_MISSING")
    def test_13_publication_recovery_needs_the_anchor_and_refuses_rollback_missing_wrong_and_cut_generations_before_creating_anything(self):
        j = self.seeded(); d = tmp(); a1 = j.publish(d); j.append("XAUUSD", 5, 1005, 1.0, 2.0, 0.0, 1.0); a2 = j.publish(d); self.assertGreater(a2["generation"], a1["generation"])
        t = os.path.join(tmp(), "r.db"); r = TickJournal.recover(d, a2, t); self.assertEqual(r.digest(), j.digest()); self.assertEqual(r.verify(j.manifest()), [])
        for name, anchor, mutate in (("rollback", a1, None), ("missing", dict(a2, generation=a2["generation"] + 50), None), ("wrong manifest", dict(a2, manifest_sha="0" * 64), None), ("wrong digest", dict(a2, digest="0" * 64), None), ("cut db", a2, "cut")):
            t2 = os.path.join(tmp(), "x.db")
            if mutate == "cut":
                db = os.path.join(d, "gen-%d.db" % a2["generation"]); keep = open(db, "rb").read(); open(db, "wb").write(keep[:len(keep) // 2])
            try: c = code(TickJournal.recover, d, anchor, t2)
            finally:
                if mutate == "cut": open(db, "wb").write(keep)
            if name == "rollback": self.assertIsNone(c, "an older generation is a valid generation but is NOT the anchored one: it recovers the OLDER state and the digest differs from the anchored one"); self.assertNotEqual(TickJournal(t2, create=False).digest(), a2["digest"])
            else: self.assertTrue(c is not None and c.startswith("SIM_TICK_JOURNAL_"), (name, c)); self.assertFalse(os.path.exists(t2), name + ": nothing created")
        t3 = os.path.join(tmp(), "y.db"); db = os.path.join(d, "gen-%d.db" % a2["generation"]); keep = open(db, "rb").read(); c = sqlite3.connect(db); c.execute("DELETE FROM conflicts"); c.commit(); c.close()
        try: self.assertEqual(code(TickJournal.recover, d, a2, t3), "SIM_TICK_JOURNAL_DATABASE_NOT_THE_MANIFESTED_ONE", "a readable database whose conflict history differs from its manifest (ticks digest unchanged)"); self.assertFalse(os.path.exists(t3))
        finally: open(db, "wb").write(keep)
        self.assertEqual(code(TickJournal.recover, d, a2, t), "SIM_TICK_JOURNAL_TARGET_EXISTS")
        self.assertEqual(code(j.publish, d), "SIM_TICK_JOURNAL_GENERATION_ALREADY_PUBLISHED")
    def test_14_two_fresh_processes_recover_and_read_the_same_window(self):
        j = self.seeded(); d = tmp(); a = j.publish(d); t = os.path.join(tmp(), "r.db"); TickJournal.recover(d, a, t)
        for _ in range(2):
            p = subprocess.run([sys.executable, "-B", "-c", "import sys; from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T; j=T(sys.argv[1], create=False); print(j.digest(), j.window('XAUUSD',0,10**6)['tick_count'])", t], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, timeout=120); self.assertEqual(p.stdout.split(), [j.digest(), "3"])
if __name__ == "__main__": unittest.main()
