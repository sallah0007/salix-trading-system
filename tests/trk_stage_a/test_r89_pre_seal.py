"""R89 item 8 (SIM; CODER_AUTHORED_EXECUTION). BASELINE on R88 code BEFORE repair (Manager): interrupted after the recording save and before `_progress('recorded')`, then mixed with a fresh synthetic witness and a MISSING audit, or the audit / derived / both from the equal-valued (100,13,8,20),(989,4,10,21) run: all four variants issued on resume and read COMPLETE_VERIFIED (the resume found the record by identity and sealed whatever was there). Repair: `_pre_seal` validates the partial evidence against the intent (plan value, exact content, purpose-bound claim digests) before accepting or sealing; any foreign/differing byte is a typed hold with zero new effects; a clean prefix is completed once by the exact idempotent retry."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC, sim_fw_ml as FM
from .test_r88_cross_store import open_mixed, EQ, done
class Stop(Exception): pass
def cut(kind):
    f = F.Feed.new(); n = [0]
    if kind in ("claim1", "claim2"):
        o = f.rec._claim; lim = 1 if kind == "claim1" else 2
        def c(*a, **k):
            r = o(*a, **k); n[0] += 1
            if n[0] == lim: raise Stop()
            return r
        f.rec._claim = c
    elif kind == "after_save":
        o = f.rec._persist
        def p(*a, **k): r = o(*a, **k); raise Stop()
        f.rec._persist = p
    elif kind == "before_progress_recorded":
        o = f._progress
        def pg(flag, *a, **k):
            if flag == "recorded": raise Stop()
            return o(flag, *a, **k)
        f._progress = pg
    elif kind in ("after_issue", "before_progress_issued"):
        if kind == "after_issue":
            o = FM.SimPredictiveIssuer.issue
            def iss(self, *a, **k): r = o(self, *a, **k); raise Stop()
            FM.SimPredictiveIssuer.issue = iss
        else:
            o = f._progress
            def pg2(flag, *a, **k):
                if flag == "issued": raise Stop()
                return o(flag, *a, **k)
            f._progress = pg2
    try:
        try: f.run()
        except Stop: pass
    finally:
        if kind == "after_issue": FM.SimPredictiveIssuer.issue = o
    return f
def counts(im): return (len(im["derived"]), len([k for k in im["audit"] if "sim-recording/reserve/" not in k and "sim-recording/decision/" not in k]), len(im["issuer"]))      # R92: the claims proper; the durable group RESERVATION keys are a separate prefix
class Cuts(unittest.TestCase):
    def test_1_every_added_cut_recovers_once_with_exact_effects_and_a_zero_write_second_resume(self):
        for kind in ("claim1", "claim2", "after_save", "before_progress_recorded", "after_issue", "before_progress_issued"):
            f = cut(kind)
            if kind not in ("after_issue", "before_progress_issued"): self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)      # after the issuer write every STORE is complete: only the plan flag is missing
            g = open_mixed(f.images()); self.assertNotIn(g.read()["status"], ("CORRUPT", "INCONSISTENT"), kind)
            g.resume(g.w.auth.evidence()); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", kind); self.assertEqual(counts(g.images()), (1, 2, 1), kind); b = copy.deepcopy(g.images()); g.resume(g.w.auth.evidence()); self.assertEqual(g.images(), b, kind)
    def test_2_the_four_mixed_variants_that_used_to_complete_are_now_typed_holds_with_no_new_effect(self):
        base = cut("before_progress_recorded"); eq = done(EQ); bi, ei = base.images(), eq.images()
        for label, roles, want in (("eq audit", ("audit",), "SIM_FEED_PRE_SEAL_AUDIT_DIFFERS_FROM_INTENT_HELD"), ("eq derived", ("derived",), "SIM_FEED_PRE_SEAL_DERIVED_DIFFERS_FROM_INTENT_HELD"), ("eq audit+derived", ("audit", "derived"), "SIM_FEED_PRE_SEAL_")):
            m = copy.deepcopy(bi)
            for r in roles: m[r] = copy.deepcopy(ei[r])
            g = open_mixed(m); b = copy.deepcopy(g.images())
            try: g.resume(g.w.auth.evidence()); got = "NO HOLD"
            except Refusal as e: got = e.code
            self.assertTrue(got.startswith(want), (label, got)); self.assertEqual(g.images(), b, label); self.assertEqual(len(g.images()["issuer"]), 0, label)
    def test_3_a_missing_role_from_a_clean_partial_is_completed_once_not_blessed(self):
        bi = cut("before_progress_recorded").images()
        for label, roles in (("missing audit", ("audit",)), ("missing derived", ("derived",)), ("missing both", ("audit", "derived"))):
            m = copy.deepcopy(bi)
            for r in roles: m[r] = {}
            g = open_mixed(m); g.resume(g.w.auth.evidence()); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", label); self.assertEqual(counts(g.images()), (1, 2, 1), label)
    def test_4_a_foreign_extra_claim_or_extra_derived_key_is_held_never_sealed(self):
        bi = cut("before_progress_recorded").images(); m = copy.deepcopy(bi); m["audit"][REC.SimRecorder._akey("OTHER")] = b"0" * 64; g = open_mixed(m)
        try: g.resume(g.w.auth.evidence()); got = None
        except Refusal as e: got = e.code
        self.assertEqual(got, "SIM_FEED_PRE_SEAL_FOREIGN_AUDIT_HELD")
        m = copy.deepcopy(bi); m["derived"][REC._dkey(("XAUUSD", "H1", "other-formula", 10))] = next(iter(m["derived"].values())); g = open_mixed(m)
        try: g.resume(g.w.auth.evidence()); got = None
        except Refusal as e: got = e.code
        self.assertEqual(got, "SIM_FEED_PRE_SEAL_FOREIGN_DERIVED_HELD")
if __name__ == "__main__": unittest.main()
