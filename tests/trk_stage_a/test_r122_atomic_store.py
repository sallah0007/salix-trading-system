"""R122 S1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): reproduces the independently reported defects of the R121 `append_atomic` and builds the answer. (1) a stale or replaced PRIOR proof generation can no longer win (the R121 call read the generation it was about to compare); (2) the proof / witness keys must be distinct typed keys, never the head key or a journal key; (3) a malformed second write cannot leave the first applied (validated and frozen first); (4) the SAME contract holds on raw memory, wrapped memory, raw SQLite and wrapped SQLite, and a store without a transaction HOLDS (no fallback); (5) SQLite commits through BEGIN IMMEDIATE across real OS processes; (6) lost acknowledgement is resolved by reading the CHAIN back, even after a later winner."""
import json, os, subprocess, sys, tempfile, unittest
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.storage.txn_contract import TxnProof, prepare
from stage_a.storage.keys import head_key, journal_key
from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
from stage_a.errors import Refusal, StaleFence, UnknownCommit
from tracker_component.journal_port import HeadMismatch
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PK = "sim/proof/state"; MK = "sim/proof/marker"
def PR(new, prior=b"P0", **kw): return TxnProof(PK, prior, new, **kw)
class NoTxn:
    def __init__(self, i): self._i = i
    def get(self, k): return self._i.get(k)
    def put_if_absent(self, k, d): return self._i.put_if_absent(k, d)
    def put_if_match(self, k, d, e): return self._i.put_if_match(k, d, e)
    def list_prefix(self, p): return self._i.list_prefix(p)
def stores():
    d = tempfile.mkdtemp()
    return {"raw_memory": lambda: InMemoryObjectStore(), "wrapped_memory": lambda: SimulationStore(InMemoryObjectStore()),
            "raw_sqlite": lambda: DurableObjectStore(tempfile.mkdtemp(dir=d) + "/s.db"), "wrapped_sqlite": lambda: SimulationStore(DurableObjectStore(tempfile.mkdtemp(dir=d) + "/s.db"))}
def mk(store, w="w1"):
    j = ObjectStoreJournal(store, "ns", w); j.acquire_epoch(); store.put_if_absent(PK, b"P0"); store.put_if_absent(MK, b"M"); return j
def delete_key(store, key):
    inner = getattr(store, "_i", store); pre = "SIMULATION/" if inner is not store else ""
    if hasattr(inner, "_c"): inner._c.execute("DELETE FROM kv WHERE key=?", (pre + key,))
    else: inner._d.pop(pre + key, None)
def raw_keys(store):
    inner = getattr(store, "_i", store)
    return dict(inner._d) if hasattr(inner, "_d") else None
class Matrix(unittest.TestCase):
    def test_1_the_four_store_shapes_commit_and_a_store_without_a_transaction_holds(self):
        for name, make in stores().items():
            st = make(); j = mk(st); h = j.head(); rec, how = j.append_atomic(h, "K", {"a": 1}, PR(b"P1", expect={MK: b"M"}, creates=[("sim/proof/w/1", b"1")])); self.assertEqual(how, "WON", name)
            self.assertEqual((j.head().seq, st.get(PK)[0], st.get("sim/proof/w/1")[0]), (1, b"P1", b"1"), name)
        inner = InMemoryObjectStore(); ns = NoTxn(inner); j = mk(ns); before = dict(inner._d)
        with self.assertRaises(Refusal) as c: j.append_atomic(j.head(), "K", {"a": 1}, PR(b"P1"))
        self.assertEqual(c.exception.code, "STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD"); self.assertEqual(dict(inner._d), before)
    def test_2_the_simulation_prefix_carries_the_checks_and_the_writes_and_a_wrapped_non_transactional_inner_holds(self):
        inner = InMemoryObjectStore(); st = SimulationStore(inner); j = mk(st)
        try: how = j.append_atomic(j.head(), "K", {"a": 1}, PR(b"P1"))[1]
        except Exception as e: how = "RAISED_" + type(e).__name__
        self.assertEqual(how, "WON", "the SIM-prefixed store commits the strict atomic append")
        self.assertTrue(inner._d and all(k.startswith("SIMULATION/") for k in inner._d), "every key, including the proof and the head, is physically under the SIM prefix")
        self.assertIsNone(inner.get(PK)); self.assertEqual(inner.get("SIMULATION/" + PK)[0], b"P1")
        class Plain(InMemoryObjectStore): TRANSACTIONAL = False
        from stage_a.storage.authority_class import approve_test_adapter; approve_test_adapter(Plain)
        p = Plain(); ws = SimulationStore(p); jj = mk(ws); jj_before = dict(p._d)
        with self.assertRaises(Refusal) as c: jj.append_atomic(jj.head(), "K", {"a": 1}, PR(b"P1"))
        self.assertEqual(c.exception.code, "STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD"); self.assertEqual(dict(p._d), jj_before)
        with self.assertRaises(Refusal) as c2: ws.txn([], [("k", b"v")])      # the wrapper's OWN guard: an inner that has a txn method but is not TRANSACTIONAL
        self.assertEqual(c2.exception.code, "STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD"); self.assertEqual(dict(p._d), jj_before)
