"""R103 S1 C1 design and controls ONLY (B20 B14-16 B18 D5 D18 TR-08/11, P6; SIM test model; CODER_AUTHORED_EXECUTION; `qualified` stays False; NO runtime C1 wiring).
FOUND on R102 `9c2e62f4` (tools/evidence/r103_repro_c1.py): the bound method `d.__init__(dict.fromkeys(saved))` then `d.__init__(saved)` (dict's own `__init__`, NOT one of the disclosed raw slot calls) empties and refills the issuance table with the same content: generation unchanged, `(True, 'OK')`.
R103 model: `GenDict8` also advances the generation in `__init__`, and exposes `snapshot()` = a read-only DETACHED copy (a mutation of the snapshot never reaches the table). Compared through promotion: identity, generation and contents. NAMED LIMIT (unchanged): `dict.__init__(d, x)`, `dict.__ior__`, `dict.update` called on the class (raw slots), `__class__` assignment and mutation of a held Proof object are not observable by a Python subclass; the real remedy is private ownership with explicit mutation operations, which is not wired here."""
import threading, types, unittest
from . import test_r101_c1_model as C101, test_r102_c1_model as C102
HELD = C101.HELD
class GenDict8(C102.GenDict7):
    def __init__(self, *a, **k): self._b(); dict.__init__(self, *a, **k)
    def snapshot(self): return types.MappingProxyType(dict(self))
class Rig8(C102.Rig7):
    def __init__(self, *a, **k): super().__init__(*a, **k); self.v._issued = GenDict8(self.v._issued)
def mk(cls=Rig8, **kw): return C102.mk(cls, **kw)
def reinit(r):
    def h():
        d = r.v._issued; saved = dict(d); d.__init__(dict.fromkeys(saved)); d.__init__(saved)
    return h
class Reinit(unittest.TestCase):
    def test_1_R102_model_passes_the_bound_init_reinitialisation_and_R103_holds_it(self):
        r = C102.mk(); p = r.v.prove(r.view, "K"); g = r.v._issued.gen; self.assertEqual(r.use(proof=p, hooks={"before_promote": reinit(r)}), (True, "OK"), "the R102 baseline (recorded counterexample)"); self.assertEqual(r.v._issued.gen, g)
        r = mk(); p = r.v.prove(r.view, "K"); g = r.v._issued.gen; self.assertEqual(r.use(proof=p, hooks={"before_promote": reinit(r)}), HELD); self.assertGreater(r.v._issued.gen, g)
    def test_2_aliases_a_single_reinit_a_partial_init_and_a_concurrent_reinit_are_held(self):
        for how in ("alias", "single_same", "interrupted", "thread"):
            r = mk(); p = r.v.prove(r.view, "K")
            def h(how=how):
                d = r.v._issued; saved = dict(d)
                if how == "alias": a = d; a.__init__(saved)
                elif how == "single_same": d.__init__(saved)
                elif how == "interrupted":
                    def gen(): yield ("zzz", 1); raise RuntimeError("cut")
                    try: d.__init__(gen())
                    except RuntimeError: pass
                    d.pop("zzz", None); d.update(saved)
                else:
                    t = threading.Thread(target=reinit(r)); t.start(); t.join(5)
            self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), HELD, how); self.assertEqual(r.use(proof=r.v.prove(r.view, "K")), (True, "OK"), how + ": a fresh proof promotes")
    def test_3_the_snapshot_is_detached_and_read_only_and_reading_it_changes_nothing(self):
        r = mk(); p = r.v.prove(r.view, "K"); s = r.v._issued.snapshot(); g = r.v._issued.gen
        with self.assertRaises(TypeError): s[1] = 2
        self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: (r.v._issued.snapshot(), dict(r.v._issued.snapshot()))}), (True, "OK")); self.assertEqual(r.v._issued.gen, g)
    def test_4_legitimate_cases_are_preserved_clean_fresh_proof_replay_and_the_R101_R102_holds(self):
        r = mk(); self.assertEqual(r.use(), (True, "OK")); r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p), (True, "OK")); self.assertEqual(r.use(proof=p), (True, "OK"), "immutable replay")
        r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": C102.ior_hook(r)}), HELD); r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: (r.reg.revoke("AUTH-1"), r.reg.grant("AUTH-1"))}), HELD)
    def test_5_NAMED_LIMIT_the_raw_class_slots_still_bypass_and_are_pinned_so_nobody_claims_detection(self):
        r = mk(); p = r.v.prove(r.view, "K"); saved = dict(r.v._issued)
        def h(): dict.__init__(r.v._issued, dict.fromkeys(saved)); dict.__init__(r.v._issued, saved)
        self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), (True, "OK"))
    def test_6_removal_control_without_the_init_term_the_reinit_passes_again(self):
        class NoInit(Rig8):
            def __init__(self, *a, **k): super().__init__(*a, **k); self.v._issued = C102.GenDict7(self.v._issued)
        r = mk(NoInit); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": reinit(r)}), (True, "OK"), "this is the R102 defect; test_1 fails without the term")
if __name__ == "__main__": unittest.main()
