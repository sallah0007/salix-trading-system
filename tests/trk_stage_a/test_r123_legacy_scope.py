"""R123 S1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the explicit legacy split-source scope is bound to the source that captured it and never leaks across threads, tasks, exceptions or strict calls. TB74 reproduction on R122: a DurableAttemptTime + W.acc in an UNRELATED worker thread stayed held at 20 only until another thread entered `legacy_split_proof_scope()`; then it accepted seq 1 at time 21 (the R122 counter was process-wide)."""
import asyncio, threading, unittest
from tests.trk_stage_a import test_r53_row_acceptance as W
from stage_a.candidate_s3a import sim_attempt_time as ATM
from stage_a.coordination import attempt_time as AT
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import row_acceptance as RA
HELD = "STRICT_ROW_ACCEPTANCE_REQUIRES_THE_ATOMIC_TIME_PROOF_HELD"
def build():
    s, js, rows, outr, _a = W.rig(); h = outr[0][1].row_hash
    ts = ATM.DurableAttemptTime(ATM.MemBackend(), start=20, fence=60, witness=InMemoryObjectStore()); a = RA.RowAcceptor(js, rows, W.T, ts, W.CP()); return a, ts, h
def attempt(a, ts, h):
    try: r = W.acc(a, h); return ("OK", r.seq, ts.last())
    except Refusal as e: return ("REFUSED", e.code, ts.last())
def in_thread(fn):
    box = []; t = threading.Thread(target=lambda: box.append(fn())); t.start(); t.join(60); assert box, "the worker did not finish"; return box[0]
class Isolation(unittest.TestCase):
    def test_1_an_unrelated_worker_source_stays_held_while_another_thread_holds_the_scope(self):
        built = []; go = threading.Event(); done = threading.Event(); res = []
        def worker():
            a, ts, h = build(); built.append(1); go.wait(30); res.append(attempt(a, ts, h)); done.set()
        t = threading.Thread(target=worker); t.start()
        with AT.legacy_split_proof_scope():
            while not built: pass
            go.set(); self.assertTrue(done.wait(60)); t.join(30)
            self.assertEqual(res[0], ("REFUSED", HELD, 20), "the worker built its source OUTSIDE the scope: held at 20, nothing minted, although another thread holds the scope")
            a, ts, h = build(); self.assertEqual(attempt(a, ts, h), ("OK", 1, 21), "the source built inside the scope accepts seq 1 at time 21")
    def test_2_a_source_built_in_a_scope_is_held_after_the_scope_exits_normally_or_by_an_exception(self):
        with AT.legacy_split_proof_scope(): a, ts, h = build()
        self.assertEqual(attempt(a, ts, h), ("REFUSED", HELD, 20))
        a2 = None
        class Boom(Exception): pass
        try:
            with AT.legacy_split_proof_scope(): a2, ts2, h2 = build(); raise Boom()
        except Boom: pass
        self.assertEqual(attempt(a2, ts2, h2), ("REFUSED", HELD, 20), "an exception leaves no scope behind")
        self.assertFalse(AT.legacy_scope_active(AT.legacy_split_scope_now()), "no ambient scope in this context after both exits")
    def test_3_a_source_built_in_a_scope_may_be_driven_by_a_worker_thread_only_while_that_scope_is_active(self):
        with AT.legacy_split_proof_scope(): a, ts, h = build(); self.assertEqual(in_thread(lambda: attempt(a, ts, h)), ("OK", 1, 21), "the preserved race tests drive the acceptor from worker threads inside the module scope")
        a2, ts2, h2 = None, None, None
        with AT.legacy_split_proof_scope(): a2, ts2, h2 = build()
        self.assertEqual(in_thread(lambda: attempt(a2, ts2, h2)), ("REFUSED", HELD, 20), "after the scope exited the same worker is held")
    def test_4_a_task_created_before_the_scope_never_inherits_it_and_a_held_call_mints_nothing_for_the_next_strict_call(self):
        async def main():
            loop = asyncio.get_running_loop(); gate = asyncio.Event()
            async def early():
                await gate.wait(); a, ts, h = build(); return attempt(a, ts, h)      # the context was copied when the task was created: no scope
            t = loop.create_task(early())
            with AT.legacy_split_proof_scope():
                gate.set(); r = await t
            return r
        self.assertEqual(asyncio.run(main()), ("REFUSED", HELD, 20))
        a, ts, h = build(); self.assertEqual(attempt(a, ts, h), ("REFUSED", HELD, 20)); self.assertEqual(attempt(a, ts, h), ("REFUSED", HELD, 20), "repeated strict calls stay held and mint nothing")
        with AT.legacy_split_proof_scope(): a3, ts3, h3 = build(); self.assertEqual(attempt(a3, ts3, h3), ("OK", 1, 21), "a held call earlier in the process did not consume the first time")
    def test_5_the_legacy_scope_is_not_a_process_wide_counter(self):
        self.assertFalse(hasattr(AT, "_LEGACY_DEPTH")); self.assertFalse(hasattr(AT, "legacy_split_allowed"))
        with AT.legacy_split_proof_scope(): self.assertIsNone(in_thread(lambda: AT.legacy_split_scope_now()), "a new thread starts with no scope")
if __name__ == "__main__": unittest.main()
