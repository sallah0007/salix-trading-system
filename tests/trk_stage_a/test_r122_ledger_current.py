"""R122 L9 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production approver appointed). Current credit, predecessor revalidation, no promotion of a saved claim, stage-bound entries."""
import copy, unittest
from stage_a.candidate_s3a import sim_daily_package as D
from stage_a.errors import Refusal
from .test_r109_ledger import pk
from .test_r115_ledger import v1, SEEN, approve, cr
from . import test_r119_ledger_snapshot as T
P = "SIM_DAILY_"
def run_all(side):
    L, want, p = T.build(side)
    for i, k in enumerate(D.ConsumerLedger.ORDER[1:], 1): L.evidence("r", k, ["H1_LAST"], binding=dict(want), receipt_ref="RC-%d" % i)
    return L, want, p
def replay(p, b, snap=True, dvf=T.temp_dv):
    return D.ConsumerLedger.replay(p, b, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dvf, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=T.authority(dvf, snap), verifier_authority=lambda v: {"status": "APPROVED", "verifier": v, "fp": b["verifier_fp"]})
class Current(unittest.TestCase):
    def test_1_removing_an_earlier_entry_before_the_later_stage_holds_the_later_stage_and_counts_only_current_credit(self):
        n = 0
        for side in ("FW", "ML"):
            for gone in ("acknowledged", "received"):
                L, want, p = T.build(side); T.HOLD["f"] = lambda L=L, want=want: T.bound(L, want); L.evidence("r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-1"); L.evidence("r", "received", ["H1_LAST"], binding=dict(want), receipt_ref="RC-2")
                T.HOLD["f"] = lambda L=L, want=want, gone=gone: tuple(L.approved_entry("r", k, r, want) for k, r in T.KINDS if k != gone)
                before = L.export(); c = cr(L.evidence, "r", "used", ["H1_LAST"], binding=dict(want), receipt_ref="RC-3")
                self.assertEqual(c, P + "CONSUMER_PREDECESSOR_APPROVAL_NOT_CURRENT_HELD", (side, gone, c)); self.assertEqual(L.export(), before, "no effect")
                self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 1, (side, gone, "only the still-approved earlier entry is current credit")); n += 1
        self.assertEqual(n, 4)
    def test_2_credit_is_current_not_historical_withdrawal_after_use_removes_it(self):
        for side in ("FW", "ML"):
            L, want, p = run_all(side); self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 3)
            T.HOLD["f"] = lambda L=L, want=want: ()      # the approver withdraws everything
            self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 0, side); self.assertEqual(L._counts("r")["DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT"], 3)
    def test_3_a_saved_claim_is_never_promoted_by_a_later_replay_with_bound_entries(self):
        for side in ("FW", "ML"):
            for snap in (None, False):
                L, want, p = T.build(side, snap=snap)
                for i, k in enumerate(D.ConsumerLedger.ORDER[1:], 1): L.evidence("r", k, ["H1_LAST"], binding=dict(want), receipt_ref="RC-%d" % i)
                self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 0, (side, snap)); b = L.export_bound()
                T.HOLD["f"] = lambda L=L, want=want: T.bound(L, want)
                try: n = replay(p, b, snap=True)._counts("r")["INDEPENDENTLY_VERIFIED"]
                except Refusal as e: n = "REFUSED:" + e.code
                self.assertEqual(n, 0, (side, snap, "0 -> 3 upgrade must not happen"))
    def test_4_an_independent_history_replays_as_independent_and_a_forged_class_is_refused(self):
        L, want, p = run_all("FW"); b = L.export_bound(); T.HOLD["f"] = lambda: T.bound(L, want)
        r = replay(p, b); self.assertEqual(r._counts("r")["INDEPENDENTLY_VERIFIED"], 3)
        def reseal(cls):
            lg = tuple(e[:7] + (cls,) if e[0] == "evidence" and e[2] == "used" else e for e in b["log"]); f = dict(b, log=lg, log_digest=D._h("LOG", lg)); f["seal"] = D._h("SEAL", f["package_digest"], f["values"], f["log_digest"], f["verifier"], f["verifier_fp"], f["delivery_verifier"], f["delivery_verifier_fp"], f["delivery_verifier_version"], f["cutoff"], f["downstream_ref"], f["strict"]); return f
        r2 = replay(p, reseal("NOSNAP")); self.assertEqual(r2._counts("r")["INDEPENDENTLY_VERIFIED"], 2, "a stage recorded as not independently credited is not upgraded")
        self.assertEqual(cr(replay, p, reseal("CLAIMED")), P + "CONSUMER_REPLAY_LOG_NOT_THE_REPLAYED_STATE_HELD", "a class that is not what the replay derives is refused")
    def test_5_the_entry_binds_the_ordered_actual_stage_ids_a_different_subset_is_another_delivery(self):
        p = pk("FW"); ids = ["H1_LAST", "MN1_MEAN12"]
        def mk(approved_ids):
            ALLOWED = {"RC-0", "RC-1", "RC-2", "RC-3"}; HOLD = {"f": lambda: ()}
            dv = lambda rid, kind, ref, bind, i: ref in ALLOWED
            dv.settings = lambda: {"policy": "SIM-DV-STAGE"}
            base = approve(dv, "dv-1")
            auth = lambda vid: dict(base(vid), approved_receipts=tuple(HOLD["f"]()))
            L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=auth)
            L.request("FW", "r", ids, effective_version="v1", schedule="15m", dispatch_id="D1", authorised_extra={"MN1_MEAN12": "AUTH-1"}); want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
            HOLD["f"] = lambda: tuple(L.approved_entry("r", k, r, want, ids=approved_ids) for k, r in T.KINDS)
            SEEN.clear(); L.evidence("r", "dispatched", ids, binding=dict(want), receipt_ref=None); return L, want
        L, want = mk(ids)
        for i, k in enumerate(("acknowledged", "received", "used"), 1): L.evidence("r", k, ids, binding=dict(want), receipt_ref="RC-%d" % i)
        self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 3, "the approved ordered ids are credited")
        L, want = mk(list(reversed(ids))); c = cr(L.evidence, "r", "acknowledged", ids, binding=dict(want), receipt_ref="RC-1")
        self.assertEqual(c, P + "CONSUMER_EVIDENCE_RECEIPT_NOT_IN_THE_APPROVED_SNAPSHOT_HELD", c)      # the same ids in another order are another delivery
        L, want = mk(["H1_LAST"]); c = cr(L.evidence, "r", "acknowledged", ids, binding=dict(want), receipt_ref="RC-1")
        self.assertEqual(c, P + "CONSUMER_EVIDENCE_RECEIPT_NOT_IN_THE_APPROVED_SNAPSHOT_HELD", c)      # an approval for H1 only does not credit a both-values stage
        self.assertIsNone(cr(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-1")); self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 1, "an explicitly approved H1-only partial stage is preserved")
if __name__ == "__main__": unittest.main()
