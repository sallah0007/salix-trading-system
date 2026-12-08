"""A07 Step 2 (rows 20/21/98; Manager comment 7505844400): the held-back cases of ML Core V1.16 p548-553 (pre-snapshot crash + lifecycle replica/view lag + changed authority + redelivery), p1606 (index lag after revocation: present trust) and p1650 (pre-snapshot crash with an incomplete historical slice while the resolver is otherwise caught up) kept DISTINCT, composed over the REAL journal-backed decision (tracker.lifecycle_eligibility, R42) and the REAL registry reconstruction (ml.generation_lifecycle, R29). The two components are composed by `ml/historical_reconstruction.py` (mapping only); there is still no redelivery service or operational caller in the repository, and the owning carrier and closure producer remain named gaps. Synthetic fixtures; no qualification run; no award; clears no gate."""
import unittest
from stage_a.ml import generation_lifecycle as GL
from stage_a.tracker import lifecycle_eligibility as LE, historical_eligibility as H
from .test_r42_lifecycle_eligibility import ledger, rec, CR, RV, time_of
from .test_r29_generation_lifecycle import man, ev

from stage_a.ml import historical_reconstruction as HR
tokens = HR.proof_tokens      # the production mapping (was test-local glue in checkpoint 2)

def registry():
    r = GL.GenerationRegistry()
    for i, t in (("G1", 12), ("G2", 22)): r.register_manifest(man(i)); r.append_lifecycle(i, "COMPLETE_CERTIFIED", t, "cert", "AUTH")
    return r

class CrashLagRedelivery(unittest.TestCase):
    def test_p548_553_pre_snapshot_crash_with_lag_changed_authority_and_redelivery_is_missed_never_reconstructed_under_a_stale_answer(self):
        f = ledger(); r = registry(); event = ev(ts=15)
        d = rec(f); self.assertEqual((d.status, d.generation_id), (H.READY, "G1")); x = HR.reconstruct_redelivered(r, event, d)      # control: fresh and closed
        self.assertEqual((x.outcome, x.manifest_id), (GL.RECONSTRUCTED_CANDIDATE, "G1")); self.assertIsNone(r.published(event))             # a candidate only; nothing published, no snapshot persisted (the crash)
        f.at(50, "G1", "t7", "SUPER", "REVOKED"); r.append_lifecycle("G1", "REVOKED", 50, "late", "AUTH")      # authority changes AFTER the crash; the derived view/index lags
        for redelivery in (1, 2):      # the historical event is redelivered, twice
            d = rec(f); self.assertEqual((d.status, d.generation_id), (H.MISSED, "")); self.assertIn("CURRENT_READ_FRESHNESS_FAIL", d.reasons)
            x = HR.reconstruct_redelivered(r, event, d); self.assertEqual((x.outcome, x.manifest_id), (GL.HELD_MISSED_OR_QUARANTINED, None), redelivery)      # no current-generation fallback although G2 is current-eligible
            self.assertIsNone(r.published(event), redelivery); self.assertTrue(r.eligible("G2"))      # no retroactive regeneration; the current generation was NOT substituted
        f.reindex(); d = rec(f); self.assertEqual((d.status, d.generation_id), (H.READY, "G1"))      # caught up: the ORIGINAL decision, not rewritten by the later revocation
        self.assertEqual(r.reconstruct_for_event(event, *tokens(d)).manifest_id, "G1")
    def test_p1606_index_lag_after_revocation_is_detected_for_present_trust_and_is_a_separate_case(self):
        f = ledger(); tr = lambda: LE.trust(f.j, "G1", time_of=time_of, index_basis=f.basis(), revoked_states=RV); self.assertEqual(tr(), "TRUSTED")
        f.at(50, "G1", "t7", "SUPER", "REVOKED"); self.assertEqual(tr(), "UNKNOWN_STALE"); f.reindex(); self.assertEqual(tr(), "REVOKED")      # present trust, not event reconstruction
    def test_p1650_pre_snapshot_crash_with_an_incomplete_slice_is_held_even_when_the_resolver_is_fully_caught_up(self):
        f = ledger(); r = registry(); event = ev(ts=40)
        d = rec(f, event_time=40); self.assertNotIn("CURRENT_READ_FRESHNESS_FAIL", d.reasons); self.assertTrue(any(x.startswith("HISTORICAL_SLICE_COMPLETENESS_FAIL") for x in d.reasons))      # index current, slice not closed
        x = HR.reconstruct_redelivered(r, event, d); self.assertEqual((x.outcome, x.manifest_id), (GL.HELD_MISSED_OR_QUARANTINED, None))
        f.at(41, "G3", "t8", None, "CAND"); f.reindex(); d = rec(f, event_time=40); self.assertFalse(any(x.startswith("HISTORICAL_SLICE") for x in d.reasons))      # slice proven closed later
        x = HR.reconstruct_redelivered(r, event, d); self.assertEqual((d.status, d.reasons), (H.MISSED, ("NO_ELIGIBLE_GENERATION",))); self.assertEqual((x.outcome, x.manifest_id), (GL.NOT_PROVABLY_RECONSTRUCTABLE, None)); self.assertIsNone(r.published(event))      # slice now proven closed: the proof gate passes, the registry answers its exact outcome (review 7506404138)

