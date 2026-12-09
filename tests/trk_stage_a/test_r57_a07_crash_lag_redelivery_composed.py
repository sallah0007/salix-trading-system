"""A07 Step 2 (rows 20/21/98; Manager comment 7505844400): the held-back cases of ML Core V1.16 p548-553 (pre-snapshot crash + lifecycle replica/view lag + changed authority + redelivery), p1606 (index lag after revocation: present trust) and p1650 (pre-snapshot crash with an incomplete historical slice while the resolver is otherwise caught up) kept DISTINCT, composed over the REAL journal-backed decision (tracker.lifecycle_eligibility, R42) and the REAL registry reconstruction (ml.generation_lifecycle, R29). The two components are composed by `ml/historical_reconstruction.py` (mapping only); there is still no redelivery service or operational caller in the repository, and the owning carrier and closure producer remain named gaps. Synthetic fixtures; no qualification run; no award; clears no gate. Checkpoint-3 review 7506950729 repair: the decision is bound to the original event and ONE generation; journal/registry disagreement is held; real matching, no-eligible, ambiguous, conflicting-generation and wrong event/scope cases run through the real adapter."""
import unittest
from dataclasses import replace
from stage_a.errors import Refusal
from stage_a.ml import generation_lifecycle as GL, historical_reconstruction as HR
from stage_a.tracker import lifecycle_eligibility as LE, historical_eligibility as H
from .test_r42_lifecycle_eligibility import ledger, CR, RV, time_of, EL
from .test_r29_generation_lifecycle import man, ev

def dec(f, event, **k):
    a = dict(time_of=time_of, index_basis=f.basis(), eligible_states=EL, closure_rule=CR); a.update(k); return HR.decide_redelivered(f.j, event, **a)
def gman(manifest_id, generation_id):      # manifest id and ACTUAL generation id are deliberately different strings (ML Core p310 binds them separately); the journal ledger names generations "G1", "G2"
    m = man(manifest_id); return GL.CertifiedGenerationManifest(manifest_id, m.manifest_hash, m.components, generation_id, m.fit_instrument_set)
def registry(*extra):
    r = GL.GenerationRegistry()
    for g, t in (("G1", 12), ("G2", 22)) + extra: r.register_manifest(gman("M-" + g, g)); r.append_lifecycle("M-" + g, "COMPLETE_CERTIFIED", t, "cert", "AUTH")
    return r
def only_g(g, t=12, manifest_id=None, generation_id=None):
    mid = manifest_id or "M-" + g; r = GL.GenerationRegistry(); r.register_manifest(gman(mid, generation_id or g)); r.append_lifecycle(mid, "COMPLETE_CERTIFIED", t, "cert", "AUTH"); return r
HELD = (GL.HELD_MISSED_OR_QUARANTINED, None)
def out(x): return (x.outcome, x.manifest_id)

