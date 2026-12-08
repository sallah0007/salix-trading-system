"""A07 Step 2 (rows 20/21/98; Manager comment 7505844400): the held-back cases of ML Core V1.16 p548-553 (pre-snapshot crash + lifecycle replica/view lag + changed authority + redelivery), p1606 (index lag after revocation: present trust) and p1650 (pre-snapshot crash with an incomplete historical slice while the resolver is otherwise caught up) kept DISTINCT, composed over the REAL journal-backed decision (tracker.lifecycle_eligibility, R42) and the REAL registry reconstruction (ml.generation_lifecycle, R29). The two components exist and are individually tested; no production caller composes them (there is no redelivery service in the repository), so the glue below is TEST-LOCAL and is NOT a claim about the owning caller, carrier or closure producer, which remain named gaps. Synthetic fixtures; no qualification run; no award; clears no gate."""
import unittest
from stage_a.ml import generation_lifecycle as GL
from stage_a.tracker import lifecycle_eligibility as LE, historical_eligibility as H
from .test_r42_lifecycle_eligibility import ledger, rec, CR, RV, time_of
from .test_r29_generation_lifecycle import man, ev

def tokens(d):
    """TEST-LOCAL glue: map the journal-backed decision to the two supplied proof tokens of the registry reconstruction."""
    fresh = "FAIL" if any(r.startswith("CURRENT_READ_FRESHNESS_FAIL") or r.startswith("LIFECYCLE") or r == LE.CLOSURE_HELD or r.startswith("INDEX_BASIS") or r == "NO_LEDGER_ENTRIES" for r in d.reasons) else "PASS"
    comp = "FAIL" if any(r.startswith("HISTORICAL_SLICE_COMPLETENESS_FAIL") or r == LE.CLOSURE_HELD for r in d.reasons) else "PASS"
    return fresh, comp

def registry():
    r = GL.GenerationRegistry()
    for i, t in (("G1", 12), ("G2", 22)): r.register_manifest(man(i)); r.append_lifecycle(i, "COMPLETE_CERTIFIED", t, "cert", "AUTH")
    return r

class CrashLagRedelivery(unittest.TestCase):
    def test_p548_553_pre_snapshot_crash_with_lag_changed_authority_and_redelivery_is_missed_never_reconstructed_under_a_stale_answer(self):
        f = ledger(); r = registry(); event = ev(ts=15)
        d = rec(f); self.assertEqual((d.status, d.generation_id), (H.READY, "G1")); x = r.reconstruct_for_event(event, *tokens(d))      # control: fresh and closed
        self.assertEqual((x.outcome, x.manifest_id), (GL.RECONSTRUCTED_CANDIDATE, "G1")); self.assertIsNone(r.published(event))             # a candidate only; nothing published, no snapshot persisted (the crash)
        f.at(50, "G1", "t7", "SUPER", "REVOKED"); r.append_lifecycle("G1", "REVOKED", 50, "late", "AUTH")      # authority changes AFTER the crash; the derived view/index lags
        for redelivery in (1, 2):      # the historical event is redelivered, twice
            d = rec(f); self.assertEqual((d.status, d.generation_id), (H.MISSED, "")); self.assertIn("CURRENT_READ_FRESHNESS_FAIL", d.reasons)
            x = r.reconstruct_for_event(event, *tokens(d)); self.assertEqual((x.outcome, x.manifest_id), (GL.HELD_MISSED_OR_QUARANTINED, None), redelivery)      # no current-generation fallback although G2 is current-eligible
            self.assertIsNone(r.published(event), redelivery); self.assertTrue(r.eligible("G2"))      # no retroactive regeneration; the current generation was NOT substituted
        f.reindex(); d = rec(f); self.assertEqual((d.status, d.generation_id), (H.READY, "G1"))      # caught up: the ORIGINAL decision, not rewritten by the later revocation
        self.assertEqual(r.reconstruct_for_event(event, *tokens(d)).manifest_id, "G1")
    def test_p1606_index_lag_after_revocation_is_detected_for_present_trust_and_is_a_separate_case(self):
        f = ledger(); tr = lambda: LE.trust(f.j, "G1", time_of=time_of, index_basis=f.basis(), revoked_states=RV); self.assertEqual(tr(), "TRUSTED")
        f.at(50, "G1", "t7", "SUPER", "REVOKED"); self.assertEqual(tr(), "UNKNOWN_STALE"); f.reindex(); self.assertEqual(tr(), "REVOKED")      # present trust, not event reconstruction
    def test_p1650_pre_snapshot_crash_with_an_incomplete_slice_is_held_even_when_the_resolver_is_fully_caught_up(self):
        f = ledger(); r = registry(); event = ev(ts=40)
        d = rec(f, event_time=40); self.assertNotIn("CURRENT_READ_FRESHNESS_FAIL", d.reasons); self.assertTrue(any(x.startswith("HISTORICAL_SLICE_COMPLETENESS_FAIL") for x in d.reasons))      # index current, slice not closed
        x = r.reconstruct_for_event(event, *tokens(d)); self.assertEqual((x.outcome, x.manifest_id), (GL.HELD_MISSED_OR_QUARANTINED, None))
        f.at(41, "G3", "t8", None, "CAND"); f.reindex(); d = rec(f, event_time=40); self.assertFalse(any(x.startswith("HISTORICAL_SLICE") for x in d.reasons))      # slice proven closed later
        self.assertNotEqual(r.reconstruct_for_event(event, *tokens(d)).outcome, GL.HELD_MISSED_OR_QUARANTINED)
if __name__ == "__main__": unittest.main()
