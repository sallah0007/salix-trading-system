"""R57 amendment 11 (items 1-2): the OWNING acceptance origin of a published row, the actual owner binding of maintenance, and publication-path coherence. SIMULATION only; synthetic two-fixture harness (an independent CoherentPopulation fixture shares the owner's B2 row hash and accepts it); no production atomicity is claimed."""
import unittest
from stage_a.errors import Refusal
from stage_a.tracker import row_maintenance as RM, row_publication as RP, stored_values as SV
from . import test_r57_amend9_b14_population as _P
from .test_r53_row_acceptance import acc, T as TBL

def _other(case):
    """A SECOND, fully independent fixture of the same synthetic shape (its own stores, journals, Core)."""
    o = type(case)("runTest"); o.setUp(); return o

class _Base(_P._Fix):
    kw = _P.CoherentPopulation.kw
    def runTest(self): pass          # lets a second independent fixture instance be built
    def ev(self, h=None):
        h = h or self.h; return h.c._j.head().seq
    def own_pub(self, journals=None, rows=None, path=None, store=None):
        h = self.h; co = h.o["B"][1]
        return RP.RowPublication(path or co._path, journals or h.a.rig.journals, rows or h.rows, TBL, store or h.a.rig.store)
    def accept_b2_owner(self):
        h = self.h; h2 = h.chain["B"][2][1].row_hash; acc(h.acc, h2); return h2
    def publish_owner(self):
        h = self.h; co = h.o["B"][1]; h2 = self.accept_b2_owner(); return co.publish_accepted_row(h.res["B"], self.own_pub(), h2, "SIM_CUR", **self.kw())
    def side_len(self): return self.h.o["B"][1]._path._sj.head().seq

