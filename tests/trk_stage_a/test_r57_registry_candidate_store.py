"""Candidate evidence store (isolated namespace) over InMemoryObjectStore AND FileObjectStore: content addressing, idempotency, conflicts, first-writer pointer, restart, corruption, orphans,
unknown-commit retry. It writes no C/N authority journal and consumes nothing (the adapters hold only candidate-namespace keys)."""
import dataclasses, tempfile, unittest
from stage_a.storage.file_object_store import FileObjectStore
from stage_a.storage.object_store import InMemoryObjectStore, UnknownCommit
from stage_a.tracker.registry_candidate_synthetic import objects as O
from stage_a.tracker.registry_candidate_synthetic import checkers as K
from stage_a.tracker.registry_candidate_synthetic.store import CandidateEvidenceStore, NAMESPACE, StoreError
from tests.trk_stage_a.r57_candidate_fixtures import *

class StoreContract:
    def make_backend(self): raise NotImplementedError
    def reopen(self, backend): return backend
    def setUp(self):
        self.be = self.make_backend(); self.st = CandidateEvidenceStore(self.be); self.c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); self.oe = opev(self.c)
    def keys(self): return self.be.list_prefix("")
    def code(self, f):
        with self.assertRaises(StoreError) as c: f()
        return c.exception.code
    def test_every_key_lives_under_the_isolated_namespace(self):
        self.st.put_entry_preimage(ENTRY.encode()); self.st.put_operation_evidence(self.oe.encode()); self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest)
        ks = self.keys(); self.assertEqual(len(ks), 4); self.assertTrue(all(k.startswith(NAMESPACE) for k in ks))
        for kind in ("entry-preimage/", "operation-evidence/", "attempt-evidence/", "s2-evidence/"): self.assertTrue(any(k.startswith(NAMESPACE + kind) for k in ks), kind)
        self.assertEqual({k.split("/", 2)[1] for k in ks}, {"entry-preimage", "operation-evidence", "attempt-evidence", "s2-evidence"})
    def test_keys_equal_the_independent_golden_keys(self):
        self.st.put_entry_preimage(ENTRY.encode()); self.st.put_operation_evidence(self.oe.encode()); self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest)
        self.assertEqual(sorted(k[len(NAMESPACE):] for k in self.keys()), sorted(GOLDEN["keys"].values()))
    def test_same_content_is_idempotent_and_writes_once(self):
        self.assertEqual(self.st.put_entry_preimage(ENTRY.encode()), "CREATED"); n = self.st.writes
        self.assertEqual(self.st.put_entry_preimage(ENTRY.encode()), "IDEMPOTENT"); self.assertEqual(self.st.writes, n)
        self.assertEqual(self.st.put_operation_evidence(self.oe.encode()), "CREATED"); self.assertEqual(self.st.put_operation_evidence(self.oe.encode()), "IDEMPOTENT")     # X-05
        self.assertEqual(self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()), "CREATED"); self.assertEqual(self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()), "IDEMPOTENT")
    def test_content_key_mismatch_is_refused_on_write_and_nothing_lands(self):
        raw = ENTRY.encode(); be = self.be
        self.assertEqual(self.code(lambda: self.st._put_content("entry-preimage", "00" * 32, raw, O.EntryPreimage.decode)), "KEY_CONTENT_MISMATCH"); self.assertEqual(self.keys(), [])
        self.assertEqual(self.code(lambda: self.st.put_s2_evidence(H("another-binding"), self.c["evo"].encode())), "KEY_CONTENT_MISMATCH"); self.assertEqual(self.keys(), [])     # V-10: key without the operation binding digest
    def test_malformed_content_is_refused_before_any_write(self):
        for f in (lambda: self.st.put_entry_preimage(b"junk"), lambda: self.st.put_operation_evidence(b"junk"), lambda: self.st.put_s2_evidence(self.c["obd"], b"junk")):
            with self.assertRaises(Exception): f()
        self.assertEqual(self.keys(), [])
    def test_different_content_under_the_same_s2_key_is_a_conflict(self):                                         # X-04 / V-04 spirit: first writer wins, no overwrite
        self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); other = dataclasses.replace(self.c["evo"], report_companion_digest=H("different")).encode()
        self.assertEqual(self.code(lambda: self.st.put_s2_evidence(self.c["obd"], other)), "CONFLICT_DIFFERENT_CONTENT"); self.assertEqual(self.st.get_s2_evidence(self.c["obd"]), self.c["evo"].encode())
    def test_reads_round_trip_and_refuse_missing(self):
        self.assertEqual(self.code(lambda: self.st.get_entry_preimage(ENTRY.binding_hash.hex())), "MISSING"); self.assertEqual(self.code(lambda: self.st.get_operation_evidence("00" * 32)), "MISSING"); self.assertEqual(self.code(lambda: self.st.get_s2_evidence(H("x"))), "MISSING")
        self.st.put_entry_preimage(ENTRY.encode()); self.assertEqual(self.st.get_entry_preimage(ENTRY.binding_hash.hex()), ENTRY.encode())
    def test_V03_corrupted_or_deleted_objects_are_refused_on_read(self):                                           # V-03 (store level; FREEZE_UNAVAILABLE is the held effect code)
        self.st.put_operation_evidence(self.oe.encode()); k = NAMESPACE + "operation-evidence/" + self.oe.evidence_digest.hex(); good = self.be.get(k)
        self.assertTrue(self.be.put_if_match(k, self.oe.encode()[:-1] + b"\x00", good[1]) if hasattr(self.be, "put_if_match") else False)
        self.assertEqual(self.code(lambda: self.st.get_operation_evidence(self.oe.evidence_digest.hex())), "CORRUPT")
        self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); k2 = NAMESPACE + "s2-evidence/" + self.c["obd"].hex(); e2 = self.be.get(k2)[1]
        self.be.put_if_match(k2, b"not-an-evidence-object", e2); self.assertEqual(self.code(lambda: self.st.get_s2_evidence(self.c["obd"])), "CORRUPT")
        other = dataclasses.replace(self.c["evo"], operation_binding_digest=H("swapped")).encode(); self.be.put_if_match(k2, other, e2 + 1); self.assertEqual(self.code(lambda: self.st.get_s2_evidence(self.c["obd"])), "CORRUPT")
    def test_a_trace_over_corrupted_stored_evidence_cannot_pass(self):
        self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); k2 = NAMESPACE + "s2-evidence/" + self.c["obd"].hex(); e2 = self.be.get(k2)[1]
        forged = dataclasses.replace(self.c["evo"], result_bytes=O.encode_result(UNAUTH, slot())).encode(); self.be.put_if_match(k2, forged, e2)
        got = self.st.get_s2_evidence(self.c["obd"]); r = K.trace_b(**b_inputs(self.c, s2_evidence_bytes=got)); self.assertEqual(r.consistency, "FAIL")
    def test_V05_F04_first_pointer_wins_and_a_second_digest_is_refused(self):                                      # V-05, F-04
        w, created = self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest); self.assertEqual((w, created), (self.oe.evidence_digest, True))
        w2, created2 = self.st.freeze_attempt_pointer("BLD-1", H("a-second-digest")); self.assertEqual((w2, created2), (self.oe.evidence_digest, False)); self.assertEqual(self.st.read_attempt_pointer("BLD-1"), self.oe.evidence_digest)
        self.assertEqual(self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest), (self.oe.evidence_digest, False))
    def test_pointer_bounds_and_corruption(self):
        self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer("BLD-1", b"short")), "MALFORMED_HASH256"); self.assertIsNone(self.st.read_attempt_pointer("BLD-9"))
        k = NAMESPACE + "attempt-evidence/BLD-2"; self.be.put_if_absent(k, b"xx"); self.assertEqual(self.code(lambda: self.st.read_attempt_pointer("BLD-2")), "CORRUPT"); self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer("BLD-2", H("x"))), "CORRUPT")
    def test_V01_V02_a_rebuilt_package_gets_new_evidence_but_the_frozen_pointer_keeps_the_first(self):             # V-01, V-02 (store level)
        first = self.oe; rebuilt = opev(self.c, report_hash=H("report-one-second-later"))
        self.assertNotEqual(first.evidence_digest, rebuilt.evidence_digest); self.st.put_operation_evidence(first.encode()); self.st.freeze_attempt_pointer("BLD-1", first.evidence_digest)
        self.st.put_operation_evidence(rebuilt.encode()); winner, created = self.st.freeze_attempt_pointer("BLD-1", rebuilt.evidence_digest); self.assertFalse(created); self.assertEqual(winner, first.evidence_digest)
        r = K.trace_b(**b_inputs(self.c, operation_evidence_bytes=rebuilt.encode(), frozen_pointer_value=winner)); self.assertEqual((r.consistency, r.code), ("FAIL", "FROZEN_POINTER_MISMATCH"))   # a changed frozen input never verifies against the frozen pointer
    def test_F01_orphans_are_inert_and_a_fresh_freeze_still_has_one_winner(self):                                 # F-01
        self.st.put_operation_evidence(self.oe.encode()); orphan = opev(self.c, pins_digest=H("orphan-pins")); self.st.put_operation_evidence(orphan.encode())
        self.assertEqual(len(self.st.orphans({self.oe.evidence_digest})), 1); self.assertIsNone(self.st.read_attempt_pointer("BLD-1"))
        w, created = self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest); self.assertTrue(created); self.assertEqual(self.st.orphans({w}), [NAMESPACE + "operation-evidence/" + orphan.evidence_digest.hex()])
    def test_F02_restart_uses_frozen_bytes_or_reports_unavailable(self):                                          # F-02
        self.st.put_operation_evidence(self.oe.encode()); self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest)
        st2 = CandidateEvidenceStore(self.reopen(self.be)); ptr = st2.read_attempt_pointer("BLD-1")
        r = K.trace_b(**b_inputs(self.c, s2_evidence_bytes=st2.get_s2_evidence(self.c["obd"]), operation_evidence_bytes=st2.get_operation_evidence(ptr.hex()), frozen_pointer_value=ptr)); self.assertTrue(r.ok)
        st3 = CandidateEvidenceStore(self.reopen(self.make_backend())); self.assertIsNone(st3.read_attempt_pointer("BLD-1"))                       # a fresh backend has nothing: absent = hold, never a recompute
        self.assertEqual(self.code(lambda: st3.get_operation_evidence(ptr.hex())), "MISSING")
    def test_F05_delayed_original_versus_retry_one_outcome(self):                                                  # F-05
        retry = opev(self.c, materialization_hash=H("retry-materialization"))
        a = self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest); b = self.st.freeze_attempt_pointer("BLD-1", retry.evidence_digest); c2 = self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest)
        self.assertEqual([a[1], b[1], c2[1]], [True, False, False]); self.assertEqual({a[0], b[0], c2[0]}, {self.oe.evidence_digest}); self.assertNotEqual(retry.evidence_digest, b[0])         # the loser sees a differing digest (OP_ID_CONFLICT class)
    def test_V04_X04_two_operations_same_identity_share_the_stable_objects_but_not_the_operation_evidence(self):         # V-04, X-04 (candidate part)
        b2 = dataclasses.replace(BINDING, operation_id=b"OP-2", request_id=b"REQ-2", build_id=b"BLD-2"); c2 = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); c2 = dict(c2, obd=b2.digest)
        self.assertEqual(c2["rd"], self.c["rd"]); self.assertEqual(ENTRY.binding_hash, ENTRY.binding_hash); self.assertNotEqual(b2.digest, BINDING.digest)             # same stable result_digest, same entry-preimage key
        e1, e2 = opev(self.c), opev(c2, operation_binding_digest=b2.digest); self.assertNotEqual(e1.evidence_digest, e2.evidence_digest)
        self.assertEqual(self.st.put_entry_preimage(ENTRY.encode()), "CREATED"); self.assertEqual(self.st.put_entry_preimage(ENTRY.encode()), "IDEMPOTENT")       # the shared object is only stable content
        self.assertEqual(self.st.put_operation_evidence(e1.encode()), "CREATED"); self.assertEqual(self.st.put_operation_evidence(e2.encode()), "CREATED")
        self.assertEqual(sum(1 for k in self.keys() if "/entry-preimage/" in k), 1); self.assertEqual(sum(1 for k in self.keys() if "/operation-evidence/" in k), 2)         # the official NEW refusal for the duplicate binding_hash is held (I-ATOM-1)
    def test_a_different_object_already_planted_at_a_content_key_is_a_conflict_never_idempotent(self):                 # found by the negative-control sweep
        k = NAMESPACE + "operation-evidence/" + self.oe.evidence_digest.hex(); self.assertTrue(self.be.put_if_absent(k, b"planted-different-bytes"))
        self.assertEqual(self.code(lambda: self.st.put_operation_evidence(self.oe.encode())), "CONFLICT_DIFFERENT_CONTENT"); self.assertEqual(self.be.get(k)[0], b"planted-different-bytes")      # nothing overwritten
        self.assertEqual(self.code(lambda: self.st.get_operation_evidence(self.oe.evidence_digest.hex())), "CORRUPT")
    def test_pointer_value_must_be_exact_hash256_bytes_on_write_and_on_read(self):                                  # review item 2 (store)
        for bad in ("x" * 32, bytearray(32), memoryview(bytes(32)), b"x" * 31, b"x" * 33, None, 7, [b"x" * 32]): self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer("BLD-1", bad)), "MALFORMED_HASH256", repr(bad))
        self.assertEqual(self.keys(), [])
        for n, planted in (("BLD-S", b"x" * 31), ("BLD-L", b"x" * 33), ("BLD-E", b"")):                                # malformed EXISTING pointers on the real adapters
            self.be.put_if_absent(NAMESPACE + "attempt-evidence/" + n, planted)
            self.assertEqual(self.code(lambda: self.st.read_attempt_pointer(n)), "CORRUPT"); self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer(n, H("x"))), "CORRUPT")
    def test_store_key_and_payload_types_are_validated_at_the_public_boundary(self):
        for bad in ("", "a/b", "a b", "x" * 257, b"BLD-1", None, 5, "bld\n"): 
            self.assertEqual(self.code(lambda: self.st.read_attempt_pointer(bad)), "MALFORMED_KEY", repr(bad)); self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer(bad, H("x"))), "MALFORMED_KEY", repr(bad))
        for bad in ("zz" * 32, "AB" * 32, "ab" * 31, b"ab" * 32, None, "ab" * 32 + "\n"):
            self.assertEqual(self.code(lambda: self.st.get_entry_preimage(bad)), "MALFORMED_KEY"); self.assertEqual(self.code(lambda: self.st.get_operation_evidence(bad)), "MALFORMED_KEY")
        for bad in (b"x" * 31, "x" * 32, None): self.assertEqual(self.code(lambda: self.st.get_s2_evidence(bad)), "MALFORMED_HASH256"); self.assertEqual(self.code(lambda: self.st.put_s2_evidence(bad, self.c["evo"].encode())), "MALFORMED_HASH256")
        for f in (self.st.put_entry_preimage, self.st.put_operation_evidence): 
            for bad in ("text", bytearray(b"x"), None, 5): self.assertEqual(self.code(lambda: f(bad)), "MALFORMED_TYPE")
        self.assertEqual(self.code(lambda: self.st.put_s2_evidence(self.c["obd"], bytearray(self.c["evo"].encode()))), "MALFORMED_TYPE"); self.assertEqual(self.keys(), [])
    def test_writes_counter_counts_only_created_objects(self):
        n = self.st.writes; self.st.put_entry_preimage(ENTRY.encode()); self.st.put_entry_preimage(ENTRY.encode()); self.st.freeze_attempt_pointer("B", H("a")); self.st.freeze_attempt_pointer("B", H("b")); self.assertEqual(self.st.writes, n + 2)

