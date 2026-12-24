"""R113 item 1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the V6 raw-gate bypass, owned and registry-bound declaration, history kept apart from current validity. Controls: clean (normal settlement completes), failing (each bypass is held), restored (the clean run still completes after every failing run)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_strict_profile as SP, sim_feed as SF
from .r112_settlement_fixture import trial, legacy_off, Env, v6
from .r126_clock import AV_CLOCK
from .test_r109_failed import run, FID
from .test_r107_source import make, code
from .test_r107_facts import table
from .test_r107_profile import ed
from .test_r108_receipts import receipts, CONTRACTS
def raw(k, pr, gate=lambda *a: True, **kw):
    return SP.enter(make(k), steps=SF.STEPS, facts=table(), expected_delivery=ed(k), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=lambda: (), failed_closure={FID: ()}, response_gate=gate, principals=pr, **kw)
class RawGate(unittest.TestCase):
    def test_1_principals_with_empty_children_and_a_raw_true_gate_are_refused_on_both_paths(self):
        for k in ('fw', 'ml'):
            with legacy_off():
                env = Env(k)
                with env.active():
                    sp = env.sp(); empty = {s: {'principal': v['principal'], 'children': []} for s, v in sp.principals().items()}; full = sp.principals()
                    for label, pr in (('empty', empty), ('full', full)):
                        with self.assertRaises(Refusal, msg=(k, label)) as cm: raw(k, pr)
                        self.assertEqual(cm.exception.code, 'SIM_STRICT_PROFILE_V6_REQUIRES_THE_SETTLEMENT_PORT_HELD', (k, label))      # no free-standing Boolean alternative, even with the full children
    def test_2_the_port_cannot_be_combined_with_a_raw_gate_or_principals(self):
        with legacy_off():
            env = Env('ml')
            with env.active():
                sp = env.sp()
                for kw in ({'response_gate': lambda *a: True}, {'principals': sp.principals()}):
                    with self.assertRaises(Refusal) as cm: raw('ml', kw.get('principals'), gate=kw.get('response_gate'), settled_parent=sp)
                    self.assertEqual(cm.exception.code, 'SIM_STRICT_PROFILE_V6_SETTLEMENT_PORT_IS_THE_ONLY_SOURCE_HELD')
    def test_3_the_clean_run_still_completes_and_saves_both_parents(self):      # restored control
        for k, n in (('fw', 2), ('ml', 1)):
            with legacy_off(): f, sp, store, c = trial(k, strict=False)
            self.assertIsNone(c, k); self.assertEqual(f.read()['status'], 'COMPLETE_VERIFIED'); self.assertEqual(len(sp.issued), n)
    def test_4_the_settlement_port_removed_from_a_started_v6_feed_is_held(self):
        for k in ('fw', 'ml'):
            def stg(sp, store):
                def st(l):
                    if l == 'legML_done': stg.f.w.settlement = None
                return st
            with legacy_off():
                env = Env(k)
                with env.active():
                    sp = env.sp(); f = env.adopt(v6(k, sp)); stg.f = f; c = code(run, f, k, stages=stg(sp, env.store))
            self.assertEqual(c, 'SIM_FEED_SETTLEMENT_PORT_REMOVED_OR_NOT_THE_GATE_HELD', k); self.assertNotEqual(f.read()['status'], 'COMPLETE_VERIFIED', k)
class Owned(unittest.TestCase):
    def test_5_a_declaration_edited_after_the_start_holds_before_the_next_effect_on_both_paths(self):
        for k in ('fw', 'ml'):
            def stg(sp, store):
                def st(l):
                    if l == 'legML_done': sp.sides['ML']['context']['run'] = 'wrong-run'      # the Manager repro: used to complete, then verify_stored refused CONTEXT_MISMATCH:RUN
                return st
            with legacy_off(): f, sp, store, c = trial(k, stages=stg, strict=False)
            self.assertEqual(c, 'SIM_SETTLED_PARENT_DECLARATION_CHANGED_HELD', k); self.assertNotEqual(f.read()['status'], 'COMPLETE_VERIFIED', k)
    def test_6_a_declared_run_that_is_not_the_registry_manifests_holds_at_admission(self):
        from . import r112_settlement_fixture as X
        for k in ('fw', 'ml'):
            def mut(sp, store): pass
            with legacy_off():
                env = Env(k)
                with env.active():
                    sides = X.sides_for(k, None, env.a)
                    for sd in sides.values(): sd['context']['run'] = 'other-run'      # edited BEFORE the port owns it: only the independent registry can catch it
                    g_of = lambda: env.box['f'].w.o['B'][1].gateway
                    sp = X.SettledParent(gateway_of=g_of, issuer_for=lambda g: X.make_issuer(g, env.r, env.store), sides=sides, query_asof=60)
                    f = env.adopt(v6(k, sp)); c = code(run, f, k)
            self.assertEqual(c, 'SIM_SETTLED_PARENT_CONTEXT_DIFFERS_FROM_THE_MANIFEST_HELD', k); self.assertEqual(sp.issued, {}); self.assertNotEqual(f.read()['status'], 'COMPLETE_VERIFIED', k)
    def test_7_a_membership_that_is_not_the_registrys_holds_at_admission(self):
        for k in ('fw', 'ml'):
            with legacy_off():
                env = Env(k)
                with env.active():
                    sp = env.sp(); env.r._parent.pop('b' + ('FW' if k == 'fw' else 'ML'), None)      # the registry no longer binds sub b to the parent
                    f = env.adopt(v6(k, sp)); c = code(run, f, k)
            self.assertEqual(c, 'SIM_SETTLED_PARENT_MEMBERSHIP_DIFFERS_FROM_THE_REGISTRY_HELD', k); self.assertEqual(sp.issued, {})
    def test_8_history_is_kept_apart_from_current_validity_when_the_evidence_disappears(self):
        def stg(sp, store):
            def st(l):
                if l == 'legML_done': stg.before = sp.validity(); store._d.clear()
            return st
        with legacy_off(): f, sp, store, c = trial('ml', stages=stg, strict=False)
        self.assertEqual(stg.before, {'ML': {'settled_in_history': True, 'current': True, 'why_not_current': None}})      # R114: the key why_not_current was added (dated deliberate change)
        after = sp.validity()['ML']; self.assertEqual((after['settled_in_history'], after['current']), (True, False)); self.assertIsNotNone(after['why_not_current']); self.assertIn('ML', sp.issued, "history is not erased")
    def test_9_a_stored_final_without_an_issued_parent_is_held_with_no_new_issue(self):      # the crash between the principal-final write and the parent issue
        from stage_a.candidate_s3a import sim_assembly as SA
        for k in ('fw', 'ml'):
            with legacy_off():
                env = Env(k)
                with env.active():
                    sp = env.sp(); f = env.adopt(v6(k, sp)); run(f, k)
                    env.store._d.clear()      # the durable parent record is gone while the principal finals stay stored
                    sp2 = env.sp(); side = sorted(sp2.sides)[0]; ident = next(i for i in SA.window_identities() if i.consumer_id == side)
                    for sd in sp2.sides: sp2._pre[sd] = True
                    with self.assertRaises(Refusal) as cm: sp2.settle(sp2.sides[side]['subs'][2], ident, None)
            self.assertEqual(cm.exception.code, 'SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD', k); self.assertEqual(dict(env.store._d), {}, "nothing was re-issued")
if __name__ == '__main__': unittest.main()
