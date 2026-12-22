"""R124 S1-4 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on 7d5bff39: FW needs nine variables, ML ten; the tenth (V10, MN1, twelve closes) has only eleven available. (1) The combined build with ML's tenth required HELD the whole package, so FW alone could not succeed; (2) omitting `required` let ML run with nine and no obligation; (3) a ledger request of the nine eligible ids showed nine used and ZERO exclusions although ten were required. Obligations now come from an independent effective manifest the caller's demand / required cannot shrink; `build_by_side` isolates the sides; a request must cover its side's obligations; `account_by_id` lists every id with its state and reasons."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D
from . import test_r107_daily_package as TP
IDS9 = tuple("V%d" % i for i in range(1, 10)); IDS10 = IDS9 + ("V10",)
def feats(**kw): return [D.Feature("V%d" % i, "1", "H1", 1, "last") for i in range(1, 10)] + [D.Feature("V10", "1", "MN1", 12, "mean", **kw)]
def streams(mn1=11):
    s = TP.six(); s["MN1"] = TP.stream("MN1", count=mn1); return s
def man(fw=IDS9, ml=IDS10, opt_ml=()):
    return {"FW": {"required": tuple(fw), "optional": ()}, "ML": {"required": tuple(i for i in ml if i not in opt_ml), "optional": tuple(opt_ml)}}
def code(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
P = "SIM_DAILY_"
class Reproduction(unittest.TestCase):
    def test_1_the_combined_required_build_holds_both_but_the_isolated_build_lets_fw_succeed(self):
        s = streams(); cut = TP.cutoff_of(s)
        self.assertEqual(code(D.build, s, feats(), cut, manifest=man()), P + "REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD")
        got = D.build_by_side(s, feats(), cut, manifest=man()); self.assertIsNone(got["FW"]["held"]); self.assertEqual(got["ML"]["held"], P + "REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD"); self.assertIsNone(got["ML"]["package"])
        self.assertEqual(sorted(x["variable_definition_id"] for x in got["FW"]["package"]["features"]), sorted(IDS9), "no ML-only variable in the FW package")
    def test_2_omitting_required_no_longer_shrinks_the_ml_obligation(self):
        s = streams(); cut = TP.cutoff_of(s)
        self.assertEqual(code(D.build, s, feats(), cut, manifest=man(), demand={"FW": IDS9, "ML": IDS10}), P + "REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD")
        self.assertEqual(code(D.build, s, feats(), cut, manifest=man(), demand={"FW": IDS9, "ML": IDS9}), P + "DEMAND_NOT_THE_EFFECTIVE_MANIFEST_HELD")
        self.assertEqual(code(D.build, s, feats(), cut, manifest=man(), required={"ML": IDS9}), P + "REQUIRED_NOT_THE_EFFECTIVE_MANIFEST_HELD")
        p = D.build(s, feats(), cut, demand={"FW": IDS9, "ML": IDS10}); self.assertEqual(len(p["eligible_for_request"]["ML"]), 9, "the legacy call without a manifest is unchanged (documented), which is why the manifest exists")
    def test_3_a_request_of_the_nine_eligible_ids_is_not_a_silent_shrink(self):
        s = streams(12); cut = TP.cutoff_of(s); p = D.build(s, feats(), cut, manifest=man()); L = D.ConsumerLedger(p)
        self.assertEqual(code(L.request, "ML", "ml-a", list(IDS9), effective_version="v1", schedule="15m", dispatch_id="D1"), P + "CONSUMER_REQUEST_OMITS_REQUIRED_HELD")
        L.request("ML", "ml-a", list(IDS10), effective_version="v1", schedule="15m", dispatch_id="D1"); self.assertEqual([x["id"] for x in L.account_by_id("ml-a")], list(IDS10))
class Matrix(unittest.TestCase):
    def test_4_ten_ten_nine_ten_ten_nine_nine_nine(self):
        s12 = streams(12); s11 = streams(11); c = TP.cutoff_of(s12)
        for n, (fw, ml, st, fw_ok, ml_ok) in {"10/10": (IDS10, IDS10, s12, True, True), "9/10": (IDS9, IDS10, s12, True, True), "10/9": (IDS10, IDS9, s12, True, True), "9/9": (IDS9, IDS9, s12, True, True),
                                             "10/10 short": (IDS10, IDS10, s11, False, False), "9/10 short": (IDS9, IDS10, s11, True, False), "10/9 short": (IDS10, IDS9, s11, False, True), "9/9 short": (IDS9, IDS9, s11, True, True)}.items():
            got = D.build_by_side(st, feats(), c, manifest=man(fw, ml)); self.assertEqual((got["FW"]["held"] is None, got["ML"]["held"] is None), (fw_ok, ml_ok), n)
            for side, ids in (("FW", fw), ("ML", ml)):
                if got[side]["package"] is not None: self.assertEqual(tuple(sorted(x["variable_definition_id"] for x in got[side]["package"]["features"])), tuple(sorted(ids)), (n, side))
    def test_5_a_required_variable_is_held_but_an_approved_optional_exclusion_is_recorded_not_hidden(self):
        s = streams(); c = TP.cutoff_of(s); opt = feats(optional=True, permission="OWNER-APPROVED-1")
        got = D.build_by_side(s, opt, c, manifest=man(opt_ml=("V10",))); self.assertIsNone(got["ML"]["held"]); p = got["ML"]["package"]; L = D.ConsumerLedger(p); L.request("ML", "ml-a", list(IDS10), effective_version="v1", schedule="15m", dispatch_id="D1")
        v10 = [x for x in L.account_by_id("ml-a") if x["id"] == "V10"][0]; self.assertEqual((v10["state"], v10["required"], v10["requested"]), ("EXCLUDED", False, True)); self.assertTrue(any(z.startswith("PERMISSION:") for z in v10["reasons"]))
        self.assertEqual(D.build_by_side(s, feats(), c, manifest=man(opt_ml=("V10",)))["ML"]["held"], P + "OPTIONAL_VARIABLE_HELD_WITHOUT_APPROVED_EXCLUSION_HELD")
    def test_6_removed_late_and_duplicate_variables(self):
        s = streams(12); c = TP.cutoff_of(s)
        self.assertEqual(D.build_by_side(s, [f for f in feats() if f.fid != "V10"], c, manifest=man())["ML"]["held"], P + "REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD".replace("REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD", "DEMAND_UNKNOWN_OR_DUPLICATE_VARIABLE_HELD"))
        self.assertEqual(D.build_by_side(s, feats() + [D.Feature("V1", "1", "H1", 1, "last")], c, manifest=man())["FW"]["held"], P + "FEATURE_IDENTITY_MALFORMED_OR_DUPLICATE_HELD")
        late = TP.stream("MN1", count=12, avail_lag=10**9); s["MN1"] = late
        self.assertIsNotNone(D.build_by_side(s, feats(), c, manifest=man())["ML"]["held"])
    def test_7_shared_and_independent_dependencies(self):
        s = streams(12); c = TP.cutoff_of(s); del s["H4"]
        got = D.build_by_side(s, feats(), c, manifest=man()); self.assertEqual((got["FW"]["held"], got["ML"]["held"]), (P + "STREAM_MISSING_PACKAGE_HELD",) * 2, "a SHARED stream holds every side with the same code")
        s2 = streams(11); got = D.build_by_side(s2, feats(), TP.cutoff_of(s2), manifest=man()); self.assertEqual((got["FW"]["held"], got["ML"]["held"] is not None), (None, True), "an independent variable holds only its own side")
    def test_8_isolation_has_no_data_leakage_between_the_sides(self):
        s = streams(12); c = TP.cutoff_of(s); got = D.build_by_side(s, feats(), c, manifest=man()); fw, ml = got["FW"]["package"], got["ML"]["package"]
        self.assertNotIn("V10", [x["variable_definition_id"] for x in fw["features"]]); self.assertEqual(set(fw["obligations"]), {"FW"}); self.assertEqual(set(ml["obligations"]), {"ML"}); self.assertNotEqual(fw["digest"], ml["digest"]); self.assertNotIn("V10", repr(fw["demand"]))
        self.assertEqual(D.build_by_side(s, feats(), c, manifest=man(ml=IDS10 + ()))["FW"]["package"]["digest"], fw["digest"], "the FW package does not depend on the ML manifest")
        self.assertEqual(D.build_by_side(s, feats(), c, manifest=man(ml=IDS9))["FW"]["package"]["digest"], fw["digest"])
class Account(unittest.TestCase):
    def test_9_per_id_states_and_reasons_are_kept_apart(self):
        s = streams(12); c = TP.cutoff_of(s); p = D.build_by_side(s, feats(), c, manifest=man())["ML"]["package"]; L = D.ConsumerLedger(p); L.request("ML", "ml-a", list(IDS10), effective_version="v1", schedule="15m", dispatch_id="D1")
        L.evidence("ml-a", "dispatched", list(IDS10)); L.evidence("ml-a", "acknowledged", list(IDS10[:5])); a = {x["id"]: x for x in L.account_by_id("ml-a")}
        self.assertEqual((a["V1"]["dispatched"], a["V1"]["acknowledged"], a["V1"]["received"]), (True, True, None)); self.assertEqual((a["V10"]["dispatched"], a["V10"]["acknowledged"]), (True, False)); self.assertTrue(all(x["state"] == "ISSUED" and x["required"] for x in a.values()))
if __name__ == "__main__": unittest.main()