class InMemoryStore(StoreContract, unittest.TestCase):
    def make_backend(self): return InMemoryObjectStore()
    def setUp(self): StoreContract.setUp(self)
    def test_unknown_commit_with_a_lost_ack_is_retried_idempotently(self):
        self.be.lose_ack_on_next_write = True
        with self.assertRaises(UnknownCommit): self.st.put_operation_evidence(self.oe.encode())
        self.assertEqual(self.st.put_operation_evidence(self.oe.encode()), "IDEMPOTENT")
    def test_unknown_commit_with_a_dropped_write_is_retried_and_creates(self):
        self.be.drop_next_write = True
        with self.assertRaises(UnknownCommit): self.st.put_entry_preimage(ENTRY.encode())
        self.assertEqual(self.keys(), []); self.assertEqual(self.st.put_entry_preimage(ENTRY.encode()), "CREATED")
    def test_pointer_unknown_commit_then_readback_decides(self):
        self.be.lose_ack_on_next_write = True
        with self.assertRaises(UnknownCommit): self.st.freeze_attempt_pointer("BLD-1", self.oe.evidence_digest)
        self.assertEqual(self.st.read_attempt_pointer("BLD-1"), self.oe.evidence_digest); self.assertEqual(self.st.freeze_attempt_pointer("BLD-1", H("late")), (self.oe.evidence_digest, False))

