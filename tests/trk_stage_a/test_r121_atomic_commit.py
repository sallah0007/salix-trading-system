"""R121 item 3 (S1; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Manager decision: ONE transactional commit of the journal-head compare, the append, the fencing epoch (carried by the head) and the authoritative time-proof state; a second check after publication is not a substitute; a store that cannot give the guarantee HOLDS the strict write. SCOPE (stated): this proves the journal primitive `append_atomic` and the in-memory transactional store only. `RowAcceptor` and `DurableAttemptTime` are NOT migrated onto it (their marker lives in a different store), so the R120 post-publication check remains the only protection on that path."""
import threading, unittest
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.errors import Refusal, StaleFence, UnknownCommit
from tracker_component.journal_port import HeadMismatch
from stage_a.storage.keys import head_key
from stage_a.storage.txn_contract import TxnProof
PK = "ns/timeproof"
def PR(new, prior=b"P0"): return TxnProof(PK, prior, new)      # R122: the proof carries the EXACT prior generation (re-proved at entry); the R121 calls passed only the new bytes
class NoTxn:
    """a store with only the single-key primitives"""
    def __init__(self, inner): self._i = inner
    def get(self, k): return self._i.get(k)
    def put_if_absent(self, k, d): return self._i.put_if_absent(k, d)
    def put_if_match(self, k, d, e): return self._i.put_if_match(k, d, e)
    def list_prefix(self, p): return self._i.list_prefix(p)
def mk(store=None, w="w1"):
    s = store or InMemoryObjectStore(); j = ObjectStoreJournal(s, "ns", w); j.acquire_epoch(); s.put_if_absent(PK, b"P0"); return s, j
def snap(s): return dict(s._d)
class Atomic(unittest.TestCase):
    def test_1_a_clean_commit_moves_the_head_the_record_and_the_proof_together(self):
        s, j = mk(); h = j.head(); rec, how = j.append_atomic(h, "K", {"a": 1}, PR(b"P1")); self.assertEqual(how, "WON"); self.assertEqual(j.head().seq, h.seq + 1); self.assertEqual(s.get(PK)[0], b"P1"); self.assertEqual(j.read_from(1)[-1].record_hash, rec.record_hash)
    def test_2_a_store_without_a_transaction_holds_before_any_write(self):
        inner = InMemoryObjectStore(); s, j = mk(NoTxn(inner)); before = snap(inner); code = None
        try: j.append_atomic(j.head(), "K", {"a": 1}, PR(b"P1"))
        except Refusal as e: code = e.code
        self.assertEqual(code, "STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD"); self.assertEqual(snap(inner), before, "nothing written")
    def test_3_a_lost_acknowledgement_is_resolved_by_reading_back_our_own_head_and_proof_together(self):
        s, j = mk(); s.lose_ack_on_next_write = True; rec, how = j.append_atomic(j.head(), "K", {"a": 1}, PR(b"P1")); self.assertEqual(how, "OBSERVED"); self.assertEqual((j.head().seq, s.get(PK)[0]), (rec.seq, b"P1"))
    def test_4_a_dropped_write_leaves_neither_the_head_nor_the_proof_moved(self):
        s, j = mk(); before = snap(s); s.drop_next_write = True
        with self.assertRaises(UnknownCommit): j.append_atomic(j.head(), "K", {"a": 1}, PR(b"P1"))
        self.assertEqual(snap(s), before)
    def test_5_marker_deletion_holds_and_writes_nothing(self):
        s, j = mk(); del s._d[PK]; before = snap(s)
        with self.assertRaises(Refusal) as c: j.append_atomic(j.head(), "K", {"a": 1}, PR(b"P1"))
        self.assertEqual(c.exception.code, "TIME_PROOF_STATE_ABSENT_HELD"); self.assertEqual(snap(s), before)
    def test_6_a_proof_rollback_or_an_aba_head_between_the_read_and_the_commit_fails_the_whole_commit(self):
        for what in ("proof_rolled_back", "head_aba"):
            s, j = mk(); real = s.txn; h = j.head()
            def sneaky(checks, writes, s=s, real=real, what=what):
                if what == "proof_rolled_back": s.put_if_match(PK, b"P0", s.get(PK)[1])      # same bytes, new etag: a rollback to an old state is still a different version
                else:
                    hk_ = head_key("ns"); cur = s.get(hk_); s.put_if_match(hk_, cur[0], cur[1])      # ABA: identical bytes, new etag
                return real(checks, writes)
            s.txn = sneaky; before = snap(s)
            with self.assertRaises(HeadMismatch): j.append_atomic(h, "K", {"a": 1}, PR(b"P1"))
            s.txn = real; self.assertEqual(j.head(), h, what); self.assertNotEqual(s.get(PK)[0], b"P1", what)
    def test_7_writer_takeover_epochs_2_3_and_4_fence_the_older_writers_and_the_new_one_commits(self):
        s, j1 = mk(); js = [j1]
        for n, w in ((2, "w2"), (3, "w3"), (4, "w4")):
            jn = ObjectStoreJournal(s, "ns", w); self.assertEqual(jn.acquire_epoch(), n); js.append(jn)
            for old in js[:-1]:
                before = snap(s)
                with self.assertRaises(StaleFence): old.append_atomic(old.head(), "K", {"w": n}, PR(b"STALE"))
                self.assertEqual(snap(s), before, "a stale writer wrote nothing (epoch %d)" % n)
        rec, how = js[-1].append_atomic(js[-1].head(), "K", {"w": 4}, PR(b"P4")); self.assertEqual(how, "WON")
    def test_8_two_simultaneous_committers_on_one_head_exactly_one_wins_and_the_proof_matches_the_winner(self):
        s, j = mk(); h = j.head(); j2 = ObjectStoreJournal(s, "ns", "w1"); out = []; j2._epoch = j._epoch
        def go(jj, tag):
            try: out.append((tag, jj.append_atomic(h, "K", {"t": tag}, PR(tag.encode()))[1]))
            except (HeadMismatch, StaleFence): out.append((tag, "LOST"))
        t = [threading.Thread(target=go, args=(j, "A")), threading.Thread(target=go, args=(j2, "B"))]; [x.start() for x in t]; [x.join() for x in t]
        won = [o for o in out if o[1] == "WON"]; self.assertEqual(len(won), 1, out); self.assertEqual(s.get(PK)[0], won[0][0].encode())
if __name__ == "__main__": unittest.main()
