"""R123 L10 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the six directed FW / ML / Tracker / Composer handoffs, each field changed individually and coherently against the independently frozen record. Tracker->FW and Tracker->ML are the ledger's delivery binding (package digest, snapshots, every per-id field the delivery binding carries); Composer->Tracker is the order/return evidence; Tracker->Composer is the authorised request (also pinned field by field in test_r123_local_reports); FW->Tracker and ML->Tracker are the recipient receipts and use. NOT BUILT: the FW/ML return PAYLOAD fields (they stay UNBOUND/held in the Composition) and an actual FW use."""
import copy, os, sqlite3, unittest
from stage_a.candidate_s3a import sim_daily_package as D
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from stage_a.candidate_s3a import sim_local_reports as R
from . import test_r122_consumer_evidence as CEV
from .test_r123_consumer_value import attempt
from .test_r119_local_reports import GOOD, EVID, SRC, AUTH
FIELDS = ("value", "value_id", "parents_digest", "version", "units", "input_interval", "output_interval", "lookback", "formula", "cutoff", "raw_parent_ref")
def tweak(v):
    if isinstance(v, bool): return not v
    if isinstance(v, (int, float)): return v + 1
    if isinstance(v, str): return v + "-x"
    return "changed"
class TrackerToConsumer(unittest.TestCase):
    def test_1_every_delivery_field_changed_alone_or_with_its_snapshot_is_not_credited_for_both_sides(self):
        for side, want in (("FW", 2), ("ML", 3)):
            w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side(side); N, done = attempt(pkg, rec, side, rq, ids); self.assertEqual(N._counts(rq)["INDEPENDENTLY_VERIFIED"], want, (side, done))
            row = [x for x in pkg["features"] if x["variable_definition_id"] == "H1_LAST"][0]
            for f in FIELDS:
                if f not in row: continue
                p = copy.deepcopy(pkg); [x for x in p["features"] if x["variable_definition_id"] == "H1_LAST"][0][f] = tweak(row[f]); N2, d2 = attempt(p, rec, side, rq, ids); self.assertEqual(N2._counts(rq)["INDEPENDENTLY_VERIFIED"], 0, (side, f, d2))
            for n in sorted(pkg["snapshots"]):      # the snapshot id alone, and coherently the close with its id
                p = copy.deepcopy(pkg); p["snapshots"][n]["snapshot_id"] = "0" * 64; N2, d2 = attempt(p, rec, side, rq, ids); self.assertEqual(N2._counts(rq)["INDEPENDENTLY_VERIFIED"], 0, (side, "snapshot", n))
            p = copy.deepcopy(pkg); p["cutoff"] = p["cutoff"] + 1; N2, d2 = attempt(p, rec, side, rq, ids); self.assertEqual(N2._counts(rq)["INDEPENDENTLY_VERIFIED"], 0, (side, "package cutoff"))
    def test_2_withdrawing_the_recipient_receipt_removes_the_current_credit_and_a_cold_replay_refuses(self):
        for side, want in (("FW", 2), ("ML", 3)):
            w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side(side); CE.sync(L, rec, rq, ids); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], want); b = L.export_bound()
            c = sqlite3.connect(rec.path); c.execute("DELETE FROM kv WHERE key LIKE ? AND key NOT LIKE ?", (rec.rid + "/obs/%", "%/dispatched")); c.commit(); c.close()
            self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 0, side)
            with self.assertRaises(Exception): CE.cold_replay(pkg, b, *rec.ref)
class ComposerToTracker(unittest.TestCase):
    def test_3_the_order_and_return_evidence_changed_one_field_at_a_time_is_a_problem(self):
        ok = R.validate_composer_row(dict(GOOD), evidence=dict(EVID), source_values=SRC, request=AUTH); self.assertTrue(ok["verified_use"])
        for k in EVID:
            got = R.validate_composer_row(dict(GOOD), evidence=dict(EVID, **{k: EVID[k] + "x"}), source_values=SRC, request=AUTH); self.assertFalse(got["verified_use"], k); self.assertTrue(any(p.startswith("ORDER_RETURN_EVIDENCE_DIFFERS") for p in got["problems"]), k)
    def test_4_a_receipt_reference_changed_or_borrowed_from_another_request_is_refused_for_both_directions(self):
        for side in ("FW", "ML"):
            w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side(side); got = rec.read(rq, "received"); self.assertIsNotNone(got)
            L.evidence(rq, "dispatched", list(ids), binding={"dispatch_id": "D1", "effective_version": "v1", "side": side, "cutoff": pkg["cutoff"]})
            with self.assertRaises(Exception): L.evidence(rq, "acknowledged", list(ids), binding={"dispatch_id": "D1", "effective_version": "v1", "side": side, "cutoff": pkg["cutoff"]}, receipt_ref=got["ref"])      # the RECEIVED receipt is not the ACKNOWLEDGED one
if __name__ == "__main__": unittest.main()
