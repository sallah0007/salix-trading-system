"""R57 amendment 10 (B14 corrective pass, Manager 13 Dec 09:29): SIMULATION only, synthetic, no production atomicity claimed, no cadence invented.
(1) an admitted NOT-REQUIRED L2 scope is a DURABLE fact with its applicability basis; every fresh promotion (scheduler, direct, pinned, manifest) must RE-RESOLVE that exact scope through a supplied resolver or the subject is held;
(2) every outcome the Core can read as HEALTHY (including a governed NOT_APPLICABLE with L2 UNAVAILABLE) is a promotion for the coverage and token guards;
(3) a row-publication crash between the side-journal commit and the rest of the method can never leave an earlier verdict standing over the expanded population;
(4) the sidecar AUTHENTICATOR must read the store the rows are attributed from."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from stage_a.gateway import contracts as G
from stage_a.tracker import composition as CO, reverification as RV, reverify_scheduler as RS, row_maintenance as RM, stored_values as SV, l2_scope as L2S
from . import test_r38_composition as T38
from . import test_r57_amend9_b14_population as _P
from . import test_r57_amend8_b14_writers as _W
from .test_r38_composition import comp, AP, F, I, W, T, R, _entry, supplied
SLOTS = {n: {"value": v, "source_ref": "TEST"} for n, v in (("max_age", 50), ("max_items", 8), ("max_cost", 8))}
def mk(**o): return lambda s, c, k, v: L2S.ResolvedL2Scope(**dict(dict(scope_ref=s, contract_ref=c, feature_key=k, feature_version=v, required=False, admitted=True, current=True, revoked=False), **o))

class FreshRenewalReResolvesApplicability(unittest.TestCase):
    """Item 1. Accept under an exact admitted NOT-REQUIRED scope at t10 (max_age 50); the resolver is then changed; renewals at t70."""
    def setUp(self):
        self.calls = []; self.mode = [mk()]
        def resolver(*a): self.calls.append(a); return self.mode[0](*a)
        self.resolver = resolver
        rig, pkg, fk, c, co, path = comp(resolver=resolver); self.rig, self.fk, self.c, self.co = rig, fk, c, co; self.key = fk.key()
        self.r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP); self.accept_calls = len(self.calls)
        c.declare_ancestry_complete(self.key, "src"); self.b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(self.key, self.b1, "assoc"); self.e = _entry(fid=F, ver=fk.feature_version)
    def deliver(self, n, now, event=80):
        try: self.co.deliver("fw" + n, W("W" + n), self.e, I, I, 3, event, self.r, binding=self.b1, now=now, ref=R("hl" + n), resolved_at=now - 1, tables=T); return "DELIVERED"
        except Refusal as x: return x.code
    def health(self, now, c=None): return (c or self.c).recording_health(self.key, self.fk.feature_version, now).local_state
    def binding(self, resolver): return {self.key: RS.AcceptedBinding(self.rig.journals.journal(self.fk.namespace()), self.rig.store, self.fk, resolver)}
    def renew(self, resolver, now=70, pid="p"): return RS.run_triggered_pass(self.c, self.binding(resolver), [self.key], [(self.key, "SCHEDULED")], slots=SLOTS, costs={self.key: 1}, now=now, pass_id=pid)
    def test_a_resolved_exact_scope_renews_and_delivers_and_the_resolver_is_called_again_at_the_renewal(self):
        self.assertEqual(self.deliver("a", 12, 20), "DELIVERED"); n0 = len(self.calls)
        self.assertNotEqual(self.health(65), "HEALTHY"); self.assertNotEqual(self.deliver("b", 65, 70), "DELIVERED")          # expired at t65
        out = self.renew(self.resolver); self.assertEqual([i.outcome for i in out], ["VERIFIED"]); self.assertGreater(len(self.calls), n0)          # re-resolved AT the renewal
        self.assertEqual(self.deliver("c", 71, 80), "DELIVERED")
    def test_a_changed_resolver_denies_the_renewal_for_every_non_exempting_state_and_nothing_is_recorded(self):
        variants = {"revoked": mk(revoked=True), "stale": mk(current=False), "required": mk(required=True), "not_admitted": mk(admitted=False), "foreign": lambda s, c, k, v: L2S.ResolvedL2Scope(s, c, "other/key", v, False, True, True, False), "none": lambda *a: None, "raises": lambda *a: (_ for _ in ()).throw(Refusal("x", code="X"))}
        for name, v in variants.items():
            with self.subTest(name):
                self.setUp(); self.mode[0] = v          # the resolver changes AFTER a valid accept (the initial publication was judged at accept)
                out = self.renew(self.resolver); self.assertEqual([i.outcome for i in out], ["PROBE_ONLY_HEALTH_HELD"]); self.assertNotEqual(self.health(71), "HEALTHY"); self.assertNotEqual(self.deliver("c", 71, 80), "DELIVERED")
                cold = TrackerCore(self.c._j, simulation=True); self.assertNotEqual(self.health(66, cold), "HEALTHY")          # restart: the same journal says the same
    def test_a_fresh_initial_publication_under_each_non_exempting_resolver_never_delivers(self):
        for name, v in {"revoked": mk(revoked=True), "stale": mk(current=False), "required": mk(required=True), "not_admitted": mk(admitted=False)}.items():
            with self.subTest(name):
                rig, pkg, fk, c, co, path = comp(resolver=v); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
                self.assertNotEqual(c.recording_health(fk.key(), fk.feature_version, 12).local_state, "HEALTHY")
    def test_the_binding_without_a_resolver_cannot_renew_and_neither_can_a_direct_or_pinned_caller(self):
        out = self.renew(None); self.assertEqual([i.outcome for i in out], ["PROBE_ONLY_HEALTH_HELD"]); self.assertNotEqual(self.health(71), "HEALTHY")
        self.setUp(); RV.reverify_accepted(self.c, journal=self.rig.journals.journal(self.fk.namespace()), store=self.rig.store, feature_key=self.fk, now=70, max_age=50); self.assertNotEqual(self.health(71), "HEALTHY")          # the exposed direct path
        self.setUp(); RV.reverify_accepted(self.c, journal=self.rig.journals.journal(self.fk.namespace()), store=self.rig.store, feature_key=self.fk, now=70, max_age=50, l2_resolver=self.resolver); self.assertEqual(self.health(71), "HEALTHY")          # control: the re-resolving direct path renews
    def test_the_refs_a_renewal_resolves_come_from_the_durable_basis_not_from_the_caller(self):
        seen = []; real = self.resolver
        def spy(s, c, k, v): seen.append((s, c)); return real(s, c, k, v)
        self.renew(spy); self.assertEqual(set(seen), {(AP.scope_ref, AP.contract_ref)}); self.assertEqual(self.c.l2_basis(self.key), (AP.scope_ref, AP.contract_ref))
    def test_the_core_refuses_an_exemption_claim_without_or_against_the_durable_basis_and_never_replaces_the_basis(self):
        with self.assertRaises(Refusal) as e: self.c.record_verification(self.key, self.fk.feature_version, "REQUIRED", "PASS", "PASS", 70, 50, "v", "d", covers=("L2_NOT_REQUIRED",))
        self.assertEqual(e.exception.code, "L2_NOT_REQUIRED_BASIS_MISSING_OR_MISMATCH")
        with self.assertRaises(Refusal) as e: self.c.record_verification(self.key, self.fk.feature_version, "REQUIRED", "PASS", "PASS", 70, 50, "v", "d", covers=("L2_NOT_REQUIRED",), l2_basis=("OTHER", "SCOPE"))
        self.assertEqual(e.exception.code, "L2_NOT_REQUIRED_BASIS_MISSING_OR_MISMATCH")
        with self.assertRaises(Refusal) as e: self.c.note_l2_basis(self.key, "OTHER", "SCOPE")
        self.assertEqual(e.exception.code, "L2_BASIS_CHANGE_REFUSED"); self.assertEqual(self.c.l2_basis(self.key), (AP.scope_ref, AP.contract_ref))
    def test_a_subject_with_another_durable_requirement_or_a_persisted_stored_scope_is_never_renewed_through_the_exemption(self):
        self.c.require_coverage(self.key, "ROWS"); out = self.renew(self.resolver); self.assertEqual([i.outcome for i in out], ["PROBE_ONLY_HEALTH_HELD"]); self.assertNotEqual(self.health(71), "HEALTHY")
        self.setUp(); j = self.rig.journals.journal(self.fk.namespace()); SV.persist_stored_values(journal=j, store=self.rig.store, feature_key=self.fk, bindings={"close": {"ref": "SRC/close", "hash": T38.H(T38.SER)}}, fetch=lambda ref: list(T38.SER), series_hash=T38.H)          # a stored scope now EXISTS in the store (the Core has not yet seen its keys)
        out = self.renew(self.resolver, pid="p2"); self.assertEqual([i.outcome for i in out], ["PROBE_ONLY_HEALTH_HELD"]); self.assertNotEqual(self.health(71), "HEALTHY")
    def test_a_subject_with_stored_segments_is_never_renewed_through_the_exemption(self):
        self.c.note_scope_keys(self.key, ["k1"]); out = self.renew(self.resolver); self.assertEqual([i.outcome for i in out], ["PROBE_ONLY_HEALTH_HELD"]); self.assertNotEqual(self.health(71), "HEALTHY")

class PinnedAndManifestWritersReResolve(unittest.TestCase):
    """Item 1, the other fresh writers: the pinned / manifest paths and the scheduler's manifest binding carry the resolver (a 4th tuple member) and renew an exempt subject only through a re-resolved admitted scope."""
    setUp = _W.DirectManifestPinned.setUp; health = _W.DirectManifestPinned.health
    def exempt(self, scope=("S", "C")):
        self.c.require_coverage(self.key, "L2"); self.c.note_l2_basis(self.key, *scope)
    def test_every_fresh_prototype_writer_holds_without_a_resolver_or_with_a_non_exempting_one_and_renews_with_an_exempting_one(self):
        cases = {"none": (None, False), "revoked": (mk(revoked=True), False), "required": (mk(required=True), False), "admitted": (mk(), True)}
        writers = {"pinned": lambda r: RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50, l2_resolver=r),
                   "manifest": lambda r: RV.reverify_manifest(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50, l2_resolver=r),
                   "scheduler": lambda r: RS.run_triggered_pass(self.c, {self.key: (self.m, self.d, self.store, r)} if r is not None else {self.key: (self.m, self.d, self.store)}, [self.key], [(self.key, "SCHEDULED")], slots=SLOTS, costs={self.key: 1}, now=10, pass_id="p-" + self.key)}
        for w, fn in writers.items():
            for name, (r, ok) in cases.items():
                with self.subTest(w + "-" + name):
                    self.setUp(); self.exempt(); fn(r); self.assertEqual(self.health(11) == "HEALTHY", ok)
    def test_without_any_durable_basis_the_exemption_is_not_available_and_a_subject_with_no_requirement_is_unaffected(self):
        self.c.require_coverage(self.key, "L2"); RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50, l2_resolver=mk()); self.assertNotEqual(self.health(11), "HEALTHY")          # an L2 mark with NO basis: nothing to re-resolve
        self.setUp(); RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50); self.assertEqual(self.health(11), "HEALTHY")          # no requirement at all: the legitimate independent verification

