"""R53 per-ROW consumption against the Core's resolved per-timeframe composition (Registry p101-102, p121-123), on the ACTUAL per-row route: FW `Composition.deliver(snapshot=)` and ML `MLConsumerPath.consume(snapshot=)` with an exact-row Gateway window.
The snapshot composition is journaled in a standalone SIM Core (the assembly Core has no timeframe registry); the instrument/timeframe LABEL ports are SUPPLIED; the watermark values are supplied-unadmitted. Clears no gate/hold."""
import dataclasses as dc
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.tracker import row_snapshot as RS_
from . import test_r53_row_l2_maintenance as L2
from . import test_r53_ml_view_in_consumer_path as MV
from .test_r26_snapshot import SealedResolution as SR
from stage_a.tracker import snapshot_carrier as SC
from .test_r44_snapshot_carrier import HI
from .test_r53_row_route_delivery import GTAB, I, R, NONE_, code

ORIG = "ORIGINAL_AS_OBSERVED"
CORR = "CURRENT_CORRECTED"
def comp(vint_h4=ORIG, vint_h1=ORIG, fence=100, with_manifest=True):
    """A Core composition journaled by the SIM core and (default) the REGISTRY manifest DERIVED from it by the real snapshot_carrier, then bound by snapshot_binding."""
    h = SR.__new__(SR); c = SR.core(h); k = {n: SR.put(h, c, tf, n, av, v) for n, tf, av, v in (("P4", "H4", 5, vint_h4), ("P1", "H1", 8, vint_h1))}
    r = SC.resolve_and_bind(c, instrument="XAUUSD", query_asof=fence, fence=fence, member_keys=[k["P4"], k["P1"]], parents_by_tf={"H4": [(k["P4"], True)], "H1": [(k["P1"], True)]}, watermark_source={"H4": 9, "H1": fence}.get, timeframe="H1", held_inputs=HI)
    d = dict(core=c, resolved_manifest_hash=r["resolved_manifest_hash"], instrument_of=lambda b: "XAUUSD" if b == I else None, timeframe_of=lambda b: "H1" if b == I else None)
    if with_manifest and r["manifest"] is not None: d["manifest"] = r["manifest"]
    return d, r["state"]

class RowSnap(L2.RowL2):
    pass
for _n in [n for n in dir(L2.RowL2) if n.startswith("test_")]: setattr(RowSnap, _n, None)

def delivered(case, snapshot, n, step=0, now=14):
    fk, co, r0, b, e = case.o["B"]; e = dc.replace(e, expected_projection=case.chain["B"][0][0].published_projection_name); k = dict(binding=b, now=now, ref=R("hl-" + n), resolved_at=now - 1, tables=GTAB)
    return co.deliver("fw-" + n, FI("FW", "M-" + n, "XAUUSD", "W" + n), e, I, I, step, 60, case.res["B"], snapshot=snapshot, **k)
