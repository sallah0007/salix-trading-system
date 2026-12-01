"""R56: carried-upstream evidence (BuildPlan s14A) through the EXISTING recovered ML consume chain: durable issuer readback of the ISSUED package, H1/H2 context pin readback, revocation-currentness gate, six joins, claims ledger, over state reconstructed from durable files.
PARENT (in-process, genuine own) and a SEPARATE OS PROCESS (cold recovery, `r56_consume_child` mode `evid`) run the SAME labelled SUPPLIED test scenarios (test Health suppliers and a list sink; NOT a governed instance) and must record identical candidate evidence.
Scope: a raising sink stops the consume BEFORE the generation snapshot; the consumer's own earlier binding work (dataset register/link in `request_binding`) is NOT claimed absent (see the exact before/after asserted below). Evidence only; no normative carrier, custody, or opaque-id equality."""
import dataclasses, json, pathlib, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.ml import consumption_claim as CC_
from . import r56_consume_world as W
from .test_r56_consume_child import run

class ChainCarriedEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.d = pathlib.Path(cls.tmp.name) / "s"; cls.t = W.world_obj(); cls.X = X = W.assemble(cls.t, cls.d, True); fk = X["fk"]
        cls.p = X["iss"].issue("ml-C1", {fk: "ml-C1"}, query_asof=15); cls.pf = pathlib.Path(cls.tmp.name) / "pkg.json"; cls.pf.write_text(json.dumps(dataclasses.asdict(cls.p)))
        W.consume(cls.t, X, package=cls.p)                                                                                                         # links BIND-C1 -> D1 (as the genuine consume does) so a claim can be recorded
        X["auth"].record_claim(CC_.ConsumptionClaim("claim-1", "BIND-C1", "D1", 100, True, "E1", CC_.FamilyLedgerRef("s", "1", "h", 5)))      # a non-empty claims log (an empty log is not recoverable without the explicit fresh-store flag)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def test_parent_scenarios_record_the_computed_decision_through_issuer_h1_h2_and_the_currentness_gate(self):
        X = self.X; gate = W.RC.RevocationCurrentnessGate(datasets=X["dsr"], generations=X["reg"], clock=W.Clock(100), policy=W.POLICY); obs = gate.observe("w", "TRAIN", "D1", "G1")
        r = W.evidence_scenarios(self.t, X, self.p, gate, obs)
        own = r["own"]; self.assertEqual(own["blockers"], []); self.assertEqual([x["verdict"] for x in own["records"]], ["NOT_AFFECTED_NO_PROVEN_DEPENDENCY"])
        self.assertEqual(r["affected"]["records"][0]["use"], "BLOCK_PROVEN_DEPENDENCY"); self.assertIn("HEALTH_PROVEN_DEPENDENCY_ON_FAILED_SUBJECT", r["affected"]["blockers"])
        self.assertEqual(r["unknown"]["records"][0]["verdict"], "UNDETERMINED_LINEAGE_UNREAD"); self.assertTrue(any(b.startswith("HEALTH_REQUIRED_ANCESTRY_UNPROVEN") for b in r["unknown"]["blockers"]))
        self.assertEqual((r["unbound"]["records"][0]["use"], r["unbound"]["records"][0]["verdict"]), ("REFUSE_CONSUMER_UNBOUND", "NOT_EVALUATED"))
        self.assertEqual(r["restored"], r["own"])                                                                                                   # exact restoration: same blockers and the same fresh evidence as the genuine own run
        for k in ("own", "affected", "unknown", "unbound", "restored"): self.assertEqual(len(r[k]["records"]), 1, k); self.assertTrue(r[k]["chain_ran"], k)        # the issuer/context/gate chain ran in every scenario
    def test_a_cold_recovered_process_records_exactly_the_same_evidence_as_the_parent(self):
        X = self.X; gate = W.RC.RevocationCurrentnessGate(datasets=X["dsr"], generations=X["reg"], clock=W.Clock(100), policy=W.POLICY); obs = gate.observe("w", "TRAIN", "D1", "G1")
        parent = W.evidence_scenarios(self.t, X, self.p, gate, obs); child = run(self.d, self.pf, "gate evid")
        self.assertTrue(child["ok"], child); self.assertEqual(child["evid"], parent)
    def test_a_failed_sink_stops_before_the_snapshot_on_a_fresh_world_and_the_prior_binding_work_is_stated_exactly(self):
        d = pathlib.Path(self.tmp.name) / "fresh"; t = W.world_obj(); X = W.assemble(t, d, True); p = X["iss"].issue("ml-C1", {X["fk"]: "ml-C1"}, query_asof=15)
        st = lambda: (X["reg"].issued_snapshot("ml-C1") is not None, X["dsr"].binding_index().get("BIND-C1"))
        before = st()
        def boom(r): raise RuntimeError("down")
        for bad, cd in ((boom, "CARRIED_EVIDENCE_SINK_RAISED"), (7, "CARRIED_EVIDENCE_SINK_UNUSABLE_HELD")):
            with self.assertRaises(Refusal) as x: W.consume(t, X, package=p, carried_evidence_sink=bad)
            self.assertEqual(x.exception.code, cd); self.assertFalse(X["reg"].issued_snapshot("ml-C1") is not None)                                  # stopped BEFORE the generation snapshot
        after = st(); self.assertEqual((before[0], after[0]), (False, False)); self.assertEqual((before[1], after[1]), (None, ["D1"]))                                  # EXACT earlier legitimate work: `request_binding` linked BIND-C1 -> D1 BEFORE the recorder; the sink failure then stopped everything after it (no snapshot)
        ok = W.summ(W.consume(t, X, package=p)); self.assertEqual(ok["blockers"], []); self.assertTrue(st()[0])                                    # control: no sink = legacy consume unchanged and issues the snapshot
if __name__ == "__main__": unittest.main()
