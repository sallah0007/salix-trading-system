"""R106 S2 P2/P4 (B01-04 D13 D14 B11-16 B18-19 TR-08/11/15; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the decoded economics of each admitted observation are verified before any dependent effect.
FOUND on R105 `c9bd5764` (Manager broker73/source73): plan P1(110,3,8,20) + P2(990,3,10,21) = 113 + 993 = 1106. Substituting `sim_assembly.payload(111.,3.)` on P2 stored 114 and delivered 227 on both feeds (the receipt read VERIFIED before the final check read INCONSISTENT; the substituted value persisted on cold reopen). Reassigning `f.steps` P1 to (111,3), (111,2) or (3,110) issued 1107 / 1106 before detection. An opaque raw tag is not proof of the decoded value.
R106: (1) `_verify_admitted` decodes what the Core role STORED and compares it with the plan step before derive/evaluate/commit; (2) `bind_source_contract(steps)` (opt-in, SIM; NOT an appointed source) pins the independent raw inputs: a plan that differs is refused before the plan write; a changed plan is a NEW explicit contract (P1(110.25,3), P2(990,4) -> 1107.25 preserved).
Named limits: no real provider, rights or clock appointed; the contract is a test-supplied fixture."""
import types, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_assembly as A
STEPS = (("P1", 110.0, 3.0, 8, 20), ("P2", 990.0, 3.0, 10, 21))
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def substituting(bar_to_hit, x, y):
    real = A.payload
    def p(xx, yy=3.0, tag=""): return real(x, y, tag) if xx == bar_to_hit else real(xx, yy, tag)
    return real, p
class Economics(unittest.TestCase):
    def test_1_clean_plan_delivers_1106_unchanged(self):
        f = F.Feed.new_connected(STEPS); f.bind_source_contract(STEPS); f.run(); self.assertEqual(f.values, [113.0, 993.0])
    def test_2_manager_repro_a_substituted_p2_payload_is_refused_before_any_dependent_effect(self):
        f = F.Feed.new_connected(STEPS); real = A.payload
        A.payload = lambda x, y=3.0, tag="": real(111.0, 3.0, tag) if x == 990.0 else real(x, y, tag)
        try: c = code(f.run)
        finally: A.payload = real
        self.assertEqual(c, "SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_PLAN_HELD", "R105 stored 114 and delivered 227 on both feeds"); self.assertEqual(len(f.values), 1, "only P1 was derived; P2 produced no value, row, final or receipt")
    def test_3_reassigned_steps_are_refused_against_the_bound_contract_before_any_plan_write(self):
        for new in ((("P1", 111.0, 3.0, 8, 20), STEPS[1]), (("P1", 111.0, 2.0, 8, 20), STEPS[1]), (("P1", 3.0, 110.0, 8, 20), STEPS[1])):
            f = F.Feed.new_connected(STEPS); f.bind_source_contract(STEPS); f.steps = F.check_steps(new)
            self.assertEqual(code(f.run), "SIM_FEED_PLAN_DIFFERS_FROM_SOURCE_CONTRACT_HELD", new[0]); self.assertEqual((f.values, f.plan()), ([], None), "no plan written, no effect")
    def test_4_a_valid_changed_plan_under_its_own_contract_still_delivers_1107_25(self):
        new = (("P1", 110.25, 3.0, 8, 20), ("P2", 990.0, 4.0, 10, 21)); f = F.Feed.new_connected(new); f.bind_source_contract(new); f.run(); self.assertEqual(f.values, [113.25, 994.0])
    def test_5_the_contract_cannot_be_silently_rebound_and_a_malformed_one_is_refused(self):
        f = F.Feed.new_connected(STEPS); f.bind_source_contract(STEPS); self.assertEqual(code(f.bind_source_contract, (("P1", 1.0, 1.0, 8, 20), STEPS[1])), "SIM_FEED_SOURCE_CONTRACT_REBOUND_HELD")
        self.assertTrue(code(f.bind_source_contract, "garbage").startswith("SIM_FEED_STEPS"))
    def test_6_without_a_bound_contract_the_plan_is_still_its_own_oracle_named_limit(self):
        f = F.Feed.new_connected((("P1", 111.0, 3.0, 8, 20), STEPS[1])); f.run(); self.assertEqual(f.values[0], 114.0)
if __name__ == "__main__": unittest.main()
