"""R92 G (SIM; CODER_AUTHORED_EXECUTION; supplied synthetic controls; UNQUALIFIED; the governed certificate and the frozen corpus24 are NOT changed; no vector is promoted; D4 and Parent assurance stay reserved). (1) The arithmetic corpus is the frozen 24 + the SEPARATE eight supplied controls (R91). WHY SEVEN MUTATION FAMILIES FOR EIGHT CONTROLS: the family `unchecked_nonfinite_divmul` kills TWO controls (`c8_div_by_inf` and `c8_nan_times_one`: one defect, a missing non-finite guard on divide/multiply, two witnesses); every other family kills exactly one; no control is without a killer, no family without a control. (2) The cases x placement (A / B / both) result table is computed and pinned. (3) Retry after a REJECTED incremental push. (4) END-TO-END independent literals 113 / 993 / FW 1106, the alternate 11 / 21 / 32, and the same output from DISTINCT provenance. Fingerprint limits are as stated in R91: agreement on 32 cases is not correctness outside them."""
import copy, struct, unittest
from stage_a.errors import Refusal
from stage_a.tracker import typed_program_runtime as TR
from stage_a.tracker.typed_program_runtime import PASS, FAIL
from stage_a.tracker.materialization.stateful_materializer import IncrementalEvaluator
from stage_a.candidate_s3a.sim_incremental import RetrySafeIncremental
from stage_a.candidate_s3a import sim_feed as F
from . import test_r91_arithmetic as A91, test_r86_calc_controls as C
BITS = lambda x: struct.pack(">d", x).hex()
def failing_ids(why): return sorted({w.split(":")[-1] for w in why})
class Table(unittest.TestCase):
    def table(self):
        t = {}
        for name in A91.KILL:
            for target, a, b in A91.placements(name):
                st, why = TR.golden_vector_gate(A91.full(), a, b); t[(name, target)] = (st, failing_ids(why)); self.assertEqual(TR.golden_vector_gate(C.corpus24(), a, b)[0], PASS, (name, target))      # every mutant passes the frozen 24
        return t
    def test_1_the_case_by_placement_table_is_pinned_exactly(self):
        t = self.table(); frozen = {v["id"] for v in C.corpus24()}
        for (name, target), (st, ids) in t.items():
            self.assertEqual(st, FAIL, (name, target)); self.assertEqual(sorted(i for i in ids if i in frozen), [], (name, target, "the frozen 24 never fails")); self.assertEqual([i for i in ids if i.startswith("c8_")], sorted(A91.KILL[name]), (name, target))
        self.assertEqual(len(t), 21)      # 7 families x {A, B, both}
    def test_2_seven_families_cover_eight_controls_and_one_family_kills_two(self):
        t = self.table(); killed = {}
        for (name, target), (st, ids) in t.items():
            for i in ids:
                if i.startswith("c8_"): killed.setdefault(i, set()).add(name)
        self.assertEqual(sorted(killed), sorted(c["id"] for c in A91.CONTROLS8)); self.assertTrue(all(len(v) == 1 for v in killed.values()), killed)      # each control has exactly ONE killing family (no overlap, no orphan)
        per_family = {}
        for i, v in killed.items(): per_family.setdefault(next(iter(v)), []).append(i)
        self.assertEqual(sorted(len(v) for v in per_family.values()), [1, 1, 1, 1, 1, 1, 2]); self.assertEqual(sorted(per_family["unchecked_nonfinite_divmul"]), ["c8_div_by_inf", "c8_nan_times_one"])
    def test_3_removing_a_family_leaves_its_control_unkilled_so_each_control_is_load_bearing(self):
        t = self.table()
        for name in A91.KILL:
            others = {i for (n, _), (st, ids) in t.items() if n != name for i in ids}
            for case in A91.KILL[name]: self.assertNotIn(case, others, (name, case))
class Retry(unittest.TestCase):
    def test_4_retry_after_a_rejected_incremental_push_equals_a_clean_run_over_the_accepted_rows(self):
        M = A91.Inc().man(); w = RetrySafeIncremental(M); inc = A91.Inc(); rows = ({"num": 9.0, "den": 3.0}, {"num": 1.0, "den": 0.0}, {"num": 1.0, "den": 0.0}, {"num": 8.0, "den": 2.0}, {"num": 2.0, "den": 0.0}, {"num": 6.0, "den": 3.0})
        got = [inc.code(w, r) for r in rows]; self.assertEqual(got, [3.0, "DOMAIN_DIV_ZERO", "DOMAIN_DIV_ZERO", 4.0, "DOMAIN_DIV_ZERO", 2.0])      # a rejected push never poisons the wrapper, repeated or interleaved
        ref = IncrementalEvaluator(M); self.assertEqual([ref.push(r) for r in (rows[0], rows[3], rows[5])], [3.0, 4.0, 2.0])
        raw = IncrementalEvaluator(M); self.assertEqual([inc.code(raw, r) for r in rows[:2] + rows[3:4]], [3.0, "DOMAIN_DIV_ZERO", "DOMAIN_DIV_ZERO"])      # the raw instance stays poisoned (the characterised R91 defect the wrapper repairs)
class Literals(unittest.TestCase):
    def run_feed(self, steps):
        f = F.Feed.new(steps, {"fw_ml": "ML_FW_AUGMENTED"}); f.run(); return f
    def test_5_end_to_end_independent_literals(self):
        d = self.run_feed(F.STEPS); r = d.report(); x = [110.0 + 3.0, 990.0 + 3.0]      # derived HERE from the step inputs, not from the code under test
        self.assertEqual(r["values"], [113.0, 993.0]); self.assertEqual(r["values"], x); self.assertEqual(r["fw"]["bits"], BITS(sum(x))); self.assertEqual(sum(x), 1106.0)
        a = self.run_feed((("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21))); ra = a.report(); y = [10.0 + 1.0, 20.0 + 1.0]; self.assertEqual((ra["values"], ra["fw"]["bits"]), ([11.0, 21.0], BITS(32.0))); self.assertEqual(sum(y), 32.0)
    def test_6_the_same_output_from_distinct_provenance_is_distinguishable(self):
        a = self.run_feed((("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21))); b = self.run_feed((("P1", 10.0, 1.0, 7, 20), ("P2", 20.0, 1.0, 9, 21)))      # same inputs and outputs, DIFFERENT availability (provenance)
        ra, rb = a.report(), b.report(); self.assertEqual((ra["values"], ra["fw"]["bits"]), (rb["values"], rb["fw"]["bits"]))
        self.assertNotEqual(a.images(), b.images()); self.assertNotEqual({r: a.images()[r] for r in ("rows",)}, {r: b.images()[r] for r in ("rows",)})      # the outputs agree; the durable lineage does not
if __name__ == "__main__": unittest.main()
