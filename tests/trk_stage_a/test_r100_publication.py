"""R100 item 13 (S3; B15 B16 TR-08/11; SIM; CODER_AUTHORED_EXECUTION; NOT a durability, exactly-once or cross-process claim).
FOUND on R99: a withdrawal (`s.drop()`, an ABA) from another thread could COMPLETE between the last effect-guard read and the durable put, so the record was published AFTER the authoritative evidence was already gone (the guard proved the state at an instant the publication did not share). R99 closed the same-thread hook seams only.
R100: the fenced `AuthoritativeSource` serialises every `drop`/`replace` with a PUBLICATION WINDOW (`publication()`), which each consumer holds from its effect guard THROUGH the durable put (composition: prepared window = guard + desk + prepared put, commit window = guard + commit put; retry window = guard + desk + commit; standalone: guard + put_if_absent). A withdrawal that arrives during a window BLOCKS and completes after the put (the effect is then a legitimate pre-withdrawal one, and the history is preserved); a withdrawal that completes first is a typed hold with zero writes. The deterministic arrivals below use the put itself as the seam (a worker thread is started INSIDE the put, the test waits until it is observably blocked on the source, then lets the put finish) and a shared timeline records `put_done` and `withdraw_done`.
NAMED LIMITS (not closed here): the exclusion is IN-PROCESS only. A second process can still withdraw between the guard and the put; closing that needs a CONDITIONAL COMMIT (compare-and-put on the authority version) from the storage/publisher owners, which no one here appoints. The provider `use_fence` is unchanged; an unfenced source (a plain callable/tuple) has no exclusion and keeps its PARTIAL label."""
import contextlib, copy, threading, time, unittest
from . import r102_controls as R102C
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ancestry as AN, sim_ml_composition as M, sim_ml_standalone as S
from .test_r98_ancestry import expected, code
from .test_r98_integrated import mk
from . import test_r93_standalone as ST
def aba(src): g, p = src.get(); src.replace(g, copy.deepcopy(p)); src.replace(g, p)
HOW = {"drop": lambda s: s.drop(), "aba": aba}
class Timeline:
    def __init__(self): self.ev = []; self.lk = threading.Lock()
    def mark(self, x):
        with self.lk: self.ev.append(x)
    def idx(self, x): return self.ev.index(x) if x in self.ev else None
def trip(store, match, src, how, tl, fire_n=1, ack_lost=False):
    """wrap `store.put_if_absent`: at the `fire_n`-th put whose key matches, start the withdrawal worker INSIDE the put, wait until it is observably blocked on the source (or finished, when nothing excludes it), then run the real put"""
    real = store.put_if_absent; seen = [0]; workers = []
    def put(key, raw):
        if not match(key): return real(key, raw)
        seen[0] += 1
        if seen[0] == fire_n:
            def work():
                try: HOW[how](src)
                finally: tl.mark("withdraw_done")
            t = threading.Thread(target=work); t.start(); workers.append(t); end = time.time() + 5
            while t.is_alive() and src.waiting < 1 and time.time() < end: time.sleep(0.005)
            tl.mark("worker_blocked" if t.is_alive() else "worker_finished_without_blocking")
        r = real(key, raw); tl.mark("put_done:" + key.rsplit("/", 1)[-1])
        if ack_lost and seen[0] == fire_n: raise ConnectionError("ack lost after the durable put")
        return r
    store.put_if_absent = put; store._restore = lambda: setattr(store, "put_if_absent", real); store._workers = workers; return store
def finish(store):
    for t in store._workers: t.join(10); assert not t.is_alive()
    store._restore()
