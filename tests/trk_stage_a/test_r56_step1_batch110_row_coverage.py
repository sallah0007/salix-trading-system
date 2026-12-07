"""BATCH 110 (Manager 10 Dec, finding 1, comment 7499366859): a readable status head alone cannot finalize REQUIRED_DEPENDENCY_ABSENT. The OWNING source's eligible-row read must AFFIRMATIVELY cover the dependency / fence / cursor. Real parts: SimulationPublicationPath journals, StatusProjection, Composition, durable final store, ordinary FW and ML entry points.
Settlement S, certified lag, clock and the entries are labelled SYNTHETIC fixtures; no provider, grant or gate is touched."""
import dataclasses, unittest
from stage_a.gateway import contracts as G
from .test_r56_step1_batch105_g1_g4_request_basis import *
from .test_r56_step1_batch103_composition_admission_order import FENCE, DUE, Rig103
from .test_r37_sim_publication_path import F as FEAT, supplied
from .test_boundaries import I

for _n in [k for k, v in list(globals().items()) if isinstance(v, type) and issubclass(v, unittest.TestCase)]: del globals()[_n]      # keep only this module's own tests, not the star-imported ones
OTHER = bytes(range(80, 96))      # a feature id the owning journal published rows under, NOT the dependency under test
def cov_for(rg_holder, through=10 ** 6): return lambda: [((FEAT, rg_holder["v"], I, I), through)]