class FWRowSnapshot(RowSnap):
    def test_a_row_inside_the_single_vintage_per_timeframe_composition_is_received_and_each_contradiction_is_refused_by_the_FW_receiver(self):
        self.reg(); self.maint(13); good, st = comp(); self.assertEqual(st, "RESOLVED"); self.assertIsInstance(delivered(self, good, "g"), G.Binding)
        bad_vint, _ = comp(vint_h1=CORR); self.assertEqual(self.refusal(bad_vint, "v"), ("NON_DELIVERY", "ROW_SNAPSHOT_RESOLVED_MANIFEST_ABSENT_HELD"))              # H4 original vs H1 restated: MIXED_VINTAGE composition => unresolved => refused
        same_other, _ = comp(vint_h4=CORR, vint_h1=CORR); self.assertEqual(self.refusal(same_other, "o"), ("NON_DELIVERY", "ROW_SNAPSHOT_VINTAGE_DIFFERS_FROM_TIMEFRAME_RESOLUTION,ROW_SNAPSHOT_MANIFEST_VINTAGE_DIFFERS"))   # single vintage, but not the row's vintage
        comp_only, _ = comp(with_manifest=False); self.assertIsInstance(delivered(self, comp_only, "co"), G.Binding)                       # composition-only still delivers (the missing manifest is a HELD label, not a block)
        early_fence, _ = comp(fence=15); self.assertEqual(self.refusal(early_fence, "f"), ("NON_DELIVERY", "ROW_SNAPSHOT_AVAILABLE_ASOF_NOT_BEFORE_FENCE,ROW_SNAPSHOT_MANIFEST_AVAILABLE_ASOF_NOT_BEFORE_FENCE"))                 # row available_asof >= the half-open fence
        wrong_tf = dict(good, timeframe_of=lambda b: "M15"); self.assertEqual(self.refusal(wrong_tf, "t"), ("NON_DELIVERY", "ROW_SNAPSHOT_TIMEFRAME_NOT_IN_COMPOSITION"))
        wrong_ins = dict(good, instrument_of=lambda b: "EURUSD"); self.assertEqual(self.refusal(wrong_ins, "i"), ("NON_DELIVERY", "ROW_SNAPSHOT_INSTRUMENT_NOT_IN_COMPOSITION,ROW_SNAPSHOT_MANIFEST_INSTRUMENT_DIFFERS"))
        for p in ({k: v for k, v in good.items() if k != "timeframe_of"}, dict(good, instrument_of=lambda b: None)): self.assertEqual(self.refusal(p, "h"), ("NON_DELIVERY", RS_.HELD_PORT))              # unbound/unmapped labels: HELD, never guessed
        self.assertEqual(self.refusal({"core": good["core"]}, "x"), ("NON_DELIVERY", "ROW_SNAPSHOT_RESOLVED_MANIFEST_ABSENT_HELD")); self.assertEqual(self.refusal("junk", "y"), ("NON_DELIVERY", "ROW_SNAPSHOT_INPUT_INVALID"))
        self.assertIsInstance(delivered(self, good, "g2", 1), G.Binding)                                                                                   # control: the positive still delivers after the refusals
    def refusal(self, snap, n):
        try: delivered(self, snap, n); return None
        except Refusal as e: return (e.code, str(e.args[0]).split(" ", 1)[-1] if False else getattr(e, "message", None) or str(e).split(" ")[-1])
    def test_BASE_B_delivers_with_the_snapshot_while_the_affected_A_with_unknown_ancestry_is_still_denied_by_the_Core(self):
        self.reg(); self.maint(13); good, _ = comp(); self.assertIsInstance(delivered(self, good, "b"), G.Binding)
        fk, co, r0, b, e = self.o["A"]; e = dc.replace(e, expected_projection=self.chain["A"][0][0].published_projection_name)
        self.assertEqual(code(co.deliver, "fw-a", FI("FW", "M-a", "XAUUSD", "Wa"), e, I, I, 0, 60, self.res["A"], binding=b, now=14, ref=R("hl-a"), resolved_at=13, tables=GTAB, snapshot=good), "NON_DELIVERY")

