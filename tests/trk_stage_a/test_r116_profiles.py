"""R116 item 13 (package level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; NO M20, NO aggregation, NO fallback, NO real source). Manager decision (R116 item 3): the Owner's DEFAULT is the ORIGINAL three native exports M15 H1 H4, unchanged; a SEPARATE, explicitly versioned opt-in package adds direct native D1 W1 MN1 for six. `build(profile=...)`: DEFAULT_THREE_V1 accepts exactly the three streams; OPT_IN_SIX_V1 accepts exactly the six AND makes the INDEPENDENT due history (due schedule + coverage window for every stream) MANDATORY. FOUND on R115: the independent due schedule was optional, so a six-stream build without one passed with a deleted/shifted bar (13 bars, window 12) removed together with its calendar entry. WHY the R115 tests missed it: they asserted the schedule catches the deletion WHEN SUPPLIED, and pinned the no-schedule behaviour as a documented limit; no test made absence itself a hold. `profile=None` is the legacy unlabelled six (named, not a pass)."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r107_daily_package import stream, code, STEP, T0
from .test_r115_schedule import variants, N, LONG, due
P = "SIM_DAILY_"
def cr(f, *a, **k):
    try: f(*a, **k); return None
    except Exception as e: return getattr(e, "code", "CRASH:" + type(e).__name__)      # a crash is an ASSERTION failure here, never a pass
SIX = "OPT_IN_SIX_V1"; THREE = "DEFAULT_THREE_V1"
def due_of(n, count): return lambda cutoff: tuple(c for c in (T0 + STEP[n] * i for i in range(1, count + 1)) if c <= cutoff)
def counts(n): return N if n in LONG else 12
def six_streams(**over): return {n: over.get(n) or stream(n, count=counts(n)) for n in D.INTERVALS}
DUE6 = {n: due_of(n, counts(n)) for n in D.INTERVALS}
WIN6 = {n: (12 if n in LONG else 12) for n in D.INTERVALS}
F = [D.Feature("H1_LAST", "1", "H1", 1, "last"), D.Feature("MN1_MEAN12", "1", "MN1", 12, "mean")]
def cut(sx): return max(x.calendar[-1] for x in sx.values()) + 10
def build6(sx, **k): return D.build(sx, F, cut(sx), profile=SIX, coverage_window=k.pop("coverage_window", WIN6), due_schedule=k.pop("due_schedule", DUE6), **k)
class Six(unittest.TestCase):
    def test_1_the_clean_six_completes_and_records_the_profile_and_the_independent_basis(self):
        p = build6(six_streams()); self.assertEqual(p["profile"], SIX); self.assertEqual(p["coverage_basis"], {n: "INDEPENDENT_DUE_SCHEDULE" for n in D.INTERVALS}); self.assertFalse(p["qualified"]); self.assertEqual(sorted(p["snapshots"]), sorted(D.INTERVALS))
    def test_2_a_missing_due_history_or_window_is_a_hold_not_a_pass(self):
        sx = six_streams()
        self.assertEqual(code(D.build, sx, F, cut(sx), profile=SIX, coverage_window=WIN6), P + "PROFILE_DUE_SCHEDULE_REQUIRED_HELD")
        self.assertEqual(code(D.build, sx, F, cut(sx), profile=SIX, due_schedule=DUE6), P + "DUE_SCHEDULE_WITHOUT_A_COVERAGE_WINDOW_HELD")
        self.assertEqual(code(D.build, sx, F, cut(sx), profile=SIX), P + "PROFILE_COVERAGE_WINDOW_REQUIRED_HELD")
        for n in D.INTERVALS:      # one stream missing from either map: no partial independence
            self.assertEqual(code(build6, sx, due_schedule={k: v for k, v in DUE6.items() if k != n}), P + "PROFILE_DUE_SCHEDULE_REQUIRED_HELD", n)
            self.assertEqual(code(build6, sx, coverage_window={k: v for k, v in WIN6.items() if k != n}), P + "PROFILE_COVERAGE_WINDOW_REQUIRED_HELD", n)
    def test_3_every_deleted_or_shifted_history_on_every_native_stream_is_held_by_the_independent_schedule(self):
        held = []
        for n in D.INTERVALS:
            for kind in ("delete", "shift"):
                s = stream(n, count=counts(n)); bars = list(s.bars); cal = list(s.calendar)
                if kind == "delete": del bars[-5]; del cal[-5]
                else: c, v, a = bars[-5]; bars[-5] = (c + 1, v, a + 1); cal[-5] = c + 1
                sx = six_streams(**{n: D.Stream(n, bars, cal)}); held.append(((kind, n), code(build6, sx)))
        self.assertEqual(len(held), 12)
        for k, c in held: self.assertIn(c, (P + "COVERAGE_WINDOW_DUE_SCHEDULE_DIFFERS_HELD", P + "COVERAGE_WINDOW_INCOMPLETE_HELD", P + "COVERAGE_WINDOW_CALENDAR_TOO_SHORT_HELD", P + "COVERAGE_WINDOW_DUE_SCHEDULE_TOO_SHORT_HELD"), k)
        self.assertEqual([k for k, c in held if c is None], [], "none of the 12 histories passes")
        self.assertTrue(any(c == P + "COVERAGE_WINDOW_DUE_SCHEDULE_DIFFERS_HELD" for _k, c in held), "at least one history is caught specifically by the independent schedule")
    def test_4_the_long_streams_d1_w1_mn1_with_13_bars_and_window_12_delete_index_6_and_shift_are_each_held(self):
        for n in LONG:
            s = stream(n, count=13); bars = list(s.bars); cal = list(s.calendar); del bars[6]; del cal[6]
            self.assertEqual(code(build6, six_streams(**{n: D.Stream(n, bars, cal)})), P + "COVERAGE_WINDOW_DUE_SCHEDULE_DIFFERS_HELD", n + ":delete6")
        self.assertIsNone(code(build6, six_streams()), "control: the intact thirteen-bar history passes the same schedule")
    def test_5_six_requires_exactly_the_six_streams(self):
        sx = six_streams(); three = {k: v for k, v in sx.items() if k in ("M15", "H1", "H4")}
        self.assertEqual(code(D.build, three, [D.Feature("H1_LAST", "1", "H1", 1, "last")], cut(three), profile=SIX, coverage_window=WIN6, due_schedule=DUE6), P + "STREAM_MISSING_PACKAGE_HELD")
        for bad in ("M20", "H12"): self.assertEqual(code(D.build, dict(sx, **{bad: stream("H1")}), F, cut(sx), profile=SIX, coverage_window=WIN6, due_schedule=DUE6), P + "INTERVAL_NOT_SUPPORTED_HELD", bad)
class Three(unittest.TestCase):
    def test_6_the_default_three_builds_with_exactly_m15_h1_h4_and_nothing_else(self):
        t = {n: stream(n) for n in ("M15", "H1", "H4")}; f = [D.Feature("H1_LAST", "1", "H1", 1, "last")]; self.assertIsNone(cr(D.build, t, f, cut(t), profile=THREE)); p = D.build(t, f, cut(t), profile=THREE); self.assertEqual(p["profile"], THREE); self.assertEqual(sorted(p["snapshots"]), ["H1", "H4", "M15"])
        self.assertEqual(cr(D.build, dict(t, D1=stream("D1")), f, cut(t), profile=THREE), P + "INTERVAL_NOT_SUPPORTED_HELD", "a direct D1 stream is not part of the default three")
        self.assertEqual(cr(D.build, {"M15": t["M15"], "H1": t["H1"]}, f, cut(t), profile=THREE), P + "STREAM_MISSING_PACKAGE_HELD")
        self.assertEqual(cr(D.build, t, [D.Feature("D1_LAST", "1", "D1", 1, "last")], cut(t), profile=THREE), P + "INTERVAL_NOT_SUPPORTED_HELD", "no feature may read an interval outside the profile")
    def test_7_the_two_profiles_never_share_a_package_identity_and_an_unknown_profile_is_held(self):
        t = {n: stream(n) for n in ("M15", "H1", "H4")}; f = [D.Feature("H1_LAST", "1", "H1", 1, "last")]; sx = six_streams(); a = build6(sx); b = D.build(sx, F, cut(sx), coverage_window=WIN6, due_schedule=DUE6); self.assertNotEqual(a["digest"], b["digest"], "a profile-labelled package is a different identity from the legacy unlabelled one"); self.assertNotIn("profile", b)
        for bad in ("M20", "DEFAULT_THREE", "", int):
            self.assertEqual(cr(D.build, t, f, cut(t), profile=bad), P + "PROFILE_UNKNOWN_HELD", str(bad))
class Deliveries(unittest.TestCase):
    def test_8_fw_h1_last_and_ml_h1_last_plus_mn1_mean12_are_two_deliveries_on_the_15m_schedule(self):
        sx = six_streams(); p = build6(sx, demand={"FW": ["H1_LAST"], "ML": ["H1_LAST", "MN1_MEAN12"]})
        L = D.ConsumerLedger(p, strict=False); L.request("FW", "rf", ["H1_LAST"], effective_version="v1", schedule="15m"); L.request("ML", "rm", ["H1_LAST", "MN1_MEAN12"], effective_version="v1", schedule="15m")
        a, b = L.account("rf"), L.account("rm"); self.assertNotEqual(a["delivery_id"], b["delivery_id"]); self.assertEqual((a["requested"], b["requested"]), (("H1_LAST",), ("H1_LAST", "MN1_MEAN12"))); self.assertEqual((a["schedule"], b["schedule"]), ("15m", "15m")); self.assertEqual(b["issued"], ("H1_LAST", "MN1_MEAN12"))
        self.assertEqual(code(L.request, "FW", "rx", ["H1_LAST", "MN1_MEAN12"], effective_version="v1", schedule="15m"), P + "CONSUMER_REQUEST_OUTSIDE_THE_DECLARED_DEMAND_HELD", "the FW side never silently widens to the ML demand")
if __name__ == "__main__": unittest.main()