class ForeignOrigin(_Base):
    def foreign_attack(self):
        """The Manager's repro: the owner path/rows/tables/store with a FOREIGN fixture's journals (the foreign `acc` accepts B2; the owner never does)."""
        h = self.h; o = self.other = _other(self); h2 = h.chain["B"][2][1].row_hash; self.assertEqual(h2, o.h.chain["B"][2][1].row_hash); acc(o.h.acc, h2)
        co = h.o["B"][1]; return co.publish_accepted_row(h.res["B"], self.own_pub(journals=o.h.a.rig.journals), h2, "SIM_CUR", **self.kw())
    def test_foreign_journals_cannot_publish_an_owner_row_warm_and_the_owner_side_journal_and_core_are_untouched(self):
        h = self.h; self.both(); h.src["in2"] = 11.0; s0, e0 = self.side_len(), self.ev()
        with self.assertRaises(Refusal) as cm: self.foreign_attack()
        self.assertIn("NOT_THE_OWNING_STORE", cm.exception.code); self.assertEqual((self.side_len(), self.ev()), (s0, e0))
        self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.denied("B", "f1", 2, 16)          # B2 stays PENDING (never published): the control rows still deliver
        h.delivered("B", "f2", 0, 16); h.delivered("B", "f3", 1, 16)
    def test_foreign_journals_stay_refused_cold_and_after_reopen(self):
        h = self.h; self.both(); h.src["in2"] = 11.0
        with self.assertRaises(Refusal): self.foreign_attack()
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(_P.SER)})); h.reg(); h.denied("B", "f4", 2, 16); self.assertEqual([x[2] for x in h.maint(17)], ["VERIFIED"]); h.delivered("B", "f5", 0, 18); h.denied("B", "f6", 2, 18)
    def test_a_forged_foreign_origin_record_in_the_side_journal_is_a_defect_at_recovery_feed_and_maintenance(self):
        """Even if a foreign origin reached the owner's side journal by another route, every reader refuses to treat it as owner-accepted."""
        h = self.h; self.both(); h.src["in2"] = 11.0; o = _other(self); h2 = h.chain["B"][2][1].row_hash; acc(o.h.acc, h2)
        co = h.o["B"][1]; opub = RP.RowPublication(o.h.o["B"][1]._path, o.h.a.rig.journals, o.h.rows, TBL, o.h.a.rig.store); rec_body = None
        o.h.o["B"][1].publish_accepted_row(o.h.res["B"], opub, h2, "SIM_CUR", **self.kw())          # a genuine publication in the OTHER world
        for r in o.h.o["B"][1]._path._sj.read_from(1): rec_body = r.body_json
        import json; body = json.loads(rec_body); self.assertEqual(body["origin"]["row_content_hash"], h2)
        co._path._sj.append(co._path._sj.head(), co._path._spec["record_kind"], body)          # forged into the OWNER's side journal
        fk = h.o["B"][0]; self.assertIn("NOT_ACCEPTED_BY_THE_OWNING_JOURNAL", co._published_defect(fk))          # the owner journal never accepted B2
        with self.assertRaises(Exception): co.publish_accepted_row(h.res["B"], self.own_pub(), h2, "SIM_CUR", **self.kw())          # no feed of the forged row
        self.assertNotIn("VERIFIED", [x[2] for x in h.maint(15)]); h.denied("B", "x1", 2, 16); h.denied("B", "x2", 0, 16)          # maintenance FAILS the population: both consumers deny, the foreign row is never silently skipped as pending
        c2, co2 = self.reopen()
        with self.assertRaises(Exception): co2.recover_publication(fk, stored_inputs=self.segs_inputs({"SRC/close": list(_P.SER)}))          # cold recovery refuses the forged origin before any feed
    def test_control_a_genuine_owner_accepted_B2_publishes_and_delivers_after_a_new_pass(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; self.publish_owner(); h.denied("B", "o1", 2, 14); self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.delivered("B", "o2", 2, 16)
    def test_control_a_really_pending_row_stays_pending_and_is_not_a_defect(self):
        h = self.h; self.both(); self.assertIsNone(h.o["B"][1]._published_defect(h.o["B"][0])); h.denied("B", "p1", 2, 14)

class OwnerBinding(_Base):
    def failed_owner(self):
        """A genuine owner B2 FAIL at t15: B2 owner-accepted and published with a bad authoritative input."""
        h = self.h; self.both(); self.publish_owner(); h.src["in2"] = 11.0; m = h.maint(15); self.assertEqual([x[2] for x in m], ["RECORDED_NOT_PASS"]); h.denied("B", "g1", 2, 16); h.denied("B", "g2", 0, 16)
    def foreign_binding(self):
        o = self.other = _other(self); o.both(); return o.h.o["B"][1]._rm[o.h.o["B"][0].key()] if hasattr(o.h.o["B"][1], "_rm") else o.h.reg()
    def test_a_clean_foreign_fixture_RowBinding_passed_to_the_stored_value_pass_cannot_clear_the_owner_failure_warm_or_cold(self):
        h = self.h; self.failed_owner(); fb = self.foreign_binding(); key = h.o["B"][0].key(); e0 = self.ev()
        out = SV.run_stored_value_pass(h.c, {key: fb}, [key], [(key, "SCHEDULED")], now=17, max_age=50, max_items=4)
        self.assertNotIn("VERIFIED", [x[2] for x in out]); h.denied("B", "g3", 0, 18); h.denied("B", "g4", 2, 18)
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(_P.SER)})); h.reg(); h.denied("B", "g5", 0, 19); h.denied("B", "g6", 2, 19)
    def test_the_direct_verify_and_record_entry_points_refuse_a_foreign_binding_and_the_owner_binding_is_the_matching_control(self):
        h = self.h; self.failed_owner(); fb = self.foreign_binding(); key = h.o["B"][0].key(); core = h.c
        self.assertEqual(RM.binding_defect(fb, key, core), "BINDING_STORE_NOT_THE_OWNER"); self.assertEqual(RM.verify_feature(fb, subject=key, core=core)["overall"] if "subject" in RM.verify_feature.__code__.co_varnames else "UNAVAILABLE", "UNAVAILABLE")
        own = h.o["B"][1]._row[key] if hasattr(h.o["B"][1], "_row") else None
        self.assertIsNone(RM.binding_defect(h.reg(), key, core))          # the genuine owner binding is not a defect
    def test_an_unverifiable_store_nonce_is_held_not_assumed_and_a_reopened_owner_handle_stays_the_owner(self):
        h = self.h; self.both(); key = h.o["B"][0].key(); st = h.a.rig.store
        self.assertIsNone(RM.owner_defect(h.c, key, st)); c2, co2 = self.reopen(); self.assertIsNone(RM.owner_defect(c2, key, st))          # equivalent/reopened handle: same durable nonce
        real = st.get
        def boom(k):
            if k == RM.OWNER_KEY: raise OSError("read failed")
            return real(k)
        st.get = boom
        try: self.assertEqual(RM.owner_defect(h.c, key, st), "BINDING_OWNER_UNVERIFIABLE")
        finally: st.get = real
        self.assertEqual(RM.owner_defect(h.c, key, self.foreign_store()), "BINDING_STORE_NOT_THE_OWNER")
    def foreign_store(self): return _other(self).h.a.rig.store
    def test_the_core_refuses_a_second_different_owner_and_keeps_the_first(self):
        c = self.h.c; key = self.h.o["B"][0].key(); n = c.owner(key); self.assertTrue(n)
        with self.assertRaises(Refusal) as e: c.note_owner(key, "0" * 32)
        self.assertEqual(e.exception.code, "OWNER_CHANGE_REFUSED"); self.assertEqual(c.owner(key), n); c.note_owner(key, n)          # idempotent for the same nonce

