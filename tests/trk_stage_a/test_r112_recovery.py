"""R112 checkpoint A (item 12 / C durable reopen, SIM; CODER_AUTHORED_EXECUTION; `qualified` False): a cold reopen of a strict profile V6 feed over the SAME durable parent store, with a NEW feed and a NEW SettledParent in a fresh object graph. The settled side is re-verified from the durable record (fresh issuer, governed-exact, read back against the stored principal final) before any later effect; a removed / altered parent, an altered declared operation or a profile downgrade holds. LABEL: in-process replacement of the feed objects; a real second OS process is NOT exercised here (open)."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_strict_profile as SP, sim_recording as REC
from .r112_settlement_fixture import Env, legacy_off
from .r126_clock import AV_CLOCK
from .test_r107_source import run, code, Stop, anc
from .test_r107_facts import table
from .test_r107_profile import ed
from .test_r108_receipts import receipts, CONTRACTS
from .test_r109_failed import FID
from .r112_settlement_fixture import v6
LABEL = {'fw': 'legFW_done', 'ml': 'legML_done'}
def cut(k, env, label=None):
    sp = env.sp(); f = env.adopt(v6(k, sp)); box = {}
    def st(l):
        if l == (label or LABEL[k]): box['img'] = copy.deepcopy(f.images()); box['w'] = REC.HistoricalWitness.capture('W-' + l, f.rec._astore, include_current=True); raise Stop()
    try: run(f, k, stages=st)
    except Stop: pass
    return f, sp, box
def reopen(k, env, box, sp2, **kw):
    cls = F.Feed if k == 'fw' else MF.MlFeed; src = REC.WitnessSource().pin(box['w'])
    g = SP.reopen(cls, copy.deepcopy(box['img']), historical=box['w'], witness_source=src, steps=F.STEPS, facts=table(), expected_delivery=ed(k), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=lambda: (), failed_closure={FID: ()}, settled_parent=sp2, **kw)
    return env.adopt(g)
def resume(g, k): return g.resume(g.w.auth.evidence()) if k == 'fw' else g.resume(g.w.auth.evidence(), ancestry=anc())
class Recovery(unittest.TestCase):
    def test_1_a_cold_reopen_over_the_same_durable_parent_completes_with_the_recovered_side_reverified(self):
        for k in ('fw', 'ml'):
            with legacy_off():
                env = Env(k)
                with env.active():
                    f, sp, box = cut(k, env); self.assertIn('SETTLED' if k == 'ml' else 'SETTLED', [x[0] for x in sp.log])
                    before = copy.deepcopy(env.store._d); sp2 = env.sp(); g = reopen(k, env, box, sp2); self.assertIsNone(code(resume, g, k), k); side0 = 'FW' if k == 'fw' else 'ML'; self.assertEqual({a: b for a, b in env.store._d.items() if 'parent' + side0 in a}, {a: b for a, b in before.items() if 'parent' + side0 in a}, 'the recovery re-read the settled side durable parent and re-issued NOTHING for it')
                    self.assertEqual(g.read()['status'], 'COMPLETE_VERIFIED', k); side = 'FW' if k == 'fw' else 'ML'; self.assertTrue(('RECOVERED', side) in sp2.log or ('SETTLED', side) in sp2.log, "the earlier-settled side is re-verified from the durable record, never assumed"); self.assertEqual(sp2.issued[side], sp.issued[side], 'identical package hash across the replacement')
    def test_2_the_durable_parent_removed_before_the_reopen_holds_the_resume(self):
        for k in ('fw', 'ml'):
            with legacy_off():
                env = Env(k)
                with env.active():
                    f, sp, box = cut(k, env); env.store._d.clear(); g = reopen(k, env, box, env.sp())
                    self.assertIn(code(resume, g, k), ('SIM_FEED_RESPONSE_NOT_ISSUED_OR_NOT_CURRENT_HELD', 'SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD'), k); self.assertNotEqual(g.read()['status'], 'COMPLETE_VERIFIED', k)
    def test_3_a_reopen_without_the_settlement_port_or_with_other_principals_is_held(self):
        for k in ('fw', 'ml'):
            with legacy_off():
                env = Env(k)
                with env.active():
                    f, sp, box = cut(k, env); cls = F.Feed if k == 'fw' else MF.MlFeed
                    src = REC.WitnessSource().pin(box['w'])
                    with self.assertRaises(Refusal) as cm: SP.reopen(cls, copy.deepcopy(box['img']), historical=box['w'], witness_source=src, steps=F.STEPS, facts=table(), expected_delivery=ed(k), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=lambda: (), failed_closure={FID: ()}, response_gate=lambda *a: True)
                    self.assertEqual(cm.exception.code, 'SIM_STRICT_PROFILE_NOT_IN_THE_DURABLE_PLAN_HELD', k)      # a V5 reopen of a V6 plan is a downgrade
                    sp2 = env.sp(); real = sp2.principals
                    def other(real=real):
                        out = real(); side = 'ML'; out[side] = dict(out[side], children=out[side]['children'][:1]); return out
                    sp2.principals = other
                    src = REC.WitnessSource().pin(box['w'])
                    with self.assertRaises(Refusal) as cm: reopen(k, env, box, sp2)
                    self.assertEqual(cm.exception.code, 'SIM_STRICT_PROFILE_V6_PRINCIPALS_DIFFER_FROM_THE_PLAN_HELD', k)
if __name__ == '__main__': unittest.main()
