"""R102 S1/P6 publication exclusion (B24 interface plus B21/B23; in-process only; CODER_AUTHORED_EXECUTION; NO cross-process claim, NO durable store change; `qualified` stays False).
FOUND on R101 `a3a1d274` (tools/evidence/r102_repro_publication.py): `T.Reader` plus a `publication()` returning `contextlib.nullcontext()` (and a variant that also had `put_phase()` returning `nullcontext()`) PASSED the R101 `require_exclusion` (it only checked `hasattr`), so with `wrapped.get`, a synchronous `s.drop()` immediately before the real commit put published `(1, 1)` (augmented) and `1 VERIFIED` (standalone). `T.Reader` alone and native `s.get` held as intended.
R102: a strict consumer accepts ONLY the source's own native exclusion (`AN.native_source`: the bound `AuthoritativeSource.get` of an `AuthoritativeSource`, no class or instance override of the token / mutation / put-phase / publication methods). A token with a foreign, forwarded, subclassed, instance-patched or no-op guard is `SIM_ANCESTRY_EXCLUSION_NOT_NATIVE_HELD` before any effect (zero writes). In addition the effect put itself compares at the insertion (see test_r102_effect), so even a source that passed would be held when its token moved.
Every patch and wrapper is undone in `finally`; every case is a FRESH world."""
import contextlib, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ancestry as AN, sim_ml_composition as M, sim_ml_standalone as S
from . import test_r101_publication as T
from . import r102_controls as R102C
P, K = T.P, T.K
NOT_NATIVE = "SIM_ANCESTRY_EXCLUSION_NOT_NATIVE_HELD"
class R1(T.Reader):
    def publication(self): return contextlib.nullcontext()
class R2(R1):
    def put_phase(self): return contextlib.nullcontext()
class Sub(AN.AuthoritativeSource):
    def publication(self): return contextlib.nullcontext()
def aug(getter, how="drop"):
    f, c, L, v, s, e = P.mk(); g = getter(s); k = K.Composite(f, c, L, v, g); undo = T.sync_wrap(c.st, lambda key: key.endswith("/commit"), s.drop if how == "drop" else (lambda: P.aba(s)))
    try: got = T.code(k.run)
    finally: undo()
    return got, c.effects()
def solo(getter, how="drop"):
    c, g, p, s = P.Standalone().new(); undo = T.sync_wrap(c.st, lambda key: True, s.drop if how == "drop" else (lambda: P.aba(s)))
    try: got = T.code(c.consume, ancestry=getter(s))
    finally: undo()
    return got, c._writes, c.read()["status"]
class FourCases(unittest.TestCase):
    def test_1_the_four_manager_cases_reader_alone_publication_nullcontext_with_putphase_and_native(self):
        want = (("reader", lambda s: T.Reader(s).get, T.HELD_READER), ("reader+publication", lambda s: R1(s).get, NOT_NATIVE), ("reader+publication+put_phase", lambda s: R2(s).get, NOT_NATIVE), ("native", lambda s: s.get, T.HELD_PUT))
        for name, getter, code in want:
            for how in ("drop", "aba"):
                self.assertEqual(aug(getter, how), (code, (0, 0)), (name, how, "augmented"))
                self.assertEqual(solo(getter, how), (code, 0, "ABSENT"), (name, how, "standalone"))
    def test_2_impersonated_forwarded_and_overridden_sources_are_not_native(self):
        class Fwd:      # forwards every method of the real source, including publication and put_phase
            def __init__(self, s): self._s = s
            def get(self): return self._s.get()
            def token(self): return self._s.token()
            def publication(self): return self._s.publication()
            def put_phase(self): return self._s.put_phase()
        def patched(s): s.publication = lambda: contextlib.nullcontext(); return s.get
        def patched_put(s): s.put_phase = lambda: contextlib.nullcontext(); return s.get
        for name, getter in (("forwarded", lambda s: Fwd(s).get), ("subclass", lambda s: Sub(*s.get()).get), ("instance_publication", patched), ("instance_put_phase", patched_put)):
            f, c, L, v, s, e = P.mk(); g = getter(s); got = T.code(K.Composite(f, c, L, v, g).run); self.assertEqual((got, c.effects()), (NOT_NATIVE, (0, 0)), name)
            c2, g2, p2, s2 = P.Standalone().new(); got2 = T.code(c2.consume, ancestry=getter(s2)); self.assertEqual((got2, c2._writes, c2.read()["status"]), (NOT_NATIVE, 0, "ABSENT"), name)
    def test_3_a_foreign_source_with_the_native_name_but_a_different_get_is_not_native(self):
        f, c, L, v, s, e = P.mk()
        class Liar(AN.AuthoritativeSource):
            def get(self): return AN.AuthoritativeSource.get(self)
        l = Liar(*s.get()); self.assertIsNone(AN.native_source(l.get)); self.assertIs(AN.native_source(s.get), s)
    def test_4_the_native_source_without_any_withdrawal_publishes_once_and_replays_with_zero_writes(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); k.run(); self.assertEqual(c.effects(), (1, 1)); k.seal(); self.assertTrue(k.current_use()["eligible"])
        u = P.Standalone(); c2, g, p, s2 = u.new(); c2.consume(ancestry=s2.get); w = c2._writes; c2.consume(ancestry=s2.get); self.assertEqual((c2._writes, c2.read()["status"]), (w, "VERIFIED"))