class CrashLagRedelivery(unittest.TestCase):
    def test_p548_553_pre_snapshot_crash_with_lag_changed_authority_and_redelivery_is_missed_never_reconstructed_under_a_stale_answer(self):
        f = ledger(); r = only_g("G1"); event = ev(ts=15)
        b = dec(f, event); self.assertEqual((b.decision.status, b.decision.generation_id), (H.READY, "G1")); x = HR.reconstruct_redelivered(r, event, b)      # control: fresh, closed, journal and registry name the SAME generation
        self.assertEqual(out(x), (GL.RECONSTRUCTED_CANDIDATE, "M-G1")); self.assertIsNone(r.published(event))
        r.register_manifest(gman("M-G2", "G2")); r.append_lifecycle("M-G2", "COMPLETE_CERTIFIED", 22, "cert", "AUTH")
        f.at(50, "G1", "t7", "SUPER", "REVOKED"); r.append_lifecycle("M-G1", "REVOKED", 50, "late", "AUTH")      # authority changes AFTER the crash; the derived view/index lags
        for redelivery in (1, 2):
            b = dec(f, event); self.assertEqual((b.decision.status, b.decision.generation_id), (H.MISSED, "")); self.assertIn("CURRENT_READ_FRESHNESS_FAIL", b.decision.reasons)
            self.assertEqual(out(HR.reconstruct_redelivered(r, event, b)), HELD, redelivery)      # no current-generation fallback although G2 is current-eligible
            self.assertIsNone(r.published(event), redelivery); self.assertTrue(r.eligible("M-G2"))
        f.reindex(); b = dec(f, event); self.assertEqual((b.decision.status, b.decision.generation_id), (H.READY, "G1"))      # caught up: the ORIGINAL decision, not rewritten by the later revocation
    def test_p1606_index_lag_after_revocation_is_detected_for_present_trust_and_is_a_separate_case(self):
        f = ledger(); tr = lambda: LE.trust(f.j, "G1", time_of=time_of, index_basis=f.basis(), revoked_states=RV); self.assertEqual(tr(), "TRUSTED")
        f.at(50, "G1", "t7", "SUPER", "REVOKED"); self.assertEqual(tr(), "UNKNOWN_STALE"); f.reindex(); self.assertEqual(tr(), "REVOKED")
    def test_p1650_pre_snapshot_crash_with_an_incomplete_slice_is_held_even_when_the_resolver_is_fully_caught_up(self):
        f = ledger(); r = registry(); event = ev(ts=40); b = dec(f, event); d = b.decision
        self.assertNotIn("CURRENT_READ_FRESHNESS_FAIL", d.reasons); self.assertTrue(any(x.startswith("HISTORICAL_SLICE_COMPLETENESS_FAIL") for x in d.reasons))
        self.assertEqual(out(HR.reconstruct_redelivered(r, event, b)), HELD)
        f.at(41, "G3", "t8", None, "CAND"); f.reindex(); b = dec(f, event); self.assertFalse(any(x.startswith("HISTORICAL_SLICE") for x in b.decision.reasons))
        x = HR.reconstruct_redelivered(r, event, b); self.assertEqual((b.decision.status, b.decision.reasons), (H.MISSED, ("NO_ELIGIBLE_GENERATION",))); self.assertEqual(out(x), (GL.MISSED, None)); self.assertIsNone(r.published(event))

