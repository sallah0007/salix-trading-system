"""R56: revocation-currentness boundary on the real FW OutcomeSeriesDesk.request (Blueprint p818-819), SUPPLIED policy/clock/ledgers; which FW-owned ledger instances are the owning ones is HELD."""
import unittest
from stage_a.fw import outcome_desk as OD
from stage_a.ml import dataset_manifest as DM, generation_lifecycle as GL, revocation_currentness as RC
from .test_r36_outcome_desk import Desk, code, pkg, ctx
from .test_r56_revocation_currentness import Clock
class FWCurrent(Desk):
    def _mk(self):
        g, w, b = self.rig(); dsr, reg = DM.DatasetRegistry({"w"}, "L"), GL.GenerationRegistry(); clk = Clock(100)
        pol = RC.CurrentnessPolicy(10, frozenset({"WINDOW"}), frozenset({"FORENSIC"}), "SUPPLIED-TEST-POLICY-NOT-GOVERNED"); gate = RC.RevocationCurrentnessGate(datasets=dsr, generations=reg, clock=clk, policy=pol)
        d = OD.OutcomeSeriesDesk(g, currentness=gate, ledgers=(dsr, reg)); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w); return g, w, d, gate, dsr, reg, clk
    def test_required_stale_missing_foreign_and_honest_controls(self):
        g, w, d, gate, dsr, reg, clk = self._mk(); M = w.manifest_or_dataset_binding_id
        self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, currentness_use="WINDOW"), "REVOCATION_OBSERVATION_MISSING"); self.assertIsNone(d.return_for("rq1"))
        o = gate.observe("FW", "WINDOW", M, None); self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, currentness_observation=o, currentness_use="OTHER"), "REVOCATION_CURRENTNESS_USE_UNCLASSIFIED_HELD")
        r = d.request("rq1", pkg(), ctx(), identity=w, currentness_observation=o, currentness_use="WINDOW"); self.assertEqual((r.delivered, d.last_currentness_held), (False, ()))
        oc = gate.observe("ML", "WINDOW", M, None); self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, currentness_observation=oc, currentness_use="WINDOW"), "REVOCATION_OBSERVATION_FOREIGN_CONSUMER_OR_USE")
        os_ = gate.observe("FW", "WINDOW", "OTHER", None); self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, currentness_observation=os_, currentness_use="WINDOW"), "REVOCATION_OBSERVATION_FOREIGN_SUBJECT")
        clk.t = 120; self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, currentness_observation=o, currentness_use="WINDOW"), "REVOCATION_CURRENTNESS_STALE_AGE")      # an idempotent replay is a read too
        of = gate.observe("FW", "FORENSIC", M, None); clk.t = 500; self.assertIs(d.request("rq1", pkg(), ctx(), identity=w, currentness_observation=of, currentness_use="FORENSIC"), r); self.assertEqual(d.last_currentness_held, ("REVOCATION_CURRENTNESS_STALE_ALLOWED_BY_POLICY:FORENSIC:AGE",))
        clk.t = 100; o2 = gate.observe("FW", "WINDOW", M, None); dsr.register("w", __import__("tests.trk_stage_a.test_r35_dataset_manifest", fromlist=["ds"]).ds("D9")); dsr.revoke("w", "D9", 100, "bad", "ROGUE")
        self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, currentness_observation=o2, currentness_use="WINDOW"), "REVOCATION_CURRENTNESS_STALE_LEDGER_ADVANCED")
    def test_unbound_or_unpaired_ports_refuse_and_the_ungated_desk_is_unchanged(self):
        g, w, d, gate, dsr, reg, clk = self._mk()
        self.assertEqual(code(OD.OutcomeSeriesDesk, g, currentness=gate, ledgers=(DM.DatasetRegistry({"w"}, "L"), reg)), "FW_CURRENTNESS_GATE_NOT_BOUND_TO_SUPPLIED_LEDGERS")
        self.assertEqual(code(OD.OutcomeSeriesDesk, g, currentness=gate), "FW_CURRENTNESS_GATE_NOT_BOUND_TO_SUPPLIED_LEDGERS"); self.assertEqual(code(OD.OutcomeSeriesDesk, g, ledgers=(dsr, reg)), "FW_CURRENTNESS_GATE_NOT_BOUND_TO_SUPPLIED_LEDGERS")
        d0 = self.desk(g, w); self.assertEqual(d0.request("rq1", pkg(), ctx(), identity=w).delivered, False)
