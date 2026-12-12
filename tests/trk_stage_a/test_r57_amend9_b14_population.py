"""R57 amendment 9 (B14 corrective pass, Manager 13 Dec 07:32): authenticated attribution, one coherent required population, durable segment coverage derived from the accepted/persisted basis, validated nested bindings. SIMULATION only; synthetic fixtures; no production atomicity is claimed and no cadence is invented.
(1) a sidecar claim (version, identity, manifest hash) is relied on only after PendingRowStore.load authenticated it and its journal namespace agrees; unknown attribution HOLDS and never poisons a provably unrelated feature;
(2) a combined evaluation answers for the population that exists at its COMPLETION (rows, namespaces, publication ids, segment keys) or it is HELD; a later publication makes the subject UNKNOWN until a pass covers it;
(3) a known stored segment is a durable requirement whatever route registered first, whatever inputs were omitted, across restart;
(4) a nested StoredBinding for another subject/version/store/journal is refused before any request, read or Core effect."""
import dataclasses, json, threading, unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from stage_a.storage import authority_class as AC
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.tracker import stored_values as SV, row_maintenance as RM, row_publication as RP, source_inputs as SI
from .test_r37_stored_values import SER, H
from .test_r57_amend6_b14_health import ZERO
from . import test_r57_amend8_b14_writers as _W          # module import: a class imported by name would be collected (and run) a second time here
from .test_r53_row_acceptance import R as _R, H as RH, acc
from .test_boundaries import R

class _Fix(unittest.TestCase):
    """The row-route harness with BOTH routes verifying the owning inputs (segments persisted at acceptance)."""
    setUp = _W.RowAndSegmentCoverage.setUp; reopen = _W.RowAndSegmentCoverage.reopen; segs_inputs = _W.RowAndSegmentCoverage.segs_inputs
    def key(self): return self.h.o["B"][0].key()
    def st(self): return self.h.a.rig.store._i
    def sidecar_key(self, i, tag="B"): return AC._PREFIX + "pending-row-fields/" + self.h.chain[tag][i][1].row_hash
    def segment_key(self): return sorted(k for k in self.h.c.known_scope_keys(self.key()))[0]
    def zero_segment(self):
        store = self.h.a.rig.store; k = next(k for k in store._i._d if k.endswith(self.segment_key().split("/", 1)[1]) and "stored-values/" in k); g = store._i._d[k]; rec = json.loads(g[0]); rec["values"][-1] = ZERO
        saved = g; store._i._d[k] = (canonical_bytes(rec), g[1]); return k, saved
    def both(self):
        h = self.h; segs, S0 = h._both_routes(); self.assertEqual([x[2] for x in h.maint(13)], ["VERIFIED"]); h.delivered("B", "w0", 0, 14); return segs, S0

