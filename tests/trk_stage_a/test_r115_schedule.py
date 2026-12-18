"""R115 item 5 (package level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R114: with 13 supplied bars and a required window of 12, deleting (or shifting) one bar AND its matching calendar entry in the SAME stream left a consistent 12-bar history that passed the window check, and the package digest depended only on the latest snapshot and the issued values, so SIX such histories (D1/W1/MN1 x delete/shift) were issued under ONE identical digest. R115: the expected closes may come from an INDEPENDENT due schedule (not the stream), and the window content is part of the package identity."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r107_daily_package import six, stream, cutoff_of, code, STEP, T0
P = "SIM_DAILY_"
LONG = ("D1", "W1", "MN1")
N = 13
def long13(n): return stream(n, count=N)
def variants():
    """(name, interval, streams) for the baseline and the six delete / shift histories"""
    out = [("baseline", None, {x: (long13(x) if x in LONG else stream(x)) for x in D.INTERVALS})]
    for n in LONG:
        for kind in ("delete", "shift"):
            s = long13(n); bars = list(s.bars); cal = list(s.calendar); i = -5
            if kind == "delete": del bars[i]; del cal[i]
            else: c, v, a = bars[i]; bars[i] = (c + 1, v, a + 1); cal[i] = c + 1
            out.append((kind + ":" + n, n, {x: (D.Stream(n, bars, cal) if x == n else (long13(x) if x in LONG else stream(x))) for x in D.INTERVALS}))
    return out
def due(n): return lambda cutoff: tuple(c for c in (T0 + STEP[n] * i for i in range(1, N + 1)) if c <= cutoff)
DUE = {n: due(n) for n in LONG}
def cut(s): return max(max(x.calendar[-1] for x in s.values()), 0) + 10
F = [D.Feature("L", "1", "D1", 1, "last")]
class Schedule(unittest.TestCase):
    def test_1_the_old_behaviour_six_different_histories_one_digest(self):
        vs = variants(); base = D.build(vs[0][2], F, cut(vs[0][2]))["digest"]; seen = []
        for name, n, s in vs[1:]:
            p = D.build(s, F, cut(s), coverage_window={m: 12 for m in LONG}); seen.append((name, p["features"][0]["status"]))
            self.assertEqual(p["coverage_scope"][n], 12, name)
        self.assertEqual(len(seen), 6); self.assertTrue(all(st == "ISSUED" for _n, st in seen), "without an independent schedule the consistent 12-bar history still passes (the documented limit of a stream-supplied calendar)")
    def test_2_the_window_content_is_part_of_the_package_identity(self):
        vs = variants(); digs = {}
        for name, n, s in vs: digs[name] = D.build(s, F, cut(s), coverage_window={m: 12 for m in LONG})["digest"]
        self.assertEqual(len(set(digs.values())), 7, digs); self.assertEqual(len(set(D.build(s, F, cut(s))["digest"] for _n, _m, s in vs)), 1, "WITHOUT a window the digest is unchanged (the old identity): this is why the window content must be folded in")
        a = D.build(vs[0][2], F, cut(vs[0][2]), coverage_window={m: 12 for m in LONG}); b = D.build(vs[0][2], F, cut(vs[0][2]), coverage_window={m: 12 for m in LONG}); self.assertEqual((a["digest"], a["downstream_ref"]), (b["digest"], b["downstream_ref"]), "stable for the same history")
        self.assertEqual(a["coverage_basis"], {m: "STREAM_SUPPLIED_CALENDAR" for m in LONG})
    def test_3_an_independent_due_schedule_holds_every_deleted_or_shifted_history_and_passes_the_baseline(self):
        vs = variants(); ok = D.build(vs[0][2], F, cut(vs[0][2]), coverage_window={m: 12 for m in LONG}, due_schedule=DUE); self.assertEqual(ok["features"][0]["status"], "ISSUED"); self.assertEqual(ok["coverage_basis"], {m: "INDEPENDENT_DUE_SCHEDULE" for m in LONG})
        for name, n, s in vs[1:]: self.assertEqual(code(D.build, s, F, cut(s), coverage_window={m: 12 for m in LONG}, due_schedule=DUE), P + "COVERAGE_WINDOW_DUE_SCHEDULE_DIFFERS_HELD", name)
    def test_4_a_bad_due_schedule_is_held_not_ignored(self):
        s = variants()[0][2]; c = cut(s); cw = {m: 12 for m in LONG}
        self.assertEqual(code(D.build, s, F, c, due_schedule=DUE), P + "DUE_SCHEDULE_WITHOUT_A_COVERAGE_WINDOW_HELD")
        for bad in (["D1"], {"H12": due("D1")}, {"D1": 5}):
            self.assertEqual(code(D.build, s, F, c, coverage_window=cw, due_schedule=bad), P + "DUE_SCHEDULE_MALFORMED_HELD", bad)
        for label, fn, want in (("raises", lambda cutoff: 1 / 0, "DUE_SCHEDULE_RAISED_HELD"), ("too short", lambda cutoff: (T0 + STEP["D1"],), "COVERAGE_WINDOW_DUE_SCHEDULE_TOO_SHORT_HELD"), ("bool", lambda cutoff: (True,) * 12, "DUE_SCHEDULE_MALFORMED_HELD"), ("not increasing", lambda cutoff: (5,) * 13, "DUE_SCHEDULE_MALFORMED_HELD"), ("after cutoff", lambda cutoff: tuple(cutoff + i for i in range(1, 14)), "DUE_SCHEDULE_MALFORMED_HELD")):
            self.assertEqual(code(D.build, s, F, c, coverage_window=cw, due_schedule=dict(DUE, D1=fn)), P + want, label)
    def test_5_the_default_scope_and_a_window_without_a_schedule_are_unchanged(self):
        s = six(); p = D.build(s, F, cutoff_of(s)); self.assertNotIn("coverage_digests", p); self.assertEqual(p["coverage_scope"]["D1"], "FEATURE_LENGTH_ONLY")
