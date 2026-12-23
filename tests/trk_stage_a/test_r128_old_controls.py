"""R128 line 2/3 (CODER_AUTHORED_EXECUTION; `qualified` False). OLD-COMPATIBLE controls: each asserts the CORRECT outcome using only calls that exist on the old source, and every outcome is captured as a value (a refusal code, a result, or the exception TYPE), so on the old source the failure is an ASSERTION that prints the actual wrong outcome, never an escaping exception. Run on bf9c92c3 (R126 head; the 19 R127 behavioural tests transplanted there failed 12, of which 5 by exceptions: three reactivate() arity TypeErrors, one OverflowError, one missing manifest()) and on 1adc85a9 (the R127 head, for the storage counterexamples). The R128 tests with the new API remain the primary tests; these controls document the wrong behaviour that existed."""
import os, sqlite3, tempfile, unittest
from stage_a.errors import Refusal
def outcome(f, *a, **k):
    try: return ("RESULT", f(*a, **k))
    except Refusal as e: return ("REFUSED", e.code)
    except Exception as e: return ("EXCEPTION", type(e).__name__)
class OldReactivation(unittest.TestCase):
    def test_1_clear_and_reactivate_with_a_five_ref_lineage_and_no_receipt_proof_must_not_restore_the_held_subject(self):
        from .test_r127_reactivation import held, clear_all, direct, FIVE
        for kind in ("fw", "ml"):
            f, c = held(kind); clear_all(f); outs = []
            for subj in list(f.w.obs._replay()["q"]): outs.append(outcome(f.w.obs.reactivate, subj, FIVE))
            self.assertTrue(outs and all(o[0] == "REFUSED" for o in outs), (kind, "reactivate outcomes", outs)); self.assertEqual(direct(f), ("REFUSED", "MEMBER_BLOCKED"), kind)
class OldReports(unittest.TestCase):
    def test_2_an_unrepresentable_instant_is_a_typed_hold_value_not_an_exception(self):
        from .test_r127_reports import VU, IDENT, PROOF, full
        res = []
        for key in ("cutoff", "check"):
            for bad in (10 ** 30, -10 ** 30):
                row = full(); res.append(outcome(VU, dict(row), expected=dict(row), ident=dict(IDENT, **{key: bad}), proof=dict(PROOF, **{key: bad})))
        self.assertTrue(all(o[0] == "RESULT" and o[1]["verified_use"] is False and any("CLOCK" in w for w in o[1]["why"]) for o in res), res)