class NotApplicableIsHealthyCapable(_P._Fix):
    """Item 2: Core.record_verification judges EVERY outcome `_health` can read as HEALTHY."""
    NA = "NOT_APPLICABLE_BY_GOVERNED_DEFINITION"
    def failed_rows(self):
        h = self.h; self.both(); h.src["in1"] = 7.0; self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); h.denied("B", "n0", 0, 16); return h
    def na(self, **kw): return self.h.c.record_verification(self.key(), self.h.o["B"][0].feature_version, self.NA, "UNAVAILABLE", "PASS", 16, 50, "v", "d-na", definition_ref="DEF-1", **kw)
    def test_a_governed_not_applicable_record_cannot_restore_health_over_a_durable_requirement_and_an_actual_FAIL_warm_or_cold(self):
        h = self.failed_rows()
        with self.assertRaises(Refusal) as e: self.na()
        self.assertEqual(e.exception.code, "COVERAGE_NARROWER_THAN_REQUIRED"); h.denied("B", "n1", 0, 17)
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(_P.SER)})); h.reg(); h.denied("B", "n2", 0, 17)          # cold
    def test_the_stale_superseded_and_consumed_tokens_refuse_the_exemption_and_the_core_reverify_callback_is_guarded(self):
        h = self.failed_rows(); c = h.c; k = self.key(); v = h.o["B"][0].feature_version
        t = c.request_reverification(k, "SCHEDULED"); c.request_reverification(k, "SCHEDULED")          # t is now superseded
        with self.assertRaises(Refusal) as e: self.na(token=t, covers=("SEGMENTS", "ROWS"))
        self.assertEqual(e.exception.code, "VERIFICATION_SUPERSEDED")
        t2 = c.request_reverification(k, "SCHEDULED"); c.record_verification(k, v, "REQUIRED", "FAIL", "PASS", 17, 50, "v", "d-f", token=t2, covers=("SEGMENTS", "ROWS"))          # consumes t2 (and is a FAIL)
        with self.assertRaises(Refusal) as e: self.na(token=t2, covers=("SEGMENTS", "ROWS"))
        self.assertIn(e.exception.code, ("VERIFICATION_SUPERSEDED", "COVERAGE_NARROWER_THAN_REQUIRED"))
        with self.assertRaises(Refusal) as e: c.reverify(k, v, lambda s, ver: ("PASS", "UNAVAILABLE", "d-cb"), 18, self.NA, 50, "DEF-1")          # the callback path
        self.assertEqual(e.exception.code, "COVERAGE_NARROWER_THAN_REQUIRED"); h.denied("B", "n3", 0, 19)
    def test_controls_a_standalone_governed_exemption_and_a_required_unavailable_outcome_keep_their_meaning(self):
        c = TrackerCore(_W.TrackerCore(_P.__dict__.get("x", None)._j, simulation=True)._j, simulation=True) if False else None
        from .test_r25_scheduler import core as mkcore
        c = mkcore(); c.record_verification("S/1", "1", self.NA, "UNAVAILABLE", "PASS", 10, 50, "v", "d", definition_ref="DEF-1"); self.assertEqual(c.recording_health("S/1", "1", 11).local_state, "HEALTHY")          # legitimate standalone R24 exemption (no durable requirement)
        c.record_verification("S/2", "1", "REQUIRED", "UNAVAILABLE", "PASS", 10, 50, "v", "d"); self.assertNotEqual(c.recording_health("S/2", "1", 11).local_state, "HEALTHY")
        c.record_verification("S/3", "1", self.NA, "FAIL", "PASS", 10, 50, "v", "d", definition_ref="DEF-1"); self.assertEqual(c.recording_health("S/3", "1", 11).local_state, "NOT_HEALTHY")
    def test_genuine_repair_restores_health_through_the_combined_route(self):
        h = self.failed_rows(); h.src["in1"] = 2.0; self.assertEqual([x[2] for x in h.maint(17)], ["VERIFIED"]); h.delivered("B", "n4", 0, 18)

