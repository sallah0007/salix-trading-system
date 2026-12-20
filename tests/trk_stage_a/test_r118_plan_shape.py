"""R118 item 5 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 76d12096: a stored issued parent re-sealed with `sub_ids` empty / null / a list of empty or non-list members crashed `_check_membership_map` with IndexError / TypeError (nine cases over the three cuts) instead of a typed hold, because the comprehension indexed `e[:-1]` / `e[-1]` before any shape check. WHY MISSED: R116's swap/population controls edited values inside well-formed pairs. FIX: validate the plan shape (list of lists of length >= 2 with a string sub id) BEFORE membership, typed hold SIM_SETTLED_PARENT_STORED_PLAN_SHAPE_HELD; the crash was never an accepted refusal (the assertion below requires the typed code)."""
import unittest
from . import test_r112_recovery as R
from .test_r116_population import edit, snap, CUTS
from stage_a.errors import Refusal
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
    except Exception as e: return "CRASH:" + type(e).__name__      # a crash is never counted as a refusal, and is an ASSERTION failure below, not a harness crash

SHAPES = {"empty": lambda r: r.__setitem__("sub_ids", []), "null": lambda r: r.__setitem__("sub_ids", None), "empty_members": lambda r: r.__setitem__("sub_ids", [[] for _ in r["sub_ids"]]),
          "non_list_members": lambda r: r.__setitem__("sub_ids", ["x" for _ in r["sub_ids"]]), "unhashable_key": lambda r: r.__setitem__("sub_ids", [[{"a": 1}, "s"] for _ in r["sub_ids"]]), "key_missing": lambda r: r.pop("sub_ids")}
class Shape(unittest.TestCase):
    def _case(self, k, lab, fn):
        with R.legacy_off():
            env = R.Env(k)
            with env.active():
                f, sp, box = R.cut(k, env, lab); ps = [x[len("issue/package/"):] for x in env.store._d if x.startswith("issue/package/")]
                for p in ps: edit(env, p, fn)
                g = R.reopen(k, env, box, env.sp()); s0 = snap(g, env); c = code(R.resume, g, k); s1 = snap(g, env)
                return c, g.read()["status"], all(a == b for a, b in zip(s0, s1))
    def test_1_every_malformed_plan_shape_is_a_typed_hold_before_any_effect_at_every_cut(self):
        n = 0
        for k, lab in CUTS:
            for name, fn in SHAPES.items():
                c, st, same = self._case(k, lab, fn); self.assertIsNotNone(c, (k, lab, name)); self.assertFalse(c.startswith("CRASH"), (k, lab, name, c))
                self.assertTrue(c.endswith("_HELD") or "HELD" in c or "CORRUPT" in c, (k, lab, name, c)); self.assertNotEqual(st, "COMPLETE_VERIFIED", (k, lab, name)); self.assertTrue(same, (k, lab, name, "nothing written")); n += 1
        self.assertEqual(n, 18)
    def test_2_the_unedited_control_completes_at_every_cut(self):
        for k, lab in CUTS: self.assertEqual(self._case(k, lab, lambda r: None)[:2], (None, "COMPLETE_VERIFIED"), (k, lab))
if __name__ == "__main__": unittest.main()
