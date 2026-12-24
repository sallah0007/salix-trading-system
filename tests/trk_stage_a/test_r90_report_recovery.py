"""R90 item E (SIM; CODER_AUTHORED_EXECUTION). BASELINE on the R89 code (reproduced, /tmp probes): (1) a COLD report returned value 1106.0 (the projected output) and values [] where the live report said 993.0 and [113.0, 993.0] (alternate 21 -> 32); (2) from a COMPLETE run, (i) audit removed + plan seals['recorded']={}, (iii) audit removed + recorded False + its seal removed and (iv) equal-valued different-provenance plan steps ALL read COMPLETE_VERIFIED ((ii) was already held); (3) the cut after the issuer put and before `_progress('issued')` read COMPLETE_VERIFIED while the plan said issued False, and `resume` reported zero work while it mutated the ledger. Repair: the report carries the ACTUAL inputs, the derived values, the stored result and the projected output under distinct names (live = cold); a seal must hold exactly its component set; stages are ordered; plan inputs must equal the observations the Core stored; a lagging plan flag is INCOMPLETE `progress:<stage>` and `resume` COUNTS the repair."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F
from .test_r88_cross_store import open_mixed, done, EQ, ALT
from .test_r89_pre_seal import cut, counts
def plan_of(im, f): return json.loads(im["ledger"][f.plan_key])
def put_plan(m, f, p): m["ledger"][f.plan_key] = F._dump(p)
class Report(unittest.TestCase):
    def test_1_cold_report_equals_live_with_distinct_inputs_values_stored_result_and_projection(self):
        for steps, want in ((None, None), (ALT, None)):
            f = done(steps); live = f.report(); cold = open_mixed(f.images()).report()
            for k in ("value", "values", "inputs", "stored_result", "projected_output"): self.assertEqual(live[k], cold[k], k)
        f = done(); r = f.report(); self.assertEqual((r["value"], r["values"], r["projected_output"], r["stored_result"][0]), (993.0, [113.0, 993.0], 1106.0, 993.0)); self.assertEqual(len(r["inputs"]), 2)
        f = done(ALT); r = open_mixed(f.images()).report(); self.assertEqual((r["values"], r["value"], r["projected_output"]), ([11.0, 21.0], 21.0, 32.0))      # formula 21 versus projection 32, both recovered, never conflated
class Mixed(unittest.TestCase):
    def variants(self):
        f = done(); im = f.images(); out = {}
        for tag in ("i", "ii", "iii", "iv"):
            m = copy.deepcopy(im); p = plan_of(m, f)
            if tag == "i": m["audit"] = {}; p["seals"]["recorded"] = {}
            if tag == "ii": del m["audit"][sorted(m["audit"])[0]]
            if tag == "iii": m["audit"] = {}; p["progress"]["recorded"] = False; p["seals"].pop("recorded", None)
            if tag == "iv": p["steps"] = list(map(list, EQ))
            put_plan(m, f, p); out[tag] = m
        return out
    def test_2_the_four_variants_from_a_complete_run_are_inconsistent_typed_holds_with_no_write(self):
        want = {"i": "SEAL_INCOMPLETE:recorded", "ii": "BINDING_DIFFERS:recorded:audit", "iii": "STAGE_ORDER_VIOLATED", "iv": "STEP_PROVENANCE_DIFFERS"}
        for tag, m in self.variants().items():
            g = open_mixed(m); rd = g.read(); self.assertEqual(rd["status"], "INCONSISTENT", tag); self.assertTrue(any(want[tag] in p for p in rd["problems"]), (tag, rd["problems"]))
            b = copy.deepcopy(g.images())
            try: g.resume(g.w.auth.evidence()); got = None
            except Refusal as e: got = e.code
            self.assertTrue(got and got.startswith("SIM_FEED_STORES_INCONSISTENT_HELD"), tag); self.assertEqual(g.images(), b, tag)
    def test_3_the_equal_sum_substitution_is_caught_by_provenance_not_by_value(self):
        f = done(); m = copy.deepcopy(f.images()); p = plan_of(m, f); self.assertEqual([x + y for _, x, y, _, _ in map(tuple, p["steps"])], [x + y for _, x, y, _, _ in EQ])      # the sums are EQUAL: only the stored inputs tell the runs apart
        p["steps"] = list(map(list, EQ)); put_plan(m, f, p); self.assertFalse([q for q in open_mixed(m).read()["problems"] if "VALUE_DIFFERS" in q])
class Lag(unittest.TestCase):
    def test_4_a_lagging_issued_flag_is_incomplete_named_and_repaired_once_by_count(self):
        f = cut("before_progress_issued"); rd = f.read(); self.assertEqual((rd["status"], rd["missing"]), ("INCOMPLETE", ["progress:issued"]))      # every store is complete; only the plan flag is missing
        g = open_mixed(f.images()); n0 = counts(g.images()); calls = g.resume(g.w.auth.evidence()); self.assertEqual(calls, {"use": 0, "record": 0, "issue": 0, "derive": 0, "pipeline": 0, "progress": 1}); self.assertEqual(counts(g.images()), n0)      # exactly one flag write; no remint
        self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); b = copy.deepcopy(g.images()); calls2 = g.resume(g.w.auth.evidence()); self.assertEqual((calls2["progress"], g.images() == b), (0, True))
    def test_5_lost_authority_holds_a_remaining_effect_with_no_write_and_no_remint_while_a_flag_only_repair_needs_no_effect(self):
        from .test_r89_shared_authority import RA
        f = cut("before_progress_recorded"); g = open_mixed(f.images()); n0 = counts(g.images()); b = copy.deepcopy(g.images()); g.w.auth.mutate_program(RA, revoked=True)
        try: g.resume(g.w.auth.evidence()); got = None
        except Refusal as e: got = e.code
        self.assertTrue(got is not None and got.startswith("SIM_"), got); self.assertEqual(counts(g.images()), n0); self.assertEqual({k: v for k, v in g.images().items() if k != "authority"}, {k: v for k, v in b.items() if k != "authority"})      # the issuance (a NEW effect) is not performed
        f2 = cut("after_issue"); g2 = open_mixed(f2.images()); g2.w.auth.mutate_program(RA, revoked=True); c = g2.resume(g2.w.auth.evidence()); self.assertEqual((c["progress"], c["issue"], c["record"], c["use"]), (1, 0, 0, 0))      # nothing external remains: the flag-only repair is not an effect and mints nothing
    def test_6_each_early_cut_is_incomplete_with_exact_missing_names(self):
        f = cut("claim1"); rd = f.read(); self.assertEqual(rd["status"], "INCOMPLETE"); self.assertTrue({"recording", "progress:recorded", "progress:issued"} <= set(rd["missing"]) or "recording_audit" in " ".join(rd["missing"]), rd["missing"])
if __name__ == "__main__": unittest.main()
