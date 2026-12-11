"""R57 (Manager finding at 1d188445): the independent verifier must validate BOTH recorded probe outcomes against the producer's existing protocol and must never treat an internal / unclassified reference diagnostic as a comparable category.
Before: an integrity-consistent synthetic record whose two probe results were labelled MIXED_FAILURE_CLASSES (an internal fail-closed diagnostic of the reference evaluator, never a producer category) returned PASS with zero reasons. SYNTHETIC records over in-memory
storage; no production input, no live-activity claim. The producer's taxonomy is exactly NON_FINITE / DOMAIN_FAILURE; no new normative error or mixed-row policy is created here."""
import unittest
from unittest import mock
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.identifiers import Scope, FeatureKey
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker.materialization.stateful_materializer import StatefulMaterializer
from stage_a.tracker.verification import stateful_verifier as V, independent_traversal as it
from stage_a.tracker.verification.independent_encoding import enc_bytes
from stage_a.tracker.verification.independent_hashing import materialization_digest
from stage_a.tracker.verification.verification_result import PASS, FAIL
from stage_a.tracker import reverification as RV
from .test_verifier_independence import good_world, run, real, failing_checks
from .test_r57_evaluator_window_failure_parity import program, mk, A
from .test_r24_composed import core, SIMS, declared

MIXED = lambda: program("rolling_sum", hot=(1, 2), bad=(10,), demand="all")        # NON_FINITE rows AND DOMAIN_FAILURE rows both selected: the reference raises MIXED_FAILURE_CLASSES
NONFIN = lambda: program("rolling_sum", hot=(5, 6), demand=6)                       # producer and reference agree on NON_FINITE
NEW = {"probe_result_wellformed_probe_batch", "probe_result_wellformed_probe_incremental", "reference_outcome_admissible"}      # the text-equal equivalence checks pass on purpose: ONLY the new receipt checks carry the refusal


def consistent(rec, **over):
    """An INTEGRITY-CONSISTENT synthetic record: edited fields with the record hash re-derived (so no integrity check can be what refuses it)."""
    r = dict(rec, **over); r["materialization_hash"] = materialization_digest(r, enc_bytes); return r