class OldJournal(unittest.TestCase):
    def j(self, **k):
        from stage_a.candidate_s3a.sim_tick_journal import TickJournal
        return TickJournal(os.path.join(tempfile.mkdtemp(), "t.db"), **k)
    def test_3_a_capacity_held_offer_is_retained_somewhere_a_fresh_reader_can_find(self):
        j = self.j(capacity=2); j.append("XAUUSD", 1, 1000, 1.0, 2.0, 0.0, 1.0); j.append("XAUUSD", 2, 1001, 1.0, 2.0, 0.0, 1.0); held = outcome(j.append, "XAUUSD", 3, 1002, 777.0, 2.0, 0.0, 1.0); self.assertEqual(held[0], "REFUSED", held)
        c = sqlite3.connect(j.path); seen = [t for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'") if any("777" in str(v) or float(777).hex() in str(v) for r in c.execute("SELECT * FROM %s" % t) for v in r)]; c.close(); self.assertTrue(seen, "no table holds the held offer: it was dropped (stats dropped=%s)" % j.stats()["dropped"])
    def test_4_two_bid_only_updates_carrying_a_stale_volume_are_not_summed_as_trade_volume(self):
        j = self.j(); j.append("XAUUSD", 1, 1000, 104.0, 104.1, 100.0, 20.0, 2); j.append("XAUUSD", 2, 1001, 105.0, 105.1, 100.0, 20.0, 2); self.assertEqual(j.summary("XAUUSD", 0, 10 ** 6)["volume"], 0, j.summary("XAUUSD", 0, 10 ** 6))
    def test_5_negative_zero_is_not_stored_silently(self):
        j = self.j(); r = outcome(j.append, "XAUUSD", 1, 1000, -0.0, 1.0, 0.0, 1.0); self.assertEqual(r[0], "REFUSED", r)
    def test_6_deleting_the_conflict_rows_or_one_eid_alone_is_detected_against_the_trusted_manifest(self):
        for what in ("conflicts", "eid"):
            j = self.j(); [j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in (1, 2)]; j.append("XAUUSD", 2, 1002, 9.0, 2.0, 0.0, 1.0); trusted = j.manifest(); c = sqlite3.connect(j.path)
            c.execute("DELETE FROM conflicts" if what == "conflicts" else "UPDATE ticks SET eid='x' WHERE src_seq=1"); c.commit(); c.close(); v = outcome(j.verify, trusted); self.assertTrue(v[0] == "REFUSED" or (v[0] == "RESULT" and v[1]), (what, v))
    def test_7_a_time_moved_outside_the_query_window_does_not_skip_verification(self):
        j = self.j(); [j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in (1, 2)]; c = sqlite3.connect(j.path); c.execute("UPDATE ticks SET time_msc=999999 WHERE src_seq=2"); c.commit(); c.close(); r = outcome(j.ticks, "XAUUSD", 0, 1500); self.assertEqual(r[0], "REFUSED", r)
    def test_8_reusing_a_backup_destination_after_moving_the_source_aside_creates_no_empty_source_and_keeps_the_good_copy(self):
        j = self.j(); [j.append("XAUUSD", i, 1000 + i, 1.0, 2.0, 0.0, 1.0) for i in (1, 2)]; dest = os.path.join(tempfile.mkdtemp(), "b.db"); j.backup(dest); good = open(dest, "rb").read(); os.rename(j.path, j.path + ".aside")
        r = outcome(j.backup, dest); self.assertEqual(r[0], "REFUSED", r); self.assertEqual(open(dest, "rb").read(), good, "the good copy was overwritten"); self.assertFalse(os.path.exists(j.path), "an empty source was created")
class OldIntake(unittest.TestCase):
    """R129: controls for the R128 intake on 8ec77d59 (only calls that exist there): the outcome of every run is captured as a value"""
    TICKS = {"P1": [("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2), ("XAUUSD", 2, 1000, 130.0, 140.0, 100.0, 20.0, 2), ("EURUSD", 1, 1000, 1.1, 140.0, 100.0, 20.0, 2)], "P2": [("XAUUSD", 3, 1000, 105.0, 140.0, 100.0, 20.0, 2)]}
    def run_kind(self, k, j, ticks=None, label=None, hook=None):
        from .r112_settlement_fixture import Env, legacy_off, v6
        from .test_r107_source import run
        with legacy_off():
            env = Env(k)
            with env.active():
                f = env.adopt(v6(k, env.sp())); f.bind_tick_journal(j, ticks or self.TICKS)
                def st(l):
                    if hook is not None and l == label: hook(j)
                try: run(f, k, stages=st); res = ("RAN", f.read()["status"])
                except Refusal as e: res = ("REFUSED", e.code)
                except Exception as e: res = ("EXCEPTION", type(e).__name__)
                return res
    def jr(self, **k):
        from stage_a.candidate_s3a.sim_tick_journal import TickJournal
        return TickJournal(os.path.join(tempfile.mkdtemp(), "t.db"), **k)
    def test_9_the_solo_feed_reads_a_conflict_preseeded_journal(self):
        j = self.jr(); j.append("XAUUSD", 1, 1000, 109.0, 140.0, 100.0, 20.0, 2); r = self.run_kind("ml", j); self.assertEqual(r[0], "REFUSED", r)
    def test_10_the_solo_feed_offers_its_ticks_to_the_journal_at_all(self):
        j = self.jr(); self.run_kind("ml", j); self.assertEqual(j.stats()["stored"], 4, j.stats())
    def test_11_a_full_journal_accounts_for_every_offer_not_only_the_first_held_one(self):
        j = self.jr(capacity=1); self.run_kind("fw", j); s = j.stats(); self.assertEqual(s["stored"] + s["pending"], 3, s)
    def test_12_a_late_conflict_at_the_consumed_cut_is_not_ignored(self):
        j = self.jr(); r = self.run_kind("ml", j, label="consumed", hook=lambda jj: jj.append("XAUUSD", 2, 1000, 131.0, 140.0, 100.0, 20.0, 2)); self.assertEqual(r[0], "REFUSED", r)
    def test_13_a_declared_upstream_range_that_was_not_fully_offered_does_not_finish(self):
        j = self.jr(); j.declare_expected("XAUUSD", 1, 4); r = self.run_kind("fw", j); self.assertEqual(r[0], "REFUSED", r)
if __name__ == "__main__": unittest.main()
