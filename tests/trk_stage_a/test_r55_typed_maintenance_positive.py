"""R55: a GENUINE typed row chain through materialization -> independent verification (typed check) -> acceptance -> publication (typed binding) -> row maintenance (typed port, expression<->typed attribution) -> BOTH actual consumers.
Rows carry the persisted TYPED manifest hash (not the expression hash). Controls: the unrelated BASE delivers while the affected feature stays denied (ancestry UNKNOWN); missing/foreign/corrupt/changed mapping and missing sidecars FAIL closed; restoring returns to PASS.
Limits: SIM profile; the expression<->typed mapping, typed tables (PROVISIONAL) and expression-hash source are SUPPLIED TEST values (real instances HELD); single-process SIM stores. Clears no gate/hold."""
from tests.trk_stage_a import row_profile_typed as RPT
import copy, dataclasses as dc, hashlib
from stage_a.schema import independent as X
from stage_a.schema.encoding import Ref
from stage_a.tracker import row_maintenance as RM, row_acceptance as RA, row_publication as RP, accepted_manifest as AM, typed_manifest_store as TM
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.typed_profile import typed_manifest_check_port
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from stage_a.storage import authority_class as AC
from . import test_r53_row_l2_maintenance as RLM, test_r53_row_route_delivery as RR, test_r53_real_assembly_base as AB, test_schema_annex as SA
from .test_r53_row_acceptance import T, FX, CP, Time, kw as rkw, step_fn, enc, dec, SCHEMA, H as RH, _ref_step, _i_enc, _i_dec
from .test_r53_row_route_delivery import FA, FB, I, R

