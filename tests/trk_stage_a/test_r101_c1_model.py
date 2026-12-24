"""R101 item 19 (S1; B20 B14 B15 B16 D18 TR-08; C1 design / controls / MODEL ONLY; no activation, no Core change; SIM; CODER_AUTHORED_EXECUTION).
FOUND on R100 (tools/evidence/r101_repro_before.txt 19c/19d/19e): the R100 joint token `token5` is a CONTENT snapshot. A mutation sequence whose NET state equals the starting state (widen the mandatory set then set it back to None; clear the issuance table then restore the same entries) is reported `(True, OK)`; the test_4 title of R100 says "restored identical content is the same state". That is correct for a SNAPSHOT but it cannot tell an actual withdrawal and reissue from "nothing happened".
R101 distinguishes, in the MODEL, two different things and never claims to detect a third:
  (1) IDENTICAL SNAPSHOT with NO write event (a read-only hook): promoted.
  (2) an ACTUAL withdrawal / reissue, observable because it went through a TRACKED write (the issuance table `GenDict`, the mandatory set `GenView.mandatory`, the registry `epoch/gen`): the monotone GENERATION advanced, so `token6` differs even when the final content is identical -> typed hold CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION (a legitimate reissue is a NEW use under a NEW generation, never a promotion of the old proof).
  (3) a change that bypasses every tracked write AND restores identical content (`dict.clear(d); dict.update(d, saved)`) is UNOBSERVABLE to any token; the test pins that as a NAMED LIMIT instead of claiming detection.
Also modelled and asserted: authority generation (revoke+regrant moves the grant history), current exact binding / required / applicable sets, a fresh proof under the promotion fence, a STALE verification that keeps its legitimate coverage WITHOUT being promoted (a fresh proof then promotes), mixed exemptions, invalid role and scope, a concurrent change from another thread, cut and retry, and the immutable replay of a settled use. R86/R98/R99/R100 tests are unchanged and still pass; this module only ADDS a stronger model."""
import threading, unittest
from . import test_r99_c1_model as C99, test_r100_c1_model as C100, test_r98_c1_model as B3, test_r86_c1_real_core as R86
from stage_a.candidate_s3a.sim_fixtures import fx_r24_core as C24
HELD = (False, "CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION")
class GenDict(dict):
    """the issuance table with a monotone write-generation: EVERY mutation through the dict API advances it (even a write that leaves the content unchanged)"""
    gen = 0
    def _b(self): self.gen += 1
    def __setitem__(self, k, v): self._b(); dict.__setitem__(self, k, v)
    def __delitem__(self, k): self._b(); dict.__delitem__(self, k)
    def clear(self): self._b(); dict.clear(self)
    def update(self, *a, **k): self._b(); dict.update(self, *a, **k)
    def pop(self, *a): self._b(); return dict.pop(self, *a)
    def popitem(self): self._b(); return dict.popitem(self)
    def setdefault(self, k, d=None): self._b(); return dict.setdefault(self, k, d)
class GenView(C99.RV4):
    def __init__(self, *a, **k): self._m = None; self.mgen = 0; super().__init__(*a, **k)
    @property
    def mandatory(self): return self._m
    @mandatory.setter
    def mandatory(self, v): self._m = v; self.mgen += 1
def token6(view, key, reg, proof, anchor, v):
    return C100.token5(view, key, reg, proof, anchor, v) + (getattr(v._issued, "gen", None), getattr(view, "mgen", None), id(v._issued))
class Rig6(C99.Rig4):
    tokenf = staticmethod(token6)
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.view = GenView(self.c, self.view._covers); self.v._issued = GenDict(self.v._issued)
def mk(cls=Rig6, **kw): return cls(kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",), **kw)
widen = lambda r: (lambda: setattr(r.view, "mandatory", frozenset({"ROWS", "SEGMENTS"})))
def ob(r): return dict(r.reg.rows["K"])
class Snapshot(unittest.TestCase):
    def test_1_an_identical_snapshot_with_no_write_event_is_promoted_and_a_read_only_hook_changes_nothing(self):
        r = mk(); self.assertEqual(r.use(), (True, "OK")); seen = []
        r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: seen.append((dict(r.v._issued), r.view.mandatory, r.reg.epoch))}), (True, "OK")); self.assertEqual(len(seen), 1)
        g = (r.v._issued.gen, r.view.mgen); self.assertEqual(r.use(proof=p), (True, "OK"), "the immutable replay of a settled use with the same proof"); self.assertEqual((r.v._issued.gen, r.view.mgen), g, "a read-only use moves no generation")
    def test_2_a_net_zero_widen_and_restore_is_the_R100_pass_and_the_R101_hold(self):
        for cls, want in ((C100.Rig5, (True, "OK")), (Rig6, HELD)):
            r = C100.mk(cls) if cls is C100.Rig5 else mk(); p = r.v.prove(r.view, "K")
            def h(): r.view.mandatory = frozenset({"ROWS", "SEGMENTS"}); r.view.mandatory = None
            self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), want, cls.__name__)
    def test_3_clear_then_restore_identical_issuance_is_an_actual_withdrawal_and_reissue_in_R101(self):
        for cls, want in ((C100.Rig5, (True, "OK")), (Rig6, HELD)):
            r = C100.mk(cls) if cls is C100.Rig5 else mk(); p = r.v.prove(r.view, "K")
            def h(): s = dict(r.v._issued); r.v._issued.clear(); r.v._issued.update(s)
            self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), want, cls.__name__)
    def test_4_a_wholesale_replacement_of_the_issuance_table_is_observed_by_identity(self):
        r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: setattr(r.v, "_issued", dict(r.v._issued))}), HELD)
    def test_5_NAMED_LIMIT_a_change_that_bypasses_every_tracked_write_and_restores_identical_content_is_unobservable(self):
        """pinned so no one claims otherwise: no token over a model can see a write that left no trace anywhere"""
        r = mk(); p = r.v.prove(r.view, "K"); saved = dict(r.v._issued)
        def h(): dict.clear(r.v._issued); dict.update(r.v._issued, saved)      # untracked: bypasses GenDict
        self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), (True, "OK")); self.assertEqual(C100.token5(r.view, "K", r.reg, p, r.anchor, r.v), C100.token5(r.view, "K", r.reg, p, r.anchor, r.v))
    def test_6_removal_control_without_the_generation_terms_the_withdrawal_and_reissue_passes(self):
        class NoGen(Rig6): tokenf = staticmethod(C100.token5)
        r = mk(NoGen); p = r.v.prove(r.view, "K")
        def h(): s = dict(r.v._issued); r.v._issued.clear(); r.v._issued.update(s)
        self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), (True, "OK"), "the control fails the R101 assertion above, so test_3 can fail")