class CrashBetweenSideJournalCommitAndInvalidation(_P._Fix):
    """Item 3: an exception AFTER the side-journal commit and BEFORE the rest of publish_accepted_row."""
    publish_b2 = _P.CoherentPopulation.publish_b2; kw = _P.CoherentPopulation.kw
    def crash_publish(self):
        h = self.h; co = h.o["B"][1]; real = co._gf
        def boom(proj): raise RuntimeError("injected crash after the side journal commit")
        co._gf = boom
        try:
            with self.assertRaises(RuntimeError): self.publish_b2()
        finally: co._gf = real
    def test_a_crash_after_the_side_journal_commit_leaves_the_subject_UNKNOWN_and_cold_recovery_without_inputs_cannot_revive_it(self):
        h = self.h; self.both(); h.src["in2"] = 11.0          # B2 now recomputes FAIL
        self.crash_publish(); self.assertNotEqual(h.c.recording_health(self.key(), h.o["B"][0].feature_version, 15).local_state, "HEALTHY")          # warm: invalidated before the commit
        c2, co2 = self.reopen(); fk = h.o["B"][0]; h.res["B"] = co2.recover_publication(fk)          # WITHOUT stored inputs and BEFORE any registration
        h.denied("B", "x1", 2, 15); h.denied("B", "x2", 0, 15)
        h.reg(); self.assertNotEqual([x[2] for x in h.maint(16)], ["VERIFIED"]); h.denied("B", "x3", 2, 17)          # registration + a maintenance over the FAILING B2 does not promote
        h.src["in2"] = 4.0; self.assertEqual([x[2] for x in h.maint(18)], ["VERIFIED"]); h.delivered("B", "x4", 2, 19)          # real repair recovers
    def test_control_a_normal_publish_invalidates_then_a_maintenance_over_the_new_population_delivers(self):
        h = self.h; self.both(); self.publish_b2(); h.denied("B", "r1", 2, 14); self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.delivered("B", "r2", 2, 16)
    def test_an_evaluation_that_began_between_the_invalidation_and_the_commit_cannot_promote(self):
        h = self.h; self.both(); co = h.o["B"][1]; k = self.key(); v = h.o["B"][0].feature_version; got = {}
        h2 = h.chain["B"][2][1].row_hash; _P.acc(h.acc, h2)
        rp = _P.RP.RowPublication(co._path, h.a.rig.journals, h.rows, __import__("tests.trk_stage_a.test_r53_row_acceptance", fromlist=["T"]).T, h.a.rig.store); real = rp.publish
        def publish(*a, **kw): got["tok"] = h.c.request_reverification(k, "SCHEDULED"); return real(*a, **kw)          # a pass that starts after the first request and before the commit
        rp.publish = publish; co.publish_accepted_row(h.res["B"], rp, h2, "SIM_CUR", **self.kw())
        with self.assertRaises(Refusal) as e: h.c.record_verification(k, v, "REQUIRED", "PASS", "PASS", 15, 50, "v", "d-late", token=got["tok"], covers=("SEGMENTS", "ROWS"))
        self.assertEqual(e.exception.code, "VERIFICATION_SUPERSEDED")          # the second request (after the commit) supersedes it; only a pass over the NEW population can promote
        self.assertEqual([x[2] for x in h.maint(16)], ["VERIFIED"]); h.delivered("B", "late", 2, 17)

