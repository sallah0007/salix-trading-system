"""R101 item 32 (S3; B24 / P6 publication; in-process only; CODER_AUTHORED_EXECUTION; NO cross-process claim, NO durable store change; `qualified` stays False).
FOUND on R100 (tools/evidence/r101_repro_before.txt section 32): (a) a Reader-style wrapper exposing `get`/`token` but no `publication` was treated as a fenced source WITHOUT exclusion: a withdrawal (drop, ABA) tripped at the put FINISHED before the put and the effect still published (augmented (1,1) COMPLETE_VERIFIED, standalone one write VERIFIED); (b) a synchronous wrapper of `put_if_absent` that withdrew the source (drop, ABA) immediately before the real put, on the publisher's OWN thread, also published (fresh commit, commit retry after a crash, standalone).
R101: a STRICT consumer needs BOTH the fence token AND the native in-process publication window; a token-only source is the typed hold `SIM_ANCESTRY_FENCED_SOURCE_WITHOUT_EXCLUSION_HELD` before any effect; while a thread is in its put phase its own withdrawal/replacement is the typed hold `SIM_ANCESTRY_WITHDRAWAL_DURING_THE_PUT_HELD` and the put is not performed; a store without a conditional put is a typed hold. A withdrawal AFTER the put keeps the historical bytes with current eligibility false. The documented two-second fairness control and the standalone cold FW-import independence are unchanged (their R100 tests run with this file). Reentry is covered by the existing R100 reentrant tests. Cross-process exclusion stays with the storage/publisher owners."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_ml_composition as M, sim_ml_standalone as S
from . import test_r100_publication as P
class Reader:
    def __init__(self, s): self._s = s
    def get(self): return self._s.get()
    def token(self): return self._s.token()
def sync_wrap(store, match, act):
    real = store.put_if_absent
    def put(key, raw):
        if match(key): act()
        return real(key, raw)
    store.put_if_absent = put; return lambda: setattr(store, "put_if_absent", real)
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
HELD_READER = "SIM_ANCESTRY_FENCED_SOURCE_WITHOUT_EXCLUSION_HELD"; HELD_PUT = "SIM_ANCESTRY_WITHDRAWAL_DURING_THE_PUT_HELD"
class TokenOnly(unittest.TestCase):
    def test_1_a_token_only_wrapper_is_held_before_any_effect_augmented_and_standalone(self):
        for how in ("drop", "aba"):
            f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, Reader(s).get); tl = P.Timeline(); P.trip(c.st, lambda key: key.endswith("/commit"), s, how, tl)
            try: got = code(k.run)
            finally: P.finish(c.st)
            self.assertEqual((got, c.effects()), (HELD_READER, (0, 0)), how)
            u = P.Standalone(); c2, g, p, s2 = u.new(); P.trip(c2.st, lambda key: True, s2, how, P.Timeline())
            try: got2 = code(c2.consume, ancestry=Reader(s2).get)
            finally: P.finish(c2.st)
            self.assertEqual((got2, c2._writes, c2.read()["status"]), (HELD_READER, 0, "ABSENT"), how)
    def test_2_the_native_source_still_publishes_and_a_plain_unfenced_callable_keeps_the_non_strict_behaviour(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); k.run(); self.assertEqual(c.effects(), (1, 1))
class SameThread(unittest.TestCase):
    def test_3_a_synchronous_wrapper_that_withdraws_before_the_real_put_is_held_and_nothing_is_written(self):
        for how in ("drop", "aba"):
            f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); undo = sync_wrap(c.st, lambda key: key.endswith("/commit"), (lambda: s.drop()) if how == "drop" else (lambda: P.aba(s)))
            try: got = code(k.run)
            finally: undo()
            self.assertEqual(got, HELD_PUT, how); self.assertNotEqual(c.effects(), (1, 1), "the commit was not published")
            u = P.Standalone(); c2, g, p, s2 = u.new(); undo = sync_wrap(c2.st, lambda key: True, (lambda: s2.drop()) if how == "drop" else (lambda: P.aba(s2)))
            try: got2 = code(c2.consume, ancestry=s2.get)
            finally: undo()
            self.assertEqual((got2, c2._writes, c2.read()["status"]), (HELD_PUT, 0, "ABSENT"), how)
    def test_4_the_commit_retry_after_a_crash_is_held_the_same_way_and_a_clean_retry_then_completes_once(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get)
        def crash(): raise RuntimeError("cut")
        M.HOOKS["after_consume"] = crash
        try:
            try: k.run()
            except RuntimeError: pass
        finally: M.HOOKS.clear()
        undo = sync_wrap(c.st, lambda key: key.endswith("/commit"), lambda: s.drop())
        try: got = code(k.run)
        finally: undo()
        self.assertEqual(got, HELD_PUT); self.assertNotEqual(c.effects(), (1, 1))
    def test_5_a_withdrawal_after_the_put_keeps_the_historical_bytes_with_current_false(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); k.run(); a = k.seal(); self.assertEqual(c.effects(), (1, 1)); s.drop()
        self.assertEqual(c.effects(), (1, 1), "historical bytes stay"); self.assertFalse(k.current_use()["eligible"], "current is false after the withdrawal")
    def test_6_a_store_without_a_conditional_put_is_a_typed_hold_in_both_consumers(self):
        class NoCond:
            def __init__(self, st): self._st = st
            def __getattr__(self, n):
                if n == "put_if_absent": raise AttributeError(n)
                return getattr(self._st, n)
        f, c, L, v, s, e = P.mk(); real = c.st; c.st = NoCond(real)
        try: got = code(c._put, "SIMULATION/probe/key", {"a": 1})
        finally: c.st = real
        self.assertEqual(got, "SIM_ML_COMPOSITION_STORE_WITHOUT_CONDITIONAL_PUT_HELD"); self.assertEqual(c.effects(), (0, 0)); self.assertIsNone(real.get("SIMULATION/probe/key"))
        u = P.Standalone(); c2, g, p, s2 = u.new(); real2 = c2.st; c2.st = NoCond(real2)
        try: got2 = code(c2.consume, ancestry=s2.get)
        finally: c2.st = real2
        self.assertEqual(got2, "SIM_MLSA_STORE_WITHOUT_CONDITIONAL_PUT_HELD"); self.assertEqual(c2._writes, 0)
    def test_7_removal_control_without_the_put_phase_the_synchronous_withdrawal_publishes_again(self):
        keep = AN.AuthoritativeSource.put_phase
        import contextlib
        AN.AuthoritativeSource.put_phase = lambda self: contextlib.nullcontext()
        from stage_a.candidate_s3a import sim_prerequisites as PQ      # R102 (dated 2026-12-16): the put phase is no longer the ONLY guard. The control removes ALL THREE (the put phase, the native-source requirement and the insertion condition) to restore the R100 defect; with any one of the other two left in place the withdrawal is still held (that is the R102 gain, asserted in test_r102_publication)
        keep_req, keep_cond = AN.require_exclusion, PQ.conditioned; AN.require_exclusion = lambda ancestry, strict: None
        PQ.conditioned = lambda store, cond, lock=None: contextlib.nullcontext({"ran": True})
        try:
            f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); undo = sync_wrap(c.st, lambda key: key.endswith("/commit"), lambda: s.drop())
            try: got = code(k.run)
            finally: undo()
        finally: AN.AuthoritativeSource.put_phase = keep; AN.require_exclusion = keep_req; PQ.conditioned = keep_cond
        self.assertNotEqual(got, HELD_PUT); self.assertEqual(c.effects(), (1, 1), "this is the R100 defect the put phase closes")
    def test_8_removal_control_without_the_strict_exclusion_requirement_the_token_only_wrapper_publishes_again(self):
        keep = AN.require_exclusion; AN.require_exclusion = lambda ancestry, strict: None
        try:
            f, c, L, v, s, e = P.mk(); got = code(K.Composite(f, c, L, v, Reader(s).get).run)
        finally: AN.require_exclusion = keep
        self.assertNotEqual(got, HELD_READER); self.assertEqual(c.effects(), (1, 1))
if __name__ == "__main__": unittest.main()