class Standalone(unittest.TestCase):
    def new(self):
        u = S.SimMlStandalone.new(); u.strict_integrated = True; g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); src = AN.AuthoritativeSource(g, p); return u, g, p, src
    def test_1_a_withdrawal_arriving_inside_the_publication_window_blocks_and_completes_after_the_durable_put(self):
        for how in HOW:
            u, g, p, src = self.new(); tl = Timeline(); trip(u.st, lambda k: True, src, how, tl)
            try: z = u.consume(ancestry=src.get)
            finally: finish(u.st)
            self.assertIn("worker_blocked", tl.ev, (how, tl.ev)); self.assertLess(tl.idx("put_done:" + tl.ev[1].split(":")[1]), tl.idx("withdraw_done"), (how, tl.ev))
            self.assertEqual((z["writes"], u.read()["status"]), (1, "VERIFIED"), how)
            if how == "drop": self.assertRaises(LookupError, src.get)      # the withdrawal DID complete, after the publication
            else: self.assertEqual(src.get()[1].digest, p.digest); self.assertEqual(u.consume(ancestry=src.get)["writes"], 0)      # the ABA completed after the publication; the replay writes nothing
    def test_2_a_withdrawal_that_completed_first_is_a_typed_hold_with_zero_writes_in_every_prior_seam(self):
        for how in HOW:
            for seam in ("before_consume", "before_write"):
                u, g, p, src = self.new(); S.HOOKS[seam] = lambda h=how, s=src: HOW[h](s)
                try: out = code(u.consume, ancestry=src.get)
                finally: S.HOOKS.clear()
                self.assertTrue(out, (how, seam)); self.assertEqual((u._writes, u.read()["status"]), (0, "ABSENT"), (how, seam))
    @R102C.legacy      # R102 (dated 2026-12-16): older layer under test; see r102_controls
    def test_3_removal_control_without_the_window_the_withdrawal_completes_before_the_record_is_published(self):
        real = AN.publication_window; AN.publication_window = lambda a: contextlib.nullcontext()
        try:
            u, g, p, src = self.new(); tl = Timeline(); trip(u.st, lambda k: True, src, "drop", tl)
            try: z = u.consume(ancestry=src.get)
            finally: finish(u.st)
        finally: AN.publication_window = real
        self.assertIn("worker_finished_without_blocking", tl.ev); self.assertLess(tl.idx("withdraw_done"), tl.idx([e for e in tl.ev if e.startswith("put_done")][0]), tl.ev)
        self.assertEqual((z["writes"], u.read()["status"]), (1, "VERIFIED"), "the R99 defect: published AFTER the evidence was withdrawn")
    def test_4_crash_and_ack_loss_inside_the_window_release_it_and_the_durable_record_is_replayed_not_rewritten(self):
        u, g, p, src = self.new(); tl = Timeline(); trip(u.st, lambda k: True, src, "drop", tl, ack_lost=True)
        try:
            with self.assertRaises(ConnectionError): u.consume(ancestry=src.get)
        finally: finish(u.st)
        self.assertIn("worker_blocked", tl.ev); self.assertRaises(LookupError, src.get)      # the window was released by the failure: the worker completed (no deadlock)
        self.assertEqual(u.read()["status"], "VERIFIED"); w = u._writes; src.replace(g, p); self.assertEqual(u.consume(ancestry=src.get)["writes"], 0); self.assertEqual(u._writes, w)
    def test_5_two_instances_sharing_one_source_never_publish_after_the_withdrawal_completed(self):
        for round_ in range(6):
            u1, g, p, src = self.new(); u2 = S.SimMlStandalone.new(); u2.strict_integrated = True; tl = Timeline()
            for u in (u1, u2):
                real = u.st.put_if_absent; u._real = real; u.st.put_if_absent = (lambda k, r, _u=u, _real=real: (lambda x: (tl.mark("put_done:" + ("u1" if _u is u1 else "u2")), x)[1])(_real(k, r)))
            out2 = []
            def second():
                try: out2.append(u2.consume(ancestry=src.get)["writes"])
                except Refusal as e: out2.append(e.code)
            w = threading.Thread(target=lambda: (HOW["drop"](src), tl.mark("withdraw_done"))); t2 = threading.Thread(target=second); t2.start(); w.start()
            try: out1 = u1.consume(ancestry=src.get)["writes"]
            except Refusal as e: out1 = e.code
            t2.join(10); w.join(10); self.assertFalse(t2.is_alive() or w.is_alive(), "no deadlock")
            for name, u, o in (("u1", u1, out1), ("u2", u2, out2[0])):
                if o == 1: self.assertLess(tl.idx("put_done:" + name), tl.idx("withdraw_done"), (round_, name, tl.ev))
                else: self.assertTrue(isinstance(o, str), (name, o)); self.assertEqual(u._writes, 0)
