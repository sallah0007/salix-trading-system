"""R132 item 2 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETIC; `qualified` False): the independent due schedule must cover the WHOLE required lookback, not only the coverage window.
REPRODUCED on d1e6622c (TB74): window 6 with a mean over 7 or 12 closes passed a deleted or shifted index 1 or 6 (16 wrong issues in 192 variants); D1/W1/MN1 per side 36 wrong issues in 180. The offsets are SYNTHETIC CONTROLS (+11 -> +10 and +10 -> +11 around 5 April and 4 October 2026), NOT a broker or exchange rule and NOT a calendar classification.
`due_schedule[interval](cutoff)` is the existing immutable ordered synthetic UTC close list."""
import datetime, unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r116_profiles import six_streams, DUE6, SIX, cr, P
from .test_r107_daily_package import stream
E0 = datetime.datetime(1970, 1, 1)
def closes(start, off):      # 13 D1 closes at 17:00 local; `off(date)` is the SYNTHETIC explicit offset in hours
    out = []
    for i in range(13):
        d = start + datetime.timedelta(days=i); out.append(int((datetime.datetime(d.year, d.month, d.day, 17) - E0).total_seconds()) - off(d) * 3600)
    return out
CAL = {"APR": closes(datetime.date(2026, 3, 30), lambda d: 11 if d < datetime.date(2026, 4, 5) else 10), "OCT": closes(datetime.date(2026, 9, 28), lambda d: 10 if d < datetime.date(2026, 10, 4) else 11)}
def d1(cal, bad=None, mode=None):
    cal = list(cal); bars = [(c, 207.5, c + 1) for c in cal]; sc = list(cal)
    if mode == "delete": del bars[bad]; del sc[bad]
    elif mode == "shift": bars[bad] = (cal[bad] + 3600, 207.5, cal[bad] + 3601); sc[bad] = cal[bad] + 3600
    elif mode == "fixed24": sc = [cal[6] + 86400 * (i - 6) for i in range(13)]; bars = [(c, 207.5, c + 1) for c in sc]
    elif mode == "omit0": bars = bars[1:]; sc = sc[1:]
    return D.Stream("D1", bars, sc)
def build(cal, w, n, **kw):
    s = kw.pop("stream", None) or d1(cal); sx = six_streams(D1=s); due = kw.pop("due", None) or (lambda c: tuple(x for x in cal if x <= c))
    return D.build(sx, [D.Feature("D1_MEAN%d" % n, "1", "D1", n, "mean")], cal[-1] + 2, profile=SIX, coverage_window={k: (w if k == "D1" else 12) for k in D.INTERVALS}, due_schedule=dict(DUE6, D1=due), **kw)
def issued(cal, w, n, **kw):
    try: p = build(cal, w, n, **kw)
    except Exception: return False
    return p["features"][0]["status"] == "ISSUED"
