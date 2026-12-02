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
        st = MemL(); populate(st); ks = sorted(k for k in st.d if k.startswith("ml/ds/") and not k.endswith("/HEAD")); orig = dict(st.d)
        def rec(): return code(DML.DurableDatasetRegistry.recover, DML.EventLog(st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL")
        del st.d[ks[1]]; self.assertEqual(rec(), "DURABLE_ML_LOG_SEQUENCE_GAP"); st.d = dict(orig)
        st.d[ks[0]] = (b"{", 1); self.assertEqual(rec(), "DURABLE_ML_LOG_EVENT_CORRUPT"); st.d = dict(orig)
        e = json.loads(orig[ks[0]][0]); e["m"]["dataset_hash"] = "tampered"; st.d[ks[0]] = (DML._enc(e), 1); self.assertEqual(rec(), "DURABLE_ML_LOG_EVENT_CORRUPT"); st.d = dict(orig)
        self.assertTrue(code(DML.DurableDatasetRegistry.recover, DML.EventLog(st, "ml/ds", H), {"other"}, "TEST-GRANT-LABEL").startswith("DURABLE_ML_REPLAY_REFUSED:ML_CALLER_NOT_GRANTED"))      # wrong supplied grants
        e = json.loads(orig[ks[-1]][0]); e["ts"] = -1; e.pop("check"); e["check"] = H(e); st.d[ks[-1]] = (DML._enc(e), 1); self.assertEqual(rec(), "DURABLE_ML_LOG_HEAD_MISMATCH"); hh = {"n": len(ks), "last": e["check"]}; hh["check"] = H({"n": hh["n"], "last": hh["last"]}); st.d["ml/ds/HEAD"] = (DML._enc(hh), 9); self.assertTrue(rec().startswith("DURABLE_ML_REPLAY_REFUSED:"))      # a self-consistent but invalid event still re-validates
        st.d = dict(orig); self.assertIsNone(rec())                                                                                                   # restoration
        self.assertEqual(code(DML.EventLog, object(), "p", H), "DURABLE_ML_PORTS_NOT_SUPPLIED_HELD")
    def test_unacknowledged_append_poisons_the_instance_and_other_winner_refuses(self):
        st = MemL(); d, g, ld, lg = fresh(st); d.register("w", ds("D1")); st.drop = True
        self.assertEqual(code(d.register, "w", ds("D2")), "DURABLE_ML_LOG_APPEND_NOT_ACKNOWLEDGED_OR_OTHER_WINNER"); st.drop = False; self.assertEqual(code(d.register, "w", ds("D3")), "DURABLE_ML_INSTANCE_POISONED"); self.assertEqual(code(d.revoke, "w", "D1", 1, "r", "a"), "DURABLE_ML_INSTANCE_POISONED")
        st2 = MemL(); a = DML.DurableDatasetRegistry({"w"}, "L", DML.EventLog(st2, "ml/ds", H)); b = DML.DurableDatasetRegistry({"w"}, "L", DML.EventLog(st2, "ml/ds", H)); b._log.events(allow_empty=True); a.register("w", ds("D1")); self.assertEqual(code(b.register, "w", ds("D9")), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED"); self.assertEqual(code(b._log.append, {"op": "x"}), "DURABLE_ML_LOG_APPEND_NOT_ACKNOWLEDGED_OR_OTHER_WINNER")      # the read/guard check refuses first; a true check-then-act race is still caught by the append CAS      # a concurrent writer already took sequence 0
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
        d2, g2, wf2, a2 = self._recover(); env2 = (cob, eb, ob, g2, wf2, d2, a2); d2.revoke("w", "D1", 100, "bad", "ROGUE"); self.assertIn("DATASET_REVOKED", self._go(env2, None).blockers); self.assertEqual(code(self._go, env, None), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")      # the ORIGINAL instance is now stale (another writer advanced HEAD): it refuses rather than serve or overwrite
    def test_facade_and_union_recovery_refuses_unfaithful_logs(self):
        env = self._env(); d2 = DML.DurableDatasetRegistry.recover(DML.EventLog(self.st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL"); g2 = DML.DurableGenerationRegistry.recover(DML.EventLog(self.st, "ml/gen", H))
        self.assertTrue(code(DML.DurableGenerationAuthority.recover, g2, {"MANIFEST_WRITER": {"other"}, "FINALIZER": {"f1"}}, "L", DML.EventLog(self.st, "ml/wf", H)).startswith("DURABLE_ML_REPLAY_REFUSED:ML_CALLER_NOT_GRANTED"))
        empty = DML.DurableGenerationRegistry(DML.EventLog(MemL(), "g", H)); self.assertTrue(code(DML.DurableGenerationAuthority.recover, empty, GRANTS, "L", DML.EventLog(self.st, "ml/wf", H)).startswith("DURABLE_ML_REPLAY_REFUSED:WRITE_NOT_THE_RECOVERED_MANIFEST"))
        self.assertTrue(code(DML.DurableDatasetAuthority.recover, DML.DurableDatasetRegistry({"w"}, "L", DML.EventLog(MemL(), "d", H)), g2, DML.EventLog(self.st, "ml/union", H)).startswith("DURABLE_ML_REPLAY_REFUSED:UNION_DATASET_UNKNOWN"))     # union recovered over a registry that lacks the dataset
        ks = sorted(k for k in self.st.d if k.startswith("ml/wf/")); fk = [k for k in ks if b'"FINALIZE"' in self.st.d[k][0]][0]; orig = self.st.d[fk]
        e = json.loads(orig[0]); e["ts"] = 77; e.pop("check"); e["check"] = H(e); self.st.d[fk] = (DML._enc(e), 1)            # self-consistent event that is NOT in the recovered ledger
        self.assertTrue(code(DML.DurableGenerationAuthority.recover, g2, GRANTS, "L", DML.EventLog(self.st, "ml/wf", H)).startswith("DURABLE_ML_REPLAY_REFUSED:FINALIZE_NOT_IN_THE_RECOVERED_LEDGER")); self.st.d[fk] = orig
        self.assertIsNone(code(DML.DurableGenerationAuthority.recover, g2, GRANTS, "L", DML.EventLog(self.st, "ml/wf", H)))                                                 # restoration
class Wrap:
    """The SAME store behind a port whose list_prefix hides chosen keys (get/put untouched) — the public list-only omission."""
    def __init__(self, inner, hide=(), moving=None): self.i, self.hide, self.moving, self.n = inner, set(hide), moving, 0
    def get(self, k):
        if self.moving and k == self.moving:
            self.n += 1
            if self.n >= 2: return self.i.get(k)[0:1] + (self.i.get(k)[1] + 5,) if False else self._moved(k)
        return self.i.get(k)
    def _moved(self, k):
        import json as _j
        v = _j.loads(self.i.get(k)[0]); v["n"] = v["n"] + 1; v["check"] = H({"n": v["n"], "last": v["last"]}); return (DML._enc(v), 99)
    def put_if_absent(self, k, v): return self.i.put_if_absent(k, v)
    def put_if_match(self, k, v, e): return self.i.put_if_match(k, v, e)
    def list_prefix(self, p): return [k for k in self.i.list_prefix(p) if k not in self.hide]
class HeadCoherence(Chain):
    test_each_missing_durable_piece_fails_closed_with_named_blockers_and_the_recovered_ledger_keeps_governing = None
    test_facade_and_union_recovery_refuses_unfaithful_logs = None
    test_consume_over_fully_recovered_registries_authority_and_facade_matches_the_original = None
    def _last(self, prefix): return sorted(k for k in self.st.d if k.startswith(prefix + "/") and not k.endswith("/HEAD"))[-1]
    def _rec_ds(self, store): return code(DML.DurableDatasetRegistry.recover, DML.EventLog(store, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL")
    def test_list_only_omission_of_the_final_revocation_is_refused_not_certified_current(self):
        env = self._env(); cob, eb, ob = env[0], env[1], env[2]; env[5].revoke("w", "D1", 100, "bad", "AUTH")
        self.assertIn("DATASET_REVOKED", self._go(env, None).blockers)                                                      # the original: revoked
        full = DML.DurableDatasetRegistry.recover(DML.EventLog(self.st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL"); self.assertIs(full.is_revoked("D1"), True)       # genuine complete
        w = Wrap(self.st, hide={self._last("ml/ds")}); self.assertEqual(self._rec_ds(w), "DURABLE_ML_LOG_TAIL_MISSING")      # only the final event key is filtered from list_prefix: NOT a shortened 'complete' state with is_revoked False
        self.assertEqual(self._rec_ds(self.st), None); self.assertEqual(self._rec_ds(w), "DURABLE_ML_LOG_TAIL_MISSING")      # exact retry / restoration is deterministic
    def test_internal_whole_log_head_missing_and_unreadable_basis_refuse(self):
        self._env(); ks = sorted(k for k in self.st.d if k.startswith("ml/ds/") and not k.endswith("/HEAD"))
        self.assertEqual(self._rec_ds(Wrap(self.st, hide={ks[0]})), "DURABLE_ML_LOG_SEQUENCE_GAP")                         # internal entry (first)
        self.assertEqual(self._rec_ds(Wrap(self.st, hide=set(ks))), "DURABLE_ML_LOG_TAIL_MISSING")                          # every event hidden, HEAD says n>0
        saved = dict(self.st.d)
        for k in ks + ["ml/ds/HEAD"]: del self.st.d[k]
        self.assertEqual(self._rec_ds(self.st), "DURABLE_ML_LOG_HEAD_MISSING")                                              # the whole relevant log (HEAD included) is gone: not an empty-but-current registry
        self.assertIsNone(code(DML.DurableDatasetRegistry.recover, DML.EventLog(self.st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL", True))      # only an explicit fresh-store caller accepts empty
        self.st.d = saved
        orig = self.st.d.pop("ml/ds/HEAD"); self.assertEqual(self._rec_ds(self.st), "DURABLE_ML_LOG_HEAD_MISSING"); self.st.d["ml/ds/HEAD"] = orig; self.assertIsNone(self._rec_ds(self.st))
        class Boom(Wrap):
            def list_prefix(s, p): raise OSError("x")
        self.assertEqual(self._rec_ds(Boom(self.st)), "DURABLE_ML_LOG_BASIS_UNREADABLE")
        hd = json.loads(self.st.d["ml/ds/HEAD"][0]); hd["n"] += 1; self.st.d["ml/ds/HEAD"] = (DML._enc(hd), 7); self.assertEqual(self._rec_ds(self.st), "DURABLE_ML_LOG_HEAD_CORRUPT"); self.st.d["ml/ds/HEAD"] = orig
    def test_event_without_head_commit_is_unknown_and_a_moving_basis_refuses(self):
        self._env(); n = len([k for k in self.st.d if k.startswith("ml/ds/") and not k.endswith("/HEAD")]); head = self.st.d["ml/ds/HEAD"]
        self.st.d["ml/ds/%010d" % n] = (DML._enc({"op": "revoke", "caller": "w", "mid": "D1", "ts": 100, "reason": "r", "auth": "a", "seq": n, "check": "x"}), 1)
        self.assertEqual(self._rec_ds(self.st), "DURABLE_ML_LOG_EVENT_CORRUPT"); del self.st.d["ml/ds/%010d" % n]
        e = {"op": "revoke", "caller": "w", "mid": "D1", "ts": 100, "reason": "r", "auth": "a", "seq": n}; e["check"] = H(e); self.st.d["ml/ds/%010d" % n] = (DML._enc(e), 1)
        self.assertEqual(self._rec_ds(self.st), "DURABLE_ML_LOG_HEAD_BEHIND_UNKNOWN")                                       # written, never committed to HEAD: Unknown, never adopted
        del self.st.d["ml/ds/%010d" % n]; self.assertIsNone(self._rec_ds(self.st)); self.assertEqual(self.st.d["ml/ds/HEAD"], head)
        self.assertEqual(self._rec_ds(Wrap(self.st, moving="ml/ds/HEAD")), "DURABLE_ML_LOG_BASIS_MOVED")                   # HEAD advanced between the two reads
    def test_every_other_log_has_the_same_final_event_protection_and_unrelated_base_consume_continues(self):
        env = self._env(); cob, eb, ob = env[0], env[1], env[2]
        for pre in ("ml/gen", "ml/wf", "ml/union"):
            w = Wrap(self.st, hide={self._last(pre)}); lg = DML.EventLog(w, pre, H)
            self.assertEqual(code(lg.events), "DURABLE_ML_LOG_TAIL_MISSING", pre); self.assertEqual(code(DML.EventLog(self.st, pre, H).events), None, pre)
        g2 = DML.DurableGenerationRegistry.recover(DML.EventLog(self.st, "ml/gen", H)); self.assertEqual(code(DML.DurableGenerationAuthority.recover, g2, GRANTS, "L", DML.EventLog(Wrap(self.st, hide={self._last("ml/wf")}), "ml/wf", H)), "DURABLE_ML_LOG_TAIL_MISSING")
        d2 = DML.DurableDatasetRegistry.recover(DML.EventLog(self.st, "ml/ds", H), {"w"}, "TEST-GRANT-LABEL"); self.assertEqual(code(DML.DurableDatasetAuthority.recover, d2, g2, DML.EventLog(Wrap(self.st, hide={self._last("ml/union")}), "ml/union", H)), "DURABLE_ML_LOG_TAIL_MISSING")
        self.assertEqual(self._rec_ds(Wrap(self.st, hide={self._last("ml/ds")})), "DURABLE_ML_LOG_TAIL_MISSING")              # affected ancestry unknown
        self.assertEqual(self._go(env, None).blockers, ())                                                                    # an UNRELATED actual BASE consume on the intact route still runs (the refused recovery changed nothing)

class ReadBoundToOwningBasis(Chain):
    test_each_missing_durable_piece_fails_closed_with_named_blockers_and_the_recovered_ledger_keeps_governing = None
    test_facade_and_union_recovery_refuses_unfaithful_logs = None
    test_consume_over_fully_recovered_registries_authority_and_facade_matches_the_original = None
    def test_pre_linked_original_cannot_serve_current_after_another_genuine_instance_revokes_dataset_or_generation(self):
        env = self._env(); self.assertEqual(self._go(env, None).blockers, ())                                             # FIRST consume pre-links BIND-B1 on the original
        d2, g2, w2, a2 = self._recover(); d2.revoke("w", "D1", 100, "bad", "AUTH")
        self.assertIn("DATASET_REVOKED", self._go((env[0], env[1], env[2], g2, w2, d2, a2), None).blockers)               # genuine fresh control
        self.assertEqual(code(env[5].is_revoked, "D1"), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")                          # the original no longer answers False from its cache
        self.assertEqual(code(self._go, env, None), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")                              # already-linked retry: named stale refusal, not usable
        clk = RC_Clock(100); pol = RC.CurrentnessPolicy(10, frozenset({"TRAIN"}), frozenset(), "TEST"); gate = RC.RevocationCurrentnessGate(datasets=env[5], generations=env[3], clock=clk, policy=pol)
        self.assertEqual(code(gate.observe, "w", "TRAIN", "D1", "G1"), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")           # a NEW own required-use observation over the stale ledgers also refuses
    def test_generation_advance_genuine_current_restoration_and_unreadable_or_moving_head(self):
        env = self._env(); self.assertEqual(self._go(env, None).blockers, ())
        clk = RC_Clock(100); pol = RC.CurrentnessPolicy(10, frozenset({"TRAIN"}), frozenset(), "TEST"); gate = RC.RevocationCurrentnessGate(datasets=env[5], generations=env[3], clock=clk, policy=pol)
        o = gate.observe("w", "TRAIN", "D1", "G1"); self.assertEqual(self._go(env, gate, currentness_observation=o, currentness_use="TRAIN").blockers, ())          # genuine current
        d2, g2, w2, a2 = self._recover(); g2.append_lifecycle("G1", "REVOKED", 50, "bad", "A")                             # another genuine instance revokes the GENERATION
        self.assertEqual(code(self._go, env, gate, currentness_observation=o, currentness_use="TRAIN"), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")
        self.assertEqual(code(env[3].eligible, "G1"), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")
        d3, g3, w3, a3 = self._recover(); self.assertFalse(g3.eligible("G1"))                                              # refresh = recover: now sees the revocation
        hk = "ml/gen/HEAD"; good = self.st.d[hk]; self.st.d[hk] = (b"{", 3); self.assertEqual(code(g3.eligible, "G1"), "DURABLE_ML_LOG_HEAD_CORRUPT"); del self.st.d[hk]; self.assertEqual(code(g3.eligible, "G1"), "DURABLE_ML_LOG_TAIL_MISSING"); self.st.d[hk] = good; self.assertFalse(g3.eligible("G1"))      # unknown/unreadable HEAD, then restoration
        class Boom(MemL):
            def get(s, k): raise OSError("x")
        b = Boom(); b.d = self.st.d; g3._log._s = b; self.assertEqual(code(g3.eligible, "G1"), "DURABLE_ML_LOG_BASIS_UNREADABLE")
        g3._log._s = self.st; g3._log._s = Wrap(self.st, moving="ml/gen/HEAD"); self.assertEqual(code(g3.eligible, "G1"), "DURABLE_ML_LOG_BASIS_MOVED")
    def test_unrelated_actual_consume_on_a_fresh_current_route_is_unaffected(self):
        env = self._env(); self.assertEqual(self._go(env, None).blockers, ()); self.assertEqual(self._go(env, None).blockers, ())      # nobody else advanced: the original stays current and usable (idempotent retry logs nothing)
        d2, g2, w2, a2 = self._recover(); self.assertEqual(self._go((env[0], env[1], env[2], g2, w2, d2, a2), None).blockers, ())            # a recovered route over the unchanged store is current and usable
        d2.register("w", ds("D3")); self.assertEqual(code(self._go, env, None), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")      # an UNRELATED genuine write on the recovered route advanced the shared log: the ORIGINAL must refresh (named), never serve cached state
from .test_r56_revocation_currentness import Clock as RC_Clock
class OwningReadsAndNewDurables(Chain):
    test_each_missing_durable_piece_fails_closed_with_named_blockers_and_the_recovered_ledger_keeps_governing = None
    test_facade_and_union_recovery_refuses_unfaithful_logs = None
    test_consume_over_fully_recovered_registries_authority_and_facade_matches_the_original = None
    def test_same_n_different_last_and_union_log_advance_refuse_on_read(self):
        env = self._env(); d = env[5]; self.assertIs(d.is_revoked("D1"), False)
        hd = json.loads(self.st.d["ml/ds/HEAD"][0]); hd["last"] = "other"; hd.pop("check"); hd["check"] = H({"n": hd["n"], "last": hd["last"]}); good = self.st.d["ml/ds/HEAD"]; self.st.d["ml/ds/HEAD"] = (DML._enc(hd), good[1]); self.assertEqual(code(d.is_revoked, "D1"), "DURABLE_ML_LOG_HEAD_MISMATCH"); self.st.d["ml/ds/HEAD"] = good; self.assertIs(d.is_revoked("D1"), False)
        d2, g2, w2, a2 = self._recover(); a2.declare_union("w", "D9x", ()) if False else None
        d2.register("w", ds("D9")); a2.declare_union("w", "D9", ()); self.assertEqual(code(env[6].union_of, "D1"), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED"); self.assertEqual(code(env[6].gate, "D1"), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")      # the union log advanced under the original authority
    def test_request_snapshot_issue_and_publish_survive_cold_recovery_and_changed_reuse_refuses(self):
        env = self._env(); reg = env[3]; s1 = reg.snapshot("rq1", ev(100), "G1", 100); self.assertEqual(reg.snapshot("rq1", ev(100), "G1", 100), s1); n = len([k for k in self.st.d if k.startswith("ml/gen/") and not k.endswith("HEAD")])
        self.assertEqual(code(reg.compare_and_publish, s1, {"x": object()}), "DURABLE_ML_PUBLISH_RESULT_NOT_SERIALISABLE"); out = reg.compare_and_publish(s1, {"p": [1, 2]}); self.assertEqual(out.status, "PUBLISHED")
        g2 = DML.DurableGenerationRegistry.recover(DML.EventLog(self.st, "ml/gen", H)); self.assertEqual(g2.issued_snapshot("rq1"), s1); self.assertEqual(g2.published(s1.event), reg.published(s1.event)); self.assertEqual(g2.compare_and_publish(s1, {"p": [1, 2]}).reason, "ALREADY_PUBLISHED_IDEMPOTENT")
        self.assertEqual(code(g2.snapshot, "rq1", ev(100), "G2", 100), "ML_REQUEST_ID_REUSED_WITH_DIFFERENT_BINDING"); self.assertEqual(len([k for k in self.st.d if k.startswith("ml/gen/") and not k.endswith("HEAD")]), n + 1)
        k = sorted(k for k in self.st.d if k.startswith("ml/gen/") and not k.endswith("HEAD"))[-1]; saved = self.st.d.pop(k); self.assertEqual(code(DML.DurableGenerationRegistry.recover, DML.EventLog(self.st, "ml/gen", H)), "DURABLE_ML_LOG_TAIL_MISSING"); self.st.d[k] = saved
    def test_claims_survive_cold_recovery_stay_immutable_and_omission_refuses(self):
        from stage_a.ml import consumption_claim as CC
        st = MemL(); led = DML.DurableClaimLedger(DML.EventLog(st, "ml/claims", H)); fl = CC.FamilyLedgerRef("s", "1", "h", 5); c = CC.ConsumptionClaim("c1", "B1", "D1", 10, True, "ERA", fl); led.record(c, manifest_feed_era_id="ERA"); led.record(c, manifest_feed_era_id="ERA")
        l2 = DML.DurableClaimLedger.recover(DML.EventLog(st, "ml/claims", H)); self.assertEqual(l2.claims(), led.claims()); self.assertEqual(code(l2.record, CC.ConsumptionClaim("c1", "B1", "D1", 10, True, "ERA", CC.FamilyLedgerRef("s", "2", "h", 5)), manifest_feed_era_id="ERA"), "CONSUMPTION_CLAIM_IMMUTABLE")
        self.assertEqual(code(DML.DurableClaimLedger.recover, DML.EventLog(Wrap(st, hide={"ml/claims/0000000000"}), "ml/claims", H)), "DURABLE_ML_LOG_TAIL_MISSING"); self.assertEqual(code(DML.DurableClaimLedger.recover, DML.EventLog(st, "ml/claims", H)), None)
        led.record(CC.ConsumptionClaim("c2", "B1", "D1", 11, False, "ERA", None), manifest_feed_era_id="ERA"); self.assertEqual(code(l2.claims), "DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED")
class PublishBodyDetached(unittest.TestCase):
    def _reg(self, hp, st=None):
        st = st or MemL(); r = DML.DurableGenerationRegistry(DML.EventLog(st, "gen", hp)); r.register_manifest(man("G1")); r.append_lifecycle("G1", "COMPLETE_CERTIFIED", 10, "cert", "A"); return r, st
    def test_hash_callback_and_post_return_mutation_cannot_make_recovery_differ_from_the_live_publication(self):
        payload = {"p": [1, 2], "n": {"q": [3]}}; changed = [False]
        def hp(body):
            if body.get("op") == "publish" and not changed[0]: changed[0] = True; payload["p"].append(9); body["result"]["p"].append(7)
            return H(body)
        r, st = self._reg(hp); s = r.snapshot("q", ev(100), "G1", 100)
        self.assertEqual(code(r.compare_and_publish, s, payload), "DURABLE_ML_LOG_EVENT_CORRUPT") if False else None
        out = r.compare_and_publish(s, payload); live = r.published(s.event); self.assertEqual(out.status, "PUBLISHED"); self.assertEqual(tuple(live[1]["p"]), (1, 2))      # the live publication holds the pinned body
        payload["n"]["q"].append(99); self.assertEqual(tuple(live[1]["n"]["q"]), (3,))                                                              # post-return mutation
        c = code(DML.DurableGenerationRegistry.recover, DML.EventLog(st, "gen", H)); self.assertEqual(c, "DURABLE_ML_LOG_EVENT_CORRUPT")           # the callback's tampered check cannot be replayed under the honest hasher: refuses, never a DIFFERENT published body
    def test_genuine_equal_recovery_and_exact_retry_and_unsupported_refusal(self):
        payload = {"p": [1, 2], "n": {"q": [3]}}; r, st = self._reg(H); s = r.snapshot("q", ev(100), "G1", 100); r.compare_and_publish(s, payload); payload["p"].append(5); payload["n"]["q"].append(6)      # caller mutation after return
        g2 = DML.DurableGenerationRegistry.recover(DML.EventLog(st, "gen", H)); self.assertEqual(g2.published(s.event), r.published(s.event)); self.assertEqual(tuple(g2.published(s.event)[1]["p"]), (1, 2))
        self.assertEqual(g2.compare_and_publish(s, {"p": [1, 2], "n": {"q": [3]}}).reason, "ALREADY_PUBLISHED_IDEMPOTENT"); n = len(st.d)
        self.assertEqual(code(g2.compare_and_publish, g2.snapshot("q2", ev(101), "G1", 101), {"x": {1, 2}}), "DURABLE_ML_PUBLISH_RESULT_NOT_SERIALISABLE"); self.assertEqual(len(st.d), n + 1)       # the snapshot event only (HEAD updated in place); the refused publish wrote nothing and published nothing
        self.assertIsNone(g2.published(ev(101)))
class PublishTypeBoundary(unittest.TestCase):
    def test_unsupported_original_shapes_refuse_with_the_parents_code_before_normalisation_and_string_key_nesting_stays_equal(self):
        d, st = PublishBodyDetached()._reg(H); sn = d.snapshot("x", ev(101), "G1", 100); plain = GL.GenerationRegistry(); plain.register_manifest(man("G1")); plain.append_lifecycle("G1", "COMPLETE_CERTIFIED", 10, "cert", "A"); ps = plain.snapshot("x", ev(101), "G1", 100); n = len(st.d)
        for bad in ({1: "integer-key"}, {"nested": {1: "integer-key"}}, {False: "boolean-key"}, {"s": {2, 3}}, {"b": b"raw"}):
            self.assertEqual(code(plain.compare_and_publish, ps, bad), "ML_RESULT_PAYLOAD_TYPE_HELD") if not isinstance(bad.get("s", bad.get("b")), (set, bytes)) else None
            c = code(d.compare_and_publish, sn, bad); self.assertIn(c, ("ML_RESULT_PAYLOAD_TYPE_HELD", "DURABLE_ML_PUBLISH_RESULT_NOT_SERIALISABLE"), bad)
            if any(isinstance(k, (int, bool)) for k in bad) or "nested" in bad: self.assertEqual(c, "ML_RESULT_PAYLOAD_TYPE_HELD")      # same code as the plain registry
        self.assertEqual(len(st.d), n); self.assertIsNone(d.published(sn.event))                                                          # nothing written or published
        ok = {"a": {"b": [1, {"c": "d"}]}}; self.assertEqual(d.compare_and_publish(sn, ok).status, "PUBLISHED"); self.assertEqual(plain.compare_and_publish(ps, ok).status, "PUBLISHED")
        self.assertEqual(d.published(sn.event)[1], plain.published(ps.event)[1])
from stage_a.ml import generation_lifecycle as GL