class Composition(unittest.TestCase):
    def test_6_each_composition_window_desk_prepared_commit_and_retry_excludes_a_withdrawal_in_both_orders(self):
        for how in HOW:
            for fire_n, label in ((1, "desk"), (2, "prepared"), (3, "commit")):
                f, c, L, v, s, e = mk(); tl = Timeline(); trip(c.st, lambda k: True, s, how, tl, fire_n=fire_n)
                try: out = code(e.run)
                finally: finish(c.st)
                self.assertIn("worker_blocked", tl.ev, (how, label, tl.ev)); first_done = [x for x in tl.ev if x.startswith("put_done")]
                self.assertLess(tl.idx(first_done[fire_n - 1]), tl.idx("withdraw_done"), (how, label, tl.ev))
                if label == "commit": self.assertEqual(out, None, (how, label)); self.assertEqual(c.read()["status"] in ("VERIFIED", "INCONSISTENT"), True)
                else: self.assertTrue(out, (how, label, "the withdrawal completed after the prefix: the NEXT window holds before the commit")); self.assertIsNone(c._load(c._k(c.identity(c._issued())[0], "commit")), (how, label))
    def test_7_the_retry_window_and_a_withdrawal_that_completed_first(self):
        for how in HOW:
            f, c, L, v, s, e = mk(); M.HOOKS["after_consume"] = lambda: (_ for _ in ()).throw(RuntimeError("crash"))
            try:
                try: e.run()
                except RuntimeError: pass
            finally: M.HOOKS.clear()
            tl = Timeline(); trip(c.st, lambda k: k.endswith("/commit"), s, how, tl)
            try: out = code(e.run)
            finally: finish(c.st)
            self.assertEqual(("worker_blocked" in tl.ev, out), (True, None), (how, tl.ev)); self.assertLess(tl.idx("put_done:commit"), tl.idx("withdraw_done"), (how, tl.ev))
        f, c, L, v, s, e = mk(); s.drop(); self.assertTrue(code(e.run)); self.assertEqual(c._writes, 0)
    @R102C.legacy      # R102 (dated 2026-12-16): older layer under test; see r102_controls
    def test_8_removal_control_without_the_window_the_commit_is_published_after_the_withdrawal_completed(self):
        real = AN.publication_window; AN.publication_window = lambda a: contextlib.nullcontext()
        try:
            f, c, L, v, s, e = mk(); tl = Timeline(); trip(c.st, lambda k: True, s, "drop", tl, fire_n=3)
            try: out = code(e.run)
            finally: finish(c.st)
        finally: AN.publication_window = real
        self.assertIn("worker_finished_without_blocking", tl.ev); self.assertLess(tl.idx("withdraw_done"), tl.idx("put_done:commit"), tl.ev)
class Source(unittest.TestCase):
    def test_9_the_exclusion_is_per_source_reentrant_and_released_on_error_and_an_unfenced_source_has_none(self):
        g, p = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); a, b = AN.AuthoritativeSource(g, p), AN.AuthoritativeSource(g, p)
        with a.publication():
            with a.publication(): a.replace(g, p)      # re-entrant in the publisher's own thread (the guard's provider-read callback), still versioned
            t = threading.Thread(target=b.drop); t.start(); t.join(5); self.assertFalse(t.is_alive(), "another source is not blocked")
        with self.assertRaises(RuntimeError):
            with a.publication(): raise RuntimeError("x")
        a.drop(); self.assertIsInstance(AN.publication_window(lambda: None), contextlib.nullcontext)
if __name__ == "__main__": unittest.main()
