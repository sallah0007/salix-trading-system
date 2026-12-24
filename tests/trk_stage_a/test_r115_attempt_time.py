"""R115 item 10 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the durable, process-safe SIM attempt-time source. SIM/test source ONLY - the production acceptance-time source stays UNAPPOINTED."""
import multiprocessing as mp, os, tempfile, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_attempt_time as ATM
from tests.trk_stage_a.test_r107_source import code

def _mint_child(path, n, q):
    try: ts = ATM.DurableAttemptTime(ATM.FileBackend(path), start=100, fence=100000, witness=ATM.FileWitness(path + ".w")); q.put([ts.mint() for _ in range(n)])
    except Exception as e: q.put(("CHILD_FAILED", getattr(e, "code", type(e).__name__)))      # R118: a child that is refused or crashes REPORTS it, so a removed lock is an assertion, never a queue timeout

def _W():
    from stage_a.storage.object_store import InMemoryObjectStore
    return InMemoryObjectStore()

def cr(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
    except Exception as e: return "CRASH:" + type(e).__name__

class Source(unittest.TestCase):
    def test_1_mints_are_strictly_increasing_from_start_and_an_existing_durable_value_is_never_reset(self):
        b = ATM.MemBackend(); w = _W(); t1 = ATM.DurableAttemptTime(b, start=20, fence=60, witness=w); self.assertEqual([t1.mint(), t1.mint()], [21, 22])
        self.assertEqual(cr(ATM.DurableAttemptTime, b, start=20, fence=60, witness=w), None, "R118: reopening an existing durable value is accepted as the SAME state (a reset is not accepted by the continuity hold alone)")
        t2 = ATM.DurableAttemptTime(b, start=20, fence=60, witness=w); self.assertEqual(t2.last(), 22); self.assertEqual(t2.mint(), 23)      # a NEW instance over the same durable value continues, never rewinds
        self.assertEqual(cr(ATM.DurableAttemptTime, b, start=5, fence=60, witness=w), "ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD")      # R116: another declared start is a BINDING hold, never a rewind
    def test_2_the_fence_is_strict_and_a_refusal_does_not_advance_the_counter(self):
        b = ATM.MemBackend(); t = ATM.DurableAttemptTime(b, start=20, fence=23, witness=_W()); self.assertEqual([t.mint(), t.mint()], [21, 22])
        for _ in range(3): self.assertEqual(cr(t.mint), "ATTEMPT_TIME_NOT_BEFORE_FENCE_HELD")
        self.assertEqual(t.last(), 22, "a refused mint must not burn a value")
    def test_3_malformed_arguments_and_backends_are_held(self):
        b = ATM.MemBackend()
        for kw in (dict(start=-1, fence=5), dict(start=5, fence=5), dict(start=5, fence=4), dict(start=True, fence=9), dict(start=1.0, fence=9), dict(start=1, fence=9.0), dict(start="1", fence=9)):
            self.assertEqual(cr(ATM.DurableAttemptTime, b, witness=_W(), **kw), "ATTEMPT_TIME_SOURCE_MALFORMED_HELD", kw)
        self.assertEqual(cr(ATM.DurableAttemptTime, object(), start=1, fence=9, witness=_W()), "ATTEMPT_TIME_SOURCE_MALFORMED_HELD"); self.assertEqual(cr(ATM.DurableAttemptTime, None, start=1, fence=9, witness=_W()), "ATTEMPT_TIME_SOURCE_MALFORMED_HELD"); self.assertEqual(cr(ATM.DurableAttemptTime, b, start=1, fence=9), "ATTEMPT_TIME_WITNESS_REQUIRED_HELD")
    def test_4_threads_never_receive_the_same_time(self):
        b = ATM.MemBackend(); w = _W(); got, ts = [], [ATM.DurableAttemptTime(b, start=0, fence=10 ** 6, witness=w) for _ in range(8)]
        def w(t): got.extend(t.mint() for _ in range(100))
        th = [threading.Thread(target=w, args=(t,)) for t in ts]
        for x in th: x.start()
        for x in th: x.join()
        self.assertEqual(sorted(got), list(range(1, 801)))
    def test_5_simultaneous_os_processes_never_receive_the_same_time_and_the_value_survives_them(self):
        d = tempfile.mkdtemp(); path = os.path.join(d, "t.json"); ctx = mp.get_context("spawn"); q = ctx.Queue(); ps = [ctx.Process(target=_mint_child, args=(path, 40, q)) for _ in range(4)]
        for p in ps: p.start()
        got = [q.get(timeout=120) for _ in ps]
        for p in ps: p.join(60)
        self.assertEqual([p.exitcode for p in ps], [0] * 4); self.assertTrue(all(type(g) is list for g in got), got); flat = sorted(x for g in got for x in g)
        self.assertEqual(flat, list(range(101, 261)), "160 mints by 4 simultaneous processes: all distinct and contiguous")
        for g in got: self.assertEqual(g, sorted(g), "each process sees its own mints strictly increasing")
        self.assertEqual(ATM.FileBackend(path).read(ATM.DurableAttemptTime.KEY)["last"], 260)      # a fresh reader sees the last durable value
