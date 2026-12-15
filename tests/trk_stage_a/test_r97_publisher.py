"""R97 item 9 (SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; in-process only: NO real cross-process guarantee is inferred, and a real conditional publication needs the storage/publisher owner (decision-packet answer B)). The Manager reproduced on R96 (`r91_world.world(True)`, `ledger_for(c, available_at=9)`, `prov`,
`go(c, readback=p)`, `HOOKS['after_consume']` = a same-thread `L.revoke((fid, v), v)`): the withdrawal landed AFTER the prepared prefix and BEFORE the commit, yet the fresh run wrote the commit and read VERIFIED (1,1); a retry then held; `before_adopt` held with zero effects; `after_commit` kept the history; a cross-thread revoke at `before_adopt` was FENCED, head stayed 1, and an explicit retry succeeded.
R97 defines ONE effect instant THROUGH the commit: (1) a ledger append is refused while a use is active, INCLUDING from the holding thread (typed `..._BY_THE_SAME_THREAD`), also through an alias of the same ledger and at any nesting depth; (2) authority, Health and the provider are re-read after the prepared prefix and before the commit, and a change holds the commit and leaves the RECOVERABLE prefix. The two protections OVERLAP;
each is shown necessary only when the other is removed. A timeout is never described as applied: the refused withdrawal changes nothing and needs an explicit retry."""
import copy, threading, unittest
from stage_a.candidate_s3a import sim_provider as PV, sim_ml_composition as M
from .r91_world import world, cold, snap, changed, go, code
from .test_r92_provider import ids, ledger_for, prov
from .test_r91_adoption import act_revoke
from .test_r93_authority import crash_at
from .test_r94_provider import crash_at_with
SAME = "SIM_PROVIDER_LEDGER_APPEND_INSIDE_AN_ACTIVE_USE_BY_THE_SAME_THREAD_HELD"
def setup(): f, c = world(True); fid, ver, ev = ids(); L, v = ledger_for(c, available_at=9); return f, c, fid, L, v, prov(L, v)
class Base(unittest.TestCase):
    def setUp(self): self.old = PV.FENCE_WAIT; PV.FENCE_WAIT = 0.4; M.HOOKS.clear()
    def tearDown(self): M.HOOKS.clear(); PV.FENCE_WAIT = self.old
def same_thread_revoke(L, fid, v, out):
    def hook():
        try: L.revoke((fid, v), v); out.append("REVOKED")
        except Exception as e: out.append(str(getattr(e, "code", e)))
    return hook
