"""R109 item 20 (14/15/16 P2/P3/P4/P6; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; synthetic): Manager repro on R108 `ConsumerLedger`: an extra monthly variable was accepted without a separate binding; `evidence('r','dispatched',[])` erased dispatch with `used` intact; duplicate used ids were accepted; mutating the caller's package after the ledger changed what was issued. Now: owned frozen snapshot, authorised-extra binding, write-once evidence (exact repeat idempotent, conflict/empty overwrite held with no mutation), unique ids, strict binding to exact dispatch/version/recipient/cutoff with unique receipt refs, export/replay. NOT built: real consumer receipts (the refs are SIM strings), six-stream vocabulary enforcement at the connected registry (D1 W1 MN1 UNKNOWN_TIMEFRAME) - OPEN."""
import copy, unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r107_daily_package import six, cutoff_of, FEATS, code
P = "SIM_DAILY_CONSUMER_"
def pk(side="FW"):
    s = six(); return D.build(s, FEATS, cutoff_of(s), demand={side: ["H1_LAST"]})
class Ledger(unittest.TestCase):
    def test_1_an_extra_variable_needs_its_own_authority_and_the_declared_demand_does_not_widen(self):
        L = D.ConsumerLedger(pk()); self.assertEqual(code(L.request, "FW", "r", ["H1_LAST", "MN1_MEAN12"], effective_version="v1", schedule="15m"), P + "REQUEST_OUTSIDE_THE_DECLARED_DEMAND_HELD")
        self.assertIsNone(code(L.request, "FW", "r", ["H1_LAST", "MN1_MEAN12"], effective_version="v1", schedule="15m", authorised_extra={"MN1_MEAN12": "AUTH-1"})); self.assertEqual(L.account("r")["requested"], ("H1_LAST", "MN1_MEAN12"))
        self.assertEqual(code(L.request, "ML", "r2", ["H1_LAST"], effective_version="v1", schedule="15m"), P + "REQUEST_OUTSIDE_THE_DECLARED_DEMAND_HELD", "the other side's demand is never borrowed")
        self.assertEqual(code(L.request, "FW", "r3", ["H1_LAST"], effective_version="v1", schedule="15m", authorised_extra={"H1_LAST": "x"}), P + "REQUEST_EXTRA_AUTHORITY_MALFORMED_HELD", "authority for a variable that is not an extra")
    def test_2_evidence_is_write_once_exact_repeat_idempotent_conflict_and_empty_overwrite_held_without_mutation(self):
        L = D.ConsumerLedger(pk()); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m")
        for k in ("dispatched", "acknowledged", "received", "used"): L.evidence("r", k, ["H1_LAST"])
        before = copy.deepcopy(L.export()); acc = L.account("r")
        L.evidence("r", "dispatched", ["H1_LAST"]); self.assertEqual(L.export(), before, "exact repeat writes nothing")
        self.assertEqual(code(L.evidence, "r", "dispatched", []), P + "EVIDENCE_CONFLICT_HELD"); self.assertEqual(L.account("r"), acc, "dispatch is NOT erased and used is intact")
    def test_3_duplicate_ids_and_non_str_ids_are_held(self):
        L = D.ConsumerLedger(pk()); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m"); L.evidence("r", "dispatched", ["H1_LAST"]); L.evidence("r", "acknowledged"); L.evidence("r", "received")
        self.assertEqual(code(L.evidence, "r", "used", ["H1_LAST", "H1_LAST"]), P + "EVIDENCE_DUPLICATE_VARIABLE_HELD"); self.assertEqual(code(L.evidence, "r", "used", [1]), P + "EVIDENCE_MALFORMED_HELD"); self.assertIsNone(L.account("r")["used"], "missing is None, not empty")
    def test_4_the_ledger_owns_a_frozen_snapshot_a_later_mutation_of_the_callers_package_changes_nothing(self):
        p = pk(); L = D.ConsumerLedger(p); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m"); p["features"][0]["status"] = "HELD_FEATURE"
        self.assertIsNone(code(L.evidence, "r", "dispatched", ["H1_LAST"])); self.assertEqual(L.account("r")["issued"], ("H1_LAST",))
    def test_5_strict_evidence_is_bound_to_exact_dispatch_version_recipient_cutoff_and_unique_receipts(self):
        p = pk(); L = D.ConsumerLedger(p, strict=True); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1")
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
        for bad in (None, dict(want, dispatch_id="D2"), dict(want, effective_version="v2"), dict(want, side="ML"), dict(want, cutoff=p["cutoff"] + 1)): self.assertEqual(code(L.evidence, "r", "dispatched", ["H1_LAST"], binding=bad), P + "EVIDENCE_BINDING_DIFFERS_HELD", repr(bad))
        L.evidence("r", "dispatched", ["H1_LAST"], binding=want); self.assertEqual(code(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=want), P + "EVIDENCE_RECEIPT_REF_MISSING_HELD")
        L.evidence("r", "acknowledged", ["H1_LAST"], binding=want, receipt_ref="RC-1"); self.assertEqual(code(L.evidence, "r", "received", ["H1_LAST"], binding=want, receipt_ref="RC-1"), P + "EVIDENCE_RECEIPT_REUSED_HELD")
        L.evidence("r", "received", ["H1_LAST"], binding=want, receipt_ref="RC-2"); L.evidence("r", "used", ["H1_LAST"], binding=want, receipt_ref="RC-3"); self.assertEqual(L.account("r")["used"], ("H1_LAST",))
    def test_6_export_and_replay_reproduce_the_ledger_and_a_tampered_log_is_held(self):
        p = pk(); L = D.ConsumerLedger(p); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m"); L.evidence("r", "dispatched", ["H1_LAST"]); L.evidence("r", "acknowledged", ["H1_LAST"])
        M = D.ConsumerLedger.replay(p, L.export()); self.assertEqual(M.account("r"), L.account("r")); log = list(L.export()); log.append(("evidence", "r", "used", ("H1_LAST",), None, None))
        self.assertEqual(code(D.ConsumerLedger.replay, p, log), P + "EVIDENCE_OUT_OF_ORDER_HELD", "use without receipt evidence is not inferred on replay")
    def test_7_the_unchanged_r108_inputs_still_behave(self):
        L = D.ConsumerLedger(pk()); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m"); self.assertEqual(code(L.evidence, "r", "used", ["H1_LAST"]), P + "EVIDENCE_OUT_OF_ORDER_HELD")
if __name__ == "__main__": unittest.main()