class MLRowSnapshot(MV.ViewInPath):
    test_r53_separated_child_acceptance_then_BOTH_FW_and_ML_deny_the_unknown_ancestry_feature_and_the_unrelated_BASE_delivers_to_both_before_between_after = None
    test_the_view_duties_gate_the_actual_consumption_and_an_unbound_or_failing_duty_blocks_it = None
    test_a_consumed_feature_the_view_does_not_declare_or_cannot_be_mapped_blocks = None
    test_the_consumed_ROW_must_be_one_of_the_views_declared_rows_a_same_feature_other_MV_row_and_a_legacy_row_are_not = None
    def test_the_exact_row_is_consumed_with_a_matching_snapshot_and_each_contradiction_blocks_while_no_snapshot_is_unchanged(self):
        go, fv, m, st, res = self.build(); good, _ = comp(); base = go(feature_view=fv); self.assertEqual(base.blockers, ())
        self.assertEqual(go(feature_view=fv, snapshot=good).blockers, ())                                                                                    # exact row + matching composition
        self.assertEqual(go(feature_view=fv, snapshot=comp(fence=15)[0]).blockers, ("ROW_SNAPSHOT_AVAILABLE_ASOF_NOT_BEFORE_FENCE", "ROW_SNAPSHOT_MANIFEST_AVAILABLE_ASOF_NOT_BEFORE_FENCE"))
        self.assertEqual(go(feature_view=fv, snapshot=comp(vint_h4=CORR, vint_h1=CORR)[0]).blockers, ("ROW_SNAPSHOT_VINTAGE_DIFFERS_FROM_TIMEFRAME_RESOLUTION", "ROW_SNAPSHOT_MANIFEST_VINTAGE_DIFFERS"))
        self.assertEqual(go(feature_view=fv, snapshot=comp(vint_h1=CORR)[0]).blockers, ("ROW_SNAPSHOT_RESOLVED_MANIFEST_ABSENT_HELD",))
        self.assertEqual(go(feature_view=fv, snapshot={k: v for k, v in good.items() if k != "instrument_of"}).blockers, (RS_.HELD_PORT,))

class FWManifest(FWRowSnapshot):
    test_a_row_inside_the_single_vintage_per_timeframe_composition_is_received_and_each_contradiction_is_refused_by_the_FW_receiver = None
    test_BASE_B_delivers_with_the_snapshot_while_the_affected_A_with_unknown_ancestry_is_still_denied_by_the_Core = None
    def test_the_REQUIRED_manifest_fields_must_be_present_and_must_bind_to_the_same_composition_each_failure_blocks_FW_and_ML_and_the_held_fields_are_named(self):
        self.reg(); self.maint(13); good, _ = comp(); m = good["manifest"]; self.assertIsInstance(delivered(self, good, "mg"), G.Binding)
        for name in ("tracker_snapshot_id", "broker_server_time_identity", "utc_identity", "tracker_schema_calculation_family_version", "data_quality_missingness_staleness", "creation_effective_available_asof_identities", "fence_read_boundary_identity", "source_provider_identity", "raw_source_version", "broker_utc_rule_version", "canonical_bar_or_event_identity", "timeframe_or_event_class", "instrument_id"):
            bad = dict(good, manifest=dc.replace(m, **{name: ""})); self.assertEqual(self.refusal(bad, "f-" + name), ("NON_DELIVERY", "ROW_SNAPSHOT_MANIFEST_NOT_BOUND:SNAPSHOT_MANIFEST_FIELD_MISSING"), name)        # every REQUIRED string field is required (p106-120)
        for tag, mm, want in (("fence", dc.replace(m, snapshot_fence_ts=m.snapshot_fence_ts + 1), "SNAPSHOT_FIELD_DISAGREES_WITH_OWNING_OBSERVATIONS"), ("asof", dc.replace(m, query_asof=m.query_asof - 1), "SNAPSHOT_FIELD_DISAGREES_WITH_OWNING_OBSERVATIONS"),
                              ("wmset", dc.replace(m, timeframe_watermarks=(("H1", 100),)), "SNAPSHOT_TIMEFRAME_SET_DISAGREES"), ("wmval", dc.replace(m, timeframe_watermarks=(("H1", 99), ("H4", 9))), "SNAPSHOT_WATERMARK_DISAGREES_WITH_OWNING_RESOLUTION"),
                              ("provider", dc.replace(m, source_provider_identity="other"), "SNAPSHOT_FIELD_DISAGREES_WITH_RECORDED_OBSERVATION_FACTS"), ("vintage", dc.replace(m, data_vintage_mode=CORR), "SNAPSHOT_VINTAGE_LABEL_NOT_COMPARABLE_HELD"), ("mode", dc.replace(m, data_vintage_mode="LATEST"), "SNAPSHOT_VINTAGE_MODE_UNKNOWN")):
            self.assertEqual(self.refusal(dict(good, manifest=mm), "b-" + tag), ("NON_DELIVERY", "ROW_SNAPSHOT_MANIFEST_NOT_BOUND:" + want), tag)                                              # the manifest must bind to THIS composition
        self.assertEqual(self.refusal(dict(good, manifest="not-a-manifest"), "j"), ("NON_DELIVERY", "ROW_SNAPSHOT_MANIFEST_INVALID"))
        from stage_a.tracker.snapshot_binding import HELD_FIELDS
        self.assertIn("broker_server_time_identity", HELD_FIELDS)                                                                                               # the fields no Core record carries are HELD by the binding, never defaulted
    def test_the_held_labels_are_always_named_never_dropped(self):
        good, _ = comp(); self.assertEqual(RS_.row_snapshot_held(good, None), (RS_.H_WATERMARK, RS_.H_ROW_RELATIONS, RS_.H_FIELDS)); co, _ = comp(with_manifest=False); self.assertIn(RS_.H_NO_MANIFEST, RS_.row_snapshot_held(co, None))
        self.assertEqual(set(RS_.row_snapshot_held("junk", None)) >= {RS_.H_NO_MANIFEST, RS_.H_WATERMARK}, True)

