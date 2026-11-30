"""R56: the ACTUAL ML consume (reverse-H1 link, six joins, writer facade, generation request snapshot, currentness, issued-package readback, context pin readback, Health) in a SEPARATE OS process over state reconstructed from durable files only. Exact reconstructed-vs-re-supplied inventory: r56_consume_world docstring. Single machine, FileObjectStore; no provider/durable-store qualification; feature view / row snapshot manifests are NOT part of this proof."""
import dataclasses, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest
from stage_a.ml import consumption_claim as CC_
from . import r56_consume_world as W
ROOT = pathlib.Path(__file__).resolve().parents[2]
def run(d, pkg, mode):
    r = subprocess.run([sys.executable, "-m", "tests.trk_stage_a.r56_consume_child", str(d), str(pkg), mode], capture_output=True, text=True, cwd=str(ROOT), env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: raise AssertionError((r.stdout[-300:], r.stderr[-600:]))
class ColdConsume(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.d = pathlib.Path(cls.tmp.name) / "s"; cls.t = W.world_obj(); X = cls.X = W.assemble(cls.t, cls.d, True); fk = X["fk"]
        cls.p = X["iss"].issue("ml-C1", {fk: "ml-C1"}, query_asof=15); cls.pf = pathlib.Path(cls.tmp.name) / "pkg.json"; cls.pf.write_text(json.dumps(dataclasses.asdict(cls.p)))
        gate = W.RC.RevocationCurrentnessGate(datasets=X["dsr"], generations=X["reg"], clock=W.Clock(100), policy=W.POLICY); obs = gate.observe("w", "TRAIN", "D1", "G1")
        cls.g_c1 = W.summ(W.consume(cls.t, X, package=cls.p, gate=gate, obs=obs, use="TRAIN")); cls.g_plain = W.summ(W.consume(cls.t, X, package=cls.p)); cls.g_base = W.summ(W.consume(cls.t, X, "B1", dsid="D2"))
        X["auth"].record_claim(CC_.ConsumptionClaim("claim-1", "BIND-C1", "D1", 100, True, "E1", CC_.FamilyLedgerRef("s", "1", "h", 5)))
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def _copy(self):
        c = pathlib.Path(tempfile.mkdtemp(dir=self.tmp.name)) / "s"; shutil.copytree(self.d, c); return c
    def _drop(self, d, prefix, last_only=False):
        fs = W.FileObjectStore(d); ks = sorted(k for k in fs.list_prefix(prefix) if not k.endswith("/HEAD")); ks = ks[-1:] if last_only else ks; sav = {}
        for k in ks: p = fs._p(k); sav[p] = open(p, "rb").read(); os.remove(p)
        return sav
    def _restore(self, sav):
        for p, b in sav.items(): open(p, "wb").write(b)
    def test_parent_golden_is_genuinely_usable_and_unqualified(self):
        for g in (self.g_c1, self.g_plain, self.g_base): self.assertEqual(g["blockers"], []); self.assertTrue(g["usable"]); self.assertFalse(g["qualified"]); self.assertTrue(g["included"])
        self.assertEqual(self.X["evaluations"], (1, 1))
    def test_actual_consume_in_a_separate_process_matches_the_parent_with_no_reevaluation_and_the_durable_h1(self):
        r = run(self.d, self.pf, "gate"); self.assertTrue(r["ok"], r); self.assertEqual(r["c1"], self.g_c1); self.assertEqual(r["evaluations"], [0, 0]); self.assertTrue(r["h1_final"]); self.assertEqual(r["before"], {"snapshot_issued": True, "reverse_h1_link": True, "issued_record_registers": False})      # BEFORE the consume the child already holds the durable snapshot issue and reverse-H1 link; the request manifest is registered only by the durable issue record at readback      # stored outcomes adopted; rows were cleared, so a re-evaluation could not have delivered
        self.assertEqual(run(self.d, self.pf, "plain")["c1"], self.g_plain); self.assertEqual(run(self.d, self.pf, "base")["base"], self.g_base)                              # unrelated BASE window consumed without issuer/context/gate
        c = run(self.d, self.pf, "claims"); self.assertEqual(c["claims"], ["claim-1"]); self.assertEqual(c["claim_changed"], "CONSUMPTION_CLAIM_IMMUTABLE")
    def test_missing_foreign_changed_and_unknown_durable_pieces_refuse_and_restoration_works(self):
        d = self._copy(); pf = pathlib.Path(self.tmp.name) / "chg.json"; j = json.loads(self.pf.read_text()); j["query_asof"] = 16; pf.write_text(json.dumps(j))
        self.assertEqual(run(d, pf, "plain").get("code"), "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE")                                                   # a changed package is not the issued one
        sav = self._drop(d, "issue/package/"); self.assertEqual(run(d, self.pf, "plain").get("code"), "CONSUMER_RESPONSE_NOT_ISSUED"); self._restore(sav); self.assertEqual(run(d, self.pf, "plain")["c1"], self.g_plain)
        for pre in ("ml/ds/", "ml/gen/", "ml/wf/", "ml/union/"):
            sav = self._drop(d, pre, last_only=True); r = run(d, self.pf, "plain"); self.assertEqual(r.get("code"), "DURABLE_ML_LOG_TAIL_MISSING", pre); self._restore(sav); self.assertEqual(run(d, self.pf, "plain")["c1"], self.g_plain, pre)      # omitted final event of EVERY owning log: refused, then restored
        sav = self._drop(d, "final-resolution/"); r = run(d, self.pf, "plain"); self.assertFalse(r.get("ok") and r["c1"]["usable"], r); self._restore(sav)                       # final identity/outcome missing: a recomputation (rows cleared) cannot deliver
        self.assertEqual(run(d, self.pf, "noctx")["c1"]["usable"], False); self.assertIn("CONTEXT_PINNED_IDENTITY_REQUIRES_H1_AND_H2_READBACK", run(d, self.pf, "noctx")["c1"]["blockers"])
    def test_revocation_by_another_genuine_process_is_seen_cold_and_unrelated_base_survives_unknown_claims(self):
        d = self._copy(); from stage_a.ml import durable_ml as DML
        L = lambda p: DML.EventLog(W.FileObjectStore(d), p, W.H); other = DML.DurableDatasetRegistry.recover(L("ml/ds"), {"w"}, "TEST-GRANT-LABEL"); other.revoke("w", "D1", 100, "bad", "AUTH")
        r = run(d, self.pf, "gate"); self.assertTrue(r["ok"], r); self.assertIn("DATASET_REVOKED", r["c1"]["blockers"]); self.assertFalse(r["c1"]["usable"])
        d2 = self._copy(); sav = self._drop(d2, "ml/claims/", last_only=True); self.assertEqual(run(d2, self.pf, "claims").get("code"), "DURABLE_ML_LOG_TAIL_MISSING")      # the claims ancestry is unknown
        b = run(d2, "-", "base noclaimrecovery"); self.assertTrue(b["ok"], b); self.assertEqual(b["base"], self.g_base); self._restore(sav); self.assertEqual(run(d2, self.pf, "claims")["claims"], ["claim-1"])      # an unrelated ACTUAL BASE consume still runs; restoration
if __name__ == "__main__": unittest.main()