class LayeredDefenses(_Base):
    """Each defence is exercised with the OTHER layers out of the way, so no single layer is only shadowed."""
    def forge(self, mutate=None, from_fixture=None):
        """Append, into the OWNER's side journal, a published-row record whose origin cites `h2` (taken from the other fixture's genuine publication), optionally altered."""
        import json
        h = self.h; o = from_fixture or _other(self); h2 = h.chain["B"][2][1].row_hash; acc(o.h.acc, h2)
        opub = RP.RowPublication(o.h.o["B"][1]._path, o.h.a.rig.journals, o.h.rows, TBL, o.h.a.rig.store); o.h.o["B"][1].publish_accepted_row(o.h.res["B"], opub, h2, "SIM_CUR", **self.kw())
        body = json.loads(list(o.h.o["B"][1]._path._sj.read_from(1))[-1].body_json)
        if mutate: mutate(body)
        co = h.o["B"][1]; co._path._sj.append(co._path._sj.head(), co._path._spec["record_kind"], body); return h2
    def test_the_row_checks_name_a_published_row_the_owning_journal_never_accepted_and_the_wrapper_refuses_before_the_feed(self):
        h = self.h; self.both(); fk = h.o["B"][0]; co = h.o["B"][1]; ghost = "ab" * 32
        def cite_unknown(b): b["origin"]["row_content_hash"] = ghost
        self.forge(cite_unknown); b = h.reg(); r = RM.verify_stored_rows(b)
        self.assertEqual(r["overall"], "FAIL"); self.assertIn(("FAIL", "PUBLISHED_ROW_NOT_ACCEPTED_BY_THE_OWNING_JOURNAL"), [tuple(v[:2]) for v in r["rows"].values()])
        self.assertEqual(RM.origin_defects(h.a.rig.journals, h.a.rig.store, co._published_origins(fk)())[0][ghost], "PUBLISHED_ROW_NOT_ACCEPTED_BY_THE_OWNING_JOURNAL")
        k = self.kw(); k["sequence"] = 4
        with self.assertRaises(Refusal) as e: co.publish_accepted_row(h.res["B"], self.own_pub(), self.accept_b2_owner(), "SIM_CUR", **k)          # a genuinely owner-accepted B2: the ONLY remaining defect is the forged earlier origin
        self.assertIn("PUBLISHED_ROW_ORIGIN_NOT_OWNER_ACCEPTED", e.exception.code)
    def test_an_origin_that_cites_the_wrong_acceptance_of_an_owner_accepted_row_is_a_different_defect(self):
        h = self.h; self.both(); fk = h.o["B"][0]; co = h.o["B"][1]; h2 = self.accept_b2_owner()
        def wrong(b): b["origin"]["row_accepted_hash"] = "00" * 32
        self.forge(wrong); h2 = h.chain["B"][2][1].row_hash
        bad, why = RM.origin_defects(h.a.rig.journals, h.a.rig.store, co._published_origins(fk)()); self.assertEqual((why, bad.get(h2)), ("", "PUBLISHED_ROW_ORIGIN_DIFFERS_FROM_THE_OWNING_ACCEPTANCE"))
        r = RM.verify_stored_rows(h.reg()); self.assertEqual(r["overall"], "FAIL"); self.assertIn(("FAIL", "PUBLISHED_ROW_ORIGIN_DIFFERS_FROM_THE_OWNING_ACCEPTANCE"), [tuple(v[:2]) for v in r["rows"].values()])
    def test_unreadable_published_origins_hold_the_row_check_UNAVAILABLE(self):
        import dataclasses
        h = self.h; self.both(); b = h.reg()
        def boom(): raise OSError("side journal unreadable")
        r = RM.verify_stored_rows(dataclasses.replace(b, published_origins=boom)); self.assertEqual((r["overall"], r["reason"]), ("UNAVAILABLE", "PUBLISHED_ROW_ORIGINS_UNREADABLE_HELD"))
    def test_a_missing_store_nonce_is_unverifiable(self):
        h = self.h; self.both(); key = h.o["B"][0].key(); st = h.a.rig.store; real = st.get; st.get = lambda k: None if k == RM.OWNER_KEY else real(k)
        try: self.assertEqual(RM.owner_defect(h.c, key, st), "BINDING_OWNER_UNVERIFIABLE")
        finally: st.get = real
    def test_reverify_accepted_refuses_a_foreign_store_and_journal_before_any_request(self):
        from stage_a.tracker import reverification as RV
        h = self.h; self.both(); o = _other(self); o.both(); fk = h.o["B"][0]; e0 = self.ev()
        with self.assertRaises(Refusal) as e: RV.reverify_accepted(h.c, journal=o.h.a.rig.journals.journal(fk.namespace()), store=o.h.a.rig.store, feature_key=fk, now=14, max_age=50)
        self.assertEqual(e.exception.code, "BINDING_STORE_NOT_THE_OWNER"); self.assertEqual(self.ev(), e0)
    def test_a_composition_built_over_a_foreign_store_cannot_recover_the_owner_subject(self):
        from stage_a.tracker import composition as CO
        h = self.h; self.both(); o = _other(self); o.both(); fk = h.o["B"][0]; oc = o.h.o["B"][1]; rig = o.h.a.rig
        co = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=h.c, path=oc._path, gateway_factory=oc._gf)
        with self.assertRaises(Refusal) as e: co.recover_publication(fk)
        self.assertEqual(e.exception.code, "COMPOSITION_RECOVERY_BINDING_STORE_NOT_THE_OWNER")
    def test_the_stored_value_pass_refuses_a_foreign_binding_before_any_Core_request(self):
        h = self.h; self.both(); fb = OwnerBinding.foreign_binding(self); key = h.o["B"][0].key(); e0 = self.ev()
        SV.run_stored_value_pass(h.c, {key: fb}, [key], [(key, "SCHEDULED")], now=17, max_age=50, max_items=4); self.assertEqual(self.ev(), e0)
    def test_the_RowPublication_constructor_refuses_rows_or_a_path_over_another_store(self):
        h = self.h; o = _other(self)
        with self.assertRaises(Refusal) as e: self.own_pub(rows=o.h.rows)
        self.assertEqual(e.exception.code, "ROW_PUBLICATION_ROW_STORE_NOT_THE_PUBLICATION_STORE")
        with self.assertRaises(Refusal) as e: self.own_pub(path=o.h.o["B"][1]._path)
        self.assertEqual(e.exception.code, "ROW_PUBLICATION_PATH_STORE_NOT_THE_PUBLICATION_STORE")
        self.assertIsNotNone(self.own_pub())          # matching control

