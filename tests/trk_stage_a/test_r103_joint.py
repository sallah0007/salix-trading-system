"""R103 S1 boundary contract: explicit strict JOINT mode (B14-16 B18 D5 D18 TR-08/11, B21/23; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; NO authority appointed; the expectation is a TEST input standing for an independently held one, never a governed source).
FOUND on R102: `E.aug('unrelated', False, b)` and `E.solo(...)` published with an EMPTY `Boundary()` or with `APPROVAL` set to 0; after a clean publish `ins['APPROVAL'].withdraw()` left the composite `current_use()['eligible']` True; the standalone `health_current()` is only Health.
R103: with `joint_strict = True` and a `joint_expected` dict {APPROVAL, AUTHORITY, HEALTH, PREREQUISITE: (identity, scope)} supplied from OUTSIDE the boundary, the attempt requires the EXACT typed set, each value the boolean True, each identity/scope equal to the expectation, and the SAME boundary object through the attempt; any other state is a typed hold before the effect, and CURRENT eligibility needs the same now. The default (`joint_strict` False) keeps the legacy behaviour and is labelled LEGACY_ABSENT, never an approval."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_composition as M, sim_ml_standalone as S, sim_prerequisites as PQ
from . import test_r102_effect as E
P, K, T = E.P, E.K, E.T
EXP = {n: ("ID-" + n, "SCOPE-ML") for n in PQ.JOINT_NAMES}
def aug(prereq, strict=True, expected=EXP, mutate=None):
    st = {"on": False, "kind": "direct"}; M.HS = E.E.factory(M, st)
    try:
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); c.prereq = prereq; c.joint_strict = strict; c.joint_expected = expected
        undo = T.sync_wrap(c.st, lambda key: key.endswith("/commit"), mutate or (lambda: None))
        try: got = T.code(k.run)
        finally: undo()
        return got, c.effects(), k, c
    finally: M.HS = E.E.ORIG["M"]
def solo(prereq, strict=True, expected=EXP, mutate=None):
    st = {"on": False, "kind": "direct"}; S.HS = E.E.factory(S, st)
    try:
        c, g, p, s = P.Standalone().new(); c.prereq = prereq; c.joint_strict = strict; c.joint_expected = expected
        undo = T.sync_wrap(c.st, lambda key: True, mutate or (lambda: None))
        try: got = T.code(c.consume, ancestry=s.get)
        finally: undo()
        return got, c._writes, c
    finally: S.HS = E.E.ORIG["S"]
def full(): return E.VersionedInputs().boundary()
class Strict(unittest.TestCase):
    def test_1_the_complete_exact_typed_set_publishes_exactly_once_and_is_currently_eligible(self):
        b, ins = full(); got, eff, k, c = aug(b); self.assertEqual((got, eff), (None, (1, 1))); cu = k.current_use(); self.assertTrue(cu["eligible"]); self.assertEqual(cu["joint"], "ELIGIBLE")
        b, ins = full(); got, w, c = solo(b); self.assertEqual((got, w, c.joint_current()), (None, 1, "ELIGIBLE")); self.assertEqual(c.current_eligible()[0], True)
    def test_2_absent_empty_missing_extra_wrong_stable_and_non_boolean_inputs_are_held_before_any_effect(self):
        def variants():
            yield "no_boundary", None
            yield "empty", PQ.Boundary()
            b, ins = full(); b._in.pop("HEALTH"); yield "missing", b
            b, ins = full(); PQ.Versioned(b, "EXTRA", "ID-X", "S", True); yield "extra", b
            b, ins = full(); ins["APPROVAL"].set(True, identity="OTHER"); yield "wrong_stable_identity", b
            b, ins = full(); ins["AUTHORITY"].set(True, scope="OTHER"); yield "wrong_stable_scope", b
            b, ins = full(); ins["APPROVAL"].set(0); yield "zero", b
            b, ins = full(); ins["APPROVAL"].set(1); yield "one", b
            b, ins = full(); ins["APPROVAL"].withdraw(); yield "withdrawn", b
        for name, b in variants():
            got, eff, k, c = aug(b); self.assertIsNotNone(got, name); self.assertEqual(eff, (0, 0), name)
            got, w, c = solo(b); self.assertIsNotNone(got, name); self.assertEqual(w, 0, name)
    def test_3_no_independent_expectation_holds_the_joint_claim(self):
        for exp in (None, {}, {n: ("ID-" + n, "SCOPE-ML") for n in PQ.JOINT_NAMES[:3]}, dict(EXP, EXTRA=("a", "b")), dict(EXP, HEALTH=("ID-HEALTH", None)), dict(EXP, HEALTH=["ID-HEALTH", "SCOPE-ML"])):
            b, ins = full(); got, eff, k, c = aug(b, expected=exp); self.assertIn("JOINT", str(got), exp); self.assertEqual(eff, (0, 0))
    def test_4_a_swapped_boundary_and_a_stale_generation_between_the_guard_and_the_insertion_are_held(self):
        b, ins = full(); b2, ins2 = full(); hold = []
        def swap(): hold.append(1); cons.prereq = b2
        st = {"on": False, "kind": "direct"}; S.HS = E.E.factory(S, st)
        try:
            c, g, p, s = P.Standalone().new(); cons = c; c.prereq = b; c.joint_strict = True; c.joint_expected = EXP; undo = T.sync_wrap(c.st, lambda key: True, swap)
            try: got = T.code(c.consume, ancestry=s.get)
            finally: undo()
        finally: S.HS = E.E.ORIG["S"]
        self.assertIn("BOUNDARY_SWAPPED", str(got)); self.assertEqual(c._writes, 0)
        b, ins = full(); got, w, c = solo(b, mutate=lambda: (ins["HEALTH"].withdraw(), ins["HEALTH"].set(True))); self.assertEqual(w, 0, "ABA on a versioned input is a stale generation")
    def test_5_after_a_clean_publish_a_withdrawal_makes_current_use_false_and_history_is_unchanged(self):
        b, ins = full(); got, eff, k, c = aug(b); keys = sorted(c.st._d); ins["APPROVAL"].withdraw(); cu = k.current_use()
        self.assertFalse(cu["eligible"]); self.assertTrue(cu["joint"].startswith("HELD:")); self.assertEqual(sorted(c.st._d), keys, "history unchanged"); self.assertEqual(c.effects(), (1, 1))
        b, ins = full(); got, w, c = solo(b); ins["APPROVAL"].withdraw(); ok, why = c.current_eligible(); self.assertFalse(ok); self.assertEqual(why["health"], "ELIGIBLE", "health alone would have said yes"); self.assertTrue(why["joint"].startswith("HELD:"))
    def test_6_legacy_mode_is_labelled_and_unchanged_and_is_not_a_joint_approval(self):
        b, ins = full(); ins["APPROVAL"].set(0); got, eff, k, c = aug(b, strict=False, expected=None); self.assertEqual(eff, (1, 1), "legacy: unchanged"); cu = k.current_use(); self.assertNotIn("joint", cu); self.assertEqual(c.joint_current(), "LEGACY_ABSENT")
        self.assertEqual(k.entry.report()["joint_mode"], "LEGACY_ABSENT"); b, ins = full(); got, eff, k, c = aug(b); self.assertEqual(k.entry.report()["joint_mode"], "STRICT")
    def test_7_removal_control_without_the_joint_check_the_R102_empty_boundary_publishes_again(self):
        keep = PQ.joint_check; PQ.joint_check = lambda *a, **k: None
        try: got, eff, k, c = aug(PQ.Boundary(), expected=EXP)
        except Refusal as e: got, eff = e.code, None
        finally: PQ.joint_check = keep
        self.assertEqual((got, eff), (None, (1, 1)), "with the check removed the empty boundary publishes again: test_2 fails without the check")
if __name__ == "__main__": unittest.main()
