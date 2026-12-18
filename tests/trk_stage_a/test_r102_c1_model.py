"""R102 item S1/C1 (B20 B14 B15 B16 D18 TR-08; C1 design / controls / MODEL ONLY; no activation, no Core change; SIM; CODER_AUTHORED_EXECUTION).
FOUND on R101 `a3a1d274` (tools/evidence/r102_repro_c1.py): the R101 `GenDict` tracked `__setitem__ / __delitem__ / clear / update / pop / popitem / setdefault` but NOT `|=` (`dict.__ior__` is a C slot that does not call `update`), so the normal in-place union `x |= {k: None ...}; x |= saved` changed and restored the issuance with the generation unmoved: `use` returned `(True, 'OK')`, generation 1 -> 1.
R102 `GenDict7` tracks the COMPLETE mutating dict API (adds `__ior__`; `copy()` returns a plain snapshot; `fromkeys` is not a mutation). The generation advances BEFORE the write, so an interrupted or partial update is also observed. NAMED LIMITS (pinned, not claimed): `dict.__ior__(d, x)`, `dict.update(d, x)` and any other call that bypasses the tracked class are unobservable when the final content is identical.
Controls: the R101 model still passes the in-place union (kept as the baseline, not rewritten); the R102 model holds it; removing `__ior__` from the R102 class re-opens the bypass (so the assertion can fail)."""
import threading, unittest
from . import test_r101_c1_model as C101, test_r99_c1_model as C99, test_r100_c1_model as C100
HELD = C101.HELD
class GenDict7(C101.GenDict):
    """the complete tracked mutating mapping API"""
    def __ior__(self, other): self._b(); dict.update(self, other); return self
class Rig7(C101.Rig6):
    tokenf = staticmethod(C101.token6)
    def __init__(self, *a, **k): super().__init__(*a, **k); self.v._issued = GenDict7(self.v._issued)
def mk(cls=Rig7, **kw): return cls(kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",), **kw)
def ior_hook(r):
    def h():
        x = r.v._issued; saved = dict(x)
        x |= {key: None for key in saved}; x |= saved
    return h
class InPlaceUnion(unittest.TestCase):
    def test_1_the_R101_model_passes_the_in_place_union_and_the_R102_model_holds_it(self):
        r = C101.mk(); p = r.v.prove(r.view, "K"); g = r.v._issued.gen
        self.assertEqual(r.use(proof=p, hooks={"before_promote": ior_hook(r)}), (True, "OK"), "the R101 baseline (the recorded counterexample)"); self.assertEqual(r.v._issued.gen, g, "generation 1 -> 1 in R101")
        r = mk(); p = r.v.prove(r.view, "K"); g = r.v._issued.gen
        self.assertEqual(r.use(proof=p, hooks={"before_promote": ior_hook(r)}), HELD); self.assertGreater(r.v._issued.gen, g, "the generation advanced for the observed withdrawal and reissue even though the final bytes are identical")
    def test_2_every_supported_mutation_with_identical_final_content_advances_the_generation_and_is_held(self):
        ops = {
            "setitem_same": lambda d, s: d.__setitem__(next(iter(s)), s[next(iter(s))]),
            "delete_reinsert": lambda d, s: (d.__delitem__(next(iter(s))), d.__setitem__(next(iter(s)), s[next(iter(s))])),
            "clear_update": lambda d, s: (d.clear(), d.update(s)),
            "pop_reinsert": lambda d, s: (d.pop(next(iter(s))), d.update(s)),
            "popitem_reinsert": lambda d, s: (d.popitem(), d.update(s)),
            "setdefault_existing": lambda d, s: d.setdefault(next(iter(s)), None),
            "ior_identical": lambda d, s: d.__ior__(s),
            "ior_alias": lambda d, s: [d := d, d.__ior__({})],
            "update_kw": lambda d, s: d.update(),
        }
        for name, op in ops.items():
            r = mk(); p = r.v.prove(r.view, "K"); g = r.v._issued.gen
            def h(): op(r.v._issued, dict(r.v._issued))
            out = r.use(proof=p, hooks={"before_promote": h})
            self.assertGreater(r.v._issued.gen, g, name); self.assertEqual(out, HELD, name)
    def test_3_an_interrupted_partial_update_is_observed(self):
        r = mk(); p = r.v.prove(r.view, "K")
        def gen():
            yield ("zzz", 1); raise RuntimeError("cut")
        def h():
            try: r.v._issued.update(gen())
            except RuntimeError: pass
            r.v._issued.pop("zzz", None)
        self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), HELD)
    def test_4_a_concurrent_in_place_union_from_another_thread_is_held_and_a_new_proof_promotes(self):
        r = mk(); p = r.v.prove(r.view, "K")
        def h():
            t = threading.Thread(target=ior_hook(r)); t.start(); t.join(5)
        self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), HELD); self.assertEqual(r.use(proof=r.v.prove(r.view, "K")), (True, "OK"))
    def test_5_unchanged_read_only_snapshot_fresh_proof_and_immutable_settled_replay_still_work(self):
        r = mk(); p = r.v.prove(r.view, "K"); seen = []
        self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: seen.append((dict(r.v._issued), r.v._issued.copy(), r.v._issued | {}))}), (True, "OK")); g = r.v._issued.gen
        self.assertEqual(r.use(proof=p), (True, "OK"), "the immutable replay of the settled use"); self.assertEqual(r.v._issued.gen, g)
        r2 = mk(); self.assertEqual(r2.use(), (True, "OK"), "a fresh fenced proof")
    def test_6_the_legitimate_cases_of_R101_are_preserved(self):
        r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: (r.reg.revoke("AUTH-1"), r.reg.grant("AUTH-1"))}), HELD)
        r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: setattr(r.view, "mandatory", frozenset({"ROWS", "SEGMENTS"}))}), HELD)
    def test_7_NAMED_LIMIT_the_raw_dict_slots_bypass_the_tracked_class(self):
        r = mk(); p = r.v.prove(r.view, "K"); saved = dict(r.v._issued)
        def h(): dict.__ior__(r.v._issued, {k: None for k in saved}); dict.__ior__(r.v._issued, saved)
        self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), (True, "OK"), "unobservable: pinned so nobody claims detection")
    def test_8_removal_control_the_R101_class_without_ior_reopens_the_bypass(self):
        class Rig7NoIor(Rig7):
            def __init__(self, *a, **k): super().__init__(*a, **k); self.v._issued = C101.GenDict(self.v._issued)
        r = mk(Rig7NoIor); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": ior_hook(r)}), (True, "OK"), "without the `__ior__` term the R102 assertion in test_1 fails")
if __name__ == "__main__": unittest.main()
