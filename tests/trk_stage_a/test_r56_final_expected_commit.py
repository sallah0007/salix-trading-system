"""R56: OPTIONAL SUPPLIED expected-commit readback on DurableFinalResolutionStore (final-resolution deletion). Held/unsupplied scopes: no real issuer-lineage supplier, no global sentinel."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import durable_final_store as D, v038 as V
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
    def _issued(self):
        from . import test_boundaries as TB
        from .test_r56_response_issue import registry, manifest, issuer, K
        from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
        g = TB._gw(); g.final_store = FinalResolutionStore(); reg = registry(); g.request_manifests = reg; reg.register("rq1", manifest()); w = FI("FW", "M1", "XAUUSD", "W1")
        b = g.resolve_window("rq1", w, TB._entry(), TB.I, TB.I, 3, 10, TB._health()); raw = M(); iss = issuer(g, reg, durable=raw); iss.issue("rq1", {K: "rq1"}, query_asof=15)
        return iss, raw, w, b, raw.get("issue/package/rq1")[0]
    def test_issued_sub_request_ids_validates_the_real_issuer_record_and_a_malformed_one_is_never_an_absence(self):
        import json
        iss, raw, w, b, good = self._issued(); self.assertEqual(iss.issued_sub_request_ids(), {"rq1"})                          # genuine issued record positive
        fresh = M(); fi = type(iss)(**{**{k: getattr(iss, a) for k, a in (("gateway", "_g"), ("registry", "_r"), ("hasher", "_h"), ("content_of", "_c"), ("successor_of", "_s"), ("formula_identity_of", "_fid"), ("resolver_policy", "_rp"), ("label_access_classes", "_la"), ("missingness_behaviors", "_mb"))}, "durable": fresh})
        self.assertEqual(fi.issued_sub_request_ids(), frozenset())                                                              # genuinely empty namespace = fresh, not an error
        d = json.loads(good)
        def put(rec, keep_check=True, key="issue/package/rq1"):
            c = M(); rec = dict(rec); c.put_if_absent(key, json.dumps(rec, sort_keys=True, separators=(",", ":")).encode()); fi._dur = c; return c
        def code_of():
            try: fi.issued_sub_request_ids(); return None
            except Refusal as e: return e.code
        for name, mut in (("empty_sub_ids", lambda r: dict(r, sub_ids=[])), ("null_sub_id", lambda r: dict(r, sub_ids=[[r["sub_ids"][0][0], r["sub_ids"][0][1], None]])), ("null_version", lambda r: dict(r, sub_ids=[[r["sub_ids"][0][0], None, "rq1"]])), ("foreign_sub_id_stale_check", lambda r: dict(r, sub_ids=[[r["sub_ids"][0][0], r["sub_ids"][0][1], "other"]])),
                          ("wrong_request_id", lambda r: dict(r, request_id="rqX")), ("stale_check", lambda r: dict(r, check="0" * 64)), ("missing_check", lambda r: {k: v for k, v in r.items() if k != "check"}), ("not_a_list", lambda r: dict(r, sub_ids="rq1"))):
            put(mut(d)); self.assertEqual(code_of(), "DURABLE_ISSUE_RECORD_CORRUPT", name)
        def rechecked(r): r = {k: v for k, v in r.items() if k != "check"}; return dict(r, check=iss._h(r))       # a VALID own check over the malformed body (the supplied hasher is not authority on shape)
        for name, mut in (("valid_check_empty", dict(d, sub_ids=[])), ("valid_check_null_sub", dict(d, sub_ids=[[d["sub_ids"][0][0], d["sub_ids"][0][1], None]])), ("valid_check_foreign_population", dict(d, sub_ids=[["zz", d["sub_ids"][0][1], "rq1"]])), ("valid_check_duplicate", dict(d, sub_ids=d["sub_ids"] * 2))):
            put(rechecked(mut)); self.assertEqual(code_of(), "DURABLE_ISSUE_RECORD_CORRUPT", name)
        put(d, key="issue/package/rqOTHER"); self.assertEqual(code_of(), "DURABLE_ISSUE_RECORD_CORRUPT")                         # key/request id mismatch
        c = M(); c.put_if_absent("issue/package/rq1", b"{bad"); fi._dur = c; self.assertEqual(code_of(), "DURABLE_ISSUE_RECORD_CORRUPT")
        fi._dur = None; self.assertEqual(code_of(), "RESPONSE_ISSUE_DURABLE_STORE_NOT_SUPPLIED_HELD")
        # the three ways ONE changed record could previously turn 'already issued' into 'fresh' now HELD BEFORE evaluation; the genuine record refuses a lost outcome; restoration
        calls = []
        def fresh_store(c): fi._dur = c; return D.DurableFinalResolutionStore(M(), expected_commit=lambda rid, ident: rid in fi.issued_sub_request_ids())
        for rec in (d, dict(d, sub_ids=[]), dict(d, sub_ids=[[d["sub_ids"][0][0], d["sub_ids"][0][1], None]])):
            st = fresh_store(put(rec)); 
            with self.assertRaises(Refusal) as e: st.resolve("rq1", w, lambda: calls.append(1) or b)
            self.assertEqual((e.exception.code, calls, st.evaluations), ("FINAL_RESOLUTION_COMMITTED_RECORD_MISSING" if rec is d else "FINAL_RESOLUTION_EXPECTED_COMMIT_HELD", [], 0))
        st = fresh_store(fresh); self.assertEqual(st.resolve("rq1", w, lambda: calls.append(1) or b), b); self.assertEqual((calls, st.evaluations), ([1], 1))      # genuinely empty namespace: a fresh path evaluates
if __name__ == "__main__": unittest.main()
