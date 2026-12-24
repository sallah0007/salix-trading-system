"""R123 S1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): after a confirmed failed CAS or an unresolved (dropped) commit, the next acceptance attempt carries a FRESH time, hash and key (Build Plan E01-M1): the abandoned candidate is burned, never rewritten byte-identically. TB74 reproduction on R122 (raw and wrapped SQLite, first txn returning False OR raw.drop_next_write=True): the retry wrote byte-identical writes and accepted at the SAME time 21."""
import json, os, unittest
from tests.trk_stage_a import test_r122_row_acceptance as R
from tests.trk_stage_a import r122_proc as P
from tests.trk_stage_a import test_r53_row_acceptance as W
from stage_a.candidate_s3a import sim_attempt_time as ATM
def run(wrap, mode):
    d, db, hs = R.fresh(wrap); a, s = P.acceptor(db, wrap, True); raw = getattr(s, "_i", s); log = []; real = raw.txn; state = {"first": True}
    def txn(checks, writes):
        log.append((list(checks), list(writes)))
        if mode == "false" and state["first"]: state["first"] = False; return False      # a confirmed failed CAS: nothing written
        if mode == "drop" and state["first"]: state["first"] = False; raw.drop_next_write = True      # armed at the FIRST atomic commit: the write is dropped and the caller hears UnknownCommit
        return real(checks, writes)
    raw.txn = txn
    rec = W.acc(a, hs[0]); raw.txn = real; raw.close() if hasattr(raw, "close") else None
    return d, db, hs, log, rec
class Fresh(unittest.TestCase):
    def test_1_the_retry_after_a_failed_cas_or_a_dropped_write_is_fresh_in_time_hash_and_key_and_accepts_once(self):
        for wrap in (False, True):
            for mode in ("false", "drop"):
                tag = (wrap, mode); d, db, hs, log, rec = run(wrap, mode)
                self.assertGreaterEqual(len(log), 2, tag); first, second = log[0], log[1]
                self.assertNotEqual(first[1], second[1], "the retry's writes are NOT byte-identical to the abandoned attempt's: %r" % (tag,))
                t1 = json.loads(rec.body_json)["canonical_accepted_at"]; self.assertEqual(t1, 22, tag)      # 21 was burned
                recs = R.chain(db, wrap, hs); self.assertEqual([(s, t) for s, t, _ in recs], [(1, 22)], "exactly one acceptance, at the fresh time: %r" % (tag,))
                keys = lambda w: sorted(k for k, _ in w)
                self.assertNotEqual(keys(first[1]), keys(second[1]), "a fresh journal key and a fresh minted-witness key: %r" % (tag,))
                pre = "SIMULATION/" if wrap else ""; self.assertIsNone(R.sql_get(db, pre + ATM.AtomicAttemptTime.MINTED + "%020d" % 21), "no witness for the burned time: %r" % (tag,)); self.assertIsNotNone(R.sql_get(db, pre + ATM.AtomicAttemptTime.MINTED + "%020d" % 22), tag)
    def test_2_a_lost_ack_that_actually_landed_is_returned_as_the_same_record_and_not_reissued(self):
        for wrap in (False, True):
            d, db, hs = R.fresh(wrap); a, s = P.acceptor(db, wrap, True); raw = getattr(s, "_i", s); real = raw.txn
            def lossy(checks, writes, real=real): raw.lose_ack_on_next_write = True; return real(checks, writes)
            raw.txn = lossy; rec = W.acc(a, hs[0]); raw.txn = real
            self.assertEqual([(s_, t) for s_, t, _ in R.chain(db, wrap, hs)], [(1, 21)], "the commit landed: one acceptance at 21, the read-back found it and nothing was reissued")
            self.assertEqual(json.loads(rec.body_json)["canonical_accepted_at"], 21)
    def test_3_a_takeover_winner_found_after_an_unknown_commit_leaves_exactly_one_acceptance_and_the_stale_writer_adds_none(self):
        from stage_a.errors import StaleFence, UnknownCommit
        for wrap in (False, True):
            d, db, hs = R.fresh(wrap); a, s = P.acceptor(db, wrap, True); raw = getattr(s, "_i", s); real = raw.txn; st = {"n": 0}
            def drop_then_takeover(checks, writes):
                st["n"] += 1
                if st["n"] == 1:      # the first commit is UNKNOWN; before the caller re-reads, a NEW acceptor takes the fence and accepts the SAME row
                    a2, s2 = P.acceptor(db, wrap, True, who="acceptor-2"); W.acc(a2, hs[0]); getattr(s2, "_i", s2).close(); raise UnknownCommit("dropped")
                return real(checks, writes)
            raw.txn = drop_then_takeover
            with self.assertRaises(StaleFence): W.acc(a, hs[0])
            raw.txn = real
            self.assertEqual([(s_, t) for s_, t, _ in R.chain(db, wrap, hs)], [(1, 21)], "exactly one acceptance, the takeover winner's; the stale writer wrote nothing and was not allowed to reissue")
if __name__ == "__main__": unittest.main()
