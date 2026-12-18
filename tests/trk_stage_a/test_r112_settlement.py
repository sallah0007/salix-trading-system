"""R112 checkpoint A tests (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the shared same-Gateway settlement fixture and the strict profile V6 (SettledParent port + declared operation principals). Runs outside conftest (`python -B -m unittest tests.trk_stage_a.test_r112_settlement`) and under pytest with `legacy_fixture_scope` None scoped and restored (`legacy_off`). NO setUpModule turns the legacy label on. The registry / policy-authority ports installed by the fixture are SUPPLIED SIM values, never real authority."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as C
from .r112_settlement_fixture import trial, legacy_off, KEYS, make_issuer, registry
class Settlement(unittest.TestCase):
    def test_1_paired_fw_a_b_c_settle_through_the_feeds_own_gateway_issue_recover_readback_then_receiver(self):
        with legacy_off(): f, sp, store, c = trial('fw', strict=False)
        self.assertIsNone(c); self.assertEqual(f.read()['status'], 'COMPLETE_VERIFIED'); self.assertEqual(set(sp.issued), {'FW', 'ML'}); self.assertEqual([x for x in sp.log if x[0] == 'SETTLED'], [('SETTLED', 'FW'), ('SETTLED', 'ML')])
    def test_2_solo_ml_the_same_with_the_matched_synthetic_h1_label(self):
        with legacy_off(): f, sp, store, c = trial('ml', strict=False)
        self.assertIsNone(c); self.assertEqual(f.read()['status'], 'COMPLETE_VERIFIED'); self.assertEqual(set(sp.issued), {'ML'})
    def test_3_the_legacy_label_is_off_and_the_gateway_is_governed(self):
        with legacy_off():
            f, sp, store = trial('fw'); g = f.w.o['B'][1].gateway
            self.assertIsNone(g.legacy_fixture_scope); self.assertEqual(g.issuance_class, 'GOVERNED')
            ids = sorted((i.consumer_id, i.window_fence_id) for i, _ in g.final_store.outcomes()); self.assertEqual(len(ids), 6, "a, b and the principal per side, all from genuine resolution")
    def test_4_the_pre_fix_v5_true_gate_baseline_never_issued_the_parent(self):
        for k in ('fw', 'ml'):      # CONTROL (labelled pre-fix): V5 with a static-True gate reaches the receivers with a,b unresolved and no parent issued
            with legacy_off(): f, sp, store, c = trial(k, settle=False, strict=False)
            self.assertEqual(sp.issued, {}); self.assertEqual(sp.log, [])
            g = f.w.o['B'][1].gateway; kinds = sorted(i.window_fence_id for i, _ in g.final_store.outcomes()); self.assertEqual(len(kinds), 2 if k == 'fw' else 1, kinds); self.assertFalse(any(x.startswith('Waa') or x.startswith('Wab') for x in kinds), "no a/b child was ever resolved")
            with self.assertRaises(Refusal) as cm: make_issuer(g, registry(), store).issue('parent' + ('FW' if k == 'fw' else 'ML'), {}, query_asof=60)
    def test_5_a_mutated_readback_context_is_refused_before_any_effect(self):      # R113 dated edit: the declaration is OWNED, so an edit before the feed starts is refused at construction use (it used to be found only at readback)
        def mut(sp, store): sp.sides['FW']['context']['run'] = 'wrong-run'
        with legacy_off():
            with self.assertRaises(Refusal) as cm: trial('fw', mutate=mut, strict=False)
        self.assertEqual(cm.exception.code, 'SIM_SETTLED_PARENT_DECLARATION_CHANGED_HELD')
    def test_6_the_durable_parent_removed_after_the_settlement_holds_the_next_effect(self):
        def stg(sp, store):
            def st(l):
                if l == 'legML_done': store._d.clear()      # the durable parent vanishes after BOTH settlements; the next consumer-dependent effect must hold
            return st
        for k in ('fw', 'ml'):
            with legacy_off(): f, sp, store, c = trial(k, stages=stg, strict=False)
            self.assertEqual(c, 'SIM_FEED_RESPONSE_NOT_ISSUED_OR_NOT_CURRENT_HELD', k); self.assertNotEqual(f.read()['status'], 'COMPLETE_VERIFIED', k)
    def test_6b_a_remembered_package_hash_that_differs_from_the_fresh_recover_holds(self):
        def stg(sp, store):
            def st(l):
                if l == 'legML_done': sp.issued['ML'] = 'f' * 64      # a caller-edited label is never the evidence: the gate compares it with a FRESH recover
            return st
        for k in ('fw', 'ml'):
            with legacy_off(): f, sp, store, c = trial(k, stages=stg, strict=False)
            self.assertEqual(c, 'SIM_FEED_RESPONSE_NOT_ISSUED_OR_NOT_CURRENT_HELD', k)
    def test_7_a_wrong_declared_principal_or_child_holds_by_the_exact_union_proof(self):
        for label, edit, want in (('principal', lambda p: p['ML'].__setitem__('principal', 'x'), 'SIM_FEED_FINALS_DIFFER_FROM_THE_DECLARED_OPERATION_HELD'), ('child', lambda p: p['ML'].__setitem__('children', p['ML']['children'][:1]), 'SIM_FEED_FINALS_DIFFER_FROM_THE_DECLARED_OPERATION_HELD')):
            def mut(sp, store, edit=edit):
                real = sp.principals
                def pr(): out = real(); edit(out); return out
                sp.principals = pr
            with legacy_off(): f, sp, store, c = trial('ml', mutate=mut, strict=False)
            self.assertEqual(c, want, label); self.assertNotEqual(f.read()['status'], 'COMPLETE_VERIFIED', label)
    def test_7b_the_exact_union_proof_names_a_missing_principal_directly(self):
        with legacy_off(): f, sp, store = trial('ml')
        allf = [i for i, _ in f.w.o['B'][1].gateway.final_store.outcomes()]
        f._pr = {'ML': ('x', f._pr['ML'][1])}; f._pr_digest = f.principals_digest(f._pr)
        with self.assertRaises(Refusal) as cm: f._select_principal('ML', allf)
        self.assertEqual(cm.exception.code, 'SIM_FEED_DECLARED_PRINCIPAL_MISSING_HELD')
    def test_7c_an_extra_or_a_missing_child_is_not_a_unique_principal_and_is_never_filtered(self):
        from stage_a.gateway import v038 as V
        with legacy_off(): f, sp, store = trial('ml')
        allf = [i for i, _ in f.w.o['B'][1].gateway.final_store.outcomes()]
        self.assertEqual(f._select_principal('ML', allf).consumer_id, 'ML')
        for label, bad in (('extra', allf + [V.FinalResolutionIdentity('ML', 'build', 'XAUUSD', 'Wother')]), ('omitted', [i for i in allf if i.window_fence_id != 'WaaML'])):
            with self.assertRaises(Refusal, msg=label) as cm: f._select_principal('ML', bad)
            self.assertEqual(cm.exception.code, 'SIM_FEED_FINALS_DIFFER_FROM_THE_DECLARED_OPERATION_HELD', label)
    def test_8_the_declared_principals_cannot_be_removed_or_rebound_and_need_the_gate(self):
        with legacy_off(): f, sp, store = trial('ml')
        with self.assertRaises(Refusal) as cm: f.bind_operation_principals({'ML': {'principal': 'p', 'children': []}})
        self.assertEqual(cm.exception.code, 'SIM_FEED_OPERATION_PRINCIPALS_REBOUND_HELD')
        f._pr = None
        with self.assertRaises(Refusal) as cm: f._integrity()
        self.assertEqual(cm.exception.code, 'SIM_FEED_OPERATION_PRINCIPALS_REMOVED_OR_CHANGED_HELD')
if __name__ == '__main__': unittest.main()
