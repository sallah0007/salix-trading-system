"""R56: durable append-only event logs + replay recovery for the ML dataset and generation registries (generic engineering over a supplied object store). Real child OS processes share ONLY the FileObjectStore directory. NOT covered: generation publish/issue state, principal sets/grants (re-supplied), six-join/union/request/view/context evidence; no durable-store qualification."""
import json, os, pathlib, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.ml import durable_ml as DML, revocation_currentness as RC
from stage_a.storage.file_object_store import FileObjectStore
from .test_r56_consumer_request import H
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man
from .test_r56_durable_issue import Mem
ROOT = pathlib.Path(__file__).resolve().parents[2]
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class MemL(Mem):
    def list_prefix(self, p): return [k for k in self.d if k.startswith(p)]
def fresh(store):
    ld, lg = DML.EventLog(store, "ml/ds", H), DML.EventLog(store, "ml/gen", H)
    return DML.DurableDatasetRegistry({"w"}, "TEST-GRANT-LABEL", ld), DML.DurableGenerationRegistry(lg), ld, lg
def populate(store):
    d, g, ld, lg = fresh(store)
    d.register("w", ds("D1")); d.register("w", ds("D2")); d.register("w", ds("D1")); d.link_binding("w", "BIND-1", "D1"); d.revoke("w", "D2", 5, "bad", "AUTH")
    g.register_manifest(man("G1")); g.register_manifest(man("G2")); g.append_lifecycle("G1", "COMPLETE_CERTIFIED", 10, "ok", "A"); g.append_lifecycle("G2", "COMPLETE_CERTIFIED", 11, "ok", "A"); g.append_lifecycle("G2", "REVOKED", 12, "bad", "A")
    return d, g
