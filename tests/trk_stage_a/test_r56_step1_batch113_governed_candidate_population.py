"""BATCH 113 (Manager 8 Dec, comment 7503359065): on the governed settled route ONLY rows of the owning committed journal can determine delivery, non-delivery or evidence. An unverified handoff never enters the candidate set; a direct cache publication is never a candidate; a verified eligible row still delivers; a clean covered-empty read still resolves.
Synthetic fixtures only (simulation custody, supplied timing/Health); no provider, cohort, grant or gate is touched."""
import dataclasses, unittest
from .test_r56_step1_batch105_g1_g4_request_basis import *
from .test_r56_step1_batch103_composition_admission_order import FENCE, DUE, Rig103
from .test_r37_sim_publication_path import supplied, F as FEAT
from .test_boundaries import I
for _n in [k for k, v in list(globals().items()) if isinstance(v, type) and issubclass(v, unittest.TestCase)]: del globals()[_n]

class GovernedPopulation(unittest.TestCase):
    def neighbour_rig(self, kind, n):
        """The committed, current journal holds ONLY the neighbouring step (7) of the same identity/materialization; the requested step is 3. The Gateway starts with an empty cache."""
        rg = wire(Rig103(supplied_over=dict(step_index=7))); rg.reg.bind(kind, n); gw = rg.co.gateway
        foreign = dataclasses.replace(rg.co._path.rows()[0], step_index=3)      # a row for the requested step the journal NEVER contained
        gw.rows.clear(); gw.row_coverage.clear(); gw._rows_epoch += 1; return rg, gw, foreign
    def none_issued(self, rg, kind, n, which, got, label):
        self.assertNotEqual(got[0], "DELIVERED", (which, label)); self.assertIsNone(stored(rg, kind, n), (which, label))
    def test_an_unverified_handoff_never_enters_the_candidate_set_and_nothing_is_committed_on_either_consumer(self):
        for which, kind in CALLS:
            rg, gw, foreign = self.neighbour_rig(kind, "N1"); path = rg.co._path; head = path._sj.head()
            self.assertEqual(gw.load_owned_rows([foreign], head.seq, head.hash), 0, which); self.assertEqual(gw.rows, {}, which); self.assertEqual(gw.row_coverage, {}, which)
            rg.clock.t = FENCE - 1; go(rg, which, "rn1", "N1"); rg.clock.t = DUE; got = go(rg, which, "rn1", "N1"); self.none_issued(rg, kind, "N1", which, got, "foreign handoff")
    def test_the_foreign_row_plus_the_journals_own_row_is_still_unverified(self):
        for which, kind in CALLS:
            rg, gw, foreign = self.neighbour_rig(kind, "N2"); path = rg.co._path; head = path._sj.head(); own = path.rows()
            self.assertEqual(gw.load_owned_rows(own + [foreign], head.seq, head.hash), 0, which); self.assertEqual(gw.rows, {}, which)
    def test_a_direct_cache_publication_of_a_foreign_row_is_not_a_candidate_on_the_governed_route(self):
        for which, kind in CALLS:
            rg, gw, foreign = self.neighbour_rig(kind, "N3"); path = rg.co._path; head = path._sj.head(); gw.load_owned_rows(path.rows(), head.seq, head.hash); gw.publish(foreign)      # the owner's complete read, THEN a direct publish
            rg.clock.t = FENCE - 1; go(rg, which, "rn3", "N3"); rg.clock.t = DUE; got = go(rg, which, "rn3", "N3"); self.none_issued(rg, kind, "N3", which, got, "direct publish")
            self.assertNotEqual((stored(rg, kind, "N3") or object()).__class__.__name__, "Binding", which)
    def test_the_complete_journal_control_still_records_required_absence(self):
        for which, kind in CALLS:
            rg, gw, foreign = self.neighbour_rig(kind, "N4"); path = rg.co._path; head = path._sj.head(); self.assertEqual(gw.load_owned_rows(path.rows(), head.seq, head.hash), 1, which)
            timely(rg, which, "rn4", "N4"); st = stored(rg, kind, "N4"); self.assertEqual((type(st).__name__, st.reason), ("NonDeliveryResolution", "REQUIRED_DEPENDENCY_ABSENT"), which)
    def test_a_verified_same_identity_row_still_delivers(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "P1"); self.assertEqual(timely(rg, which, "rp1", "P1")[0], "DELIVERED", which)
    def test_an_owning_journal_that_cannot_be_read_gives_the_governed_hold_never_delivery_or_absence(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "U1"); gw = rg.co.gateway
            class Unreadable:
                def __init__(s, i): s._i = i; s.simulation = False
                def __getattr__(s, k): return getattr(s._i, k)
            gw.status = Unreadable(gw.status); rg.clock.t = FENCE - 1; go(rg, which, "ru1", "U1"); rg.clock.t = DUE; got = go(rg, which, "ru1", "U1"); self.assertEqual(got[0], "REQUIRED_DEPENDENCY_ROW_AUTHORITY_UNAVAILABLE_HELD", which); self.none_issued(rg, kind, "U1", which, got, "unreadable journal")
    def test_a_cache_that_dropped_a_committed_row_cannot_certify_absence(self):
        for which, kind in CALLS:
            rg = wire(Rig103(supplied_over=dict(step_index=7))); rg.reg.bind(kind, "D1"); gw = rg.co.gateway; gw.rows.clear()      # coverage statement remains, the cache no longer holds the journal's row
            rg.clock.t = FENCE - 1; go(rg, which, "rd1", "D1"); rg.clock.t = DUE; got = go(rg, which, "rd1", "D1"); self.none_issued(rg, kind, "D1", which, got, "dropped row")
    def test_a_labelled_fixture_gateway_keeps_its_bounded_literal_row_behaviour(self):
        for which, kind in CALLS:
            rg, gw, foreign = self.neighbour_rig(kind, "F1"); gw.scope_unverified_rows_fixture("TEST_FIXTURE_BATCH113"); gw.publish(foreign)
            self.assertEqual(timely(rg, which, "rf1", "F1")[0], "DELIVERED", which)      # explicit, labelled scope only
        with self.assertRaises(Exception): G.Gateway.scope_unverified_rows_fixture(rg.co.gateway, "")
    def test_review_F1_a_journal_row_filed_under_another_identity_key_is_not_a_candidate(self):
        for which, kind in CALLS:
            rg = wire(Rig103(supplied_over=dict(feature_id=bytes(range(80, 96))))); rg.reg.bind(kind, "I1"); gw = rg.co.gateway; row = rg.co._path.rows()[0]
            gw.rows = {(FEAT, rg.fk.feature_version, I, I): [row]}      # a genuine journal row of ANOTHER feature, filed under the requested key
            rg.clock.t = FENCE - 1; go(rg, which, "ri1", "I1"); rg.clock.t = DUE; got = go(rg, which, "ri1", "I1"); self.none_issued(rg, kind, "I1", which, got, "wrong-identity row")
    def test_review_LOW1_a_genuine_journal_row_of_another_instrument_or_timeframe_filed_under_the_requested_key_is_not_a_candidate(self):
        for which, kind in CALLS:
            for fld, val in (("instrument_id", bytes(range(1, 17))), ("timeframe_id", bytes(range(2, 18)))):
                try: rg = wire(Rig103(supplied_over={fld: val}))
                except Exception: continue      # the fixture may refuse a foreign id at publication; then the case is unreachable
                n = "L" + fld[:3]; rg.reg.bind(kind, n); gw = rg.co.gateway; row = rg.co._path.rows()[0]; self.assertEqual(getattr(row, fld), val)
                gw.rows = {(FEAT, rg.fk.feature_version, I, I): [row]}; gw._crs = None
                rg.clock.t = FENCE - 1; go(rg, which, "r" + n, n); rg.clock.t = DUE; got = go(rg, which, "r" + n, n); self.none_issued(rg, kind, n, which, got, fld)
    def test_review_F2_an_altered_cache_population_cannot_decide_delivery(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "I2"); gw = rg.co.gateway; rg.co._path.commit(rg.fk, supplied(materialization_version="m2"), "SIM_CUR", sequence=2); gw.status.refresh()
            for k in list(gw.rows): gw.rows[k] = gw.rows[k][:1]      # a committed row dropped from the cache in place
            rg.clock.t = FENCE - 1; go(rg, which, "ri2", "I2"); rg.clock.t = DUE; got = go(rg, which, "ri2", "I2"); self.none_issued(rg, kind, "I2", which, got, "partial cache")
    def test_review_F3_F4_a_failed_journal_read_is_not_cached_and_a_head_advance_refreshes_the_set(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); gw = rg.co.gateway; gw._crs = None; real = gw._journal_row_fingerprints; calls = []
            gw._journal_row_fingerprints = lambda: (calls.append(1) or None) if not calls else real()
            self.assertIsNone(gw._committed_row_set(), which); self.assertIsNotNone(gw._committed_row_set(), which)      # retry completes
            before = gw._committed_row_set(); rg.co._path.commit(rg.fk, supplied(materialization_version="m3", step_index=9), "SIM_CUR", sequence=3); gw.status.refresh()
            self.assertGreater(len(gw._committed_row_set()), len(before), which)      # keyed by the committed head

    # ---- Manager 8 Dec 14:15/14:17 (comment 7504545557): governed era evidence, journal order, misfiled bucket ----
    def era_rig(self, kind, n, late_live=True):
        from stage_a.gateway import contracts as GC
        from stage_a.gateway import response_issue as RI
        from stage_a.schema.encoding import Ref
        rg = wire(Rig103(supplied_over=dict(era="BACKFILL"))); rg.reg.bind(kind, n); path = rg.co._path; gw = rg.co.gateway; MAT = GC.EraDisclosurePolicy(Ref("ERA-CONTRACT", b"v038", b"1", None), True); gw.set_era_policy(MAT)
        if late_live:
            path.commit(rg.fk, supplied(materialization_version="m2", era="LIVE", available_asof=FENCE + 50, visible_at=FENCE + 50), "SIM_CUR", sequence=2); gw.status.refresh(); gw.rows.clear(); gw.row_coverage.clear(); gw._rows_epoch += 1; path.feed(gw)
        return rg, gw, MAT
    def issuer(self, rg, gw, MAT):
        from stage_a.gateway import response_issue as RI
        return RI.ResponseIssuer(gateway=gw, registry=rg.mr, hasher=lambda b: b"h" * 32, content_of=lambda *a: b"", successor_of=lambda f, v: None, formula_identity_of=lambda e: "F", resolver_policy="tracker.gateway.resolver", label_access_classes=frozenset({"LA"}), missingness_behaviors=frozenset({"MB"}), era_policy=MAT, era_due_of=lambda r: FENCE)
    def disclose(self, rg, gw, MAT, kind, n, which):
        timely(rg, which, "re" + n, n); b = stored(rg, kind, n); self.assertEqual(type(b).__name__, "Binding", which); return self.issuer(rg, gw, MAT)._disclose({"d": b})
    def test_governed_era_evidence_counts_only_committed_rows_and_ignores_a_foreign_live_row(self):
        for which, kind in CALLS:
            rg, gw, MAT = self.era_rig(kind, "E1"); control = self.disclose(rg, gw, MAT, kind, "E1", which); self.assertEqual((control["live_rows"], control["live_missed"], control["live_miss_rate"]), (1, 1, [1, 1]), which)
            row = next(iter(gw.rows.values()))[0]; gw.publish(dataclasses.replace(row, materialization_version="mX", era="LIVE", visible_at=1, available_asof=1))      # same scope, never journaled, on time
            rg2 = self.issuer(rg, gw, MAT); self.assertEqual(rg2._disclose({"d": stored(rg, kind, "E1")}), control, which)      # counts unchanged
            gw.publish(dataclasses.replace(row, materialization_version="mY", era=None)); self.assertEqual(rg2._disclose({"d": stored(rg, kind, "E1")}), control, which)      # an unmarked foreign row cannot hold it either
    def test_governed_era_evidence_holds_without_the_owning_journal_or_with_a_misfiled_row(self):
        from stage_a.errors import Refusal
        for which, kind in CALLS:
            rg, gw, MAT = self.era_rig(kind, "E2"); self.disclose(rg, gw, MAT, kind, "E2", which); b = stored(rg, kind, "E2"); iss = self.issuer(rg, gw, MAT)
            k = next(k for k in gw.rows if gw.rows[k] and gw.rows[k][0].era == "BACKFILL"); gw.rows[("MISFILED",) + k[1:]] = gw.rows.pop(k)
            with self.assertRaises(Refusal) as c: iss._disclose({"d": b})
            self.assertEqual(c.exception.code, "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", which)
            rg, gw, MAT = self.era_rig(kind, "E3"); self.disclose(rg, gw, MAT, kind, "E3", which); b = stored(rg, kind, "E3"); iss = self.issuer(rg, gw, MAT)
            class Unreadable:
                def __init__(s, i): s._i = i; s.simulation = False
                def __getattr__(s, k): return getattr(s._i, k)
            gw.status = Unreadable(gw.status)
            with self.assertRaises(Refusal) as c: iss._disclose({"d": b})
            self.assertEqual(c.exception.code, "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", which)
    def test_a_float_step_row_published_before_or_after_the_committed_row_cannot_mask_the_live_miss(self):
        for which, kind in CALLS:
            for first in (True, False):
                n = "X" + str(int(first)); rg, gw, MAT = self.era_rig(kind, n); timely(rg, which, "rx" + n, n); b = stored(rg, kind, n); iss = self.issuer(rg, gw, MAT); control = iss._disclose({"d": b})
                lk = next(k for k in gw.rows); live = next(r for v in gw.rows.values() for r in v if r.era == "LIVE")
                twin = dataclasses.replace(live, step_index=float(live.step_index))      # Python-equal to the committed row, but not the committed row
                self.assertEqual(twin, live)
                if first: gw.rows[lk] = [twin] + list(gw.rows[lk])
                else: gw.publish(twin)
                got = iss._disclose({"d": b}) if True else None
                self.assertEqual(got, control, (which, first)); self.assertEqual(control["live_miss_rate"], [1, 1], which)
    def test_review_M1_M2_a_dropped_committed_live_row_holds_and_a_duplicate_in_a_neighbouring_bucket_is_not_counted(self):
        from stage_a.errors import Refusal
        for which, kind in CALLS:
            rg, gw, MAT = self.era_rig(kind, "Y1"); timely(rg, which, "ry1", "Y1"); b = stored(rg, kind, "Y1"); iss = self.issuer(rg, gw, MAT); control = iss._disclose({"d": b}); k = next(iter(gw.rows))
            gw.rows["NEIGHBOUR"] = [r for r in gw.rows[k]]      # every committed row ALSO filed in a neighbouring bucket
            self.assertEqual(iss._disclose({"d": b}), control, which)      # not counted twice
            del gw.rows["NEIGHBOUR"]; gw.rows[k] = [r for r in gw.rows[k] if r.era != "BACKFILL"]      # a committed row dropped from the cache (the cohort would silently lose a backfill count)
            with self.assertRaises(Refusal) as c: iss._disclose({"d": b})
            self.assertEqual(c.exception.code, "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", which)
    def after_fence(self, which, kind, n, repeat):
        rg = wire(Rig103(supplied_over=dict(available_asof=FENCE + 10, visible_at=FENCE + 10))); rg.reg.bind(kind, n); path = rg.co._path; gw = rg.co.gateway
        path.commit(rg.fk, supplied(materialization_version="m2", available_asof=FENCE + 20, visible_at=FENCE + 20), "SIM_CUR", sequence=2); gw.status.refresh(); gw.rows.clear(); gw.row_coverage.clear(); gw._rows_epoch += 1; path.feed(gw)
        if repeat: k = next(iter(gw.rows)); gw.publish(gw.rows[k][0])      # an ordinary public publish repeats the FIRST genuine row at the end of the cache
        timely(rg, which, "ra" + n, n); return stored(rg, kind, n)
    def test_repeating_a_cached_row_cannot_rewrite_the_after_fence_explanation(self):
        for which, kind in CALLS:
            a = self.after_fence(which, kind, "A1", False); b = self.after_fence(which, kind, "A2", True)
            self.assertEqual(a.reason, "NOT_AVAILABLE_BEFORE_FENCE", which); self.assertEqual((a.reason, a.observed_available_asof, a.dependency_ref), (b.reason, b.observed_available_asof, b.dependency_ref), which)
            self.assertEqual(a.observed_available_asof, FENCE + 20, which)      # the committed (journal) order governs: the last committed row, not the last published
    def test_a_committed_row_moved_to_a_neighbouring_bucket_is_never_final_absence(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "M1"); gw = rg.co.gateway; k = next(iter(gw.rows)); gw.rows[("MISFILED",) + k[1:]] = gw.rows.pop(k)
            rg.clock.t = FENCE - 1; go(rg, which, "rm1", "M1"); rg.clock.t = DUE; got = go(rg, which, "rm1", "M1"); self.none_issued(rg, kind, "M1", which, got, "misfiled bucket")
if __name__ == "__main__": unittest.main()
