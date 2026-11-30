"""R41: NL0186 candidate atomic publish/read: crash between body and pointer leaves the record ABSENT to every reader; concurrent readers never see a partial; idempotent retry; conflicting retry; tamper/missing body fail closed."""
import threading, unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker.atomic_publication import AtomicRecordStore
REQ = frozenset({"id", "pred", "gen"}); R = {"id": "e1", "pred": 1, "gen": "G1", "extra": "x"}
class Atomic(unittest.TestCase):
    def setUp(self): self.s = InMemoryObjectStore(); self.a = AtomicRecordStore(self.s, required_fields=REQ)
    def test_publish_then_read_and_identical_retry_is_one_record(self):
        h = self.a.publish("k1", R); self.assertEqual(self.a.read("k1"), R); self.assertEqual(self.a.publish("k1", dict(R)), h); self.assertEqual(len([k for k in self.s.list_prefix("atomic/ptr/")]), 1)
    def test_crash_between_body_and_pointer_is_entirely_absent_then_retry_publishes(self):
        def boom(): raise RuntimeError("crash")
        with self.assertRaises(RuntimeError): self.a.publish("k1", R, _after_body=boom)
        self.assertIsNone(self.a.read("k1")); self.assertEqual(len(self.s.list_prefix("atomic/body/")), 1)          # orphan body, unreachable
        self.a.publish("k1", R); self.assertEqual(self.a.read("k1"), R)
    def test_a_concurrent_reader_sees_absent_or_complete_never_partial(self):
        """Deterministic coordination (R56 fix of MAIN CI flake MAIN46509868494: the old body published then set `stop` at once, so no reader was guaranteed to run AFTER the pointer commit and `seen` could be {None}). Now `phase` becomes 'body' ONLY inside the `_after_body` hook (body already written and read back, pointer NOT yet written), `phase` is sampled BEFORE each read starts, and only reads that started in phase 'body' count toward the window: every reader must complete >=1 such read (ABSENT) before the pointer write is allowed, and after publish returns >=1 read that STARTED
        after it returned (phase 'post'). Reads from thread startup (phase 'pre') are NOT counted as window evidence. Waits are bounded Condition waits (no sleep-as-synchronization); `stop` is always set and readers always joined. Assertions keep full strength: only absent/complete observed, AND both absent and complete observed."""
        done = tuple(sorted(R)); seen = set(); errs = []; stop = threading.Event(); cv = threading.Condition(); phase = ["pre"]; body = [0] * 4; post = [0] * 4; N = len(body)
        def reader(i):
            try:
                while not stop.is_set():
                    with cv: ph = phase[0]                                   # sampled BEFORE the read starts
                    r = self.a.read("k1"); v = None if r is None else tuple(sorted(r))
                    with cv:
                        seen.add(v)
                        if ph == "body" and v is None: body[i] += 1
                        elif ph == "post": post[i] += 1
                        cv.notify_all()
            except BaseException as e:
                with cv: errs.append(e); cv.notify_all()
        ts = [threading.Thread(target=reader, args=(i,), daemon=True) for i in range(N)]
        try:
            [t.start() for t in ts]
            def window():                                                      # runs after the body write, before the pointer write: open the 'body' phase, then require a fresh read per reader that STARTED in it and saw ABSENT
                with cv: phase[0] = "body"; cv.notify_all(); ok = cv.wait_for(lambda: errs or all(c >= 1 for c in body), timeout=10)
                if not ok or errs: raise AssertionError("readers did not run in the body-written/pointer-absent window: %r %r" % (body, errs))
            self.a.publish("k1", R, _after_body=window)
            with cv: phase[0] = "post"; ok = cv.wait_for(lambda: errs or all(c >= 1 for c in post), timeout=10)
            self.assertEqual(errs, []); self.assertTrue(ok, "a reader never completed a read after the pointer commit: %r" % (post,))
        finally:
            stop.set(); [t.join(10) for t in ts]
        self.assertFalse([t for t in ts if t.is_alive()]); self.assertTrue(seen <= {None, done}); self.assertIn(None, seen); self.assertIn(done, seen)
    def test_same_key_different_payload_is_an_integrity_failure_and_the_first_record_stands(self):
        self.a.publish("k1", R)
        with self.assertRaises(IntegrityFailure): self.a.publish("k1", dict(R, pred=2))
        self.assertEqual(self.a.read("k1"), R)
    def test_incomplete_records_and_bad_keys_refuse_before_any_write(self):
        for bad in ({"id": "e1", "pred": 1}, dict(R, gen=""), dict(R, gen=None), "x"):
            with self.assertRaises(Refusal): self.a.publish("k2", bad)
        with self.assertRaises(Refusal): self.a.publish("", R)
        self.assertEqual(self.s.list_prefix("atomic/"), []); self.assertIsNone(self.a.read("k2"))
    def test_missing_or_tampered_body_fails_closed_not_partial(self):
        h = self.a.publish("k1", R); bk = "atomic/body/" + h; g = self.s.get(bk); self.s.put_if_match(bk, g[0] + b" ", g[1])
        with self.assertRaises(IntegrityFailure): self.a.read("k1")
        s2 = InMemoryObjectStore(); a2 = AtomicRecordStore(s2, required_fields=REQ); a2.publish("k1", R); s2.put_if_absent("atomic/ptr/" + a2._ptr_key("k9").split("/")[-1], b"0" * 64)
        with self.assertRaises(IntegrityFailure): a2.read("k9")
if __name__ == "__main__": unittest.main()
