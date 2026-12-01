"""R56: OPTIONAL SUPPLIED expected-commit readback on DurableFinalResolutionStore (final-resolution deletion). Held/unsupplied scopes: no real issuer-lineage supplier, no global sentinel."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import durable_final_store as D, v038 as V, response_issue as RI
from stage_a.storage.object_store import InMemoryObjectStore as M
def ident(tag="T1"): return V.FinalResolutionIdentity(**{f.name: (tag if f.name != "consumer_id" else "ML") for f in __import__("dataclasses").fields(V.FinalResolutionIdentity)})
class T(unittest.TestCase):
    def test_port_semantics_and_legacy(self):
        calls = []
        for exp, code in ((lambda r, i: True, "FINAL_RESOLUTION_COMMITTED_RECORD_MISSING"), (lambda r, i: None, "FINAL_RESOLUTION_EXPECTED_COMMIT_HELD"), (lambda r, i: "yes", "FINAL_RESOLUTION_EXPECTED_COMMIT_HELD"), (lambda r, i: (_ for _ in ()).throw(RuntimeError()), "FINAL_RESOLUTION_EXPECTED_COMMIT_HELD")):
            s = D.DurableFinalResolutionStore(M(), expected_commit=exp)
            with self.assertRaises(Refusal) as e: s.resolve("r1", ident(), lambda: calls.append(1) or "X")
            self.assertEqual((e.exception.code, calls, s.evaluations), (code, [], 0))                      # refused BEFORE evaluation; nothing stored
        raw = M(); s = D.DurableFinalResolutionStore(raw, expected_commit=lambda r, i: False); self.assertEqual(s.evaluations, 0)
        with self.assertRaises(Refusal) as e: D.DurableFinalResolutionStore(raw, expected_commit=3)
        self.assertEqual(e.exception.code, "FINAL_RESOLUTION_EXPECTED_COMMIT_PORT_INVALID")
        l = D.DurableFinalResolutionStore(M()); self.assertEqual(l._expected, None)                        # legacy: no port, unchanged
    def test_issued_sub_request_ids_reads_the_existing_records_and_never_returns_empty_for_a_corrupt_one(self):
        raw = M(); self.assertEqual(RI.issued_sub_request_ids(raw), frozenset())
        raw.put_if_absent("issue/package/q", b'{"sub_ids":[["a","b","ml-1"]]}'); self.assertEqual(RI.issued_sub_request_ids(raw), {"ml-1"})
        raw.put_if_absent("issue/package/z", b"{bad"); 
        with self.assertRaises(Refusal) as e: RI.issued_sub_request_ids(raw)
        self.assertEqual(e.exception.code, "DURABLE_ISSUE_RECORD_CORRUPT")
if __name__ == "__main__": unittest.main()
