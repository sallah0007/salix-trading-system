"""R57 step 2C (#408, Manager disposition 22:09): the implemented Tracker scheduler seam compared with the frozen Parent section 4 / Annex D cross-family scheduling semantics, CANDIDATE REVIEW TESTS (simulation scope; no authority granted).
TESTED here (source-backed, no value invented): strict class order P0>P1>P2, deterministic output independent of input insertion order (canonical namespace order), a P2 replay storm of N profiles never delays P0/P1, unknown class and
over-budget refuse BEFORE any partial plan, empty classes are skipped. NOT IMPLEMENTED, deliberately, and recorded as a cross-component dependency instead of a production default: MIN_PER_FAMILY_REPLAY_SERVICE_SHARE (a floor), the
bounded anti-starvation grant ('explicitly granted by the same policy'), and the policy-instance VALUES/UNITS of MAX_AGGREGATE_* / MAX_PER_FAMILY_BURST (the injected ResourceAccounting is unit-agnostic by design). The pinned test below
fails the day a floor is added without a source-supplied value, so the omission cannot silently become a default."""
import itertools, unittest
from stage_a.errors import Refusal
from stage_a.coordination.scheduler import ReplayScheduler as RS
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
P0, P1, P2 = RS.PRIORITY_ORDER
class Semantics(unittest.TestCase):
    def flat(self, plan): return [x for b in plan for x in b]
    def test_strict_class_order_and_class_blocks_are_contiguous(self):
        pend = {"n2": (P2, ["r1", "r2"]), "n0": (P0, ["h1"]), "n1": (P1, ["c1"])}
        order = [ns for ns, _ in self.flat(RS(10, 3).plan_prioritized(pend))]; self.assertEqual(order, ["n0", "n1", "n2", "n2"])
    def test_output_is_independent_of_input_insertion_order_for_every_permutation(self):
        items = {"a": (P2, ["1", "2"]), "b": (P0, ["3"]), "c": (P2, ["4"]), "d": (P1, ["5", "6"])}
        ref = RS(20, 2).plan_prioritized(items)
        for perm in itertools.permutations(items): self.assertEqual(RS(20, 2).plan_prioritized({k: items[k] for k in perm}), ref, perm)
    def test_a_replay_storm_of_many_profiles_never_delays_live_work_and_is_still_fully_planned_not_dropped(self):
        storm = {"p%02d" % i: (P2, ["r%d" % j for j in range(3)]) for i in range(12)}; pend = dict(storm, head=(P0, ["h"]), crit=(P1, ["c"]))
        f = self.flat(RS(100, 5).plan_prioritized(pend)); self.assertEqual([x[0] for x in f[:2]], ["head", "crit"]); self.assertEqual(len(f), 2 + 36)
        self.assertEqual(sorted(x for x in f if x[0].startswith("p")), sorted((n, r) for n, (_, rs) in storm.items() for r in rs))
    def test_round_robin_within_a_class_gives_every_family_service_before_any_family_gets_a_second_item(self):
        f = self.flat(RS(100, 100).plan_prioritized({"a": (P2, ["1", "2", "3"]), "b": (P2, ["4"]), "c": (P2, ["5", "6"])})); self.assertEqual([x[0] for x in f[:3]], ["a", "b", "c"])
    def test_unknown_class_and_over_budget_refuse_with_no_partial_plan_and_empty_classes_are_skipped(self):
        self.assertEqual(code(RS(10, 2).plan_prioritized, {"a": ("P9", ["1"])}), "UNKNOWN_PRIORITY_CLASS"); self.assertEqual(code(RS(2, 2).plan_prioritized, {"a": (P0, ["1", "2", "3"])}), "REPLAY_BUDGET_EXCEEDED")
        self.assertEqual(RS(5, 2).plan_prioritized({}), [])
    def test_pinned_the_replay_share_floor_and_anti_starvation_grant_are_NOT_implemented_without_a_source_supplied_value(self):
        # With a continuous stream of P0 work in EVERY plan call, P2 gets zero service in that call's leading batches; any floor/grant must come from the policy instance (cross-component value), not a default here.
        self.assertEqual(self.flat(RS(100, 1).plan_prioritized({"live": (P0, ["h%d" % i for i in range(5)]), "old": (P2, ["r"])}))[-1], ("old", "r"))
        self.assertFalse([n for n in dir(RS) if "share" in n.lower() or "starv" in n.lower() or "floor" in n.lower()])
if __name__ == "__main__": unittest.main()