class FileStore(StoreContract, unittest.TestCase):
    def make_backend(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); return FileObjectStore(d.name)
    def setUp(self): StoreContract.setUp(self)
    def reopen(self, backend): return FileObjectStore(backend._r)                                                     # a cold process: new adapter object over the same directory
    def test_files_are_confined_to_the_given_root(self):
        import os; self.st.put_entry_preimage(ENTRY.encode()); self.assertTrue(all(n.startswith("o_") or n == ".lock" for n in os.listdir(self.be._r)))

class _DuckBackend:
    """A duck-typed backend returning non-bytes values: the store must refuse them rather than read back a str."""
    def __init__(self): self.d = {}
    def get(self, k): return self.d.get(k)
    def put_if_absent(self, k, v):
        if k in self.d: return False
        self.d[k] = (v, 1); return True
    def list_prefix(self, p): return sorted(k for k in self.d if k.startswith(p))

class DuckTypedBackend(unittest.TestCase):
    def test_a_str_pointer_is_never_written_or_read_back(self):
        be = _DuckBackend(); st = CandidateEvidenceStore(be)
        with self.assertRaises(StoreError) as c: st.freeze_attempt_pointer("BLD-1", "x" * 32)
        self.assertEqual(c.exception.code, "MALFORMED_HASH256"); self.assertEqual(be.d, {})
        be.d[NAMESPACE + "attempt-evidence/BLD-1"] = ("x" * 32, 1)                                           # a pre-existing str value on a duck-typed adapter
        for f in (lambda: st.read_attempt_pointer("BLD-1"), lambda: st.freeze_attempt_pointer("BLD-1", H("y"))):
            with self.assertRaises(StoreError) as c: f()
            self.assertEqual(c.exception.code, "CORRUPT")
    def test_non_bytes_content_objects_read_as_corrupt(self):
        be = _DuckBackend(); st = CandidateEvidenceStore(be); be.d[NAMESPACE + "operation-evidence/" + "ab" * 32] = ("text", 1); be.d[NAMESPACE + "s2-evidence/" + "cd" * 32] = ("text", 1)
        with self.assertRaises(StoreError) as c: st.get_operation_evidence("ab" * 32)
        self.assertEqual(c.exception.code, "CORRUPT")
        with self.assertRaises(StoreError) as c: st.get_s2_evidence(bytes.fromhex("cd" * 32))
        self.assertEqual(c.exception.code, "CORRUPT")