class UnsupportedCategoryIsNeverPass(unittest.TestCase):
    def verdict(self, mkr, **over):
        store, M, rec, declared_ = good_world(mkr()); r = consistent(rec, **over); res = run(real, store, r, declared_)
        self.assertNotIn("materialization_hash_recomputed", failing_checks(res)); return res

    def test_the_reported_false_pass_both_sides_labelled_mixed_is_refused_by_the_receipt_checks(self):
        res = self.verdict(MIXED, probe_batch={"error": "MIXED_FAILURE_CLASSES"}, probe_incremental={"error": "MIXED_FAILURE_CLASSES"})
        self.assertEqual(res.status, FAIL); self.assertEqual(failing_checks(res), NEW)                                       # before: PASS with zero reasons
        self.assertTrue(any(x.startswith("reference_outcome_admissible") for x in res.reasons))

    def test_a_normal_mixed_program_still_fails_with_the_producers_admissible_receipt(self):
        store, M, rec, d = good_world(MIXED()); self.assertIn(rec["probe_batch"], ({"error": "NON_FINITE"}, {"error": "DOMAIN_FAILURE"}))
        self.assertEqual(run(real, store, rec, d).status, FAIL)

    def test_one_invalid_side_unknown_category_and_malformed_shapes_are_each_refused(self):
        good = {"error": "NON_FINITE"}
        for label, over in (("one side mixed", dict(probe_batch=good, probe_incremental={"error": "MIXED_FAILURE_CLASSES"})), ("other side mixed", dict(probe_batch={"error": "MIXED_FAILURE_CLASSES"}, probe_incremental=good)),
                            ("unknown category", dict(probe_batch={"error": "OVERFLOW"}, probe_incremental={"error": "OVERFLOW"})), ("raw producer code", dict(probe_batch={"error": "NON_FINITE_RESULT"}, probe_incremental={"error": "NON_FINITE_RESULT"})),
                            ("extra key", dict(probe_batch={"error": "NON_FINITE", "x": 1}, probe_incremental=good)), ("non-str category", dict(probe_batch={"error": 7}, probe_incremental=good)),
                            ("tuple not list", dict(probe_batch=("0" * 16,), probe_incremental=good)), ("bad element", dict(probe_batch=[7], probe_incremental=good)), ("short hex", dict(probe_batch=["abc"], probe_incremental=good)),
                            ("empty dict", dict(probe_batch={}, probe_incremental=good)), ("None", dict(probe_batch=None, probe_incremental=good))):
            with self.subTest(label):
                self.assertEqual(self.verdict(NONFIN, **over).status, FAIL)

    def test_a_matching_internal_reference_error_text_is_not_a_comparable_category(self):
        with mock.patch.object(V, "reference_evaluate", side_effect=it.RefEvalError("UNKNOWN_OPCODE")):
            res = self.verdict(NONFIN, probe_batch={"error": "UNKNOWN_OPCODE"}, probe_incremental={"error": "UNKNOWN_OPCODE"})
        self.assertEqual(res.status, FAIL); self.assertIn("reference_outcome_admissible", failing_checks(res))                # the text MATCHES on both sides and the record is integrity-consistent: still refused

    def test_legitimate_agreement_is_unchanged(self):
        for mkr, want in ((NONFIN, "NON_FINITE"), (lambda: program("rolling_sum", hot=(), bad=(6,), demand=6), "DOMAIN_FAILURE")):
            store, M, rec, d = good_world(mkr()); self.assertEqual((rec["probe_batch"], rec["probe_incremental"]), ({"error": want},) * 2); res = run(real, store, rec, d); self.assertEqual(res.status, PASS, failing_checks(res))
        store, M, rec, d = good_world(mk([A, {"id": "r", "op": "rolling_mean", "args": ["a"], "n": 3}])); self.assertIsInstance(rec["probe_batch"], list); res = run(real, store, rec, d); self.assertEqual(res.status, PASS, failing_checks(res))

    def test_the_retained_pinned_record_path_refuses_it_as_found_and_records_not_healthy_evidence(self):
        m = Manifest.from_dict(MIXED()); store = SIMS(); fk = FeatureKey(Scope(m.instrument, m.timeframe), m.feature_id, m.feature_version)
        rec = StatefulMaterializer(store).materialize(m, V.probe_for(__import__("stage_a.composer.expression.artifacts", fromlist=["x"]).build_artifact(m).manifest_bytes))
        bad = consistent(rec, probe_batch={"error": "MIXED_FAILURE_CLASSES"}, probe_incremental={"error": "MIXED_FAILURE_CLASSES"})
        self.assertTrue(store.put_if_absent(RV.pinned_key(fk), canonical_bytes(bad)))                                          # a retained (pinned) record carrying the unsupported category
        c = core(); res, state = RV.reverify_pinned(c, manifest=m, declared=declared(m), store=store, now=10, max_age=5)
        self.assertEqual((state, res.status), ("PINNED_EXISTING", FAIL)); self.assertNotEqual(c.recording_health(fk.key(), m.feature_version, 11).state, "HEALTHY")


class TheNewChecksCarryTheRefusal(unittest.TestCase):
    """Neuter each new check in a loaded copy of the verifier: the false PASS must come back, proving the refusal comes from THESE checks and the test can fail."""
    def test_neutering_the_receipt_checks_restores_the_false_pass(self):
        from .test_verifier_independence import load_mutant
        store, M, rec, d = good_world(MIXED()); r = consistent(rec, probe_batch={"error": "MIXED_FAILURE_CLASSES"}, probe_incremental={"error": "MIXED_FAILURE_CLASSES"})
        old_wf = 'wf = chk("probe_result_wellformed_" + name, _probe_result_wellformed(got), "" if _probe_result_wellformed(got) else "not an admissible producer receipt")'
        old_ref = 'chk("reference_outcome_admissible", ref_ok, "" if ref_ok else "reference diagnostic %r is not an admissible probe category" % (ref["error"],))'
        m1 = load_mutant(old_wf, 'wf = chk("probe_result_wellformed_" + name, True)')
        self.assertEqual(run(m1, store, r, d).status, FAIL)                                                                   # the reference check alone still refuses
        m2 = load_mutant(old_ref, 'chk("reference_outcome_admissible", True)')
        self.assertEqual(run(m2, store, r, d).status, FAIL)                                                                   # the shape check alone still refuses (two independent guards)
        src = V.__file__; text = open(src).read(); both = text.replace(old_wf, 'wf = chk("probe_result_wellformed_" + name, True)').replace(old_ref, 'chk("reference_outcome_admissible", True)')
        import types; mod = types.ModuleType("stage_a.tracker.verification._m3"); mod.__package__ = "stage_a.tracker.verification"; mod.__file__ = src; exec(compile(both, src, "exec"), mod.__dict__)
        self.assertEqual(run(mod, store, r, d).status, PASS)                                                                  # both guards neutered: the original false PASS returns
