"""R105 item 2 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no authority appointed): recovery is carried through EACH actual effect, the connected mode cannot be reset by ordinary mutation, and durable inputs are typed before SQLite conversion.
FOUND on R104 `4412002a` (Manager, reproduced): a witnessed augmented feed reopened with `compose_connected`, consume connected, witness revoked before `Composite.run` or in `after_consume`: prepare, commit and seal were all written although `current_recovery()` was HELD:REVOKED; `joint_expected['APPROVAL']` could be mutated in place to the new identity; `del c.connected` then `joint_strict=False`, `prereq=None` permitted a new verified standalone write; durable `set_input(identity=1)` was stored by SQLite as '1' and matched the expected text '1'.
R105: the recovery basis is re-read at the effect guard, at the insertion condition and at the seal; `joint_expected` is a read-only mapping; `__delattr__` is locked like `__setattr__`; durable inputs are validated before conversion."""
import copy, os, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_ml_standalone as S, sim_recording as REC, sim_composite as K, sim_ancestry as AN, sim_prerequisites as PQ, sim_sources as SRC
from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
from . import r91_world as RW, test_r102_effect as E
from .test_r92_provider import ledger_for
from .test_r98_ancestry import expected
from .test_r103_joint import EXP, full, T, P
from .test_r104_joint import fx, solo_connected, code_of
def cworld(prereq):
    """the connected augmented world: connected create, run, independent CUR witness, reopen through compose_connected, connected consume, composite"""
    f0 = F.Feed.new_connected(F.STEPS, {"fw_ml": "ML_FW_AUGMENTED", "learned": list(RW.LEARNED)}); f0.run()
    w = REC.HistoricalWitness.capture("W-R105", f0.rec._astore, include_current=True); src = REC.WitnessSource().pin(w)
    g = F.Feed.compose_connected(copy.deepcopy(f0.images()), f0.anchors, historical=w, witness_source=src, expect_strict_loss=True)
    c = M.SimFwMlConsume(g); SRC.connect(c, fx(), prereq); L, ver = ledger_for(c, available_at=9); g_, p = expected(c, "direct"); s = AN.AuthoritativeSource(g_, p)
    return g, c, K.Composite(g, c, L, ver, s.get), w, src
def run(k, hooks=None):
    st = {"on": False, "kind": "direct"}; M.HS = E.E.factory(M, st)
    for n, h in (hooks or {}).items(): M.HOOKS[n] = h
    try: return T.code(k.run)
    finally:
        M.HS = E.E.ORIG["M"]
        for n in (hooks or {}): M.HOOKS.pop(n, None)
def sealed(k): return len([x for x in k.evidence._d]) if hasattr(k.evidence, "_d") else None
class Through(unittest.TestCase):
    def test_1_baseline_a_current_witness_runs_prepare_commit_and_seal_once(self):
        b, ins = full(); g, c, k, w, src = cworld(b); self.assertEqual(g.current_recovery(), "ELIGIBLE"); got = run(k); self.assertIsNone(got, got); self.assertEqual(c.effects(), (1, 1)); self.assertEqual(sealed(k), 1)
    def test_2_witness_revoked_before_run_writes_nothing(self):
        b, ins = full(); g, c, k, w, src = cworld(b); src.revoke(w.source_id); self.assertTrue(g.current_recovery().startswith("HELD:")); got = run(k)
        self.assertIn("CONNECTED_RECOVERY_NOT_CURRENT", str(got)); self.assertEqual((c.effects(), c._writes, sealed(k)), ((0, 0), 0, 0))
    def test_3_witness_revoked_after_the_consume_guard_blocks_commit_and_seal_and_never_promotes_the_partial_prepare(self):
        b, ins = full(); g, c, k, w, src = cworld(b); got = run(k, {"after_consume": lambda: src.revoke(w.source_id)})
        self.assertIn("CONNECTED_RECOVERY_NOT_CURRENT", str(got)); self.assertEqual(sealed(k), 0, "no seal"); keys = list(c.st._d)
        self.assertFalse([x for x in keys if x.endswith("/commit")], "no commit"); self.assertNotEqual(c.read()["status"], "COMPLETE_VERIFIED", "a partial prepare is never promoted to a complete record")
        self.assertIn("CONNECTED_RECOVERY_NOT_CURRENT", str(run(k)), "a retry while HELD adds nothing"); self.assertEqual(sealed(k), 0)
    def test_4_witness_revoked_after_the_commit_blocks_the_seal_only_and_history_is_kept(self):
        b, ins = full(); g, c, k, w, src = cworld(b); got = run(k, {"after_commit": lambda: src.revoke(w.source_id)}); self.assertIn("CONNECTED_RECOVERY_NOT_CURRENT", str(got)); self.assertEqual((c.effects(), sealed(k)), ((1, 1), 0), "the legitimate commit stays; nothing is sealed")
    def test_5_the_insertion_condition_itself_holds_when_the_witness_is_revoked_between_guard_and_put(self):
        b, ins = full(); g, c, k, w, src = cworld(b); undo = T.sync_wrap(c.st, lambda key: key.endswith("/commit"), lambda: src.revoke(w.source_id))
        try: got = run(k)
        finally: undo()
        self.assertIsNotNone(got); self.assertFalse([x for x in c.st._d if x.endswith("/commit")], "the commit put was refused inside the store call"); self.assertEqual(sealed(k), 0)
