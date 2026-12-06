"""R56 s29: journaled-value type boundaries outside the Gateway / final-store keys.
Sites: storage.keys.journal_key (seq/hash), ObjectStoreJournal._read_head_doc (a bare `assert` that `python -O` strips; bool seq/epoch),
ops.workers.check_identity_capabilities (bool break-glass expiry). Synthetic evidence only: nothing here qualifies a provider or confers authority."""
import json, subprocess, sys, unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.storage.keys import journal_key, head_key
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.ops.workers import check_identity_capabilities
from tracker_component.journal_port import GENESIS_HASH

H = "ab" * 32

def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    return None

class StrSub(str): pass
class IntSub(int): pass

class JournalKey(unittest.TestCase):
    def test_normal_caller_values_still_produce_the_same_key(self):
        self.assertEqual(journal_key("ns", 1, H), "journal/ns/00000000000000000001/" + H)
        self.assertEqual(journal_key("ns", 7, GENESIS_HASH), "journal/ns/00000000000000000007/" + GENESIS_HASH)
    def test_bool_and_int_subclass_seq_refused(self):
        for s in (True, IntSub(1), 0, -1, 1.0, "1", None): self.assertEqual(code(journal_key, "ns", s, H), "BAD_JOURNAL_KEY", repr(s))
    def test_hash_must_be_exact_lowercase_hex_str_of_64(self):
        for h in ("/" * 64, ("a/" * 32), "A" * 64, "g" * 64, ["a"] * 64, ("a",) * 64, StrSub(H), None, 5, b"a" * 64, "a" * 63, "a" * 65):
            self.assertEqual(code(journal_key, "ns", 1, h), "BAD_JOURNAL_KEY", repr(h))

def _journal_with_head(raw):
    st = SimulationStore(InMemoryObjectStore()); j = ObjectStoreJournal(st, "ns", "w")
    st.put_if_absent(head_key("ns"), raw); return j

class HeadDoc(unittest.TestCase):
    def test_wellformed_head_reads(self):
        j = _journal_with_head(json.dumps({"seq": 0, "hash": GENESIS_HASH, "epoch": 1}).encode()); self.assertEqual((j.head().seq, j.epoch_is_current()), (0, False))
    def test_malformed_head_docs_fail_closed(self):
        bad = [{"seq": True, "hash": GENESIS_HASH, "epoch": 1}, {"seq": 0, "hash": GENESIS_HASH, "epoch": True},
               {"seq": -1, "hash": GENESIS_HASH, "epoch": 1}, {"seq": 0, "hash": GENESIS_HASH, "epoch": 0},
               {"seq": 0, "hash": "short", "epoch": 1}, {"seq": 0, "hash": "/" * 64, "epoch": 1}, {"seq": 0, "hash": GENESIS_HASH}, {"seq": 0, "hash": GENESIS_HASH, "epoch": 1, "x": 1}]
        for d in bad:
            j = _journal_with_head(json.dumps(d).encode())
            with self.assertRaises(IntegrityFailure, msg=repr(d)): j.head()
        for raw in (b"[]", b"5", b"null", b"\xff"):
            with self.assertRaises(IntegrityFailure, msg=repr(raw)): _journal_with_head(raw).head()
    def test_the_check_survives_python_O(self):
        """`assert` is stripped under -O: the same malformed doc must still be refused there."""
        prog = ("import json\nfrom stage_a.errors import IntegrityFailure\nfrom stage_a.storage.keys import head_key\n"
                "from stage_a.storage.object_store import InMemoryObjectStore\nfrom stage_a.storage.authority_class import SimulationStore\n"
                "from stage_a.coordination.object_store_journal import ObjectStoreJournal\n"
                "st=SimulationStore(InMemoryObjectStore()); j=ObjectStoreJournal(st,'ns','w'); st.put_if_absent(head_key('ns'), json.dumps({'seq':True,'hash':'0'*64,'epoch':1}).encode())\n"
                "try:\n    j.head(); print('ACCEPTED')\nexcept IntegrityFailure: print('REFUSED')\n")
        out = subprocess.run([sys.executable, "-O", "-c", prog], capture_output=True, text=True, cwd=".").stdout.strip()
        self.assertEqual(out, "REFUSED")

class BreakGlass(unittest.TestCase):
    def test_bool_and_subclass_expiry_is_malformed_not_a_grant(self):
        for e in (True, IntSub(5), 5.0, "5", None):
            self.assertEqual(code(check_identity_capabilities, {}, [("i", "verify", e, "auth", "log")], 0), "BREAK_GLASS_MALFORMED", repr(e))
    def test_int_expiry_still_works_and_expires(self):
        self.assertIsNone(check_identity_capabilities({}, [("i", "verify", 5, "auth", "log")], 0))
        self.assertEqual(code(check_identity_capabilities, {}, [("i", "verify", 5, "auth", "log")], 5), "BREAK_GLASS_EXPIRED")

# ---- canonical encoders: the value checked must be the value serialized --------------------------------------------------------------------
from tracker_component.canonical import canonical_json, CanonicalError
from stage_a.storage.byte_primitives import canonical_bytes

class FlipDict(dict):
    n = 0
    def items(self):
        FlipDict.n += 1
        return iter([("a", 1)] if FlipDict.n % 2 else [("a", 2), ("b", float("nan"))])
class FlipList(list):
    n = 0
    def __iter__(self):
        FlipList.n += 1
        return iter([1] if FlipList.n % 2 else [float("nan")])
class StrS(str): pass
class IntS(int): pass

class CanonicalExactTypes(unittest.TestCase):
    ENC = (("canonical_json", canonical_json, CanonicalError), ("canonical_bytes", canonical_bytes, ValueError))
    def test_plain_values_unchanged(self):
        v = {"b": [1, "x", None, True, {"c": (2, 3)}], "a": -5}
        self.assertEqual(canonical_json(v), '{"a":-5,"b":[1,"x",null,true,{"c":[2,3]}]}'); self.assertEqual(canonical_bytes(v), canonical_json(v).encode("ascii"))
    def test_stateful_subclasses_cannot_smuggle_a_float_past_the_check(self):
        for name, f, exc in self.ENC:
            for mk in (lambda: FlipDict(a=1), lambda: FlipList([1])):
                FlipDict.n = FlipList.n = 0
                with self.assertRaises(exc, msg=name): f(mk())
                FlipDict.n = FlipList.n = 0
                with self.assertRaises(exc, msg=name): f({"k": [mk()]})
    def test_str_int_dict_key_subclasses_refused(self):
        for name, f, exc in self.ENC:
            for v in (StrS("x"), IntS(3), {StrS("k"): 1}, {"k": StrS("x")}):
                with self.assertRaises(exc, msg="%s %r" % (name, v)): f(v)

class SubclassPackageStillRefusedWithAReport(unittest.TestCase):
    def test_plain_package_hashes_and_a_subclass_package_gets_the_non_hex_sentinel(self):
        import dataclasses
        from stage_a.tracker.quant_intake_adapter import PACKAGE_HASH_NOT_CANONICAL, _package_hash_or_sentinel
        from .fixtures import package
        class D(dict): pass
        p = package(); self.assertEqual(len(_package_hash_or_sentinel(p)), 64)
        q = dataclasses.replace(p, request_record=D(p.request_record or {"a": "b"}))
        self.assertEqual(_package_hash_or_sentinel(q), PACKAGE_HASH_NOT_CANONICAL); self.assertNotEqual(len(PACKAGE_HASH_NOT_CANONICAL), 64)
        with self.assertRaises(ValueError): q.content_hash()