class Instant(Base):
    def test_1_the_manager_reproduction_a_same_thread_withdrawal_after_the_prepared_prefix_is_refused_and_the_use_commits_consistently(self):
        f, c, fid, L, v, p = setup(); out = []; M.HOOKS["after_consume"] = same_thread_revoke(L, fid, v, out); r = code(go, c, readback=p); M.HOOKS.clear()
        self.assertIsNone(r, r); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED")); self.assertEqual(out, [SAME]); self.assertEqual(L.head()[0], 1)      # refused, typed, and the ledger did not move
        L.revoke((fid, v), v); self.assertEqual(L.head()[0], 2); self.assertEqual(c.read()["status"], "VERIFIED")      # AFTER the use it applies; the earlier historical effect is not rewritten
        g, c2 = cold(f); self.assertEqual(c2.read()["status"], "VERIFIED"); self.assertTrue(code(go, c2, readback=prov(L, v)), "after the withdrawal a NEW use of a cold handle is held (the exact replay is the committed history)")
    def test_2_removal_control_A_without_the_same_thread_refusal_the_pre_commit_reread_holds_the_commit_and_the_prefix_is_recoverable(self):
        f, c, fid, L, v, p = setup(); orig = PV.ProviderLedger.append
        def lenient(self, kind, body): return self._append(kind, body)      # the R96 behaviour: the holding thread may append
        PV.ProviderLedger.append = lenient
        try:
            out = []; M.HOOKS["after_consume"] = same_thread_revoke(L, fid, v, out); r = code(go, c, readback=p); M.HOOKS.clear()
            self.assertEqual(out, ["REVOKED"]); self.assertTrue(r and "HELD" in r, r)
            g, c2 = cold(f); self.assertEqual(c2.read()["status"], "INCOMPLETE")      # the prepared prefix is durable, the commit is NOT: nothing reads VERIFIED
            rr = code(go, c2, readback=prov(L, v)); self.assertTrue(rr, "the retry is held while the publication stays withdrawn"); self.assertEqual(c2.read()["status"], "INCOMPLETE")
        finally: PV.ProviderLedger.append = orig
    def test_3_removal_control_B_with_BOTH_protections_removed_the_Manager_defect_returns(self):
        f, c, fid, L, v, p = setup(); orig = PV.ProviderLedger.append; cls = [x for x in vars(M).values() if isinstance(x, type) and hasattr(x, "_final_read")][0]; orig_fr = cls._final_read
        orig_rc = cls._recheck
        def first_only(self, *a, **k):      # the pre-commit re-read is the SECOND call of a fresh run: neutralise every call after the first
            n = getattr(self, "_r97_n", 0); self._r97_n = n + 1
            return orig_rc(self, *a, **k) if n == 0 else None
        PV.ProviderLedger.append = lambda self, kind, body: self._append(kind, body); cls._final_read = lambda self, readback, req: None; cls._recheck = first_only
        try:
            out = []; M.HOOKS["after_consume"] = same_thread_revoke(L, fid, v, out); r = code(go, c, readback=p); M.HOOKS.clear()
            self.assertEqual(out, ["REVOKED"]); self.assertIsNone(r, r); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))      # the withdrawal landed before the commit and the commit still wrote: the reproduced defect
        finally: PV.ProviderLedger.append = orig; cls._final_read = orig_fr; cls._recheck = orig_rc
        f2, c2, fid2, L2, v2, p2 = setup(); out = []; M.HOOKS["after_consume"] = same_thread_revoke(L2, fid2, v2, out); self.assertIsNone(code(go, c2, readback=p2)); M.HOOKS.clear(); self.assertEqual(out, [SAME])      # restored
    def test_4_before_adopt_after_commit_and_the_cross_thread_timeout_with_an_explicit_retry(self):
        f, c, fid, L, v, p = setup(); b = snap(f); out = []; M.HOOKS["before_adopt"] = same_thread_revoke(L, fid, v, out); self.assertIsNone(code(go, c, readback=p)); M.HOOKS.clear(); self.assertEqual(out, [SAME])
        f, c, fid, L, v, p = setup(); res = []
        def other():
            L2 = PV.ProviderLedger(L.st, L.src)
            def run():
                try: L2.revoke((fid, v), v); res.append("REVOKED")
                except Exception as e: res.append(getattr(e, "code", str(e)))
            t = threading.Thread(target=run); t.start(); t.join(5)
        M.HOOKS["before_adopt"] = other; self.assertIsNone(code(go, c, readback=p)); M.HOOKS.clear()
        self.assertEqual(res, ["SIM_PROVIDER_LEDGER_APPEND_FENCED_BY_AN_ACTIVE_USE_HELD"]); self.assertEqual(L.head()[0], 1, "the timeout applied NOTHING"); L.revoke((fid, v), v); self.assertEqual(L.head()[0], 2)      # only an EXPLICIT retry applies it
        f, c, fid, L, v, p = setup(); self.assertIsNone(code(go, c, readback=p)); L.revoke((fid, v), v); self.assertEqual(c.read()["status"], "VERIFIED")      # after_commit: history stays verifiable
    def test_5_nested_reentry_and_an_alias_of_the_same_ledger_are_refused_and_the_fence_is_released(self):
        f, c, fid, L, v, p = setup(); alias = PV.ProviderLedger(L.st, L.src)
        with L.use_fence():
            with L.use_fence(): pass
            for ledger in (L, alias):
                with self.assertRaises(Exception) as e: ledger.revoke((fid, v), v)
                self.assertEqual(e.exception.code, SAME)      # the outer use is still active after the inner one exits
        self.assertEqual(L.head()[0], 1); alias.revoke((fid, v), v); self.assertEqual(L.head()[0], 2)      # no deadlock and no leaked depth: released after the outermost exit
        with self.assertRaises(RuntimeError):
            with L.use_fence(): raise RuntimeError("x")
        L.restore((fid, v), v); self.assertEqual(L.head()[0], 3)      # an exception inside a use releases it too
    def test_6_an_actual_concurrent_writer_and_a_use_never_produce_an_interleaved_commit_with_the_withdrawal_inside(self):
        f, c, fid, L, v, p = setup(); res = []; go_flag = threading.Event()
        def writer():
            go_flag.wait(5); L2 = PV.ProviderLedger(L.st, L.src)
            for _ in range(10):
                try: L2.revoke((fid, v), v); res.append("REVOKED"); return
                except Exception as e: res.append(getattr(e, "code", str(e))); 
        t = threading.Thread(target=writer); M.HOOKS["before_adopt"] = lambda: (go_flag.set(), t.join(0.1)); t.start()
        r = code(go, c, readback=p); M.HOOKS.clear(); t.join(10)
        self.assertIsNone(r, r); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED")); self.assertIn("REVOKED", res); self.assertTrue(any("FENCED" in x for x in res[:-1]) or res[0] == "REVOKED"); self.assertEqual(L.head()[0], 2)      # exactly one withdrawal, applied only after the use
class Others(Base):
    def test_7_authority_changing_between_the_prepared_prefix_and_the_commit_holds_the_commit_and_the_prefix_completes_later_once(self):
        f, c, fid, L, v, p = setup(); M.HOOKS["after_consume"] = lambda: act_revoke(f, c, None); r = code(go, c, readback=p); M.HOOKS.clear(); self.assertTrue(r, "the commit is held when authority changed after the prepared prefix")
        g, c2 = cold(f); self.assertEqual(c2.read()["status"], "INCOMPLETE")
        from .test_r91_adoption import A
        f.w.auth.mutate_program(A.B79.RA, revoked=False); g, c3 = cold(f); h = go(c3, readback=prov(L, v)); self.assertEqual((c3.effects(), c3.read()["status"]), ((1, 1), "VERIFIED")); k = go(c3, readback=prov(L, v)); self.assertEqual(c3.effects(), (1, 1))      # completes once, never twice
    def test_8_a_crash_between_the_prefix_and_the_commit_then_a_withdrawal_then_a_prepared_retry_is_held_without_deadlock(self):
        f, c, fid, L, v, p = setup(); crash_at_with(c, p); L.revoke((fid, v), v); g, c2 = cold(f); b = snap(g); r = code(go, c2, readback=p); self.assertTrue(r, r); self.assertEqual(changed(b, snap(g)), {}); self.assertEqual(c2.read()["status"], "INCOMPLETE")
    def test_9_the_strict_provider_type_is_preserved_no_downgrade_through_the_new_recheck(self):
        f, c, fid, L, v, p = setup(); crash_at_with(c, p); data = p(fid, v, ids()[2]); L.revoke((fid, v), v); g, c2 = cold(f); r = code(go, c2, readback=lambda a, b, e: copy.deepcopy(data)); self.assertTrue(r and "DOWNGRADED" in r, r); self.assertEqual(c2.read()["status"], "INCOMPLETE")
if __name__ == "__main__": unittest.main()
