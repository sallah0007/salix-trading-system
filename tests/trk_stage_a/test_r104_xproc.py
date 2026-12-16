"""R104 S3: durable cross-process conditional publication (B14-16 B18 B21 B23 D5 D18 TR-08 TR-11; SIM; CODER_AUTHORED_EXECUTION; strict opt-in; `qualified` stays False).
FOUND on R103 `9f71c8ae`: the publication condition and the insertion were ONE step only inside ONE process (`sim_prerequisites` boundary lock). A second process sharing the durable state was not excluded (R103 named limit; Manager R104 item 3).
R104: `sim_durable_store.DurableObjectStore` (shared sqlite SIM store) keeps the versioned inputs AND the records in one database; `insert_conditional` evaluates the condition and inserts in ONE `BEGIN IMMEDIATE` transaction and every revoker (`set_input`) takes the same write lock. These tests spawn SEPARATE interpreters (`tools/r104_xproc_worker.py`) that share only the file. TEST-STORE PROOF: this is a SIM file store, NOT a provider or production qualification."""
import json, os, subprocess, sys, tempfile, time, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); W = os.path.join(ROOT, "tools", "r104_xproc_worker.py")
def env(**k): e = dict(os.environ); e["PYTHONPATH"] = ROOT; e.update(k); return e
def spawn(*a, **k): return subprocess.Popen([sys.executable, "-B", W, *a], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env(**k), cwd=ROOT)
def done(p, ok=(0,)):
    o, e = p.communicate(timeout=170)
    if p.returncode not in ok: raise AssertionError((p.returncode, e[-600:]))
    ls = [l for l in o.splitlines() if l.startswith("{")]; return p.returncode, (json.loads(ls[-1]) if ls else None)
def run(*a, **k): return done(spawn(*a, **k))[1]
def wait_file(f, t=90):
    t0 = time.time()
    while not os.path.exists(f):
        if time.time() - t0 > t: raise AssertionError("barrier file never appeared " + f)
        time.sleep(0.02)
