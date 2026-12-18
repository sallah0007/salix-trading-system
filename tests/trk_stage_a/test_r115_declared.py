"""R115 item 2 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R114 (`eaea5211`): resuming a V6 feed in a FRESH Env whose registered parent request differs (horizon `h` changed, or `asof_interval` (0,65)->(0,64)) COMPLETED_VERIFIED for paired FW or solo ML at `published1` (the parents were simply issued under the new registry, the package and receipt unchanged), and at `legFW_done` it first ISSUED `parentML` and only then refused. The R114 CASES with a stored parent payload / manifest / delivered map replaced (check recomputed) changed the core before `DURABLE_ISSUE_RECORD_CORRUPT`. R115: the first run records the FULL declared request of EVERY leg (write-once, durable); resume compares the registry to it, and structurally validates every durable parent record, with ZERO writes, before any effect."""
import copy, unittest
from stage_a.gateway import response_issue as RI
from . import test_r112_recovery as R
from .r112_settlement_fixture import digest
from .test_r107_source import code
CASES = (('fw', 'published1'), ('ml', 'published1'), ('fw', 'legFW_done'), ('fw', None), ('ml', None))
CHANGES = (dict(interval=(0, 64)), dict(horizon='h2'), dict(interval=(1, 65)))
HELD = 'SIM_SETTLED_PARENT_REGISTERED_REQUEST_DIFFERS_FROM_THE_RECORDED_ONE_HELD'

def snap(g, env): return copy.deepcopy(g.images()), dict(env.store._d), copy.deepcopy(g.r.ledger.op_get(g.op))
def corrupt(env, parent, how):
    key = "issue/package/" + parent; got = env.store.get(key); rec = RI._dec(got[0], parent); rec.pop("check")
    if how == "payload": rec["package"] = {}
    elif how == "manifest": rec["manifest"] = {}
    elif how == "delivered": rec["delivered"] = []
    rec["check"] = digest(rec); old = env.store._d[key]; env.store._d[key] = (RI._enc(rec),) + tuple(old[1:]) if isinstance(old, tuple) else RI._enc(rec)

class Declared(unittest.TestCase):
    def test_1_a_changed_registered_request_holds_before_any_effect_at_every_case(self):
        for k, lab in CASES:
            for ch in CHANGES:
                with R.legacy_off():
                    A = R.Env(k)
                    with A.active(): f, sp, box = R.cut(k, A, lab)
                    B = R.Env(k, **ch); B.store._d.update(copy.deepcopy(A.store._d)); B.time_backend = A.time_backend; B.time_witness = A.time_witness
                    with B.active():
                        g = R.reopen(k, B, box, B.sp()); s0 = snap(g, B); self.assertEqual(code(R.resume, g, k), HELD, (k, lab, ch))
                        s1 = snap(g, B); self.assertEqual(s0[0], s1[0], (k, lab, ch, "no image change")); self.assertEqual(s0[1], s1[1], (k, lab, ch, "no store write: no parentFW / parentML issued, nothing else")); self.assertEqual(s0[2], s1[2], (k, lab, ch, "ledger unchanged"))
                        self.assertNotEqual(g.read()['status'], 'COMPLETE_VERIFIED')
    def test_2_the_converse_with_the_unchanged_registry_completes_and_a_completed_parent_is_issued_once(self):
        for k, lab in CASES:
            with R.legacy_off():
                A = R.Env(k)
                with A.active():
                    f, sp, box = R.cut(k, A, lab); before = {x: v for x, v in A.store._d.items() if x.startswith("issue/package/")}; g = R.reopen(k, A, box, A.sp())
                    self.assertIsNone(code(R.resume, g, k), (k, lab)); self.assertEqual(g.read()['status'], 'COMPLETE_VERIFIED', (k, lab))
                    for x, v in before.items(): self.assertEqual(A.store._d[x], v, (k, lab, x, "an already issued parent is never reissued or rewritten"))
                    self.assertIn("settle/declared-request", A.store._d, (k, lab))
    def test_3_the_declared_record_is_write_once_and_names_every_leg(self):
        import json
        with R.legacy_off():
            A = R.Env('fw')
            with A.active():
                f, sp, box = R.cut('fw', A, 'published1'); rec = json.loads(A.store.get("settle/declared-request")[0]); self.assertEqual(sorted(rec), ['FW', 'ML'], "both legs, although only FW has been issued")
                self.assertEqual((rec['FW']['horizon'], rec['FW']['asof_interval']), ('h', [0, 65]))
                key = "settle/declared-request"; b = A.store.get(key)[0]; self.assertFalse(A.store.put_if_absent(key, b"x")); self.assertEqual(A.store.get(key)[0], b)
    def test_4_a_corrupt_durable_parent_holds_before_the_core_changes_for_every_case(self):
        for k, lab in (('fw', 'legFW_done'), ('fw', None), ('ml', None)):
            for how in ("payload", "manifest", "delivered"):
                with R.legacy_off():
                    env = R.Env(k)
                    with env.active():
                        f, sp, box = R.cut(k, env, lab)
                        for p in [x[len("issue/package/"):] for x in env.store._d if x.startswith("issue/package/")]: corrupt(env, p, how)
                        g = R.reopen(k, env, box, env.sp()); s0 = snap(g, env); self.assertEqual(code(R.resume, g, k), 'DURABLE_ISSUE_RECORD_CORRUPT', (k, lab, how)); s1 = snap(g, env)
                        self.assertEqual(s0[0], s1[0], (k, lab, how, "core image unchanged")); self.assertEqual(s0[1], s1[1], (k, lab, how)); self.assertEqual(s0[2], s1[2], (k, lab, how))
    def test_5_a_missing_parent_record_is_still_held_and_never_recreated(self):
        for k, lab in (('fw', 'legFW_done'), ('fw', None), ('ml', None)):
            with R.legacy_off():
                env = R.Env(k)
                with env.active():
                    f, sp, box = R.cut(k, env, lab)
                    for x in [x for x in env.store._d if x.startswith("issue/package/")]: del env.store._d[x]
                    g = R.reopen(k, env, box, env.sp()); s0 = snap(g, env); c = code(R.resume, g, k); self.assertIsNotNone(c, (k, lab)); self.assertEqual(snap(g, env)[1], s0[1], (k, lab, "nothing recreated"))