class Reproduced(unittest.TestCase):
    def test_3_a_stale_prior_generation_cannot_win_after_the_proof_was_replaced_before_entry(self):
        for name, make in stores().items():
            st = make(); j = mk(st); h = j.head(); st.put_if_match(PK, b"P2", st.get(PK)[1]); before = (j.head(), st.get(PK))      # P0 replaced by P2 BEFORE entry
            with self.assertRaises(Refusal) as c: j.append_atomic(h, "K", {"a": 1}, PR(b"P1", prior=b"P1"))      # an attempt derived from a stale P1
            self.assertEqual(c.exception.code, "TIME_PROOF_GENERATION_MOVED_RETRY", name); self.assertEqual((j.head(), st.get(PK)), before, name)
            with self.assertRaises(Refusal): j.append_atomic(h, "K", {"a": 1}, PR(b"P3", prior=b"P0"))      # P1 -> P0 style: the older generation is refused too
            self.assertEqual(j.head(), before[0], name)
    def test_4_the_proof_and_witness_keys_must_be_distinct_typed_keys_never_a_journal_key(self):
        st = InMemoryObjectStore(); j = mk(st); h = j.head()
        for key in (head_key("ns"), "head/other", journal_key("ns", 1, "a" * 64)):
            before = dict(st._d)
            with self.assertRaises(Refusal) as c: j.append_atomic(h, "K", {"a": 1}, TxnProof(key, st.get(key)[0] if st.get(key) else b"x", b"NEW"))
            self.assertEqual(c.exception.code, "TXN_PROOF_KEY_IS_A_JOURNAL_KEY_HELD", key); self.assertEqual(dict(st._d), before, key)
        with self.assertRaises(Refusal) as c: TxnProof(PK, b"P0", b"P1", expect={PK: b"P0"})
        self.assertEqual(c.exception.code, "TXN_PROOF_KEYS_NOT_DISTINCT_HELD")
        with self.assertRaises(Refusal): TxnProof(PK, b"P0", b"P0").new_generation(None)      # a generation must change
        with self.assertRaises(Refusal): TxnProof(PK, "P0", b"P1")      # typed bytes only
    def test_5_a_malformed_second_write_leaves_the_first_unapplied_on_every_store_and_frozen_writes_cannot_change(self):
        for name, make in stores().items():
            st = make(); st.put_if_absent("a", b"1"); before = {k: st.get(k) for k in ("a", "b", "c")}
            for bad in (None, "str", 5, object()):
                with self.assertRaises(Refusal) as c: st.txn([("a", st.get("a")[1])], [("b", b"ok"), ("c", bad)])
                self.assertEqual(c.exception.code, "TXN_WRITE_VALUE_NOT_BYTES_HELD", name)
                self.assertEqual({k: st.get(k) for k in ("a", "b", "c")}, before, "%s: nothing applied for %r" % (name, bad))
            for checks, writes, code in (([("a", True)], [("b", b"x")], "TXN_CHECK_MALFORMED_HELD"), ([("a", 0)], [("b", b"x")], "TXN_CHECK_MALFORMED_HELD"), ([], [("b", b"x"), ("b", b"y")], "TXN_DUPLICATE_WRITE_KEY_HELD"), ([("a", None), ("a", None)], [("b", b"x")], "TXN_DUPLICATE_CHECK_KEY_HELD"), ([], [], "TXN_NO_WRITES_HELD")):
                with self.assertRaises(Refusal) as c: st.txn(checks, writes)
                self.assertEqual(c.exception.code, code, name)
        ba = bytearray(b"v"); c2, w2 = prepare([], [("k", ba)]); ba[0] = 0; self.assertEqual(w2[0][1], b"v", "a prepared write is an immutable copy")
