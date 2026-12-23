"""R131 item 3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on fec71193 re-derived: in `MS.HOOKS['before_write']` a child process opened the journal through a SYMLINK to `j.path` and appended Gold 1 bid 109 against the stored 104; `j.stats()['conflicts']` was 1 INSIDE the hook and the standalone record and ML used still completed, because the cross-process fence file was named from the PATH STRING (`<path>.fence.<hash>`): another spelling of the same file took another lock. Also on fec71193: the JOURNAL_ID row was excluded from the manifest, so deleting, replacing or duplicating it in a published database still verified clean, and two journals with the same economic content (different identity) published the same manifest, so B could be recovered under A's anchor; and a second publisher removed the first publisher's in-progress database between its first link and its marker. Repair: the lock is named from the open storage identity (device, inode), the identity is pinned at open, the manifest names exactly one journal identity, and one publisher at a time owns a directory from first link to marker."""
import os, shutil, sqlite3, subprocess, sys, tempfile, threading, time, unittest
from .test_r129_intake import trial, J, KW, TICKS
from .test_r130_fence import child as _child, done, CHILD, ROOT
from stage_a.candidate_s3a import sim_ml_standalone as MS, sim_tick_journal as TJ
from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T
from stage_a.errors import Refusal
def spawn(path, ins, seq, bid):
    p = subprocess.Popen([sys.executable, "-B", "-c", CHILD, path, ins, str(seq), str(bid)], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "READY"; return p
def alias(j, kind):
    d = tempfile.mkdtemp(); a = os.path.join(d, "alias.db")
    (os.symlink if kind == "symlink" else os.link)(j.path, a); return a
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
class SameFile(unittest.TestCase):
    def test_1_a_symlink_or_hard_link_spelling_of_the_journal_waits_at_the_standalone_put(self):
        for kind in ("symlink", "hardlink"):
            j = J(); a = alias(j, kind); real = MS.HOOKS.get("before_write"); seen = {}
            def inj():
                if "p" not in seen: seen["p"] = spawn(a, "XAUUSD", 1, 109.0); time.sleep(0.6); seen["blocked"] = seen["p"].poll() is None; seen["inside"] = j.stats()["conflicts"]
            MS.HOOKS["before_write"] = inj
            try: o = trial("ml", j)
            finally:
                if real is None: MS.HOOKS.pop("before_write", None)
                else: MS.HOOKS["before_write"] = real
            self.assertTrue(seen["blocked"], kind); self.assertEqual(seen["inside"], 0, (kind, "the conflict is NOT inside the hook")); self.assertEqual((done(seen["p"], 20) or "").split()[-1:], ["CONFLICT"], kind)
            self.assertEqual((o["solo"], j.stats()["conflicts"]), (1, 1), (kind, "the write was ordered before the conflict; the conflict is recorded after it"))
    def test_2_a_file_replaced_behind_the_path_is_a_typed_hold_not_the_old_lock(self):
        j = J(); j.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW); other = J(); os.replace(other.path, j.path)
        self.assertEqual(code(j.append, "XAUUSD", 2, 1000, 105.0, 140.0, 100.0, 20.0, 2, False, **KW), "SIM_TICK_JOURNAL_STORAGE_REPLACED_BEHIND_THE_PATH")
        with self.assertRaises(Refusal) as cm: j.fence(("XAUUSD",)).__enter__()
        self.assertEqual(cm.exception.code, "SIM_TICK_JOURNAL_STORAGE_REPLACED_BEHIND_THE_PATH")
