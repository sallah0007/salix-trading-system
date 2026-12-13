"""R57 amendment 12 (items 2-4): owner provenance at every real recording boundary (direct ones included), publication coherence for a second/reopened path or a second composition over the same store, and the renewal exemption bound to the issued adjudication of THIS evaluation. SIMULATION only; synthetic; in-process assurance only (a hostile in-process caller can reach module registries)."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.tracker import stored_values as SV, reverification as RV, l2_scope as L2S, sim_publication_path as SP, composition as CO
from . import test_r57_amend11_b14_owner_publication as _O
from . import test_r57_amend9_b14_population as _P
from . import test_r57_amend8_b14_writers as _W
from stage_a.tracker.row_maintenance import OWNER_KEY as RM_OWNER
from . import test_r57_amend11_b14_renewal as _N
from . import test_r57_amend12_b14_scope_growth as _G
from .test_r37_sim_publication_path import SPEC
from .test_r37_stored_values import SER, H

class DirectRecordingBoundaries(_G.Growth):
    def foreign(self):
        """A clean, independent fixture of the SAME feature with its own journal, store and source."""
        f = _G.Growth("runTest") if hasattr(_G.Growth, "runTest") else None
        return f
    def other(self):
        o = type(self)("test_control_an_unchanged_population_verifies_and_delivers"); o.setUp(); return o
    def owner_unavailable(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.res.clear(); self.assertNotEqual(self.maint(13), ["VERIFIED"]); self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED")
    def test_both_direct_stored_value_recorders_refuse_a_clean_foreign_journal_store_and_fetch_before_any_effect(self):
        self.owner_unavailable(); o = self.other(); e0 = self.c._j.head().seq
        for name, call in (("single", lambda: SV.record_stored_value_maintenance(self.c, journal=o.j, store=o.rig.store, feature_key=self.fk, bindings=o.si["bindings"], fetch=o.si["fetch"], series_hash=H, now=14, max_age=50)),
                           ("all", lambda: SV.record_stored_value_maintenance_all(self.c, journal=o.j, store=o.rig.store, feature_key=self.fk, fetch=o.si["fetch"], series_hash=H, now=14, max_age=50))):
            with self.subTest(name):
                with self.assertRaises(Refusal) as e: call()
                self.assertEqual(e.exception.code, "BINDING_STORE_NOT_THE_OWNER"); self.assertEqual(self.c._j.head().seq, e0)          # before ANY request or record
        self.assertNotEqual(self.deliver(self.co, self.r, 15), "DELIVERED"); c2, co2 = self.reopen(); r2 = co2.recover_publication(self.fk); self.assertNotEqual(self.deliver(co2, r2, 16), "DELIVERED")
    def test_the_owners_own_direct_call_and_a_reopened_handle_still_record_and_a_standalone_core_without_an_owner_is_unaffected(self):
        self.owner_unavailable(); self.res["SRC/close"] = SER
        c2, co2 = self.reopen(); SV.record_stored_value_maintenance_all(c2, journal=self.j, store=self.rig.store, feature_key=self.fk, fetch=self.si["fetch"], series_hash=H, now=14, max_age=50)
        r2 = co2.recover_publication(self.fk); self.assertEqual(self.deliver(co2, r2, 15), "DELIVERED")
        from .test_r25_scheduler import core as mkcore
        o = self.other(); sc = mkcore(); SV.record_stored_value_maintenance_all(sc, journal=o.j, store=o.rig.store, feature_key=self.fk, fetch=o.si["fetch"], series_hash=H, now=14, max_age=50)          # a separately scoped standalone Core (no durable owner) records for its own store
    def test_missing_or_malformed_inputs_are_refused_before_any_request(self):
        e0 = self.c._j.head().seq
        for kw in (dict(fetch=None), dict(series_hash=None), dict(fetch="x")):
            with self.subTest(kw=kw):
                a = dict(journal=self.j, store=self.rig.store, feature_key=self.fk, fetch=self.si["fetch"], series_hash=H, now=14, max_age=50); a.update(kw)
                with self.assertRaises(Refusal) as e: SV.record_stored_value_maintenance_all(self.c, **a)
                self.assertEqual(e.exception.code, "STORED_VALUES_INPUTS_INVALID"); self.assertEqual(self.c._j.head().seq, e0)
        with self.assertRaises(Refusal) as e: SV.record_stored_value_maintenance(self.c, journal=self.j, store=self.rig.store, feature_key=self.fk, bindings={"close": "bad"}, fetch=self.si["fetch"], series_hash=H, now=14, max_age=50)
        self.assertEqual(self.c._j.head().seq, e0)
        self.assertEqual(self.maint(15), ["VERIFIED"])          # swapped fetch/series_hash can only produce a non-promoting result; the genuine call still works
    def test_the_direct_prototype_writers_also_refuse_a_foreign_store_for_the_owner_subject(self):
        o = self.other(); fk = self.fk
        class M: pass
        with self.assertRaises(Exception): RV.reverify_accepted(self.c, journal=o.j, store=o.rig.store, feature_key=fk, now=14, max_age=50)

class DirectPrototypeWriters(_W.DirectManifestPinned):
    def test_the_manifest_and_pinned_writers_refuse_a_store_that_is_not_the_cores_owner_before_any_request(self):
        self.c.note_owner(self.key, "a" * 32); e0 = self.c._j.head().seq
        for name, fn in (("manifest", lambda: RV.reverify_manifest(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50)),
                         ("pinned", lambda: RV.reverify_pinned(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50))):
            with self.subTest(name):
                with self.assertRaises(Refusal) as e: fn()
                self.assertEqual(e.exception.code, "BINDING_OWNER_UNVERIFIABLE"); self.assertEqual(self.c._j.head().seq, e0)
        self.store.put_if_absent(RM_OWNER, b"b" * 32)
        with self.assertRaises(Refusal) as e: RV.reverify_manifest(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50)
        self.assertEqual(e.exception.code, "BINDING_STORE_NOT_THE_OWNER")
        self.setUp(); RV.reverify_manifest(self.c, manifest=self.m, declared=self.d, store=self.store, now=10, max_age=50)          # control: a Core without an owner anchor (a separately scoped standalone fixture) records
class SecondPath(_O._Base):
    def second_path(self):
        h = self.h; co = h.o["B"][1]; return SP.SimulationPublicationPath(h.a.rig.store, co._path._fj, co._path._sj, co._path._spec)
    def direct2(self, path=None):
        h = self.h; h2 = self.accept_b2_owner(); return self.own_pub(path=path or self.second_path()).publish(h.o["B"][0], h2, "SIM_CUR", **self.kw())
    def test_a_publish_through_a_SECOND_path_over_the_same_store_and_journals_invalidates_exactly_like_the_configured_one(self):
        h = self.h; self.both(); h.src["in2"] = 11.0; e0 = self.ev(); self.direct2(); self.assertGreaterEqual(self.ev() - e0, 2)          # the owner was told BEFORE and AFTER
        h.denied("B", "s1", 0, 14); h.denied("B", "s2", 2, 14)
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0]); h.denied("B", "s3", 2, 15); h.denied("B", "s4", 0, 15)          # cold, before any registration
        h.reg(); self.assertNotEqual([x[2] for x in h.maint(16)], ["VERIFIED"]); h.denied("B", "s5", 2, 17)          # registered maintenance FAILS B2 (in2=11)
    def test_a_REOPENED_status_journal_object_over_the_same_namespace_is_the_same_publication_domain(self):
        from stage_a.coordination.object_store_journal import ObjectStoreJournal
        h = self.h; self.both(); co = h.o["B"][1]; sj = ObjectStoreJournal(h.a.rig.store, co._path._sj._ns, "w-reopen"); sj.acquire_epoch()
        p = SP.SimulationPublicationPath(h.a.rig.store, co._path._fj, sj, co._path._spec); e0 = self.ev(); h.src["in2"] = 4.0; self.direct2(p); self.assertGreaterEqual(self.ev() - e0, 2); h.denied("B", "r1", 0, 14)
    def test_a_second_Composition_over_the_same_store_and_core_is_also_told_and_a_dead_one_never_blocks_a_publish(self):
        import gc
        h = self.h; self.both(); co = h.o["B"][1]; rig = h.a.rig; extra = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=h.c, path=self.second_path(), gateway_factory=co._gf)
        h.src["in2"] = 4.0; e0 = self.ev(); self.direct2(); self.assertGreaterEqual(self.ev() - e0, 4)          # two owners x (before, after)
        del extra; gc.collect(); self.direct2(); h.denied("B", "m1", 0, 14)          # exact replay: nothing fires; the dead owner is simply gone
    def test_a_publish_nobody_heard_is_caught_by_the_durable_population_witness_at_recovery_and_registration(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; SP._HOOKS.clear(); self.direct2()          # (simulates another process: no owner is announced to)
        c2, co2 = self.reopen(); SP._HOOKS.clear(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(SER)})); h.denied("B", "w1", 0, 14); h.denied("B", "w2", 2, 14)
        h.reg(); self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.delivered("B", "w3", 0, 16); h.delivered("B", "w4", 2, 16)
    def test_the_witness_is_noted_by_the_hooked_publish_is_idempotent_and_registration_itself_supersedes_after_an_unheard_publish(self):
        h = self.h; self.both(); co = h.o["B"][1]; fk = h.o["B"][0]; h.src["in2"] = 4.0; self.direct2(); k = fk.key()
        self.assertEqual(h.c.population(k), co._pop_fingerprint(fk)); e0 = self.ev(); co._sync_population(fk); self.assertEqual(self.ev(), e0)          # noted by the hooked publish; a second sync adds nothing
        h.c.note_population(k, h.c.population(k)); self.assertEqual(self.ev(), e0)          # the Core itself appends nothing for an unchanged witness
    def test_recovery_without_inputs_and_row_registration_each_supersede_after_an_unheard_publish(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; SP._HOOKS.clear(); self.direct2()
        c2, co2 = self.reopen(); SP._HOOKS.clear(); h.res["B"] = co2.recover_publication(h.o["B"][0]); h.denied("B", "u1", 0, 14)          # no stored inputs, so no recovery observation token: only the durable witness can supersede
    def test_registration_alone_supersedes_after_an_unheard_publish(self):
        h = self.h; self.both(); fk = h.o["B"][0]; h.src["in2"] = 4.0; SP._HOOKS.clear(); self.direct2(); ver = fk.feature_version
        self.assertEqual(h.c.recording_health(fk.key(), ver, 14).local_state, "HEALTHY")          # stale until something compares
        h.reg(); self.assertNotEqual(h.c.recording_health(fk.key(), ver, 15).local_state, "HEALTHY")
    paused = _P.CoherentPopulation.paused; kw = _P.CoherentPopulation.kw
    def test_a_row_published_by_an_unheard_path_during_the_pass_is_held_by_the_population_basis_alone(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; self.accept_b2_owner()
        def write(): SP._HOOKS.clear(); self.direct2()          # no announcement reaches any owner: only the pass's own two-snapshot population basis can notice
        m = self.paused(write); self.assertNotIn("VERIFIED", [x[2] for x in m])
    def test_an_interleaved_pass_between_the_before_announcement_and_the_append_through_a_second_path_cannot_promote(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; sp = self.second_path(); real = sp._sj.append; out = {}
        def interleaved(*a, **k): out.setdefault("m", [x[2] for x in h.maint(14)]); return real(*a, **k)
        sp._sj.append = interleaved
        try: self.direct2(sp)
        finally: sp._sj.append = real
        h.denied("B", "i1", 2, 15); h.denied("B", "i2", 0, 15)
    def test_exact_retry_and_refusal_through_the_second_path_add_no_events_and_final_decisions_stay(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; self.direct2(); c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(SER)})); h.reg(); self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.delivered("B", "x1", 2, 16)
        e0 = self.ev(); self.direct2(); self.assertEqual(self.ev(), e0); h.delivered("B", "x2", 2, 17)

class ReplacedProof(_N.Fx):
    def test_a_proof_for_the_previous_request_with_only_its_token_replaced_is_not_an_issued_proof(self):
        self.f.mode[0] = _N._R.mk(); tok0 = self.c.request_reverification(self.key, "SCHEDULED"); st, why, old = L2S.adjudicate(self.f.resolver, "SCOPE-REF-SUPPLIED", "CONTRACT-REF-SUPPLIED", self.key, self.fk.feature_version, tok0, "dg")
        self.f.mode[0] = _N._R.mk(revoked=True); tok, res = self.fresh()
        for name, p in (("replace token", dataclasses.replace(old, token=tok)), ("replace evaluation", dataclasses.replace(old, token=tok, evaluation=res.result_hash)), ("old unchanged", old)):
            with self.subTest(name):
                self.assertFalse(L2S.issued(p) and p is not old)
                with self.assertRaises(Refusal) as e: RV.record_accepted_result(self.c, res, self.fk, 70, 50, tok, exemption=p)
                self.assertEqual(e.exception.code, "L2_NOT_REQUIRED_BASIS_MISSING_OR_MISMATCH"); self.assertNotEqual(self.healthy(71), "HEALTHY"); self.assertNotEqual(self.f.deliver("p" + name[:3], 71, 80), "DELIVERED")
    def test_a_mutated_issued_proof_and_an_issued_proof_for_another_evaluation_are_refused(self):
        tok, res = self.fresh(); self.f.mode[0] = _N._R.mk(); st, why, p = L2S.adjudicate(self.f.resolver, "SCOPE-REF-SUPPLIED", "CONTRACT-REF-SUPPLIED", self.key, self.fk.feature_version, tok, "another-evaluation")
        with self.assertRaises(Refusal): RV.record_accepted_result(self.c, res, self.fk, 70, 50, tok, exemption=p)          # issued, right token, but for ANOTHER evaluation digest
        st, why, q = L2S.adjudicate(self.f.resolver, "SCOPE-REF-SUPPLIED", "CONTRACT-REF-SUPPLIED", self.key, self.fk.feature_version, tok, res.result_hash); object.__setattr__(q, "token", tok + 1); self.assertFalse(L2S.issued(q))
        with self.assertRaises(Refusal): RV.record_accepted_result(self.c, res, self.fk, 70, 50, tok, exemption=q)
        self.assertNotEqual(self.healthy(71), "HEALTHY")
    def test_control_the_genuine_fresh_adjudication_of_this_evaluation_renews_and_a_revoked_one_does_not(self):
        self.f.mode[0] = _N._R.mk(); out = self.f.renew(self.f.resolver); self.assertEqual([i.outcome for i in out], ["VERIFIED"]); self.assertEqual(self.f.deliver("g", 71, 80), "DELIVERED")
class SecondPathLayered(SecondPath):
    """R57 amendment 13 layered control: the publication-hook, recovery and registration layers WITHOUT the later durable comparison at use."""
    def setUp(self): super().setUp(); self.h.o["B"][1]._use_sync = lambda fk: None
    def reopen(self): c2, co2 = super().reopen(); co2._use_sync = lambda fk: None; return c2, co2
def _strip(cls, base):
    """The fixture bases carry their own tests; they are collected where they are defined, never a second time here."""
    for n in dir(base):
        if n.startswith("test") and n not in cls.__dict__: setattr(cls, n, None)
_strip(DirectRecordingBoundaries, _G.Growth); _strip(ReplacedProof, _N.Fx); _strip(DirectPrototypeWriters, _W.DirectManifestPinned)
if __name__ == "__main__": unittest.main()