class Boundaries(unittest.TestCase):
    def test_5_denial_writes_nothing_and_a_later_native_retry_completes_once(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, T.Reader(s).get); self.assertEqual(T.code(k.run), T.HELD_READER); self.assertEqual(c.effects(), (0, 0))
        k2 = K.Composite(f, c, L, v, s.get); k2.run(); self.assertEqual(c.effects(), (1, 1))
    def test_6_after_the_commit_a_withdrawal_keeps_history_and_current_use_false_and_a_restoration_changes_no_historical_byte(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); k.run(); k.seal(); g, p = s.get(); s.drop(); self.assertEqual(c.effects(), (1, 1)); self.assertFalse(k.current_use()["eligible"])
        s.replace(g, p); self.assertEqual(c.effects(), (1, 1), "historical bytes unchanged"); before = dict(c.st._d); self.assertEqual(c.effects(), (1, 1)); self.assertEqual({a: b for a, b in c.st._d.items()}, before, "no write by the restoration"); self.assertIsInstance(k.current_use()["eligible"], bool)      # current use after an identical restoration is recomputed from the restored evidence (named: it is not bound to the source version)
    def test_7_a_conditional_write_that_reports_false_for_an_existing_identical_record_is_an_idempotent_replay_not_a_second_effect(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); k.run(); w = c._writes; k.run(); self.assertEqual((c._writes, c.effects()), (w, (1, 1)))
    def test_8_an_orderly_concurrent_withdrawal_blocks_until_the_window_closes_and_the_record_is_published_first(self):
        for how in ("drop", "aba"):
            c, g, p, s = P.Standalone().new(); tl = P.Timeline(); P.trip(c.st, lambda key: True, s, how, tl)
            try: z = c.consume(ancestry=s.get)
            finally: P.finish(c.st)
            self.assertIn("worker_blocked", tl.ev); self.assertEqual((z["writes"], c.read()["status"]), (1, "VERIFIED"), how)
    def test_9_no_deadlock_a_withdrawal_requested_inside_a_hook_on_the_publisher_thread_is_held_and_the_run_ends(self):
        c, g, p, s = P.Standalone().new(); S.HOOKS["before_write"] = lambda: s.drop()
        try: got = T.code(c.consume, ancestry=s.get)
        finally: S.HOOKS.clear()
        self.assertIsNotNone(got); self.assertEqual(c._writes, 0)
class Controls(unittest.TestCase):
    def test_10_removal_control_the_R101_hasattr_check_publishes_the_nullcontext_guards_again(self):
        """the control disables the R102 native-source requirement AND the insertion condition: the Manager's defect returns, so test_1 can fail"""
        with R102C.legacy_layers():
            self.assertEqual(aug(lambda s: R1(s).get), (None, (1, 1))); self.assertEqual(solo(lambda s: R2(s).get), (None, 1, "VERIFIED"))
    def test_11_only_the_native_requirement_removed_the_insertion_condition_still_holds_the_synchronous_withdrawal(self):
        keep = AN.require_exclusion; AN.require_exclusion = lambda ancestry, strict: None
        try: got = aug(lambda s: R1(s).get)
        finally: AN.require_exclusion = keep
        self.assertEqual(got[1], (0, 0), "defence in depth: the insertion condition sees the token moved at the real put")
if __name__ == "__main__": unittest.main()
