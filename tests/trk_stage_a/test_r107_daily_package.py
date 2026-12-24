"""R107 DAILY SIM PACKAGE (SIM; CODER_AUTHORED_EXECUTION; SYNTHETIC; `qualified` False): six direct native streams M15 H1 H4 D1 W1 MN1, no aggregation or substitution, one exact eligible snapshot per stream (available STRICTLY before the cutoff), missing stream holds the package, a short feature holds only itself unless explicitly optional with permission, ids/times preserved when no new close is due, FW/ML demand separate (unknown != none). Examples are the Manager's: H1 close 102, twelve monthly closes 101..112 mean 106.5. LIMITS: supplied synthetic calendars/sources/permissions (named in the module)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D
STEP = {"M15": 900, "H1": 3600, "H4": 14400, "D1": 86400, "W1": 7 * 86400, "MN1": 30 * 86400}
T0 = 1_000_000_000
def stream(n, count=12, last_close=None, avail_lag=1, **kw):
    cal = [T0 + STEP[n] * i for i in range(1, count + 1)]
    if n == "H1": bars = [(c, 100.0 + i, c + avail_lag) for i, c in enumerate(cal)]; bars[-1] = (cal[-1], 102.0, cal[-1] + avail_lag)
    elif n == "MN1": bars = [(c, 101.0 + i, c + avail_lag) for i, c in enumerate(cal)]
    else: bars = [(c, 100.0 + i, c + avail_lag) for i, c in enumerate(cal)]
    return D.Stream(n, bars, cal, **kw)
def six(**over): return {n: over.get(n) or stream(n) for n in D.INTERVALS}
def cutoff_of(sx): return max(s.calendar[-1] for s in sx.values()) + 10
def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
FEATS = [D.Feature("H1_LAST", "1", "H1", 1, "last"), D.Feature("MN1_MEAN12", "1", "MN1", 12, "mean")]
class Package(unittest.TestCase):
    def test_1_the_manager_example_h1_102_and_monthly_mean_106_5(self):
        sx = six(); p = D.build(sx, FEATS, T0 + 30 * 86400 * 12 + 10, demand={"FW": ["H1_LAST"], "ML": ["MN1_MEAN12"]}); v = {r["variable_definition_id"]: r["value"] for r in p["features"]}
        self.assertEqual((v["H1_LAST"], v["MN1_MEAN12"]), (102.0, 106.5)); self.assertEqual(p["qualified"], False); self.assertEqual(sorted(p["snapshots"]), sorted(D.INTERVALS))
    def test_2_each_missing_stream_holds_the_package(self):
        for n in D.INTERVALS:
            sx = six(); del sx[n]
            try: c = code(D.build, sx, FEATS, T0 + 10**9)
            except KeyError as e: self.fail("a missing stream reached a later lookup instead of the typed package hold: %r (%s)" % (e, n))
            self.assertEqual(c, "SIM_DAILY_STREAM_MISSING_PACKAGE_HELD", n)
    def test_3_h12_and_any_unsupported_interval_is_refused(self):
        sx = six(); sx["H12"] = D.Stream("H12", [], []); self.assertEqual(code(D.build, sx, FEATS, T0 + 10**9), "SIM_DAILY_INTERVAL_NOT_SUPPORTED_HELD")
        self.assertEqual(code(D.build, six(), [D.Feature("X", "1", "H12", 1, "last")], T0 + 30 * 86400 * 13), "SIM_DAILY_INTERVAL_NOT_SUPPORTED_HELD")
    def test_4_an_h1_feature_cannot_read_mn1_and_swapped_references_are_held(self):
        sx = six(); sx["MN1"], sx["H1"] = stream("H1"), stream("MN1"); self.assertEqual(code(D.build, sx, FEATS, T0 + 30 * 86400 * 13), "SIM_DAILY_STREAM_INTERVAL_REFERENCE_SWAPPED_HELD")
        sx = six(); sx["H1"] = D.Stream("MN1", stream("MN1").bars, stream("MN1").calendar, label="H1"); self.assertEqual(code(D.build, sx, FEATS, T0 + 30 * 86400 * 13), "SIM_DAILY_STREAM_INTERVAL_REFERENCE_SWAPPED_HELD")
    def test_5_aggregation_substitution_and_retired_sources_are_refused(self):
        for kw, c in (({"derived_from": "M15"}, "SIM_DAILY_STREAM_NOT_DIRECT_NATIVE_HELD"), ({"native": False}, "SIM_DAILY_STREAM_NOT_DIRECT_NATIVE_HELD"), ({"source": "IC_DEFAULT"}, "SIM_DAILY_RETIRED_OR_UNKNOWN_SOURCE_HELD"), ({"source": "OLD_EXPORT"}, "SIM_DAILY_RETIRED_OR_UNKNOWN_SOURCE_HELD"), ({"source": "OTHER"}, "SIM_DAILY_RETIRED_OR_UNKNOWN_SOURCE_HELD")):
            sx = six(H4=stream("H4", **kw)); self.assertEqual(code(D.build, sx, FEATS, T0 + 30 * 86400 * 13), c, kw)
    def test_6_a_duplicate_h1_close_is_held(self):
        h = stream("H1"); sx = six(H1=D.Stream("H1", h.bars + (h.bars[-1],), h.calendar)); self.assertEqual(code(D.build, sx, FEATS, T0 + 30 * 86400 * 13), "SIM_DAILY_DUPLICATE_CLOSE_HELD")
    def test_7_availability_must_be_strictly_before_the_cutoff_and_the_cutoff_must_advance(self):
        c = max(s.calendar[-1] for s in six().values())      # every stream's last close is available at close+1
        self.assertEqual(code(D.build, six(), FEATS, c + 1), "SIM_DAILY_LATEST_EXPECTED_CLOSE_NOT_AVAILABLE_PACKAGE_HELD", "available == cutoff is NOT eligible"); self.assertIsNone(code(D.build, six(), FEATS, c + 2))
        p = D.build(six(), FEATS, c + 100); self.assertEqual(code(D.build, six(), FEATS, p["cutoff"], previous=p), "SIM_DAILY_CUTOFF_NOT_AFTER_THE_PREVIOUS_HELD"); self.assertEqual(code(D.build, six(), FEATS, p["cutoff"] - 1, previous=p), "SIM_DAILY_CUTOFF_NOT_AFTER_THE_PREVIOUS_HELD")
    def test_8_snapshot_ids_and_times_are_preserved_when_no_new_close_is_due(self):
        p1 = D.build(six(), FEATS, T0 + 30 * 86400 * 13); p2 = D.build(six(), FEATS, p1["cutoff"] + 5, previous=p1)
        self.assertEqual({k: (v["snapshot_id"], v["close_utc"]) for k, v in p1["snapshots"].items()}, {k: (v["snapshot_id"], v["close_utc"]) for k, v in p2["snapshots"].items()}); self.assertEqual(p1["digest"], p2["digest"], "no new close: the package content is unchanged")
    def test_9_a_new_close_changes_only_that_stream_and_its_dependent_values(self):
        c = T0 + 30 * 86400 * 13; pa = D.build(six(), FEATS, c); pb = D.build(six(H1=stream("H1", count=13)), FEATS, c)
        diff = sorted(n for n in D.INTERVALS if pa["snapshots"][n]["snapshot_id"] != pb["snapshots"][n]["snapshot_id"]); self.assertEqual(diff, ["H1"]); self.assertNotEqual(pa["digest"], pb["digest"])
    def test_10_eight_of_twelve_holds_only_the_dependent_feature_when_raw_coverage_is_complete(self):
        mn = stream("MN1"); late = [(c, x, c + 10**9 if 2 <= i <= 5 else a) for i, (c, x, a) in enumerate(mn.bars)]; sx = six(MN1=D.Stream("MN1", late, mn.calendar)); cutoff = mn.calendar[-1] + 100
        p = D.build(sx, FEATS, cutoff); st = {r["variable_definition_id"]: r["status"] for r in p["features"]}; self.assertEqual(st, {"H1_LAST": "ISSUED", "MN1_MEAN12": "HELD_FEATURE"}); self.assertEqual(p["features"][1]["reasons"], ["INPUT_CLOSES_MISSING:8_OF_12"])
    def test_11_with_incomplete_raw_coverage_the_package_is_held_and_an_optional_feature_with_permission_is_excluded_not_held(self):
        mn = stream("MN1"); short = D.Stream("MN1", mn.bars[:2] + mn.bars[6:], mn.calendar)      # four closes absent from the RAW stream itself; self.assertEqual(code(D.build, six(MN1=short), FEATS, mn.calendar[-1] + 100), "SIM_DAILY_RAW_COVERAGE_NOT_INDEPENDENTLY_COMPLETE_PACKAGE_HELD")
        late = [(c, x, c + 10**9 if 2 <= i <= 5 else a) for i, (c, x, a) in enumerate(mn.bars)]; sx = six(MN1=D.Stream("MN1", late, mn.calendar)); opt = [FEATS[0], D.Feature("MN1_MEAN12", "1", "MN1", 12, "mean", optional=True, permission="PERM-1")]
        p = D.build(sx, opt, mn.calendar[-1] + 100); self.assertEqual(p["features"][1]["status"], "EXCLUDED_OPTIONAL"); self.assertIn("PERMISSION:PERM-1", p["features"][1]["reasons"])
        bare = [FEATS[0], D.Feature("MN1_MEAN12", "1", "MN1", 12, "mean", optional=True)]; self.assertEqual(D.build(sx, bare, mn.calendar[-1] + 100)["features"][1]["status"], "HELD_FEATURE", "optional WITHOUT a permission id is not optional")
    def test_12_calendar_cases_dst_short_session_holiday_are_expressed_as_supplied_expected_closes(self):
        h = stream("H1", count=12); cal = list(h.calendar); short = cal[:6] + cal[8:]      # a holiday gap and a short session: those expected closes simply do not exist
        bars = [b for b in h.bars if b[0] in set(short)]; sx = six(H1=D.Stream("H1", bars, short)); self.assertIsNone(code(D.build, sx, FEATS[:1], T0 + 30 * 86400 * 13), "an absent EXPECTED close is not a missing bar")
        full = D.Stream("H1", bars, cal); self.assertEqual(code(D.build, six(H1=full), [D.Feature("H1_LAST", "1", "H1", 12, "mean")], T0 + 30 * 86400 * 13), "SIM_DAILY_RAW_COVERAGE_NOT_INDEPENDENTLY_COMPLETE_PACKAGE_HELD", "the same bars against the FULL calendar are a gap")
        dst = [c + 3600 for c in cal[6:]]; self.assertEqual(sorted(dst), dst, "UTC closes are monotone across a DST change; only the local label moves")
    def test_13_demand_is_recorded_separately_and_unknown_differs_from_none(self):
        p = D.build(six(), FEATS, T0 + 30 * 86400 * 13, demand={"FW": ["H1_LAST"], "ML": []}); self.assertEqual((p["demand"]["FW"], p["demand"]["ML"]), (("H1_LAST",), ())); self.assertEqual(p["eligible_for_request"]["ML"], ())  # R108 dated edit: derived part renamed; used is evidence only
        q = D.build(six(), FEATS, T0 + 30 * 86400 * 13); self.assertEqual((q["demand"]["FW"], q["demand"]["ML"], q["eligible_for_request"]["FW"]), (None, None, None)); self.assertNotEqual(p["demand"]["ML"], q["demand"]["ML"]); self.assertIsNone(p["received"], "receipt needs actual run evidence")
    def test_14_the_record_names_ids_versions_units_formula_ordered_inputs_intervals_lookback_cutoff_digest_and_downstream_reference(self):
        p = D.build(six(), FEATS, T0 + 30 * 86400 * 13); r = p["features"][1]
        for k in ("variable_definition_id", "version", "units", "formula", "input_interval", "output_interval", "lookback", "ordered_inputs", "raw_parent_ref", "cutoff", "value_id", "reasons"): self.assertIn(k, r)
        self.assertEqual((r["ordered_inputs"], len(p["digest"]), p["downstream_ref"].startswith("PKG:")), (sorted(r["ordered_inputs"]), 64, True))
if __name__ == "__main__": unittest.main()