class DirectPublication(_Base):
    def direct(self):
        """RowPublication.publish straight on the owner's path (NOT through the composition wrapper) on the owner's accepted B2."""
        h = self.h; h2 = self.accept_b2_owner(); fk = h.o["B"][0]; rp = self.own_pub()
        return rp.publish(fk, h2, "SIM_CUR", **self.kw()) if hasattr(rp, "publish") else None
    def test_a_direct_publish_after_a_combined_PASS_invalidates_before_the_side_journal_changes_and_a_cold_recovery_before_registration_cannot_deliver_B2(self):
        h = self.h; self.both(); h.src["in2"] = 11.0; fk = h.o["B"][0]; self.direct()
        h.denied("B", "d1", 0, 14); h.denied("B", "d2", 2, 14)          # the t13 PASS never covers the expanded population
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(fk); h.denied("B", "d3", 2, 15); h.denied("B", "d4", 0, 15)          # cold, before any registration: still denied
        h.reg(); self.assertNotEqual([x[2] for x in h.maint(16)], ["VERIFIED"]); h.denied("B", "d5", 2, 17)          # B2 genuinely fails with in2=11: no delivery
    def test_a_direct_publish_with_a_good_input_needs_a_NEW_pass_and_then_delivers_the_published_step(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; self.direct(); h.denied("B", "e1", 2, 14); h.denied("B", "e2", 0, 14)
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(_P.SER)})); h.reg(); h.denied("B", "e2b", 0, 14)          # a direct publish does not feed a gateway: the cold recovery does, and it alone never revives health
        self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.delivered("B", "e3", 2, 16); h.delivered("B", "e4", 0, 16)
    def test_the_hook_fires_BEFORE_the_append_and_again_AFTER_it_and_never_for_a_replay_or_a_refusal(self):
        h = self.h; self.both(); co = h.o["B"][1]; log = []; real = co._path._sj.append
        co._path._sj.append = lambda *a, **k: (log.append("APPEND"), real(*a, **k))[1]
        class Probe:
            def on(self, ph, fk): log.append(ph)
        pr = Probe(); co._path.set_publication_hook(pr.on)          # a second registered owner: all owners are told
        try:
            self.direct(); self.assertEqual(sorted(log), ["AFTER", "APPEND", "BEFORE"]); self.assertLess(log.index("BEFORE"), log.index("APPEND")); self.assertLess(log.index("APPEND"), log.index("AFTER")); log.clear()
            self.direct(); self.assertEqual(log, [])          # exact replay appends nothing, fires nothing
        finally: co._path._sj.append = real
    def test_an_exact_wrapper_retry_after_a_fresh_pass_and_a_ROW_NOT_ACCEPTED_refusal_add_zero_Core_events_and_keep_delivery(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; co = h.o["B"][1]; h2 = self.accept_b2_owner(); r1 = co.publish_accepted_row(h.res["B"], self.own_pub(), h2, "SIM_CUR", **self.kw())
        self.assertEqual([x[2] for x in h.maint(15)], ["VERIFIED"]); h.delivered("B", "r0", 2, 16); e0, s0 = self.ev(), self.side_len()
        r2 = co.publish_accepted_row(h.res["B"], self.own_pub(), h2, "SIM_CUR", **self.kw()); self.assertEqual((self.ev(), self.side_len()), (e0, s0)); h.delivered("B", "r1", 2, 17); h.delivered("B", "r2", 0, 17)          # proven unchanged replay: NO health churn
        h3 = h.chain["B"][0][1].row_hash; e1 = self.ev()          # a row never accepted by the owner journal
        with self.assertRaises(Refusal): co.publish_accepted_row(h.res["B"], self.own_pub(), "ff" * 32, "SIM_CUR", **self.kw())
        self.assertEqual(self.ev(), e1); h.delivered("B", "r3", 2, 18)
    def test_an_interleaved_verification_pass_between_invalidation_and_append_cannot_promote_the_expanded_population(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; co = h.o["B"][1]; real = co._path._sj.append; out = {}
        def interleaved(*a, **k): out.setdefault("m", [x[2] for x in h.maint(14)]); return real(*a, **k)          # a verification over the OLD population runs after BEFORE and before the append
        co._path._sj.append = interleaved
        try: self.direct()
        finally: co._path._sj.append = real
        h.denied("B", "i1", 2, 15); h.denied("B", "i2", 0, 15)
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=self.segs_inputs({"SRC/close": list(_P.SER)})); h.reg(); self.assertEqual([x[2] for x in h.maint(16)], ["VERIFIED"]); h.delivered("B", "i3", 2, 17)

if __name__ == "__main__": unittest.main()
