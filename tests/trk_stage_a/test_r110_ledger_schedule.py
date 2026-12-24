"""R110 item 22 NEW (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; synthetic). Manager repros on R109: (1) `ConsumerLedger.replay(p2, L.export(), strict=True)` accepted a changed package and `b['cutoff']=-1` changed the stored export; (2) `snapshot_gate` accepted a foreign H1 prior under D1 and a blank id, and `prior=()` gave IndexError; (3) `RecallRegister.account('FW','MN1_MEAN12',180,[180,181,182],..)` reported 181 ENDED / 182 unexpected for a decision made at 210 (future leak) and `recall_for(...)['reason']='edited'` mutated history. Now: the ledger owns copies, strict replay accepts ONLY the bound export (package digest, value ids, cutoff, downstream ref, log digest) and an independent receipt verifier port can refuse a receipt; the prior is typed and same-stream; known-at is separate from effective time and returned events are copies. NOT built: a durable register/ledger store; real calendars (OPEN)."""
import copy, unittest
from stage_a.candidate_s3a import sim_daily_package as D, sim_native_schedule as N
from .test_r107_daily_package import six, cutoff_of, FEATS, code
from .test_r109_ledger import pk
from .test_r109_schedule import streams, DAY
P = "SIM_DAILY_CONSUMER_"; S = "SIM_NATIVE_"
def full(p, rv=None):
    L = D.ConsumerLedger(p, strict=True, receipt_verify=rv, verifier_id=None if rv is None else "V1"); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1")
    want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
    for i, k in enumerate(L.ORDER): L.evidence("r", k, ["H1_LAST"], binding=dict(want), receipt_ref="RC-%d" % i)
    return L, want
