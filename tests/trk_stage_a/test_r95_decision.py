"""R95 S2 P4 (F04/F11 B03 B12 TR-11; SIM; CODER_AUTHORED_EXECUTION). Reproduced on 76c8400d: with `test_r90_matrix.done()` and an original witness, direct `Feed.compose(fresh).read()` and `resume(...)` stayed COMPLETE_VERIFIED, byte-unchanged, for each of: `ct` deleted; `ct` null; `ct[8]` int cast to the equal float; op='7'*64 in BOTH the decision and the reservation; reservation kind='RAW'; while the witnessed `open_replay` (original trusted witness) rejected every one (CAND_RESTORE_CONTENT_DIFFERS_HELD). R95: the decision's operation is RECONSTRUCTED from the durable claims/reservations (not read back), the format is explicit and typed, comparisons are exactly typed, and a decision without the format marker is the HISTORICAL R93 format, verified by the same reconstruction and REPORTED as such (no migration)."""
import copy, hashlib, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_open as O, sim_recording as REC
def PIN(*ws):      # R97 (dated 2026-12-16, documented edit): the SIM opt-in pinned source for the witnesses these R95/R96 tests already construct; WITHOUT it a marker-less decision is now INCOMPLETE (unbound), see test_r97_witness.py
    s = REC.WitnessSource()
    for w in ws:
        if type(w) is REC.HistoricalWitness and not w.problems(): s.pin(w)
    return s

from . import test_r90_matrix as M
def dkey(img): return next(k for k in img["audit"] if k.startswith("sim-recording/decision/"))
def rkeys(img): return [k for k in img["audit"] if k.startswith("sim-recording/reserve/")]
def put(img, k, d): img["audit"][k] = json.dumps(d, sort_keys=True).encode("ascii") if not isinstance(d, bytes) else d
def attack(img, how):
    k = dkey(img); d = json.loads(img["audit"][k])
    if how == "ct_deleted": del d["ct"]
    elif how == "ct_null": d["ct"] = None
    elif how == "ct_int_to_float": d["ct"][8] = float(d["ct"][8])
    elif how == "op7_both":
        d["op"] = "7" * 64
        for rk in rkeys(img):
            r = json.loads(img["audit"][rk]); r["op"] = "7" * 64; put(img, rk, r)
    elif how == "reservation_raw":
        for rk in rkeys(img):
            r = json.loads(img["audit"][rk])
            if r.get("kind") == "DERIVED": r["kind"] = "RAW"; put(img, rk, r)
    elif how == "fmt_deleted_keep_ct": del d["fmt"]
    elif how == "decision_op_alone": d["op"] = "7" * 64
    put(img, k, d)
CASES = ("ct_deleted", "ct_null", "ct_int_to_float", "op7_both", "reservation_raw", "fmt_deleted_keep_ct", "decision_op_alone")
def fresh(how=None):
    f = M.done(); img = copy.deepcopy(f.images()); wit = f.witness("original")
    if how: attack(img, how)
    return f, img, wit
