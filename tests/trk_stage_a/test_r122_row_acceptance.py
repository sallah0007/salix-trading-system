"""R122 S1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the REAL `RowAcceptor.accept` over the atomic store-bound time source, with REAL OS processes on one SQLite file. Reproduces the #256/#258 family on the strict path: the creation marker is moved away by ANOTHER process while the row HEAD is being installed, at every named transaction point, with a normal and a lost response, restored immediately (transient) or only after the images were saved (persistent). A record exists only if it committed together with a marker that was valid AT THAT COMMIT: there is no disputed record 22 to quarantine, no parent, publication, consumption or re-mint on a held attempt, and a reopen completes once, with the original acceptance time."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, threading, time, unittest
from tests.trk_stage_a import r122_proc as P
from stage_a.candidate_s3a import sim_attempt_time as ATM
from stage_a.errors import Refusal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MARKER = ATM.AtomicAttemptTime.CREATED
def child(db, wrap, h, recover, env=None):
    e = dict(os.environ, PYTHONPATH=ROOT); e.update(env or {})
    return subprocess.Popen([sys.executable, "-B", "-m", "tests.trk_stage_a.r122_proc", "accept", db, "1" if wrap else "0", h, "1" if recover else "0"], cwd=ROOT, env=e, stdout=subprocess.PIPE, text=True)
def out(p): return json.loads(p.communicate()[0].strip().splitlines()[-1])
def key(wrap): return ("SIMULATION/" if wrap else "") + MARKER
def sql_delete(db, k): c = sqlite3.connect(db, timeout=30, isolation_level=None); c.execute("DELETE FROM kv WHERE key=?", (k,)); c.close()
def sql_get(db, k):
    c = sqlite3.connect(db, timeout=30); r = c.execute("SELECT data, etag FROM kv WHERE key=?", (k,)).fetchone(); c.close(); return r
def sql_put(db, k, data):
    c = sqlite3.connect(db, timeout=30, isolation_level=None); c.execute("INSERT OR REPLACE INTO kv(key,data,etag) VALUES(?,?,(SELECT COALESCE(MAX(etag),0)+1 FROM kv))", (k, data)); c.close()
def fresh(wrap=False):
    d = tempfile.mkdtemp(); db = d + "/s.db"; hs = P.build(db, wrap); a, s = P.acceptor(db, wrap, False); s_ = getattr(s, "_i", s); s_.close(); return d, db, hs
def chain(db, wrap, hs): return P.records(db, wrap, hs)[0]      # the three rows of one feature share ONE row journal namespace
class Clean(unittest.TestCase):
    def test_1_a_clean_acceptance_across_processes_commits_the_record_the_proof_and_the_witness_together(self):
        for wrap in (False, True):
            d, db, hs = fresh(wrap); r0 = out(child(db, wrap, hs[0], True)); r1 = out(child(db, wrap, hs[1], True))
            self.assertEqual((r0["ok"], r0["time"], r1["ok"], r1["time"]), (True, 21, True, 22), wrap)
            self.assertEqual([(s, t) for s, t, _ in chain(db, wrap, hs)], [(1, 21), (2, 22)], wrap)
            st = json.loads(sql_get(db, ("SIMULATION/" if wrap else "") + ATM.AtomicAttemptTime.KEY)[0].decode()); self.assertEqual((st["last"], st["generation"]), (22, 2), "the proof generation moved once per winning commit"); self.assertTrue(st["journal_key"].startswith("journal/rowtx/"))
class MarkerMoved(unittest.TestCase):
    def run_case(self, point, lose_ack, persistent, wrap=False):
        d, db, hs = fresh(wrap); mk = key(wrap); data = sql_get(db, mk)[0]; ready, wait = d + "/ready", d + "/wait"
        env = {"R104_PAUSE_AT": point, "R104_PAUSE_READY": ready, "R104_PAUSE_WAIT": wait, "R104_NTH": "1"}
        if lose_ack: env["R122_LOSE_ACK"] = "1"
        p = child(db, wrap, hs[0], True, env); t0 = time.time()
        while not os.path.exists(ready) and time.time() - t0 < 60: time.sleep(0.02)
        if not os.path.exists(ready): p.kill(); self.fail("the child did not reach the pause point %s: %r" % (point, p.communicate()))
        self.assertTrue(os.path.exists(ready), "the child reached the pause point " + point)
        th = threading.Thread(target=sql_delete, args=(db, mk)); th.start(); time.sleep(0.4)
        blocked = th.is_alive()      # another process cannot move the marker while the transaction holds the write lock
        open(wait, "w").write("go"); r = out(p); th.join(30)
        return d, db, hs, mk, data, r, blocked
    def test_2_the_marker_moved_at_every_commit_point_with_a_normal_and_a_lost_response_never_leaves_a_disputed_record(self):
        for point in ("before_begin", "before_read", "after_check", "after_insert", "after_commit"):
            for lose in (False, True):
                for persistent in (False, True):
                    tag = (point, lose, persistent)
                    d, db, hs, mk, data, r, blocked = self.run_case(point, lose, persistent)
                    self.assertEqual(blocked, point in ("before_read", "after_check", "after_insert"), "the delete is excluded by the write lock only INSIDE the transaction (before BEGIN and after COMMIT it is immediate): %r" % (tag,))
                    c = chain(db, False, hs)
                    if point == "before_begin":
                        self.assertFalse(r["ok"], tag); self.assertEqual(c, [], "nothing accepted, nothing written: %r" % (tag,))      # the marker was already gone at the commit: the whole commit failed, then the source HELD
                        self.assertIn(r["code"], ("ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD"), tag)
                    else:
                        self.assertTrue(r["ok"], (tag, r)); self.assertEqual((r["seq"], r["time"]), (1, 21), tag); self.assertEqual([(s, t) for s, t, _ in c], [(1, 21)], "exactly one record, committed WITH a valid marker: %r" % (tag,))
                    self.assertIsNone(sql_get(db, mk), "the other process did delete the marker: %r" % (tag,))
                    img = shutil.copyfile(db, d + "/saved.db")
                    # persistent: the marker stays gone through a reopen, which HOLDS; then it is restored from the saved image
                    if persistent:
                        for _ in range(2):
                            ro = out(child(db, False, hs[1], True)); self.assertFalse(ro["ok"], tag); self.assertEqual(ro["code"], "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", tag)
                            self.assertEqual([(s, t) for s, t, _ in chain(db, False, hs)], [(1, 21)] if point != "before_begin" else [], "a held reopen writes nothing: %r" % (tag,))
                    sql_put(db, mk, data)      # restoration
                    r0 = out(child(db, False, hs[0], True)); r1 = out(child(db, False, hs[1], True)); r1b = out(child(db, False, hs[1], True))
                    self.assertTrue(r0["ok"] and r1["ok"] and r1b["ok"], (tag, r0, r1, r1b))
                    self.assertEqual((r0["seq"], r0["time"]), (1, 21), tag)      # the original acceptance time is preserved (a replay mints nothing)
                    self.assertEqual((r1["seq"], r1["time"], r1b["time"], r1["record_hash"] == r1b["record_hash"]), (2, 22, 22, True), tag)
                    self.assertEqual([(s, t) for s, t, _ in chain(db, False, hs)], [(1, 21), (2, 22)], tag)
    def test_3_the_same_over_the_physical_simulation_prefix(self):
        d, db, hs, mk, data, r, blocked = self.run_case("after_insert", True, True, wrap=True)
        self.assertTrue(blocked and r["ok"] and r["time"] == 21); self.assertTrue(mk.startswith("SIMULATION/")); self.assertEqual([(s, t) for s, t, _ in chain(db, True, hs)], [(1, 21)])
class Crash(unittest.TestCase):
    def test_4_a_process_killed_at_each_commit_point_leaves_nothing_or_exactly_one_record_and_the_fresh_run_completes_once(self):
        for point in ("before_begin", "before_read", "after_check", "after_insert", "after_commit"):
            d, db, hs = fresh(); p = child(db, False, hs[0], True, {"R104_CRASH_AT": point, "R104_NTH": "1"}); p.communicate()
            self.assertEqual(p.returncode, 97, point)
            n = len(chain(db, False, hs)); self.assertEqual(n, 1 if point == "after_commit" else 0, "a kill before the COMMIT leaves nothing, after it exactly one record: " + point)
            r = out(child(db, False, hs[0], True)); r2 = out(child(db, False, hs[1], True)); self.assertTrue(r["ok"] and r2["ok"], point)
            self.assertEqual((r["time"], r2["time"]), (21, 22), point); self.assertEqual([(s, t) for s, t, _ in chain(db, False, hs)], [(1, 21), (2, 22)], point)
class Strict(unittest.TestCase):
    def test_5_the_split_source_is_held_outside_the_legacy_scope_and_the_atomic_source_needs_the_journal_store(self):
        from tests.trk_stage_a import test_r53_row_acceptance as W
        s, js, rows, outr, _a = W.rig(); h = outr[0][1].row_hash
        from stage_a.storage.object_store import InMemoryObjectStore
        from stage_a.tracker import row_acceptance as RA
        ts = ATM.DurableAttemptTime(ATM.MemBackend(), start=20, fence=60, witness=InMemoryObjectStore()); a = RA.RowAcceptor(js, rows, W.T, ts, W.CP())
        with self.assertRaises(Refusal) as c: W.acc(a, h)
        self.assertEqual(c.exception.code, "STRICT_ROW_ACCEPTANCE_REQUIRES_THE_ATOMIC_TIME_PROOF_HELD"); self.assertEqual(ts.last(), 20, "nothing was minted")
        other = InMemoryObjectStore(); at = ATM.AtomicAttemptTime(start=20, fence=60).bind(other)
        with self.assertRaises(Refusal) as c: RA.RowAcceptor(js, rows, W.T, at, W.CP())
        self.assertEqual(c.exception.code, "ATOMIC_TIME_SOURCE_NOT_IN_THE_JOURNAL_STORE_HELD")
        with self.assertRaises(Refusal) as c: ATM.AtomicAttemptTime(start=20, fence=60).mint()
        self.assertEqual(c.exception.code, "ATTEMPT_TIME_ATOMIC_SOURCE_CANNOT_MINT_OUTSIDE_THE_COMMIT_HELD")
if __name__ == "__main__": unittest.main()
