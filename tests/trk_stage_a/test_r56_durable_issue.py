"""R56: durable cold reconstruction of the Gateway-issued ResponsePackage across SEPARATE OS child processes. Shared: ONLY the FileObjectStore directory (and the package JSON the parent hands over). REBUILT in each child from scratch: Gateway rows/outcome, ManifestRegistry (re-registered FROM the durable record), ResponseIssuer, supplied ports. NOT covered here: ML dataset/generation/writer/union/request/reverse-H1/six-join/view/context durable reconstruction (a separate, still open piece), real object-store/provider semantics, real codecs."""
import json, os, pathlib, subprocess, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
def child(mode, d, pf=None):
    r = subprocess.run([sys.executable, "-m", "tests.trk_stage_a.r56_child", mode, str(d)] + ([str(pf)] if pf else []), capture_output=True, text=True, cwd=str(ROOT), env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: raise AssertionError((r.stdout[-300:], r.stderr[-600:]))
class Durable(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name) / "store"; self.addCleanup(self.t.cleanup)
    def _issue(self):
        a = child("issue", self.d); self.assertTrue(a["ok"], a); pf = pathlib.Path(self.t.name) / "pkg.json"; pf.write_text(json.dumps(a["pkg"])); return a, pf
    def test_cold_child_recovers_readback_without_any_retained_object_and_retry_is_identical(self):
        a, pf = self._issue(); b = child("recover", self.d, pf); self.assertEqual(b, {"ok": True, "same": True, "absent_before": True, "registered_from_durable": True})      # new process: a NEW EMPTY registry held no manifest before recovery; it was registered only from the durable record
        r = child("retry", self.d); self.assertEqual((r["ok"], r["pkg"]), (True, a["pkg"]))                                                       # exact retry in another process: the stored package
        self.assertEqual(child("changed_retry", self.d), {"ok": False, "code": "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY"})              # changed request under the same identity
    def test_changed_original_evidence_missing_outcome_and_unknown_request_refuse(self):
        a, pf = self._issue()
        self.assertEqual(child("recover_changed_row", self.d, pf), {"ok": False, "code": "CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED"})            # the rebuilt Gateway outcome is a different genuine row
        self.assertEqual(child("recover_no_outcome", self.d, pf), {"ok": False, "code": "RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED"})
        other = pathlib.Path(self.t.name) / "empty"; self.assertEqual(child("recover", other, pf), {"ok": False, "code": "CONSUMER_RESPONSE_NOT_ISSUED"})   # a cold store with nothing issued
    def test_corrupt_or_tampered_durable_record_refuses(self):
        a, pf = self._issue(); files = [p for p in self.d.iterdir() if p.name.startswith("o_")]; self.assertTrue(files)
        orig = {p: p.read_bytes() for p in files}
        for p in files:
            raw = orig[p]; p.write_bytes(raw[:-7] + b"garbage")
            r = child("recover", self.d, pf); self.assertFalse(r["ok"], r)
            p.write_bytes(raw)
        self.assertTrue(child("recover", self.d, pf)["ok"])                                                                                          # restoration
        for p in files: p.write_bytes(orig[p].replace(b'"policy":"p"', b'"policy":"X"')) if b'"policy":"p"' in orig[p] else None
        r = child("recover", self.d, pf); self.assertFalse(r["ok"], r)
        for p in files: p.write_bytes(orig[p])
        self.assertTrue(child("recover", self.d, pf)["ok"])
    def test_unrelated_base_child_without_issue_store_is_unchanged(self):
        self.assertEqual(child("unknown", self.d), {"ok": True})
import dataclasses
from stage_a.errors import Refusal
from stage_a.gateway import response_issue as RI
from .test_r56_response_issue import TB, registry, manifest, issuer, K, CTX, code
from .test_r56_consumer_request import H
class Mem:
    def __init__(self): self.d = {}; self.drop = False
    def get(self, k): return self.d.get(k)
    def list_prefix(self, prefix): return sorted(k for k in self.d if k.startswith(prefix))      # R60: the durable membership of issued parents is read through the store interface's own list_prefix
    def put_if_absent(self, k, v):
        if self.drop or k in self.d: return False
        self.d[k] = (v, 1); return True
    def put_if_match(self, k, v, etag):
        cur = self.d.get(k)
        if self.drop or cur is None or cur[1] != etag: return False
        self.d[k] = (v, etag + 1); return True
def route(store):
    g = TB._gw(); reg = registry(); g.request_manifests = reg; reg.register("q", manifest()); g.resolve("q", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"); return g, reg, issuer(g, reg, durable=store)
def cold(store, g):
    reg = registry(); g.request_manifests = reg; return issuer(g, reg, durable=store), reg
class InProcess(unittest.TestCase):
    def _rec(self, st): return json.loads(st.d["issue/package/q"][0])
    def _put(self, st, rec, recheck=True):
        rec = dict(rec); rec.pop("check", None)
        if recheck: rec["check"] = H(rec)
        else: rec["check"] = "stale"
        st.d["issue/package/q"] = (RI._enc(rec), 1)
    def test_recover_checks_body_package_delivered_hash_and_persist_readback(self):
        st = Mem(); g, reg, iss = route(st); p = iss.issue("q", {K: "q"}, query_asof=15); rec = self._rec(st)
        i2, r2 = cold(st, g); self.assertEqual(i2.readback("q", "FW", p, CTX), p)                                                    # genuine cold recovery over the SAME durable record
        t = json.loads(json.dumps(rec)); t["manifest"]["run"] = "other"; self._put(st, t, recheck=False); i3, _ = cold(st, g); self.assertEqual(code(i3.readback, "q", "FW", p, CTX), "DURABLE_ISSUE_RECORD_CORRUPT")      # body no longer matches its self-check
        t = json.loads(json.dumps(rec)); t["package"]["package_hash"] = "0" * 64; self._put(st, t); i4, _ = cold(st, g); self.assertEqual(code(i4.readback, "q", "FW", p, CTX), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")                    # self-check recomputed, package hash wrong
        t = json.loads(json.dumps(rec)); t["delivered"][0][2] = "ab" * 32; self._put(st, t); i5, _ = cold(st, g); self.assertEqual(code(i5.readback, "q", "FW", p, CTX), "CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED")
        t = json.loads(json.dumps(rec)); t["request_id"] = "z"; self._put(st, t); i6, _ = cold(st, g); self.assertEqual(code(i6.readback, "q", "FW", p, CTX), "DURABLE_ISSUE_RECORD_CORRUPT")
        st.d["issue/package/q"] = (b"not json", 1); i7, _ = cold(st, g); self.assertEqual(code(i7.readback, "q", "FW", p, CTX), "DURABLE_ISSUE_RECORD_CORRUPT")
        self._put(st, rec); i8, _ = cold(st, g); self.assertEqual(i8.readback("q", "FW", p, CTX), p)                                  # restoration
        s2 = Mem(); s2.drop = True; g2, reg2, iss2 = route(s2); self.assertEqual(code(iss2.issue, "q", {K: "q"}, query_asof=15), "DURABLE_ISSUE_RECORD_NOT_THE_ISSUED_ONE")      # write acknowledged nowhere: unknown outcome refuses
        s3 = Mem(); g3, reg3, iss3 = route(s3); s3.d["issue/package/q"] = (b'{"request_id":"q"}', 1); self.assertEqual(code(iss3.issue, "q", {K: "q"}, query_asof=15), "DURABLE_ISSUE_RECORD_CORRUPT")      # a foreign/other winner is never overwritten or trusted
        self.assertEqual(code(i2.readback, "q", "ML", p, CTX), "CONSUMER_RESPONSE_FOREIGN_CONSUMER")
    def test_cold_issue_after_a_durable_record_exists_does_not_rederive(self):
        st = Mem(); g, reg, iss = route(st); p = iss.issue("q", {K: "q"}, query_asof=15); i2, r2 = cold(st, g)
        self.assertEqual(code(i2.issue, "q", {K: "q"}, query_asof=16), "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY"); self.assertEqual(i2.issue("q", {K: "q"}, query_asof=15), p)

class Poison(unittest.TestCase):
    """Root executed: a rejected foreign durable record must not poison the owning request slot."""
    def _two(self):
        sa, sb = Mem(), Mem(); out = []
        for st, step, run in ((sa, 3, "r"), (sb, 4, "foreign")):
            g = TB._gw(); g.publish(TB._row(step=step)); reg = registry(); g.request_manifests = reg; reg.register("q", manifest(run=run)); g.resolve("q", TB._entry(), TB.I, TB.I, step, 50, TB._health(), True, consumer_id="FW"); i = issuer(g, reg, durable=st); out.append((g, reg, i, i.issue("q", {K: "q"}, query_asof=15), st))
        return out
    def test_foreign_genuine_record_read_then_restoration_leaves_registry_and_issued_untouched(self):
        (gA, rA, iA, pA, sA), (gB, rB, iB, pB, sB) = self._two(); origA = sA.d["issue/package/q"]
        class Swap:
            def __init__(s): s.on = True
            def get(s, k): return sB.d.get(k) if s.on else sA.get(k)
            def put_if_absent(s, k, v): return sA.put_if_absent(k, v)
            def list_prefix(s, p): return (sB if s.on else sA).list_prefix(p)
        sw = Swap(); reg = registry(); gA.request_manifests = reg; i = issuer(gA, reg, durable=sw)
        self.assertEqual(code(i.recover, "q"), "CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED"); self.assertNotIn("q", reg._m); self.assertNotIn("q", i._issued)      # nothing registered / issued by a rejected record
        sw.on = False; self.assertEqual(i.readback("q", "FW", pA, CTX), pA); self.assertEqual(sA.d["issue/package/q"], origA)                               # exact original restoration on the SAME issuer
        self.assertEqual(reg._m["q"].run, "r")
    def test_a_genuinely_conflicting_registered_manifest_is_kept_and_the_record_refused(self):
        (gA, rA, iA, pA, sA), _ = self._two(); reg = registry(); gA.request_manifests = reg; reg.register("q", manifest(run="already")); i = issuer(gA, reg, durable=sA)
        self.assertEqual(code(i.recover, "q"), "CONSUMER_REQUEST_ID_REBOUND_TO_DIFFERENT_MANIFEST"); self.assertEqual(reg._m["q"].run, "already"); self.assertNotIn("q", i._issued)      # the valid original is never overwritten
    def test_missing_and_corrupt_records_leave_no_effect(self):
        (gA, rA, iA, pA, sA), _ = self._two(); reg = registry(); gA.request_manifests = reg; e = Mem(); i = issuer(gA, reg, durable=e)
        self.assertEqual(code(i.recover, "q"), "CONSUMER_RESPONSE_NOT_ISSUED"); e.d["issue/package/q"] = (b"{", 1); self.assertEqual(code(i.recover, "q"), "DURABLE_ISSUE_RECORD_CORRUPT"); self.assertEqual((dict(reg._m), dict(i._issued)), ({}, {}))
