"""R87 item 8 (SIM; CODER_AUTHORED_EXECUTION): ONE checked restore factory with fresh monotonic generations.  R86 baseline (reproduced before the fix): `_compose`/`Feed._mk` restored records at etag 1 but left the counter at 0, so a replace by a second writer minted etag 1 AGAIN and a paused writer's put_if_match(etag 1) then matched: an FW DONE receipt overwrote an ML DONE record (ML back to PENDING) after one or two restarts; the same-leg variant overwrote the first receipt."""
import threading, unittest
from stage_a.candidate_s3a import sim_root as SR, sim_restore as R, sim_feed as F
from stage_a.storage.object_store import InMemoryObjectStore

TRANS = {("ledger", "sim-route/pin/"): R.pin_transition_ok, ("ledger", "sim-route/op/"): R.op_transition_ok}
def reopened(root, n):
    for i in range(n):
        w = root.witness("w%d" % i, transitions=TRANS)
        root = SR.SimRoot.reopen_replay(root.images(), w, trusted_hash=w.witness_hash, latest_hash=w.witness_hash, namespace="S")
    return root
def fresh_root(n):
    r = SR.SimRoot.new_empty("S"); r.ledger().op_begin("X", "K", "a" * 64, "b" * 64, ("FW", "ML"), "basis"); return reopened(r, n)
def state(r): return {k: (v["state"], v["receipt"]) for k, v in r.ledger().op_get("X")["legs"].items()}
def paused_interleave(r, other_kind, other_receipt, first_kind, first_receipt):
    """pause `first_kind`'s DONE immediately before its put_if_match, complete `other_kind` DONE, then let the first continue"""
    st = r._st["ledger"]; orig = st.put_if_match; hit = []
    def paused(key, data, etag):
        if not hit:
            hit.append(1); st.put_if_match = orig; r.ledger().op_leg("X", other_kind, "DONE", other_receipt); st.put_if_match = paused
        return orig(key, data, etag)
    st.put_if_match = paused
    try: r.ledger().op_leg("X", first_kind, "DONE", first_receipt)
    finally: st.put_if_match = orig

class StaleReplace(unittest.TestCase):
    def test_1_other_leg_done_survives_a_paused_writer_after_zero_one_two_restarts(self):
        for n in (0, 1, 2):
            r = fresh_root(n); paused_interleave(r, "ML", "1" * 64, "FW", "2" * 64)
            self.assertEqual(state(r), {"FW": ("DONE", "2" * 64), "ML": ("DONE", "1" * 64)}, n)
    def test_2_same_leg_first_receipt_is_never_overwritten(self):
        for n in (0, 1, 2):
            r = fresh_root(n)
            with self.assertRaises(Exception) as c: paused_interleave(r, "FW", "1" * 64, "FW", "2" * 64)
            self.assertEqual(getattr(c.exception, "code", None), "SIM_OPERATION_LEG_IMMUTABLE_HELD", n)
            self.assertEqual(state(r)["FW"], ("DONE", "1" * 64), n)
    def test_3_simultaneous_writers_never_lose_a_leg(self):
        for n in (0, 1, 2):
            r = fresh_root(n)
            for t in range(30):
                op = "T%d" % t; r.ledger().op_begin(op, "K", "a" * 64, "b" * 64, ("FW", "ML"), "basis"); bar = threading.Barrier(2); errs = []
                def go(kind, rc):
                    try: bar.wait(); r.ledger().op_leg(op, kind, "DONE", rc * 64)
                    except Exception as e: errs.append(e)
                ts = [threading.Thread(target=go, args=("FW", "2")), threading.Thread(target=go, args=("ML", "1"))]
                [x.start() for x in ts]; [x.join() for x in ts]
                self.assertEqual(errs, []); legs = r.ledger().op_get(op)["legs"]; self.assertEqual({k: v["state"] for k, v in legs.items()}, {"FW": "DONE", "ML": "DONE"}, (n, t))
    def test_4_stale_handle_from_the_original_store_never_matches_a_restored_record(self):
        r0 = SR.SimRoot.new_empty("S"); r0.ledger().op_begin("X", "K", "a" * 64, "b" * 64, ("FW", "ML"), "basis")
        k = next(iter(r0._st["ledger"]._d)); old = r0._st["ledger"].get(k)[1]; r1 = reopened(r0, 1)
        self.assertFalse(r1._st["ledger"].put_if_match(k, b"x", old))
        r2 = reopened(r1, 1); cur = r2._st["ledger"].get(k)[1]; self.assertFalse(r2._st["ledger"].put_if_match(k, b"x", r1._st["ledger"].get(k)[1])); self.assertNotEqual(cur, r1._st["ledger"].get(k)[1])

class Factory(unittest.TestCase):
    def test_5_every_role_and_both_constructors_seed_distinct_fresh_etags(self):
        for role in F.ROLES7:
            img = {"a/1": b"1", "a/2": b"2", "b/3": b"3"}
            for make in (R.restore_store, F._mk):
                s = make(dict(img)); tags = [v[1] for v in s._d.values()]
                self.assertEqual(len(set(tags)), 3, role); self.assertEqual(s._etag, max(tags), role)
                self.assertTrue(s.put_if_match("a/1", b"new", s.get("a/1")[1])); self.assertGreater(s.get("a/1")[1], max(tags), role)
        for n, s in SR.SimRoot.new_empty("S")._st.items(): self.assertIsInstance(s, InMemoryObjectStore)
        root = reopened(SR.SimRoot.new_empty("S"), 1)
        for n, s in root._st.items(): self.assertEqual(s._etag, max([v[1] for v in s._d.values()] or [s._etag]), n)
    def test_6_two_restores_never_share_a_generation_and_bad_input_is_refused(self):
        a, b = R.restore_store({"k": b"1"}), R.restore_store({"k": b"1"}); self.assertNotEqual(a.get("k")[1], b.get("k")[1])
        for bad in ({"k": "str"}, {1: b"x"}, [("k", b"x")]):
            with self.assertRaises(Exception) as c: R.restore_store(bad)
            self.assertEqual(c.exception.code, "CAND_RESTORE_FACTORY_INPUT_INVALID_HELD")

if __name__ == "__main__": unittest.main()