class Lookback(unittest.TestCase):
    def test_1_the_synthetic_centres_are_where_they_are_said_to_be_and_the_gap_is_25h_or_23h(self):
        a, o = CAL["APR"], CAL["OCT"]; self.assertEqual((a[6] - a[5], o[6] - o[5]), (25 * 3600, 23 * 3600))
        self.assertEqual(datetime.datetime.utcfromtimestamp(a[6]).date(), datetime.date(2026, 4, 5)); self.assertEqual(datetime.datetime.utcfromtimestamp(o[6]).date(), datetime.date(2026, 10, 4))
    def test_2_clean_apr_and_oct_issue_207_5_for_every_window_and_mean(self):
        for k, cal in CAL.items():
            for w in (6, 7, 12):
                for n in (1, 6, 7, 12):
                    p = build(cal, w, n); self.assertEqual((p["features"][0]["status"], p["features"][0]["value"]), ("ISSUED", 207.5), (k, w, n))
    def test_3_a_deleted_or_shifted_index_is_issued_exactly_when_it_lies_outside_the_required_lookback(self):
        wrong = []; n_cases = 0; affected = 0
        for k, cal in CAL.items():
            for w in (6, 7, 12):
                for n in (6, 7, 12):
                    L = max(w, n)      # the INDEPENDENT oracle: the required suffix is the last L closes of the 13; an edit at index b touches it iff b >= 13 - L
                    for mode in ("delete", "shift"):
                        for bad in (1, 6):
                            n_cases += 1; want = bad < 13 - L; affected += not want
                            if issued(cal, w, n, stream=d1(cal, bad, mode)) != want: wrong.append((k, w, n, mode, bad, want))
                    self.assertTrue(issued(cal, w, n), (k, w, n))
        self.assertEqual((n_cases, wrong), (72, [])); self.assertGreater(affected, 20)
    def test_4_the_fixed_24h_calendar_and_an_omitted_first_close_are_issued_exactly_when_the_lookback_does_not_reach_them(self):
        for k, cal in CAL.items():
            for w in (6, 7, 12):
                for n in (6, 7, 12):
                    L = max(w, n)           # after index 6 the real calendar IS 24h-spaced, so a fixed 24h calendar differs only at indexes 0..5 (a suffix of 8 or more); omitting index 0 leaves the last 12 intact
                    self.assertEqual(issued(cal, w, n, stream=d1(cal, 0, "fixed24")), L < 8, (k, "fixed24", w, n)); self.assertTrue(issued(cal, w, n, stream=d1(cal, 0, "omit0")), (k, "omit0", w, n))
    def test_5_a_short_independent_schedule_holds_the_longer_lookback_but_not_the_shorter_one(self):
        cal = CAL["APR"]; short = lambda c: tuple(x for x in cal[-6:] if x <= c)
        self.assertTrue(issued(cal, 6, 6, due=short)); self.assertTrue(issued(cal, 6, 1, due=short))
        for n in (7, 12): self.assertFalse(issued(cal, 6, n, due=short), n)
    def test_6_a_feature_hold_is_typed_and_leaves_the_other_stream_feature_issued(self):
        cal = CAL["APR"]; sx = six_streams(D1=d1(cal, 1, "delete")); feats = [D.Feature("D1_MEAN12", "1", "D1", 12, "mean"), D.Feature("H1_LAST", "1", "H1", 1, "last")]
        p = D.build(sx, feats, cal[-1] + 2, profile=SIX, coverage_window=dict.fromkeys(D.INTERVALS, 6), due_schedule=dict(DUE6, D1=lambda c: tuple(x for x in cal if x <= c)))
        self.assertEqual([(f["variable_definition_id"], f["status"]) for f in p["features"]], [("D1_MEAN12", "HELD_FEATURE"), ("H1_LAST", "ISSUED")]); self.assertEqual(p["features"][0]["reasons"], ["STREAM_CALENDAR_DIFFERS_FROM_DUE_SCHEDULE_FOR_LOOKBACK"])
    def test_7_the_schedule_is_asked_once_per_stream_and_a_changing_answer_cannot_pass_one_check_and_fail_another(self):
        cal = CAL["OCT"]; calls = []
        def due(c): calls.append(c); return tuple(x for x in cal if x <= c)
        build(cal, 6, 12, due=due); self.assertEqual(len(calls), 1)
        flip = []
        def liar(c): flip.append(1); return tuple(x for x in cal if x <= c) if len(flip) == 1 else tuple(x + 3600 for x in cal if x <= c)
        self.assertTrue(issued(cal, 6, 12, due=liar))      # the one materialised tuple is the only one ever read
    def test_8_absent_bool_float_raising_and_unordered_clocks_are_holds_never_a_pass(self):
        cal = CAL["APR"]; ok = lambda c: tuple(x for x in cal if x <= c)
        def boom(c): raise RuntimeError("clock")
        for label, due, want in (("bool", lambda c: (True,) + ok(c)[1:], "DUE_SCHEDULE_MALFORMED_HELD"), ("float", lambda c: tuple(float(x) for x in ok(c)), "DUE_SCHEDULE_MALFORMED_HELD"), ("raising", boom, "DUE_SCHEDULE_RAISED_HELD"), ("unordered", lambda c: tuple(reversed(ok(c))), "DUE_SCHEDULE_MALFORMED_HELD"), ("string", lambda c: "abc", "DUE_SCHEDULE_MALFORMED_HELD"), ("future", lambda c: ok(c) + (c + 1,), "DUE_SCHEDULE_MALFORMED_HELD")):
            self.assertEqual(cr(build, cal, 6, 12, due=due), P + want, label)
        self.assertEqual(cr(D.build, six_streams(D1=d1(cal)), [D.Feature("X", "1", "D1", 6, "mean")], cal[-1] + 2, profile=SIX, coverage_window=dict.fromkeys(D.INTERVALS, 6)), P + "PROFILE_DUE_SCHEDULE_REQUIRED_HELD")
if __name__ == "__main__": unittest.main()
