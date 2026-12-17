"""R108 item 14 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; synthetic): daily package typed inputs and consumer-evidence separation.
Manager repro on R107: replacing the last H1 close 102 with nan / inf / True kept close and availability and every feature was ISSUED; with only ten of eleven mean features defined, requesting 11 vs 10 gave the same PKG ref, excluded empty, received None and `used` 10 (inferred). Now: bars are exact typed finite; invalid lookback/duplicate/overflow hold; the package never claims `used`; a ConsumerLedger holds separate immutable request / dispatch / ack / receipt / use evidence."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r107_daily_package import six, cutoff_of, FEATS, code, T0
def with_h1_last(v):
    sx = six(); s = sx["H1"]; bars = list(s.bars); c, _x, a = bars[-1]; bars[-1] = (c, v, a); sx["H1"] = D.Stream("H1", bars, s.calendar, raw_ref=s.raw_ref); return sx
class Typed(unittest.TestCase):
    def test_1_nan_inf_bool_and_other_non_exact_closes_are_held_not_issued(self):
        s0 = six(); cut = cutoff_of(s0)
        for bad in (float("nan"), float("inf"), float("-inf"), True, False, "102", None, 1e999):
            self.assertEqual(code(D.build, with_h1_last(bad), FEATS, cut, demand={"FW": ["H1_LAST"]}), "SIM_DAILY_BAR_NOT_EXACT_FINITE_TYPED_HELD", repr(bad))
        self.assertIsNone(code(D.build, with_h1_last(102.0), FEATS, cut)); self.assertIsNone(code(D.build, with_h1_last(102), FEATS, cut))
    def test_2_non_integer_or_bool_instants_are_held(self):
        sx = six(); s = sx["H1"]; bars = list(s.bars); c, x, a = bars[-1]
        for bad in ((float(c), x, a), (c, x, float(a)), (True, x, a), (c, x, "9")):
            b2 = list(bars); b2[-1] = bad; sx2 = dict(sx); sx2["H1"] = D.Stream("H1", b2, s.calendar, raw_ref=s.raw_ref); self.assertEqual(code(D.build, sx2, FEATS, cutoff_of(sx)), "SIM_DAILY_BAR_NOT_EXACT_FINITE_TYPED_HELD", repr(bad))
    def test_3_invalid_lookback_duplicate_feature_overflow_and_unknown_formula_hold(self):
        s0 = six(); cut = cutoff_of(s0)
        for n in (0, -1, True, 1.5, 10**9): self.assertEqual(code(D.build, s0, [D.Feature("X", "1", "H1", n, "last")], cut), "SIM_DAILY_LOOKBACK_INVALID_HELD", repr(n))
        self.assertEqual(code(D.build, s0, [D.Feature("X", "1", "H1", 1, "last"), D.Feature("X", "1", "H1", 1, "last")], cut), "SIM_DAILY_FEATURE_IDENTITY_MALFORMED_OR_DUPLICATE_HELD")
        self.assertEqual(code(D.build, s0, [D.Feature("X", "1", "H1", 1, "median")], cut), "SIM_DAILY_FORMULA_UNKNOWN_HELD")
        s = s0["H1"]; big = [(c, 1.7e308, a) for c, _x, a in s.bars]; sx = dict(s0); sx["H1"] = D.Stream("H1", big, s.calendar, raw_ref=s.raw_ref)
        self.assertEqual(code(D.build, sx, [D.Feature("OVF", "1", "H1", 3, "mean")], cut), "SIM_DAILY_RESULT_NOT_FINITE_HELD")
class Evidence(unittest.TestCase):
    def feats(self, n=11): return [D.Feature("V%02d" % i, "1", "H1", i, "mean") for i in range(1, n + 1)]
    def test_4_the_package_never_claims_use_and_demand_11_vs_10_are_separate_requests_over_one_snapshot_ref(self):
        s0 = six(); cut = cutoff_of(s0); f = self.feats(11)
        p11 = D.build(s0, f, cut, demand={"FW": ["V%02d" % i for i in range(1, 12)], "ML": ["V%02d" % i for i in range(1, 11)]})
        self.assertIsNone(p11["used"]); self.assertIsNone(p11["received"]); self.assertNotEqual(p11["requested"]["FW"], p11["requested"]["ML"]); self.assertEqual(p11["downstream_ref"], D.build(s0, f, cut)["downstream_ref"], "one shared snapshot reference")
        L = D.ConsumerLedger(p11); L.request("FW", "fw-r1", p11["requested"]["FW"], effective_version="v1", schedule="15m"); L.request("ML", "ml-r1", p11["requested"]["ML"], effective_version="v1", schedule="60m")
        a, b = L.account("fw-r1"), L.account("ml-r1"); self.assertEqual((len(a["requested"]), len(b["requested"])), (11, 10)); self.assertTrue(all(a[k] is None for k in ("dispatched", "acknowledged", "received", "used")), "no evidence = unknown, never inferred")
    def test_5_evidence_is_ordered_bound_to_the_issued_request_and_never_inferred(self):
        s0 = six(); cut = cutoff_of(s0); ids = tuple("V%02d" % i for i in range(1, 12)); p = D.build(s0, self.feats(11), cut, demand={"FW": list(ids)}); L = D.ConsumerLedger(p); L.request("FW", "r", ids, effective_version="v1", schedule="15m")
        self.assertEqual(code(L.evidence, "r", "received"), "SIM_DAILY_CONSUMER_EVIDENCE_OUT_OF_ORDER_HELD"); self.assertEqual(code(L.evidence, "nope", "dispatched"), "SIM_DAILY_CONSUMER_EVIDENCE_UNBOUND_HELD")
        issued = tuple(r["variable_definition_id"] for r in p["features"] if r["status"] == "ISSUED"); L.evidence("r", "dispatched", issued); L.evidence("r", "acknowledged", issued[:3]); L.evidence("r", "received", issued[:2])
        a = L.account("r"); self.assertEqual((a["dispatched"], a["acknowledged"], a["received"], a["used"]), (issued, issued[:3], issued[:2], None)); self.assertEqual(code(L.evidence, "r", "used", issued[:3]), "SIM_DAILY_CONSUMER_EVIDENCE_OUT_OF_ORDER_HELD", "use only of what was received")
        L.evidence("r", "used", issued[:1]); self.assertEqual(L.account("r")["used"], issued[:1])
    def test_6_a_held_variable_is_excluded_with_its_reason_and_cannot_be_given_evidence(self):
        s0 = six(); cut = cutoff_of(s0); p = D.build(s0, [D.Feature("V01", "1", "H1", 1, "mean"), D.Feature("V99", "1", "H1", 9999, "mean")], cut, demand={"FW": ["V01", "V99"]})
        self.assertEqual({r["variable_definition_id"]: r["status"] for r in p["features"]}["V99"], "HELD_FEATURE"); L = D.ConsumerLedger(p); L.request("FW", "r", ("V01", "V99"), effective_version="v1", schedule="15m"); a = L.account("r")
        self.assertEqual(a["issued"], ("V01",)); self.assertEqual([e[0] for e in a["excluded"]], ["V99"]); self.assertEqual(code(L.evidence, "r", "dispatched", ("V99",)), "SIM_DAILY_CONSUMER_EVIDENCE_OUTSIDE_THE_ISSUED_REQUEST_HELD")
    def test_7_required_missing_holds_the_package_unknown_demand_differs_from_none_and_unknown_ids_hold(self):
        s0 = six(); cut = cutoff_of(s0); fs = [D.Feature("V01", "1", "H1", 1, "mean"), D.Feature("V99", "1", "H1", 9999, "mean")]
        self.assertEqual(code(D.build, s0, fs, cut, demand={"FW": ["V01", "V99"]}, required={"FW": ["V99"]}), "SIM_DAILY_REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD")
        self.assertEqual(code(D.build, s0, fs, cut, demand={"FW": ["V01"]}, required={"FW": ["V99"]}), "SIM_DAILY_REQUIRED_NOT_IN_THE_DECLARED_DEMAND_HELD"); self.assertEqual(code(D.build, s0, fs, cut, required={"FW": ["V01"]}), "SIM_DAILY_REQUIRED_NOT_IN_THE_DECLARED_DEMAND_HELD", "unknown demand cannot satisfy a requirement")
        self.assertEqual(code(D.build, s0, fs, cut, demand={"ML": ["NOPE"]}), "SIM_DAILY_DEMAND_UNKNOWN_OR_DUPLICATE_VARIABLE_HELD"); self.assertEqual(code(D.build, s0, fs, cut, demand={"ML": ["V01", "V01"]}), "SIM_DAILY_DEMAND_UNKNOWN_OR_DUPLICATE_VARIABLE_HELD")
        self.assertIsNone(code(D.build, s0, fs, cut, demand={"FW": ["V01"], "ML": []}, required={"FW": ["V01"]}))
if __name__ == "__main__": unittest.main()