class Faults(unittest.TestCase):
    def test_6_etag_marker_aba_rollback_dropped_write_and_lost_ack_on_every_store(self):
        for name, make in stores().items():
            for what in ("marker_replaced", "proof_rolled_back", "head_aba", "marker_deleted"):
                st = make(); j = mk(st); h = j.head(); real = st.txn
                def sneaky(checks, writes, st=st, real=real, what=what):
                    if what == "marker_replaced": st.put_if_match(MK, b"M", st.get(MK)[1])      # identical bytes, new etag
                    elif what == "proof_rolled_back": st.put_if_match(PK, b"P0", st.get(PK)[1])      # same bytes, a different version
                    elif what == "head_aba": hk_ = head_key("ns"); cur = st.get(hk_); st.put_if_match(hk_, cur[0], cur[1])
                    else: delete_key(st, MK)
                    return real(checks, writes)
                st.txn = sneaky
                with self.assertRaises((HeadMismatch, Refusal)): j.append_atomic(h, "K", {"a": 1}, PR(b"P1", expect={MK: b"M"}))
                st.txn = real
                self.assertEqual(j.head(), h, (name, what)); self.assertEqual(st.get(PK)[0], b"P0", (name, what)); self.assertEqual(j.read_from(1), [], (name, what))
            st = make(); j = mk(st); h = j.head(); inner = getattr(st, "_i", st); inner.drop_next_write = True
            with self.assertRaises(UnknownCommit): j.append_atomic(h, "K", {"a": 1}, PR(b"P1"))
            self.assertEqual((j.head(), st.get(PK)[0]), (h, b"P0"), name)
            inner.lose_ack_on_next_write = True
            try: rec, how = j.append_atomic(h, "K", {"a": 1}, PR(b"P1"))
            except UnknownCommit: how = "RAISED_UNKNOWN_COMMIT"      # R124: an unread lost acknowledgement is an ASSERTION failure here, never a crash
            self.assertEqual((how, j.head().seq, st.get(PK)[0]), ("OBSERVED", 1, b"P1"), name)
    def test_7_a_lost_acknowledgement_is_read_back_from_the_chain_even_after_a_later_winner(self):
        for name, make in stores().items():
            st = make(); j = mk(st); h = j.head(); inner = getattr(st, "_i", st); real = st.txn
            def lose_then_later_winner(checks, writes, st=st, real=real, j=j, name=name):
                ok = real(checks, writes)      # our commit LANDS ...
                st.txn = real
                j.append_atomic(j.head(), "K2", {"later": 1}, TxnProof(PK, st.get(PK)[0], b"P2"))      # ... a later winner moves the head AND the proof ...
                raise UnknownCommit("ack lost")      # ... and only then do we hear nothing
            st.txn = lose_then_later_winner
            try: rec, how = j.append_atomic(h, "K", {"a": 1}, PR(b"P1", creates=[("sim/proof/w/1", b"1")]))
            except UnknownCommit: how = "RAISED_UNKNOWN_COMMIT"
            self.assertEqual(how, "OBSERVED", name); self.assertEqual(j.head().seq, 2, name); self.assertEqual(st.get(PK)[0], b"P2", name)
            self.assertEqual([r.kind for r in j.read_from(1)], ["K", "K2"], name)      # exactly one copy of our record; no blind reissue
    def test_8_takeover_epochs_2_3_4_fence_older_writers_on_sqlite_and_nothing_is_written(self):
        for name in ("raw_sqlite", "wrapped_sqlite"):
            st = stores()[name](); js = [mk(st, "w1")]
            for n, w in ((2, "w2"), (3, "w3"), (4, "w4")):
                jn = ObjectStoreJournal(st, "ns", w); self.assertEqual(jn.acquire_epoch(), n); js.append(jn)
                for old in js[:-1]:
                    before = {k: st.get(k) for k in (PK, head_key("ns"))}
                    with self.assertRaises(StaleFence): old.append_atomic(old.head(), "K", {"w": n}, PR(b"STALE"))
                    self.assertEqual({k: st.get(k) for k in (PK, head_key("ns"))}, before, (name, n))
            rec, how = js[-1].append_atomic(js[-1].head(), "K", {"w": 4}, PR(b"P4")); self.assertEqual(how, "WON")
WORKER = r'''
import os, sys, json
sys.path.insert(0, %r)
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.storage.authority_class import SimulationStore
from stage_a.storage.txn_contract import TxnProof
from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
from stage_a.errors import Refusal, StaleFence, UnknownCommit
from tracker_component.journal_port import HeadMismatch
path, epoch, tag, seq, hh = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
st = SimulationStore(DurableObjectStore(path)); j = ObjectStoreJournal(st, "ns", "w1"); j._epoch = epoch
from tracker_component.journal_port import Head
h = Head(seq, hh)
try: rec, how = j.append_atomic(h, "K", {"t": tag}, TxnProof("sim/proof/state", b"P0", tag.encode()))
except (HeadMismatch, Refusal, StaleFence) as e: print(json.dumps({"tag": tag, "out": type(e).__name__ + ":" + str(getattr(e, "code", ""))})); sys.exit(0)
print(json.dumps({"tag": tag, "out": how}))
''' % ROOT
class OsProcesses(unittest.TestCase):
    def test_9_simultaneous_os_processes_on_one_head_exactly_one_wins_and_the_proof_names_the_winner(self):
        d = tempfile.mkdtemp(); path = d + "/s.db"; st = SimulationStore(DurableObjectStore(path)); j = mk(st); h = j.head(); script = os.path.join(d, "w.py"); open(script, "w").write(WORKER)
        env = dict(os.environ, PYTHONPATH=ROOT); ps = [subprocess.Popen([sys.executable, "-B", script, path, str(j.epoch), "p%d" % i, str(h.seq), h.hash], stdout=subprocess.PIPE, env=env, text=True) for i in range(4)]
        outs = [json.loads(p.communicate()[0] or "{}") for p in ps]
        won = [o["tag"] for o in outs if o.get("out") == "WON"]; self.assertEqual(len(won), 1, outs)
        self.assertEqual(st.get(PK)[0], won[0].encode()); self.assertEqual(j.head().seq, 1)
        self.assertEqual(json.loads(j.read_from(1)[0].body_json)["t"], won[0], "the record, the proof and the head all name the same winner")
if __name__ == "__main__": unittest.main()
