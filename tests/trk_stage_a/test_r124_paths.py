"""R124 S2 (L8-L10; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no production approver; no live action): the directed paths from the REAL sender through storage to a cold replay, and the opt-in six-interval package end to end. Direction coverage, stated once: Tracker->FW and Tracker->ML (route delivery, recipient store, cold replay), ML->Tracker (`used`), Tracker->Composer (order issued from the authorised request) and Composer->Tracker (build start, return package, consumption, cold reopen of the claim journal). FW->Tracker is NOT PRODUCED by the SIM path: the exact missing source is asserted, never inferred."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from stage_a.composer import order_authority as OA
from tracker_component.claims import ClaimService
from .fixtures import Rig, ANCHOR
from . import test_r83_strict_route as S
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import world, freeze
from .test_r123_consumer_value import attempt
from .test_r116_profiles import six_streams, build6, WIN6, DUE6, F, cut, SIX, THREE
from .test_r124_intent_authority import run_strict, side_rec, STREAM_B
from . import test_r107_daily_package as TP
def profile_pkg(profile, value, side):
    sx = six_streams() if profile == SIX else {n: s for n, s in six_streams().items() if n in D.PROFILES[THREE]}
    h = sx["H1"]; t, v, a = h.bars[-1]; h.bars = h.bars[:-1] + ((t, value, a),); feats = [D.Feature("H1_LAST", "1", "H1", 1, "last")]
    if profile == SIX: return D.build(sx, feats, cut(sx), profile=SIX, coverage_window=WIN6, due_schedule=DUE6, manifest={side: {"required": ["H1_LAST"], "optional": []}})
    return D.build(sx, feats, cut(sx), profile=THREE, manifest={side: {"required": ["H1_LAST"], "optional": []}})
class Delivery(unittest.TestCase):
    def test_1_both_profiles_deliver_through_the_route_credit_two_fw_three_ml_and_replay_cold(self):
        for profile in (THREE, SIX):
            for side, rq, want in (("FW", "fw-a", 2), ("ML", "ml-a", 3)):
                w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = profile_pkg(profile, float(v), side); self.assertEqual(pkg["profile"], profile); freeze(rec, side, pkg)
                r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x"); N, done = attempt(pkg, rec, side, rq, ids)
                self.assertEqual(N._counts(rq)["INDEPENDENTLY_VERIFIED"], want, (profile, side, done)); L = CE.cold_replay(pkg, N.export_bound(), *rec.ref); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], want)
                self.assertEqual(sorted(pkg["snapshots"]), sorted(D.PROFILES[profile])); self.assertNotIn("M20", pkg["snapshots"])
    def test_2_the_default_three_package_is_unchanged_and_six_is_a_separate_identity_with_an_independent_due_schedule(self):
        a = profile_pkg(THREE, 113.0, "ML"); b = profile_pkg(SIX, 113.0, "ML"); self.assertNotEqual(a["digest"], b["digest"]); self.assertEqual(b["coverage_basis"], {n: "INDEPENDENT_DUE_SCHEDULE" for n in D.INTERVALS}); self.assertNotIn("coverage_basis", a)
        self.assertEqual(sorted(a["snapshots"]), ["H1", "H4", "M15"]); self.assertEqual(sorted(b["snapshots"]), sorted(D.INTERVALS))
    def test_3_a_six_package_delivered_value_that_is_not_the_frozen_one_is_not_credited(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = profile_pkg(SIX, float(v) + 5, "ML"); freeze(rec, "ML", pkg); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x")
        N, done = attempt(pkg, rec, "ML", "ml-a", ids); self.assertEqual(N._counts("ml-a")["INDEPENDENTLY_VERIFIED"], 0)
class Directions(unittest.TestCase):
    def test_4_ml_to_tracker_use_is_a_stored_recipient_fact_and_fw_to_tracker_use_is_the_named_missing_source(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = CEV.legit(float(v)); freeze(rec, "FW", pkg); freeze(rec, "ML", pkg); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("FW", "ML"), operation="x")
        self.assertEqual(sorted(x["stage"] for x in rec.records() if x["kind"] == "ML"), ["acknowledged", "dispatched", "received", "used"]); self.assertNotIn("used", [x["stage"] for x in rec.records() if x["kind"] == "FW"])
        self.assertIn(["FW", "fw-a", CE.MISSING_FW_USE], [list(m) for m in rec.missing])
        reader = CE.RecipientReader(*rec.ref); self.assertEqual(reader.read("ml-a", "used")["stage"], "used"); self.assertIsNone(reader.read("fw-a", "used"))
    def test_5_tracker_to_composer_and_back_issue_build_consume_and_a_cold_reopen_keeps_the_fact(self):
        for name, r in (("FW A", side_rec("FORWARD_WALK")), ("FW B", side_rec("FORWARD_WALK", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS", **STREAM_B)), ("ML", side_rec("MACHINE_LEARNING"))):
            rig, stage, why = run_strict(r); self.assertEqual((stage, why), ("CONSUMED", None), name)
            c2 = ClaimService(rig.claims_journal, ANCHOR); self.assertEqual(c2.claim("CLAIM:REQ-1")["state"], "CONSUMED", name); self.assertEqual(len(c2.order_provenance(OA.order_id_for("cand-1"))), 0, name)
    def test_6_a_cold_reopen_does_not_consume_a_claim_that_was_never_built(self):
        r = side_rec("MACHINE_LEARNING", REQUEST_ORIGIN="FORWARD_WALK", **STREAM_B); rig, stage, why = run_strict(r); self.assertEqual(stage, "ISSUE"); self.assertIsNone(ClaimService(rig.claims_journal, ANCHOR).claim("CLAIM:REQ-1"))
if __name__ == "__main__": unittest.main()