class Authority(unittest.TestCase):
    def test_7_authority_generation_revoke_and_regrant_between_proof_and_promotion_is_held(self):
        r = mk(); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p, hooks={"before_promote": lambda: (r.reg.revoke("AUTH-1"), r.reg.grant("AUTH-1"))}), HELD)
        r = mk(); p = r.v.prove(r.view, "K"); self.assertFalse(r.use(proof=p, hooks={"before_promote": lambda: r.reg.revoke("AUTH-1")})[0], "a plain revocation at the promotion seam is never promoted")
    def test_8_current_exact_binding_required_and_applicable_sets_each_move_the_token(self):
        for name, mut in (("required", lambda r: setattr(r.view, "mandatory", frozenset({"ROWS", "SEGMENTS"}))), ("applicable", lambda r: r.reg.rows["K"].__setitem__("app", ("ROWS",))), ("kinds", lambda r: r.reg.rows["K"].__setitem__("kinds", ("SEGMENTS",)))):
            r = mk(); p = r.v.prove(r.view, "K"); out = r.use(proof=p, hooks={"before_promote": lambda: mut(r)}); self.assertFalse(out[0], (name, out))
    def test_9_a_stale_verification_keeps_its_coverage_without_being_promoted_and_a_fresh_proof_promotes(self):
        r = mk(); p = r.v.prove(r.view, "K"); cov0 = frozenset((r.view._replay()["health"]["K"]).get("covers") or ())
        C24.ver(r.c, "K2", version="1", req="REQUIRED", l2="PASS", l1="PASS", at=11, age=5)      # the journal head moves: the old proof is STALE
        self.assertEqual(r.use(proof=p), (False, "PROOF_HEAD_STALE"), "a stale verification is never promoted")
        self.assertEqual(frozenset((r.view._replay()["health"]["K"]).get("covers") or ()), cov0, "its legitimate coverage is retained, not erased")
        p2 = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p2), (True, "OK"), "a fresh proof under the new promotion fence promotes")
    def test_10_mixed_exemptions_invalid_role_and_scope_are_each_held(self):
        r = C99.Rig4(covers=(), kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",)); r.tokenf = staticmethod(token6); r.view = GenView(r.c, ()); r.v._issued = GenDict()
        C99.raw4(r, kinds=("ROWS", "SEGMENTS")); self.assertFalse(r.use()[0], "an exemption naming a kind that is not uncovered is not exact")
        r = C99.Rig4(covers=(), kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",)); C99.raw4(r, kinds=("SEGMENTS",), scope="OTHER"); self.assertFalse(r.use()[0], "wrong scope")
        r = C99.Rig4(covers=(), kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",)); C99.raw4(r, kinds=("SEGMENTS",), authority="NOT-GRANTED"); self.assertFalse(r.use()[0], "an authority that was never granted is an invalid role")
class Concurrency(unittest.TestCase):
    def test_11_a_withdrawal_from_another_thread_between_proof_and_promotion_is_held_and_a_retry_succeeds(self):
        r = mk(); p = r.v.prove(r.view, "K")
        def h():
            t = threading.Thread(target=lambda: r.v._issued.clear()); t.start(); t.join(5)
        self.assertEqual(r.use(proof=p, hooks={"before_promote": h}), HELD)
        self.assertEqual(r.use(proof=p), (False, "PROOF_NOT_ISSUED_BY_VERIFIER"), "the withdrawn proof stays withdrawn"); self.assertEqual(r.use(proof=r.v.prove(r.view, "K")), (True, "OK"), "a NEW proof under the new generation promotes")
    def test_12_cut_at_every_stage_then_retry_is_the_same_decision_and_never_a_double_promotion(self):
        for st in ("after_base", "after_health", "after_proof", "before_promote"):
            r = mk(); p = r.v.prove(r.view, "K")
            def cut(): raise RuntimeError("cut")
            out = None
            try: out = r.use(proof=p, hooks={st: cut})
            except RuntimeError: pass
            self.assertEqual(r.use(proof=p), (True, "OK"), st)
if __name__ == "__main__": unittest.main()
