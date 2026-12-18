"""R113 item 2 (package level only; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False): independent coverage window, interval-bound value identity, approved definitions, whitespace close ids, delivery identity apart from the reusable snapshot. NOT built (OPEN): a separately versioned opt-in six-native path through Tracker, Composer, recipients, storage, reopen and report (REG() still refuses D1 W1 MN1). Controls: clean, failing, restored."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D, sim_native_schedule as N
from .test_r107_daily_package import six, stream, cutoff_of, FEATS, code, STEP, T0
from .test_r109_ledger import pk
P = "SIM_DAILY_"
LONG = ("D1", "W1", "MN1")
def drop(n, i=-5):
    s = stream(n); bars = list(s.bars); del bars[i]; return D.Stream(n, bars, list(s.calendar))
class Coverage(unittest.TestCase):
    def test_1_a_missing_fifth_bar_of_twelve_is_held_when_the_window_is_required_for_d1_w1_mn1(self):
        for n in LONG:
            s = six(**{n: drop(n)}); f = [D.Feature("L", "1", n, 1, "last")]
            self.assertEqual(D.build(s, f, cutoff_of(s))["features"][0]["status"], "ISSUED", n + ": the reported hole in the legacy default (documented as FEATURE_LENGTH_ONLY)")
            self.assertEqual(D.build(s, f, cutoff_of(s))["coverage_scope"][n], "FEATURE_LENGTH_ONLY")
            self.assertEqual(code(D.build, s, f, cutoff_of(s), coverage_window={n: 12}), P + "COVERAGE_WINDOW_INCOMPLETE_HELD", n)
    def test_2_the_complete_window_and_a_shorter_window_pass_and_the_scope_is_recorded(self):
        s = six(); f = [D.Feature("L", "1", "D1", 1, "last")]
        for w in (12, 5): p = D.build(s, f, cutoff_of(s), coverage_window={n: w for n in LONG}); self.assertEqual(p["coverage_scope"]["W1"], w); self.assertEqual(p["features"][0]["status"], "ISSUED")
        s2 = six(D1=drop("D1", -2)); self.assertEqual(D.build(s2, f, cutoff_of(s2), coverage_window={"D1": 1})["features"][0]["status"], "ISSUED", "a hole outside the required window is outside the claimed scope")
    def test_3_malformed_windows_and_a_window_longer_than_the_calendar_are_refused(self):
        s = six(); f = [D.Feature("L", "1", "D1", 1, "last")]
        for bad in ({"D1": 0}, {"D1": True}, {"H12": 3}, [("D1", 3)], {"D1": "12"}): self.assertEqual(code(D.build, s, f, cutoff_of(s), coverage_window=bad), P + "COVERAGE_WINDOW_MALFORMED_HELD", bad)
        self.assertEqual(code(D.build, s, f, cutoff_of(s), coverage_window={"D1": 13}), P + "COVERAGE_WINDOW_CALENDAR_TOO_SHORT_HELD")
class Identity(unittest.TestCase):
    def test_4_last_v1_at_the_same_close_price_availability_and_raw_ref_differs_across_d1_w1_mn1(self):      # the Manager repro: close 500, price 10, available 501, cutoff 502, raw_ref feed:A
        def st(n): return D.Stream(n, [(500, 10.0, 501)], [500], raw_ref="feed:A")
        s = {n: st(n) for n in D.INTERVALS}; ids = {}; refs = {}
        for n in LONG:
            p = D.build(s, [D.Feature("L", "1", n, 1, "last")], 502); ids[n] = p["features"][0]["value_id"]; refs[n] = p["downstream_ref"]
        self.assertEqual(len(set(ids.values())), 3, ids); self.assertEqual(len(set(refs.values())), 3, refs)
    def test_5_lookback_and_formula_are_part_of_the_identity(self):
        s = six(); a = D.build(s, [D.Feature("L", "1", "D1", 1, "last")], cutoff_of(s))["features"][0]["value_id"]; b = D.build(s, [D.Feature("L", "1", "D1", 2, "last")], cutoff_of(s))["features"][0]["value_id"]; c = D.build(s, [D.Feature("L", "1", "D1", 1, "mean")], cutoff_of(s))["features"][0]["value_id"]
        self.assertEqual(len({a, b, c}), 3)
    def test_6_an_unapproved_rebinding_of_a_feature_id_is_refused_and_the_approved_one_builds(self):
        s = six(); ok = {"L": ("1", "D1", 1, "last")}
        self.assertEqual(D.build(s, [D.Feature("L", "1", "D1", 1, "last")], cutoff_of(s), definitions=ok)["features"][0]["status"], "ISSUED")
        for f in (D.Feature("L", "1", "W1", 1, "last"), D.Feature("L", "1", "D1", 2, "last"), D.Feature("L", "1", "D1", 1, "mean"), D.Feature("L", "2", "D1", 1, "last"), D.Feature("Z", "1", "D1", 1, "last")): self.assertEqual(code(D.build, s, [f], cutoff_of(s), definitions=ok), P + "FEATURE_DEFINITION_REBINDING_HELD", f)
    def test_7_the_delivery_identity_is_distinct_per_request_while_the_package_ref_is_reusable(self):
        p = pk(); L = D.ConsumerLedger(p); L.request("FW", "r1", ["H1_LAST"], effective_version="v1", schedule="15m"); L.request("FW", "r2", ["H1_LAST"], effective_version="v1", schedule="15m")
        a, b = L.account("r1"), L.account("r2"); self.assertEqual(a["package_ref"], b["package_ref"]); self.assertNotEqual(a["delivery_id"], b["delivery_id"])
class Gate(unittest.TestCase):
    def streams(self, n, cid):
        out = {m: {"close_id": "c-" + m, "available": 10, "due": True, "state": "VERIFIED", "prior": None} for m in N.NATIVE}; out[n] = dict(out[n], close_id=cid); return out
    def test_8_a_blank_or_whitespace_padded_due_id_is_held_on_all_six_and_a_clean_id_passes(self):
        for n in N.NATIVE:
            for bad in ("", " ", "  x", "x "): self.assertEqual(code(N.snapshot_gate, 20, self.streams(n, bad)), "SIM_NATIVE_DUE_STREAM_MISSING_OR_HELD", (n, bad))
            self.assertEqual(N.snapshot_gate(20, self.streams(n, "ok"))["closes"][n], "ok")
if __name__ == "__main__": unittest.main()