class Adapter(unittest.TestCase):
    D = lambda s, st, *r: H.Decision(st, "G1" if st == H.READY else "", tuple(r), 3)
    def test_the_mapping_is_exact_and_fails_closed(self):
        D = self.D
        self.assertEqual(HR.proof_tokens(D(H.READY)), ("PASS", "PASS"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "CURRENT_READ_FRESHNESS_FAIL")), ("FAIL", "PASS"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "HISTORICAL_SLICE_COMPLETENESS_FAIL:X")), ("PASS", "FAIL"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "CURRENT_READ_FRESHNESS_FAIL", LE.CLOSURE_HELD)), ("FAIL", "FAIL"))
        self.assertEqual(HR.proof_tokens(D(H.MISSED, "NO_ELIGIBLE_GENERATION")), ("PASS", "PASS"))
        for bad in (D(H.MISSED), D(H.MISSED, "SOMETHING_UNKNOWN"), D(H.MISSED, "NO_ELIGIBLE_GENERATION", "AMBIGUOUS_ELIGIBLE_GENERATIONS"), D(H.READY, "CURRENT_READ_FRESHNESS_FAIL"), H.Decision(H.READY, "", (), 3), H.Decision(H.MISSED, "G1", ("NO_ELIGIBLE_GENERATION",), 3), H.Decision("WEIRD", "", (), 0), H.Decision(H.MISSED, "", ["x"], 0), None, "PASS", (H.MISSED, ())): self.assertEqual(HR.proof_tokens(bad), ("FAIL", "FAIL"), bad)
    def test_matching_history_control_returns_a_candidate_only_for_the_same_generation_and_publishes_nothing(self):
        f = ledger(); event = ev(ts=15); r = only_g("G1"); x = HR.reconstruct_redelivered(r, event, dec(f, event)); self.assertEqual(out(x), (GL.RECONSTRUCTED_CANDIDATE, "M-G1")); self.assertNotEqual(x.outcome, "AUTHORITATIVE"); self.assertIsNone(r.published(event))
    def test_conflicting_generation_journal_ready_g1_registry_only_g2_is_held_never_g2(self):
        f = ledger(); event = ev(ts=15); r = only_g("G2", 10); self.assertEqual(r.reconstruct_for_event(event, "PASS", "PASS").manifest_id, "M-G2")      # the registry alone WOULD return G2
        b = dec(f, event); self.assertEqual(b.decision.generation_id, "G1"); x = HR.reconstruct_redelivered(r, event, b); self.assertEqual(out(x), HELD); self.assertEqual(x.reason, "JOURNAL_AND_REGISTRY_GENERATION_DISAGREE"); self.assertIsNone(r.published(event))
    def test_the_manifest_is_checked_by_its_own_generation_id_not_by_matching_the_manifest_id_string(self):
        f = ledger(); event = ev(ts=15); b = dec(f, event); self.assertEqual(b.decision.generation_id, "G1")
        ok = HR.reconstruct_redelivered(only_g("G1", manifest_id="MANIFEST-ZZ-17"), event, b)      # DIFFERENT manifest id, actual generation matches: passes
        self.assertEqual(out(ok), (GL.RECONSTRUCTED_CANDIDATE, "MANIFEST-ZZ-17"))
        bad = only_g("G1", manifest_id="G1", generation_id="gen-G1")      # SAME-SPELLED manifest id "G1", wrong actual generation (the review's clean-case shape): held
        self.assertEqual(bad.reconstruct_for_event(event, "PASS", "PASS").manifest_id, "G1")      # the registry alone would return it
        x = HR.reconstruct_redelivered(bad, event, b); self.assertEqual(out(x), HELD); self.assertEqual(x.reason, "JOURNAL_AND_REGISTRY_GENERATION_DISAGREE"); self.assertIsNone(bad.published(event))
    def test_journal_ready_but_registry_has_no_or_ambiguous_candidate_is_held(self):
        f = ledger(); event = ev(ts=15)
        amb = GL.GenerationRegistry()
        for i, t in (("G1", 12), ("G3", 13)): amb.register_manifest(gman("M-" + i, i)); amb.append_lifecycle("M-" + i, "COMPLETE_CERTIFIED", t, "cert", "AUTH")
        self.assertEqual(amb.reconstruct_for_event(event, "PASS", "PASS").outcome, GL.NOT_PROVABLY_RECONSTRUCTABLE)
        for r in (GL.GenerationRegistry(), amb): self.assertEqual(out(HR.reconstruct_redelivered(r, event, dec(f, event))), HELD)
    def test_no_eligible_journal_outcome_issues_no_candidate_even_when_the_registry_holds_one_local_candidate(self):
        f = ledger(); event = ev(ts=40); f.at(41, "G3", "t8", None, "CAND"); f.reindex(); b = dec(f, event); self.assertEqual((b.decision.status, b.decision.reasons), (H.MISSED, ("NO_ELIGIBLE_GENERATION",)))
        r = only_g("G1"); self.assertEqual(r.reconstruct_for_event(event, "PASS", "PASS").outcome, GL.RECONSTRUCTED_CANDIDATE)      # the registry alone WOULD issue a candidate
        x = HR.reconstruct_redelivered(r, event, b); self.assertEqual(out(x), (GL.MISSED, None)); self.assertIsNone(r.published(event))
    def test_ambiguous_journal_outcome_issues_no_candidate(self):
        f = ledger(); event = ev(ts=15); b = dec(f, event); amb = replace(b, decision=H.Decision(H.MISSED, "", ("AMBIGUOUS_ELIGIBLE_GENERATIONS",), b.decision.resolved_through))
        r = only_g("G1"); x = HR._resolve_decision(r, event, amb.decision); self.assertEqual(out(x), (GL.NOT_PROVABLY_RECONSTRUCTABLE, None)); self.assertIsNone(r.published(event))      # the post-issue resolution step; the public path additionally re-reads the journal (next test)
        self.assertEqual(out(HR.reconstruct_redelivered(r, event, amb)), HELD)      # an edited carrier never passes the public path
    def test_malformed_missed_decision_with_no_reasons_is_held(self):
        f = ledger(); event = ev(ts=15); b = dec(f, event); bad = replace(b, decision=H.Decision(H.MISSED, "", (), 3)); self.assertEqual(out(HR._resolve_decision(only_g("G1"), event, bad.decision)), HELD); self.assertEqual(out(HR.reconstruct_redelivered(only_g("G1"), event, bad)), HELD)
    def test_a_decision_for_another_event_or_scope_is_never_used(self):
        f = ledger(); e15 = ev(ts=15); b = dec(f, e15); r = only_g("G1")
        for other in (ev(ts=25), ev(ts=15, instrument_id="EURUSD"), ev(ts=15, target_horizon_id="T2"), ev(ts=15, knowledge_boundary=14)):
            x = HR.reconstruct_redelivered(r, other, b); self.assertEqual(out(x), HELD, other); self.assertEqual(x.reason, "DECISION_BOUND_TO_A_DIFFERENT_EVENT_OR_SCOPE")
        self.assertEqual(out(HR.reconstruct_redelivered(r, e15, b)), (GL.RECONSTRUCTED_CANDIDATE, "M-G1"))
    def test_an_instrument_outside_the_registry_scope_is_held_for_a_bound_decision(self):
        f = ledger(); e = ev(ts=15, instrument_id="EURUSD"); self.assertEqual(out(HR.reconstruct_redelivered(only_g("G1"), e, dec(f, e))), HELD)      # journal READY G1, registry fit set is XAUUSD only
    def test_an_unbound_or_forged_decision_is_held(self):
        f = ledger(); event = ev(ts=15); r = only_g("G1"); b = dec(f, event)
        for bad in (b.decision, None, replace(b, _issue=object()), BoundForge(event)): self.assertEqual(out(HR.reconstruct_redelivered(r, event, bad)), HELD)
    def test_ordinary_delayed_use_re_reads_the_owning_journal_and_holds_a_stale_earlier_decision_then_serves_after_catch_up(self):
        f = ledger(); event = ev(ts=15); r = only_g("G1"); b = dec(f, event); self.assertEqual(b.decision.generation_id, "G1")
        f.at(50, "G1", "t7", "SUPER", "REVOKED")      # a later lifecycle change is appended; the derived index LAGS
        x = HR.reconstruct_redelivered(r, event, b); self.assertEqual(out(x), HELD); self.assertEqual(x.reason, "OWNING_EVIDENCE_CHANGED_SINCE_THE_DECISION_HELD"); self.assertIsNone(r.published(event))      # the earlier unchanged decision is NOT used against a newer head
        self.assertEqual(dec(f, event).decision.reasons[0], "CURRENT_READ_FRESHNESS_FAIL")      # the fresh decision also holds
        f.reindex(); self.assertEqual(out(HR.reconstruct_redelivered(r, event, b)), (GL.RECONSTRUCTED_CANDIDATE, "M-G1"))      # caught up: the ORIGINAL decision for the event is reconstructed (history not rewritten by the later revocation)
    def test_unavailable_owning_evidence_at_use_holds(self):
        f = ledger(); event = ev(ts=15); r = only_g("G1"); down = []
        class Flaky:
            def __init__(s, j): s.j = j
            def __getattr__(s, n):
                if down: raise OSError("down")
                return getattr(s.j, n)
        b = HR.decide_redelivered(Flaky(f.j), event, time_of=time_of, index_basis=f.basis(), eligible_states=EL, closure_rule=CR); self.assertEqual(b.decision.status, H.READY); down.append(1)
        x = HR.reconstruct_redelivered(r, event, b); self.assertEqual(out(x), HELD); self.assertIn(x.reason, ("OWNING_EVIDENCE_UNAVAILABLE_AT_USE_HELD", "OWNING_EVIDENCE_CHANGED_SINCE_THE_DECISION_HELD"))
    def test_an_append_between_the_reread_and_candidate_acceptance_holds_and_catch_up_still_serves(self):
        f = ledger(); event = ev(ts=15); b = dec(f, event); hook = []
        class Racing(GL.GenerationRegistry):
            def reconstruct_for_event(s, *a, **k):
                if hook: hook.pop()()      # the Tracker journal appends at ENTRY to the registry call; the derived index lags
                return super().reconstruct_for_event(*a, **k)
        r = Racing(); r.register_manifest(gman("M-G1", "G1")); r.append_lifecycle("M-G1", "COMPLETE_CERTIFIED", 12, "cert", "AUTH")
        hook.append(lambda: f.at(50, "G1", "t7", "SUPER", "REVOKED")); self.assertEqual(r.reconstruct_for_event(event, "PASS", "PASS").outcome, GL.RECONSTRUCTED_CANDIDATE)      # the registry alone answers a candidate
        f2 = ledger(); b2 = dec(f2, event); hook.append(lambda: f2.at(50, "G1", "t7", "SUPER", "REVOKED"))
        x = HR.reconstruct_redelivered(r, event, b2); self.assertEqual(out(x), HELD); self.assertEqual(x.reason, "OWNING_EVIDENCE_CHANGED_SINCE_THE_DECISION_HELD"); self.assertIsNone(r.published(event))
        f2.reindex(); self.assertEqual(out(HR.reconstruct_redelivered(r, event, b2)), (GL.RECONSTRUCTED_CANDIDATE, "M-G1"))      # existing catch-up positive
    def test_the_issued_record_is_immutable_and_binds_the_full_event_and_read_scope(self):
        from dataclasses import FrozenInstanceError
        f = ledger(); event = ev(ts=15); r = only_g("G1"); b = dec(f, event); other = ev(ts=15, target_horizon_id="T2")
        for attr, val in (("event", other), ("journal", object()), ("scope", ()), ("decision", b.decision), ("event_time", 1)):
            with self.assertRaises(FrozenInstanceError): setattr(b._issue, attr, val)
        with self.assertRaises(FrozenInstanceError): b.event = other
        forged = replace(b, event=other)      # edited event on a carrier copy: the immutable issue still names the ORIGINAL horizon
        x = HR.reconstruct_redelivered(r, other, forged); self.assertEqual(out(x), HELD); self.assertEqual(x.reason, "DECISION_BOUND_TO_A_DIFFERENT_EVENT_OR_SCOPE"); self.assertIsNone(r.published(other))
        self.assertTrue(isinstance(b._issue.scope, tuple) and {k for k, _ in b._issue.scope} == {"time_of", "index_basis", "eligible_states", "closure_rule"})
    def test_a_copied_carrier_with_an_edited_decision_or_event_keeps_the_mint_but_is_held(self):
        f = ledger(); event = ev(ts=15); r = only_g("G1"); b = dec(f, event)
        for bad in (replace(b, decision=H.Decision(H.READY, "G2", (), b.decision.resolved_through)), replace(b, event=ev(ts=15, target_horizon_id="T2")), replace(b, event_time=14)):
            x = HR.reconstruct_redelivered(r, bad.event, bad); self.assertEqual(out(x), HELD); self.assertIsNone(r.published(event))
        self.assertEqual(out(HR.reconstruct_redelivered(r, event, replace(b))), (GL.RECONSTRUCTED_CANDIDATE, "M-G1"))      # an exact unedited copy is the same issue
    def test_the_complete_event_identity_is_required_under_the_registrys_rules(self):
        f = ledger()
        for bad in (ev(ts=15, target_horizon_id=""), ev(ts=15, target_horizon_id=None), ev(ts=15, instrument_id=""), ev(ts=-1), ev(ts=15, knowledge_boundary=True), ev(ts=15, source_event_id=7), "event", None):
            with self.assertRaises(Refusal) as c: dec(f, bad)
            self.assertEqual(c.exception.code, "ML_EVENT_IDENTITY_INCOMPLETE")
    def test_time_is_derived_from_the_event_and_cannot_be_supplied(self):
        f = ledger()
        with self.assertRaises(Refusal) as c: dec(f, ev(ts=15), event_time=25)
        self.assertEqual(c.exception.code, "ML_HISTORICAL_EVENT_TIME_IS_DERIVED_FROM_THE_EVENT")
        b = dec(f, ev(ts=100, knowledge_boundary=15)); self.assertEqual(b.event_time, 15)      # min(forecast_ts, knowledge_boundary)
    def test_an_epoch_bound_with_an_unrecorded_epoch_fails_both_proofs_and_reconstructs_nothing(self):
        f = ledger(); event = ev(ts=15); b = dec(f, event, epoch_bound=1)
        self.assertIn("EPOCH_NOT_RECORDED_HELD", b.decision.reasons); self.assertEqual(HR.proof_tokens(b.decision), ("FAIL", "FAIL"))
        r = only_g("G1"); self.assertEqual(out(HR.reconstruct_redelivered(r, event, b)), HELD); self.assertIsNone(r.published(event))
    def test_a_registry_without_the_reconstruction_method_is_refused(self):
        f = ledger(); event = ev(ts=15)
        with self.assertRaises(Refusal) as c: HR.reconstruct_redelivered(object(), event, dec(f, event))
        self.assertEqual(c.exception.code, "ML_HISTORICAL_RECONSTRUCTION_REGISTRY_REQUIRED")