class MLManifestHeld(MV.ViewInPath):
    test_r53_separated_child_acceptance_then_BOTH_FW_and_ML_deny_the_unknown_ancestry_feature_and_the_unrelated_BASE_delivers_to_both_before_between_after = None
    test_the_view_duties_gate_the_actual_consumption_and_an_unbound_or_failing_duty_blocks_it = None
    test_a_consumed_feature_the_view_does_not_declare_or_cannot_be_mapped_blocks = None
    test_the_consumed_ROW_must_be_one_of_the_views_declared_rows_a_same_feature_other_MV_row_and_a_legacy_row_are_not = None
    def test_ML_names_the_snapshot_held_labels_beside_a_matching_manifest_and_a_failing_manifest_blocks(self):
        go, fv, m, st, res = self.build(); good, _ = comp(); r = go(feature_view=fv, snapshot=good); self.assertEqual(r.blockers, ())
        for h in (RS_.H_WATERMARK, RS_.H_ROW_RELATIONS, RS_.H_FIELDS): self.assertIn(h, r.held)
        co, _ = comp(with_manifest=False); self.assertIn(RS_.H_NO_MANIFEST, go(feature_view=fv, snapshot=co).held)
        self.assertNotIn(RS_.H_WATERMARK, go(feature_view=fv).held)                                                                                        # no snapshot supplied: not claimed
        self.assertEqual(go(feature_view=fv, snapshot=dict(good, manifest=dc.replace(good["manifest"], utc_identity=""))).blockers, ("ROW_SNAPSHOT_MANIFEST_NOT_BOUND:SNAPSHOT_MANIFEST_FIELD_MISSING",))
        self.assertIn("TRACKER_ML_FEATURE_VIEW_NOT_SUPPLIED", go().held)                                                                                       # latent overwrite bug fixed: earlier held labels survive the health branch
    def test_a_non_required_use_without_health_keeps_EARLIER_held_labels_snapshot_and_view(self):
        go, fv, m, st, res = self.build(); good, _ = comp()
        r = go(feature_view=fv, snapshot=good, health=None, req="OPTIONAL"); self.assertIn("HEALTH_CARRIED_UPSTREAM_IMPACT_NOT_EVALUATED", r.held); self.assertIn(RS_.H_WATERMARK, r.held)                    # the health branch no longer overwrites the snapshot labels
        r2 = go(health=None, req="OPTIONAL"); self.assertIn("TRACKER_ML_FEATURE_VIEW_NOT_SUPPLIED", r2.held); self.assertIn("HEALTH_CARRIED_UPSTREAM_IMPACT_NOT_EVALUATED", r2.held)
