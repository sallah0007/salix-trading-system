"""R56 D16b: the EXISTING owning path outcome -> record_late_evidence -> classify_late -> immutable evidence beside the stored outcome -> Health adapter. Boundary controls only: the adapter's GLOBAL observation is NOT admissible to the B0 producer (no subject, no owning-journal basis), so nothing is emitted as Health authority. Real policies/thresholds/producer/custody remain HELD."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import v038 as V
from stage_a.health import adapters as AD, b0_producer as BP
from .test_boundaries import _gw, _entry, _health, I
from .test_r55_b0_producer import Sink, prof, code


class LateEvidenceBoundary(unittest.TestCase):
    def rig(self):
        g = _gw(); e = _entry(ver="f1"); b = g.resolve("r1", e, I, I, 3, 10, _health()); return g, b, V.VisibilityWatermark(50, 12)

    def test_recording_late_evidence_never_changes_the_stored_outcome_and_a_refused_record_leaves_no_trace_then_the_same_gateway_still_records(self):
        g, b, wm = self.rig(); before = (g.outcome("r1"), g.late_evidence("r1"), g.all_late_evidence())
        for args, kw, exp in (((9, 51, (50, 12)), {}, "LATE_EVIDENCE_INPUT_INVALID"), ((9, 51.0, wm), {}, "LATE_EVIDENCE_INPUT_INVALID"), ((9, 50, wm), {"omitted_by_resolver": False}, "NOT_LATE")):
            self.assertEqual(code(g.record_late_evidence, "r1", *args, **kw), exp); self.assertEqual((g.outcome("r1"), g.late_evidence("r1"), g.all_late_evidence()), before)
        self.assertEqual(code(g.record_late_evidence, "ghost", 9, 51, wm), "NO_OUTCOME_TO_ANNOTATE"); self.assertEqual(g.all_late_evidence(), ())
        ev = g.record_late_evidence("r1", 9, 51, wm); self.assertEqual(ev.classification, V.SETTLEMENT_BREACH); self.assertIs(g.outcome("r1"), b)            # restoration on the SAME rig
        self.assertIs(g.resolve("r1", _entry(ver="f1"), I, I, 3, 10, _health()), b)                                                                          # retry after the evidence: the stored outcome, not a re-resolution

    def test_the_global_late_evidence_observation_is_refused_by_the_b0_producer_before_any_envelope_or_sink_effect(self):
        g, b, wm = self.rig(); g.record_late_evidence("r1", 9, 51, wm); sink = Sink()
        class J:                                                                      # journals port is never reached: the observation is refused first
            def journal(self, ns): raise AssertionError("journal consulted")
        p = BP.B0Producer(prof(), sink, journals=J())
        obs = AD.from_gateway_late_evidence(g); self.assertEqual((obs.scope, obs.admitted), ("GLOBAL:GATEWAY_LATE_EVIDENCE", False))
        self.assertEqual(code(p.produce, lambda: AD.from_gateway_late_evidence(g), expected_subject=(("expect_scope_key", "x"),)), "B0_FACT_NOT_SUBJECT_SCOPED"); self.assertEqual(sink.s, {})
        # even if a caller relabelled it SUBJECT-scoped, no owning-journal basis exists on this in-memory evidence list: HELD, not current
        fake = lambda: AD.HealthObservation(obs.kind, dict(obs.facts), obs.source_ref, subject=(("expect_scope_key", "x"),), scope="SUBJECT")
        self.assertEqual(code(p.produce, fake, expected_subject=(("expect_scope_key", "x"),)), "B0_OWNED_FACT_BASIS_ABSENT_HELD"); self.assertEqual(sink.s, {})
