"""R123 S2/L9 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): a delivery verifier whose approval is REVOKED is never CALLED (its callback can have effects: TB74 found `real_dv` adding the receipt to SEEN for both sides and all three later stages when the pre-callback approval check was removed; the R116 item-12 removal survived because a LATER check still held). Permanent: no callback at all, on a live use and on a cold replay; nothing is written."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r115_ledger import cr, replay, v1
P = "SIM_DAILY_"
CALLS = []      # module state only: a verifier's fingerprint covers its closure, so a closure that changes inside the callback would be a different verifier
def dv(rid, kind, ref, bind, ids): CALLS.append((rid, kind, ref)); return ref.startswith("RC-")
dv.settings = lambda: {"policy": "CALLBACK-COUNT"}
def build(side, upto, state):
    CALLS.clear(); calls = CALLS; p = pk(side); auth = lambda v: {"status": "APPROVED" if state["ok"] else "REVOKED", "verifier": v, "fp": D._dv_identity(dv), "version": "dv-1"}
    L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=auth)
    L.request(side, "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); want = {"dispatch_id": "D1", "effective_version": "v1", "side": side, "cutoff": p["cutoff"]}
    for i, k in enumerate(L.ORDER[:upto]): L.evidence("r", k, ["H1_LAST"], binding=dict(want), receipt_ref="RC-%d" % i)
    return L, calls, want, p, dv
class NoCallback(unittest.TestCase):
    def test_1_a_revoked_approval_never_calls_the_delivery_verifier_for_any_side_or_stage(self):
        for side in ("FW", "ML"):
            for upto in (1, 2, 3):      # the stage about to be written: acknowledged, received, used
                state = {"ok": True}; L, calls, want, p, dv = build(side, upto, state); n = len(calls); kind = L.ORDER[upto]; state["ok"] = False
                self.assertEqual(cr(L.evidence, "r", kind, ["H1_LAST"], binding=dict(want), receipt_ref="RC-%d" % upto), P + "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD", (side, kind))
                self.assertEqual(len(calls), n, "the revoked verifier's callback was NOT called: %r" % ((side, kind),)); self.assertIsNone(L.account("r")[kind], "nothing was written")
    def test_2_a_cold_replay_under_a_revoked_approval_never_calls_the_verifier(self):
        for side in ("FW", "ML"):
            state = {"ok": True}; L, calls, want, p, dv = build(side, 4, state); b = L.export_bound(); n = len(calls); state2 = {"ok": False}
            rv = lambda v: {"status": "APPROVED", "verifier": v, "fp": b["verifier_fp"]}; CALLS.clear(); dv2 = dv; dv2_calls = CALLS
            code = cr(replay, p, b, delivery_verify=dv2, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=lambda v: {"status": "REVOKED", "verifier": v, "fp": D._dv_identity(dv2), "version": "dv-1"}, verifier_authority=rv)
            self.assertEqual(code, P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_NOT_APPROVED_HELD", side); self.assertEqual(dv2_calls, [], "the replayed verifier was never called under a revoked approval")
if __name__ == "__main__": unittest.main()