class RowCoverage(unittest.TestCase):
    def empty_rig(self, kind, n, covered=True, through=10 ** 6):
        """The owning journal holds NO row for the dependency (it published under OTHER only); the owner states (or not) coverage."""
        h = {}; rg = wire(Rig103(supplied_over=dict(feature_id=OTHER), covered=(cov_for(h, through) if covered else None)))
        h["v"] = rg.fk.feature_version
        if covered: rg.co._path.feed(rg.co.gateway, rg.co._covered())      # the supplier needs the version: restate the coverage now that it is known
        rg.reg.bind(kind, n); rg.h = h; return rg
    def test_genuinely_covered_empty_population_commits_the_final_absence_on_both_consumers(self):
        for which, kind in CALLS:
            rg = self.empty_rig(kind, "C1"); got = timely(rg, which, "rc1", "C1"); st = stored(rg, kind, "C1")
            self.assertEqual((type(st).__name__, st.reason), ("NonDeliveryResolution", "REQUIRED_DEPENDENCY_ABSENT"), which); self.assertIsNotNone(st.status_log_position, which); self.assertNotEqual(got[0], "DELIVERED", which)
    def test_a_readable_head_without_owning_coverage_holds_and_commits_nothing_then_the_owner_statement_completes_it(self):
        for which, kind in CALLS:
            rg = self.empty_rig(kind, "C2", covered=False); rg.clock.t = FENCE - 1; go(rg, which, "rc2", "C2"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rc2", "C2")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg, kind, "C2"), which)
            rg.co._rc = cov_for(rg.h); rg.co._path.feed(rg.co.gateway, rg.co._covered())      # the owner now supplies affirmative coverage (retry decided normally)
            go(rg, which, "rc2", "C2"); self.assertEqual(stored(rg, kind, "C2").reason, "REQUIRED_DEPENDENCY_ABSENT", which)
    def test_partial_stale_foreign_changed_view_and_unreadable_coverage_all_hold_without_committing(self):
        for which, kind in CALLS:
            def held(label, mutate, n):
                rg = self.empty_rig(kind, n); rg.clock.t = FENCE - 1; go(rg, which, "r" + n, n); rg.clock.t = DUE; mutate(rg); out = go(rg, which, "r" + n, n)
                self.assertEqual(out[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", (which, label)); self.assertIsNone(stored(rg, kind, n), (which, label))
            held("partial: covers an earlier fence only", lambda rg: rg.co.gateway.record_row_coverage(G.RowReadCoverage((FEAT, rg.h["v"], I, I), FENCE - 1, *rg.co.gateway._status_head())), "P1")
            held("foreign: another cursor basis", lambda rg: rg.co.gateway.record_row_coverage(G.RowReadCoverage((FEAT, rg.h["v"], I, I), 10 ** 6, 0, "0" * 64)), "P2")
            held("foreign: another dependency", lambda rg: (rg.co.gateway.row_coverage.clear(), rg.co.gateway.record_row_coverage(G.RowReadCoverage((OTHER, rg.h["v"], I, I), 10 ** 6, *rg.co.gateway._status_head()))), "P3")
            held("stale: rows published after the statement", lambda rg: rg.co.gateway.publish(rg.co.gateway.rows[next(iter(rg.co.gateway.rows))][0]), "P4")
            def advance(rg):      # the status journal head moves after the statement: the cursor is no longer the head the decision sees
                rg.co._path.commit(rg.fk, supplied(feature_id=OTHER, materialization_version="m2"), "SIM_CUR", sequence=2); rg.co.gateway.status.refresh()
            held("stale: the source cursor advanced", advance, "P5")
            class Boom(dict):
                def get(self, *a, **k): raise OSError("coverage store unreadable")
            held("unreadable coverage", lambda rg: setattr(rg.co.gateway, "row_coverage", Boom()), "P6")
    def test_the_eligible_row_in_the_owning_journal_but_not_loaded_holds_then_delivers_once_the_owner_loads_it(self):
        for which, kind in CALLS:      # the Manager reproduction: owning journal has an eligible pre-fence row, the Gateway's local view is empty, the head is readable
            rg = wire(Rig103()); rg.reg.bind(kind, "E1"); rg.co.gateway.rows.clear(); rg.co.gateway._rows_epoch += 1
            rg.clock.t = FENCE - 1; go(rg, which, "re1", "E1"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "re1", "E1")[0], "REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD", which); self.assertIsNone(stored(rg, kind, "E1"), which)      # NOT an irreversible absence
            rg.co._path.feed(rg.co.gateway); self.assertEqual(go(rg, which, "re1", "E1")[0], "DELIVERED", which); self.assertIsInstance(stored(rg, kind, "E1"), G.Binding)      # the same eligible row, once read, yields the binding
    def test_an_unrelated_row_or_a_row_after_the_fence_is_not_absence(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "U1"); gw = rg.co.gateway; orig = {k: list(v) for k, v in gw.rows.items()}
            gw.rows = {("OTHER-DEPENDENCY",) + k[1:]: v for k, v in orig.items()}; gw._rows_epoch += 1      # only ANOTHER dependency has a row: nothing fills, and no coverage proves empty
            got = timely(rg, which, "ru1", "U1"); self.assertNotEqual(got[0], "DELIVERED", which); self.assertIsNone(stored(rg, kind, "U1"), which)
            rg = wire(Rig103()); rg.reg.bind(kind, "U2"); gw = rg.co.gateway
            gw.rows = {k: [dataclasses.replace(r, available_asof=FENCE + 50, visible_at=FENCE + 50) for r in v] for k, v in gw.rows.items()}
            got = timely(rg, which, "ru2", "U2"); self.assertNotEqual(got[0], "DELIVERED", which); self.assertNotEqual(stored(rg, kind, "U2").reason, "REQUIRED_DEPENDENCY_ABSENT", which)      # not-yet-available is not absence
    def test_the_legacy_unsettled_route_is_unchanged_and_the_head_hold_still_applies_first(self):
        for which, kind in CALLS:
            rg = self.empty_rig(kind, "H1"); import types
            class NoHead:
                def __init__(s, inner): s._i = inner; s.authoritative = False; s.built_head = None
                def __getattr__(s, k): return getattr(s._i, k)
            rg.co.gateway.status = NoHead(rg.co.gateway.status); rg.clock.t = FENCE - 1; go(rg, which, "rh1", "H1"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rh1", "H1")[0], "REQUIRED_DEPENDENCY_ABSENCE_POPULATION_UNPROVEN_HELD", which)
if __name__ == "__main__": unittest.main()
