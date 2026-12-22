"""R124 L13 (SIM; CODER_AUTHORED_EXECUTION): a survivor of the R123 removal pass. The approval is re-checked BEFORE each verification: a withdrawn approval holds the call WITHOUT the delivery verifier running (the post-callback re-check alone would hold only after the verifier had already run)."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r115_ledger import v1, SEEN, cr
P = "SIM_DAILY_"
CALLS = []
def counting_dv(rid, kind, ref, bind, ids): CALLS.append((kind, ref)); return ref.startswith("RC-")
counting_dv.settings = lambda: {"p": "r124"}
class Order(unittest.TestCase):
    def test_1_a_withdrawn_approval_holds_before_the_delivery_verifier_runs(self):
        SEEN.clear(); CALLS.clear(); p = pk(); st = {"ok": True}
        auth = lambda v: {"status": "APPROVED" if st["ok"] else "REVOKED", "verifier": v, "fp": D._dv_identity(counting_dv), "version": "dv-1"}
        L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=counting_dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=auth)
        L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
        L.evidence("r", "dispatched", binding=dict(want)); n = len(CALLS); st["ok"] = False
        self.assertEqual(cr(L.evidence, "r", "acknowledged", binding=dict(want), receipt_ref="RC-1"), P + "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD"); self.assertEqual(len(CALLS), n, "the verifier was not asked once the approval was withdrawn")
        st["ok"] = True; self.assertIsNone(cr(L.evidence, "r", "acknowledged", binding=dict(want), receipt_ref="RC-1")); self.assertEqual(len(CALLS), n + 1)
if __name__ == "__main__": unittest.main()