class Mapping(unittest.TestCase):
    D = lambda s, st, *r: H.Decision(st, "G1" if st == H.READY else "", tuple(r), 3)
    def test_the_mapping_is_exact_and_fails_closed(self):
        D = self.D
        self.assertEqual(HR.proof_tokens(D(H.READY)), ("PASS", "PASS"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "CURRENT_READ_FRESHNESS_FAIL")), ("FAIL", "PASS"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "HISTORICAL_SLICE_COMPLETENESS_FAIL:X")), ("PASS", "FAIL"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "CURRENT_READ_FRESHNESS_FAIL", LE.CLOSURE_HELD)), ("FAIL", "FAIL"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "NO_ELIGIBLE_GENERATION")), ("PASS", "PASS"))      # proofs hold; the registry answers MISSED
        for bad in (D(H.MISSED, "SOMETHING_UNKNOWN"), D(H.READY, "CURRENT_READ_FRESHNESS_FAIL"), H.Decision("WEIRD", "", (), 0), H.Decision(H.MISSED, "", ["x"], 0), None, "PASS", (H.MISSED, ())): self.assertEqual(HR.proof_tokens(bad), ("FAIL", "FAIL"), bad)
    def test_after_closure_with_no_eligible_generation_the_exact_registry_outcome_and_no_publication(self):
        f = ledger(); r = registry(); event = ev(ts=40); f.at(41, "G3", "t8", None, "CAND"); f.reindex(); d = rec(f, event_time=40)
        self.assertEqual((d.status, d.generation_id, d.reasons), (H.MISSED, "", ("NO_ELIGIBLE_GENERATION",))); self.assertEqual(HR.proof_tokens(d), ("PASS", "PASS"))
        x = HR.reconstruct_redelivered(r, event, d); self.assertEqual((x.outcome, x.manifest_id), (GL.NOT_PROVABLY_RECONSTRUCTABLE, None)); self.assertIsNone(r.published(event))
    def test_an_epoch_bound_with_an_unrecorded_epoch_fails_both_proofs_and_reconstructs_nothing(self):
        f = ledger(); r = registry(); event = ev(ts=15); d = rec(f, epoch_bound=1)
        self.assertEqual(d.status, H.MISSED); self.assertIn("EPOCH_NOT_RECORDED_HELD", d.reasons); self.assertEqual(HR.proof_tokens(d), ("FAIL", "FAIL"))
        x = HR.reconstruct_redelivered(r, event, d); self.assertEqual((x.outcome, x.manifest_id), (GL.HELD_MISSED_OR_QUARANTINED, None)); self.assertIsNone(r.published(event))
    def test_the_only_path_never_selects_a_generation_and_needs_a_registry(self):
        from stage_a.errors import Refusal
        r = registry(); event = ev(ts=15)
        x = HR.reconstruct_redelivered(r, event, self.D(H.MISSED, "CURRENT_READ_FRESHNESS_FAIL")); self.assertEqual((x.outcome, x.manifest_id), (GL.HELD_MISSED_OR_QUARANTINED, None))
        x = HR.reconstruct_redelivered(r, event, self.D(H.READY)); self.assertEqual(x.outcome, GL.RECONSTRUCTED_CANDIDATE); self.assertNotEqual(x.outcome, "AUTHORITATIVE")
        with self.assertRaises(Refusal): HR.reconstruct_redelivered(object(), event, self.D(H.READY))
if __name__ == "__main__": unittest.main()