def BoundForge(event): return HR.BoundDecision(event, 15, H.Decision(H.READY, "G1", (), 3), None)

class OrdinaryPathRequiresSingletonFitScope(unittest.TestCase):
    """Master p237-241: on the ordinary path FIT_INSTRUMENT_SET must EQUAL {INSTRUMENT_ID}; membership of a pooled set is not enough. No research route exists here, so a pooled manifest is never served, snapshotted or reconstructed. Single-instrument behaviour and the other fail-closed outcomes are unchanged."""
    @staticmethod
    def _m(mid, scope, gid=None):
        m = man(mid); return GL.CertifiedGenerationManifest(mid, m.manifest_hash, m.components, gid or "gen-" + mid, scope)
    def _reg(self, *specs):
        r = GL.GenerationRegistry()
        for mid, scope, t in specs: r.register_manifest(self._m(mid, scope)); r.append_lifecycle(mid, "COMPLETE_CERTIFIED", t, "cert", "AUTH")
        return r
    def test_snapshot_refuses_a_pooled_manifest_for_either_member_instrument_and_serves_the_exact_singleton(self):
        r = self._reg(("POOL", ("XAUUSD", "EURUSD"), 10), ("EU", ("EURUSD",), 11))
        for inst in ("EURUSD", "XAUUSD"):
            with self.assertRaises(Refusal) as x: r.snapshot("r-" + inst, ev(ts=100, instrument_id=inst), "POOL", 100)
            self.assertEqual(x.exception.code, "ML_ORDINARY_PATH_REQUIRES_SINGLETON_FIT_INSTRUMENT_SET"); self.assertIsNone(r.issued_snapshot("r-" + inst))
        self.assertEqual(r.snapshot("r-ok", ev(ts=100, instrument_id="EURUSD"), "EU", 100).manifest_id, "EU")
        with self.assertRaises(Refusal) as y: r.snapshot("r-out", ev(ts=100, instrument_id="GBPUSD"), "POOL", 100)
        self.assertEqual(y.exception.code, "ML_INSTRUMENT_NOT_IN_MANIFEST_SCOPE")      # the existing non-member refusal is kept
        with self.assertRaises(Refusal) as z: r.snapshot("r-wrong", ev(ts=100, instrument_id="XAUUSD"), "EU", 100)
        self.assertEqual(z.exception.code, "ML_INSTRUMENT_NOT_IN_MANIFEST_SCOPE")
    def test_reconstruction_never_returns_a_pooled_candidate_and_a_valid_singleton_is_not_made_ambiguous_by_it(self):
        pooled = self._reg(("POOL", ("XAUUSD", "EURUSD"), 10)); e = ev(ts=50, instrument_id="EURUSD")
        x = pooled.reconstruct_for_event(e, "PASS", "PASS"); self.assertEqual((x.outcome, x.manifest_id), (GL.MISSED, None))
        both = self._reg(("POOL", ("XAUUSD", "EURUSD"), 10), ("EU", ("EURUSD",), 11))
        y = both.reconstruct_for_event(e, "PASS", "PASS"); self.assertEqual((y.outcome, y.manifest_id), (GL.RECONSTRUCTED_CANDIDATE, "EU"))
        only = self._reg(("EU", ("EURUSD",), 11)); z = only.reconstruct_for_event(e, "PASS", "PASS"); self.assertEqual((z.outcome, z.manifest_id), (GL.RECONSTRUCTED_CANDIDATE, "EU"))      # the EURUSD-only control still works
    def test_the_tracker_facing_redelivery_composition_holds_a_pooled_manifest_and_accepts_the_singleton(self):
        f = ledger(); event = ev(ts=15, instrument_id="XAUUSD")
        def go(scope):
            r = GL.GenerationRegistry(); m = self._m("M-G1", scope, "G1"); r.register_manifest(m); r.append_lifecycle("M-G1", "COMPLETE_CERTIFIED", 12, "cert", "AUTH")
            b = dec(f, event); self.assertEqual((b.decision.status, b.decision.generation_id), (H.READY, "G1")); return HR.reconstruct_redelivered(r, event, b)
        self.assertEqual(out(go(("XAUUSD",))), (GL.RECONSTRUCTED_CANDIDATE, "M-G1"))
        self.assertEqual(go(("XAUUSD", "EURUSD")).reason, HR.ISOLATION)      # Master p241: the isolation reason is kept, not a generic disagreement
        self.assertEqual(out(go(("XAUUSD", "EURUSD"))), HELD)      # the journal says READY for G1 but the registry offers no ordinary-path candidate (G1 was fitted pooled): held, never reconstructed

    def test_the_isolation_reason_is_given_only_for_the_journal_bound_pooled_generation_and_other_outcomes_keep_their_reasons(self):
        f = ledger(); event = ev(ts=15, instrument_id="XAUUSD")
        def run(*specs, event=event):
            r = GL.GenerationRegistry()
            for mid, gid, scope, t in specs: r.register_manifest(self._m(mid, scope, gid)); r.append_lifecycle(mid, "COMPLETE_CERTIFIED", t, "cert", "AUTH")
            b = dec(f, event); self.assertEqual((b.decision.status, b.decision.generation_id), (H.READY, "G1")); return HR.reconstruct_redelivered(r, event, b)
        x = run(("M-G1", "G1", ("XAUUSD", "EURUSD"), 12)); self.assertEqual((x.outcome, x.reason), (GL.HELD_MISSED_OR_QUARANTINED, HR.ISOLATION))
        x = run(("M-G1", "G1", ("XAUUSD", "EURUSD"), 12), ("M-S", "GS", ("XAUUSD",), 13)); self.assertEqual(x.reason, HR.ISOLATION)      # bound pooled G1 stays an isolation hold even with an unrelated singleton present (no substitution of GS)
        x = run(("M-G1", "G1", ("XAUUSD",), 12), ("M-P", "GP", ("XAUUSD", "EURUSD"), 13)); self.assertEqual(out(x), (GL.RECONSTRUCTED_CANDIDATE, "M-G1"))      # valid singleton beside an UNRELATED pool: served
        x = run(("M-G1", "G1", ("XAUUSD",), 12), ("M-G1b", "G1b", ("XAUUSD",), 13)); self.assertEqual((x.outcome, x.reason), (GL.HELD_MISSED_OR_QUARANTINED, "JOURNAL_AND_REGISTRY_GENERATION_DISAGREE"))      # ambiguous registry: ordinary reason kept
        x = run(("M-P", "GP", ("XAUUSD", "EURUSD"), 12)); self.assertEqual(x.reason, "JOURNAL_AND_REGISTRY_GENERATION_DISAGREE")      # pooled manifest NOT bound to the journal generation: not an isolation finding
        x = run(("M-E", "GE", ("EURUSD",), 12)); self.assertEqual(x.reason, "JOURNAL_AND_REGISTRY_GENERATION_DISAGREE")      # absent for this instrument: generic
        self.assertEqual(GL.GenerationRegistry().scope_violations(event), ())

    def test_a_valid_bound_ordinary_candidate_and_genuine_ambiguity_are_never_overwritten_by_the_isolation_diagnostic(self):
        f = ledger(); event = ev(ts=15, instrument_id="EURUSD")
        def run(*specs):
            r = GL.GenerationRegistry()
            for mid, gid, scope, t in specs: r.register_manifest(self._m(mid, scope, gid)); r.append_lifecycle(mid, "COMPLETE_CERTIFIED", t, "cert", "AUTH")
            b = dec(f, event); self.assertEqual((b.decision.status, b.decision.generation_id), (H.READY, "G1")); return HR.reconstruct_redelivered(r, event, b)
        x = run(("M-valid", "G1", ("EURUSD",), 12), ("M-pool", "G1", ("EURUSD", "XAUUSD"), 13)); self.assertEqual(out(x), (GL.RECONSTRUCTED_CANDIDATE, "M-valid"))      # same generation label on a pooled manifest does not suppress the sole ordinary candidate
        x = run(("M-pool", "G1", ("EURUSD", "XAUUSD"), 12), ("M-valid", "G1", ("EURUSD",), 13)); self.assertEqual(out(x), (GL.RECONSTRUCTED_CANDIDATE, "M-valid"))      # independent of registration order
        x = run(("M-a", "G1", ("EURUSD",), 12), ("M-b", "G1", ("EURUSD",), 13), ("M-pool", "G1", ("EURUSD", "XAUUSD"), 14)); self.assertEqual((x.outcome, x.reason), (GL.HELD_MISSED_OR_QUARANTINED, "JOURNAL_AND_REGISTRY_GENERATION_DISAGREE"))      # genuinely ambiguous ordinary set keeps its own reason
        x = run(("M-pool", "G1", ("EURUSD", "XAUUSD"), 12)); self.assertEqual(x.reason, HR.ISOLATION)      # the failed bound-pool case still reports isolation
        r = GL.GenerationRegistry(); r.register_manifest(self._m("M-pool", ("EURUSD", "XAUUSD"), "G1")); r.append_lifecycle("M-pool", "COMPLETE_CERTIFIED", 12, "cert", "AUTH")
        rec, viol = r.reconstruct_with_scope(event, "PASS", "PASS"); self.assertEqual((rec.outcome, viol), (GL.MISSED, (("M-pool", "G1"),)))      # one observation: outcome and diagnostic agree
