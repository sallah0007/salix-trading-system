"""R118 item 2 (last bullet; SIM; CODER_AUTHORED_EXECUTION). FOUND on 76d12096: guard ownership used a `WeakSet`; a forwarding duty callable defined with `__hash__ = None` raised TypeError at `orig not in _OWN` (strict_return.py:70) while its hashable twin ran. WHY MISSED: every R117 callback was a plain function. FIX: ownership by IDENTITY (id -> weakref), no hashing of the caller's object. Callback isolation, per-pipeline serialisation and the 30 mutation controls are retained (test_r117_purpose)."""
import copy, unittest
from stage_a.tracker.strict_return import StrictReturn
from . import test_r117_purpose as P

class Fwd:
    __hash__ = None      # an UNHASHABLE forwarding callable
    def __init__(self, orig, f): self.o, self.f = orig, f
    def __call__(self, pkg, adm):
        if self.f in pkg.request_record: pkg.request_record[self.f] = "OTHER" if type(pkg.request_record[self.f]) is str else 987654
        return self.o(pkg, adm)
class FwdHashable(Fwd):
    __hash__ = object.__hash__

class Ident(unittest.TestCase):
    def test_1_unhashable_and_hashable_forwarders_are_both_held_without_a_crash_and_without_a_late_claim(self):
        self.assertIsNone(Fwd.__hash__); self.assertIsNotNone(FwdHashable.__hash__)
        for side in P.SIDES:
            for f in P.FIELDS[:6]:
                for cls in (Fwd, FwdHashable):
                    rig, oid, r, p = P.world(side); before = copy.deepcopy(p.request_record); orig = rig.pipe._duty_source; rig.pipe._duty_source = cls(orig, f)
                    out, code = P.cr(StrictReturn(rig.pipe, rig.claims).run, p)
                    self.assertFalse(str(code).startswith("CRASH:"), (side, f, cls.__name__, code)); self.assertEqual(p.request_record, before, (side, f, cls.__name__))
                    c = rig.claims.claim("CLAIM:" + p.request_id)
                    if out is None: self.assertIsNone(c, (side, f, cls.__name__, "a refusal consumed nothing"))
                    else: self.assertEqual((out.accepted_ok, c["state"]), (True, "CONSUMED"), (side, f, cls.__name__))
    def test_2_a_callable_that_is_not_ours_is_never_trusted_by_attribute_or_by_equal_id_reuse(self):
        from stage_a.tracker import strict_return as S
        class C:
            __hash__ = None
            def __call__(self, *a): return None
        c = C(); c._strict_return_guard = True; self.assertFalse(S._own(c)); i = id(c); S._add_own(c); self.assertTrue(S._own(c)); del c; import gc; gc.collect(); self.assertNotIn(i, S._OWN, "the registry entry dies with the object")
if __name__ == "__main__": unittest.main()