class Locks(unittest.TestCase):
    def test_6_joint_expected_cannot_be_mutated_in_place_and_del_connected_is_refused(self):
        b, ins = full(); got, w, c = solo_connected(b)
        def mut(): c.joint_expected["APPROVAL"] = ("NEW-ID", "SCOPE-ML")
        with self.assertRaises(TypeError): mut()
        self.assertEqual(c.joint_expected["APPROVAL"], EXP["APPROVAL"])
        for n in ("connected", "joint_strict", "prereq", "joint_expected"): self.assertEqual(code_of(lambda n=n: delattr(c, n)), "SIM_CONNECTED_JOINT_MODE_IS_LOCKED_HELD", n)
        self.assertTrue(c.connected and c.joint_strict and c.prereq is b)
        ins["APPROVAL"].set(True, identity="NEW-ID"); st = {"on": False, "kind": "direct"}; self.assertFalse(c.current_eligible()[0], "the changed identity is not the expected one")
    def test_7_the_caller_s_own_dict_is_not_the_connected_expectation(self):
        b, ins = full(); mine = dict(EXP); c = P.Standalone().new()[0]; SRC.connect(c, SRC.SimFixtureSources(mine, SRC.LABEL), b); mine["APPROVAL"] = ("OTHER", "S"); self.assertEqual(c.joint_expected["APPROVAL"], EXP["APPROVAL"])
class Typed(unittest.TestCase):
    def _store(self):
        d = tempfile.mkdtemp(); ds = DurableObjectStore(os.path.join(d, "s.db")); ds.declare_input("APPROVAL", "1", "S", True); return ds
    def test_8_identity_and_scope_must_be_exact_text_on_declaration_update_and_rebind_and_survive_restart(self):
        ds = self._store(); path = ds.path
        for bad in (1, True, 1.0, b"1", ("1",), "", None):
            if bad is None: continue
            self.assertEqual(code_of(lambda bad=bad: ds.set_input("APPROVAL", True, identity=bad)), "SIM_DURABLE_INPUT_MALFORMED_HELD", repr(bad)); self.assertEqual(code_of(lambda bad=bad: ds.set_input("APPROVAL", True, scope=bad)), "SIM_DURABLE_INPUT_MALFORMED_HELD", repr(bad))
            self.assertEqual(code_of(lambda bad=bad: ds.declare_input("X", bad, "S", True)), "SIM_DURABLE_INPUT_MALFORMED_HELD", repr(bad)); self.assertEqual(code_of(lambda bad=bad: ds.declare_input("X", "i", bad, True)), "SIM_DURABLE_INPUT_MALFORMED_HELD", repr(bad))
        for bad in (1, 0, "T", "True", 1.0): self.assertEqual(code_of(lambda bad=bad: ds.set_input("APPROVAL", bad)), "SIM_DURABLE_INPUT_MALFORMED_HELD", repr(bad))
        self.assertEqual(ds.current_inputs()["APPROVAL"][1:3], ("1", "S"), "nothing was stored by a refused update"); self.assertEqual(ds.current_inputs()["APPROVAL"][3], 1, "and the version did not move")
        ds.set_input("APPROVAL", True, identity="2"); ds.set_input("APPROVAL", True, identity="1"); ds.close(); ds2 = DurableObjectStore(path); r = ds2.current_inputs()["APPROVAL"]; self.assertEqual((r[1], r[2], r[3]), ("1", "S", 3), "a legitimate rebind is kept across restart and moves the version (ABA)")
        self.assertIs(type(r[1]), str)
class C1Probe(unittest.TestCase):
    """C1 design control ONLY (no runtime wiring): the R103 model after a SECOND issuance (K2). The brief names `stale K proof after K2 when a detached snapshot head is edited`; the model has no K2 object, so the probe records exactly what the R103 model does."""
    def test_9_probe_a_second_issuance_does_not_move_the_journal_head_so_the_earlier_K_proof_still_promotes_and_a_fresh_issuance_also_does(self):
        from . import test_r103_c1_model as C
        r = C.mk(); p = r.v.prove(r.view, "K"); p2 = r.v.prove(r.view, "K2"); snap = dict(r.v._issued.snapshot()); first = list(snap)[0]; snap[first] = "EDITED"      # the detached copy is edited
        self.assertEqual(r.use(proof=p), (True, "OK"), "PROBE (named gap): the earlier K proof is not made stale by an issuance of K2"); self.assertEqual(r.use(proof=p2), (False, "PROOF_FOR_ANOTHER_KEY"))
        self.assertNotEqual(snap[first], dict(r.v._issued.snapshot())[first], "editing the detached copy never reaches the table")
        self.assertEqual(r.use(proof=r.v.prove(r.view, "K")), (True, "OK"), "a fresh issuance promotes")
if __name__ == "__main__": unittest.main()
