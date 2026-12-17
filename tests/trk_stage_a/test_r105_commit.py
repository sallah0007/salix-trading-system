"""R105 item 3 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; TEST-STORE proof only): failed COMMIT recovery and BEGIN IMMEDIATE entry exclusion.
FOUND on R104 `4412002a` (Manager, reproduced): a reader transaction held open after SELECT on a second connection, writer busy_timeout 30 ms: `insert_conditional` blocked at COMMIT and raised, but both `_tx` and `in_transaction` stayed true; after the reader was released the next insert returned True and a withdrawal returned normally, and closing and reopening lost BOTH (the first write was also reported as a success of the next call). A deferred BEGIN allowed an early withdrawal by a second process.
R105 labels (exact): REAL_SQLITE_READER_LOCK = a second sqlite3 connection holding a read transaction (a real database lock, not a mock); SIMULATED_ROLLBACK_FAILURE = a connection wrapper that makes COMMIT and ROLLBACK raise (a labelled SIM, not a real sqlite fault); REAL_SECOND_PROCESS = a spawned worker."""
import os, sqlite3, tempfile, unittest
from stage_a.errors import Refusal, UnknownCommit
from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
from .test_r104_xproc import spawn, done, run, wait_file, inspect
from .test_r104_joint import code_of
class FailedCommit(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.db = self.d + "/s.db"; self.ds = DurableObjectStore(self.db, busy_ms=30); self.ds.declare_input("APPROVAL", "ID", "S", True)
        self.reader = sqlite3.connect(self.db, isolation_level=None); self.reader.execute("BEGIN"); self.reader.execute("SELECT * FROM kv").fetchall()      # REAL_SQLITE_READER_LOCK
    def tearDown(self):
        try: self.reader.close()
        except Exception: pass
    def test_1_a_blocked_commit_is_a_typed_not_applied_hold_and_leaves_no_open_transaction(self):
        got = code_of(lambda: self.ds.insert_conditional("k1", b"v1", lambda: None)); self.assertEqual(got, "SIM_DURABLE_COMMIT_FAILED_NOT_APPLIED_HELD")
        self.assertFalse(self.ds._tx); self.assertFalse(self.ds._c.in_transaction); self.assertIsNone(self.ds.get("k1"), "nothing visible")
    def test_2_after_the_reader_is_released_an_exact_retry_applies_once_and_a_withdrawal_is_durable_across_close_and_reopen(self):
        self.assertIsNotNone(code_of(lambda: self.ds.insert_conditional("k1", b"v1", lambda: None))); self.assertIsNotNone(code_of(lambda: self.ds.set_input("APPROVAL", None)), "the withdrawal is also reported as NOT applied while the lock is held")
        self.reader.execute("ROLLBACK"); self.assertIs(self.ds.insert_conditional("k1", b"v1", lambda: None), True, "the exact retry is the first and only creation"); self.assertIs(self.ds.insert_conditional("k1", b"v1", lambda: None), False, "a second retry is a no-op")
        self.ds.set_input("APPROVAL", None); self.ds.close(); r = DurableObjectStore(self.db); self.assertEqual(r.get("k1")[0], b"v1", "the record survives close and reopen"); self.assertIsNone(r.current_inputs()["APPROVAL"][4], "so does the withdrawal"); self.assertEqual(r.current_inputs()["APPROVAL"][3], 2)
    def test_3_the_reported_success_of_a_later_call_never_covers_an_earlier_failed_write(self):
        self.assertIsNotNone(code_of(lambda: self.ds.insert_conditional("lost", b"x", lambda: None))); self.reader.execute("ROLLBACK"); self.assertIs(self.ds.insert_conditional("other", b"y", lambda: None), True)
        self.ds.close(); r = DurableObjectStore(self.db); self.assertIsNone(r.get("lost"), "the failed write was never silently joined to the next transaction"); self.assertEqual(r.get("other")[0], b"y")
class Uncertain(unittest.TestCase):
    def test_4_an_unconfirmed_rollback_drops_the_connection_reports_UnknownCommit_and_the_store_stays_usable(self):
        d = tempfile.mkdtemp(); ds = DurableObjectStore(d + "/s.db"); real = ds._c
        class Wrap:      # SIMULATED_ROLLBACK_FAILURE
            def __init__(s, c): s.c = c
            def execute(s, sql, *a):
                if sql in ("COMMIT", "ROLLBACK"): raise sqlite3.OperationalError("simulated " + sql + " failure")
                return s.c.execute(sql, *a)
            def close(s): return s.c.close()
        ds._c = Wrap(real)
        with self.assertRaises(UnknownCommit): ds.insert_conditional("k", b"v", lambda: None)
        self.assertFalse(ds._tx); self.assertIsNot(ds._c, real, "the connection was dropped and re-opened"); self.assertEqual(type(ds._c).__name__, "Connection")
        r = ds.get("k"); self.assertIn(r, (None,), "the SIM failure happened before the real COMMIT: not applied"); self.assertIs(ds.insert_conditional("k", b"v", lambda: None), True, "the exact retry applies")
    def test_5_busy_timeout_is_typed_and_bounded_and_a_malformed_bound_is_held(self):
        for bad in (-1, 1.5, "30", True, None): self.assertEqual(code_of(lambda bad=bad: DurableObjectStore(tempfile.mkdtemp() + "/s.db", busy_ms=bad)), "SIM_DURABLE_STORE_BUSY_TIMEOUT_MALFORMED_HELD", repr(bad))
class EntryExclusion(unittest.TestCase):
    def test_6_a_second_process_withdrawal_is_excluded_at_entry_while_a_publisher_is_inside_the_condition_before_its_first_read_and_succeeds_after_release(self):
        d = tempfile.mkdtemp(); db = d + "/s.db"; w, rd = d + "/go", d + "/ready"
        p = spawn("publish", db, R104_PAUSE_AT="before_read", R104_PAUSE_READY=rd, R104_PAUSE_WAIT=w); wait_file(rd)      # REAL_SECOND_PROCESS paused INSIDE the write transaction, BEFORE the condition's first read
        v0 = inspect(db)["inputs"]["APPROVAL"]
        r = run("revoke", db, "APPROVAL", "--busy-ms", "300"); self.assertEqual((r["ok"], r.get("code")), (False, "SIM_DURABLE_STORE_BUSY_AT_ENTRY_HELD"), r)
        self.assertEqual(inspect(db)["inputs"]["APPROVAL"], v0, "the excluded withdrawal changed nothing"); open(w, "w").write("go"); res = done(p)[1]
        self.assertEqual((res["code"], res["writes"], res["effects"]), (None, 1, 1), "the publisher saw the state it began with and published once")
        self.assertEqual(run("revoke", db, "APPROVAL", "--busy-ms", "300"), {"ok": True}); self.assertIsNone(inspect(db)["inputs"]["APPROVAL"][3], "after release the withdrawal succeeds"); self.assertEqual(len(inspect(db)["keys"]), 1, "history preserved")
if __name__ == "__main__": unittest.main()