class SidecarAuthentication(_Fix):
    def mutate(self, mode):
        st = self.st(); k = self.sidecar_key(1); d, e = st._d[k]; doc = json.loads(d)
        if mode == "zero_manifest_hash": doc["quant_manifest_hash"] = "00" * 32
        elif mode == "version_2": doc["feature_version"] = "2"
        elif mode == "copy_A1_under_B1": st._d[k] = (st._d[self.sidecar_key(1, "A")][0], e); return (k, d, e)
        elif mode == "unparseable": st._d[k] = (b"{not json", e); return (k, d, e)
        elif mode == "missing": del st._d[k]; return (k, d, e)
        st._d[k] = (json.dumps(doc, sort_keys=True, separators=(",", ":")).encode(), e); return (k, d, e)
    def test_a_forged_sidecar_claim_never_excludes_an_accepted_row_so_the_failed_feature_cannot_be_laundered_and_both_consumers_deny(self):
        for mode in ("zero_manifest_hash", "version_2", "copy_A1_under_B1", "unparseable", "missing"):
            with self.subTest(mode=mode):
                self.setUp(); h = self.h; segs, S0 = self.both(); h.src["in1"] = 7.0; self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); h.denied("B", "w1", 0, 16)
                k, d, e = self.mutate(mode); r = RM.verify_stored_rows(h.o["B"][1]._sv[self.key()])
                self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); h.maint(17); h.denied("B", "w2", 0, 18)          # the FAILING row was not excluded: no PASS, no fresh delivery
                c2, co2 = self.reopen(); r2 = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs(segs)); h.res["B"] = r2; h.reg(); h.maint(19); h.denied("B", "w3", 0, 20)          # cold, both routes registered
                self.st()._d[k] = (d, e); h.src["in1"] = 2.0; self.assertEqual([x[2] for x in h.maint(21)], ["VERIFIED"]); h.delivered("B", "w4", 0, 22)          # restored sidecar + real repair: restoration is genuine
    def test_the_forged_row_is_a_FAIL_when_this_feature_has_other_authenticated_rows_and_HELD_when_nothing_authenticates_it(self):
        self.setUp(); h = self.h; self.both(); b = h.o["B"][1]._sv[self.key()]; self.mutate("version_2"); r = RM.verify_stored_rows(b); h1 = h.chain["B"][1][1].row_hash[:16]
        self.assertEqual((r["overall"], r["rows"][h1]), ("FAIL", ("FAIL", "ACCEPTED_ROW_SIDECAR_NOT_AUTHENTIC")))
        for i in range(3): self.st()._d[self.sidecar_key(i)] = (b"{not json", self.st()._d[self.sidecar_key(i)][1])
        r = RM.verify_stored_rows(b); self.assertEqual((r["overall"], r["reason"]), ("UNAVAILABLE", "ROW_ACCEPTED_NAMESPACE_UNATTRIBUTABLE_HELD"))
    def test_a_sidecar_that_cannot_be_read_is_not_authentic_and_the_row_is_never_excluded(self):
        self.setUp(); h = self.h; self.both(); b = h.o["B"][1]._sv[self.key()]; store = b.store; real = store.get; k = "pending-row-fields/" + h.chain["B"][1][1].row_hash
        def get(key):
            if key == k: raise Refusal(key, code="READ_FAILED")
            return real(key)
        store.get = get
        try: r = RM.verify_stored_rows(b)
        finally: store.get = real
        self.assertEqual(r["rows"][h.chain["B"][1][1].row_hash[:16]], ("FAIL", "ACCEPTED_ROW_SIDECAR_NOT_AUTHENTIC"))
    def test_an_unauthenticated_sidecar_of_ANOTHER_feature_never_poisons_this_feature_and_authentic_unrelated_rows_stay_unrelated(self):
        self.setUp(); h = self.h; self.both(); b = h.o["B"][1]._sv[self.key()]
        for i in range(3): k = self.sidecar_key(i, "A"); self.st()._d[k] = (b"{not json", self.st()._d[k][1])
        r = RM.verify_stored_rows(b); self.assertEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED")          # A's own sidecars are corrupt: provably another feature (journal namespace), B is untouched
        bA = h.o["A"][1].register_row_maintenance(h.res["A"], h.prof(h.src)); self.assertNotEqual(RM.verify_stored_rows(bA)["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED")          # and A itself is not clean
    def test_a_sidecar_whose_row_sits_in_a_foreign_journal_namespace_is_unauthenticated(self):
        self.setUp(); h = self.h; self.both(); b = h.o["B"][1]._sv[self.key()]; _g, exp = RM._expected(b.journals, b.store)[0]; hh = h.chain["B"][1][1].row_hash
        fake = dict(exp); ns, body = fake[hh]; fake[hh] = ("rowtx/" + "ab" * 16 + "/x/y/z", body)
        ok, bad = RM._attribute(b, fake); self.assertIn(hh, bad); self.assertNotIn(hh, ok); ok, bad = RM._attribute(b, exp); self.assertNotIn(hh, bad)

class CoherentPopulation(_Fix):
    def kw(self, **o): return dict(sequence=3, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol"), **o)
    def publish_b2(self):
        h = self.h; co = h.o["B"][1]; fk = h.o["B"][0]; res = h.res["B"]; h2 = h.chain["B"][2][1].row_hash; acc(h.acc, h2)
        rp = RP.RowPublication(co._path, h.a.rig.journals, h.rows, __import__("tests.trk_stage_a.test_r53_row_acceptance", fromlist=["T"]).T, h.a.rig.store); return co.publish_accepted_row(res, rp, h2, "SIM_CUR", **self.kw())
    def paused(self, mid, when="seg"):
        """Run t15 maintenance on a thread that PAUSES on the first stored-segment get (after the row checks); run `mid()` meanwhile; return the maintenance result."""
        h = self.h; store = h.a.rig.store; real = store.get; ev, rel, out = threading.Event(), threading.Event(), {}
        def get(k):
            if "candidate/stored-values/" in k and not ev.is_set(): ev.set(); rel.wait(10)
            return real(k)
        store.get = get
        try:
            t = threading.Thread(target=lambda: out.setdefault("m", h.maint(15))); t.start(); self.assertTrue(ev.wait(10)); mid(); rel.set(); t.join(10); self.assertFalse(t.is_alive())
        finally: store.get = real
        return out["m"]
    def test_a_row_accepted_and_published_while_the_segment_checks_run_is_never_covered_by_that_verdict(self):
        h = self.h; self.both(); h.src["in2"] = 99.0          # step 2 (still pending) has a bad authoritative input
        m = self.paused(lambda: (self.publish_b2(), h.denied("B", "d1", 0, 15), h.denied("B", "d2", 2, 15)))          # during the pause both consumers deny, even the published step
        self.assertNotIn("VERIFIED", [x[2] for x in m]); h.denied("B", "d3", 2, 16); h.denied("B", "d4", 0, 16)          # after resume: no promotion, no delivery for the expanded scope
        h.src["in2"] = 4.0; self.assertEqual([x[2] for x in h.maint(17)], ["VERIFIED"]); h.delivered("B", "ok", 2, 18)          # control: a pass over the NEW population restores step 2
    def test_a_segment_added_during_the_pass_makes_the_verdict_HELD_and_the_next_pass_covers_it(self):
        h = self.h; segs, S0 = self.both(); fk = h.o["B"][0]; co = h.o["B"][1]; j = h.a.rig.journals.journal(fk.namespace()); s2 = [x + 2 for x in S0]; segs["SRC/close2"] = s2
        b2 = {"close": {"ref": "SRC/close2", "hash": H(s2)}}
        m = self.paused(lambda: SV.persist_stored_values(journal=j, store=h.a.rig.store, feature_key=fk, bindings=b2, fetch=lambda ref: segs.get(ref), series_hash=H)); self.assertNotIn("VERIFIED", [x[2] for x in m]); h.denied("B", "s1", 0, 16)
        self.assertEqual([x[2] for x in h.maint(17)], ["VERIFIED"]); h.delivered("B", "s2", 0, 18)          # sequential post-pass change: the next pass answers for BOTH segments
    def test_a_row_published_after_a_completed_pass_makes_the_subject_UNKNOWN_until_a_new_pass_covers_it_and_restart_keeps_that(self):
        h = self.h; self.both(); self.publish_b2(); h.denied("B", "n1", 0, 14); h.denied("B", "n2", 2, 14)          # the t13 PASS is not proof for the expanded scope
        segs = {"SRC/close": list(SER)}; c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs(segs)); h.reg(); h.denied("B", "n3", 0, 14)          # cold, both routes registered: same
        self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.delivered("B", "n4", 2, 16); h.delivered("B", "n5", 0, 16)
    def test_control_no_overlap_a_pass_over_the_unchanged_population_is_VERIFIED_and_delivers(self):
        h = self.h; self.both(); m = self.paused(lambda: None); self.assertEqual([x[2] for x in m], ["VERIFIED"]); h.delivered("B", "c1", 0, 16)
    def test_the_population_basis_changes_with_a_new_namespace_a_publication_id_and_a_segment_key(self):
        h = self.h; self.both(); b = h.o["B"][1]._sv[self.key()]; p0 = RM.population_basis(b); self.assertIsNotNone(p0); self.assertEqual(p0, RM.population_basis(b))
        self.publish_b2(); self.assertNotEqual(p0, RM.population_basis(b))
        self.assertIsNone(RM.population_basis(dataclasses.replace(b, journals=None)))          # unprovable -> None (fail closed)

class SurvivorRepairs(_Fix):
    """Amendment 10 item 5: mutants 12 and 17 of the amendment-9 sweep were NOT redundant defences; these tests observe their effects."""
    def test_an_unprovable_basis_at_the_two_population_snapshots_is_UNAVAILABLE_even_when_the_middle_read_is_valid(self):
        h = self.h; self.both(); b = h.o["B"][1]._sv[self.key()]; real = RM._expected; n = [0]
        def counting(*a, **k): n[0] += 1; return real(*a, **k)
        RM._expected = counting
        try: RM.verify_feature(b, h.c)
        finally: RM._expected = real
        total = n[0]; self.assertGreaterEqual(total, 3); n[0] = 0
        def flaky(*a, **k):
            n[0] += 1
            return (None, "BASIS_UNREADABLE_AT_SNAPSHOT") if n[0] in (1, total) else real(*a, **k)
        RM._expected = flaky
        try: r = RM.verify_feature(b, h.c)
        finally: RM._expected = real
        self.assertEqual((r["overall"], r["reason"]), ("UNAVAILABLE", "COVERAGE_POPULATION_UNPROVABLE"))          # a PASS from the middle read alone is never accepted
    def test_a_wrong_subject_nested_binding_in_the_scheduler_pass_is_REFUSED_with_no_request_and_the_healthy_subject_stays_healthy(self):
        h = self.h; self.both(); self.assertEqual(h.c.recording_health(self.key(), h.o["B"][0].feature_version, 14).local_state, "HEALTHY")
        b = h.o["B"][1]._sv[self.key()]; fkA = h.o["A"][0]; forged = dataclasses.replace(b, segments=dataclasses.replace(b.segments, feature_key=fkA, journal=h.a.rig.journals.journal(fkA.namespace())))
        head = h.c._j.head().seq
        out = SV.run_stored_value_pass(h.c, {self.key(): forged}, [self.key()], [(self.key(), "SCHEDULED")], now=14, max_age=50, max_items=4)
        self.assertEqual([(x[2], x[3]) for x in out], [("REFUSED", "BINDING_SEGMENTS_FOR_ANOTHER_SUBJECT")])
        self.assertEqual(h.c._j.head().seq, head)          # NO reverification request was committed for the refused binding
        self.assertEqual(h.c.recording_health(self.key(), h.o["B"][0].feature_version, 14).local_state, "HEALTHY"); h.delivered("B", "keep", 0, 15)

class DurableSegmentCoverage(_Fix):
    def test_a_rows_only_registration_cannot_complete_a_subject_whose_accepted_basis_has_a_known_segment_that_now_fails(self):
        h = self.h; h.reg(rows_only=True); k, saved = self.zero_segment(); self.assertEqual(SV.verify_all_stored_segments(fetch=lambda ref: list(SER), anchor=h.c.known_scope_keys(self.key()), journal=h.a.rig.journals.journal(h.o["B"][0].namespace()), store=h.a.rig.store, feature_key=h.o["B"][0], series_hash=H)["overall"], "FAIL")
        self.assertEqual([x[2] for x in h.maint(13)], ["REFUSED"]); h.denied("B", "r1", 0, 14)          # rows-only: refused, the subject stays UNKNOWN under its own request
        c2, co2 = self.reopen(); r = co2.recover_publication(h.o["B"][0]); h.res["B"] = r; h.reg(rows_only=True); h.maint(15); h.denied("B", "r2", 0, 16)          # restart, omitted inputs, rows only
        h.reg(); self.assertEqual([x[2] for x in h.maint(17)], ["RECORDED_NOT_PASS"]); h.denied("B", "r3", 0, 18)          # the combined route blocks
        self.st()._d[k] = saved; self.assertEqual([x[2] for x in h.maint(19)], ["VERIFIED"]); h.delivered("B", "r4", 0, 20)          # restored bytes pass
    def test_the_requirement_comes_from_the_accepted_basis_not_from_the_first_maintenance_writer(self):
        h = self.h; self.assertEqual(h.c.required_coverage(self.key()), frozenset({"SEGMENTS"}))          # marked at acceptance
        with self.assertRaises(Refusal) as e: RM.record_row_maintenance(h.c, h.reg(rows_only=True), now=13, max_age=50)
        self.assertEqual(e.exception.code, "COVERAGE_NARROWER_THAN_REQUIRED")
    def test_a_subject_with_no_stored_segment_basis_is_a_separate_row_only_case(self):
        from . import test_r53_real_assembly_base as AB
        a = AB.Assembly("build"); c, o = a.build(stored=False); fk = o["B"][0]; rig = a.rig
        b = RM.RowBinding(rig.journals, None, rig.store, fk, None); self.assertIs(RM._segment_scope_known(c, b), False)          # nothing listed, recorded or ever seen: row-only applies
        c2, o2 = AB.Assembly("build").build(); fk2 = o2["B"][0]; b2 = RM.RowBinding(a.rig.journals, None, a.rig.store, fk, None)
        a3 = AB.Assembly("build"); c3, o3 = a3.build(); self.assertTrue(RM._segment_scope_known(c3, RM.RowBinding(a3.rig.journals, None, a3.rig.store, o3["B"][0], None)))          # persisted at acceptance: segments required

class NestedBindingValidation(_Fix):
    def forged(self, **o):
        h = self.h; b = h.o["B"][1]._sv[self.key()]; fkA = h.o["A"][0]; jA = h.a.rig.journals.journal(fkA.namespace())
        return dataclasses.replace(b, segments=dataclasses.replace(b.segments, **(o or dict(feature_key=fkA, journal=jA))))
    def test_a_nested_binding_for_another_subject_cannot_promote_the_outer_subject_directly_or_through_the_pass_even_cold(self):
        h = self.h; self.both(); k, saved = self.zero_segment(); self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); h.denied("B", "f1", 0, 16)
        fb = self.forged()
        with self.assertRaises(Refusal) as e: RM.record_row_maintenance(h.c, fb, now=17, max_age=50)
        self.assertEqual(e.exception.code, "BINDING_SEGMENTS_FOR_ANOTHER_SUBJECT")
        out = SV.run_stored_value_pass(h.c, {self.key(): fb}, [self.key()], [(self.key(), "SCHEDULED")], now=17, max_age=50, max_items=4); self.assertEqual([(x[2], x[3]) for x in out], [("REFUSED", "BINDING_SEGMENTS_FOR_ANOTHER_SUBJECT")])
        self.assertNotEqual(h.c.recording_health(self.key(), h.o["B"][0].feature_version, 18).local_state, "HEALTHY"); h.denied("B", "f2", 0, 18)
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(SER)})); h.reg(); h.denied("B", "f3", 0, 18)          # cold, matching bindings re-registered: the corrupt segment still denies
        match = h.o["B"][1]._sv[self.key()]; out = SV.run_stored_value_pass(h.c, {self.key(): match}, [self.key()], [(self.key(), "SCHEDULED")], now=19, max_age=50, max_items=4); self.assertEqual([x[2] for x in out], ["RECORDED_NOT_PASS"]); h.denied("B", "f4", 0, 20)          # the matching control denies
        self.st()._d[k] = saved; self.assertEqual([x[2] for x in h.maint(21)], ["VERIFIED"]); h.delivered("B", "f5", 0, 22)          # a real repair restores; the normal Composition path is intact
    def test_wrong_object_variants_are_refused_before_any_request_or_effect(self):
        h = self.h; self.both(); head_before = h.c._j.head().seq
        from stage_a.storage.authority_class import SimulationStore
        from stage_a.storage.object_store import InMemoryObjectStore
        cases = {"BINDING_SEGMENTS_FOREIGN_STORE": self.forged(store=SimulationStore(InMemoryObjectStore())), "BINDING_SEGMENTS_FOR_ANOTHER_SUBJECT": self.forged(feature_key=h.o["A"][0]),
                 "BINDING_SEGMENTS_FOREIGN_JOURNAL": self.forged(journal=h.a.rig.journals.journal(h.o["A"][0].namespace())), "BINDING_SEGMENTS_NOT_A_STORED_BINDING": dataclasses.replace(h.o["B"][1]._sv[self.key()], segments="x")}
        for want, fb in cases.items():
            with self.subTest(want=want):
                with self.assertRaises(Refusal) as e: RM.record_row_maintenance(h.c, fb, now=17, max_age=50)
                self.assertEqual(e.exception.code, want)
        self.assertEqual(h.c._j.head().seq, head_before)          # nothing was requested or recorded by any refused call
    def test_a_StoredBinding_of_another_subject_under_this_outer_key_is_UNBOUND_or_refused(self):
        h = self.h; self.both(); fkA = h.o["A"][0]; sbA = SV.StoredBinding(h.a.rig.journals.journal(fkA.namespace()), h.a.rig.store, fkA, lambda ref: None, H)
        out = SV.run_stored_value_pass(h.c, {self.key(): sbA}, [self.key()], [(self.key(), "SCHEDULED")], now=17, max_age=50, max_items=4); self.assertEqual([x[2] for x in out], ["UNBOUND"])

if __name__ == "__main__": unittest.main()