class Logs(unittest.TestCase):
    def test_replay_recovers_the_same_ledgers_and_state_and_idempotent_retries_are_not_logged(self):
        st = MemL(); d, g = populate(st); n = len(st.d)
        ld, lg = DML.EventLog(st, "ml/ds", H), DML.EventLog(st, "ml/gen", H); d2 = DML.DurableDatasetRegistry.recover(ld, {"w"}, "TEST-GRANT-LABEL"); g2 = DML.DurableGenerationRegistry.recover(lg)
        self.assertEqual((d2.ledger(), d2.binding_index(), sorted(d2._m), d2.manifest("D1")), (d.ledger(), d.binding_index(), sorted(d._m), d.manifest("D1"))); self.assertEqual((g2.ledger(), sorted(g2._manifests)), (g.ledger(), sorted(g._manifests))); self.assertEqual(len(g2.ledger()), 3); self.assertEqual(g2.eligible("G1"), g.eligible("G1")); self.assertEqual(g2.eligible("G2"), g.eligible("G2"))
        self.assertEqual((d2.is_revoked("D1"), d2.is_revoked("D2"), d2.is_revoked("ZZ")), (False, True, None)); self.assertEqual(len(st.d), n)       # the duplicate register of D1 wrote no second event
        o1 = RC.RevocationCurrentnessGate(datasets=d, generations=g, clock=lambda: 1, policy=RC.CurrentnessPolicy(5, frozenset({"U"}), frozenset(), "s")).observe("c", "U", "D1", "G1"); o2 = RC.RevocationCurrentnessGate(datasets=d2, generations=g2, clock=lambda: 1, policy=RC.CurrentnessPolicy(5, frozenset({"U"}), frozenset(), "s")).observe("c", "U", "D1", "G1")
        self.assertEqual((o1.dataset_basis, o1.generation_basis), (o2.dataset_basis, o2.generation_basis))                                      # the currentness basis survives cold recovery
    def test_recovered_instances_keep_validating_and_keep_logging(self):
        st = MemL(); populate(st); ld, lg = DML.EventLog(st, "ml/ds", H), DML.EventLog(st, "ml/gen", H); d2 = DML.DurableDatasetRegistry.recover(ld, {"w"}, "TEST-GRANT-LABEL")
        g2 = DML.DurableGenerationRegistry.recover(DML.EventLog(st, "ml/gen", H)); self.assertEqual(code(g2.append_lifecycle, "G2", "COMPLETE_CERTIFIED", 13, "x", "A"), "ML_LIFECYCLE_RESTORATION_HELD"); self.assertEqual(code(d2.register, "w", ds("D1", manifest_hash="other")), "DATASET_MANIFEST_IMMUTABLE"); self.assertEqual(code(d2.revoke, "w", "D1", 1, "x", "A"), "ML_LIFECYCLE_TS_REGRESSED"); self.assertEqual(code(d2.register, "evil", ds("D3")), "ML_CALLER_NOT_GRANTED")
        d2.register("w", ds("D3")); d3 = DML.DurableDatasetRegistry.recover(DML.EventLog(st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL"); self.assertIn("D3", d3._m)
    def test_gap_corruption_tamper_wrong_grants_and_replay_refusals_refuse_everything(self):
        st = MemL(); populate(st); ks = sorted(k for k in st.d if k.startswith("ml/ds/")); orig = dict(st.d)
        def rec(): return code(DML.DurableDatasetRegistry.recover, DML.EventLog(st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL")
        del st.d[ks[1]]; self.assertEqual(rec(), "DURABLE_ML_LOG_SEQUENCE_GAP"); st.d = dict(orig)
        st.d[ks[0]] = (b"{", 1); self.assertEqual(rec(), "DURABLE_ML_LOG_EVENT_CORRUPT"); st.d = dict(orig)
        e = json.loads(orig[ks[0]][0]); e["m"]["dataset_hash"] = "tampered"; st.d[ks[0]] = (DML._enc(e), 1); self.assertEqual(rec(), "DURABLE_ML_LOG_EVENT_CORRUPT"); st.d = dict(orig)
        self.assertTrue(code(DML.DurableDatasetRegistry.recover, DML.EventLog(st, "ml/ds", H), {"other"}, "TEST-GRANT-LABEL").startswith("DURABLE_ML_REPLAY_REFUSED:ML_CALLER_NOT_GRANTED"))      # wrong supplied grants
        e = json.loads(orig[ks[-1]][0]); e["ts"] = -1; e.pop("check"); e["check"] = H(e); st.d[ks[-1]] = (DML._enc(e), 1); self.assertTrue(rec().startswith("DURABLE_ML_REPLAY_REFUSED:"))      # a self-consistent but invalid event still re-validates
        st.d = dict(orig); self.assertIsNone(rec())                                                                                                   # restoration
        self.assertEqual(code(DML.EventLog, object(), "p", H), "DURABLE_ML_PORTS_NOT_SUPPLIED_HELD")
    def test_unacknowledged_append_poisons_the_instance_and_other_winner_refuses(self):
        st = MemL(); d, g, ld, lg = fresh(st); d.register("w", ds("D1")); st.drop = True
        self.assertEqual(code(d.register, "w", ds("D2")), "DURABLE_ML_LOG_APPEND_NOT_ACKNOWLEDGED_OR_OTHER_WINNER"); st.drop = False; self.assertEqual(code(d.register, "w", ds("D3")), "DURABLE_ML_INSTANCE_POISONED"); self.assertEqual(code(d.revoke, "w", "D1", 1, "r", "a"), "DURABLE_ML_INSTANCE_POISONED")
        st2 = MemL(); a = DML.DurableDatasetRegistry({"w"}, "L", DML.EventLog(st2, "ml/ds", H)); b = DML.DurableDatasetRegistry({"w"}, "L", DML.EventLog(st2, "ml/ds", H)); b._log.events(); a.register("w", ds("D1")); self.assertEqual(code(b.register, "w", ds("D9")), "DURABLE_ML_LOG_APPEND_NOT_ACKNOWLEDGED_OR_OTHER_WINNER")      # a concurrent writer already took sequence 0
class Child(unittest.TestCase):
    def test_separate_os_process_rebuilds_both_registries_only_from_files(self):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t) / "s"; dd, gg = populate(FileObjectStore(d))
            def run(): 
                r = subprocess.run([sys.executable, "-m", "tests.trk_stage_a.r56_ml_child", str(d)], capture_output=True, text=True, cwd=str(ROOT), env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
                try: return json.loads(r.stdout.strip().splitlines()[-1])
                except Exception: raise AssertionError((r.stdout[-300:], r.stderr[-500:]))
            x = run(); self.assertTrue(x["ok"], x); self.assertEqual((x["ds_ledger"], x["revoked_D1"], x["revoked_D2"], x["unknown"], x["m"], x["g"]), ([list(e) for e in dd.ledger()], False, True, None, ["D1", "D2"], ["G1", "G2"])); self.assertEqual(x["links"], {"BIND-1": ["D1"]})
            files = sorted(p for p in d.iterdir() if p.name.startswith("o_")); raw = {p: p.read_bytes() for p in files}
            for p in files:
                p.write_bytes(raw[p][:-5] + b"XXXXX"); y = run(); self.assertFalse(y["ok"], y); p.write_bytes(raw[p])
            self.assertTrue(run()["ok"])                                                                                                              # restoration
from .test_r56_revocation_currentness import Currentness as _Cur, Clock
from stage_a.ml import dataset_manifest as DM, generation_lifecycle as GL, writer_finalizer as WF, dataset_authority as DA
from .test_r41_separated_caller import supplied, AP, FB
from .test_r29_generation_lifecycle import ev
GRANTS = {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}
class Chain(_Cur):
    test_required_use_fail_closed_and_honest_controls = None
    test_malformed_policy_clock_and_moving_head_refuse = None
    test_a_foreign_gate_and_its_own_observation_cannot_certify_the_route = None
    def _env(self):
        pb, fkb, cob = self._feature("mom4", 2); rb = cob.accept_and_publish(pb, supplied(feature_id=FB), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc); self.c.declare_ancestry_complete(fkb.key(), "src")
        self.st = MemL(); self.dsr, self.reg, self.ld, self.lg = fresh(self.st); wf = DML.DurableGenerationAuthority(self.reg, GRANTS, "TEST-LABELS-NOT-PRINCIPALS", DML.EventLog(self.st, "ml/wf", H))
        for g in ("G1", "G2"): wf.write_manifest("w1", man(g)); wf.finalize("f1", g, 10, "cert")
        auth = DML.DurableDatasetAuthority(self.dsr, self.reg, DML.EventLog(self.st, "ml/union", H))
        for d in ("D1", "D2"): self.dsr.register("w", ds(d)); auth.declare_union("w", d, ())
        eb, ob = self._ml(cob, fkb, rb, "B1", FB, "BIND-B1"); return cob, eb, ob, self.reg, wf, self.dsr, auth
    def _recover(self, wf=True, union=True):
        d2 = DML.DurableDatasetRegistry.recover(DML.EventLog(self.st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL"); g2 = DML.DurableGenerationRegistry.recover(DML.EventLog(self.st, "ml/gen", H))
        wf2 = DML.DurableGenerationAuthority.recover(g2, GRANTS, "TEST-LABELS-NOT-PRINCIPALS", DML.EventLog(self.st, "ml/wf", H)) if wf else DML.DurableGenerationAuthority(g2, GRANTS, "TEST-LABELS-NOT-PRINCIPALS", DML.EventLog(MemL(), "x", H))
        a2 = DML.DurableDatasetAuthority.recover(d2, g2, DML.EventLog(self.st, "ml/union", H)) if union else DML.DurableDatasetAuthority(d2, g2, DML.EventLog(MemL(), "x", H)); return d2, g2, wf2, a2
    def test_consume_over_fully_recovered_registries_authority_and_facade_matches_the_original(self):
        env = self._env(); cob, eb, ob = env[0], env[1], env[2]; base = self._go(env, None); self.assertEqual(base.blockers, ())
        d2, g2, wf2, a2 = self._recover(); again = self._go((cob, eb, ob, g2, wf2, d2, a2), None); self.assertEqual(again.blockers, ()); self.assertEqual((again.usable_for_simulation, again.qualified), (base.usable_for_simulation, base.qualified))
        self.assertEqual(wf2.correlate("G1"), env[4].correlate("G1"))
    def test_each_missing_durable_piece_fails_closed_with_named_blockers_and_the_recovered_ledger_keeps_governing(self):
        env = self._env(); cob, eb, ob = env[0], env[1], env[2]
        d2, g2, wf2, a2 = self._recover(wf=False); self.assertTrue(any(b.startswith("GENERATION_MISMATCH") for b in self._go((cob, eb, ob, g2, wf2, d2, a2), None).blockers))          # no recovered writer/finalizer audit
        d2, g2, wf2, a2 = self._recover(union=False); self.assertTrue(self._go((cob, eb, ob, g2, wf2, d2, a2), None).blockers)                                                            # no recovered union declarations
        d2, g2, wf2, a2 = self._recover(); env2 = (cob, eb, ob, g2, wf2, d2, a2); d2.revoke("w", "D1", 100, "bad", "ROGUE"); self.assertIn("DATASET_REVOKED", self._go(env2, None).blockers); self.assertEqual(self._go(env, None).blockers, ())
    def test_facade_and_union_recovery_refuses_unfaithful_logs(self):
        env = self._env(); d2 = DML.DurableDatasetRegistry.recover(DML.EventLog(self.st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL"); g2 = DML.DurableGenerationRegistry.recover(DML.EventLog(self.st, "ml/gen", H))
        self.assertTrue(code(DML.DurableGenerationAuthority.recover, g2, {"MANIFEST_WRITER": {"other"}, "FINALIZER": {"f1"}}, "L", DML.EventLog(self.st, "ml/wf", H)).startswith("DURABLE_ML_REPLAY_REFUSED:ML_CALLER_NOT_GRANTED"))
        empty = DML.DurableGenerationRegistry(DML.EventLog(MemL(), "g", H)); self.assertTrue(code(DML.DurableGenerationAuthority.recover, empty, GRANTS, "L", DML.EventLog(self.st, "ml/wf", H)).startswith("DURABLE_ML_REPLAY_REFUSED:WRITE_NOT_THE_RECOVERED_MANIFEST"))
        self.assertTrue(code(DML.DurableDatasetAuthority.recover, DML.DurableDatasetRegistry({"w"}, "L", DML.EventLog(MemL(), "d", H)), g2, DML.EventLog(self.st, "ml/union", H)).startswith("DURABLE_ML_REPLAY_REFUSED:UNION_DATASET_UNKNOWN"))     # union recovered over a registry that lacks the dataset
        ks = sorted(k for k in self.st.d if k.startswith("ml/wf/")); fk = [k for k in ks if b'"FINALIZE"' in self.st.d[k][0]][0]; orig = self.st.d[fk]
        e = json.loads(orig[0]); e["ts"] = 77; e.pop("check"); e["check"] = H(e); self.st.d[fk] = (DML._enc(e), 1)            # self-consistent event that is NOT in the recovered ledger
        self.assertTrue(code(DML.DurableGenerationAuthority.recover, g2, GRANTS, "L", DML.EventLog(self.st, "ml/wf", H)).startswith("DURABLE_ML_REPLAY_REFUSED:FINALIZE_NOT_IN_THE_RECOVERED_LEDGER")); self.st.d[fk] = orig
        self.assertIsNone(code(DML.DurableGenerationAuthority.recover, g2, GRANTS, "L", DML.EventLog(self.st, "ml/wf", H)))                                                 # restoration
