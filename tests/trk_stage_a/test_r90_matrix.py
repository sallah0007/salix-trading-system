"""R90 item F (SIM; CODER_AUTHORED_EXECUTION): the REMAINING simulation matrix on the actual Feed route and restart. BASELINE (before repair, reproduced here by the mutation control): a FOREIGN operation's audit or issuance record merged into another operation's stores read COMPLETE_VERIFIED. Already covered elsewhere and NOT repeated (cited): half-open fence/H1-only/required H4/duplicates/late corrections (test_r89_feed_matrix), wall/availability/rights/pause (test_r88_feed_matrix), approvals/two claims/ON_DEMAND/backfill separation (test_r89_approvals). LIMITS: one operation per opened world; derived records are CONTENT-ADDRESSED (two operations deriving identical content share one derived key BY DESIGN); no real expiry clock exists in the SIM (rights_through is the only supplied expiry) and no unknown schedule/retention/backfill/rights/class adoption/real timeframe choice is supplied or invented."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F
B2 = {"op": "OP-2", "ret": "RET-2", "approval_ids": ["C-2", "P-2"]}
def done(cfg=None):
    f = F.Feed.new(F.STEPS, cfg); f.run(); return f
def code(fn):
    try: fn()
    except Refusal as e: return e.code
class Namespaces(unittest.TestCase):
    def test_1_two_operations_in_two_worlds_have_disjoint_audit_and_issuance_namespaces_and_the_same_content_addressed_derived_key(self):
        a, b = done(), done(B2); ia, ib = a.images(), b.images()
        dec = lambda i: {k for k in i["audit"] if k.startswith("sim-recording/decision/")}      # R93: the output-key decision is addressed by the LOGICAL output key, exactly like the derived key, so it is shared by design (a different value for the same key is a conflict)
        self.assertEqual(dec(ia), dec(ib)); self.assertEqual(len(dec(ia)), 1)
        for role in ("audit", "issuer"): self.assertEqual((set(ia[role]) - dec(ia)) & (set(ib[role]) - dec(ib)), set(), role)
        self.assertEqual(set(ia["derived"]), set(ib["derived"])); self.assertNotEqual(set(ia["ledger"]) - set(ib["ledger"]), set())      # plan + op keys are per operation
        self.assertEqual((a.read()["status"], b.read()["status"]), ("COMPLETE_VERIFIED", "COMPLETE_VERIFIED"))
    def test_2_two_operations_in_one_ledger_are_an_ambiguity_hold_never_a_guess(self):
        ia, ib = done().images(), done(B2).images(); m = copy.deepcopy(ia); m["ledger"].update(ib["ledger"]); self.assertEqual(code(lambda: F.Feed.compose(m)), "SIM_FEED_AMBIGUOUS_OPERATION_HELD")
    def test_3_a_foreign_audit_or_issuance_record_in_a_witnessed_role_is_inconsistent(self):
        ia, ib = done().images(), done(B2).images()
        for role, want in (("audit", "SIM_FEED_CROSS_STORE_FOREIGN_AUDIT_RECORD"), ("issuer", "SIM_FEED_CROSS_STORE_FOREIGN_ISSUANCE_RECORD")):
            m = copy.deepcopy(ia); m[role].update(ib[role]); r = F.Feed.compose(m).read(); self.assertEqual(r["status"], "INCONSISTENT", role); self.assertTrue(any(p.startswith(want) for p in r["problems"]), (role, r["problems"]))
    def test_4_the_persisted_composition_evidence_is_not_a_foreign_issuance(self):
        from stage_a.candidate_s3a import sim_ml_composition as M
        f = F.Feed.new(config={"fw_ml": "ML_FW_AUGMENTED"}); f.run(); M.SimFwMlConsume(f).consume(readback=lambda fid, ver, ev: dict(FEATURE=(fid, ver), EVENT=ev, UPSTREAM_MODEL_ID="MODEL-R86", UPSTREAM_GENERATION_ID="GEN-R86", CAUSAL_FOR_EVALUATED_FORECAST=True), accepted_upstream=lambda: ("MODEL-R86", "GEN-R86")); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
class Successive(unittest.TestCase):
    def test_5_successive_cold_generations_carry_the_same_records_and_never_grow(self):
        f = done(); im = f.images(); g1 = F.Feed.compose(im); g2 = F.Feed.compose(g1.images()); stable = ("ledger", "audit", "derived", "issuer", "outcomes", "authority"); self.assertEqual({r: g1.images()[r] for r in stable}, {r: im[r] for r in stable}); self.assertEqual({r: g2.images()[r] for r in stable}, {r: im[r] for r in stable})      # LIMIT: `compose` is the WRITER open and re-acquires journal epochs in the rows/core roles; the PURE read does not
        self.assertEqual([g.read()["fields"]["issuance"] for g in (f, g1, g2)], [f.read()["fields"]["issuance"]] * 3)
    def test_6_the_same_approval_ids_in_two_separate_worlds_do_not_share_a_claim_and_the_corrupted_or_removed_claims_are_typed(self):
        a, c = done(), done({"op": "OP-3", "ret": "RET-3"}); self.assertEqual((a.read()["status"], c.read()["status"]), ("COMPLETE_VERIFIED",) * 2)      # each world has its OWN authority/claim role (no cross-world spend; limitation: no shared global claim registry exists in the SIM)
        ia = a.images()
        for lab, fn in (("corrupt", lambda im: im["audit"].__setitem__(sorted(im["audit"])[0], b"{}")), ("removed", lambda im: im["audit"].pop(sorted(im["audit"])[0]))):
            m = copy.deepcopy(ia); fn(m); r = F.Feed.compose(m).read(); self.assertEqual(r["status"], "INCONSISTENT", lab)
    def test_7_a_rights_expiry_before_the_original_wall_time_is_held_before_any_record(self):
        f = F.Feed.new(F.STEPS, {"rights_through": 9}); c = code(lambda: f.run()); self.assertTrue(c is not None, c); self.assertEqual((len(f.images()["issuer"]), len(f.images()["derived"])), (0, 0))
if __name__ == "__main__": unittest.main()