class ForeignRowReader(_P._Fix):
    """Item 4: a clean PendingRowStore over ANOTHER store (identical hashes and namespace) must not authenticate this store's sidecars."""
    def other(self):
        o = _P._Fix("run"); o.setUp(); return o
    def test_replacing_only_the_row_reader_is_refused_before_any_request_or_effect_directly_and_in_the_pass_and_the_matching_control_denies(self):
        h = self.h; self.both(); o = self.other(); b = h.o["B"][1]._sv[self.key()]
        k = self.sidecar_key(1); self.st()._d[k] = (b"{}", self.st()._d[k][1])          # the OWNER store's B1 sidecar is corrupt
        self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); h.denied("B", "f1", 0, 16)          # matching maintenance: FAIL, both deny
        forged = dataclasses.replace(b, rows=o.h.rows); self.assertEqual(RM.binding_defect(forged, self.key()), "BINDING_ROW_READER_FOREIGN_STORE")
        head = h.c._j.head().seq
        with self.assertRaises(Refusal) as e: RM.record_row_maintenance(h.c, forged, now=17, max_age=50)
        self.assertEqual(e.exception.code, "BINDING_ROW_READER_FOREIGN_STORE")
        out = SV.run_stored_value_pass(h.c, {self.key(): forged}, [self.key()], [(self.key(), "SCHEDULED")], now=17, max_age=50, max_items=4); self.assertEqual([(x[2], x[3]) for x in out], [("REFUSED", "BINDING_ROW_READER_FOREIGN_STORE")])
        self.assertEqual(h.c._j.head().seq, head); h.denied("B", "f2", 0, 18)          # no request, no effect
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(_P.SER)})); h.reg(); h.denied("B", "f3", 0, 18)          # cold
        self.st()._d[k] = (self.other().st()._d[k][0], self.st()._d[k][1]); self.assertEqual([x[2] for x in h.maint(19)], ["VERIFIED"]); h.delivered("B", "f4", 0, 20)          # restored bytes + the real composition binding
    def test_a_row_journal_over_another_store_is_unprovable_and_holds(self):
        h = self.h; self.both(); b = h.o["B"][1]._sv[self.key()]; o = self.other(); o.both(); ob = o.h.o["B"][1]._sv[o.key()]
        forged = dataclasses.replace(b, journals=ob.journals); r = RM.verify_stored_rows(forged)
        self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); self.assertEqual(RM.binding_defect(forged, self.key()), "BINDING_ROW_JOURNALS_FOREIGN_STORE")

if __name__ == "__main__": unittest.main()