if __name__ == "__main__": unittest.main()


class BuildIdKeyProfile(unittest.TestCase):
    """OperationBinding.build_id is bytes 1..256 (spec 9.7); the test adapter key is narrower (printable ASCII, no space, no "/"). Conversion is explicit and REFUSES; it never normalises."""
    def test_representable_ids_convert_exactly_and_the_rest_are_refused(self):
        from stage_a.tracker.registry_candidate_synthetic.store import build_id_key, StoreError
        self.assertEqual(build_id_key(b"BLD-1"), "BLD-1"); self.assertEqual(build_id_key(b"a" * 256), "a" * 256)
        for bad, code in ((b"", "MALFORMED_KEY"), (b"a" * 257, "MALFORMED_KEY"), ("BLD-1", "MALFORMED_KEY"), (b"a/b", "UNREPRESENTABLE_BUILD_ID"), (b"a b", "UNREPRESENTABLE_BUILD_ID"),
                          (b"\xff\x00", "UNREPRESENTABLE_BUILD_ID"), (b"a\nb", "UNREPRESENTABLE_BUILD_ID"), (b"caf\xc3\xa9", "UNREPRESENTABLE_BUILD_ID")):
            with self.assertRaises(StoreError) as cm: build_id_key(bad)
            self.assertEqual(cm.exception.code, code, bad)
    def test_two_distinct_build_ids_never_collide_through_conversion(self):
        from stage_a.tracker.registry_candidate_synthetic.store import build_id_key
        a, b = build_id_key(b"BLD-1"), build_id_key(b"BLD-2"); self.assertNotEqual(a, b)
