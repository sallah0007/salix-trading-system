"""R118 item 3 (R117/ML request and event, #201; SIM; CODER_AUTHORED_EXECUTION). FOUND on 76d12096: `consume(consumer_h1=...)` compared with `dict(consumer_h1) != dict(self.h1ml)`, so ELIGIBILITY_AS_OF_T 60 -> 60.0, CREATED_TS, BOUND_HEALTH_RESOLVED_AT and RESOLUTION_VISIBILITY_WATERMARK 0 -> False / 0.0 (21 wrong-typed values) were ACCEPTED while changed VALUES were refused. WHY MISSED: earlier tests varied values, never the Python type of an equal value. FIX: an exact TYPED recursive comparison before any effect."""
import copy, unittest
from stage_a.errors import Refusal
from . import r91_world as W
from .test_r107_source import code

PIN = "SIM_ML_CONSUME_H1_DIFFERS_FROM_THE_GATEWAY_PIN_HELD"
def wrongs(h1):
    out = []
    for k, v in h1.items():
        if type(v) is int and not isinstance(v, bool): alts = [float(v)] + ([False] if v == 0 else []) + ([True] if v == 1 else [])
        elif type(v) is float: alts = [int(v)] if v == int(v) else []
        elif type(v) is bool: alts = [int(v), float(v)]
        else: continue
        for a in alts: out.append((k, a))
    return out

class Typed(unittest.TestCase):
    def test_1_every_equal_but_differently_typed_value_is_refused_before_any_effect_and_the_exact_pin_succeeds(self):
        for phase in ("fresh", "cold"):
            f, c = W.world(); 
            if phase == "cold": g, c = W.cold(f)
            h1 = dict(c.h1ml); cases = wrongs(h1); self.assertGreaterEqual(len(cases), 4, h1)
            s0 = W.snap(c.f)
            for k, v in cases:
                bad = dict(h1); bad[k] = v; self.assertEqual(bad[k], h1[k]); self.assertIsNot(type(bad[k]), type(h1[k]))
                self.assertEqual(code(W.go, c, consumer_h1=bad), PIN, (phase, k, v)); self.assertEqual(W.snap(c.f), s0, (phase, k, v, "no effect"))
            bad = dict(h1); bad["ELIGIBILITY_AS_OF_T"] = h1["ELIGIBILITY_AS_OF_T"] + 1; self.assertEqual(code(W.go, c, consumer_h1=bad), PIN)
            self.assertIsNone(code(W.go, c, consumer_h1=dict(h1)), "the exact typed pin succeeds")
if __name__ == "__main__": unittest.main()