def inspect(db): return run("inspect", db)
class Cross(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(); self.db = self.d + "/s.db"
    def test_1_concurrent_publishers_in_separate_processes_create_exactly_one_effect(self):
        ps = [spawn("publish", self.db, "--tag", "w%d" % i) for i in range(4)]; res = [done(p)[1] for p in ps]
        self.assertEqual(sum(r["writes"] for r in res), 1, res); self.assertTrue(all(r["status"] == "VERIFIED" and r["code"] is None and r["effects"] == 1 for r in res), res); self.assertEqual(len(inspect(self.db)["keys"]), 1); self.assertEqual(len({r["pid"] for r in res}), 4)
    def test_2_withdrawal_wins_when_it_lands_before_the_insertion_and_nothing_is_written(self):
        w, rd = self.d + "/go", self.d + "/ready"; p = spawn("publish", self.db, "--wait", w, "--ready", rd); wait_file(rd)
        run("revoke", self.db, "HEALTH"); open(w, "w").write("go"); res = done(p)[1]
        self.assertIsNotNone(res["code"], res); self.assertIn("HELD", res["code"]); self.assertEqual((res["writes"], res["effects"]), (0, 0)); self.assertEqual(inspect(self.db)["keys"], [])
        run("restore", self.db, "HEALTH"); z = run("publish", self.db); self.assertEqual((z["code"], z["writes"], z["effects"]), (None, 1, 1))      # restored: the exact attempt now publishes once
    def test_3_publication_wins_then_a_later_withdrawal_removes_nothing_and_a_replay_adds_nothing(self):
        z = run("publish", self.db); self.assertEqual((z["writes"], z["effects"]), (1, 1)); before = inspect(self.db)["keys"]
        run("revoke", self.db, "APPROVAL"); self.assertEqual(inspect(self.db)["keys"], before); self.assertEqual(inspect(self.db)["inputs"]["APPROVAL"][3], None)      # history is preserved; the CURRENT input is withdrawn
        r = run("publish", self.db); self.assertEqual((r["writes"], r["effects"]), (0, 1), r)      # exact replay of the committed record: no second receipt
    def test_4_a_version_move_between_the_guard_and_the_insertion_in_another_process_is_held_even_when_the_value_is_restored(self):
        w, rd = self.d + "/go", self.d + "/ready"; p = spawn("publish", self.db, R104_PAUSE_AT="before_begin", R104_PAUSE_READY=rd, R104_PAUSE_WAIT=w); wait_file(rd)
        run("revoke", self.db, "AUTHORITY"); run("restore", self.db, "AUTHORITY"); open(w, "w").write("go"); res = done(p)[1]      # ABA across processes: the value is True again but the version moved
        self.assertIn("VERSION_MOVED_AT_THE_INSERTION_HELD", res["code"] or "", res); self.assertEqual((res["writes"], res["effects"]), (0, 0)); self.assertEqual(inspect(self.db)["keys"], [])
    def test_5_an_identity_change_by_another_process_is_held_in_the_strict_joint_mode(self):
        run("publish", "%s" % (self.d + "/pre.db"))      # warm: the world builds and publishes in its own file
        run("identity", self.db, "AUTHORITY", "OTHER-ID"); res = run("publish", self.db, "--joint"); self.assertIn("JOINT_AUTHORITY_IDENTITY_OR_SCOPE_NOT_THE_EXPECTED_HELD", res["code"] or "", res); self.assertEqual((res["writes"], res["effects"]), (0, 0))
    def test_6_a_crash_at_each_critical_point_leaves_either_nothing_or_exactly_the_one_record_and_an_exact_retry_adds_no_duplicate(self):
        for point, committed in (("before_begin", 0), ("after_check", 0), ("after_insert", 0), ("after_commit", 1)):
            db = "%s/%s.db" % (self.d, point); p = spawn("publish", db, R104_CRASH_AT=point); rc, _ = done(p, ok=(97,)); self.assertEqual(rc, 97, point)
            self.assertEqual(len(inspect(db)["keys"]), committed, point)      # the shared state shows ONLY a committed record (never a partial one)
            r = run("publish", db); self.assertEqual((r["code"], r["effects"], r["status"]), (None, 1, "VERIFIED"), (point, r)); self.assertEqual(r["writes"], 1 - committed, point)
            r2 = run("publish", db); self.assertEqual((r2["writes"], r2["effects"]), (0, 1), point)      # repeated restart: still one
    def test_7_a_lost_acknowledgement_is_ambiguous_to_the_caller_but_the_record_is_committed_and_the_retry_is_exact(self):
        r = run("publish", self.db, "--lose-ack"); self.assertEqual((r["code"], r["effects"]), ("UNKNOWN_COMMIT", 1), r); self.assertEqual(len(inspect(self.db)["keys"]), 1)
        r2 = run("publish", self.db); self.assertEqual((r2["code"], r2["writes"], r2["effects"], r2["status"]), (None, 0, 1, "VERIFIED"), r2)
    def test_8_a_revoker_and_publishers_racing_leave_either_one_committed_record_or_none_never_a_partial_state(self):
        for i in range(3):
            db = "%s/race%d.db" % (self.d, i); run("inspect", db)
            ps = [spawn("publish", db, "--tag", "p%d" % j) for j in range(2)]; rv = spawn("revoke", db, "HEALTH"); res = [done(p)[1] for p in ps]; done(rv); ks = inspect(db)["keys"]
            self.assertLessEqual(len(ks), 1, res); self.assertTrue(all((r["effects"] in (0, 1)) and (r["code"] is None or "HELD" in r["code"]) for r in res), res)
            self.assertEqual(sum(r["writes"] for r in res), len(ks), res)      # a reported write is exactly a committed record; a held attempt wrote nothing
class AugmentedCross(unittest.TestCase):
    """the FW+ML augmented consume (desk record, prepared put, commit put) over the SHARED durable issuer role; each process rebuilds the same deterministic world and only the issuer role is shared"""
    def setUp(self): self.d = tempfile.mkdtemp(); self.db = self.d + "/a.db"
    def test_12_concurrent_augmented_publishers_leave_the_single_set_of_records_and_each_record_is_written_once(self):
        solo = run("publish-aug", self.d + "/solo.db"); self.assertEqual((solo["code"], solo["effects"], solo["writes"], solo["status"]), (None, 2, 3, "VERIFIED"), solo)
        ps = [spawn("publish-aug", self.db, "--tag", "a%d" % i) for i in range(3)]; res = [done(p)[1] for p in ps]
        self.assertTrue(all(r["code"] is None and r["status"] == "VERIFIED" and r["effects"] == 2 and r["records"] == solo["records"] for r in res), res); self.assertEqual(sum(r["writes"] for r in res), 3, res)      # desk + prepared + commit exactly once across the processes
    def test_13_a_withdrawal_in_another_process_before_the_effect_holds_the_augmented_publication_with_no_effect_record(self):
        w, rd = self.d + "/go", self.d + "/ready"; p = spawn("publish-aug", self.db, "--wait", w, "--ready", rd); wait_file(rd); run("revoke", self.db, "HEALTH"); open(w, "w").write("go"); res = done(p)[1]
        self.assertIn("HELD", res["code"] or "", res); self.assertEqual((res["effects"], res["writes"]), (0, 0), res)
    def test_14_a_crash_between_the_prepared_put_and_the_commit_put_is_completed_by_an_exact_retry_without_a_duplicate(self):
        db = self.d + "/c.db"; p = spawn("publish-aug", db, R104_CRASH_AT="before_begin", R104_NTH="3"); rc, _ = done(p, ok=(97,)); self.assertEqual(rc, 97)      # armed insertions: 1 desk, 2 prepared, 3 commit
        ks = [k for k in inspect(db)["keys"] if k.startswith("SIMULATION/fwml/effect/")]; self.assertEqual(len(ks), 1, ks)      # the prepared record is committed; the commit record is not
        r = run("publish-aug", db); self.assertEqual((r["code"], r["effects"], r["status"]), (None, 2, "VERIFIED"), r); r2 = run("publish-aug", db); self.assertEqual((r2["writes"], r2["effects"]), (0, 2), r2)
    def test_15_a_crash_after_the_last_commit_before_the_acknowledgement_leaves_the_complete_state_and_a_retry_writes_nothing(self):
        db = self.d + "/k.db"; p = spawn("publish-aug", db, R104_CRASH_AT="after_commit", R104_NTH="3"); rc, _ = done(p, ok=(97,)); self.assertEqual(rc, 97)
        r = run("publish-aug", db); self.assertEqual((r["code"], r["effects"], r["status"], r["writes"]), (None, 2, "VERIFIED", 0), r)
class Store(unittest.TestCase):
    def setUp(self):
        from stage_a.candidate_s3a import sim_durable_store as D
        self.D = D; self.d = tempfile.mkdtemp(); self.st = D.DurableObjectStore(self.d + "/u.db")
    def test_9_object_store_protocol_conditional_create_and_replace_and_prefix_listing(self):
        st = self.st; self.assertTrue(st.put_if_absent("a/1", b"x")); self.assertFalse(st.put_if_absent("a/1", b"y")); v, e = st.get("a/1"); self.assertEqual(v, b"x")
        self.assertFalse(st.put_if_match("a/1", b"z", e + 99)); self.assertTrue(st.put_if_match("a/1", b"z", e)); self.assertEqual(st.get("a/1")[0], b"z"); st.put_if_absent("b/1", b"q"); self.assertEqual(st.list_prefix("a/"), ["a/1"]); self.assertIsNone(st.get("nope"))
        with self.assertRaises(Exception): st._d["a/1"] = (b"w", 1)      # the compatibility view is read-only
    def test_10_a_refused_condition_rolls_the_whole_transaction_back_and_a_declaration_never_resets_a_revocation(self):
        from stage_a.errors import Refusal
        st = self.st; st.declare_input("HEALTH", "I", "S", True); st.set_input("HEALTH", None); st.declare_input("HEALTH", "I", "S", True); self.assertEqual(st.current_inputs()["HEALTH"][3:], (2, None))      # the re-declaration did not restore it
        def bad(): raise Refusal("x", code="COND_REFUSED")
        with self.assertRaises(Refusal): st.insert_conditional("k/1", b"v", bad)
        self.assertEqual(st.list_prefix(""), []); self.assertTrue(st.insert_conditional("k/1", b"v", lambda: None)); self.assertFalse(st.insert_conditional("k/1", b"other", lambda: None)); self.assertEqual(st.get("k/1")[0], b"v")
        with self.assertRaises(Refusal) as c: st.set_input("UNDECLARED", True)
        self.assertEqual(c.exception.code, "SIM_DURABLE_INPUT_UNDECLARED_HELD")
class Unsupported(unittest.TestCase):
    """unsupported stores are held BEFORE any write; the native in-memory controls are preserved"""
    def test_11_a_durable_store_refuses_an_in_memory_boundary_and_a_foreign_durable_boundary_and_an_in_memory_store_refuses_a_durable_boundary(self):
        from stage_a.errors import Refusal
        from stage_a.storage.object_store import InMemoryObjectStore as M
        from stage_a.candidate_s3a import sim_prerequisites as PQ, sim_durable_store as D
        d = tempfile.mkdtemp(); a = D.DurableObjectStore(d + "/a.db"); b = D.DurableObjectStore(d + "/b.db"); bb = PQ.DurableBoundary(b); mem = M(); PQ.install(a); PQ.install(mem)
        def attempt(store, lock):
            with PQ.conditioned(store, lambda k: None, lock): 
                try: store.put_if_absent("k/1", b"v"); return None
                except Refusal as e: return e.code
        self.assertEqual(attempt(a, PQ.Boundary().lock), "SIM_PREREQ_DURABLE_STORE_NEEDS_ITS_OWN_DURABLE_BOUNDARY_HELD"); self.assertEqual(attempt(a, bb.lock), "SIM_PREREQ_DURABLE_STORE_NEEDS_ITS_OWN_DURABLE_BOUNDARY_HELD"); self.assertEqual(attempt(mem, bb.lock), "SIM_PREREQ_DURABLE_BOUNDARY_NEEDS_A_DURABLE_STORE_HELD")
        self.assertEqual((a.list_prefix(""), mem.list_prefix("")), ([], []))
        self.assertEqual(attempt(mem, PQ.Boundary().lock), None); self.assertEqual(mem.list_prefix(""), ["k/1"])      # the native in-memory control still publishes
        with self.assertRaises(Refusal): PQ.DurableBoundary(mem)
if __name__ == "__main__": unittest.main()