class Identity(unittest.TestCase):
    def pub(self, j):
        d = tempfile.mkdtemp(); a = j.publish(d); return d, a
    def test_3_deleting_replacing_or_duplicating_the_identity_row_in_a_published_database_is_refused_in_both_recover_modes(self):
        for name, sql in (("delete", "DELETE FROM incidents WHERE kind='JOURNAL_ID'"), ("replace", "UPDATE incidents SET instrument='ff' || substr(instrument, 3) WHERE kind='JOURNAL_ID'"), ("duplicate", "INSERT INTO incidents(kind, instrument, src_seq, detail) SELECT kind, instrument, src_seq, detail FROM incidents WHERE kind='JOURNAL_ID'")):
            for purpose in ("HISTORICAL", "CURRENT_WRITER"):
                j = J(); j.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW); d, a = self.pub(j); db = os.path.join(d, "gen-%d.db" % a["generation"]); c = sqlite3.connect(db); c.execute(sql); c.commit(); c.close()
                got = code(T.recover, d, a, os.path.join(tempfile.mkdtemp(), "r.db"), None, purpose); self.assertIsNotNone(got, (name, purpose)); self.assertTrue(got.startswith("SIM_TICK_JOURNAL_"), (name, purpose, got))
    def test_4_a_clean_published_generation_recovers_with_its_own_identity_in_both_modes(self):
        j = J(); j.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW); d, a = self.pub(j)
        for purpose in ("HISTORICAL", "CURRENT_WRITER"): r = T.recover(d, a, os.path.join(tempfile.mkdtemp(), "r.db"), None, purpose); self.assertEqual(r.anchor(), j.anchor(), purpose)
    def test_5_the_same_bytes_under_another_identity_cannot_be_recovered_under_the_anchor(self):
        a_, b_ = J(), J()
        for x in (a_, b_): x.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW)
        self.assertEqual(a_.digest(), b_.digest(), "the economic content is identical"); self.assertNotEqual(a_.anchor(), b_.anchor())
        da, aa = self.pub(a_); db_, ab = self.pub(b_); self.assertNotEqual(aa["manifest_sha"], ab["manifest_sha"], "the manifest names the journal")
        shutil.copy(os.path.join(db_, "gen-%d.db" % ab["generation"]), os.path.join(da, "gen-%d.db" % aa["generation"]))
        self.assertIsNotNone(code(T.recover, da, aa, os.path.join(tempfile.mkdtemp(), "r.db")), "B's database under A's anchor and sidecar is refused")
    def test_6_two_publishers_after_the_first_link_and_before_the_marker_never_overwrite_each_other(self):
        a_, b_ = J(), J()
        for x in (a_, b_): x.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW)
        d = tempfile.mkdtemp(); real = os.link; entered, gate = threading.Event(), threading.Event(); res = {}
        def link(x, y):
            r = real(x, y)
            if y.endswith(".db") and threading.current_thread().name == "PUB1" and not entered.is_set(): entered.set(); gate.wait(15)
            return r
        def pub(name, j):
            try: res[name] = j.publish(d)
            except Refusal as e: res[name] = e.code
        TJ.os.link = link
        try:
            t1 = threading.Thread(target=pub, args=("1", a_), name="PUB1"); t1.start(); self.assertTrue(entered.wait(10))
            t2 = threading.Thread(target=pub, args=("2", b_), name="PUB2"); t2.start(); time.sleep(0.8); gate.set(); t1.join(30); t2.join(30)
        finally: TJ.os.link = real
        self.assertIsInstance(res["1"], dict); self.assertEqual(res["2"], "SIM_TICK_JOURNAL_GENERATION_ALREADY_PUBLISHED")
        r = T.recover(d, res["1"], os.path.join(tempfile.mkdtemp(), "r.db")); self.assertEqual(r.anchor(), a_.anchor(), "the committed generation is the FIRST publisher's, recovered under its own anchor")
    def test_7_a_duplicated_identity_in_a_live_journal_is_not_the_first_one(self):
        j = J(); c = sqlite3.connect(j.path); c.execute("INSERT INTO incidents(kind, instrument, src_seq, detail) VALUES('JOURNAL_ID', 'dup', -1, 'created')"); c.commit(); c.close()
        self.assertEqual(code(j.anchor), "SIM_TICK_JOURNAL_JOURNAL_IDENTITY_NOT_UNIQUE")
if __name__ == "__main__": unittest.main()
