"""R56: revocation-currentness read boundary on the REAL MLConsumerPath over the REAL dataset/generation ledgers (Blueprint p818-819 engineering; SUPPLIED policy/clock; no default age or use class; unqualified).
Honest controls: genuine current, explicit STALE-allowed (named held, never silent current), unrelated route without a gate (named held only), cold readback = a new gate over the same ledgers (one process)."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF, revocation_currentness as RC
from . import health_fixtures as HF
from .test_r41_separated_caller import supplied, AP, T, R, FB
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man, ev
from .test_r43_ml_integration import MLIntegration, NONE_, EXCL
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class Clock:
    def __init__(self, t=100): self.t = t
    def __call__(self): return self.t
class Currentness(MLIntegration):
    test_separated_acceptance_to_both_consumers_then_ml_writer_dataset_union_request_reverse_h1_and_six_joins_on_the_same_objects = None
    test_ports_must_be_supplied = None
    test_the_ml_writer_finalizer_facade_and_six_joins_after_that_delivery_stay_unqualified = None
    def _env(self):
        pb, fkb, cob = self._feature("mom4", 2); rb = cob.accept_and_publish(pb, supplied(feature_id=FB), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc)
        self.assertEqual(rb.status, "PUBLISHED_SIMULATION"); self.c.declare_ancestry_complete(fkb.key(), "src")
        reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "TEST-LABELS-NOT-PRINCIPALS")
        for g in ("G1", "G2"): wf.write_manifest("w1", man(g)); wf.finalize("f1", g, 10, "cert")
        dsr = DM.DatasetRegistry({"w"}, "TEST-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg)
        for d in ("D1", "D2"): dsr.register("w", ds(d)); auth.declare_union("w", d, ())
        eb, ob = self._ml(cob, fkb, rb, "B1", FB, "BIND-B1"); self.assertIsInstance(ob, G.Binding)
        return cob, eb, ob, reg, wf, dsr, auth
    def _go(self, env, gate, tag="B1", dsid="D1", **k):
        cob, eb, ob, reg, wf, dsr, auth = env
        path = CP.MLConsumerPath(gateway=cob.gateway, final_store=cob.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=T, currentness=gate)
        kw = dict(row_id="row-" + tag, generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, catalog_snapshot={(eb.feature_id.hex(), eb.feature_version): ("d", "f", "g")})
        kw.update(k); kw.setdefault("health", HF.ml_supplier(eb, dsid)); j = self.joins(eb, "BIND-B1", dsid, "G1", reg.manifest_of("G1"), reg)
        return path.consume("w", ds(dsid), eb, ob, "ml-" + tag, joins=j, **kw)
    def test_required_use_fail_closed_and_honest_controls(self):
        env = self._env(); reg, dsr = env[3], env[5]; clk = Clock(100); pol = RC.CurrentnessPolicy(10, frozenset({"TRAIN"}), frozenset({"FORENSIC"}), "SUPPLIED-TEST-POLICY-NOT-GOVERNED")
        gate = RC.RevocationCurrentnessGate(datasets=dsr, generations=reg, clock=clk, policy=pol)
        # unrelated BASE: no gate supplied -> only a NAMED held, no blocker
        base = self._go(env, None); self.assertEqual(base.blockers, ()); self.assertIn("REVOCATION_CURRENTNESS_GATE_NOT_SUPPLIED_HELD", base.held)
        # genuine current
        o = gate.observe("w", "TRAIN", "D1", "G1"); x = self._go(env, gate, currentness_observation=o, currentness_use="TRAIN"); self.assertEqual(x.blockers, ()); self.assertTrue(x.usable_for_simulation); self.assertFalse(x.qualified)
        # missing observation / unclassified use / missing policy
        self.assertEqual(self._go(env, gate, currentness_use="TRAIN").blockers, ("REVOCATION_OBSERVATION_MISSING",))
        self.assertEqual(self._go(env, gate, currentness_observation=o, currentness_use="OTHER").blockers, ("REVOCATION_CURRENTNESS_USE_UNCLASSIFIED_HELD",))
        nopol = RC.RevocationCurrentnessGate(datasets=dsr, generations=reg, clock=clk); self.assertEqual(self._go(env, nopol, currentness_observation=o, currentness_use="TRAIN").blockers, ("REVOCATION_CURRENTNESS_POLICY_NOT_SUPPLIED_HELD",))
        # foreign consumer/use, wrong subject, forged, other-gate / wrong-ledger observation
        o2 = gate.observe("other", "TRAIN", "D1", "G1"); self.assertIn("REVOCATION_OBSERVATION_FOREIGN_CONSUMER_OR_USE", self._go(env, gate, currentness_observation=o2, currentness_use="TRAIN").blockers)
        oU = gate.observe("w", "FORENSIC", "D1", "G1"); self.assertIn("REVOCATION_OBSERVATION_FOREIGN_CONSUMER_OR_USE", self._go(env, gate, currentness_observation=oU, currentness_use="TRAIN").blockers)
        oS = gate.observe("w", "TRAIN", "D2", "G1"); self.assertIn("REVOCATION_OBSERVATION_FOREIGN_SUBJECT", self._go(env, gate, currentness_observation=oS, currentness_use="TRAIN").blockers)
        import dataclasses; forged = dataclasses.replace(o); self.assertIn("REVOCATION_OBSERVATION_NOT_ISSUED_FROM_THESE_LEDGERS", self._go(env, gate, currentness_observation=forged, currentness_use="TRAIN").blockers)
        reg2 = GL.GenerationRegistry(); dsr2 = DM.DatasetRegistry({"w"}, "L"); g2 = RC.RevocationCurrentnessGate(datasets=dsr2, generations=reg2, clock=clk, policy=pol); ow = g2.observe("w", "TRAIN", "D1", "G1")
        self.assertIn("REVOCATION_OBSERVATION_NOT_ISSUED_FROM_THESE_LEDGERS", self._go(env, gate, currentness_observation=ow, currentness_use="TRAIN").blockers)
        # stale by age (required fails; explicit STALE-allowed use is named held, never silent current)
        clk.t = 111; self.assertEqual(self._go(env, gate, currentness_observation=o, currentness_use="TRAIN").blockers, ("REVOCATION_CURRENTNESS_STALE_AGE",)); clk.t = 110; self.assertEqual(self._go(env, gate, currentness_observation=o, currentness_use="TRAIN").blockers, ())
        clk.t = 100; of = gate.observe("w", "FORENSIC", "D1", "G1"); clk.t = 500; y = self._go(env, gate, currentness_observation=of, currentness_use="FORENSIC"); self.assertEqual(y.blockers, ()); self.assertIn("REVOCATION_CURRENTNESS_STALE_ALLOWED_BY_POLICY:FORENSIC:AGE", y.held)
        clk.t = 99; self.assertEqual(self._go(env, gate, currentness_observation=o, currentness_use="TRAIN").blockers, ("REVOCATION_CLOCK_BEFORE_OBSERVATION",))
        # revocation advance after the observation (an UNRELATED dataset revoked): the observation is no longer current -> required fails, ledger advance is named
        clk.t = 100; dsr.revoke("w", "D2", 100, "bad", "ROGUE"); z = self._go(env, gate, currentness_observation=o, currentness_use="TRAIN"); self.assertEqual(z.blockers, ("REVOCATION_CURRENTNESS_STALE_LEDGER_ADVANCED",))
        o3 = gate.observe("w", "TRAIN", "D1", "G1"); self.assertEqual(self._go(env, gate, currentness_observation=o3, currentness_use="TRAIN").blockers, ())      # a fresh observation after the advance is current; D1 is not revoked
        # cold readback: a NEW gate over the same ledgers (one process) observes the same heads; the old gate's observation is not its own
        cold = RC.RevocationCurrentnessGate(datasets=dsr, generations=reg, clock=clk, policy=pol); self.assertIn("REVOCATION_OBSERVATION_NOT_ISSUED_FROM_THESE_LEDGERS", self._go(env, cold, currentness_observation=o3, currentness_use="TRAIN").blockers)
        oc = cold.observe("w", "TRAIN", "D1", "G1"); self.assertEqual((oc.dataset_basis, oc.generation_basis), (o3.dataset_basis, o3.generation_basis)); self.assertEqual(self._go(env, cold, currentness_observation=oc, currentness_use="TRAIN").blockers, ())
        # the consumed dataset itself revoked: still DATASET_REVOKED (not masked by a current observation)
        dsr.revoke("w", "D1", 100, "bad", "ROGUE"); o4 = gate.observe("w", "TRAIN", "D1", "G1"); self.assertIn("DATASET_REVOKED", self._go(env, gate, currentness_observation=o4, currentness_use="TRAIN").blockers)
    def test_malformed_policy_clock_and_moving_head_refuse(self):
        env = self._env(); reg, dsr = env[3], env[5]
        for bad in ((-1, frozenset({"A"}), frozenset(), "s"), (1, frozenset(), frozenset(), "s"), (1, frozenset({"A"}), frozenset({"A"}), "s"), (1, {"A"}, frozenset(), "s"), (1, frozenset({"A"}), frozenset(), "")): self.assertEqual(code(RC.CurrentnessPolicy, *bad), "REVOCATION_CURRENTNESS_POLICY_MALFORMED")
        pol = RC.CurrentnessPolicy(1, frozenset({"A"}), frozenset(), "s")
        self.assertEqual(code(RC.RevocationCurrentnessGate, datasets=dsr, generations=reg, clock=None), "REVOCATION_CURRENTNESS_PORT_MISSING")
        for t in (None, -1, 1.5, "1"): self.assertEqual(code(RC.RevocationCurrentnessGate(datasets=dsr, generations=reg, clock=lambda t=t: t, policy=pol).observe, "w", "A", "D1", "G1"), "REVOCATION_CURRENTNESS_CLOCK_INVALID")
        class Moving:
            n = 0
            def ledger(self): Moving.n += 1; return ((("x", Moving.n),))
        self.assertEqual(code(RC.RevocationCurrentnessGate(datasets=Moving(), generations=reg, clock=Clock(), policy=pol).observe, "w", "A", "D1", "G1"), "REVOCATION_LEDGER_READBACK_DISAGREES")
        self.assertEqual(code(RC.RevocationCurrentnessGate(datasets=dsr, generations=reg, clock=Clock(), policy=pol).observe, "", "A", "D1", "G1"), "REVOCATION_OBSERVATION_REQUEST_MALFORMED")
    def test_a_foreign_gate_and_its_own_observation_cannot_certify_the_route(self):
        env = self._env(); reg, dsr = env[3], env[5]; clk = Clock(100); pol = RC.CurrentnessPolicy(10, frozenset({"TRAIN"}), frozenset({"FORENSIC"}), "SUPPLIED-TEST-POLICY-NOT-GOVERNED")
        fg = RC.RevocationCurrentnessGate(datasets=DM.DatasetRegistry({"w"}, "L"), generations=GL.GenerationRegistry(), clock=clk, policy=pol); fo = fg.observe("w", "TRAIN", "D1", "G1")
        self.assertEqual(code(self._go, env, fg, currentness_observation=fo, currentness_use="TRAIN"), "REVOCATION_CURRENTNESS_GATE_NOT_BOUND_TO_THIS_ROUTES_LEDGERS")
        half = RC.RevocationCurrentnessGate(datasets=dsr, generations=GL.GenerationRegistry(), clock=clk, policy=pol); self.assertEqual(code(self._go, env, half, currentness_use="TRAIN"), "REVOCATION_CURRENTNESS_GATE_NOT_BOUND_TO_THIS_ROUTES_LEDGERS")
        own = RC.RevocationCurrentnessGate(datasets=dsr, generations=reg, clock=clk, policy=pol); self.assertEqual(self._go(env, own, currentness_observation=own.observe("w", "TRAIN", "D1", "G1"), currentness_use="TRAIN").blockers, ())
