"""R102 S1 joint effect boundary (B14 B15 B16 B18 D5 D18 TR-08/11, B21/B23, P6; SIM; CODER_AUTHORED_EXECUTION; strict opt-in; `qualified` stays False; NOT a Health source, NOT a governed approval or authority).
FOUND on R101 `a3a1d274` (tools/evidence/r102_repro_effect.py): R101 `HealthWatch` and the Feed prerequisite are re-checked at the effect GUARD, before the final reads and before `put_if_absent` is CALLED. A wrapper of the store call that changes a prerequisite immediately before delegating to the real put (`T.sync_wrap` with the Health supply turned on, or the first `/audit/` key of the Feed deleted) was therefore not seen: augmented `(1, 1)` VERIFIED and only afterwards `current` false (Health: direct, indirect, unreadable), solo one VERIFIED; for the audit key the ML effect stayed `(1, 1)` VERIFIED and only the final seal was `SIM_COMPOSITE_NOT_SEALABLE_HELD`.
R102: ONE in-process conditional publication boundary. `sim_prerequisites.install` puts a condition layer on the store; the effect puts run `_insertion_cond` / the standalone condition INSIDE the store call, immediately before the real insertion, whatever wrapper sits in front of it: bound snapshot, Feed prerequisite, the SAME Health decision, the joint authority epoch, the ancestry fence token and (when injected) every VERSIONED prerequisite (`AUTHORITY`, `APPROVAL`, `HEALTH`, `PREREQUISITE`: exact identity and scope, monotone version, ABA moves it) against the snapshot taken at the guard. A store that never delegates to the layer is a typed hold after the put (named limit: an in-process caller cannot stop a foreign store writing). In-process only; no cross-process exclusion, no durable compare.
Every patch, wrapper and hook is undone in `finally`; every case is a FRESH world."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_composition as M, sim_ml_standalone as S, sim_prerequisites as PQ
from . import test_r101_effect_boundary as E, test_r101_publication as T, r102_controls as R102C
P, K = T.P, T.K
def aug(kind, act_on=True, prereq=None, mutate=None):
    st = {"on": False, "kind": kind}; M.HS = E.factory(M, st)
    try:
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get)
        if prereq is not None: c.prereq = prereq
        def act():
            if act_on: st.update(on=True)
            if mutate: mutate()
        undo = T.sync_wrap(c.st, lambda key: key.endswith("/commit"), act)
        try: got = T.code(k.run)
        finally: undo()
        return got, c.effects(), k.current_use()["eligible"], (f, c, L, v, s, e, k)
    finally: M.HS = E.ORIG["M"]
def solo(kind, act_on=True, prereq=None, mutate=None):
    st = {"on": False, "kind": kind}; S.HS = E.factory(S, st)
    try:
        c, g, p, s = P.Standalone().new()
        if prereq is not None: c.prereq = prereq
        def act():
            if act_on: st.update(on=True)
            if mutate: mutate()
        undo = T.sync_wrap(c.st, lambda key: True, act)
        try: got = T.code(c.consume, ancestry=s.get)
        finally: undo()
        return got, c._writes, c.read()["status"], c.health_current(), (c, s)
    finally: S.HS = E.ORIG["S"]
HEALTH = {"direct": "BLOCK_PROVEN_DEPENDENCY", "indirect": "BLOCK_PROVEN_DEPENDENCY", "unreadable": "REFUSE_HEALTH_UNREADABLE"}
class HealthAtTheInsertion(unittest.TestCase):
    def test_1_direct_indirect_and_unreadable_health_changes_made_just_before_the_real_put_are_held_augmented_and_solo(self):
        for kind, use in HEALTH.items():
            got, eff, elig, _ = aug(kind); self.assertEqual((got, eff, elig), ("SIM_ML_CONSUME_HEALTH_" + use + "_AT_THE_EFFECT_HELD", (0, 0), False), kind)
            got, w, status, cur, _ = solo(kind); self.assertEqual((got, w, status), ("SIM_MLSA_HEALTH_" + use + "_AT_THE_EFFECT_HELD", 0, "ABSENT"), kind); self.assertTrue(cur.startswith("HELD:"), kind)
    def test_2_an_unrelated_subject_is_still_published_once(self):
        got, eff, elig, _ = aug("unrelated"); self.assertEqual((got, eff, elig), (None, (1, 1), True))
        got, w, status, cur, _ = solo("unrelated"); self.assertEqual((got, w, status, cur), (None, 1, "VERIFIED", "ELIGIBLE"))
    def test_3_the_audit_key_removed_at_the_commit_seam_stops_the_ML_effect_and_the_seal(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get)
        def rm(): d = f.stores()["audit"]._d; del d[next(x for x in list(d) if "/audit/" in x)]
        undo = T.sync_wrap(c.st, lambda key: key.endswith("/commit"), rm)
        try: got = T.code(k.run)
        finally: undo()
        self.assertEqual(got, "SIM_ML_CONSUME_FEED_PREREQUISITE_NOT_VERIFIED_HELD:INCONSISTENT"); self.assertEqual(c.effects(), (0, 0)); self.assertEqual(T.code(k.seal), "SIM_COMPOSITE_NOT_SEALABLE_HELD")
    def test_4_after_a_clean_commit_a_later_health_block_keeps_history_and_makes_current_use_false(self):
        st = {"on": False, "kind": "direct"}; M.HS = E.factory(M, st)
        try:
            f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); k.run(); k.seal(); self.assertEqual(c.effects(), (1, 1)); st["on"] = True
            self.assertEqual(c.effects(), (1, 1), "historical truth is not rewritten"); self.assertFalse(e.report()["current"]["eligible"])
        finally: M.HS = E.ORIG["M"]
    def test_5_a_retry_after_the_after_consume_cut_is_held_when_health_blocks_at_the_commit_seam_and_completes_once_when_it_does_not(self):
        st = {"on": False, "kind": "direct"}; M.HS = E.factory(M, st)
        try:
            f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get)
            def crash(): raise RuntimeError("cut")
            M.HOOKS["after_consume"] = crash
            try:
                try: k.run()
                except RuntimeError: pass
            finally: M.HOOKS.clear()
            undo = T.sync_wrap(c.st, lambda key: key.endswith("/commit"), lambda: st.update(on=True))
            try: got = T.code(k.run)
            finally: undo()
            self.assertEqual((got, c.effects()), ("SIM_ML_CONSUME_HEALTH_BLOCK_PROVEN_DEPENDENCY_AT_THE_EFFECT_HELD", (0, 0)))
            st["on"] = False; k.run(); self.assertEqual(c.effects(), (1, 1)); w = c._writes; k.run(); self.assertEqual(c._writes, w, "exactly once")
        finally: M.HS = E.ORIG["M"]
class VersionedInputs(unittest.TestCase):
    def boundary(self):
        b = PQ.Boundary(); ins = {n: PQ.Versioned(b, n, "ID-" + n, "SCOPE-ML", True) for n in ("AUTHORITY", "APPROVAL", "HEALTH", "PREREQUISITE")}; return b, ins
    def test_6_an_unchanged_set_of_versioned_inputs_publishes_once(self):
        b, ins = self.boundary(); got, eff, elig, _ = aug("unrelated", act_on=False, prereq=b); self.assertEqual((got, eff, elig), (None, (1, 1), True))
        b, ins = self.boundary(); got, w, status, cur, _ = solo("unrelated", act_on=False, prereq=b); self.assertEqual((got, w, status), (None, 1, "VERIFIED"))
    def test_7_withdrawal_then_identical_restore_ABA_identity_scope_and_plain_withdrawal_of_each_input_are_each_held_at_the_insertion(self):
        for name in ("AUTHORITY", "APPROVAL", "HEALTH", "PREREQUISITE"):
            for how in ("aba", "identity", "scope", "withdraw"):
                for runner in ("aug", "solo"):
                    b, ins = self.boundary(); x = ins[name]
                    mut = {"aba": lambda: (x.withdraw(), x.set(True)), "identity": lambda: x.set(True, identity="OTHER"), "scope": lambda: x.set(True, scope="OTHER"), "withdraw": lambda: x.withdraw()}[how]
                    out = aug("unrelated", False, b, mut) if runner == "aug" else solo("unrelated", False, b, mut)
                    code = out[0]; self.assertIsNotNone(code, (name, how, runner)); self.assertIn("AT_THE_INSERTION_HELD", code, (name, how, runner)); self.assertEqual(out[1], (0, 0) if runner == "aug" else 0, (name, how, runner))
    def test_8_a_mutation_from_another_thread_blocks_while_the_boundary_lock_is_held_and_completes_after(self):
        b, ins = self.boundary(); done = []
        with b.lock:
            t = threading.Thread(target=lambda: (ins["HEALTH"].withdraw(), done.append(1))); t.start(); t.join(0.2); self.assertTrue(t.is_alive() and not done, "blocked while the insertion holds the boundary")
        t.join(5); self.assertEqual(done, [1])
    def test_9_duplicate_names_are_refused(self):
        b = PQ.Boundary(); PQ.Versioned(b, "HEALTH", "i", "s"); self.assertRaises(ValueError, PQ.Versioned, b, "HEALTH", "i", "s")
class Participation(unittest.TestCase):
    def test_10_a_store_that_does_not_delegate_to_the_condition_layer_is_a_typed_hold_not_a_success(self):
        f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); st = c.st; direct = type(st).put_if_absent.__get__(st)
        st.put_if_absent = lambda key, raw: direct(key, raw)
        try: got = T.code(k.run)
        finally: del st.put_if_absent
        self.assertEqual(got, "SIM_ML_COMPOSITION_STORE_DID_NOT_APPLY_THE_INSERTION_CONDITION_HELD")
        c2, g, p, s2 = P.Standalone().new(); st2 = c2.st; d2 = type(st2).put_if_absent.__get__(st2); st2.put_if_absent = lambda key, raw: d2(key, raw)
        try: got2 = T.code(c2.consume, ancestry=s2.get)
        finally: del st2.put_if_absent
        self.assertEqual(got2, "SIM_MLSA_STORE_DID_NOT_APPLY_THE_INSERTION_CONDITION_HELD")
    def test_11_NAMED_LIMIT_the_non_participating_store_may_already_hold_the_bytes_when_the_hold_is_raised(self):
        c2, g, p, s2 = P.Standalone().new(); st2 = c2.st; d2 = type(st2).put_if_absent.__get__(st2); st2.put_if_absent = lambda key, raw: d2(key, raw)
        try: T.code(c2.consume, ancestry=s2.get)
        finally: del st2.put_if_absent
        self.assertTrue(any("effect/" in k for k in st2._d), "pinned so no one claims an in-process caller can prevent a foreign store writing")
    def test_12_a_store_without_a_callable_put_is_held_before_any_effect(self):
        self.assertFalse(PQ.install(object()))
class Controls(unittest.TestCase):
    def test_13_removal_control_without_the_insertion_condition_the_R101_defect_returns_for_every_case(self):
        with R102C.legacy_layers():
            for kind in HEALTH:
                got, eff, elig, _ = aug(kind); self.assertEqual((got, eff, elig), (None, (1, 1), False), kind)
                got, w, status, cur, _ = solo(kind); self.assertEqual((got, w, status), (None, 1, "VERIFIED"), kind)
    def test_14_removal_control_the_guard_alone_misses_a_versioned_input_that_moved_after_it(self):
        with R102C.legacy_layers():
            b = PQ.Boundary(); x = PQ.Versioned(b, "APPROVAL", "i", "s"); got = aug("unrelated", False, b, lambda: x.withdraw())[:2]; self.assertEqual(got, (None, (1, 1)))
if __name__ == "__main__": unittest.main()
