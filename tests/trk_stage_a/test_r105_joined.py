"""R105 item 5: the JOINED connected flow in SPAWNED processes (B14-16 B18 B21 B23 D5 D18 TR-08 TR-11; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; strict opt-in).
FOUND on R104 `4412002a`: the augmented spawned worker used `Feed.new(issuer_store=...)` and wired the boundary by hand; `new_connected` had no `issuer_store`, so the NORMAL connected entry was never exercised over the shared durable store.
R105: `Feed.new_connected / compose_connected / compose` accept `issuer_store`; `tools/r104_xproc_worker.py publish-conn` runs ONE joined flow per process: new_connected(issuer_store=durable) -> run -> independent CUR witness -> compose_connected -> SimFwMlConsume -> sim_sources.connect (durable boundary, strict, locked) -> Composite.run (guard, prepare, commit) -> seal.
LABELS (each output line carries `flow`): REAL = the calls above; FIXTURE = SimFixtureSources, the deterministic RouteWorld raw input, the in-memory witness; OMITTED = Gateway, production FW/ML, a durable seal store (the seal is process-local). Separate fixture runs are NOT credited as one flow: every assertion below reads one process's own joined output."""
import os, tempfile, unittest
from .test_r104_xproc import spawn, done, run, wait_file, inspect
FLOW = "REAL:new_connected+issuer_store>compose_connected>connect>Composite.run,SimulatedGateway.resolve_window(SIM fixture of the governed exchange);FIXTURE:SimFixtureSources,RouteWorld,witness,SimulatedGateway;OMITTED:response-package check_response,positive-L2 require_positive,appointed Gateway/exchange,production FW/ML,durable seal store"      # R106 dated open edit: the R105 label said OMITTED:Gateway; measured calls show the SIM Gateway IS exercised (see test_r106_joined)
class Joined(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(); self.db = self.d + "/j.db"
    def test_1_one_process_runs_the_whole_connected_flow_once_and_labels_it(self):
        r = run("publish-conn", self.db); self.assertEqual((r["code"], r["recovery"], r["commits"], r["seals"]), (None, "ELIGIBLE", 1, 1), r); self.assertEqual(r["flow"], FLOW)
    def test_2_concurrent_connected_processes_create_exactly_one_commit_and_a_replay_adds_nothing(self):
        ps = [spawn("publish-conn", self.db, "--tag", "w%d" % i) for i in range(3)]; res = [done(p)[1] for p in ps]
        self.assertTrue(all(r["code"] is None and r["commits"] == 1 for r in res), res); keys = inspect(self.db)["keys"]; z = run("publish-conn", self.db); self.assertEqual(inspect(self.db)["keys"], keys); self.assertEqual(z["commits"], 1)
    def test_3_a_withdrawal_from_another_process_while_the_connected_consume_is_paused_wins_and_nothing_commits(self):
        w, rd = self.d + "/go", self.d + "/ready"; p = spawn("publish-conn", self.db, "--wait", w, "--ready", rd); wait_file(rd, 150)
        run("revoke", self.db, "HEALTH"); open(w, "w").write("go"); res = done(p)[1]
        self.assertIsNotNone(res["code"], res); self.assertIn("HELD", res["code"]); self.assertEqual((res["commits"], res["seals"]), (0, 0)); self.assertFalse([k for k in inspect(self.db)["keys"] if k.endswith("/commit")])
        run("restore", self.db, "HEALTH"); z = run("publish-conn", self.db); self.assertEqual((z["code"], z["commits"], z["seals"]), (None, 1, 1), "restored: the exact flow now publishes once")
    def test_4_the_witness_revoked_inside_the_spawned_flow_stops_every_later_effect(self):
        r = run("publish-conn", self.db, "--revoke-witness", "after_consume"); self.assertIn("CONNECTED_RECOVERY_NOT_CURRENT", str(r["code"])); self.assertEqual((r["commits"], r["seals"]), (0, 0), r); self.assertTrue(r["recovery"].startswith("HELD:"), r)
        z = run("publish-conn", self.db); self.assertEqual((z["code"], z["commits"]), (None, 1), "a legitimate process afterwards still completes: history was not corrupted by the held one")
    def test_5_a_hard_crash_at_each_armed_insertion_then_restart_ends_with_exactly_one_commit(self):
        for n in ("1", "2", "3"):
            db = "%s/c%s.db" % (self.d, n); rc, _ = done(spawn("publish-conn", db, R104_CRASH_AT="after_commit", R104_NTH=n), ok=(97,)); self.assertEqual(rc, 97, n)
            z = run("publish-conn", db); self.assertEqual((z["code"], z["commits"], z["recovery"]), (None, 1, "ELIGIBLE"), (n, z)); self.assertEqual(run("publish-conn", db)["commits"], 1, "replay adds nothing")
    def test_6_a_lost_acknowledgement_is_an_unknown_commit_and_the_exact_retries_complete_once_and_then_add_nothing(self):
        r = run("publish-conn", self.db, "--lose-ack"); self.assertEqual(r["code"], "UNKNOWN_COMMIT", r); self.assertEqual(r["commits"], 0, "the flow stopped at the first (acknowledgement-lost) write; nothing later was written")
        z = run("publish-conn", self.db); self.assertEqual((z["code"], z["commits"], z["effects"]), (None, 1, 2)); n = inspect(self.db)["keys"]; y = run("publish-conn", self.db); self.assertEqual((y["commits"], y["effects"]), (1, 2)); self.assertEqual(inspect(self.db)["keys"], n, "a further retry added no record")
    def test_7_the_legacy_unconnected_modes_are_unchanged_and_isolated(self):
        r = run("publish", self.db); self.assertEqual((r["code"], r["writes"]), (None, 1)); r2 = run("publish-aug", self.d + "/a.db"); self.assertIsNone(r2["code"], r2)
if __name__ == "__main__": unittest.main()
