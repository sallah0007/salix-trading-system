"""R56 ONE-WORKER cold chain (see r56_cold_chain.py): parent seeds ONE shared TEST FileObjectStore; a SEPARATE OS process reconstructs Core/rows/publication/view/ML registries from that directory only and calls the ACTUAL MLConsumerPath.consume(feature_view=...)."""
import dataclasses, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.core.tracker_core import TrackerCore
from stage_a.storage.file_object_store import FileObjectStore
from . import test_r53_ml_view_in_consumer_path as MV
from . import r56_cold_chain as CC
from .r56_consume_world import summ
ROOT = pathlib.Path(__file__).resolve().parents[2]
def child(d, mode="positive"):
    r = subprocess.run([sys.executable, "-B", "-m", "tests.trk_stage_a.r56_cold_chain", str(d), mode], capture_output=True, text=True, cwd=str(ROOT), env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: raise AssertionError((r.stdout[-400:], r.stderr[-900:]))
class ColdParent(MV.ViewInPath):
    def setUp(self):
        super().setUp(); self.fs = self.rig.raw_store; self.c = CC.core_over(self.rig.store, "wP")
    def ml_registries(self): return CC.registries(self.fs, True)
    def final_raw(self): return self.fs
    def view_store(self): return CC.TM.FeatureViewStore({"ml-writer"}, durable=(self.fs, CC.enc, CC.dec))
    def seed_distinct(self):
        """A DISTINCT feature (mom3) accepted+published through its OWN composition/path over the SAME Core and store; its consume outcome (required upstream not delivered -> excluded) is the parent's reference for the distinct-feature control."""
        from .test_r41_separated_caller import supplied, AP, ver, _entry, R, I
        from .test_r53_row_route_delivery import GTAB, _gw
        pa, fka, coa = self._A; self.assertEqual((fka.feature_id, fka.feature_version), (CC.FKA.feature_id, CC.FKA.feature_version)); coa._up = {fka.key(): ("UP",)}; ver(self.c, "UP", version="1", at=9, age=50)
        ra = coa.accept_and_publish(pa, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc); self.assertEqual(ra.status, "PUBLISHED_SIMULATION"); coa._gf = lambda proj: _gw(proj, self.c, self.final_raw())
        self.c.declare_ancestry_complete(fka.key(), "src"); b = CC.G.HealthBinding(CC.FA_ID, fka.feature_version, I, I); self.c.associate_subject(fka.key(), b, "assoc")
        ea = _entry(fid=CC.FA_ID, ver=fka.feature_version); ha = self.c.gateway_health(fka.key(), fka.feature_version, 12, R("hl-A1"), 11, binding=b, require_ancestry=True)
        oa = coa.gateway.resolve_window("ml-A1", CC.FI("ML", "BIND-A1", "XAUUSD", "A1"), ea, I, I, 3, 20, ha); self.assertEqual(type(oa).__name__, "NonDeliveryResolution")
        reg, wf, dsr, auth = (self.parts[k] for k in ("reg", "wf", "dsr", "auth"))
        fr = CC.facts_record(CC.FA_ID, "1"); j = CC.joins_from(fr, ea, "BIND-A1", "G1", reg.manifest_of("G1"), reg)
        from stage_a.ml import consumer_path as CP
        from .test_r43_ml_integration import NONE_, EXCL
        from .test_r29_generation_lifecycle import ev
        x = CP.MLConsumerPath(gateway=coa.gateway, final_store=coa.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=GTAB).consume("w", dsr.manifest("D1"), ea, oa, "ml-A1", joins=j, row_id="row-A1", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, health=CC.health_from(fr, ea), catalog_snapshot={(ea.feature_id.hex(), ea.feature_version): tuple(fr["catalog"])})
        self.distinct = summ(x)
        # a genuinely USABLE separate feature (mom5): no required upstream, accepted+published, own window, own facts; delivered through the ACTUAL consume
        pc, fkc, coc = self._C; self.assertEqual((fkc.feature_id, fkc.feature_version), (CC.FKC.feature_id, CC.FKC.feature_version))
        coc._gf = lambda proj: _gw(proj, self.c, self.final_raw())                                                              # BEFORE accept: the gateway must be built over the GTAB tables and the durable final store
        rc = coc.accept_and_publish(pc, supplied(feature_id=CC.FC_ID), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc); self.assertEqual(rc.status, "PUBLISHED_SIMULATION")
        self.c.declare_ancestry_complete(fkc.key(), "src"); bc = CC.G.HealthBinding(CC.FC_ID, fkc.feature_version, I, I); self.c.associate_subject(fkc.key(), bc, "assoc")
        ec = _entry(fid=CC.FC_ID, ver=fkc.feature_version); hc = self.c.gateway_health(fkc.key(), fkc.feature_version, 12, R("hl-C1"), 11, binding=bc, require_ancestry=True)
        oc = coc.gateway.resolve_window("ml-C1", CC.FI("ML", "BIND-C1", "XAUUSD", "C1"), ec, I, I, 3, 20, hc); self.assertEqual(type(oc).__name__, "Binding")
        frc = CC.facts_record(CC.FC_ID, "1")
        x = CP.MLConsumerPath(gateway=coc.gateway, final_store=coc.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=GTAB).consume("w", dsr.manifest("D1"), ec, oc, "ml-C1", joins=CC.joins_from(frc, ec, "BIND-C1", "G1", reg.manifest_of("G1"), reg), row_id="row-C1", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, health=CC.health_from(frc, ec), catalog_snapshot={(ec.feature_id.hex(), ec.feature_version): tuple(frc["catalog"])})
        self.usable_sep = summ(x); self.assertEqual(self.usable_sep["blockers"], []); self.assertTrue(self.usable_sep["usable"]); self.assertFalse(self.usable_sep["qualified"])
    def seed_issuer(self):
        """The ISSUER/H1/H2 window (I1) on the affected feature: stored Event/Context facts in the SHARED store, the ORIGINAL requested H1 and the issued ResponsePackage persisted as TEST request evidence."""
        from .test_r41_separated_caller import _entry, R, I
        from .test_r13_context_resolver import ev as cev, daily
        from .test_r53_row_route_delivery import GTAB
        from .test_r43_ml_integration import NONE_, EXCL
        from .test_r29_generation_lifecycle import ev
        pt = self.parts; cob, fkb, reg, wf, dsr, auth = (pt[k] for k in ("cob", "fkb", "reg", "wf", "dsr", "auth")); gw = cob.gateway; self.assertTrue(hasattr(gw.final_store, "recover"))
        s_ = CC.ctx_store(self.fs); s_.put(daily()); s_.put(cev("E1")); h1 = CC.mlh1(); h1.update(REQUEST_ID="ml-I1", MANIFEST_OR_DATASET_BINDING_ID="BIND-I1")
        gw.binding_registry = CC.BR.FinalBindingRegistry(self.fs); h2 = CC.h2_from(self.fs, h1)
        hb = CC.G.HealthBinding(CC.FB, fkb.feature_version, I, I); self.c.associate_subject(fkb.key(), hb, "assoc-I1"); e = _entry(fid=CC.FB, ver=fkb.feature_version)
        hl = self.c.gateway_health(fkb.key(), fkb.feature_version, 12, R("hl-I1"), 11, binding=hb, require_ancestry=True)
        o = gw.resolve_window("ml-I1", CC.FI("ML", "BIND-I1", "XAUUSD", "I1"), e, I, I, 3, 20, hl, consumer_h1=h1, context_h2=h2); self.assertEqual(type(o).__name__, "Binding")
        rm = CC.req_manifests(gw); fk = (e.feature_id.hex(), int(e.feature_version)); rm.register("ml-I1", CC.req(consumer="ML", features=((fk[0], fk[1], "REQUIRED"),), timeframes=("H4",)))
        iss = CC._issuer(gw, rm, formula_identity_of=CC.MLF, durable=self.fs); pkg = iss.issue("ml-I1", {fk: "ml-I1"}, query_asof=15)
        self.assertTrue(self.fs.put_if_absent(CC.H1_KEY, json.dumps(h1, sort_keys=True).encode())); self.assertTrue(self.fs.put_if_absent(CC.PKG_KEY, json.dumps(dataclasses.asdict(pkg)).encode()))
        fr = CC.facts_record(CC.FB, "1")
        from stage_a.ml import consumer_path as CP
        x = CP.MLConsumerPath(gateway=gw, final_store=gw.final_store, authority=auth, generations=reg, writer=wf, tables=GTAB, issuer=iss).consume("w", dsr.manifest("D1"), e, o, "ml-I1", joins=CC.joins_from(fr, e, "BIND-I1", "G1", reg.manifest_of("G1"), reg), row_id="row-I1", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, health=CC.health_from(fr, e), catalog_snapshot={(e.feature_id.hex(), e.feature_version): tuple(fr["catalog"])}, response_package=pkg, response_context=CC.RCTX, consumer_h1=h1, context_h2=h2)
        self.issuer_c1 = summ(x); self.h1 = h1; self.pkg = pkg
    def seed(self):
        self._C = self._feature("mom5", 3); self._A = self._feature("mom3", 1)                                                                                  # created BEFORE build(): a later _feature() would fence this one's claims writer
        go, fv, m, st, res = self.build(); self.go = go; self.seed_distinct(); self.seed_issuer(); self.pin = m.replay_identity; self.m = m
        self.assertTrue(self.fs.put_if_absent(CC.PIN_KEY, self.pin.encode()))                                                  # the ORIGINAL requested identity, persisted as labelled TEST request evidence (separately from the view)
        for fid_ in (CC.FB, CC.FA_ID, CC.FC_ID): self.assertTrue(self.fs.put_if_absent(CC.FACTS_KEY + "/" + fid_.hex(), json.dumps(CC.facts_record(fid_, "1"), sort_keys=True).encode()))                                       # labelled SUPPLIED fact inputs (joins/catalog/health), persisted
        self.fv = fv = dict(fv, expected_replay_identity=self.pin); return go, fv, m, st, res
    def parent(self):
        go, fv, m, st, res = self.seed(); sc = CC.snap_core(self.rig.store, "wP")
        for n, tf, av in (("P4", "H4", 5), ("P1", "H1", 8)): CC.snap_put(sc, tf, n, av, "ORIGINAL_AS_OBSERVED")
        self.snap, st_ = CC.snap_compose(sc); self.assertEqual(st_, "RESOLVED")
        return {"exact": summ(go("exact", feature_view=fv)), "legacy_same_feature_no_view": summ(go("legacy")), "exact_snapshot": summ(go("exact", feature_view=fv, snapshot=self.snap))}
    def test_a_new_os_worker_reconstructs_from_the_directory_only_and_consumes_with_the_recovered_view_equal_to_the_parent(self):
        par = self.parent(); self.assertEqual(par["exact"]["blockers"], []); self.assertTrue(par["exact"]["usable"]); self.assertFalse(par["exact"]["qualified"])
        w = child(self.fs._r); self.assertNotIn("fatal", w, w); self.assertNotIn("fatal_refused", w, w)
        self.assertEqual(w["exact_window"], "Binding"); self.assertEqual(w["legacy_window"], "Binding"); self.assertEqual(w["recovered"]["view_rows"], 2)
        self.assertEqual(w["exact"], par["exact"]); self.assertEqual(w["exact_again"], par["exact"]); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])      # repeat/idempotent; the same-feature no-view legacy window equals the parent's (NOT an independent feature)
        self.assertGreater(w["recovered"]["core_head"], 0)
        for n_ in ("exact", "exact_again", "exact_snapshot"): self.assertNotIn("TRACKER_ML_VIEW_IDENTITY_NOT_PINNED_HELD", w[n_]["held"], n_)                  # the ORIGINAL requested identity was read back from the store and fed to the existing expected_replay_identity
        self.assertEqual(w["distinct_window"], "NonDeliveryResolution"); self.assertEqual(w["distinct_feature"], self.distinct); self.assertEqual(self.distinct["blockers"], ["ROW_EXCLUDED_REQUIRED_DEPENDENCY_NOT_DELIVERED"]); self.assertFalse(self.distinct["usable"])   # a genuinely DISTINCT feature (mom3) through the actual consume: same outcome as the parent
        self.assertEqual(self.issuer_c1["blockers"], [], self.issuer_c1); self.assertTrue(self.issuer_c1["usable"]); self.assertFalse(self.issuer_c1["qualified"]); self.assertEqual(w["issuer_c1_window"], "Binding"); self.assertEqual(w["issuer_c1_evaluations"], 0); self.assertEqual(w["issuer_c1"], self.issuer_c1); self.assertTrue(w["h1_final"])   # issuer/H1/H2 on the recovered chain: no re-evaluation, equal to the parent
        self.assertEqual(w["usable_separate_feature_window"], "Binding"); self.assertEqual(w["usable_separate_feature"], self.usable_sep)       # a USABLE separate feature delivered through the actual consume in the NEW worker (BEFORE any tampering)
        self.assertEqual(w["snapshot_state"], "RESOLVED"); self.assertEqual(w["snapshot_hash"], self.snap["resolved_manifest_hash"]); self.assertEqual(w["exact_snapshot"], par["exact_snapshot"]); self.assertEqual(par["exact_snapshot"]["blockers"], [])      # the same composition re-resolved from the REPLAYED snapshot Core
    # ---- negatives/restoration: each runs a SEPARATE OS worker over a COPY of the seeded directory, tampered ONLY through the store's public CAS (or file removal for 'missing')
    def copy_of(self, tag):
        d2 = pathlib.Path(self.fs._r + "-" + tag); shutil.copytree(self.fs._r, d2); self.addCleanup(shutil.rmtree, d2, True); return d2
    def tamper(self, d2, key, f):
        fs2 = FileObjectStore(d2); g = fs2.get(key); self.assertIsNotNone(g, key); self.assertTrue(fs2.put_if_match(key, f(g[0]), g[1])); return g[0]
    def keys(self, d2, prefix): return [k for k in FileObjectStore(d2).list_prefix(prefix)]
    def flip(self, b): return b[:-1] + bytes([b[-1] ^ 1])
    def test_view_row_transition_core_negatives_exact_restoration_and_same_feature_no_view_control(self):
        par = self.parent(); hs = self.parts["hs"]; good = child(self.fs._r); self.assertEqual(good["exact"], par["exact"])
        # 1. corrupt VIEW record
        d = self.copy_of("view"); k = self.keys(d, "ml/featureview/")[0]; orig = self.tamper(d, k, self.flip); w = child(d)
        self.assertEqual(w["distinct_feature"], self.distinct, w); self.assertEqual(w["usable_separate_feature"], self.usable_sep, w); self.assertEqual(w["exact"], {"refused": "FEATURE_VIEW_DURABLE_DECODE_FAILED"}, w); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])                       # the unrelated legacy BASE still delivers, identical to the parent's
        self.tamper(d, k, lambda b: orig); self.assertEqual(child(d)["exact"], par["exact"])                                                                         # exact restoration
        # 2. MISSING view record (file removed from the copy) -> HELD/denied, not promoted by absence
        d = self.copy_of("noview"); fsx = FileObjectStore(d); os.remove(fsx._p(k)); w = child(d); self.assertEqual(w["exact"]["blockers"], ["TRACKER_ML_VIEW_NOT_REGISTERED"], w); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])
        # 2b. REQUIRED pin record (labelled TEST request evidence): missing / undecodable / empty / foreign pin on the EXACT route; legacy no-view path unchanged; exact restoration
        d = self.copy_of("pin"); self.assertEqual(w_ok := child(d)["exact_pin_state"], "OK"); pk = CC.PIN_KEY; fsp = FileObjectStore(d); os.remove(fsp._p(pk)); w = child(d)
        self.assertEqual(w["exact_pin_state"], "MISSING", w); self.assertNotIn("exact", w); self.assertNotIn("exact_snapshot", w); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])   # NOT silently legacy-unpinned-usable
        self.assertTrue(fsp.put_if_absent(pk, b"\xff\xfe")); w = child(d); self.assertEqual(w["exact_pin_state"], "MALFORMED", w); self.assertNotIn("exact", w)
        self.tamper(d, pk, lambda b: b""); self.assertEqual(child(d)["exact"]["blockers"], ["TRACKER_ML_VIEW_PIN_INVALID"])
        self.tamper(d, pk, lambda b: b"0" * 64); w = child(d); self.assertEqual(w["exact"]["blockers"], ["TRACKER_ML_VIEW_IDENTITY_PIN_MISMATCH"], w); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])
        self.tamper(d, pk, lambda b: self.pin.encode()); w = child(d); self.assertEqual(w["exact"], par["exact"]); self.assertEqual(w["exact_snapshot"], par["exact_snapshot"])                                  # exact restoration
        # 3a. GENUINE foreign same-id view: different body AND a RECOMPUTED valid replay identity (internally consistent) -> only the persisted ORIGINAL pin can refuse it
        d = self.copy_of("foreign-genuine"); m = CC.dec(FileObjectStore(d).get(k)[0]); alien = dataclasses.replace(m, target_id="tgt-ALIEN"); alien = dataclasses.replace(alien, replay_identity=CC.ident(CC.TM._body(alien))); self.assertNotEqual(alien.replay_identity, m.replay_identity)
        orig = self.tamper(d, k, lambda b: CC.enc(alien)); w = child(d)
        self.assertIn("TRACKER_ML_VIEW_IDENTITY_PIN_MISMATCH", w["exact"]["blockers"], w); self.assertNotIn("TRACKER_ML_DUTY_p349_FAIL", w["exact"]["blockers"], w); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])
        self.tamper(d, k, lambda b: orig); self.assertEqual(child(d)["exact"], par["exact"])
        # 3b. (p349 corruption detection only) valid codec bytes of a DIFFERENT body, replay identity NOT recomputed
        d = self.copy_of("foreign"); m = CC.dec(FileObjectStore(d).get(k)[0]); alien = dataclasses.replace(m, target_id="tgt-ALIEN"); orig = self.tamper(d, k, lambda b: CC.enc(alien)); w = child(d)
        self.assertIn("TRACKER_ML_DUTY_p349_FAIL", w["exact"]["blockers"], w); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"]); self.tamper(d, k, lambda b: orig); self.assertEqual(child(d)["exact"], par["exact"])
        # 4. corrupt stored ROW (the view's first declared row)
        d = self.copy_of("row"); rk = "SIMULATION/pending-row/" + hs[0]; orig = self.tamper(d, rk, self.flip); w = child(d)
        self.assertEqual(w["exact_window"]["exc"], "IntegrityFailure", w); self.assertIn("stored row bytes do not hash", w["exact_window"]["msg"]); self.assertNotIn("exact", w)                    # the OWNING row-store integrity check refuses; no consume happened
        self.tamper(d, rk, lambda b: orig); self.assertEqual(child(d)["exact"], par["exact"])
        # 5. corrupt committed ROW_ACCEPTED transition journal record of the view's row namespace
        d = self.copy_of("trans"); tk = sorted(k2 for k2 in self.keys(d, "SIMULATION/journal/rowtx/") if "/6d726f77/" in k2)[0]; orig = self.tamper(d, tk, self.flip); w = child(d)
        self.assertEqual(w["exact_window"], "Binding"); self.assertEqual(w["exact"]["exc"], "IntegrityFailure", w); self.assertIn("malformed persisted record", w["exact"]["msg"])          # unparseable committed ROW_ACCEPTED record: the bridge read fails closed (no delivery); R82: now a TYPED IntegrityFailure (was an untyped JSONDecodeError)
        d2 = self.copy_of("trans2"); self.tamper(d2, tk, lambda b: b.replace(b"e", b"f", 1)); w2 = child(d2); self.assertEqual(w2["exact"]["exc"], "IntegrityFailure", w2); self.assertIn("record hash mismatch", w2["exact"]["msg"])   # content-preserving change: the OWNING journal hash check refuses
        self.tamper(d, tk, lambda b: orig); self.assertEqual(child(d)["exact"], par["exact"])
        # 5b. corrupt SNAPSHOT-Core journal record -> the composition does not re-resolve as the same snapshot
        d = self.copy_of("snap"); sk = self.keys(d, "SIMULATION/journal/snap-core/")[1]; orig = self.tamper(d, sk, lambda b: b.replace(b"e", b"f", 1)); w = child(d); self.assertEqual(w["snapshot_state"]["exc"], "IntegrityFailure", w); self.assertNotIn("exact_snapshot", w)
        self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"]); self.assertEqual(w["exact"], par["exact"]); self.tamper(d, sk, lambda b: orig); self.assertEqual(child(d)["exact_snapshot"], par["exact_snapshot"])
        # 6. corrupt CORE journal record: the Core must not replay as the same healthy Core
        d = self.copy_of("core"); ck = self.keys(d, "SIMULATION/journal/core-ml/")[2]; orig = self.tamper(d, ck, lambda b: b.replace(b"e", b"f", 1)); w = child(d); self.assertEqual(w.get("fatal"), "IntegrityFailure", w)                  # valid-JSON content change: the stored hash must refuse the replay
        d_bad = self.copy_of("core2"); self.tamper(d_bad, self.keys(d_bad, "SIMULATION/journal/core-ml/")[2], self.flip); self.assertIn(child(d_bad).get("fatal"), ("JSONDecodeError", "IntegrityFailure"))      # unparseable record also fails closed, never replays
        self.tamper(d, ck, lambda b: orig); self.assertEqual(child(d)["exact"], par["exact"])
    def test_persisted_join_catalog_health_fact_inputs_missing_malformed_foreign_changed_refuse_on_the_owning_check_and_restore(self):
        par = self.parent(); self.assertTrue(par["exact"]["usable"]); w0 = child(self.fs._r); self.assertEqual(w0["exact"], par["exact"]); self.assertEqual(w0["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])      # positive: values RECOVERED from the stored record
        K = CC.FACTS_KEY + "/" + CC.FB.hex()
        def mutated(tag, f):
            d = self.copy_of(tag); fsx = FileObjectStore(d); g = fsx.get(K); r = json.loads(g[0]); f(r); self.assertTrue(fsx.put_if_match(K, json.dumps(r, sort_keys=True).encode(), g[1])); return d, g[0]
        for tag, f, code in (("j1", lambda r: r["j1"].update(dataset_manifest_hash="h-X"), "JOIN_J1_DATASET_MANIFEST_MISMATCH"), ("j2", lambda r: r["j2"].update(formula_hash="zz"), "JOIN_J2_INCLUDED_FEATURES_MISMATCH"), ("j6", lambda r: r["j6"].update(consulted_available_asof=500), "JOIN_J6_RESEARCH_FAMILY_EXPOSURE_MISMATCH"),
                             ("catalog", lambda r: r.update(catalog=["d", "f", "x"]), "JOIN_J2_INCLUDED_FEATURES_MISMATCH"), ("closure", lambda r: r["health"].update(closure=[]), "HEALTH_REFUSE_ENTRY_NOT_IN_CONSUMER_CLOSURE")):
            d, orig = mutated(tag, f); w = child(d)
            for n in ("exact", "exact_again", "exact_snapshot", "legacy_same_feature_no_view"): self.assertEqual(w[n]["blockers"], [code], (tag, n, w)); self.assertFalse(w[n]["usable"])
            self.assertEqual(w["usable_separate_feature"], self.usable_sep, (tag, w)); self.assertEqual(w["distinct_feature"], self.distinct, (tag, w))                                          # blast radius: the DISTINCT feature (own facts, own window) is unaffected
            FileObjectStore(d); fsx = FileObjectStore(d); g = fsx.get(K); self.assertTrue(fsx.put_if_match(K, orig, g[1])); w = child(d); self.assertEqual(w["exact"], par["exact"]); self.assertEqual(w["exact_snapshot"], par["exact_snapshot"])   # exact restoration
        d, orig = mutated("failed", lambda r: r["health"].update(failed=[CC.FB.hex()])); w = child(d); self.assertEqual(w["exact"], {"refused": "FAILED_SUBJECT_NOT_AN_IDENTITY"}, w)                                            # the owning Health check refuses a non-identity failed subject
        d, orig = mutated("foreign", lambda r: r.update(feature_version=99)); w = child(d)
        for n in ("exact", "exact_again", "exact_snapshot", "legacy_same_feature_no_view"): self.assertEqual(w[n], {"facts_held": "FOREIGN"}, (n, w))
        d, orig = mutated("missing", lambda r: None); os.remove(FileObjectStore(d)._p(K)); w = child(d)
        for n in ("exact", "exact_again", "exact_snapshot", "legacy_same_feature_no_view"): self.assertEqual(w[n], {"facts_held": "MISSING"}, (n, w))
        fsx = FileObjectStore(d); self.assertTrue(fsx.put_if_absent(K, b"{not json")); w = child(d)
        for n in ("exact", "exact_again", "exact_snapshot", "legacy_same_feature_no_view"): self.assertEqual(w[n], {"facts_held": "MALFORMED"}, (n, w))
        g = fsx.get(K); self.assertTrue(fsx.put_if_match(K, orig, g[1])); w = child(d); self.assertEqual(w["exact"], par["exact"]); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"])
        # NOT asserted (no owning consumer compares them in this fixture; a changed value is silently accepted): J3 EVIDENCE_REF, health.unread
    def test_DELETED_row_and_transition_records_refuse_on_the_owning_check_and_exact_restoration(self):
        par = self.parent(); hs = self.parts["hs"]; good = child(self.fs._r); self.assertEqual(good["exact"], par["exact"])
        def deleted(tag, key):
            d = self.copy_of(tag); fsx = FileObjectStore(d); g = fsx.get(key); self.assertIsNotNone(g, key); data = g[0]; os.remove(fsx._p(key)); self.assertIsNone(fsx.get(key)); return d, fsx, data
        pk = lambda h: "SIMULATION/pending-row/" + h
        # window's own row (hs[0]) deleted: the window cannot be resolved (publication/row-chain predecessor check); nothing is consumed on the exact route
        d, fsx, data = deleted("delrow0", pk(hs[0])); w = child(d)
        self.assertEqual(w["exact_window"]["exc"], "Refusal", w); self.assertIn("PREDECESSOR_NOT_COMMITTED " + hs[0], w["exact_window"]["msg"]); self.assertNotIn("exact", w); self.assertNotIn("exact_snapshot", w)
        self.assertTrue(fsx.put_if_absent(pk(hs[0]), data)); self.assertEqual(child(d)["exact"], par["exact"])                                  # exact restoration
        # the view's OTHER declared row (hs[1]) deleted: the exact consume is refused by the owning row-chain check
        d, fsx, data = deleted("delrow1", pk(hs[1])); w = child(d)
        for n in ("exact", "exact_again", "exact_snapshot"): self.assertEqual(w[n], {"refused": "PREDECESSOR_NOT_COMMITTED"}, (n, w))
        self.assertTrue(fsx.put_if_absent(pk(hs[1]), data)); w = child(d); self.assertEqual(w["exact"], par["exact"]); self.assertEqual(w["exact_snapshot"], par["exact_snapshot"])
        # each committed ROW_ACCEPTED transition record deleted: the owning journal integrity check refuses (HEAD references a missing record); no clean delivery
        d0 = self.copy_of("tlist"); tks = sorted(k2 for k2 in self.keys(d0, "SIMULATION/journal/rowtx/") if "/6d726f77/" in k2); self.assertEqual(len(tks), 2)
        for i, tk in enumerate(tks):
            d, fsx, data = deleted("deltx%d" % i, tk); w = child(d)
            for n in ("exact", "exact_snapshot"): self.assertEqual(w[n]["exc"], "IntegrityFailure", (i, n, w)); self.assertIn("HEAD references missing record", w[n]["msg"])
            self.assertTrue(fsx.put_if_absent(tk, data)); w = child(d); self.assertEqual(w["exact"], par["exact"]); self.assertEqual(w["exact_snapshot"], par["exact_snapshot"])
    def test_ISSUER_H1_H2_missing_foreign_changed_request_evidence_context_facts_and_issued_records_refuse_on_the_owning_check_and_restore(self):
        par = self.parent(); good = child(self.fs._r); self.assertEqual(good["issuer_c1"], self.issuer_c1); self.assertEqual(good["issuer_c1_evaluations"], 0)
        def chg(tag, key, f):
            d = self.copy_of(tag); fx = FileObjectStore(d); g = fx.get(key); self.assertIsNotNone(g, key); self.assertTrue(fx.put_if_match(key, f(g[0]), g[1])); return d, fx, key, g[0]
        def back(fx, key, orig): g = fx.get(key); self.assertTrue(fx.put_if_match(key, orig, g[1]))
        def refused(w, code): self.assertEqual(w["issuer_c1"], {"refused": code}, w); self.assertEqual(w["usable_separate_feature"], self.usable_sep); self.assertEqual(w["legacy_same_feature_no_view"], par["legacy_same_feature_no_view"]); self.assertEqual(w["exact"], par["exact"])   # the unrelated/other routes are untouched
        jl = lambda b, **k: json.dumps({**json.loads(b), **k}, sort_keys=True).encode()
        # request evidence: the ORIGINAL H1 and the issued package are required; a changed/foreign one is refused by the owning check
        d, fx, key, orig = chg("pkg", CC.PKG_KEY, lambda b: jl(b, query_asof=16)); refused(child(d), "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"); back(fx, key, orig); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        d, fx, key, orig = chg("h1chg", CC.H1_KEY, lambda b: jl(b, COVERAGE_BASIS="other")); refused(child(d), "H2_DISAGREES_WITH_H1_CONTEXT"); back(fx, key, orig); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        d, fx, key, orig = chg("h1foreign", CC.H1_KEY, lambda b: jl(b, MANIFEST_OR_DATASET_BINDING_ID="BIND-X")); refused(child(d), "IDENTITY_BINDING_DIFFERS_FROM_BINDING"); back(fx, key, orig); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        d = self.copy_of("pkgmiss"); fx = FileObjectStore(d); orig = fx.get(CC.PKG_KEY)[0]; os.remove(fx._p(CC.PKG_KEY)); w = child(d); self.assertEqual(w["issuer_c1"], {"request_evidence_held": "MISSING:package"}); self.assertEqual(w["usable_separate_feature"], self.usable_sep)
        self.assertTrue(fx.put_if_absent(CC.PKG_KEY, orig)); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        d = self.copy_of("h1miss"); fx = FileObjectStore(d); orig = fx.get(CC.H1_KEY)[0]; os.remove(fx._p(CC.H1_KEY)); self.assertEqual(child(d)["issuer_c1"], {"request_evidence_held": "MISSING:h1"}); self.assertTrue(fx.put_if_absent(CC.H1_KEY, orig)); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        # the ISSUER's own durable record
        d = self.copy_of("issued"); fx = FileObjectStore(d); ks = [k for k in fx.list_prefix("issue/package/") if not k.endswith("/HEAD")]; self.assertEqual(len(ks), 1); data = fx.get(ks[0])[0]; os.remove(fx._p(ks[0])); w = child(d); refused(w, "CONSUMER_RESPONSE_NOT_ISSUED")
        self.assertTrue(fx.put_if_absent(ks[0], data)); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        # stored Event/Context FACTS (the EXISTING EventContextStore semantic-use path): deleted -> named fact absent; unparseable; identity-key mismatch; coverage/presence changed
        fks = sorted(FileObjectStore(self.fs._r).list_prefix("event-context/fact/")); self.assertEqual(len(fks), 2)
        for i, k in enumerate(fks):
            d = self.copy_of("fdel%d" % i); fx = FileObjectStore(d); data = fx.get(k)[0]; os.remove(fx._p(k)); refused(child(d), "CONTEXT_NAMED_FACT_ABSENT"); self.assertTrue(fx.put_if_absent(k, data)); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
            d, fx, key, orig = chg("fflip%d" % i, k, self.flip); w = child(d); self.assertEqual(w["issuer_c1"]["exc"], "JSONDecodeError", w); back(fx, key, orig); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        for tag, a, b, code in (("evid", b'"E1"', b'"E9"', None), ("cov", b"COMPLETE", b"PARTIAL", "REQUIRED_CONTEXT_FAIL_CLOSED"), ("pres", b"EVENTS_PRESENT", b"EVENTS_ABSENT_", "BAD_CONTEXT_DIMENSION")):
            k = [k for k in fks if a in FileObjectStore(self.fs._r).get(k)[0]][0]; d, fx, key, orig = chg("f" + tag, k, lambda x, a=a, b=b: x.replace(a, b, 1)); w = child(d)
            if code: refused(w, code)
            else: self.assertEqual(w["issuer_c1"]["exc"], "IntegrityFailure", w); self.assertIn("does not match its identity key", w["issuer_c1"]["msg"])
            back(fx, key, orig); self.assertEqual(child(d)["issuer_c1"], self.issuer_c1)
        # FINAL-RESOLUTION deletion: the issuer already ISSUED a package for sub request ml-I1 (durable issue/package record). With the OPTIONAL SUPPLIED expected-commit readback over those EXISTING records, a deleted final-resolution record is refused BEFORE re-evaluation/consume. J3 EVIDENCE_REF / health.unread remain honestly unproven.
        d = self.copy_of("finalres"); fx = FileObjectStore(d); ks = [k for k in fx.list_prefix("final-resolution/") if not k.endswith("/HEAD")]; self.assertGreater(len(ks), 0); saved = {k: fx.get(k)[0] for k in ks}
        for k in ks: os.remove(fx._p(k))
        w = child(d); self.assertEqual(w["issuer_c1"], {"refused": "FINAL_RESOLUTION_COMMITTED_RECORD_MISSING"}, w); self.assertNotIn("issuer_c1_window", w); self.assertNotIn("issuer_c1_evaluations", w)      # refused before any evaluation or consume
        self.assertEqual(w["usable_separate_feature"], self.usable_sep)                                                         # a genuinely fresh unrelated feature (different request id, never issued) still works
        for k in [k for k in fx.list_prefix("final-resolution/") if not k.endswith("/HEAD")]: os.remove(fx._p(k))             # the fresh unrelated feature legitimately re-committed ITS OWN records; reset to the pre-deletion bytes
        for k, b in saved.items(): self.assertTrue(fx.put_if_absent(k, b))                                                    # exact restoration
        w = child(d); self.assertEqual(w["issuer_c1_evaluations"], 0); self.assertEqual(w["issuer_c1"], self.issuer_c1)
    def test_CARRIED_EVIDENCE_RECORDER_through_the_same_recovered_issuer_H1_H2_currentness_chain(self):
        par = self.parent(); w = child(self.copy_of("evid0")); self.assertNotIn("fatal", w, w)
        self.assertEqual(w["evid_ok"], w["cur_ok"], "opting in to the recorder does not change the consumption outcome through the recovered chain")
        self.assertTrue(w["evid_ok"]["usable"] and w["evid_ok"]["included"] and w["evid_ok"]["snapshot"] and w["evid_ok"]["joins"])                       # the full chain ran (issuer readback, H1/H2, currentness gate, six joins)
        (r,) = w["evid_ok_records"]
        self.assertEqual((r["consumer_kind"], r["consumer_manifest_id"], r["use"], r["verdict"], r["reason"]), ("ML", "D1", "ALLOW_PROVEN_INDEPENDENT", "NOT_AFFECTED_NO_PROVEN_DEPENDENCY", "NO_FAILED_SUBJECT_KNOWN"))
        self.assertEqual(w["evid_sink_raises"], {"refused": "CARRIED_EVIDENCE_SINK_RAISED"})                                                          # an opted-in sink failure refuses; the record is an internal candidate (AUTHORITATIVE=False), not custody or admitted Health
        self.assertEqual(w["evid_restored"], w["cur_ok"])                                                                                           # the same call without a sink afterwards equals the baseline
        self.assertEqual(child(self.copy_of("evid1"))["evid_ok_records"], w["evid_ok_records"])                                                     # deterministic across a second cold process
    def test_CURRENTNESS_and_CONSUMPTION_CLAIMS_through_the_same_recovered_issuer_H1_H2_chain(self):
        par = self.parent(); w = child(self.copy_of("cur0")); self.assertNotIn("fatal", w, w)
        self.assertEqual(w["cur_ok"]["blockers"], [], w["cur_ok"]); self.assertTrue(w["cur_ok"]["usable"]); self.assertEqual(w["cur_ok"]["held"], [h for h in w["issuer_c1"]["held"] if h != "REVOCATION_CURRENTNESS_GATE_NOT_SUPPLIED_HELD"])      # a gate-supplied route with a current required-use observation on the recovered chain is usable; the gate-not-supplied hold is gone
        for name, code in (("cur_missing", "REVOCATION_OBSERVATION_MISSING"), ("cur_foreign_use", "REVOCATION_OBSERVATION_FOREIGN_CONSUMER_OR_USE"), ("cur_foreign_subject", "REVOCATION_OBSERVATION_FOREIGN_SUBJECT"), ("cur_unclassified", "REVOCATION_CURRENTNESS_USE_UNCLASSIFIED_HELD"), ("cur_age", "REVOCATION_CURRENTNESS_STALE_AGE")):
            self.assertEqual(w[name]["blockers"], [code], (name, w[name])); self.assertFalse(w[name]["usable"])
        self.assertEqual(w["issuer_c1"], self.issuer_c1); self.assertEqual(w["usable_separate_feature"], self.usable_sep)                                  # the route WITHOUT a gate (and the unrelated feature) is unchanged: a named hold, not a global denial
        self.assertIn("REVOCATION_CURRENTNESS_GATE_NOT_SUPPLIED_HELD", w["issuer_c1"]["held"])
        self.assertTrue(w["claim_binding_is_h1_manifest_or_dataset_binding"]); self.assertFalse(w["claim_binding_is_h1_consumer_binding_id"])      # the claim names the SAME dataset binding id that the recovered H1 carries as MANIFEST_OR_DATASET_BINDING_ID (not the H1 consumer-binding id); the family ledger ref is a SUPPLIED literal, not a consulted-ledger readback
        # CLAIMS: recorded through the recovered authority/ledger; owning refusals; ledger unchanged by refused claims
        self.assertEqual((w["claim_prior"], w["claim_ok"], w["claim_ok_ledger_delta"], w["claim_again"], w["claim_again_ledger_delta"]), (0, "RECORDED", 1, "RECORDED", 0))
        for name, code in (("claim_changed", "CONSUMPTION_CLAIM_IMMUTABLE"), ("claim_foreign_binding", "CLAIM_BINDING_NOT_LINKED_TO_THIS_DATASET"), ("claim_unknown_manifest", "CLAIM_DATASET_UNKNOWN"), ("claim_era_mismatch", "FEED_ERA_MISMATCH"), ("claim_no_ledger_ref", "AUTHORITY_BEARING_CLAIM_WITHOUT_FAMILY_LEDGER_REF")):
            self.assertEqual((w[name], w[name + "_ledger_delta"]), ({"refused": code}, 0), name)
        d = self.copy_of("cur1"); child(d); w2 = child(d); self.assertEqual((w2["claim_prior"], w2["claim_ok"], w2["claim_ok_ledger_delta"]), (1, "RECORDED", 0))     # a NEW OS worker recovers the SAME claim cold (idempotent, no duplicate)
        self.assertEqual(w2["claim_changed"], {"refused": "CONSUMPTION_CLAIM_IMMUTABLE"})                                                                  # and the recovered claim is immutable
        # drift: the owning dataset ledger advances AFTER the observation -> the required-use observation is stale; restoration = a fresh worker on an untouched copy
        wd = child(self.copy_of("cur2"), "drift"); self.assertEqual(wd["cur_drift"]["blockers"], ["REVOCATION_CURRENTNESS_STALE_LEDGER_ADVANCED"], wd["cur_drift"]); self.assertEqual(child(self.copy_of("cur3"))["cur_ok"]["blockers"], [])
        # tampered claims log: replay re-validates every claim, a corrupted record fails closed on recovery
        d = self.copy_of("cur4"); child(d); ks = [k for k in self.keys(d, "ml/claims")]; self.assertGreater(len(ks), 0)
        for k in ks: self.tamper(d, k, self.flip)
        self.assertEqual(child(d), {"fatal_refused": "DURABLE_ML_LOG_HEAD_CORRUPT"})                                                       # the recovered ledger refuses on the owning durable-log check; nothing is consumed
        # FINDING (recorded, not repaired): deleting the WHOLE claims log is indistinguishable from an empty ledger (registries recover with allow_empty=True); no source-defined expected-claim readback exists in the sources read.
        d = self.copy_of("cur5"); child(d); fx = FileObjectStore(d)
        for k in self.keys(d, "ml/claims"): os.remove(fx._p(k))
        self.assertEqual(child(d)["claim_prior"], 0)
for _n in dir(MV.ViewInPath):
    if _n.startswith("test_") and _n not in ColdParent.__dict__: setattr(ColdParent, _n, None)
if __name__ == "__main__": unittest.main()
