"""R94 item 10: the direct Feed.read (and resume) verifies the output-key DECISION relation, not only the key set. R93 returned COMPLETE_VERIFIED for a missing / foreign-operation / unreadable / R / K / zero-digest decision while the witnessed open_replay rejected all six."""
import copy, json, unittest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r90_matrix as M
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC

def dkey(f): return next(k for k in f.audit_store._d if k.startswith("sim-recording/decision/"))
def edit(f, how):
    k = dkey(f); raw, et = f.audit_store._d[k]; d = json.loads(raw)
    if how == "missing": del f.audit_store._d[k]; return
    if how == "unreadable": f.audit_store._d[k] = (b"!", et); return
    if how == "b2_op": g = M.done(M.B2); d["op"] = json.loads(g.audit_store._d[dkey(g)][0])["op"]      # a REAL operation digest, but one that completed no reservation in THIS world
    elif how == "st_R": d["st"] = "R"
    elif how == "st_K": d["st"] = "K"
    elif how == "cd_zero": d["cd"] = "0" * 64
    f.audit_store._d[k] = (json.dumps(d, sort_keys=True).encode("ascii"), et)
CASES = {"missing": "INCONSISTENT", "unreadable": "INCONSISTENT", "b2_op": "INCONSISTENT", "st_R": "INCOMPLETE", "st_K": "INCOMPLETE", "cd_zero": "INCONSISTENT"}
class Relation(unittest.TestCase):
    def test_1_the_unaltered_world_is_verified_with_a_C_decision_whose_operation_completed_a_reservation(self):
        f = M.done(); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(f.rec.read_decision("XAUUSD", "H1", f.plan()["identities"]["recording"], f.cfg["save"][0], claim_ids=f.plan()["identities"]["audit"]), ("VERIFIED", ""))
    def test_2_each_of_the_six_decision_alterations_is_typed_and_never_complete_verified_with_no_mutation(self):
        for how, want in CASES.items():
            f = M.done(); edit(f, how); before = copy.deepcopy(f.images()); r = f.read()
            self.assertEqual(r["status"], want, (how, r)); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED"); self.assertEqual(before, f.images(), how)      # a pure read: zero mutation
            if want == "INCONSISTENT": self.assertTrue(any(p.startswith("SIM_FEED_CROSS_STORE_DECISION_") for p in r["problems"]), (how, r["problems"]))
            else: self.assertTrue(any(m.startswith("decision_settled:") for m in r["missing"]), (how, r["missing"]))
    def test_3_a_valid_shared_completion_by_another_grant_set_is_still_verified(self):
        a = M.done(); b = M.done(M.B2); self.assertEqual((a.read()["status"], b.read()["status"]), ("COMPLETE_VERIFIED", "COMPLETE_VERIFIED"))
    def test_4_removing_the_relation_check_restores_the_six_wrongly_verified_so_the_test_can_fail(self):
        saved = REC.SimRecorder.read_decision; REC.SimRecorder.read_decision = lambda self, *a, **k: ("VERIFIED", "")
        try:
            wrong = []
            for how in CASES:
                f = M.done(); edit(f, how)
                if f.read()["status"] == "COMPLETE_VERIFIED": wrong.append(how)
            self.assertEqual(sorted(wrong), sorted(CASES))
        finally: REC.SimRecorder.read_decision = saved
    def test_5_direct_resume_refuses_the_inconsistent_three_and_completes_the_recoverable_ones_by_the_exact_retry(self):
        for how, want in CASES.items():
            f = M.done(); edit(f, how); before = copy.deepcopy(f.images())
            try: f.resume(f.w.auth.evidence()); code = None
            except Refusal as e: code = e.code
            if want == "INCONSISTENT": self.assertTrue(code and code.startswith("SIM_FEED_STORES_INCONSISTENT_HELD:SIM_FEED_CROSS_STORE_DECISION_"), (how, code))
            else: self.assertIsNone(code); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(json.loads(f.audit_store._d[dkey(f)][0])["st"], "C")      # R/K with the output durable: the resume is the EXACT original idempotent retry under freshly checked authority, and it settles the decision (no new value, no new claim)
            if want == "INCONSISTENT": self.assertEqual(before, f.images(), how)
            else: self.assertEqual({k for k in before["derived"]}, {k for k in f.images()["derived"]}); self.assertEqual({k for k in before["audit"]}, {k for k in f.images()["audit"]})
if __name__ == "__main__": unittest.main()
