"""R116 item 10 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the attempt-time source is EXPLICIT, bound and independently witnessed. Lost / emptied / reset / retyped / re-bound state is a NAMED hold before any effect (never a silent re-creation); the shipped default is NO source on a strict V6 recovery; burned attempts are never reused; the reopened chain's accepted high-water is an independent floor. The production acceptance-time source stays UNAPPOINTED."""
import copy, json, os, subprocess, sys, tempfile, unittest
from unittest.mock import patch
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.candidate_s3a import sim_attempt_time as ATM, sim_assembly as SA
from tests.trk_stage_a import test_r112_recovery as R, test_r53_row_acceptance as W
from tests.trk_stage_a.test_r107_source import code

from stage_a.coordination import attempt_time as _R122_AT
_R122_SCOPE = []
def setUpModule():      # R122: this PRESERVED test exercises the split (non-atomic) durable time source, so it runs inside the EXPLICIT legacy scope; the strict acceptor otherwise holds such a source
    _R122_SCOPE.append(_R122_AT.legacy_split_proof_scope()); _R122_SCOPE[-1].__enter__()
def tearDownModule(): _R122_SCOPE.pop().__exit__(None, None, None)


def cr(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
    except Exception as e: return "CRASH:" + type(e).__name__
def child(*a):
    p = subprocess.run([sys.executable, "-B", "-m", "tests.trk_stage_a.r115_restart_child", *a], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.getcwd()), timeout=300)
    if p.returncode != 0: raise AssertionError(p.stderr[-800:])
    return json.loads(p.stdout.strip().splitlines()[-1])
def mk(b, w, **kw): return ATM.DurableAttemptTime(b, start=kw.pop("start", 20), fence=kw.pop("fence", 60), witness=w, **kw)
SHIPPED = SA.ATTEMPT_TIME

