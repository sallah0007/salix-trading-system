"""R114 item 12 (package level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). NOT built (OPEN, named in the PR): an INDEPENDENT due schedule (holes / extras / in-progress / boundary / session changes / corrections); the calendar is still supplied WITH the stream, so FEATURE_LENGTH_ONLY is never relabelled as full coverage."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r107_daily_package import six, stream, cutoff_of, FEATS
from stage_a.errors import Refusal
def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    except Exception as e: return "CRASH:" + type(e).__name__      # an untyped crash is an ASSERTION failure here, never a pass
P = "SIM_DAILY_"
LONG = ("D1", "W1", "MN1")
class Iterator(unittest.TestCase):
    def test_1_a_one_shot_iterator_gives_the_same_package_as_a_list_with_definitions_and_without(self):
        s = six(); c = cutoff_of(s); defs = {f.fid: (f.version, f.interval, f.n, f.formula) for f in FEATS}
        for kw in ({}, {"definitions": defs}):
            a = D.build(s, list(FEATS), c, **kw); b = D.build(s, iter(FEATS), c, **kw); g = D.build(s, (f for f in FEATS), c, **kw)
            self.assertEqual(len(b["features"]), len(FEATS)); self.assertEqual(a["features"], b["features"]); self.assertEqual(a["features"], g["features"])
    def test_2_a_malformed_feature_container_is_a_typed_hold_before_any_effect(self):
        s = six()
        for bad in ("H1_LAST", b"x", {"H1_LAST": 1}, 5, None): self.assertEqual(code(D.build, s, bad, cutoff_of(s)), P + "FEATURES_MALFORMED_HELD", repr(bad))
class Calendar(unittest.TestCase):
    def dup(self, n):
        s = stream(n); cal = list(s.calendar); cal[4] = cal[3]; bars = [b for b in s.bars if b[0] != s.calendar[4]]; return D.Stream(n, bars, cal)
    def test_3_a_duplicated_due_close_is_never_twelve_distinct_bars(self):
        for n in LONG:
            s = six(**{n: self.dup(n)}); f = [D.Feature("L", "1", n, 1, "last")]
            self.assertEqual(code(D.build, s, f, cutoff_of(s), coverage_window={n: 12}), P + "COVERAGE_WINDOW_CALENDAR_NOT_STRICTLY_ORDERED_HELD", n)
            self.assertEqual(D.build(s, f, cutoff_of(s))["coverage_scope"][n], "FEATURE_LENGTH_ONLY", "without a window the narrower scope is still labelled as such")
    def test_4_an_out_of_order_calendar_and_the_clean_control(self):
        n = "D1"; s0 = stream(n); cal = list(s0.calendar); cal[2], cal[3] = cal[3], cal[2]; s = six(D1=D.Stream(n, list(s0.bars), cal)); f = [D.Feature("L", "1", n, 1, "last")]
        self.assertIn(code(D.build, s, f, cutoff_of(s), coverage_window={n: 12}), (P + "COVERAGE_WINDOW_CALENDAR_NOT_STRICTLY_ORDERED_HELD", P + "CALENDAR_NOT_ORDERED_HELD", P + "STREAM_MALFORMED_HELD") )
        c = six(); self.assertEqual(D.build(c, f, cutoff_of(c), coverage_window={n: 12})["coverage_scope"][n], 12)
