"""R78-3: conformance CONTROLS for the C1 decision material (DESIGN ONLY: nothing in stage_a changed; no universal trigger, no default/runtime policy change, no exemption authority, no adoption, no migration, no historical rewrite). They execute what the CURRENT code does, so the design's ordering, crash, cross-instance, mixed-scope and revocation requirements rest on observed behaviour, over CURRENT (R74/R75) rows on both routes with a TRUE restart (fresh Core, journal epoch, Composition, Gateway, recover_publication with the owning stored inputs).
(1) `require_coverage(key, "ROWS")` ALONE is not a hold: health stays HEALTHY and new FW/ML windows deliver (Manager-confirmed, reproduced). (2) `request_reverification(key, "ROW_PUBLISHED")` is what holds (UNKNOWN; both consumers deny) until a successful maintenance restores. (3) The normal caller writes the REQUEST first (record_row_maintenance -> _block_during_evaluation, then require_coverage). OBSERVED: a crash after only the request is healed by the SEGMENTS-only recovery (a window), while a crash after only the requirement is HELD by recovery (SEGMENTS cannot answer ROWS) - so C1 must make the REQUIREMENT durable first and the request second. (4) A fresh Core instance reads both durably. (5) The Core subject key is scope/feature_id/feature_version (no materialization), coverage is grow-only, and an L2_NOT_REQUIRED claim does not answer ROWS: one required materialization requires the whole subject and a per-materialization exemption has no representation today. (6) Revocation = a durable request before new use; held until verified."""
import unittest
from stage_a.core.tracker_core import TrackerCore
from . import test_r76_upgrade_timing as TT

class C1:
    def core(self): return self.o["B"][1]._core
    def key(self): return self.o["B"][0].key()
    def prepared(self):
        """true restart, SEGMENTS-only health reaffirmed, row binding registered, nothing maintained yet"""
        co2, res = self.restart(); self.assertTrue(res.recovery_health_reaffirmed); self.register(); return self.core(), self.key()
    def test_1_the_requirement_alone_is_not_a_hold(self):
        c, k = self.prepared(); self.delivered("B", "p0", 0, 14); c.require_coverage(k, "ROWS")
        self.assertIn("ROWS", c.required_coverage(k)); self.delivered("B", "p1", 0, 15); self.delivered("B", "p2", 1, 15)                    # still HEALTHY: new FW Binding and ML inclusion
    def test_2_the_request_is_the_hold_and_a_successful_maintenance_restores(self):
        c, k = self.prepared(); c.require_coverage(k, "ROWS"); c.request_reverification(k, "ROW_PUBLISHED")
        self.denied("B", "q0", 0, 15); self.denied("B", "q1", 1, 15); self.assertEqual([x[2] for x in self.maint(16)], ["VERIFIED"]); self.delivered("B", "q2", 0, 17); self.delivered("B", "q3", 1, 17)
    def test_3_a_crash_after_only_the_request_is_healed_by_segments_only_recovery_leaving_a_window(self):
        c, k = self.prepared(); c.request_reverification(k, "ROW_PUBLISHED")                                                            # crash HERE (request written, requirement not)
        self.restart(); self.assertNotIn("ROWS", self.core().required_coverage(k)); self.assertFalse(self.core().awaiting(k))            # recovery re-verified SEGMENTS and recorded Health newer than the request
        self.delivered("B", "r0", 0, 15); self.delivered("B", "r1", 1, 15)                                                              # OBSERVED: the request did not survive recovery; new windows deliver (the normal caller writes the request FIRST)
    def test_3b_a_crash_after_only_the_requirement_is_held_by_recovery_because_segments_cannot_answer_rows(self):
        c, k = self.prepared(); c.require_coverage(k, "ROWS")                                                                           # crash HERE (requirement written, request not)
        self.restart(); self.assertIn("ROWS", self.core().required_coverage(k)); self.assertTrue(self.core().awaiting(k)); self.denied("B", "s0", 0, 15); self.denied("B", "s1", 1, 15)      # held across the restart
        self.register(); self.assertEqual([x[2] for x in self.maint(16)], ["VERIFIED"]); self.delivered("B", "s2", 0, 17)
    def test_4_a_fresh_core_instance_reads_the_durable_state_without_any_composition(self):
        c, k = self.prepared(); c.request_reverification(k, "ROW_PUBLISHED"); c.require_coverage(k, "ROWS")
        other = TrackerCore(c._j, simulation=True); self.assertEqual((other.required_coverage(k), other.awaiting(k)), (frozenset({"SEGMENTS", "ROWS"}) if "SEGMENTS" in other.required_coverage(k) else frozenset({"ROWS"}), True))
        self.assertEqual(other.required_coverage(k), c.required_coverage(k))
    def test_5_one_subject_key_per_feature_version_and_scope_grow_only_coverage_and_no_rows_exemption_claim(self):
        c, k = self.prepared(); fk = self.o["B"][0]; self.assertEqual(k, "%s/%s/%s" % (fk.scope.key(), fk.feature_id, fk.feature_version))      # no materialization component
        c.require_coverage(k, "ROWS"); c.require_coverage(k, "ROWS"); self.assertIn("ROWS", c.required_coverage(k))                      # idempotent, durable, no removal path
        st = {"cov": {k: {"ROWS"}}}
        self.assertFalse(TrackerCore._covered(st, k, ("L2_NOT_REQUIRED",))); self.assertFalse(TrackerCore._covered(st, k, ("SEGMENTS",))); self.assertTrue(TrackerCore._covered(st, k, ("ROWS",)))      # neither the L2 exemption claim nor SEGMENTS answers ROWS
        self.assertFalse(hasattr(c, "waive_coverage") or hasattr(c, "remove_coverage"))
    def test_6_revocation_before_new_use_is_a_durable_request_held_until_verified(self):
        c, k = self.prepared(); self.register(); self.assertEqual([x[2] for x in self.maint(15)], ["VERIFIED"]); self.delivered("B", "t0", 0, 16)
        c.request_reverification(k, "ROW_PUBLISHED"); self.denied("B", "t1", 0, 17); self.denied("B", "t2", 1, 17)                          # the revocation analogue: no new use until re-verified
        self.assertEqual([x[2] for x in self.maint(18)], ["VERIFIED"]); self.delivered("B", "t3", 0, 19)

def _mk(name, base):
    cls = type(name, (C1, base), {})
    for n in [n for n in dir(base) if n.startswith("test_")]: setattr(cls, n, None)
    for n, f in C1.__dict__.items():
        if n.startswith("test_"): setattr(cls, n, f)
    return cls
C1Legacy = _mk("C1Legacy", TT.TwinLegacy); C1Typed = _mk("C1Typed", TT.TwinTyped)
