"""R129 lines 3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on 8ec77d59 (own reruns of the TB74 repros): (A) capacity=1, XAUUSD seq1 then EURUSD seq2 with provider P / server SRVP / epoch epP: the pending row and conflict payload carried NO provenance and `drain_pending` stored provider/server/epoch '' and backfill True; (B) `TickJournal(older_db, create=False)` ran the schema script (adding expected/incidents/pending) and then failed with OperationalError; (C) `declare_expected` replaced the range in place: publish g1 with 1..2, replace by 1..1 gave COMPLETE with an unchanged generation, and an anchored restore showed GAPS; (D) a published generation file accepted `append` from a second process; (E) a retry of Gold1, EUR1 or Gold2 with backfill True left identical dumps and manifests (only totals moved). Why R128 tests missed them: they asserted counts after drain, never the stored provenance, opened only journals the same code had created, replaced a declaration without publishing first, never wrote into a published file and never compared dumps of different retries. Repairs: provenance and backfill kept in pending/conflict rows and restored by drain; read-only preflight with exact layout check and no migration; immutable scoped declaration history; sealed published generations, historical restore separate from current-writer eligibility; copy-first publication with the manifest taken from the copy and exclusive link commit; per-retry log in the manifest."""
import os, sqlite3, subprocess, sys, tempfile, threading, itertools, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def tmp(): return tempfile.mkdtemp()
def J(**k): return T(os.path.join(tmp(), "t.db"), **k)
def code(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
E = dict(volume=19, time_s=1)
def tick(j, ins, seq, bid=104.0, **kw):
    d = dict(E, provider="P", server="SRVP", epoch="epP"); d.update(kw); bf = d.pop("backfill", False); return j.append(ins, seq, 1000, bid, 140.0, 100.0, 20.0, 2, bf, **d)
def rows(path): return sqlite3.connect(path).execute("SELECT instrument, src_seq, provider, server, epoch, backfill FROM ticks ORDER BY jseq").fetchall()
class Provenance(unittest.TestCase):
    def cap1(self):
        j = J(capacity=1); tick(j, "XAUUSD", 1); return j
    def test_1_the_exact_offered_provenance_and_backfill_survive_pending_drain_publish_recover_and_two_fresh_reads(self):
        for kw, want in ((dict(), ("P", "SRVP", "epP", 0)), (dict(provider="B", server="SRVB", epoch="epB"), ("B", "SRVB", "epB", 0)), (dict(backfill=True), ("P", "SRVP", "epP", 1))):
            j = self.cap1(); self.assertEqual(code(tick, j, "EURUSD", 2, **kw), "SIM_TICK_JOURNAL_CAPACITY_HELD"); self.assertEqual(j.drain_pending(2), 1); self.assertEqual(rows(j.path)[1][2:], want, kw)
            d = tmp(); a = j.publish(d); t = os.path.join(tmp(), "r.db"); r = T.recover(d, a, t)
            for _ in range(2): self.assertEqual(rows(t)[1][2:], want, kw)
            self.assertEqual(r.verify(j.manifest()), [])
    def test_2_two_pending_offers_that_differ_only_in_provenance_do_not_have_identical_dumps(self):
        a, b = self.cap1(), self.cap1(); code(tick, a, "EURUSD", 2); code(tick, b, "EURUSD", 2, provider="B", server="SRVB", epoch="epB")
        dump = lambda j: sorted(sqlite3.connect(j.path).execute("SELECT * FROM pending").fetchall()); self.assertNotEqual(dump(a), dump(b)); self.assertNotEqual(a.manifest()["pending"], b.manifest()["pending"])
        c = self.cap1(); code(tick, c, "EURUSD", 2, backfill=True); self.assertNotEqual(c.manifest()["pending"], a.manifest()["pending"])
    def test_3_a_conflicting_offer_keeps_its_provenance_with_its_payload(self):
        j = J(); tick(j, "XAUUSD", 1); self.assertEqual(tick(j, "XAUUSD", 1, provider="B", server="SRVB", epoch="epB", bid=109.0), "CONFLICT")
        r = sqlite3.connect(j.path).execute("SELECT offered_payload, offered_provenance FROM conflicts").fetchone(); self.assertIn('"B"', r[1]); self.assertIn("SRVB", r[1]); self.assertEqual(j.stats()["conflicts"], 1)
    def test_4_which_event_was_retried_and_from_where_is_visible_in_the_manifest(self):
        def run(which, **kw):
            j = J(); tick(j, "XAUUSD", 1); tick(j, "EURUSD", 1); tick(j, "XAUUSD", 2); ins, seq = which; self.assertEqual(tick(j, ins, seq, **kw), "RETRY"); return j.manifest()
        ms = [run(("XAUUSD", 1), backfill=True), run(("EURUSD", 1), backfill=True), run(("XAUUSD", 2), backfill=True)]
        self.assertEqual(len({m["retries"] for m in ms}), 3, "three different retries give three different manifests"); self.assertEqual({m["stats"]["retries"] for m in ms}, {1}); self.assertEqual({m["stats"]["provenance_differs"] for m in ms}, {1})
    def test_5_a_retry_against_a_pending_offer_with_another_source_is_counted_and_logged(self):
        j = self.cap1(); code(tick, j, "EURUSD", 2); self.assertEqual(tick(j, "EURUSD", 2, provider="B", server="SRVB", epoch="epB"), "RETRY"); s = j.stats(); self.assertEqual((s["retries"], s["provenance_differs"], s["pending"]), (1, 1, 1))
class Preflight(unittest.TestCase):
    def snapshot(self, path): return (open(path, "rb").read(), os.stat(path).st_size)
    def test_6_older_empty_wrong_and_foreign_files_are_held_read_only_with_no_write_and_no_migration(self):
        d = tmp(); cases = {}
        old = os.path.join(d, "r127.db"); c = sqlite3.connect(old); c.execute("CREATE TABLE ticks(jseq INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, src_seq INTEGER NOT NULL, time_msc INTEGER NOT NULL, bid REAL, ask REAL, last REAL, volume_real REAL NOT NULL, flags INTEGER NOT NULL, eid TEXT NOT NULL, backfill INTEGER NOT NULL, UNIQUE(instrument, src_seq))"); c.execute("CREATE TABLE conflicts(n INTEGER PRIMARY KEY, instrument TEXT, src_seq INTEGER, kept TEXT, offered TEXT)"); c.execute("CREATE TABLE counters(k TEXT PRIMARY KEY, v INTEGER NOT NULL)"); c.commit(); c.close(); cases["older"] = (old, "SIM_TICK_JOURNAL_SCHEMA_UNSUPPORTED_NO_MIGRATION")
        mixed = os.path.join(d, "mixed.db"); c = sqlite3.connect(mixed); c.execute("CREATE TABLE ticks(x)"); c.execute("CREATE TABLE feed(y)"); c.commit(); c.close(); cases["wrong feed"] = (mixed, "SIM_TICK_JOURNAL_SCHEMA_UNSUPPORTED_NO_MIGRATION")
        empty = os.path.join(d, "empty.db"); open(empty, "wb").close(); cases["empty"] = (empty, "SIM_TICK_JOURNAL_SOURCE_EMPTY")
        junk = os.path.join(d, "junk.db"); open(junk, "wb").write(b"not a database at all" * 50); cases["foreign"] = (junk, "SIM_TICK_JOURNAL_SOURCE_UNREADABLE")
        for name, (p, want) in cases.items():
            before = self.snapshot(p); self.assertEqual(code(T, p, None, False), want, name); self.assertEqual(self.snapshot(p), before, name + ": the file was not written")
            if name == "empty": self.assertIsNone(code(T, p, None, True), "only an EMPTY file may be initialised, and only with create=True")
        self.assertEqual(code(T, os.path.join(d, "absent.db"), None, False), "SIM_TICK_JOURNAL_SOURCE_MISSING"); self.assertFalse(os.path.exists(os.path.join(d, "absent.db")))
    def test_7_the_current_layout_reopens_without_any_write(self):
        j = J(); tick(j, "XAUUSD", 1); before = self.snapshot(j.path); T(j.path, None, False); self.assertEqual(self.snapshot(j.path), before)
class Declaration(unittest.TestCase):
    def test_8_a_declaration_is_immutable_history_and_a_narrower_one_is_held_and_widening_moves_the_generation(self):
        j = J(); tick(j, "XAUUSD", 1); g0 = j.manifest()["generation"]; self.assertEqual(j.declare_expected("XAUUSD", 1, 2), "DECLARED"); g1 = j.manifest()["generation"]; self.assertGreater(g1, g0)
        self.assertEqual(j.declare_expected("XAUUSD", 1, 2), "RETRY"); self.assertEqual(j.manifest()["generation"], g1); self.assertEqual(code(j.declare_expected, "XAUUSD", 1, 1), "SIM_TICK_JOURNAL_EXPECTED_RANGE_NARROWED"); self.assertEqual(code(j.declare_expected, "XAUUSD", 2, 2), "SIM_TICK_JOURNAL_EXPECTED_RANGE_NARROWED")
        self.assertEqual(j.window("XAUUSD", 0, 10 ** 6)["coverage"], "GAPS"); self.assertEqual(j.declare_expected("XAUUSD", 1, 3), "DECLARED"); self.assertEqual(sqlite3.connect(j.path).execute("SELECT COUNT(*) FROM expected").fetchone()[0], 2)
    def test_9_the_anchored_generation_and_the_live_journal_agree_on_coverage(self):
        j = J(); tick(j, "XAUUSD", 1); j.declare_expected("XAUUSD", 1, 2); d = tmp(); a = j.publish(d); self.assertEqual(code(j.declare_expected, "XAUUSD", 1, 1), "SIM_TICK_JOURNAL_EXPECTED_RANGE_NARROWED")
        r = T.recover(d, a, os.path.join(tmp(), "r.db")); self.assertEqual(r.window("XAUUSD", 0, 10 ** 6)["coverage"], j.window("XAUUSD", 0, 10 ** 6)["coverage"]); self.assertEqual(r.window("XAUUSD", 0, 10 ** 6)["coverage"], "GAPS")
    def test_10_both_coverage_edges_and_a_declared_range_after_capacity(self):
        j = J(capacity=2); j.declare_expected("XAUUSD", 1, 4); tick(j, "XAUUSD", 2); tick(j, "XAUUSD", 3); self.assertEqual(code(tick, j, "XAUUSD", 4), "SIM_TICK_JOURNAL_CAPACITY_HELD")
        w = j.window("XAUUSD", 0, 10 ** 6); self.assertEqual((w["coverage"], w["missing"], w["pending"]), ("GAPS", [(1, 1), (4, 4)], [4])); self.assertEqual(j.drain_pending(4), 1); tick(j, "XAUUSD", 1, backfill=True); w = j.window("XAUUSD", 0, 10 ** 6); self.assertEqual((w["coverage"], w["missing"], w["tick_count"]), ("COMPLETE", [], 4))
class Generations(unittest.TestCase):
    def seeded(self):
        j = J(); tick(j, "XAUUSD", 1); d = tmp(); return j, d, j.publish(d)
    def test_11_a_published_generation_and_a_historical_restore_are_sealed_and_refuse_a_writer_from_another_process(self):
        j, d, a = self.seeded(); g = os.path.join(d, "gen-%d.db" % a["generation"]); self.assertEqual(code(T(g, None, False).append, "XAUUSD", 2, 1001, 130.0, 140.0, 100.0, 20.0, 2), "SIM_TICK_JOURNAL_SEALED_READ_ONLY")
        p = subprocess.run([sys.executable, "-B", "-c", "import sys; from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T\nfrom stage_a.errors import Refusal\ntry: T(sys.argv[1], None, False).append('XAUUSD', 2, 1001, 130.0, 140.0, 100.0, 20.0, 2)\nexcept Refusal as e: print(e.code)", g], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, timeout=120); self.assertEqual(p.stdout.strip(), "SIM_TICK_JOURNAL_SEALED_READ_ONLY")
        h = T.recover(d, a, os.path.join(tmp(), "h.db")); self.assertEqual(code(h.append, "XAUUSD", 2, 1001, 130.0, 140.0, 100.0, 20.0, 2), "SIM_TICK_JOURNAL_SEALED_READ_ONLY"); self.assertEqual(code(h.drain_pending), "SIM_TICK_JOURNAL_SEALED_READ_ONLY")
        self.assertEqual(T.recover(d, a, os.path.join(tmp(), "w.db"), purpose="CURRENT_WRITER").append("XAUUSD", 2, 1001, 130.0, 140.0, 100.0, 20.0, 2), "STORED")
        self.assertEqual(T(g, None, False).manifest()["digest"], a["digest"], "the published file is unchanged")
    def test_12_an_older_anchor_restores_history_but_never_a_current_writer(self):
        j, d, a1 = self.seeded(); tick(j, "XAUUSD", 2); a2 = j.publish(d); self.assertGreater(a2["generation"], a1["generation"])
        t = os.path.join(tmp(), "old.db"); self.assertEqual(code(T.recover, d, a1, t, None, "CURRENT_WRITER"), "SIM_TICK_JOURNAL_ROLLBACK_NOT_ELIGIBLE_AS_WRITER"); self.assertFalse(os.path.exists(t))
        h = T.recover(d, a1, t); self.assertEqual(len(h.ticks("XAUUSD")), 1); self.assertEqual(code(T.recover, d, a2, os.path.join(tmp(), "n.db"), None, "NOPE"), "SIM_TICK_JOURNAL_PURPOSE_MALFORMED")
    def test_13_a_write_between_the_snapshot_and_the_publication_cannot_make_the_published_pair_inconsistent(self):
        j, d, a = self.seeded(); tick(j, "XAUUSD", 2); import stage_a.candidate_s3a.sim_tick_journal as M; real = M.TickJournal.manifest; hit = []
        def late(self):
            if self.path.endswith(".db") and ".tmp-" in self.path and not hit: hit.append(1); T(j.path, None, False).append("XAUUSD", 9, 2000, 130.0, 140.0, 100.0, 20.0, 2)      # a second writer lands right after the copy was taken
            return real(self)
        M.TickJournal.manifest = late
        try: a2 = j.publish(d)
        finally: M.TickJournal.manifest = real
        self.assertTrue(hit, "the late writer really ran"); t = os.path.join(tmp(), "r.db"); r = T.recover(d, a2, t); self.assertEqual(r.digest(), a2["digest"]); self.assertEqual(len(r.ticks("XAUUSD")), 2, "the published state is exactly the copied snapshot, not the later write"); self.assertEqual(len(j.ticks("XAUUSD")), 3)
    def test_14_a_cut_before_the_commit_marker_keeps_the_last_good_and_does_not_block_the_next_publication(self):
        j, d, a1 = self.seeded(); tick(j, "XAUUSD", 2); import stage_a.candidate_s3a.sim_tick_journal as M; real = os.link; n = []
        def cut(src, dst, *x, **k):
            if dst.endswith(".json"): raise OSError("cut before the sidecar")
            return real(src, dst, *x, **k)
        M.os.link = cut
        try: self.assertRaises(OSError, j.publish, d)
        finally: M.os.link = real
        self.assertEqual(T.committed_generations(d), [a1["generation"]]); self.assertEqual(len(T.recover(d, a1, os.path.join(tmp(), "g.db")).ticks("XAUUSD")), 1, "last good intact"); self.assertFalse([f for f in os.listdir(d) if f.startswith(".tmp-")], "no temp left")
        a3 = j.publish(d); self.assertGreater(a3["generation"], a1["generation"]); self.assertEqual(len(T.recover(d, a3, os.path.join(tmp(), "n.db")).ticks("XAUUSD")), 2)
    def test_15_two_publishers_of_one_generation_commit_exactly_one_and_the_loser_is_refused(self):
        j, d, _ = self.seeded(); tick(j, "XAUUSD", 2); out = []
        def run(): out.append(code(j.publish, d))
        th = [threading.Thread(target=run) for _ in range(4)]; [t.start() for t in th]; [t.join() for t in th]
        self.assertEqual(sorted(x for x in out if x), sorted(["SIM_TICK_JOURNAL_GENERATION_ALREADY_PUBLISHED"] * (len([x for x in out]) - out.count(None)))); self.assertEqual(out.count(None), 1, out)
class Events(unittest.TestCase):
    def test_16_permuted_concurrent_arrivals_of_the_same_events_give_one_digest_and_a_reset_sequence_is_a_conflict(self):
        evs = [("XAUUSD", 1, 104.0), ("XAUUSD", 2, 130.0), ("EURUSD", 1, 1.1), ("EURUSD", 2, 1.2)]; digs = set()
        for perm in itertools.permutations(evs):
            j = J(); th = [threading.Thread(target=lambda e=e: tick(j, e[0], e[1], bid=e[2])) for e in perm]; [t.start() for t in th]; [t.join() for t in th]; digs.add(j.digest())
        self.assertEqual(len(digs), 1)
        j = J(); tick(j, "XAUUSD", 1); self.assertEqual(tick(j, "XAUUSD", 1, bid=105.0, epoch="epQ"), "CONFLICT"); self.assertEqual(len(j.ticks("XAUUSD")), 1, "a reset sequence never overwrites"); self.assertEqual(j.stats()["conflicts"], 1)
    def test_17_109_versus_110_and_original_precision_keep_both_payloads_and_exact_identity(self):
        j = J(); tick(j, "XAUUSD", 1, bid=0.1 + 0.2); self.assertEqual(tick(j, "XAUUSD", 1, bid=0.30000000000000004), "RETRY"); self.assertEqual(tick(j, "XAUUSD", 1, bid=0.3), "CONFLICT")
        k = J(); tick(k, "XAUUSD", 1, bid=109.0); self.assertEqual(tick(k, "XAUUSD", 1, bid=110.0), "CONFLICT"); r = sqlite3.connect(k.path).execute("SELECT kept, offered, offered_payload FROM conflicts").fetchone(); self.assertNotEqual(r[0], r[1]); self.assertIn(float(110.0).hex(), r[2])
    def test_18_a_source_row_that_no_longer_matches_its_identity_refuses_publication_and_leaves_the_last_good_generation(self):
        d = tmp(); j = J(); tick(j, "XAUUSD", 1); good = j.publish(d); tick(j, "XAUUSD", 2); c = sqlite3.connect(j.path); c.execute("UPDATE ticks SET bid=999.0 WHERE src_seq=1"); c.commit(); c.close()
        with self.assertRaises(Refusal) as e: j.publish(d)
        self.assertEqual(e.exception.code, "SIM_TICK_JOURNAL_PUBLISH_REFUSED_SOURCE_INTEGRITY"); self.assertEqual(T.committed_generations(d), [good["generation"]], "no half generation, last good untouched")
if __name__ == "__main__": unittest.main()
