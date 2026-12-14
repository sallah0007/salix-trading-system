"""R76 track 1: WHEN the R73 -> R74/R75 evidence difference becomes visible (conformance only; nothing in stage_a changed; no migration; unsupported upgrades stay HELD).
Manager-observed on real R73 stores and reproduced here on the fidelity-checked emulated R73 era (see test_r75_upgrade_compat): row evidence is a REQUIRED part of recording health only once the subject's ROWS coverage is durable in the Core, and the Core records it at the first `record_row_maintenance` (register -> maintenance), not at row publication, recovery or registration. Therefore, over HISTORICAL acceptance:
  (a) never maintained: after a true restart (fresh Core, new publication epoch, Composition and Gateway) SEGMENTS alone reaffirm health, fresh windows deliver on FW and ML, also after registering the row binding, UNTIL the first maintenance finds ROW_REVERIFICATION_DIFFERS_FROM_ACCEPTED_EVIDENCE, records non-pass (again on repeat) and denies new windows;
  (b) prior ROWS coverage (an earlier verified maintenance pass): fresh windows are denied BEFORE any new maintenance;
  (c) an immutable final outcome committed earlier replays unchanged while NEW windows are denied;
  (d) CURRENT (R74) twins verify and deliver after maintenance.
The register/PR scope statements are limited to these cases. This module asserts only what it names. SIM profile, UNADMITTED, CODER_AUTHORED_EXECUTION."""
import contextlib, unittest
from stage_a.core.tracker_core import TrackerCore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.gateway import contracts as G
from stage_a.tracker import composition as CO, sim_publication_path as SP, row_maintenance as RM
from . import test_r53_row_l2_maintenance as RLM, test_r53_row_route_delivery as RR, test_r55_typed_maintenance_positive as T55
from .test_r37_sim_publication_path import SPEC
from .test_r75_upgrade_compat import r73_era

class Timing:
    """Mixin; ERA True = rows accepted/published as R73 would have (emulated), False = current R74/R75 acceptance."""
    ERA = True
    def setUp(self):
        with (r73_era() if self.ERA else contextlib.nullcontext()): super().setUp()
    def register(self): return self.preg() if hasattr(self, "preg") else self.reg()
    def restart(self, tag="B"):
        """True restart of the OWNING connection: new Core over the same journal, a new publication writer epoch, a NEW Composition and Gateway over the same stores, then recover_publication with the owning stored inputs."""
        fk, _co, _r, b, e = self.o[tag]; rig = self.a.rig; c2 = TrackerCore(self.c._j, simulation=True)
        sj = ObjectStoreJournal(rig.store, "SIMPUB-%s-%s" % (fk.scope.instrument, tag), "w2"); sj.acquire_epoch()
        path2 = SP.SimulationPublicationPath(rig.store, rig.journals.journal(fk.namespace()), sj, SPEC)
        co2 = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=c2, path=path2, gateway_factory=lambda proj: RR._gw(proj, c2, self.a.raws[tag]))
        res = co2.recover_publication(fk, stored_inputs=self.seg_inputs()); self.c = c2; self.res[tag] = res; self.o[tag] = (fk, co2, res, b, e)
        return co2, res

class Hist(Timing):
    ERA = True
    def test_a_never_maintained_historical_rows_deliver_fresh_windows_after_restart_and_after_registration_until_the_first_maintenance_then_deny(self):
        co2, res = self.restart(); self.assertTrue(res.recovery_health_reaffirmed)                              # SEGMENTS alone reaffirmed health
        self.delivered("B", "a0", 0, 14); self.delivered("B", "a1", 1, 14)                                      # fresh windows steps 0 and 1: FW Binding and ML included
        self.register(); self.delivered("B", "a2", 0, 15); self.delivered("B", "a3", 1, 15)                      # registered but not yet maintained: still delivered
        self.assertEqual([x[2] for x in self.maint(16)], ["RECORDED_NOT_PASS"]); self.denied("B", "a4", 0, 17); self.denied("B", "a5", 1, 17)      # first maintenance: ROW_REVERIFICATION_DIFFERS_FROM_ACCEPTED_EVIDENCE
        self.assertEqual([x[2] for x in self.maint(18)], ["RECORDED_NOT_PASS"]); self.denied("B", "a6", 0, 19); self.denied("B", "a7", 1, 19)      # recorded non-pass twice
        r = RM.verify_stored_rows(self.o["B"][1]._sv[self.o["B"][0].key()]); self.assertTrue(any("ROW_REVERIFICATION_DIFFERS_FROM_ACCEPTED_EVIDENCE" in v[1] for v in r["rows"].values()), r)
    def test_b_prior_rows_coverage_denies_fresh_windows_before_any_new_maintenance(self):
        with r73_era():                                                                                           # an earlier pass under the OLD code verified and made ROWS coverage durable
            self.register(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"])
        self.delivered("B", "b0", 0, 14)                                                                          # while that pass stands it delivers
        co2, res = self.restart(); self.assertFalse(res.recovery_health_reaffirmed)         # SEGMENTS-only recovery cannot restore health for a subject that REQUIRES rows
        self.denied("B", "b1", 0, 15); self.denied("B", "b2", 1, 15)                                              # fresh windows denied BEFORE maintenance (ROWS coverage required, only SEGMENTS reaffirmed)
        self.register(); self.denied("B", "b3", 0, 16); self.assertEqual([x[2] for x in self.maint(17)], ["RECORDED_NOT_PASS"]); self.denied("B", "b4", 1, 18)
    def test_c_an_immutable_final_outcome_replays_unchanged_while_new_windows_are_denied(self):
        f0, m0 = self.deliver("B", "c0", 0, 12); self.assertIsInstance(f0, G.Binding); self.assertTrue(m0.included)
        self.restart(); self.register(); self.assertEqual([x[2] for x in self.maint(16)], ["RECORDED_NOT_PASS"])
        f1, m1 = self.deliver("B", "c0", 0, 12)                                                                   # the SAME window request after the non-pass: the earlier final outcome, unchanged
        self.assertIsInstance(f1, G.Binding); self.assertEqual(f1, f0); self.assertTrue(m1.included)
        self.denied("B", "c1", 0, 17); self.denied("B", "c2", 1, 17)                                              # NEW windows: denied
class Twin(Timing):
    ERA = False
    def test_d_current_twins_verify_and_deliver_after_maintenance_also_after_a_true_restart(self):
        self.restart(); self.delivered("B", "d0", 0, 14); self.register(); self.assertEqual([x[2] for x in self.maint(15)], ["VERIFIED"]); self.delivered("B", "d1", 0, 16); self.delivered("B", "d2", 1, 16)
        self.restart(); self.register(); self.assertEqual([x[2] for x in self.maint(18)], ["VERIFIED"]); self.delivered("B", "d3", 0, 19); self.delivered("B", "d4", 1, 19)      # a second restart over verified rows: maintenance verifies again
def _build(name, mixin, base):
    cls = type(name, (mixin, base), {}); 
    for n in [n for n in dir(base) if n.startswith("test_")]: setattr(cls, n, None)           # inherited tests are not rerun here
    for n, f in mixin.__dict__.items():
        if n.startswith("test_"): setattr(cls, n, f)
    return cls
HistLegacy = _build("HistLegacy", Hist, RLM.RowL2); TwinLegacy = _build("TwinLegacy", Twin, RLM.RowL2)
HistTyped = _build("HistTyped", Hist, T55.Typed); TwinTyped = _build("TwinTyped", Twin, T55.Typed)
del Timing, Hist, Twin
