"""R56 s31: E06-L1 (Build Plan 'ADMIN / CI / DEPLOY IDENTITY SEPARATION', read in the current Build Plan 1CVUUPJ4… and the pre-V210 copy; identical text) — the permanent capability sets and break-glass grants must be exact values so a forged str/dict cannot make a prohibited combination invisible. Synthetic only; nothing appoints anyone."""
import unittest
from stage_a.errors import Refusal
from stage_a.ops.workers import check_identity_capabilities as chk

def code(*a, **k):
    try: chk(*a, **k)
    except Refusal as e: return e.code
    return None

class Cap(str):
    """hash/eq of the real name when probed as a set member, but a different object type"""
    pass
class HideMaterialize(str):
    def __hash__(self): return 0
class AlwaysEq(str):
    def __eq__(self, o): return True
    __hash__ = str.__hash__
class IdentHidden(str):
    def __hash__(self): return 12345

class PermanentSets(unittest.TestCase):
    def test_plain_inputs_unchanged(self):
        self.assertIsNone(chk({"ci": {"verify"}, "admin": {"health_write"}}))
        self.assertEqual(code({"ci": {"materialize", "verify"}}), "PERMANENT_PROHIBITED_CAPABILITY_COMBINATION")
        self.assertEqual(code({"ci": ("materialize", "accept")}), "PERMANENT_PROHIBITED_CAPABILITY_COMBINATION")
        self.assertEqual(code({"ci": frozenset({"nope"})}), "CAPABILITY_UNKNOWN")
    def test_non_exact_containers_and_elements_are_refused_not_interpreted(self):
        class D(dict): pass
        class S(set): pass
        for perm in (D(ci={"verify"}), {"ci": S({"verify"})}, {"ci": "verify"}, {"ci": {Cap("verify")}}, {Cap("ci"): {"verify"}}, {"ci": None}, [("ci", {"verify"})]):
            self.assertEqual(code(perm), "CAPABILITY_INPUT_INVALID", repr(perm))
    def test_forged_ident_cannot_hide_a_permanent_set_from_the_break_glass_combination_check(self):
        perm = {"admin": {"materialize"}}
        self.assertEqual(code(perm, [("admin", "verify", 200, "A", "L")], 100), "BREAK_GLASS_FORMS_PROHIBITED_COMBINATION")
        self.assertEqual(code(perm, [(IdentHidden("admin"), "verify", 200, "A", "L")], 100), "BREAK_GLASS_MALFORMED")
    def test_forged_break_glass_capability_and_containers_are_malformed(self):
        for g in (("a", AlwaysEq("verify"), 200, "A", "L"), ("a", Cap("verify"), 200, "A", "L")):
            self.assertEqual(code({}, [g], 100), "BREAK_GLASS_MALFORMED", repr(g))
        self.assertEqual(code({}, "not-a-list", 100), "CAPABILITY_INPUT_INVALID"); self.assertEqual(code({}, [], True), "CAPABILITY_INPUT_INVALID")
        class T(tuple): pass
        self.assertEqual(code({}, [T(("a", "verify", 200, "A", "L"))], 100), "BREAK_GLASS_MALFORMED")
