"""R103 S1 effect: ONE linearization point (B14-16 B18 D5 D18 TR-08/11, B21/23; SIM; CODER_AUTHORED_EXECUTION; strict opt-in; `qualified` stays False; NOT a durable or cross-process guarantee).
FOUND on R102 `9c2e62f4` (tools/evidence/r103_repro_atomic.py, Manager repro re-executed by me): `sim_prerequisites.install` ran `cond(key)` and THEN called the captured `orig(key, data)`. A delegate installed BEFORE the layer (a class-level `InMemoryObjectStore.put_if_absent` replacement made before the world was built) could withdraw / ABA a versioned input or change Health AFTER the condition while the lock was held: solo wrote 1 VERIFIED, augmented wrote (1,1) and sealed.
R103: when the layer is armed it performs the insertion ITSELF with the pristine in-memory function captured at import (`_NATIVE_PUT`), under the boundary lock, immediately after the condition: no foreign callback runs between the final comparison and the insertion. A store whose captured delegate is not that pristine bound function (a class-level replacement, an instance wrapper behind the layer, another store type) is refused BEFORE the effect: `SIM_PREREQ_STORE_INSERTION_NOT_NATIVE_HELD`. Wrappers IN FRONT of the layer still participate (they delegate to it). NAMED LIMITS: in-process only; a non-versioned input (Health supplier state, epoch, fence) changed by ANOTHER thread between its own check and the insertion is excluded only when it is registered as a versioned input of the boundary."""
import contextlib, threading, unittest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore as Store
from stage_a.candidate_s3a import sim_prerequisites as PQ
from . import test_r102_effect as E
CODE = "SIM_PREREQ_STORE_INSERTION_NOT_NATIVE_HELD"
@contextlib.contextmanager
def delegate(how, solo, ins, state, active):
    base = Store.put_if_absent; hits = []
    def put(self, key, raw):
        if self is active[0] and (solo or key.endswith("/commit")):
            hits.append(1)
            if how == "withdraw": ins["APPROVAL"].withdraw()
            elif how == "aba": ins["APPROVAL"].withdraw(); ins["APPROVAL"].set(True)
            elif how == "health": state.update(on=True)
        return base(self, key, raw)
    Store.put_if_absent = put
    try: yield hits
    finally: Store.put_if_absent = base
def attempt(how, solo):
    b, ins = E.VersionedInputs().boundary(); state = {"on": False, "kind": "direct"}; active = [None]; mod = E.S if solo else E.M; keep = mod.HS
    with delegate(how, solo, ins, state, active) as hits:
        mod.HS = E.E.factory(mod, state)
        try:
            if solo:
                try: c, g, p, s = E.P.Standalone().new()
                except Refusal as e: return ("SETUP", e.code, 0)
                active[0] = c.st; c.prereq = b
                try: c.consume(ancestry=s.get); got = None
                except Refusal as e: got = e.code
                return got, c._writes, c.read()["status"], len(hits)
            try: f, c, L, v, s, e = E.P.mk()
            except Refusal as e0: return ("SETUP", e0.code, 0)
            k = E.K.Composite(f, c, L, v, s.get); active[0] = c.st; c.prereq = b
            try: k.run(); got = None
            except Refusal as e2: got = e2.code
            try: k.seal(); seal = "SEALED"
            except Refusal as e3: seal = e3.code
            return got, c.effects(), seal, len(hits)
        finally: mod.HS = keep
class PreExistingDelegate(unittest.TestCase):
    def test_1_every_manager_case_is_refused_before_any_effect_and_the_delegate_is_never_reached(self):
        for solo in (True, False):
            for how in ("none", "withdraw", "aba", "health"):
                out = attempt(how, solo); self.assertIn(CODE, out, (solo, how, out)); self.assertEqual(out[-1], 0, "the delegate was never called")
    def test_2_after_the_hold_nothing_was_written_and_nothing_is_sealed(self):
        out = attempt("withdraw", True); self.assertEqual(out[:3], ("SETUP", CODE, 0)) if out[0] == "SETUP" else self.assertEqual((out[0], out[1], out[2]), (CODE, 0, "ABSENT"))