class Typed(RLM.RowL2):
    """Typed chain. setUp REPLACES the legacy rows (it does not call RowL2.setUp): rows carry the persisted typed hash; accepted/published through the typed check/binding."""
    def setUp(self):
        a = AB.Assembly("build"); self.a = a; self.c, o = a.build(); self.o = o; rig = a.rig; self.rows = RS.PendingRowStore(rig.store, T); self.acc = RA.RowAcceptor(rig.journals, self.rows, T, Time(20), CP()); self.chain = {}
        self.ts = TM.TypedManifestStore(rig.store, SA.T); self.exprs, self.typed, self.map, self.exprof = {}, {}, {}, {}
        for tag, F in (("A", FA), ("B", FB)):
            fk = o[tag][0]; mh = AM.read_accepted_manifest(rig.journals.journal(fk.namespace()), rig.store, fk).manifest_hash; self.exprs[tag] = mh; self.exprof[F] = mh
            th = self.ts.put(SA.manifest(feature_id=F, feature_version=fk.feature_version)).manifest_hash; self.typed[tag] = th; self.map[mh] = th
            fixed = dict(FX, feature_id=F, feature_version=fk.feature_version, quant_manifest_hash=bytes.fromhex(th), instrument_id=I, timeframe_id=I, materialization_version="mrow")
            ch = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.rows); out, ph = [], None
            for i, x in enumerate([1.0, 2.0, 4.0]):
                row, rc = ch.step(step_fn, ph, {"x": x}, **dict(rkw(i, origin=ph is None), event_time=30 + i)); out.append((row, rc)); ph = rc.row_hash
            self.chain[tag] = out
            o[tag][1]._gf = lambda proj, c=self.c, rw=a.raws[tag]: RR._gw(proj, c, rw)
        self.src = dict(RLM.SRC0)
        for t, i in (("A", 0), ("A", 1), ("B", 0), ("B", 1)): self.publish(t, i)
        self.res = {t: self.o[t][1].recover_publication(self.o[t][0]) for t in "AB"}
    def prof(self, src, **o):
        if "typed_manifest_check" in o: o.setdefault("invariant_resolver", RPT.invariant_resolver())            # the typed manifest DECLARES invariant i1; a genuine supplied resolver is part of the typed profile (restoration/controls change it explicitly)
        return super().prof(src, **o)
    def mapping(self, e): return self.map.get(e)
    def port(self, mapping=None, store=None):
        return typed_manifest_check_port(obj_store=store or self.a.rig.store, tables=SA.T, mapping=self.mapping if mapping is None else mapping, expression_hash_of=lambda row: self.exprof.get(row.feature_id))
    def accept_typed(self, h):
        row = self.rows.load(h); pred = None if row.predecessor_row_hash is None else self.rows.load(row.predecessor_row_hash.hex()); xs = {"in0": 1.0, "in1": 2.0, "in2": 4.0}
        res = VR.verify_row_step(row=row, predecessor=pred, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc, resolve_inputs=lambda d: {"declared": [(r, hh, xs[r.target_id.decode()]) for r, hh in d]}, input_symbols={"x": 0},
            recompute_row_hash=lambda r: X.row_hash(RS.independent_dict(T, r), T.enums).hex(), expect_row_hash=h, schema_registry=lambda v: copy.deepcopy(SCHEMA), typed_manifest_check=self.port(), invariant_resolver=RPT.invariant_resolver())
        self.assertEqual(res.verdict, "PASS") if hasattr(res, "verdict") else None
        return self.acc.accept(h, verification_result=res, verification_evidence_ref=Ref("VERIFICATION_EVIDENCE_REF", b"row-step", b"v1", bytes.fromhex(res.result_hash)), currentness_state="CURRENT", status_event="PUBLISHABLE")
    def publish(self, tag, i):
        fk, co = self.o[tag][0], self.o[tag][1]; h = self.chain[tag][i][1].row_hash; self.accept_typed(h)
        return RP.RowPublication(co._path, self.a.rig.journals, self.rows, T, self.a.rig.store, typed_binding=TM.TypedManifestBinding(self.ts, self.mapping)).publish(fk, h, "SIM_CUR", sequence=i + 1, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol"))
    def preg(self, mapping=None, tag="B"): return self.reg(self.prof(self.src, typed_manifest_check=self.port(mapping)), tag)
    def bindingB(self): return self.o["B"][1]._sv[self.o["B"][0].key()]

    def test_genuine_typed_rows_carry_the_typed_hash_not_the_expression_hash_and_the_legacy_profile_cannot_attribute_them(self):
        for t in "AB": self.assertNotEqual(self.typed[t], self.exprs[t]); self.assertEqual(self.chain[t][0][0].quant_manifest_hash.hex(), self.typed[t])
        r = RM.verify_stored_rows(self.reg()); self.assertEqual((r["overall"], r["reason"]), ("UNAVAILABLE", "ACCEPTED_ROWS_ABSENT"), r)               # the #217 gap, now the explicit fail-closed legacy answer: no typed port -> typed rows are NOT silently attributed
    def test_typed_positive_materialization_verification_acceptance_publication_maintenance_and_both_consumers(self):
        b = self.preg(); r = RM.verify_stored_rows(b); self.assertEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertEqual(sorted(v[0] for v in r["rows"].values()), ["PENDING", "VERIFIED", "VERIFIED"])
        self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.delivered("B", "p0", 0, 14); self.delivered("B", "p1", 1, 14)
        self.denied("A", "a0", 0, 14)                                                        # unrelated BASE-like control: A (ancestry UNKNOWN) stays denied even though its typed rows are accepted and published
    def test_missing_foreign_corrupt_or_changed_mapping_fail_closed_for_maintenance_and_both_consumers_and_restoring_returns_to_pass(self):
        self.preg(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); n = 14
        foreign = self.ts.put(SA.manifest(feature_id=FB, feature_version=self.o["B"][0].feature_version, model_profile_id="other")).manifest_hash
        wrongfeat = self.ts.put(SA.manifest(feature_id=bytes(range(100, 116)), feature_version=self.o["B"][0].feature_version)).manifest_hash
        for why, mp in (("unbound", False), ("absent", lambda e: None), ("foreign typed manifest", lambda e: foreign), ("other feature", lambda e: wrongfeat), ("unpersisted", lambda e: "1" * 64)):
            b = self.reg(self.prof(self.src, typed_manifest_check=typed_manifest_check_port(obj_store=self.a.rig.store, tables=SA.T, mapping=None if mp is False else mp, expression_hash_of=lambda row: self.exprof.get(row.feature_id))))
            r = RM.verify_stored_rows(b); self.assertIn(r["overall"], ("FAIL", "UNAVAILABLE"), (why, r)); self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED")
            if why in ("unbound", "absent", "unpersisted"): self.assertEqual(r["overall"], "FAIL", (why, r)); self.assertTrue(any(v[1].startswith("TYPED_MANIFEST_RELATION_UNAVAILABLE:") for v in r["rows"].values()), (why, r))          # an unreadable relation is a FAIL naming it, never a silent omission
            self.assertEqual([x[2] for x in self.maint(n)], ["RECORDED_NOT_PASS"], why); self.denied("B", "n%d" % n, 0, n + 1); n += 2
        self.preg(); self.assertEqual([x[2] for x in self.maint(n)], ["VERIFIED"]); self.delivered("B", "back", 0, n + 1)                                        # restoring the genuine mapping returns to PASS
        key = TM.key(self.typed["B"]); raw, et = self.a.rig.store.get(key); self.a.rig.store.put_if_match(key, bytes([raw[0] ^ 0xFF]) + raw[1:], et)         # the persisted typed manifest is corrupted
        b = self.preg(); r = RM.verify_stored_rows(b); self.assertIn(r["overall"], ("FAIL", "UNAVAILABLE"), r); n += 2; self.assertEqual([x[2] for x in self.maint(n)], ["RECORDED_NOT_PASS"]); self.denied("B", "cor", 0, n + 1)
        raw2, et2 = self.a.rig.store.get(key); self.a.rig.store.put_if_match(key, raw, et2); n += 3; self.preg(); self.assertEqual([x[2] for x in self.maint(n)], ["VERIFIED"]); self.delivered("B", "rest", 0, n + 1)
    def test_missing_final_internal_and_whole_MV_sidecars_fail_closed_on_the_typed_path(self):
        b = self.preg(); h0, h1, h2 = (self.chain["B"][i][1].row_hash for i in (0, 1, 2)); self.assertEqual(RM.verify_stored_rows(b)["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); st = self.a.rig.store._i
        k1 = AC._PREFIX + "pending-row-fields/" + h1; saved1 = st._d.pop(k1); r = RM.verify_stored_rows(b); self.assertEqual((r["overall"], r["rows"][h1[:16]][0]), ("FAIL", "FAIL"), r)         # missing FINAL accepted-row sidecar
        self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); self.denied("B", "f", 0, 14); st._d[k1] = saved1
        k0 = AC._PREFIX + "pending-row-fields/" + h0; saved0 = st._d.pop(k0); r = RM.verify_stored_rows(b); self.assertEqual((r["overall"], r["rows"][h0[:16]][0]), ("FAIL", "FAIL"), r); st._d[k0] = saved0      # missing INTERNAL one
        ks = [AC._PREFIX + "pending-row-fields/" + h for h in (h0, h1, h2)]; saved = [st._d.pop(k) for k in ks]; r = RM.verify_stored_rows(b)                                         # whole MV sidecar set gone
        self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertIn(r["overall"], ("UNAVAILABLE", "FAIL")); self.assertEqual([x[2] for x in self.maint(20)], ["RECORDED_NOT_PASS"]); self.denied("B", "w", 0, 21)
        for k, v in zip(ks, saved): st._d[k] = v
        self.assertEqual(RM.verify_stored_rows(b)["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); self.assertEqual([x[2] for x in self.maint(30)], ["VERIFIED"]); self.delivered("B", "ok", 0, 31)
    def test_a_stored_row_carrying_the_typed_hash_but_another_feature_id_is_not_attributed_to_the_feature(self):
        fv = self.o["B"][0].feature_version; fixed = dict(FX, feature_id=FA, feature_version=fv, quant_manifest_hash=bytes.fromhex(self.typed["B"]), instrument_id=I, timeframe_id=I, materialization_version="mx")
        ch = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.rows); row, rc = ch.step(step_fn, None, {"x": 1.0}, **dict(rkw(0, origin=True), event_time=90))
        b = self.preg(); r = RM.verify_stored_rows(b); self.assertEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertNotIn(rc.row_hash[:16], r["rows"], r)           # same typed hash, other feature_id: not B's row (exact feature identity check)
    def rowset(self, r): return {h: v for h, v in r["rows"].items()}
    def test_a_foreign_mapping_to_another_EXISTING_genuine_feature_cannot_let_that_feature_witness_this_one_and_restoring_returns_to_pass(self):
        b = self.preg(); r0 = RM.verify_stored_rows(b); hb = {self.chain["B"][i][1].row_hash[:16] for i in range(3)}; ha = {self.chain["A"][i][1].row_hash[:16] for i in range(3)}
        self.assertEqual(set(r0["rows"]), hb); self.assertEqual(r0["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); evid0 = r0["evidence"]; self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.delivered("B", "g", 0, 14)         # genuine B row set
        self.map[self.exprs["B"]] = self.typed["A"]                                                                          # the SUPPLIED mapping now points B's expression at A's persisted, valid typed manifest (A chain accepted+published, untouched)
        r = RM.verify_stored_rows(b); self.assertEqual(r["overall"], "FAIL", r); self.assertFalse(set(r["rows"]) & hb and any(v[0] == "VERIFIED" for v in r["rows"].values()), r)       # no VERIFIED row of any feature: A cannot witness B
        self.assertTrue(all(v[0] != "VERIFIED" for v in r["rows"].values()), r); self.assertTrue(any("FEATURE_IDENTITY_NOT_PUBLISHED_BY_THIS_FEATURE" in v[1] for v in r["rows"].values()), r)
        self.assertEqual([x[2] for x in self.maint(15)], ["RECORDED_NOT_PASS"]); self.denied("B", "fm0", 0, 16); self.denied("B", "fm1", 1, 16)
        ra = RM.verify_stored_rows(self.reg(self.prof(self.src, typed_manifest_check=self.port()), tag="A")); self.assertEqual(ra["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); self.assertEqual(set(ra["rows"]), ha)       # A's OWN verification remains valid and separately scoped
        self.map[self.exprs["B"]] = self.typed["B"]; b = self.preg(); r1 = RM.verify_stored_rows(b); self.assertEqual((set(r1["rows"]), r1["overall"], r1["evidence"]), (hb, "VERIFIED_ROWS_EQUAL_RECOMPUTED", evid0)); self.assertEqual([x[2] for x in self.maint(17)], ["VERIFIED"]); self.delivered("B", "rest", 0, 18)
    def test_hiding_every_B_sidecar_under_the_foreign_map_leaves_no_nonempty_A_survivor_that_proves_B_complete(self):
        b = self.preg(); self.map[self.exprs["B"]] = self.typed["A"]; st = self.a.rig.store._i
        for i in range(3): st._d.pop(AC._PREFIX + "pending-row-fields/" + self.chain["B"][i][1].row_hash)
        r = RM.verify_stored_rows(b); self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertTrue(all(v[0] != "VERIFIED" for v in r["rows"].values()), r)
        self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); self.denied("B", "hid", 0, 14)
    def test_a_port_naming_another_features_expression_for_B_rows_fails_closed(self):
        pt = typed_manifest_check_port(obj_store=self.a.rig.store, tables=SA.T, mapping=self.mapping, expression_hash_of=lambda row: self.exprs["A"])        # B rows claimed to belong to A's accepted expression
        r = RM.verify_stored_rows(self.reg(self.prof(self.src, typed_manifest_check=pt))); self.assertEqual(r["overall"], "FAIL", r); self.assertTrue(all(v[0] != "VERIFIED" for v in r["rows"].values()), r)
    def second_mv(self, typed_hash, mv, ev0):
        fv = self.o["B"][0].feature_version; fixed = dict(FX, feature_id=FB, feature_version=fv, quant_manifest_hash=bytes.fromhex(typed_hash), instrument_id=I, timeframe_id=I, materialization_version=mv)
        ch = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.rows); out, ph = [], None
        for i, x in enumerate([1.0, 2.0]):
            row, rc = ch.step(step_fn, ph, {"x": x}, **dict(rkw(i, origin=ph is None), event_time=ev0 + i)); out.append(rc.row_hash); ph = rc.row_hash; self.accept_typed(rc.row_hash)
        return out
    def test_two_accepted_MVs_of_the_same_feature_under_the_SAME_typed_binding_both_verify(self):
        b = self.preg(); extra = self.second_mv(self.typed["B"], "mother", 80); r = RM.verify_stored_rows(b)
        self.assertEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertEqual(set(r["rows"]), {self.chain["B"][i][1].row_hash[:16] for i in range(3)} | {h[:16] for h in extra}); self.assertTrue(all(r["rows"][h[:16]][0] == "VERIFIED" for h in extra))
    def test_a_second_accepted_MV_under_a_DIFFERENT_persisted_typed_hash_cannot_hide_or_replace_the_original_MV_and_restoration_needs_every_required_row_satisfied(self):
        b = self.preg(); base = RM.verify_stored_rows(b); hb = {self.chain["B"][i][1].row_hash[:16] for i in range(3)}; self.assertEqual(set(base["rows"]), hb)
        other = self.ts.put(SA.manifest(feature_id=FB, feature_version=self.o["B"][0].feature_version, model_profile_id="other-live-materialization")).manifest_hash; self.map[self.exprs["B"]] = other; extra = self.second_mv(other, "mother", 80)
                                                                                            # ONLY the supplied mapping changes; the original accepted rows stay accepted/stored/published
        r = RM.verify_stored_rows(b); self.assertEqual(r["overall"], "FAIL", r); self.assertTrue(all(r["rows"][h][0] == "FAIL" and "NOT_UNDER_THE_GOVERNING_TYPED_BINDING" in r["rows"][h][1] for h in hb if h in r["rows"]) and len([h for h in hb if h in r["rows"]]) == 2, r)
        self.assertTrue(all(r["rows"][h[:16]][0] == "VERIFIED" for h in extra), r)                                                      # the sibling survivor is still verified, but cannot certify B complete
        self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); self.denied("B", "mv0", 0, 14); self.denied("B", "mv1", 1, 14)
        st = self.a.rig.store._i; saved = [st._d.pop(AC._PREFIX + "pending-row-fields/" + h) for h in extra]; r = RM.verify_stored_rows(b); self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r)     # sibling sidecars lost: still not PASS
        for h, v in zip(extra, saved): st._d[AC._PREFIX + "pending-row-fields/" + h] = v
        self.map[self.exprs["B"]] = self.typed["B"]; r = RM.verify_stored_rows(b); self.assertEqual(r["overall"], "FAIL", r)          # restoring the ORIGINAL binding does not pass: the second MV's accepted rows now violate it (no silent discard)
        self.assertTrue(all(r["rows"][h[:16]][0] == "FAIL" for h in extra), r); self.assertEqual([x[2] for x in self.maint(15)], ["RECORDED_NOT_PASS"]); self.denied("B", "mv2", 0, 16)
        ra = RM.verify_stored_rows(self.reg(self.prof(self.src, typed_manifest_check=self.port()), tag="A")); self.assertEqual(ra["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED")         # A's own scoped verification unaffected
    def test_relation_unavailable_diagnostics_label_only_this_features_rows_as_failed(self):
        b = self.preg(); self.map.pop(self.exprs["B"]); r = RM.verify_stored_rows(b); ha = {self.chain["A"][i][1].row_hash[:16] for i in range(3)}
        self.assertEqual(r["overall"], "FAIL", r); self.assertFalse(set(r["rows"]) & ha, r)                                           # A's row hashes are NOT listed as B-local failures
    def test_a_changed_source_input_still_fails_the_typed_recomputation_and_restoring_it_passes(self):
        self.preg(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.src["in1"] = 99.0
        r = RM.verify_stored_rows(self.bindingB()); self.assertEqual(r["overall"], "FAIL"); self.assertEqual([x[2] for x in self.maint(15)], ["RECORDED_NOT_PASS"]); self.denied("B", "n", 0, 16)
        self.src["in1"] = 2.0; self.assertEqual([x[2] for x in self.maint(17)], ["VERIFIED"]); self.delivered("B", "back", 0, 18)
    def test_same_instance_recover_publication_then_maintenance_verifies_again_NOT_a_fresh_Composition_or_OS_restart(self):
        self.preg(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); res = self.o["B"][1].recover_publication(self.o["B"][0]); self.assertEqual(res.__class__, self.res["B"].__class__)
        self.res["B"] = res; b = self.preg(); self.assertEqual(RM.verify_stored_rows(b)["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); self.delivered("B", "r", 0, 14)

for _n in [n for n in dir(RLM.RowL2) if n.startswith("test_")]: setattr(Typed, _n, None)         # inherited legacy tests are not rerun here
