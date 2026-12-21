"""R122 L8 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production approver appointed): the ledger credits only recipient-side evidence produced by the ACTUAL Composition.deliver / deliver_ml results through the route."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from .test_r109_ledger import pk
from . import test_r83_strict_route as S
from .r83_world import RouteWorld
from .test_r115_ledger import cr
P = "SIM_DAILY_"
_N = [0]
def world(side_kinds=("FW", "ML")):
    w = RouteWorld(); w.setUp(); r, rows = w.go_route((("P1", 110.0, 3.0, 8, 20),)); _N[0] += 1; rid = "REC-%d" % _N[0]; rec = CE.RecipientEvidence(rid)
    ids = ("H1_LAST",); orig = r.ports["deliver"]
    stored = r.ports["stored_outcome"]; r.ports["deliver"] = rec.wrap_deliver(orig, stored, lambda kind: ids, lambda kind: ("fw-" if kind == "FW" else "ml-") + "a")
    return w, r, rows, rec, ids
class Evidence(unittest.TestCase):
    def test_1_paired_delivery_records_recipient_evidence_and_fw_use_is_withheld_with_the_exact_missing_source(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); o = r.use(d, v, 0, h, snapshot=sn, kinds=("FW", "ML"), operation="o1")
        fw = [x["stage"] for x in rec.records() if x["kind"] == "FW"]; ml = [x["stage"] for x in rec.records() if x["kind"] == "ML"]
        self.assertEqual((fw, ml), (["acknowledged", "dispatched", "received"], ["acknowledged", "dispatched", "received", "used"]))
        self.assertIn(("FW", "fw-a", CE.MISSING_FW_USE), rec.missing); self.assertNotIn("used", fw)
if __name__ == "__main__": unittest.main()
class Observe(unittest.TestCase):
    def test_1b_an_object_that_is_not_the_stored_outcome_is_not_observed(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); o = r.use(d, v, 0, h, snapshot=sn, kinds=("FW", "ML"), operation="o2"); before = rec.records()
        self.assertEqual(rec.observe("ML", "ml-b", o["ML"], None, ids), (), "no stored outcome"); self.assertEqual(rec.observe("ML", "ml-b", o["ML"], o["FW"], ids), (), "another consumer's stored outcome")
        self.assertEqual(rec.records(), before); self.assertEqual([m for m in rec.missing if m[1] == "ml-b"], [("ML", "ml-b", CE.MISSING_ML_ROW)] * 2)
class Credit(unittest.TestCase):
    def run_side(self, kind, snapshot_ok=True):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); r.use(d, v, 0, h, snapshot=sn, kinds=(kind,), operation="o-" + kind)
        rq = ("fw-" if kind == "FW" else "ml-") + "a"; L = CE.new_ledger(pk(kind), rec.rid); L.request(kind, rq, list(ids), effective_version="v1", schedule="15m", dispatch_id="D1"); rec.served(rq, kind, ids, "v1", "15m", "D1"); return w, r, rec, L, rq, ids
    def test_2_ml_row_is_credited_independently_through_all_four_stages_from_recipient_evidence(self):
        w, r, rec, L, rq, ids = self.run_side("ML"); self.assertEqual(CE.sync(L, rec, rq, ids), ("dispatched", "acknowledged", "received", "used"))
        self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 3); b = L.export_bound()
    def test_3_fw_binding_is_credited_through_received_and_used_is_withheld_not_inferred(self):
        w, r, rec, L, rq, ids = self.run_side("FW"); self.assertEqual(CE.sync(L, rec, rq, ids), ("dispatched", "acknowledged", "received")); a = L.account(rq)
        self.assertIsNone(a["used"]); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 2); self.assertIn(("FW", rq, CE.MISSING_FW_USE), rec.missing)
    def test_4_a_ledger_cannot_credit_what_the_recipient_never_recorded_no_self_approval(self):
        w, r, rec, L, rq, ids = self.run_side("ML"); rec2 = CE.RecipientEvidence("EMPTY-%d" % _N[0]); L2 = CE.new_ledger(pk("ML"), rec2.rid); L2.request("ML", rq, list(ids), effective_version="v1", schedule="15m", dispatch_id="D1")
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "ML", "cutoff": L2.pkg["cutoff"]}; L2.evidence(rq, "dispatched", list(ids), binding=dict(want))
        c = cr(L2.evidence, rq, "acknowledged", list(ids), binding=dict(want), receipt_ref="RCPT-forged"); self.assertEqual(c, P + "CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD", c); self.assertEqual(L2._counts(rq)["INDEPENDENTLY_VERIFIED"], 0)
    def test_5_another_requests_recipient_record_or_other_ids_do_not_credit(self):
        w, r, rec, L, rq, ids = self.run_side("ML"); rec_r = rec.read(rq, "acknowledged"); L.evidence(rq, "dispatched", list(ids), binding={"dispatch_id": "D1", "effective_version": "v1", "side": "ML", "cutoff": L.pkg["cutoff"]})
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "ML", "cutoff": L.pkg["cutoff"]}
        c = cr(L.evidence, rq, "acknowledged", list(ids), binding=dict(want), receipt_ref=rec_r["ref"][:-1] + "0"); self.assertEqual(c, P + "CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD", c)
        self.assertEqual(CE.sync(L, rec, rq, ids), ("dispatched", "acknowledged", "received", "used"))
    def test_6_withdrawing_the_recipient_record_removes_current_credit(self):
        w, r, rec, L, rq, ids = self.run_side("ML"); CE.sync(L, rec, rq, ids); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 3)
        rec._rec.clear(); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 0)
    def test_7_cold_replay_with_a_fresh_ledger_keeps_the_independent_credit_and_a_missing_recipient_record_withholds_it(self):
        w, r, rec, L, rq, ids = self.run_side("ML"); CE.sync(L, rec, rq, ids); b = L.export_bound(); r2 = CE.cold_replay(pk("ML"), b, rec.rid)
        self.assertEqual(r2._counts(rq)["INDEPENDENTLY_VERIFIED"], 3, "cold replay re-proves every stage against the separately held recipient evidence")
        saved = dict(rec._rec); rec._rec.clear(); c = cr(CE.cold_replay, pk("ML"), b, rec.rid); self.assertIn("SIM_DAILY_CONSUMER_", c or ""); rec._rec.update(saved)