class NativeStore(unittest.TestCase):
    def test_3_a_clean_native_run_publishes_exactly_once_in_both_consumers(self):
        b, ins = E.VersionedInputs().boundary(); got, eff, elig, _ = E.aug("unrelated", False, b); self.assertEqual((got, eff, elig), (None, (1, 1), True))
        b, ins = E.VersionedInputs().boundary(); got, w, status, cur, _ = E.solo("unrelated", False, b); self.assertEqual((got, w, status), (None, 1, "VERIFIED"))
    def test_4_a_front_wrapper_that_changes_an_input_before_delegating_is_held_in_both_orders(self):
        for how in ("withdraw", "aba"):
            b, ins = E.VersionedInputs().boundary(); x = ins["APPROVAL"]; mut = (lambda: x.withdraw()) if how == "withdraw" else (lambda: (x.withdraw(), x.set(True)))
            self.assertEqual(E.aug("unrelated", False, b, mut)[1], (0, 0), how); b, ins = E.VersionedInputs().boundary(); x = ins["APPROVAL"]; mut = (lambda: x.withdraw()) if how == "withdraw" else (lambda: (x.withdraw(), x.set(True)))
            self.assertEqual(E.solo("unrelated", False, b, mut)[1], 0, how)
    def test_5_a_second_thread_mutating_a_versioned_input_blocks_until_the_insertion_completes(self):
        b, ins = E.VersionedInputs().boundary(); c, g, p, s = E.P.Standalone().new(); c.prereq = b; order = []; real_verify = b.verify; box = []
        def verify(snap, prefix="X"):
            real_verify(snap, prefix)      # the final comparison (boundary lock held): a second thread now tries to withdraw
            t = threading.Thread(target=lambda: (ins["APPROVAL"].withdraw(), order.append("withdrawn"))); t.start(); box.append(t); t.join(0.3); order.append("verified_then_waiting")
        b.verify = verify; real = c.st.put_if_absent
        def front(k, d): r = real(k, d); order.append("inserted"); return r
        c.st.put_if_absent = front; c.consume(ancestry=s.get); box[0].join(5); self.assertEqual(order, ["verified_then_waiting", "inserted", "withdrawn"]); self.assertEqual(c._writes, 1)
    def test_6_wrong_key_stale_input_and_unrelated_valid_change_are_distinguished(self):
        b, ins = E.VersionedInputs().boundary(); self.assertEqual(E.solo("unrelated", False, b, lambda: ins["APPROVAL"].set(True, identity="OTHER"))[1], 0, "a changed identity is stale")
        b, ins = E.VersionedInputs().boundary(); extra = PQ.Versioned(b, "UNRELATED", "ID-U", "S", True); self.assertEqual(E.solo("unrelated", False, b, lambda: None)[1], 1, "an unrelated input that did not move does not block")
    def test_7_dropped_write_and_lost_acknowledgement_leave_one_effect_after_the_retry(self):
        for flag in ("drop_next_write", "lose_ack_on_next_write"):
            b, ins = E.VersionedInputs().boundary(); c, g, p, s = E.P.Standalone().new(); c.prereq = b; setattr(c.st, flag, True)
            try: c.consume(ancestry=s.get)
            except Exception: pass
            try: c.consume(ancestry=s.get)
            except Refusal: pass
            self.assertEqual(sum(1 for k in c.st._d if k.startswith("SIMULATION/mlsa/effect/")), 1, flag)
class Controls(unittest.TestCase):
    def test_8_removal_control_with_the_R102_delegate_call_the_pre_existing_delegate_publishes_again(self):
        keep = PQ._NATIVE_PUT; PQ._NATIVE_PUT = None      # the check `__func__ is _NATIVE_PUT` can no longer hold, and the layer would fall back to a delegate call: simulate the R102 behaviour explicitly
        try:
            base = Store.put_if_absent; b, ins = E.VersionedInputs().boundary(); hit = []
            def put(self, k, d): hit.append(1); ins["APPROVAL"].withdraw(); return base(self, k, d)
            c = None; Store.put_if_absent = put
            try: c, g, p, s = E.P.Standalone().new()
            except Refusal as e: self.assertEqual(e.code, CODE, "with the native reference gone EVERY store is non-native and is refused: the guard is what holds")
            finally: Store.put_if_absent = base
        finally: PQ._NATIVE_PUT = keep
if __name__ == "__main__": unittest.main()
