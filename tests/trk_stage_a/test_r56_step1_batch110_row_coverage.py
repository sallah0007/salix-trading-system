"""BATCH 110 (Manager 8 Dec, finding 1, comments 7499366859 / 7500587625): a readable status head alone cannot finalize REQUIRED_DEPENDENCY_ABSENT. Coverage is DERIVED by the OWNING source (SimulationPublicationPath.feed: head read before a complete read of its committed journal, stated only for identities it publishes under); no caller attests a key or a horizon. Real parts: publication journals, StatusProjection, Composition, durable final store, ordinary FW and ML entry points.
Settlement S, certified lag, clock and the entries are labelled SYNTHETIC fixtures; no provider, grant or gate is touched."""
import dataclasses, unittest
from stage_a.gateway import contracts as G
from .test_r56_step1_batch105_g1_g4_request_basis import *
from .test_r56_step1_batch103_composition_admission_order import FENCE, DUE, Rig103
from .test_r37_sim_publication_path import F as FEAT, supplied
from .test_boundaries import I
for _n in [k for k, v in list(globals().items()) if isinstance(v, type) and issubclass(v, unittest.TestCase)]: del globals()[_n]      # keep only this module's own tests
OTHER = bytes(range(80, 96))      # a feature id the owning journal published rows under, NOT the dependency under test