from stage_a.candidate_s3a import sim_attempt_time as ATM_R122      # R122: these PRESERVED tests assert the split source's mint evidence (env.mints); they select it explicitly (the default Env world now uses the atomic source)
class Source(unittest.TestCase):
    def test_1_creation_needs_both_stores_empty_recovery_needs_both_present(self):
        b, w = ATM.MemBackend(), InMemoryObjectStore(); self.assertEqual(cr(mk, b, w, recover=True), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "recovery of something that never existed is not a creation")
        t = mk(b, w); self.assertEqual([t.mint(), t.mint()], [21, 22]); self.assertEqual(mk(b, w).last(), 22, "create over an intact pair is idempotent and never rewinds"); self.assertEqual(mk(b, w, recover=True).mint(), 23)
        self.assertEqual(cr(mk, ATM.MemBackend(), w), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "the state is gone but the witness remembers: a LOSS, never a creation")
        self.assertEqual(cr(mk, b, InMemoryObjectStore()), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "the witness is gone but the state remains")
        self.assertEqual(cr(mk, b, InMemoryObjectStore(), recover=True), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
    def test_1b_creation_after_a_lost_state_is_held_even_before_any_mint_and_a_replaced_witness_binding_is_held(self):
        b, w = ATM.MemBackend(), InMemoryObjectStore(); mk(b, w); del b._d[ATM.DurableAttemptTime.KEY]      # created, NOTHING minted yet, then the state is lost
        self.assertEqual(cr(mk, b, w), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "no minted witness exists to mask it: the creation marker alone proves a loss"); self.assertIsNone(b._d.get(ATM.DurableAttemptTime.KEY), "a held creation writes nothing")
        b, w = ATM.MemBackend(), InMemoryObjectStore(); t = mk(b, w); t.mint(); w2 = InMemoryObjectStore(); w2.put_if_absent(ATM.DurableAttemptTime.CREATED, json.dumps({"name": "SIM_ATTEMPT_TIME_V2", "domain": "SIM_FENCE_TIME_DOMAIN", "start": 20, "fence": 61}, sort_keys=True).encode())
        for k in w._d:
            if "/minted/" in k: w2.put_if_absent(k, b"1")
        self.assertEqual(cr(mk, b, w2, recover=True), "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD", "the state is intact; only the witness marker names another binding")
    def test_2_a_damaged_state_is_a_named_hold_in_every_form(self):
        for name, dmg, want in (("deleted", None, "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"), ("emptied", {}, "ATTEMPT_TIME_SOURCE_MALFORMED_HELD"), ("old-format key", "OLD", "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"),
                                ("reset to start", "RESET", "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"), ("true", "TRUE", "ATTEMPT_TIME_SOURCE_MALFORMED_HELD"), ("string", "STR", "ATTEMPT_TIME_SOURCE_MALFORMED_HELD"),
                                ("changed domain", "DOM", "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD"), ("changed fence", "FENCE", "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD"), ("changed version", "VER", "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD"), ("negative", "NEG", "ATTEMPT_TIME_SOURCE_MALFORMED_HELD"), ("extra key", "EXTRA", "ATTEMPT_TIME_SOURCE_MALFORMED_HELD")):
            b, w = ATM.MemBackend(), InMemoryObjectStore(); t = mk(b, w); [t.mint() for _ in range(3)]; st = copy.deepcopy(b._d[ATM.DurableAttemptTime.KEY]); K = ATM.DurableAttemptTime.KEY
            if dmg is None: del b._d[K]
            elif dmg == {}: b._d[K] = {}
            elif dmg == "OLD": del b._d[K]; b._d["sim/attempt_time/last"] = 20
            elif dmg == "RESET": b._d[K] = dict(st, last=20)
            elif dmg == "TRUE": b._d[K] = dict(st, last=True)
            elif dmg == "STR": b._d[K] = dict(st, last="21")
            elif dmg == "DOM": b._d[K] = dict(st, domain="OTHER")
            elif dmg == "FENCE": b._d[K] = dict(st, fence=99)
            elif dmg == "VER": b._d[K] = dict(st, name="SIM_ATTEMPT_TIME_V1")
            elif dmg == "NEG": b._d[K] = dict(st, last=-1)
            elif dmg == "EXTRA": b._d[K] = dict(st, x=1)
            for rec in (True, False): self.assertEqual(cr(mk, b, w, recover=rec), want, (name, rec))
            self.assertEqual(w.list_prefix(ATM.DurableAttemptTime.MINTED).__len__(), 3, "a hold never mints or writes")
    def test_3_burned_uncommitted_attempts_are_never_reused_and_a_reset_behind_them_is_held(self):
        b, w = ATM.MemBackend(), InMemoryObjectStore(); t = mk(b, w); self.assertEqual([t.mint() for _ in range(3)], [21, 22, 23]); K = ATM.DurableAttemptTime.KEY      # three attempts minted and NEVER committed
        self.assertEqual(mk(b, w, recover=True).mint(), 24, "the next attempt is after every burned one")
        b2, w2 = ATM.MemBackend(), InMemoryObjectStore(); t3 = mk(b2, w2); t3.mint(); b2._d[K] = dict(b2._d[K], last=20); self.assertEqual(cr(t3.mint), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "a LIVE source whose state is rewound is held at the next mint")
        self.assertEqual(w2.list_prefix(ATM.DurableAttemptTime.MINTED).__len__(), 1)
    def test_4_an_independent_chain_floor_holds_a_source_that_is_behind_the_chain(self):
        b, w = ATM.MemBackend(), InMemoryObjectStore(); t = mk(b, w); [t.mint() for _ in range(2)]
        self.assertEqual(cr(mk, b, w, recover=True, floor=lambda: 23), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"); self.assertIsNone(cr(mk, b, w, recover=True, floor=lambda: 22)); self.assertEqual(cr(t.assert_floor, 99), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"); self.assertEqual(cr(t.assert_floor, "x"), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
    def test_5_the_file_backend_keeps_every_key_and_an_unreadable_file_is_held_not_treated_as_empty(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "t.json"); fb = ATM.FileBackend(p); fb.update("a", lambda c: 1); fb.update("b", lambda c: 2); self.assertEqual((fb.read("a"), fb.read("b")), (1, 2))
        open(p, "w").write("{not json"); self.assertEqual(cr(fb.read, "a"), "ATTEMPT_TIME_SOURCE_MALFORMED_HELD"); open(p, "w").write("[1]"); self.assertEqual(cr(fb.read, "a"), "ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        w = ATM.FileWitness(os.path.join(d, "w")); self.assertTrue(w.put_if_absent("k/1", b"x")); self.assertFalse(w.put_if_absent("k/1", b"y")); self.assertEqual(w.get("k/1"), (b"x", 1)); self.assertEqual(w.list_prefix("k/"), ["k/1"])

class Acceptor(unittest.TestCase):
    def test_6_a_time_not_after_the_journal_high_water_is_refused_before_any_append(self):
        import json as J
        from stage_a.tracker import row_acceptance as RA
        class P:
            SIM_DURABLE = True      # the journal high-water rule applies to a DURABLE source; the legacy in-process counter restarts by construction (named gap)
            def __init__(self, vs): self.vs = list(vs); self.minted = []; self.legacy_scope = _R122_AT.legacy_split_scope_now()      # R123: the strict acceptor reads only the scope the source captured at construction
            def mint(self): v = self.vs.pop(0); self.minted.append(v); return v
            def verify(self): return None      # R118 (dated deliberate edit): a durable source is re-proven before every acceptance, so a fake durable source must provide `verify`
        s, js, rows, out, _a = W.rig(); h = [o[1].row_hash for o in out]; p = P([500, 400, 500, 501]); a = RA.RowAcceptor(js, rows, W.T, p, W.CP())
        r0 = W.acc(a, h[0]); self.assertEqual(J.loads(r0.body_json)["canonical_accepted_at"], 500)
        ns = RA.row_namespace(rows.load(h[1])); before = [x.record_hash for x in js.journal(ns).read_from(1)]
        for want_t in (400, 500): self.assertEqual(cr(W.acc, a, h[1]), "ATTEMPT_TIME_NOT_AFTER_THE_CHAIN_HIGH_WATER_HELD", want_t)      # earlier AND equal: both held
        self.assertEqual([x.record_hash for x in js.journal(ns).read_from(1)], before, "nothing was appended by a refused time")
        r1 = W.acc(a, h[1]); self.assertEqual(J.loads(r1.body_json)["canonical_accepted_at"], 501); self.assertEqual(p.minted, [500, 400, 500, 501], "a refused attempt is burned, never reused")

class Chain(unittest.TestCase):
    def _cut(self, k, label="published0"):
        with R.legacy_off():
            env = R.Env(k, time_backend=ATM_R122.MemBackend())
            with env.active(): f, sp, box = R.cut(k, env, label); st = copy.deepcopy(env.store._d)
        return env, box, st
    def test_7_the_shipped_default_is_no_source_and_a_strict_recovery_holds_before_any_effect(self):
        self.assertIs(SHIPPED, SA._no_attempt_time_source, "the shipped default is NO source (the old default leaked an in-memory Time(20))")
        for k in ("fw", "ml"):
            env, box, _ = self._cut(k); before = (copy.deepcopy(env.store._d), copy.deepcopy(env.time_witness._d), copy.deepcopy(env.time_backend._d), list(env.mints))
            with R.legacy_off(), env.active(), patch.object(SA, "ATTEMPT_TIME", SHIPPED): self.assertEqual(cr(R.reopen, k, env, box, env.sp()), "ATTEMPT_TIME_SOURCE_NOT_PROVIDED_HELD", k)
            self.assertEqual((env.store._d, env.time_witness._d, env.time_backend._d, env.mints), before, "no effect of any store or source (%s)" % k)
            with R.legacy_off(), env.active(), patch.object(SA, "ATTEMPT_TIME", lambda recover=False: SA.Time(20)): self.assertEqual(cr(R.reopen, k, env, box, env.sp()), "ATTEMPT_TIME_SOURCE_NOT_PROVIDED_HELD", k + " legacy counter")
    def test_8_a_strict_run_over_the_legacy_counter_is_held_at_startup(self):
        for k in ("fw", "ml"):
            with R.legacy_off():
                env = R.Env(k, time_backend=ATM_R122.MemBackend())
                with env.active(), patch.object(SA, "ATTEMPT_TIME", lambda recover=False: SA.Time(20)): self.assertEqual(cr(R.cut, k, env, "published0"), "ATTEMPT_TIME_SOURCE_NOT_PROVIDED_HELD", k)
    def test_9_the_intact_source_completes_with_consumed_times_21_22_and_a_chain_floor_holds_a_source_that_is_behind(self):
        for k in ("fw", "ml"):
            env, box, _ = self._cut(k)
            with R.legacy_off(), env.active():
                g = R.reopen(k, env, box, env.sp()); self.assertIsNone(code(R.resume, g, k), k); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(env.mints[-1] - env.mints[0] + 1, len(env.mints), "contiguous mints (no reuse)")
            env2, box2, _ = self._cut(k); K = ATM.DurableAttemptTime.KEY; env2.time_backend._d[K] = dict(env2.time_backend._d[K], last=20); [env2.time_witness._d.pop(x) for x in [x for x in env2.time_witness._d if "/minted/" in x]]      # the state AND the burned-value witness rewound together: only the chain can still tell
            with R.legacy_off(), env2.active(): self.assertEqual(cr(R.reopen, k, env2, box2, env2.sp()), "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", k + " chain floor")

DAMAGE = ("delete", "empty", "reset_old_key", "reset_to_start", "true", "string", "domain")
class Process(unittest.TestCase):
    def _damage(self, d, how):
        p = os.path.join(d, "time.json"); K = ATM.DurableAttemptTime.KEY; cur = json.load(open(p))
        if how == "delete": os.remove(p)
        elif how == "empty": json.dump({}, open(p, "w"))
        elif how == "reset_old_key": json.dump({"sim/attempt_time/last": 20}, open(p, "w"))
        else:
            st = cur[K]; cur[K] = {"reset_to_start": dict(st, last=20), "true": dict(st, last=True), "string": dict(st, last="21"), "domain": dict(st, domain="OTHER")}[how]; json.dump(cur, open(p, "w"))
    def test_10_a_fresh_process_over_a_damaged_source_is_held_before_any_effect_in_every_form(self):
        want = {"delete": "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "empty": "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "reset_old_key": "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "reset_to_start": "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD", "true": "ATTEMPT_TIME_SOURCE_MALFORMED_HELD", "string": "ATTEMPT_TIME_SOURCE_MALFORMED_HELD", "domain": "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD"}
        for k in ("fw", "ml"):
            d0 = tempfile.mkdtemp(); c0 = child("cut", k, "published0", d0); ok = child("resume", k, "published0", d0)      # the undamaged control
            self.assertEqual((ok["code"], ok["status"], ok["reopen_held"]), (None, "COMPLETE_VERIFIED", False), k); self.assertGreater(len(ok["mints"]), 0)
            for how in DAMAGE:
                d = tempfile.mkdtemp(); child("cut", k, "published0", d); self._damage(d, how); r = child("resume", k, "published0", d)
                self.assertEqual((r["code"], r["reopen_held"], r["mints"], r["store_same"], r["witness_same"]), (want[how], True, [], True, True), (k, how))
if __name__ == "__main__": unittest.main()