class Ledger(unittest.TestCase):
    def test_1_a_strict_replay_of_a_changed_package_is_refused(self):
        p = pk(); L, _ = full(p); b = L.export_bound(); self.assertEqual(D.ConsumerLedger.replay(p, b, strict=True).account("r"), L.account("r"))
        p2 = copy.deepcopy(p); p2["features"][0]["variable_definition_id"] = "H1_LAST"; p2["cutoff"] = p["cutoff"] + 1
        self.assertEqual(code(D.ConsumerLedger.replay, p2, b, strict=True), P + "REPLAY_PACKAGE_DIFFERS_HELD")
        p3 = copy.deepcopy(p); p3["features"][0]["status"] = "HELD_FEATURE"; self.assertEqual(code(D.ConsumerLedger.replay, p3, b, strict=True), P + "REPLAY_PACKAGE_DIFFERS_HELD")
    def test_2_a_bare_or_edited_log_is_not_a_strict_replay(self):
        p = pk(); L, _ = full(p); self.assertEqual(code(D.ConsumerLedger.replay, p, L.export(), strict=True), P + "REPLAY_UNBOUND_HELD")
        b = L.export_bound(); b2 = dict(b, log=b["log"][:-1]); self.assertEqual(code(D.ConsumerLedger.replay, p, b2, strict=True), P + "REPLAY_LOG_DIGEST_DIFFERS_HELD")
        b3 = dict(b, strict=False); self.assertEqual(code(D.ConsumerLedger.replay, p, b3, strict=True), P + "REPLAY_UNBOUND_HELD")
    def test_3_the_stored_log_cannot_be_edited_through_the_callers_binding_or_the_export(self):
        p = pk(); L = D.ConsumerLedger(p, strict=True); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1")
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}; b = dict(want); L.evidence("r", "dispatched", ["H1_LAST"], binding=b); before = L.export(); b["cutoff"] = -1
        self.assertEqual(L.export(), before, "the caller's later edit of its binding dict changes nothing"); e = list(L.export()); e[0] = ("x",); self.assertEqual(L.export(), before); bd = L.export_bound(); self.assertIsNone(code(D.ConsumerLedger.replay, p, bd, strict=True))
    def test_4_an_independent_receipt_verifier_can_refuse_a_receipt_it_does_not_recognise(self):
        p = pk(); seen = []
        def ok(rid, kind, ref, want, ids): seen.append((kind, ref)); return ref in ("RC-1", "RC-2", "RC-3")
        L = D.ConsumerLedger(p, strict=True, receipt_verify=ok, verifier_id="V1"); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
        L.evidence("r", "dispatched", ["H1_LAST"], binding=dict(want)); self.assertEqual(code(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-FORGED"), P + "EVIDENCE_RECEIPT_NOT_VERIFIED_HELD")
        self.assertIsNone(L.account("r")["acknowledged"]); L.evidence("r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-1"); self.assertTrue(seen)
        self.assertEqual(code(D.ConsumerLedger, p, strict=True, receipt_verify="x", verifier_id="V1"), P + "RECEIPT_VERIFIER_MALFORMED_HELD")
class Prior(unittest.TestCase):
    def pr(self, n, **k): return dict({"close_id": n + "-prev", "available": 100, "stream": n, "state": "VERIFIED"}, **k)
    def test_5_a_foreign_blank_or_untyped_prior_is_a_typed_hold(self):
        self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": self.pr("H1")})), S + "PRIOR_IS_FROM_A_FOREIGN_STREAM_HELD")
        self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": self.pr("D1", close_id="  ")})), S + "NOT_DUE_STREAM_HAS_NO_VERIFIED_PRIOR_CLOSE_HELD")
        self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": self.pr("D1", state="HELD")})), S + "NOT_DUE_STREAM_HAS_NO_VERIFIED_PRIOR_CLOSE_HELD")
        for bad in ((), ("D1-prev", 100), [], {}, {"close_id": "D1-prev"}, "D1-prev"): self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": bad})), S + "NOT_DUE_STREAM_HAS_NO_TYPED_PRIOR_HELD", repr(bad))
    def test_6_the_typed_same_stream_prior_is_accepted_and_carried(self):
        g = N.snapshot_gate(1001, streams()); self.assertEqual(g["closes"]["D1"], "D1-prev")
def reg():
    r = N.RecallRegister(DAY)
    r.append("R1", requester="own", reason="stop", authority="A1", decided_at=210, effective_at=181, first_excluded_cutoff=181, before_version="v1", after_version="v2", side="FW", variable="MN1_MEAN12", parent_ids=("P",)); return r
class Recall(unittest.TestCase):
    ALL = {"dispatched": {180}, "acknowledged": {180}, "received": {180}, "used": {180}}
    def test_7_a_decision_made_after_the_as_of_is_invisible_to_that_accounting(self):
        r = reg(); a = r.account("FW", "MN1_MEAN12", 180, [180, 181, 182], self.ALL); self.assertEqual(a[180], "USED"); self.assertNotIn("ENDED", a.values(), "no future leak"); self.assertNotIn("UNEXPECTED_POST_STOP_DELIVERY", a.values())
        b = r.account("FW", "MN1_MEAN12", 210, [180, 181, 182], self.ALL); self.assertEqual(b[181], "ENDED"); self.assertEqual(b[182], "ENDED"); self.assertEqual(b[180], "USED", "before the effective cutoff nothing is recalled")
    def test_8_known_at_and_effective_time_are_separate_and_a_later_correction_wins_only_once_known(self):
        r = reg(); r.append("R2", requester="own", reason="correct", authority="A2", decided_at=300, effective_at=170, first_excluded_cutoff=170, before_version="v2", after_version="v3", side="FW", variable="MN1_MEAN12", parent_ids=("P",))
        self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 200, known_at=250)["id"], "R1"); self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 200, known_at=300)["id"], "R2"); self.assertIsNone(r.recall_for("FW", "MN1_MEAN12", 200, known_at=100)); self.assertIsNone(r.recall_for("ML", "MN1_MEAN12", 200, known_at=300), "the other side is never touched")
    def test_9_history_cannot_be_edited_through_the_returned_events(self):
        r = reg(); e = r.recall_for("FW", "MN1_MEAN12", 300); e["reason"] = "edited"; e["parent_ids"] = (); self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 300)["reason"], "stop"); self.assertEqual(r.events()[0]["parent_ids"], ("P",))
if __name__ == "__main__": unittest.main()
