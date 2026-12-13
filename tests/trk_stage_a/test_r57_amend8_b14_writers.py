"""R57 amendment 8 (B14 corrective segment, Manager 13 Dec): ONE invariant across EVERY owning writer.
Required evidence cannot be narrowed or waived by omission, fallback, restart or a fresh token. SIMULATION only; no Registry, grant, award, merge or gate effect.
(1) direct and scheduler paths: reverify_manifest / reverify_pinned / reverify_accepted / run_reverification_pass / run_triggered_pass cannot overwrite a recorded failure or a durable L2 requirement (a probe success is not a Health promotion);
(2) row AND segment coverage is a durable, grow-only Core mark: a new instance, a direct all-segment recording or a rows-only registration cannot complete with narrower coverage;
(3) recovery never revives a superseded PASS or rebases evidence to a new epoch, and a used evaluation token is single-use whatever Health record is visible last;
(4) a stale-but-readable ledger cannot hide a segment the Core ever saw."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from stage_a.tracker import composition as CO, stored_values as SV, reverification as RV, reverify_scheduler as RS, row_maintenance as RM
from stage_a.tracker import l2_scope as L2S
from .test_r37_stored_values import SER, H
from .test_r57_amend6_b14_health import _Cold, ZERO
from .test_r57_amend7_b14_commit import Base

SLOTS = {"max_age": {"value": 50, "source_ref": "t"}, "max_items": {"value": 4, "source_ref": "t"}, "max_cost": {"value": 4, "source_ref": "t"}}

class DirectManifestPinned(unittest.TestCase):
    """Item 1: the manifest / pinned / scheduler writers honour a durable requirement and a recorded failure."""
    def setUp(self):
        from .test_r24_composed import core, SIMS, declared
        from stage_a.composer.expression.manifest import Manifest
        from .fixtures import momentum_manifest
        self.m = Manifest.from_dict(momentum_manifest()); self.key = "XAUUSD/H4/mom3/1"; self.c = core(); self.store = SIMS(); self.d = declared(self.m)
        self.b = {self.key: (self.m, self.d, self.store)}
    def health(self, now): return self.c.recording_health(self.key, "1", now).local_state
    def fail_recorded(self, scope="SEGMENTS"):
        self.c.require_coverage(self.key, scope); self.c.record_verification(self.key, "1", "REQUIRED", "FAIL", "PASS", 9, 50, "v", "d")
    def test_control_without_any_recorded_requirement_the_direct_and_scheduler_paths_still_promote(self):
        for name, fn in (("manifest", lambda: RV.reverify_manifest(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50)),
                         ("pinned", lambda: RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50)),
                         ("triggered", lambda: RS.run_triggered_pass(self.c, self.b, [self.key], [(self.key, "SCHEDULED")], slots=SLOTS, costs={self.key: 1}, now=10, pass_id="p-" + self.key))):
            with self.subTest(name):
                self.setUp(); fn(); self.assertEqual(self.health(11), "HEALTHY")
    def test_a_recorded_all_segment_FAIL_with_a_durable_requirement_is_not_overwritten_by_any_prototype_writer(self):
        for name, fn in (("manifest", lambda: RV.reverify_manifest(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50)),
                         ("pinned", lambda: RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50)),
                         ("triggered", lambda: RS.run_triggered_pass(self.c, self.b, [self.key], [(self.key, "SCHEDULED")], slots=SLOTS, costs={self.key: 1}, now=10, pass_id="p-" + self.key)),
                         ("due", lambda: RS.run_reverification_pass(self.c, self.b, [self.key], now=60, max_age=50))):
            with self.subTest(name):
                self.setUp(); self.fail_recorded(); out = fn(); self.assertNotEqual(self.health(11 if name != "due" else 61), "HEALTHY")
                if name in ("triggered", "due"): self.assertEqual([i.outcome for i in out if i.subject == self.key], ["PROBE_ONLY_HEALTH_HELD"])          # the probe ran; it is NOT a Health promotion
    def test_a_stored_FAIL_committed_by_another_Core_between_the_pinned_token_and_the_pinned_read_wins(self):
        RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=12, max_age=50); self.assertEqual(self.health(13), "HEALTHY")          # PINNED_NEW primed at t12
        k = RV.pinned_key(__import__("stage_a.identifiers", fromlist=["FeatureKey"]).FeatureKey(__import__("stage_a.identifiers", fromlist=["Scope"]).Scope(self.m.instrument, self.m.timeframe), self.m.feature_id, self.m.feature_version))
        entered, release, out = threading.Event(), threading.Event(), {}; real = self.store.get
        def get(key):
            if key == k and not entered.is_set(): entered.set(); release.wait(10)
            return real(key)
        self.store.get = get
        def run():
            try: out["r"] = RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=14, max_age=50)
            except Refusal as e: out["e"] = e.code
        t = threading.Thread(target=run); t.start(); self.assertTrue(entered.wait(10))
        other = TrackerCore(self.c._j, simulation=True); other.record_verification(self.key, "1", "REQUIRED", "FAIL", "PASS", 15, 50, "v", "d2")          # committed meanwhile
        release.set(); t.join(10); self.assertFalse(t.is_alive()); self.store.get = real
        self.assertEqual(out.get("e"), "VERIFICATION_SUPERSEDED", out); self.assertNotEqual(self.health(16), "HEALTHY")          # PINNED_EXISTING restored nothing

class ZeroSegmentAndScope(unittest.TestCase):
    """Item 1: a subject Composition published with an unresolved/required L2 keeps that requirement for every later direct or scheduled caller."""
    def run_case(self, resolver, applic):
        from .test_r38_composition import comp
        from .test_r37_sim_publication_path import supplied
        rig, pkg, fk, c, co, path = comp(resolver=resolver); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=applic)
        return rig, fk, c, r
    def direct(self, rig, fk, c, **kw): return RV.reverify_accepted(c, journal=rig.journals.journal(fk.namespace()), store=rig.store, feature_key=fk, now=12, max_age=50, **kw)
    def test_every_unresolved_or_required_scope_stays_required_for_direct_reverify_accepted_and_the_triggered_AcceptedBinding(self):
        mk = lambda **o: (lambda s, c, k, v: L2S.ResolvedL2Scope(**dict(dict(scope_ref=s, contract_ref=c, feature_key=k, feature_version=v, required=False, admitted=True, current=True, revoked=False), **o)))
        F = CO.L2Applicability("FOREIGN-SCOPE", "arbitrary-unresolved-contract", False)
        cases = (("missing applicability", None, None), ("resolver absent", None, F), ("resolver none", lambda *a: None, F), ("required flag", mk(), CO.L2Applicability("S", "C", True)), ("resolved required", mk(required=True), F),
                 ("candidate", mk(admitted=False), F), ("stale", mk(current=False), F), ("revoked", mk(revoked=True), F))
        for name, res, ap in cases:
            for path in ("direct", "triggered"):
                with self.subTest(case=name, path=path):
                    rig, fk, c, r = self.run_case(res, ap); self.assertIn("L2", c.required_coverage(fk.key())); self.assertNotEqual(c.recording_health(fk.key(), fk.feature_version, 13).local_state, "HEALTHY")
                    if path == "direct": self.direct(rig, fk, c)
                    else:
                        out = RS.run_triggered_pass(c, {fk.key(): RS.AcceptedBinding(rig.journals.journal(fk.namespace()), rig.store, fk)}, [fk.key()], [(fk.key(), "SCHEDULED")], slots=SLOTS, costs={fk.key(): 1}, now=12, pass_id="p")
                        self.assertEqual([i.outcome for i in out], ["PROBE_ONLY_HEALTH_HELD"])          # journal says PROBE ran; Core Health is UNKNOWN
                    self.assertNotEqual(c.recording_health(fk.key(), fk.feature_version, 13).local_state, "HEALTHY")
    def test_control_a_resolved_admitted_current_NOT_required_scope_is_a_distinct_legitimate_path(self):
        mk = lambda s, c, k, v: L2S.ResolvedL2Scope(s, c, k, v, False, True, True, False)
        rig, fk, c, r = self.run_case(mk, CO.L2Applicability("FOREIGN-SCOPE", "arbitrary-unresolved-contract", False)); self.assertEqual(c.required_coverage(fk.key()), frozenset({"L2"}))          # R57 amendment 10: the exemption is a durable fact with its applicability basis
        self.direct(rig, fk, c, l2_resolver=mk); self.assertEqual(c.recording_health(fk.key(), fk.feature_version, 13).local_state, "HEALTHY")          # renewed ONLY through a re-resolving resolver
        out = RS.run_triggered_pass(c, {fk.key(): RS.AcceptedBinding(rig.journals.journal(fk.namespace()), rig.store, fk, mk)}, [fk.key()], [(fk.key(), "SCHEDULED")], slots=SLOTS, costs={fk.key(): 1}, now=14, pass_id="p")
        self.assertEqual([i.outcome for i in out], ["VERIFIED"]); self.assertEqual(c.recording_health(fk.key(), fk.feature_version, 15).local_state, "HEALTHY")
    def test_a_later_admitted_NOT_required_completion_satisfies_an_earlier_L2_mark_but_never_a_segment_or_row_mark(self):
        from .test_r24_composed import core
        c = core(); c.require_coverage("S/1", "L2"); self.assertTrue(c._covered(c._replay(), "S/1", ("L2_NOT_REQUIRED",)))
        c.require_coverage("S/1", "SEGMENTS"); self.assertFalse(c._covered(c._replay(), "S/1", ("L2_NOT_REQUIRED",))); self.assertTrue(c._covered(c._replay(), "S/1", ("SEGMENTS",)))

class RowAndSegmentCoverage(unittest.TestCase):
    """Item 2: the minimum coverage ever required is durable across new instances and direct calls."""
    def setUp(self):
        from . import test_r53_row_l2_maintenance as RL
        self.h = RL.RowL2("test_genuine_actual_inputs_verify_every_accepted_stored_row_pending_rows_are_listed_not_counted_and_both_consumers_still_deliver"); self.h.setUp(); self.RL = RL
    def reopen(self):
        from stage_a.coordination.object_store_journal import ObjectStoreJournal
        from stage_a.tracker import sim_publication_path as SP
        from .test_r37_sim_publication_path import SPEC
        from .test_r53_row_route_delivery import _gw
        h = self.h; fk = h.o["B"][0]; rig = h.a.rig; c2 = TrackerCore(h.c._j, simulation=True); sj = ObjectStoreJournal(rig.store, "SIMPUB-%s-B" % fk.scope.instrument, "w%d" % id(object())); sj.acquire_epoch()
        co2 = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=c2, path=SP.SimulationPublicationPath(rig.store, rig.journals.journal(fk.namespace()), sj, SPEC), gateway_factory=lambda proj: _gw(proj, c2, h.a.raws["B"]))
        h.c = c2; h.o["B"] = (fk, co2) + tuple(h.o["B"][2:]); return c2, co2
    def segs_inputs(self, segs): return dict(bindings={"close": {"ref": "SRC/close", "hash": H(SER)}}, fetch=lambda ref: segs.get(ref), series_hash=H)
    def test_a_new_instance_registering_only_the_stored_route_cannot_complete_after_a_row_failure_until_a_real_repair(self):
        h = self.h; segs, S0 = h._both_routes(); orig = h.o["B"][1]._sv[h.o["B"][0].key()]; self.assertEqual([x[2] for x in h.maint(13)], ["VERIFIED"]); h.delivered("B", "w0", 0, 14)
        h.src["in1"] = 7.0; self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); h.denied("B", "w1", 0, 16)
        c2, co2 = self.reopen(); fk = h.o["B"][0]; r = co2.recover_publication(fk, stored_inputs=self.segs_inputs(segs)); h.res["B"] = r; co2.register_stored_maintenance(r)
        self.assertEqual(c2.required_coverage(fk.key()), frozenset({"ROWS", "SEGMENTS"})); h.maint(17); h.denied("B", "w2", 0, 18)          # t17 segment-only maintenance: refused, NOT delivered
        self.assertEqual(RM.verify_feature(orig)["l2"], "FAIL"); self.assertFalse(r.recovery_health_reaffirmed)
        co2.register_row_maintenance(r, h.prof(h.src)); h.maint(19); h.denied("B", "w3", 0, 20)          # both routes registered: still FAIL until a real repair
        h.src["in1"] = 2.0; self.assertEqual([x[2] for x in h.maint(21)], ["VERIFIED"]); h.delivered("B", "w4", 0, 22)          # negative control: the genuine repair restores
    def test_the_inverse_a_failed_segment_then_a_cold_rows_only_registration_cannot_complete(self):
        h = self.h; segs, S0 = h._both_routes(); self.assertEqual([x[2] for x in h.maint(13)], ["VERIFIED"]); h.delivered("B", "w0", 0, 14)
        segs["SRC/close"] = S0[:-1] + [-1]; self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); h.denied("B", "w1", 0, 16)
        c2, co2 = self.reopen(); fk = h.o["B"][0]; r = co2.recover_publication(fk); h.res["B"] = r; b = h.reg(rows_only=True); self.assertIsNone(b.segments)          # cold, no inputs, rows only (explicitly: the default fixture registers both routes)
        h.maint(17); h.denied("B", "w2", 0, 18)
        segs["SRC/close"] = list(S0); r2 = co2.recover_publication(fk, stored_inputs=self.segs_inputs(segs)); h.res["B"] = r2; co2.register_stored_maintenance(r2); h.reg(); self.assertEqual([x[2] for x in h.maint(19)], ["VERIFIED"]); h.delivered("B", "w3", 0, 20)
    def test_a_fresh_segment_only_recovery_during_a_paused_FAILING_row_cannot_reaffirm_the_prior_combined_PASS(self):
        h = self.h; segs, S0 = h._both_routes(); fk = h.o["B"][0]; p = h.prof(h.src); orig = p["resolve_inputs"]; armed, entered, release = [False], threading.Event(), threading.Event()
        def paused(d):
            if armed[0] and not entered.is_set(): entered.set(); release.wait(10)
            return orig(d)
        p["resolve_inputs"] = paused; h.reg(p); self.assertEqual([x[2] for x in h.maint(13)], ["VERIFIED"]); h.delivered("B", "w0", 0, 14)
        h.src["in1"] = 7.0; armed[0] = True; out = {}; co = h.o["B"][1]
        t = threading.Thread(target=lambda: out.setdefault("m", h.maint(15))); t.start(); self.assertTrue(entered.wait(10))
        c2, co2 = self.reopen(); r = co2.recover_publication(fk, stored_inputs=self.segs_inputs(segs)); h.res["B"] = r          # fresh segment-only recovery while the failing row evaluation is paused
        self.assertEqual(r.recovery_verification["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED"); self.assertFalse(r.recovery_health_reaffirmed); h.denied("B", "w1", 0, 15)          # no interim success exists ...
        release.set(); t.join(10); self.assertFalse(t.is_alive()); self.assertEqual([x[2] for x in out["m"]], ["RECORDED_NOT_PASS"]); h.denied("B", "w2", 0, 16)          # ... so none can replay after the FAIL
    def test_a_direct_all_segment_recording_alone_cannot_complete_a_subject_that_requires_rows(self):
        h = self.h; segs, S0 = h._both_routes(); fk = h.o["B"][0]; self.assertEqual([x[2] for x in h.maint(13)], ["VERIFIED"]); h.src["in1"] = 7.0; h.maint(15); h.denied("B", "w1", 0, 16)
        b = h.o["B"][1]._sv[fk.key()].segments
        with self.assertRaises(Refusal) as e: SV.record_stored_value_maintenance_all(h.c, journal=b.journal, store=b.store, feature_key=b.feature_key, fetch=b.fetch, series_hash=b.series_hash, now=17, max_age=50)
        self.assertEqual(e.exception.code, "COVERAGE_NARROWER_THAN_REQUIRED"); h.denied("B", "w2", 0, 18)
    def test_coverage_marks_are_grow_only_and_idempotent_and_a_non_promoting_record_is_never_refused(self):
        from .test_r24_composed import core
        c = core(); c.require_coverage("S/1", "ROWS"); c.require_coverage("S/1", "ROWS"); self.assertEqual(c.required_coverage("S/1"), frozenset({"ROWS"}))
        c.record_verification("S/1", "1", "REQUIRED", "FAIL", "PASS", 5, 50, "v", "d"); c.record_verification("S/1", "1", "REQUIRED", "UNAVAILABLE", "PASS", 6, 50, "v", "d2")          # never held back
        with self.assertRaises(Refusal): c.require_coverage("S/1", "NOPE")
        with self.assertRaises(Refusal) as e: c.record_verification("S/1", "1", "REQUIRED", "PASS", "PASS", 7, 50, "v", "d3")
        self.assertEqual(e.exception.code, "COVERAGE_NARROWER_THAN_REQUIRED"); c.record_verification("S/1", "1", "REQUIRED", "PASS", "PASS", 8, 50, "v", "d4", covers=("ROWS",))

class RecoveryAndToken(Base, unittest.TestCase):
    """Item 3."""
    def test_recovery_never_rebases_old_evidence_to_a_new_epoch_or_revives_a_superseded_PASS(self):
        key = self.fkB.key(); c2, co = self.reopen(); self.assertEqual(self.health(c2, 13), "HEALTHY"); c2.advance_epoch(key, 100)
        r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=lambda ref: list(self.base_series), series_hash=H)); self.assertEqual(r.recovery_verification["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")
        self.assertFalse(r.recovery_health_reaffirmed); self.assertNotEqual(self.health(c2, 14), "HEALTHY"); self.blocked(co, r, c2, "e", 14)
    def test_control_a_recovery_with_no_epoch_change_still_reaffirms_the_same_evidence(self):
        c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=lambda ref: list(self.base_series), series_hash=H)); self.assertTrue(r.recovery_health_reaffirmed); self.assertEqual(self.health(c2, 14), "HEALTHY")
    def test_a_used_token_stays_used_after_a_late_OLDER_non_promoting_record_and_a_legitimate_newer_completion_still_works(self):
        from .test_r24_composed import core
        c = core(); k = "S/1"; t10 = c.request_reverification(k, "SCHEDULED"); t11 = c.request_reverification(k, "SCHEDULED")
        c.record_verification(k, "1", "REQUIRED", "PASS", "PASS", 5, 50, "v", "p11", token=t11); self.assertEqual(c.recording_health(k, "1", 6).local_state, "HEALTHY")
        with self.assertRaises(Refusal) as e: c.record_verification(k, "1", "REQUIRED", "PASS", "PASS", 7, 50, "v", "p11b", token=t11)
        self.assertEqual(e.exception.code, "VERIFICATION_SUPERSEDED")          # the used token already refuses a second PASS ...
        c.record_verification(k, "1", "REQUIRED", "UNAVAILABLE", "PASS", 8, 50, "v", "u10", token=t10)          # ... and a late OLDER UNAVAILABLE must not make it reusable
        with self.assertRaises(Refusal) as e: c.record_verification(k, "1", "REQUIRED", "PASS", "PASS", 9, 50, "v", "p11c", token=t11)
        self.assertEqual(e.exception.code, "VERIFICATION_SUPERSEDED")
        t12 = c.request_reverification(k, "SCHEDULED"); c.record_verification(k, "1", "REQUIRED", "PASS", "PASS", 10, 50, "v", "p12", token=t12); self.assertEqual(c.recording_health(k, "1", 11).local_state, "HEALTHY")          # legitimate newer completion

class CoreReaffirmGuards(unittest.TestCase):
    """Item 3 at the Core: reaffirmation never revives superseded evidence."""
    def setUp(self):
        from .test_r24_composed import core
        self.c = core(); self.k = "S/1"; self.c.record_verification(self.k, "1", "REQUIRED", "PASS", "PASS", 5, 50, "v", "p0")
    def test_control_an_unchanged_prior_PASS_is_reaffirmed_and_consumes_its_token(self):
        t = self.c.request_reverification(self.k, "SCHEDULED"); self.assertTrue(self.c.reaffirm_health(self.k, t)); self.assertEqual(self.c.recording_health(self.k, "1", 6).local_state, "HEALTHY")
        self.assertFalse(self.c.reaffirm_health(self.k, t))          # single use
    def test_a_quarantine_and_reactivation_after_the_prior_PASS_means_it_cannot_be_reaffirmed(self):
        self.c.quarantine(self.k, "r"); self.c.clear_reason(self.k, "r", "certifier", "creator"); self.c.reactivate(self.k); t = self.c.request_reverification(self.k, "SCHEDULED")
        self.assertFalse(self.c.reaffirm_health(self.k, t)); self.assertNotEqual(self.c.recording_health(self.k, "1", 6).local_state, "HEALTHY")
    def test_a_prior_PASS_recorded_with_narrower_coverage_than_is_now_required_cannot_be_reaffirmed_even_by_a_covering_observation(self):
        self.c.require_coverage(self.k, "SEGMENTS"); t = self.c.request_reverification(self.k, "SCHEDULED")
        self.assertFalse(self.c.reaffirm_health(self.k, t, covers=("SEGMENTS",))); self.assertNotEqual(self.c.recording_health(self.k, "1", 6).local_state, "HEALTHY")
    def test_an_ancestor_epoch_advance_blocks_reaffirmation_of_the_dependent(self):
        self.c.declare_dependency(self.k, "U/1"); self.c.record_verification(self.k, "1", "REQUIRED", "PASS", "PASS", 6, 50, "v", "p1"); self.c.advance_epoch("U/1", 100); t = self.c.request_reverification(self.k, "SCHEDULED")
        self.assertFalse(self.c.reaffirm_health(self.k, t))

class StoreOnlyScope(Base, unittest.TestCase):
    """The store-level scope (listing + ledger) still protects a subject the CURRENT Core has no mark for (a fresh Core on another journal; nothing inferred from empty storage, nothing assumed from the Core alone)."""
    def fresh_core(self):
        from .test_r24_composed import core
        return core()
    def test_a_fresh_Core_without_any_mark_still_holds_when_the_store_lists_or_cannot_read_the_scope(self):
        c = self.fresh_core(); self.assertFalse(c.required_coverage(self.fkB.key()))
        RV.reverify_accepted(c, journal=self.jr(), store=self.rig.store, feature_key=self.fkB, now=12, max_age=50); self.assertNotEqual(c.recording_health(self.fkB.key(), self.fkB.feature_version, 13).local_state, "HEALTHY")          # stored scope exists: held
        c2 = self.fresh_core(); lk = next(k for k in self.rig.store._i._d if k.endswith(SV.ledger_key(self.mh()))); d, e = self.rig.store._i._d[lk]; self.rig.store._i._d[lk] = (b"not json", e)          # unreadable ledger = UNKNOWN scope
        try:
            RV.reverify_accepted(c2, journal=self.jr(), store=self.rig.store, feature_key=self.fkB, now=12, max_age=50); self.assertNotEqual(c2.recording_health(self.fkB.key(), self.fkB.feature_version, 13).local_state, "HEALTHY")
            self.assertTrue(RV.prototype_held(c2, self.fkB.key(), self.rig.store, self.mh()))
        finally: self.rig.store._i._d[lk] = (d, e)
    def test_the_ledger_alone_names_a_failed_segment_the_listing_hides_with_no_Core_anchor(self):
        b2, k2 = self.seg2(); self.zero_last(k2); store = self.rig.store; real = store.list_prefix; store.list_prefix = lambda p: [x for x in real(p) if x != k2]
        try: self.assertEqual(SV.verify_all_stored_segments(fetch=self.fetcher(self.segs()), **self.kw())["overall"], "FAIL")
        finally: store.list_prefix = real

class AcceptTimeMarksThePersistedBasis(Base, unittest.TestCase):
    def test_the_accept_time_stored_record_marks_SEGMENTS_and_the_supplied_segment_writer_claims_only_segments(self):
        self.assertEqual(self.c.required_coverage(self.fkB.key()), frozenset({"SEGMENTS"}))          # R57 amendment 9: the accepted/persisted basis already requires its segments (amendment 8 left this unmarked: the named limit is closed)
        self.assertTrue(self.c.known_scope_keys(self.fkB.key()))          # but the Core already holds the keys it observed
        SV.record_stored_value_maintenance(self.c, bindings=self.good_binding(), fetch=self.fetcher(self.segs()), now=14, max_age=50, **self.kw()); self.assertEqual(self.c.required_coverage(self.fkB.key()), frozenset({"SEGMENTS"}))
        self.c.require_coverage(self.fkB.key(), "ROWS")
        with self.assertRaises(Refusal) as e: SV.record_stored_value_maintenance(self.c, bindings=self.good_binding(), fetch=self.fetcher(self.segs()), now=15, max_age=50, **self.kw())
        self.assertEqual(e.exception.code, "COVERAGE_NARROWER_THAN_REQUIRED")

class StaleLedger(Base, unittest.TestCase):
    """Item 4: the Core's own record of keys it ever saw is the freshness anchor; a stale-but-readable ledger cannot hide them."""
    def test_a_stale_ledger_with_a_hidden_listing_cannot_make_a_failed_second_segment_VERIFIED_or_HEALTHY(self):
        store = self.rig.store; mh = self.mh(); lk = SV.ledger_key(mh); old = store.get(lk)          # a good ledger (one key) with its OLD etag
        b2, k2 = self.seg2(); segs = self.segs(); key = self.fkB.key()
        self.assertEqual(SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(segs), now=13, max_age=50, **self.kw())["l2"], "PASS")
        self.zero_last(k2); self.assertEqual(SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(segs), now=15, max_age=50, **self.kw())["l2"], "FAIL")
        self.assertIn(k2, self.c.known_scope_keys(key)); real_get, real_list = store.get, store.list_prefix
        store.get = lambda k: old if k == lk else real_get(k); store.list_prefix = lambda p: [x for x in real_list(p) if x != k2]
        try:
            self.assertEqual(SV.verify_all_stored_segments(fetch=self.fetcher(segs), anchor=self.c.known_scope_keys(key), **self.kw())["overall"], "FAIL")
            c2, co = self.reopen(writer="ws"); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=self.fetcher(segs), series_hash=H)); self.assertFalse(r.recovery_verification["overall"].startswith("VERIFIED")); self.assertNotEqual(self.health(c2, 16), "HEALTHY")
            RV.reverify_accepted(c2, journal=self.jr(), store=store, feature_key=self.fkB, now=17, max_age=50); self.assertNotEqual(self.health(c2, 18), "HEALTHY"); self.blocked(co, r, c2, "s", 18)
        finally: store.get, store.list_prefix = real_get, real_list
        c3, co3 = self.reopen(writer="wf"); r3 = co3.recover_publication(self.fkB); self.assertNotEqual(self.health(c3, 19), "HEALTHY")          # the current ledger with an identical listing denies as well
    def test_a_lost_ledger_with_a_core_known_key_is_HELD_not_VERIFIED_and_the_control_without_staleness_verifies(self):
        key = self.fkB.key(); segs = self.segs(); b2, k2 = self.seg2(); SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(segs), now=13, max_age=50, **self.kw())
        v = SV.verify_all_stored_segments(fetch=self.fetcher(segs), anchor=self.c.known_scope_keys(key), **self.kw()); self.assertEqual(v["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")          # control
        store = self.rig.store; lk = SV.ledger_key(self.mh()); real_list = store.list_prefix; store.list_prefix = lambda p: []
        for k in [k for k in store._i._d if SV.LEDGER_PREFIX in k]: store._i._d.pop(k)
        try: v = SV.verify_all_stored_segments(fetch=self.fetcher(segs), anchor=self.c.known_scope_keys(key), **self.kw()); self.assertEqual((v["overall"], v["reason"]), ("UNAVAILABLE", "STORED_VALUES_LEDGER_STALE_HELD"))
        finally: store.list_prefix = real_list

class FinalStoreRecovery(unittest.TestCase):
    """Item 5 (R50 mutant 21): BOTH `fs.recover()` sites in Composition are load-bearing. A final resolution (denied FW, excluded ML) recorded BEFORE `publish_accepted_row` must survive the publication and the Gateway rebuild: the retry of the SAME ids returns the prior denial and fresh ids deliver."""
    def setUp(self):
        from .test_r53_row_route_delivery import RowRoute
        self.h = RowRoute("test_accepted_but_unpublished_is_not_delivered_and_an_unaccepted_row_cannot_be_published"); self.h.setUp()
    def run_flow(self, rerecover=False):
        from stage_a.gateway import contracts as G
        from stage_a.tracker import row_publication as RP
        from .test_r53_row_route_delivery import code, acc, RH, R, T
        h = self.h; fk, co = h.o["B"][0], h.o["B"][1]; res = co.recover_publication(fk); rp = RP.RowPublication(co._path, h.a.rig.journals, h.rows, T, h.a.rig.store); h0 = h.chain["B"][0][1].row_hash
        kws = dict(sequence=1, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol"))
        fw0, ml0 = h.both("B", res, 0, 0, "p"); self.assertEqual(code(fw0), "NON_DELIVERY"); self.assertFalse(ml0.included)          # finalized DENIED before publication
        if rerecover:          # a COLD restart: new Core + new Composition + new Gateway over the same journals and finals, then recover_publication (site: recover_publication)
            from stage_a.coordination.object_store_journal import ObjectStoreJournal
            from stage_a.tracker import sim_publication_path as SP
            from .test_r37_sim_publication_path import SPEC
            from .test_r53_row_route_delivery import _gw
            rig = h.a.rig; c2 = TrackerCore(h.c._j, simulation=True); sj = ObjectStoreJournal(rig.store, "SIMPUB-%s-B" % fk.scope.instrument, "wr"); sj.acquire_epoch()
            co = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=c2, path=SP.SimulationPublicationPath(rig.store, rig.journals.journal(fk.namespace()), sj, SPEC), gateway_factory=lambda proj: _gw(proj, c2, h.a.raws["B"]))
            h.o["B"] = (fk, co) + tuple(h.o["B"][2:]); res = co.recover_publication(fk); rp = RP.RowPublication(co._path, h.a.rig.journals, h.rows, T, h.a.rig.store)
        out = {}
        if rerecover:          # the SAME finals retried straight after the cold recovery, BEFORE any publication rebuilds the Gateway again
            try: fwr, mlr = h.both("B", res, 0, 0, "p"); out["pre_retry"] = (code(fwr), mlr.included)
            except Exception as e: out["pre_retry"] = type(e).__name__
        acc(h.acc, h0); co.publish_accepted_row(res, rp, h0, "SIM_CUR", **kws)
        fw1, ml1 = h.both("B", res, 0, 0, "p"); out["retry_fw"] = code(fw1); out["retry_ml"] = ml1.included          # the SAME finals retried
        fw2, ml2 = h.both("B", res, 0, 0, "q"); out["fresh_fw"] = isinstance(fw2(), G.Binding); out["fresh_ml"] = ml2.included          # fresh ids
        return out
    def test_the_prior_denial_survives_publication_and_fresh_ids_deliver(self):
        self.assertEqual(self.run_flow(), {"retry_fw": "NON_DELIVERY", "retry_ml": False, "fresh_fw": True, "fresh_ml": True})
    def test_a_second_recovery_alone_keeps_the_prior_denial_and_fresh_ids_deliver(self):
        self.assertEqual(self.run_flow(rerecover=True), {"pre_retry": ("NON_DELIVERY", False), "retry_fw": "NON_DELIVERY", "retry_ml": False, "fresh_fw": True, "fresh_ml": True})
    def test_the_publish_accepted_row_recovery_is_load_bearing_and_the_recover_publication_site_is_reported_as_unobservable(self):
        src = open(CO.__file__).read(); needle = 'if fs is not None and hasattr(fs, "recover"): fs.recover()'; self.assertEqual(src.count(needle), 2)
        import importlib, sys, types
        clean0 = self.run_flow(); self.setUp(); clean1 = self.run_flow(rerecover=True)
        for site in (0, 1):
            clean = (clean0, clean1)[site]
            with self.subTest(site=site):
                parts = src.split(needle); mutated = needle.replace("fs.recover()", "pass").join([parts[0], parts[1]]) if False else parts[0] + (needle.replace("fs.recover()", "pass") if site == 0 else needle) + parts[1] + (needle if site == 0 else needle.replace("fs.recover()", "pass")) + parts[2]
                mod = types.ModuleType(CO.__name__ + "_mut%d" % site); mod.__package__ = CO.__package__; mod.__file__ = CO.__file__; exec(compile(mutated, CO.__file__, "exec"), mod.__dict__)
                from unittest import mock
                self.setUp()
                with mock.patch.object(CO.Composition, "publish_accepted_row", mod.Composition.publish_accepted_row), mock.patch.object(CO.Composition, "recover_publication", mod.Composition.recover_publication):
                    try: got = self.run_flow(rerecover=bool(site))
                    except Exception as e: got = type(e).__name__
                if site == 0: self.assertNotEqual(got, clean, "removing the publish_accepted_row recovery must change the outcome")          # KILLED: the recovered identities are lost and the ML retry no longer returns the prior exclusion
                else: self.assertEqual(got, clean)          # HONEST LIMIT of THIS file: the recover_publication site is not observable through this flow (a freshly built Gateway already reads the durable finals). The r50 sweep mutant for that site IS killed by other suites (test_r53_real_assembly_base / test_r57_amend7_b14_commit); this assertion only records that this flow alone does not prove it.

if __name__ == "__main__": unittest.main()
