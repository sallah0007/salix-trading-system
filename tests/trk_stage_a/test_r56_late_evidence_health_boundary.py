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


from .test_r55_b0_producer import B0Route
from .test_boundaries import _gw as _gw2


class LateEvidenceHandoffRelation(B0Route):
    """Opt-in SUPPLIED event->handoff relation + owning-journal basis through the ACTUAL B0 producer (live head check) on the actual row-route journals; the relation/basis values are TEST fixtures, the real instances are HELD."""
    def setup_evidence(self):
        fk, rr, sub = self.fx(); heads = tuple(rr().facts["pinned_heads"])
        g = _gw2(); b = g.resolve("r1", _entry(ver="f1"), I, I, 3, 10, _health()); ev = g.record_late_evidence("r1", 9, 51, V.VisibilityWatermark(50, 12))
        rel = lambda e: {"subject": sub, "pinned_heads": heads}; return g, b, ev, sub, heads, rel
    def produce(self, g, ev, rel, sub, sink=None, **o):
        sink = sink or Sink(); o.setdefault("state_policy", lambda facts: "NOT_HEALTHY" if facts["classification"] == "SETTLEMENT_BREACH" else "UNKNOWN")      # TEST policy only: the real policy is HELD
        p = self.producer(sink, **o); return p, sink, (lambda: AD.from_gateway_late_evidence_for_handoff(g, ev, rel))

    def test_positive_commits_one_subject_scoped_candidate_envelope_beside_an_unchanged_outcome_and_no_verdict_is_made(self):
        g, b, ev, sub, heads, rel = self.setup_evidence(); p, sink, rr = self.produce(g, ev, rel, sub); out = p.produce(rr, expected_subject=sub)
        self.assertEqual((out["label"], out["committed"]), ("B0_CANDIDATE_UNADMITTED", "COMMITTED")); self.assertEqual(out["envelope"]["SUBJECT_IDENTITY"]["SUBJECT"], [list(x) for x in sub]); self.assertNotIn("DERIVED_OPERATIONAL_STATE", out["envelope"])
        self.assertEqual(len(sink.s), 1); self.assertIs(g.outcome("r1"), b); self.assertEqual(g.late_evidence("r1"), (ev,)); self.assertEqual(p.produce(rr, expected_subject=sub)["committed"], "ALREADY_PRODUCED_SAME_RECEIPT")

    def test_missing_raising_malformed_or_foreign_relation_and_forged_or_foreign_evidence_refuse_before_any_observation_or_sink_effect(self):
        g, b, ev, sub, heads, rel = self.setup_evidence(); sink = Sink()
        def boom(e): raise RuntimeError("x")
        bad = lambda r: (lambda e: r)
        for port, exp in ((None, "LATE_EVIDENCE_HANDOFF_RELATION_PORT_MISSING"), (boom, "LATE_EVIDENCE_HANDOFF_RELATION_RAISED"), (bad(None), "LATE_EVIDENCE_HANDOFF_RELATION_MALFORMED"), (bad({"subject": sub}), "LATE_EVIDENCE_HANDOFF_RELATION_MALFORMED"),
                          (bad({"subject": (), "pinned_heads": heads}), "LATE_EVIDENCE_HANDOFF_RELATION_MALFORMED"), (bad({"subject": sub, "pinned_heads": ()}), "LATE_EVIDENCE_HANDOFF_RELATION_MALFORMED"),
                          (bad({"subject": [("a", "b")], "pinned_heads": heads}), "LATE_EVIDENCE_HANDOFF_RELATION_MALFORMED"), (bad({"subject": sub, "pinned_heads": (("ns", "1", "h"),)}), "LATE_EVIDENCE_HANDOFF_RELATION_MALFORMED"),
                          (bad({"subject": sub, "pinned_heads": heads, "extra": 1}), "LATE_EVIDENCE_HANDOFF_RELATION_MALFORMED")):
            self.assertEqual(code(AD.from_gateway_late_evidence_for_handoff, g, ev, port), exp, exp)
        import dataclasses
        self.assertEqual(code(AD.from_gateway_late_evidence_for_handoff, g, dataclasses.replace(ev, available_asof=8), rel), "LATE_EVIDENCE_NOT_RECORDED_BY_THIS_GATEWAY")          # forged record
        self.assertEqual(code(AD.from_gateway_late_evidence_for_handoff, _gw2(), ev, rel), "LATE_EVIDENCE_NOT_RECORDED_BY_THIS_GATEWAY"); self.assertEqual(code(AD.from_gateway_late_evidence_for_handoff, g, "x", rel), "LATE_EVIDENCE_NOT_RECORDED_BY_THIS_GATEWAY")   # foreign gateway / not evidence
        self.assertEqual(sink.s, {})

    def test_stale_basis_foreign_subject_and_restoration_are_decided_by_the_b0_live_check_not_by_the_adapter(self):
        g, b, ev, sub, heads, rel = self.setup_evidence(); fka, rra, suba = self.fx("A")
        stale = lambda e: {"subject": sub, "pinned_heads": tuple((ns, seq + 1, hh) for ns, seq, hh in heads)}
        p, sink, rr = self.produce(g, ev, stale, sub); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_OWNED_FACT_BASIS_STALE"); self.assertEqual(sink.s, {})
        p2, _, rr2 = self.produce(g, ev, rel, sub, sink); self.assertEqual(code(p2.produce, rr2, expected_subject=suba), "B0_FACT_SUBJECT_NOT_THE_REQUESTED"); self.assertEqual(sink.s, {})                       # a different handoff than requested
        self.assertEqual(p2.produce(rr2, expected_subject=sub)["committed"], "COMMITTED")                                                                                                   # same rig restoration
        self.assertEqual(AD.from_gateway_late_evidence(g).scope, "GLOBAL:GATEWAY_LATE_EVIDENCE")                                                                                           # the global counts adapter is unchanged
