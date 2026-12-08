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
if __name__ == "__main__": unittest.main()
