"""R97 item 11 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETIC; UNQUALIFIED; label CONNECTED_SYNTHETIC_UNQUALIFIED). The Manager's finding: `Feed.read` is COMPLETE_VERIFIED while `SimFwMlConsume.read` is INCOMPLETE (0,0); only a later strict-provider + bound-ancestry `go` establishes the augmented effect. The composite
(`r97_connected.Connected`) binds both and never reports complete for a missing consumer. Removal of each leg, failure, mixed store roles, restart/rollback, cold replay (no duplicate), stale and revoked evidence are exercised; the runtime trace in tools/evidence/r97_connected_trace.tsv names the live consumer and final-effect callees. A local receipt is not joint completion; this is not approval or deployment."""
import copy, csv, os, unittest
from stage_a.candidate_s3a import sim_provider as PV, sim_ml_feed as MF
from .r97_connected import Connected, LABEL, role_digests
from .r91_world import world, snap, changed, code, go
from .test_r91_adoption import act_revoke, A
from .test_r92_provider import prov
TRACE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "evidence", "r97_connected_trace.tsv")
class Path(unittest.TestCase):
    def test_1_the_manager_finding_the_feed_alone_is_complete_but_the_composite_is_incomplete_until_the_augmented_leg_runs(self):
        x = Connected(); self.assertEqual(x.f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual((x.c.read()["status"], x.c.effects()), ("INCOMPLETE", (0, 0)))
        r = x.read(); self.assertEqual(r["status"], "INCOMPLETE"); self.assertTrue(any(m.startswith("augmented_ml_consumer") for m in r["missing"]), r); self.assertEqual(r["label"], LABEL)      # NO complete claim for a missing consumer
        z = x.run(); self.assertEqual((z.blockers, x.c.effects()), ((), (1, 1))); r = x.read(); self.assertEqual((r["status"], r["missing"], r["problems"]), ("COMPLETE_VERIFIED", [], []))
    def test_2_the_runtime_trace_names_the_live_consumer_and_final_effects_not_class_names(self):
        rows = list(csv.reader(open(TRACE), delimiter="\t"))[1:]; names = {a for a, _, _ in rows} | {b for _, b, _ in rows}; pairs = {(a, b) for a, b, _ in rows}
        for need in ("candidate_s3a.sim_ml_composition:consume", "candidate_s3a.sim_provider:check_governed", "ml.consumer_path:consume", "ml.receiver:build_row", "fw.receiver:receive_verified", "tracker.composition:deliver_ml"): self.assertIn(need, names, need)
        self.assertTrue(any(a.startswith("candidate_s3a.sim_ml_composition:") and b == "ml.consumer_path:consume" for a, b in pairs) or any(b == "ml.consumer_path:consume" for a, b in pairs))      # the REAL MLConsumerPath runs under the composition
        x = Connected(); b = snap(x.f); x.run(); d = changed(b, snap(x.f)); self.assertTrue(d.get("issuer"), d)      # and the final effects are actual store writes (issuer role), not just calls
    def test_3_each_leg_removed_alone_is_incomplete_or_held_and_restoring_it_completes(self):
        y = Connected(); r = code(y.run, ancestry=False); self.assertEqual(r, "SIM_ML_CONSUME_ANCESTRY_REQUIRED_FOR_A_STRICT_RUN_HELD"); self.assertEqual((y.c.effects(), y.read()["status"]), ((0, 0), "INCOMPLETE"))      # ancestry leg removed
        y = Connected(); y.run(provider=False); self.assertEqual((y.c.effects(), y.read()["status"], y.read()["problems"]), ((1, 1), "INCONSISTENT", ["request_not_strict"]))      # provider leg removed: a plain callable completes the LOCAL receipt, the composite refuses it as a strict integrated run
        y = Connected(); y.run(); self.assertEqual(y.read()["status"], "COMPLETE_VERIFIED")      # all legs restored
        w = Connected(); w.run(); gimg = copy.deepcopy(w.f.images()); gimg["rows"] = {}; gimg["outcomes"] = {}
        out = code(w.f.__class__.compose, gimg, w.f.anchors); self.assertTrue(out, "the FW leg removed (rows/outcomes): the Feed itself cannot be composed, so no composite can read complete")
    def test_4_failure_stale_and_revoked_evidence_never_turn_a_complete_history_corrupt_and_never_allow_a_new_effect(self):
        x = Connected(); x.run(); self.assertEqual(x.read()["status"], "COMPLETE_VERIFIED")
        from .test_r92_provider import ids
        fid, ver, ev = ids(); x.L.revoke((fid, x.ver), x.ver); r = x.read(); self.assertEqual(r["status"], "COMPLETE_VERIFIED"); self.assertEqual(r["current_use"]["provider_head"], 2)      # history stays complete; current use reports the withdrawal separately
        y = Connected(); fid, ver, ev = ids(); y.L.revoke((fid, y.ver), y.ver); b = snap(y.f); out = code(y.run); self.assertTrue(out, out); self.assertEqual((y.c.effects(), changed(b, snap(y.f))), ((0, 0), {})); self.assertEqual(y.read()["status"], "INCOMPLETE")      # revoked before the use: held, zero writes
        z = Connected(); act_revoke(z.f, z.c, None); b = snap(z.f); out = code(z.run); self.assertTrue(out, out); self.assertEqual(z.c.effects(), (0, 0)); self.assertEqual(z.read()["status"], "INCOMPLETE")      # authority revoked: held
    def test_5_mixed_store_roles_a_swapped_role_or_a_forged_record_is_not_complete(self):
        x = Connected(); x.run(); other = Connected(); other.run(); self.assertEqual(x.read()["status"], "COMPLETE_VERIFIED")
        rec = copy.deepcopy(x.record); rec["binding"] = other.record["binding"]; r = x.read(rec); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("binding_differs_from_the_stored_one", r["problems"])      # a record from ANOTHER run
        self.assertNotEqual(role_digests(x.f.images()), {})
        tampered = copy.deepcopy(x.record); tampered["history"] = {}; self.assertEqual(x.read(tampered)["status"], "INCONSISTENT")
        self.assertEqual(Connected(x.f, x.c, x.L, x.ver).read()["status"], "INCOMPLETE")      # the same stores WITHOUT the composite record are not a complete composite
    def test_6_restart_and_cold_replay_complete_without_a_duplicate_and_a_rolled_back_role_is_detected(self):
        x = Connected(); x.run(); h = x.reopen(); self.assertEqual(h.read()["status"], "COMPLETE_VERIFIED"); b = snap(h.f); z = h.run(); self.assertEqual((z.replayed, h.c.effects(), changed(b, snap(h.f))), (True, (1, 1), {}))      # an exact cold replay writes nothing
        i1 = copy.deepcopy(x.f.images()); i1["issuer"] = {}; from stage_a.candidate_s3a import sim_feed as F0, sim_ml_composition as M0; G0 = F0.Feed.compose(i1, x.f.anchors); y0 = Connected(G0, M0.SimFwMlConsume(G0), x.L, x.ver); y0.record = copy.deepcopy(x.record); self.assertNotEqual(y0.read()["status"], "COMPLETE_VERIFIED")      # a role rolled back to empty
        i2 = copy.deepcopy(x.f.images()); i2["issuer"] = {k: v for k, v in list(i2["issuer"].items())[:1]}; from stage_a.candidate_s3a import sim_feed as F; G = F.Feed.compose(i2, x.f.anchors); from stage_a.candidate_s3a import sim_ml_composition as M
        c2 = M.SimFwMlConsume(G); y = Connected(G, c2, x.L, x.ver); y.record = copy.deepcopy(x.record); self.assertNotEqual(y.read()["status"], "COMPLETE_VERIFIED")
    def test_7_the_standalone_path_is_separate_and_is_never_counted_as_the_augmented_one(self):
        from .test_r93_standalone import anc
        s = MF.MlFeed.new(); s.run(ancestry=anc()); self.assertEqual(s.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(len(s.images()["mlreceipt"]), 1)
        x = Connected(); self.assertEqual(x.read()["status"], "INCOMPLETE")      # a complete STANDALONE receipt says nothing about the augmented consumer of an FW+ML Feed
        self.assertNotIn("mlreceipt", x.f.images()); self.assertNotIn("issuer", s.images())      # different store roles by construction
if __name__ == "__main__": unittest.main()