class RowCoverage(unittest.TestCase):
    def owned_empty_rig(self, kind, n):
        """The owner publishes under the dependency's identity but at ANOTHER step: the population of the REQUESTED step (3) is genuinely empty and the identity is one the source establishes."""
        rg = wire(Rig103(supplied_over=dict(step_index=7))); rg.reg.bind(kind, n); return rg
    def test_a_genuinely_empty_population_of_an_identity_the_source_publishes_under_commits_the_final_absence_on_both_consumers(self):
        for which, kind in CALLS:
            rg = self.owned_empty_rig(kind, "C1"); got = timely(rg, which, "rc1", "C1"); st = stored(rg, kind, "C1")
            self.assertEqual((type(st).__name__, st.reason), ("NonDeliveryResolution", "REQUIRED_DEPENDENCY_ABSENT"), which); self.assertIsNotNone(st.status_log_position, which); self.assertNotEqual(got[0], "DELIVERED", which)
    def test_an_identity_the_source_has_published_nothing_under_is_not_covered_so_absence_holds_and_nothing_is_committed(self):
        for which, kind in CALLS:      # the precise missing input: no governed binding from a dependency to an EMPTY owning namespace exists, so the source cannot establish scope
            rg = wire(Rig103(supplied_over=dict(feature_id=OTHER))); rg.reg.bind(kind, "C2"); rg.clock.t = FENCE - 1; go(rg, which, "rc2", "C2"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rc2", "C2")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg, kind, "C2"), which)
            self.assertEqual(go(rg, which, "rc2", "C2")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which)      # still held on retry: nothing a caller can say changes it
    def test_stale_foreign_changed_view_and_unreadable_coverage_all_hold_without_committing(self):
        for which, kind in CALLS:
            def held(label, mutate, n):
                rg = self.owned_empty_rig(kind, n); rg.clock.t = FENCE - 1; go(rg, which, "r" + n, n); rg.clock.t = DUE; mutate(rg); out = go(rg, which, "r" + n, n)
                self.assertEqual(out[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", (which, label)); self.assertIsNone(stored(rg, kind, n), (which, label))
            key = lambda rg: (FEAT, rg.fk.feature_version, I, I)
            held("foreign cursor basis", lambda rg: rg.co.gateway._record_row_coverage(G.RowReadCoverage(key(rg), 0, "0" * 64)), "P2")
            held("foreign dependency", lambda rg: (rg.co.gateway.row_coverage.clear(), rg.co.gateway._record_row_coverage(G.RowReadCoverage((OTHER,) + key(rg)[1:], *rg.co.gateway._status_head()))), "P3")
            held("stale: rows published after the statement", lambda rg: rg.co.gateway.publish(rg.co.gateway.rows[next(iter(rg.co.gateway.rows))][0]), "P4")
            def advance(rg):      # the journal head moves after the statement
                rg.co._path.commit(rg.fk, supplied(feature_id=OTHER, materialization_version="m2"), "SIM_CUR", sequence=2); rg.co.gateway.status.refresh()
            held("stale: the source cursor advanced", advance, "P5")
            class Boom(dict):
                def get(self, *a, **k): raise OSError("coverage store unreadable")
            held("unreadable coverage", lambda rg: setattr(rg.co.gateway, "row_coverage", Boom()), "P6")
    def test_the_eligible_row_in_the_owning_journal_but_not_loaded_holds_then_delivers_once_the_owner_loads_it(self):
        for which, kind in CALLS:      # the Manager reproduction: owning journal has an eligible pre-fence row, the Gateway's local view is empty, the head is readable
            rg = wire(Rig103()); rg.reg.bind(kind, "E1"); rg.co.gateway.rows.clear(); rg.co.gateway.row_coverage.clear(); rg.co.gateway._rows_epoch += 1
            rg.clock.t = FENCE - 1; go(rg, which, "re1", "E1"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "re1", "E1")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg, kind, "E1"), which)      # NOT an irreversible absence
            rg.co._path.feed(rg.co.gateway); self.assertEqual(go(rg, which, "re1", "E1")[0], "DELIVERED", which); self.assertIsInstance(stored(rg, kind, "E1"), G.Binding)
    def test_recovery_republishes_the_coverage_from_the_committed_journal_and_a_late_commit_makes_it_stale(self):
        for which, kind in CALLS:
            rg = self.owned_empty_rig(kind, "R1"); rg.co.recover_publication(rg.fk); key = (FEAT, rg.fk.feature_version, I, I); self.assertIn(key, rg.co.gateway.row_coverage)      # the RECOVERED route derives the same statement
            orig = rg.co._path.rows
            def racing():      # a commit lands while the owning read is in progress: the head was read BEFORE, so the statement is stale, never an over-claim
                out = orig(); rg.co._path.commit(rg.fk, supplied(feature_id=OTHER, materialization_version="m9"), "SIM_CUR", sequence=9); return out
            rg.co._path.rows = racing; gw = rg.co._gf(rg.co._path.status_projection()); rg.co._path.feed(gw); gw.status.refresh()
            self.assertFalse(gw._row_coverage_proves(key, FENCE), which)
    def test_an_unrelated_row_or_a_row_after_the_fence_is_not_absence(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "U1"); gw = rg.co.gateway; orig = {k: list(v) for k, v in gw.rows.items()}
            gw.rows = {("OTHER-DEPENDENCY",) + k[1:]: v for k, v in orig.items()}; gw.row_coverage.clear(); gw._rows_epoch += 1      # only ANOTHER dependency has a row: nothing fills, and no coverage proves empty
            got = timely(rg, which, "ru1", "U1"); self.assertNotEqual(got[0], "DELIVERED", which); self.assertIsNone(stored(rg, kind, "U1"), which)
            rg = wire(Rig103()); rg.reg.bind(kind, "U2"); gw = rg.co.gateway
            gw.rows = {k: [dataclasses.replace(r, available_asof=FENCE + 50, visible_at=FENCE + 50) for r in v] for k, v in gw.rows.items()}
            got = timely(rg, which, "ru2", "U2"); self.assertNotEqual(got[0], "DELIVERED", which); self.assertIsNone(stored(rg, kind, "U2"), which)      # a cache that no longer holds the committed row (altered in place, outside the owning journal) is neither delivery nor absence: held, no final record
    def test_no_public_gateway_api_can_create_coverage_for_an_identity_without_published_rows(self):      # independent review M-1
        for which, kind in CALLS:
            rg = wire(Rig103(supplied_over=dict(feature_id=OTHER))); gw = rg.co.gateway; rg.reg.bind(kind, "F1")
            self.assertFalse(hasattr(gw, "record_row_coverage"))      # the public recorder is gone
            n = gw.load_owned_rows([], *gw._status_head()); self.assertEqual(n, 0); self.assertEqual(set(k[0] for k in gw.row_coverage), {OTHER})      # handing over rows derives coverage ONLY for the identities those rows carry
            rg.clock.t = FENCE - 1; go(rg, which, "rf1", "F1"); rg.clock.t = DUE; self.assertEqual(go(rg, which, "rf1", "F1")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg, kind, "F1"), which)
    def two_row_rig(self, kind, n, first=7, second=8):
        """The owning journal holds TWO rows of the SAME identity (steps 7 and 8). The Gateway starts with an empty row view and a refreshed authoritative status projection."""
        rg = wire(Rig103(supplied_over=dict(step_index=first))); rg.reg.bind(kind, n)
        rg.co._path.commit(rg.fk, supplied(step_index=second, materialization_version="m2", available_asof=4, visible_at=4), "SIM_CUR", sequence=2); gw = rg.co.gateway; gw.status.refresh()
        gw.rows.clear(); gw.row_coverage.clear(); gw._rows_epoch += 1; return rg
    def test_a_same_identity_partial_handoff_at_the_current_cursor_is_not_a_complete_read_and_the_complete_handoff_is(self):      # Manager 8 Dec finding 1 (comment 7501767692)
        for which, kind in CALLS:
            rg = self.two_row_rig(kind, "X1"); gw = rg.co.gateway; path = rg.co._path; allrows = path.rows(); head = path._sj.head(); self.assertEqual(len(allrows), 2)
            only7 = [r for r in allrows if r.step_index == 7]; self.assertEqual(len(only7), 1)
            gw.load_owned_rows(only7, head.seq, head.hash); self.assertEqual(gw.row_coverage, {}, which)      # PARTIAL (other step withheld) at the GENUINE current cursor: loaded, NOT covered
            rg.clock.t = FENCE - 1; go(rg, which, "rx1", "X1"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rx1", "X1")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg, kind, "X1"), which)      # no final result for the partial population
            path.feed(gw); self.assertEqual(set(gw.row_coverage), {(FEAT, rg.fk.feature_version, I, I)}, which)      # the COMPLETE read: covered
            self.assertNotEqual(go(rg, which, "rx1", "X1")[0], "DELIVERED", which); self.assertEqual(stored(rg, kind, "X1").reason, "REQUIRED_DEPENDENCY_ABSENT", which)      # covered EMPTY for the requested step 3
            rg2 = self.two_row_rig(kind, "X2", first=3, second=8); p2 = rg2.co._path; g2 = rg2.co.gateway; rows2 = p2.rows(); h2 = p2._sj.head()      # (control) the REQUESTED step 3 has a committed row; a handoff withholding it must not finalize absence
            g2.load_owned_rows([r for r in rows2 if r.step_index == 8], h2.seq, h2.hash); self.assertEqual(g2.row_coverage, {}, which)
            rg2.clock.t = FENCE - 1; go(rg2, which, "rx2", "X2"); rg2.clock.t = DUE; self.assertEqual(go(rg2, which, "rx2", "X2")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg2, kind, "X2"), which)
            p2.feed(g2); self.assertEqual(go(rg2, which, "rx2", "X2")[0], "DELIVERED", which); self.assertIsInstance(stored(rg2, kind, "X2"), G.Binding)      # the COMPLETE read delivers the eligible row
    def test_a_stale_or_wrong_cursor_handoff_states_no_coverage_even_when_complete_by_count(self):
        for which, kind in CALLS:
            rg = self.two_row_rig(kind, "X3"); gw = rg.co.gateway; path = rg.co._path; allrows = path.rows(); head = path._sj.head()
            gw.load_owned_rows(allrows, head.seq - 1, head.hash); self.assertEqual(gw.row_coverage, {}, which)      # a cursor that is not the current head
            gw.load_owned_rows(allrows, head.seq, "0" * 64); self.assertEqual(gw.row_coverage, {}, which)      # foreign basis
            gw.load_owned_rows(allrows + allrows, head.seq, head.hash); self.assertEqual(gw.row_coverage, {}, which)      # count above the committed head
            gw.load_owned_rows(allrows, head.seq, head.hash); self.assertEqual(len(gw.row_coverage), 1, which)      # the genuine complete read
    def test_padding_or_altering_a_handoff_to_the_committed_count_does_not_assert_completeness(self):      # independent review HIGH on 486d6cce
        for which, kind in CALLS:
            rg = self.two_row_rig(kind, "Y1"); gw = rg.co.gateway; path = rg.co._path; allrows = path.rows(); head = path._sj.head(); r7 = [r for r in allrows if r.step_index == 7][0]; r8 = [r for r in allrows if r.step_index == 8][0]
            for label, padded in (("duplicate padding", [r7, r7]), ("other-identity padding", [r7, dataclasses.replace(r7, feature_id=OTHER)]), ("wrong content", [dataclasses.replace(r, step_index=99) for r in allrows]), ("altered bits", [dataclasses.replace(r7, published_projection_bits=b"zz"), r8]), ("era altered", [dataclasses.replace(r7, era="LIVE"), r8])):
                gw.row_coverage.clear(); gw.load_owned_rows(padded, head.seq, head.hash); self.assertEqual(gw.row_coverage, {}, (which, label))
            rg2 = self.two_row_rig(kind, "Y2", first=3, second=8); p2 = rg2.co._path; g2 = rg2.co.gateway; rows2 = p2.rows(); h2 = p2._sj.head(); r8b = [r for r in rows2 if r.step_index == 8][0]
            g2.load_owned_rows([r8b, r8b], h2.seq, h2.hash); self.assertEqual(g2.row_coverage, {}, which)      # the eligible step-3 row WITHHELD and padded to the right count
            rg2.clock.t = FENCE - 1; go(rg2, which, "ry2", "Y2"); rg2.clock.t = DUE; self.assertEqual(go(rg2, which, "ry2", "Y2")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg2, kind, "Y2"), which)      # no irreversible absence although an eligible committed row exists
            g2.row_coverage.clear(); g2.load_owned_rows(rows2, h2.seq, h2.hash); self.assertEqual(len(g2.row_coverage), 1, which)      # the genuine complete read still covers
    def test_every_committed_row_field_the_gateway_uses_is_part_of_the_completeness_comparison(self):      # independent review LOW 1, 2, 3, 4 on 223e3d32
        from stage_a.schema.encoding import Ref
        fake = Ref("FAKE", b"\x01" * 4, b"\x02" * 4, b"\x03" * 4)
        alter = dict(feature_id=OTHER, feature_version="zz", quant_manifest_hash=b"\x09" * 32, instrument_id=OTHER, timeframe_id=OTHER, materialization_version="zz", step_index=99, event_time=12345, logical_encoding_version="zz", published_projection_name="zz",
                     published_projection_bits=b"zz", published_projection_hash=b"\x07" * 32, data_vintage_mode="zz", available_asof=77, visible_at=78, era="LIVE", fit_generation_ref=fake, source_or_causal_policy_ref=fake, canonical_transition_ref=fake)
        for which, kind in CALLS:
            rg = self.two_row_rig(kind, "Z1"); gw = rg.co.gateway; path = rg.co._path; rows = path.rows(); head = path._sj.head()
            gw.row_coverage.clear(); gw.load_owned_rows(rows, head.seq, head.hash); self.assertEqual(len(gw.row_coverage), 1, which)      # control: the genuine read covers
            for field, val in alter.items():
                gw.row_coverage.clear(); gw.load_owned_rows([dataclasses.replace(rows[0], **{field: val})] + rows[1:], head.seq, head.hash); self.assertEqual(gw.row_coverage, {}, (which, field))      # EVERY field matters
            gw.row_coverage.clear(); gw.load_owned_rows(list(reversed(rows)), head.seq, head.hash); self.assertEqual(gw.row_coverage, {}, (which, "order"))
            gw.row_coverage.clear(); gw.load_owned_rows([dataclasses.replace(rows[0], step_index=float(rows[0].step_index), available_asof=float(rows[0].available_asof))] + rows[1:], head.seq, head.hash); self.assertEqual(gw.row_coverage, {}, (which, "coerced types"))
            class Foreign:      # a status authority whose journal cannot be read as simulation publication row facts
                authoritative = True; simulation = False
                def __init__(s, inner): s._i = inner; s.built_head = inner.built_head; s._j = inner._j
                def __getattr__(s, k): return getattr(s._i, k)
            keep = gw.status; gw.status = Foreign(keep); gw.row_coverage.clear(); gw.load_owned_rows(rows, head.seq, head.hash); self.assertEqual(gw.row_coverage, {}, (which, "non-simulation journal")); gw.status = keep      # fail-closed when the journal cannot be read as complete row facts
    def test_the_head_hold_still_applies_first(self):
        for which, kind in CALLS:
            rg = self.owned_empty_rig(kind, "H1")
            class NoHead:
                def __init__(s, inner): s._i = inner; s.authoritative = False; s.built_head = None
                def __getattr__(s, k): return getattr(s._i, k)
            rg.co.gateway.status = NoHead(rg.co.gateway.status); rg.clock.t = FENCE - 1; go(rg, which, "rh1", "H1"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rh1", "H1")[0], "REQUIRED_DEPENDENCY_ABSENCE_POPULATION_UNPROVEN_HELD", which)
if __name__ == "__main__": unittest.main()
