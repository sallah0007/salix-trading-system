"""R120 item 7 (package/ledger; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; there is NO production caller of ConsumerLedger in stage_a, only this module and tests). Manager SIM decision: EVERY strict delivery credit needs independently approved IMMUTABLE evidence bound to the delivery. FOUND on 6f45bb4f: a missing snapshot, or a bare list of allowed ref strings, still earned INDEPENDENTLY_VERIFIED; swapping RC-1/2/3 to RC-3/2/1 earned three credits on both sides. Now: no bound approved entry means no independent credit (the evidence is still recorded, never upgraded)."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r115_ledger import v1, SEEN, approve, cr
from . import test_r119_ledger_snapshot as T
NOSNAP = "DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT"
HELD = "SIM_DAILY_CONSUMER_EVIDENCE_RECEIPT_NOT_IN_THE_APPROVED_SNAPSHOT_HELD"
def run(side, refs, snap="bound", dvf=None):
    """build a ledger whose approved snapshot is `snap` and feed the stages with `refs` (ack, recv, used)."""
    L, want, p = T.build(side, snap=snap is not None, dvf=dvf or T.temp_dv)
    if snap == "bare": T.HOLD["f"] = lambda: ("RC-1", "RC-2", "RC-3")
    elif snap == "other_request": T.HOLD["f"] = lambda: tuple(dict(L.approved_entry("r", k, r, want), request_id="r2") for k, r in T.KINDS)
    elif snap == "other_digest": T.HOLD["f"] = lambda: tuple(dict(L.approved_entry("r", k, r, want), delivery_digest="0" * 64) for k, r in T.KINDS)
    codes = []
    for (k, _), ref in zip(T.KINDS, refs): codes.append(cr(L.evidence, "r", k, ["H1_LAST"], binding=dict(want), receipt_ref=ref))
    return L, codes
class Ledger(unittest.TestCase):
    def test_1_the_bound_snapshot_earns_three_independent_credits_on_both_sides(self):
        for side in ("FW", "ML"):
            L, codes = run(side, ("RC-1", "RC-2", "RC-3")); self.assertEqual(codes, [None] * 3, side); c = L._counts("r"); self.assertEqual((c["INDEPENDENTLY_VERIFIED"], c[NOSNAP]), (3, 0), side)
    def test_2_swapping_the_receipt_stages_rc3_rc2_rc1_earns_no_credit_on_either_side(self):
        for side in ("FW", "ML"):
            L, codes = run(side, ("RC-3", "RC-2", "RC-1")); self.assertEqual(codes[0], HELD, (side, codes)); self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 0, side)
            self.assertNotIn(("r", "acknowledged"), L._ev, "the swapped stage was not recorded")
    def test_3_no_snapshot_and_a_bare_ref_list_record_the_evidence_but_earn_no_independent_credit(self):
        for side in ("FW", "ML"):
            for snap in (None, "bare"):
                L, codes = run(side, ("RC-1", "RC-2", "RC-3"), snap=snap); c = L._counts("r"); self.assertEqual((codes, c["INDEPENDENTLY_VERIFIED"], c[NOSNAP]), ([None] * 3, 0, 3), (side, snap))
                self.assertTrue(all(v.startswith("DELIVERY_VERIFIED_NO_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT") for k, v in L.account("r")["basis"].items() if k != "dispatched"), "the legacy record keeps its stored shape, never an upgrade")
    def test_4_an_entry_bound_to_another_request_or_another_delivery_digest_is_held(self):
        for side in ("FW", "ML"):
            for snap in ("other_request", "other_digest"):
                L, codes = run(side, ("RC-1", "RC-2", "RC-3"), snap=snap); self.assertEqual(codes[0], HELD, (side, snap, codes)); self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 0, (side, snap))
    def test_5_a_revoked_approval_is_held_before_the_callback_runs_with_an_observable_invocation_count(self):
        for side in ("FW", "ML"):
            calls = {"n": 0}
            def counting(rid, kind, ref, bind, ids): calls["n"] += 1; return True
            counting.settings = lambda: {"policy": "SIM-DV-COUNT"}
            L, want, p = T.build(side, dvf=counting); base = calls["n"]
            L._dva = lambda vid: {"status": "REVOKED", "verifier": vid}
            c = cr(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-1")
            self.assertIsNotNone(c, side); self.assertEqual(calls["n"], base, "the callback was never invoked after the revocation (" + side + ")"); self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 0)
    def test_6_the_snapshot_is_immutable_a_mutated_entry_dict_cannot_change_a_decision(self):
        L, want, p = T.build("FW"); e = L.approved_entry("r", "acknowledged", "RC-1", want); e["ref"] = "RC-9"; self.assertEqual(L.approved_entry("r", "acknowledged", "RC-1", want)["ref"], "RC-1")
        self.assertIsNone(cr(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-1")); self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 1)
