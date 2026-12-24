"""R91 item B (SIM; CODER_AUTHORED_EXECUTION). BASELINE on R90 (Manager probe, reproduced before repair): with accepted_upstream=lambda:state[0] and a readback that did one action then returned the independent record, BOTH effects (1,1) were written when the readback changed the pair, revoked the program, or revoked-then-restored it; likewise M.HOOKS['before_consume'] revoke; removing the issuance during readback raised NO_ISSUANCE AFTER both writes; a pre-existing revocation stopped consumption but wrote a desk record. REPAIR: an immutable decision snapshot (accepted key/construction, authority epoch+rights/program/ceiling state, Gateway finals/H1, causal event, eligibility, issuance) is taken BEFORE staging; the REAL consume runs on disposable registries; ONE adoption section (the SIM coordinator `hold()`; a same-thread authority mutation is refused inside it, other threads wait) calls every callback FIRST and rechecks the decision AFTER, then writes. LIMITS (named): the guarantee covers SIM-owned state mutated through the coordinator or re-read at adoption; a mutation of the issuer/Gateway stores by a thread that does not take the coordinator between the final recheck and the first put is not fenced (the SIM has no cross-store transaction); production authorities are separate and are NOT atomic with this record."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_assembly as A, sim_authority as AU
from .r91_world import world, feed, snap, changed, go, code, RB, PAIR, cold
def act_basis(f, c, st): st["v"] = ("MODEL-B", "GEN-B")
def act_revoke(f, c, st): f.w.auth.mutate_program(A.B79.RA, revoked=True)
def act_revoke_restore(f, c, st): f.w.auth.mutate_program(A.B79.RA, revoked=True); f.w.auth.mutate_program(A.B79.RA, revoked=False)
def act_drop_issuance(f, c, st):
    for k in [k for k in list(f.issuer_store._d) if not k.startswith(M.PFX)]: del f.issuer_store._d[k]
def act_raise(f, c, st): raise ZeroDivisionError("supplier down")
def _kcalls():
    f, c = world(False); n = {"n": 0}; rb = RB()
    def r(*a): n["n"] += 1; return rb(*a)
    seen = {}; saved = dict(M.HOOKS); M.HOOKS["before_adopt"] = lambda: seen.__setitem__("n", n["n"])      # R97 (2026-12-16, edited openly): the pre-commit effect-instant re-read (item 9) adds callback rounds AFTER the adoption round, so the staging count is the number of calls made BEFORE the adoption section, measured at the hook, not total-1
    try: go(c, readback=r)
    finally: M.HOOKS.clear(); M.HOOKS.update(saved)
    return seen["n"]      # staging calls = the calls made before the adoption-round call
KCALLS = _kcalls()
def run(act, via, learned=False):
    f, c = world(learned); st = {"v": PAIR}; b = snap(f); rb = RB()
    def action(): act(f, c, st)
    kw = {}
    if via == "readback": kw["readback"] = lambda *a: (action(), rb(*a))[1]
    else: M.HOOKS[via] = action; kw["readback"] = rb
    try: return f, c, b, ("OK", go(c, accepted_upstream=lambda: st["v"], **kw).blockers)
    except Refusal as e: return f, c, b, ("HELD", e.code)
    except Exception as e: return f, c, b, ("EXC", type(e).__name__)
    finally: M.HOOKS.clear()
class Gap(unittest.TestCase):
    def test_1_every_manager_decision_to_write_case_holds_with_zero_effects_and_zero_consume_writes(self):
        for name, act, want in (("basis changed", act_basis, "SIM_ML_CONSUME_ACCEPTED_BASIS_CHANGED_BEFORE_ADOPTION_HELD"), ("revoked", act_revoke, "SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD"), ("revoke-restore", act_revoke_restore, "SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD"),
                                ("issuance removed", act_drop_issuance, "SIM_ML_CONSUME_NO_ISSUANCE_HELD")):
            f, c, b, r = run(act, "readback"); self.assertEqual(r, ("HELD", want), name); self.assertEqual(c.effects(), (0, 0), name)
            self.assertEqual(changed(b, snap(f), ignore=("authority", "issuer")), {}, name); self.assertEqual([k for k in f.issuer_store._d if k.startswith(M.PFX)], [], name)      # the consumer wrote NOTHING durable (the action's own authority/issuer change is the harness's)
    def test_2_hook_before_consume_revoke_and_revoke_restore_are_held_and_a_pre_existing_revocation_writes_no_desk(self):
        for name, act, want in (("revoked", act_revoke, "SIM_EFFECT_PROGRAM_REVOKED_HELD"), ("revoke-restore", act_revoke_restore, "SIM_ML_CONSUME_DECISION_CHANGED_BEFORE_ADOPTION_HELD:authority")):
            f, c, b, r = run(act, "before_consume"); self.assertEqual(r, ("HELD", want), name); self.assertEqual((c.effects(), [k for k in f.issuer_store._d if k.startswith(M.PFX)]), ((0, 0), []), name)
        f, c = world(False); f.w.auth.mutate_program(A.B79.RA, revoked=True); b = snap(f); self.assertEqual(code(go, c), "SIM_EFFECT_PROGRAM_REVOKED_HELD"); self.assertEqual(changed(b, snap(f)), {})      # exact before/after: no desk record, nothing
    def test_3_stale_epoch_revoke_restore_before_the_call_is_held_by_the_epoch_not_the_current_state(self):
        f, c = world(False); act_revoke_restore(f, c, None); b = snap(f); self.assertEqual(code(go, c), "SIM_EFFECT_AUTHORITY_MOVED_SINCE_LAST_CHECK_HELD"); self.assertEqual(changed(b, snap(f)), {})
    def test_4_a_second_handle_on_another_thread_cannot_change_the_authority_inside_the_adoption_section(self):
        f, c = world(False); h2 = AU.DurableAuthority.load(f.authority_store, A.B79.art(), A.B79.cart()); done = threading.Event(); res = {}
        def other():
            try: h2.mutate_program(A.B79.RA, revoked=True); res["ok"] = True
            except Exception as e: res["err"] = repr(e)
            done.set()
        t = threading.Thread(target=other); started = {"n": 0}; rb = RB()
        calls = {"n": 0}; k = KCALLS
        def readback(*a):
            calls["n"] += 1
            if calls["n"] == k + 1: started["n"] = 1; t.start(); started["blocked"] = not done.wait(0.4)      # the ADOPTION-section round: the other handle must WAIT for the coordinator while this thread is inside the section
            return rb(*a)
        z = go(c, readback=readback); t.join(10); self.assertEqual((z.blockers, started.get("blocked"), res.get("ok")), ((), True, True)); self.assertEqual(c.effects(), (1, 1))      # the commit stands; the revocation lands AFTER it (history, not a retroactive veto)
        self.assertEqual(f.w.auth.effect_state()[1], ("SIM_EFFECT_PROGRAM_REVOKED_HELD",))
    def test_5_the_second_callback_round_is_checked_loss_raise_and_change_of_each_leg_hold_with_zero_writes(self):
        n = {"acc": 0, "rb": 0}
        def acc_none():
            n["acc"] += 1; return PAIR if n["acc"] == 1 else None
        def acc_raise():
            n["acc"] += 1
            if n["acc"] > 1: raise ZeroDivisionError("x")
            return PAIR
        def rb_raise():
            r = RB(); m = {"n": 0}
            def f(*a):
                m["n"] += 1
                if m["n"] > KCALLS: raise ZeroDivisionError("x")
                return r(*a)
            return f
        def rb_change():
            m = {"n": 0}
            def f(*a):
                m["n"] += 1; return RB(PAIR, CAUSAL_FOR_EVALUATED_FORECAST=(m["n"] <= KCALLS))(*a)
            return f
        for name, kw, want in (("accepted lost", dict(accepted_upstream=acc_none), "SIM_ML_CONSUME_ACCEPTED_BASIS_UNKNOWN_HELD"), ("accepted raises", dict(accepted_upstream=acc_raise), "SIM_ML_CONSUME_ACCEPTED_BASIS_RAISED_HELD"),
                               ("readback raises", dict(readback=rb_raise()), "SIM_ML_CONSUME_READBACK_RAISED_BEFORE_ADOPTION_HELD"), ("readback changes", dict(readback=rb_change()), "SIM_ML_CONSUME_READBACK_CHANGED_BEFORE_ADOPTION_HELD")):
            n["acc"] = 0; f, c = world(False); b = snap(f); self.assertEqual(code(go, c, **kw), want, name); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}), name)
    def test_6_a_foreign_issuer_record_swapped_in_during_the_callback_is_held(self):
        f, c = world(False); other = feed(False, steps=(("P1", 10.0, 1.0, 8, 20), ("P2", 20.0, 1.0, 10, 21))); foreign = {k: v for k, v in other.issuer_store._d.items() if not k.startswith(M.PFX)}; rb = RB()
        def readback(*a):
            for k in [k for k in list(f.issuer_store._d) if not k.startswith(M.PFX)]: del f.issuer_store._d[k]
            f.issuer_store._d.update(foreign); return rb(*a)
        b = snap(f); r = code(go, c, readback=readback); self.assertTrue(r is not None and ("ISSUANCE" in r or "DECISION_CHANGED" in r or "FORECAST" in r), r); self.assertEqual(c.effects(), (0, 0))
    def test_7_reentrant_authority_mutation_by_a_callback_is_refused_by_the_coordinator_and_nothing_is_written(self):
        f, c = world(False); st = {"v": PAIR}; calls = {"n": 0}
        def acc():
            calls["n"] += 1
            if calls["n"] == 2: act_revoke(f, c, None)      # the adoption-section round: same thread, inside hold()
            return PAIR
        b = snap(f); self.assertEqual(code(go, c, accepted_upstream=acc), "SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD"); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}))
if __name__ == "__main__": unittest.main()
