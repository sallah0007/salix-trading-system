"""R107 item 12 (P6; F08/09 B21 B23 D10-D16 TR-07/13/14/15; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R106 (Manager): with strict source, registry and a full first-route expectation, `ML.build_row` mutated ONLY when called directly from `MLConsumerPath.consume` (wrong row_id, generation_binding_ref, or bindings=()) completed 6/6 (standalone and augmented) with IDENTICAL stored bytes, because `_row_digest` read `self.entry`. R107: `sim_row_check.require` compares the ACTUAL returned row (every field, type-sensitive, bindings included) with an independent expectation BEFORE any adoption or write. LIMITS (named): the expectation is built from the world's supplied inputs, not a governed source; FW has no ML-style row, so its REVERSE check is the R106 receiver expectation (`expected_delivery`, tests in test_r106_receiver, now with exact codes)."""
import dataclasses, sys, unittest
from stage_a.errors import Refusal
from stage_a.ml import consumer_path as CP
from stage_a.candidate_s3a import sim_ml_standalone as S, sim_row_check as RC
from stage_a.gateway.contracts import Ref
from .test_r93_standalone import anc, code, keys
from .test_r90_ml_composition import world, RB, PAIR, code as acode
MUTS = (("row_id", lambda r: dataclasses.replace(r, row_id="WRONG-ROW")), ("generation_binding_ref", lambda r: dataclasses.replace(r, generation_binding_ref=Ref("R", b"other", b"v", None))), ("bindings", lambda r: dataclasses.replace(r, bindings=())))
class patched:
    def __init__(self, fn): self.fn = fn
    def __enter__(self):
        self.real = CP.MLR.build_row; fn = self.fn; real = self.real
        def build_row(*a, **k):
            row = real(*a, **k); f = sys._getframe(1)
            return fn(row) if f.f_code.co_name == "consume" and f.f_code.co_filename.endswith("consumer_path.py") else row      # ONLY the direct call from MLConsumerPath.consume
        CP.MLR.build_row = build_row
    def __exit__(self, *a): CP.MLR.build_row = self.real
class FinalRow(unittest.TestCase):
    def test_1_a_clean_run_is_unchanged_for_standalone_and_augmented(self):
        s = S.SimMlStandalone.new(); self.assertEqual(s.consume(ancestry=anc())["writes"], 1)
        f, c = world(); self.assertEqual(c.consume(readback=RB(), accepted_upstream=lambda: PAIR).blockers, ()); self.assertEqual(c.effects(), (1, 1))
    def test_2_each_post_route_row_mutation_is_held_before_any_write_standalone(self):
        for name, m in MUTS:
            s = S.SimMlStandalone.new()
            with patched(m): c = code(s.consume, ancestry=anc())
            self.assertEqual(c, "SIM_MLSA_FINAL_ROW_DIFFERS_FROM_EXPECTED_HELD:" + name, name); self.assertEqual((keys(s), s._writes), ([], 0), name)
    def test_3_each_post_route_row_mutation_is_held_before_any_write_augmented(self):
        for name, m in MUTS:
            f, c = world()
            with patched(m): got = acode(c.consume, readback=RB(), accepted_upstream=lambda: PAIR)
            self.assertEqual(got, "SIM_ML_FINAL_ROW_DIFFERS_FROM_EXPECTED_HELD:" + name, name); self.assertEqual(c.effects(), (0, 0), name)
    def test_4_the_patch_is_restored_and_a_later_clean_run_completes(self):
        self.assertEqual(CP.MLR.build_row.__module__, "stage_a.ml.receiver")
        s = S.SimMlStandalone.new(); self.assertEqual(s.consume(ancestry=anc())["writes"], 1)
    def test_5_the_checker_is_type_sensitive_and_requires_a_complete_expectation(self):
        row = S.SimMlStandalone.new()._consume("row-a").row; exp = dict(row_id=row.row_id, generation_binding_ref=row.generation_binding_ref, row_eligibility_reason=row.row_eligibility_reason, row_exclusion_reason=None, bindings=row.bindings, absence_applied=())
        self.assertEqual(RC.problems(row, exp), []); self.assertEqual(RC.problems(row, dict(exp, bindings=list(row.bindings))), ["bindings"]); self.assertEqual(RC.problems(row, {k: v for k, v in exp.items() if k != "row_id"}), ["expectation_incomplete"]); self.assertEqual(RC.problems(None, exp), ["row_shape"])
        self.assertEqual(RC.problems(row, dict(exp, absence_applied=(None,))), ["absence_applied"]); self.assertEqual(RC.problems(row, dict(exp, row_eligibility_reason=("ENUM", "REASON", "X"))), ["row_eligibility_reason"])
if __name__ == "__main__": unittest.main()
