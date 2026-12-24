"""R114 item 11 (#binding74 item 12; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False): the strict edge needs a COMPLETE typed independently owned expectation; partial, extra or swapped expectations never consume COMPLETE_VERIFIED. OPEN (owner: Manager): the production owner of the expectation and its retention table (never the producer)."""
import unittest
from stage_a.candidate_s3a import sim_feed as F, sim_strict_profile as SP
from .test_r107_profile import make, EXPS, table
from .test_r107_source import run
from stage_a.errors import Refusal
def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    except Exception as e: return "CRASH:" + type(e).__name__      # an untyped crash is an ASSERTION failure here, never a pass
H = "SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:"
def feed(kind, exp):
    f = make(kind); return SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=lambda k, d, step: exp(k, step))
def mut(kind, fn):
    base = {key: dict(v) for key, v in EXPS[kind].items()}
    for key in list(base): base[key] = fn(key, base[key])
    return lambda k, step: base[(k, step)]
class Expectation(unittest.TestCase):
    def test_1_the_complete_reference_still_completes(self):
        for kind in ("fw", "ml"):
            f = feed(kind, lambda k, step: EXPS[kind][(k, step)]); self.assertIsNone(code(run, f, kind), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
    def test_2_a_partial_expectation_with_only_ids_is_held_not_completed(self):
        for kind in ("fw", "ml"):
            f = feed(kind, mut(kind, lambda key, v: {x: y for x, y in v.items() if x in ("row_id",)} or {"row_id": 1}))
            c = code(run, f, kind); self.assertTrue(c and c.startswith(H + "EXPECTATION_INCOMPLETE") or (c or "").startswith(H + "EXPECTATION_"), (kind, c)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
    def test_3_each_missing_key_is_named_and_held(self):
        for kind in ("fw", "ml"):
            keys = sorted(next(iter(v for k, v in EXPS[kind].items() if k[0] == ("ML" if kind == "ml" else "FW"))))
            for drop in keys:
                f = feed(kind, mut(kind, lambda key, v, drop=drop: {x: y for x, y in v.items() if not (x == drop and key[0] == ("ML" if kind == "ml" else "FW"))}))
                c = code(run, f, kind); self.assertEqual(c, H + ("EXPECTATION_MISSING" if len(keys) == 1 else "EXPECTATION_INCOMPLETE:" + drop), (kind, drop))      # a one-key FW expectation with its key dropped is an EMPTY expectation
    def test_4_an_extra_unknown_key_is_held_even_when_every_required_key_is_right(self):
        for kind in ("fw", "ml"):
            f = feed(kind, mut(kind, lambda key, v: dict(v, request_id="x"))); self.assertEqual(code(run, f, kind), H + "EXPECTATION_UNKNOWN_KEY:request_id", kind); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED")
    def test_5_swapped_fields_between_sides_and_a_wrong_value_are_held(self):
        f = feed("ml", mut("ml", lambda key, v: dict(v, row_id=str(v["row_id"]) + "x"))); self.assertEqual(code(run, f, "ml"), H + "row_id")
        f = feed("ml", mut("ml", lambda key, v: dict(v, generation_binding_ref=v["row_eligibility_reason"], row_eligibility_reason=v["generation_binding_ref"]))); self.assertTrue((code(run, f, "ml") or "").startswith(H), "swapped values are a held mismatch")
        f = feed("fw", mut("fw", lambda key, v: dict(v, bindings_encoded=()))); self.assertTrue((code(run, f, "fw") or "").startswith(H))
        f = feed("fw", mut("fw", lambda key, v: dict(v, bindings_encoded=list(v["bindings_encoded"])))); self.assertTrue((code(run, f, "fw") or "").startswith(H + "EXPECTATION_BINDINGS_MALFORMED"))