class Direct(unittest.TestCase):
    def test_1_the_unaltered_world_is_verified_direct_resume_and_the_witnessed_open(self):
        f, img, wit = fresh(); g = F.Feed.compose(copy.deepcopy(img)); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); self.assertNotIn("decision_format", g.read()["fields"])
        b = copy.deepcopy(g.images()); g.resume(g.w.auth.evidence()); self.assertEqual(g.images(), b)
    def test_2_each_attack_is_not_verified_on_the_direct_read_and_changes_no_byte(self):
        for how in CASES:
            f, img, wit = fresh(how); g = F.Feed.compose(copy.deepcopy(img)); before = copy.deepcopy(g.images()); r = g.read()
            self.assertIn(r["status"], ("INCONSISTENT", "INCOMPLETE"), (how, r["status"], r["problems"])); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED", how); self.assertEqual(g.images(), before, how)
    def test_3_resume_refuses_or_never_reports_verified_and_never_adds_a_claim_or_output(self):
        for how in CASES:
            f, img, wit = fresh(how); g = F.Feed.compose(copy.deepcopy(img)); b = copy.deepcopy(g.images())
            try: g.resume(g.w.auth.evidence()); c = None
            except Refusal as e: c = e.code
            if c is None: self.assertNotEqual(g.read()["status"], "COMPLETE_VERIFIED", how)      # a recoverable state may be settled by the exact retry, but a contradicted one is never blessed
            im = g.images(); self.assertEqual(set(b["derived"]), set(im["derived"]), how); self.assertEqual({k for k in b["audit"] if "decision" not in k and "reserve" not in k}, {k for k in im["audit"] if "decision" not in k and "reserve" not in k}, how)
    def test_4_the_cold_witnessed_restore_still_rejects_each_attack(self):
        for how in CASES:
            f, img, wit = fresh(how)
            try: O.open_replay(copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES); c = None
            except Refusal as e: c = e.code
            self.assertEqual(c, "CAND_RESTORE_CONTENT_DIFFERS_HELD", how)
    def test_5_the_historical_r93_format_is_verified_by_reconstruction_ONLY_WITH_AN_INDEPENDENT_WITNESS_and_reported(self):
        f, img, wit = fresh(); k = dkey(img); d = json.loads(img["audit"][k]); del d["ct"]; del d["fmt"]; put(img, k, d)      # exactly the R93 record shape
        r = F.Feed.compose(copy.deepcopy(img)).read(); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED"); self.assertIn("decision_settled:DECISION_HISTORICAL_FORMAT_NEEDS_AN_INDEPENDENT_WITNESS", r["missing"])      # R96 (dated 2026-12-16): without a witness it is AMBIGUOUS (also what a current decision looks like with fmt/ct stripped); R95 verified it unwitnessed
        w = REC.HistoricalWitness("SRC-SYN-W", {k: ("R93", hashlib.sha256(img["audit"][k]).hexdigest())}); g = F.Feed.compose(copy.deepcopy(img), historical=w, witness_source=PIN(w)); r = g.read(); self.assertEqual((r["status"], r["fields"].get("decision_format")), ("COMPLETE_VERIFIED", "HISTORICAL_FORMAT_R93_NO_ORIGINAL_CONTENT_WITNESSED"))
    def test_6_a_legacy_record_with_a_forged_operation_is_still_inconsistent_by_reconstruction(self):
        f, img, wit = fresh(); k = dkey(img); d = json.loads(img["audit"][k]); del d["ct"]; del d["fmt"]; d["op"] = "7" * 64; put(img, k, d)
        w = REC.HistoricalWitness("SRC-SYN-W", {k: ("R93", hashlib.sha256(img["audit"][k]).hexdigest())}); self.assertEqual(F.Feed.compose(copy.deepcopy(img), historical=w, witness_source=PIN(w)).read()["status"], "INCONSISTENT")      # R96: the witness covers these exact bytes; the operation is still reconstructed from the durable claims
    def test_7_a_valid_shared_completion_by_another_grant_set_is_still_verified(self):
        a, b = M.done(), M.done(M.B2); self.assertEqual((a.read()["status"], b.read()["status"]), ("COMPLETE_VERIFIED", "COMPLETE_VERIFIED"))
class Removal(unittest.TestCase):
    def test_8_each_guard_removal_flips_its_attack_to_verified_and_restoration_restores_the_hold(self):
        from stage_a.candidate_s3a import sim_recording as R
        orig = R.SimRecorder.read_decision
        def lenient(self, *a, **k): return ("VERIFIED", "")
        wrong = []
        R.SimRecorder.read_decision = lenient
        try:
            for how in CASES:
                f, img, wit = fresh(how)
                if F.Feed.compose(copy.deepcopy(img)).read()["status"] == "COMPLETE_VERIFIED": wrong.append(how)
        finally: R.SimRecorder.read_decision = orig
        self.assertEqual(sorted(wrong), sorted(CASES))
        for how in CASES:
            f, img, wit = fresh(how); self.assertNotEqual(F.Feed.compose(copy.deepcopy(img)).read()["status"], "COMPLETE_VERIFIED", how)
if __name__ == "__main__": unittest.main()
