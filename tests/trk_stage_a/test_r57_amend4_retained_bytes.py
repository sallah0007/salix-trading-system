"""R57 amendment 4, items 2 and 3: retained evidence is bound to its canonical writer bytes BEFORE any effect (caller before the accept job is submitted, child before it spends), both producer pointer links are checked, and the shared accept step refuses an observable pre-existing conflicting accepted-materialization record BEFORE consuming the claim. Controlled test-store changes only; no provider atomicity/security claim; later races between the check and the write remain the post-write conflict protection's job."""
import json, unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.ops import separated_handlers as SH
from stage_a.tracker.pipeline import accepted_materialization_key
from stage_a.storage.byte_primitives import canonical_bytes
from .test_r57_amend3_separated_staging import Base, W
from .test_r38_composition import comp

LF = b"\n"
from stage_a.storage.authority_class import _PREFIX
key_prefixed = lambda k: _PREFIX + k
class Retained(Base):
    def go(self, hook):
        p, fk = self.pkg("1", 3, 1)
        def h(job): hook(dict(job.governing_refs), p)
        try: o = self.acc(p, self.queue(h)); return p, fk, o, None
        except Refusal as e: return p, fk, None, e
    def refused_clean(self, p, fk, o, e, why):
        self.assertFalse(self.spent(p, fk), why)          # claim not CONSUMED, zero CANONICAL_ACCEPTED
        if o is not None: self.assertIsNone(o.accepted, (why, o.stage))
    def test_control_untouched_is_accepted_and_cold_retry_is_exact(self):
        p, fk, o, e = self.go(lambda refs, p: None); self.assertEqual(o.stage, "SEPARATED_ACCEPTED"); self.assertEqual(len(self.accepted(fk)), 1)
        before = self.snap(fk); o2 = self.acc(p); self.assertEqual(o2.stage, "SEPARATED_ACCEPTED"); self.assertEqual(self.snap(fk), before)
    def test_one_trailing_lf_on_each_retained_evidence_is_refused_before_spend_and_a_cold_retry_stays_refused(self):
        for name, keyf in (("materialization", lambda r: "sep/materialization/" + r["materialization"]), ("acceptin", lambda r: "sep/acceptin/" + r["acceptin"]), ("receipt", lambda r: "sep/verification/" + r["verification"])):
            with self.subTest(evidence=name):
                self.tearDown(); self.setUp()
                p, fk, o, e = self.go(lambda refs, p, k=keyf: self.rewrite(k(refs), lambda raw: raw + LF)); self.refused_clean(p, fk, o, e, name); before = self.snap(fk)
                try: o2 = self.acc(p); self.assertIsNone(o2.accepted, name)
                except Refusal: pass
                self.assertEqual(self.snap(fk), before, name); self.assertFalse(self.spent(p, fk), name)
    def test_invalid_bytes_and_duplicate_keys_are_refused_before_spend(self):
        dup = lambda raw: raw[:-1] + b',"attempt_id":"X"}' if raw.endswith(b"}") else raw
        for name, fn in (("invalid utf8", lambda raw: b"\xff\xfe"), ("not json", lambda raw: b"{"), ("duplicate key", dup), ("empty", lambda raw: b"")):
            for evid, keyf in (("materialization", lambda r: "sep/materialization/" + r["materialization"]), ("acceptin", lambda r: "sep/acceptin/" + r["acceptin"])):
                with self.subTest(case=name, evidence=evid):
                    self.tearDown(); self.setUp(); p, fk, o, e = self.go(lambda refs, p, k=keyf, f=fn: self.rewrite(k(refs), f)); self.refused_clean(p, fk, o, e, (name, evid))
    def test_the_materialization_pointer_is_checked_like_the_verification_pointer(self):
        for name, fn in (("0xff", lambda raw: b"\xff"), ("other hash", lambda raw: b"0" * 64), ("LF", lambda raw: raw + LF)):
            with self.subTest(case=name):
                self.tearDown(); self.setUp()
                def hook(refs, p, f=fn):
                    key = [k for k in self.rig.store.list_prefix("sep/mat-by-manifest/")][0]; self.rewrite(key, f)
                p, fk, o, e = self.go(hook); self.refused_clean(p, fk, o, e, name)
                if o is not None: self.assertNotEqual(o.stage, "SEPARATED_ACCEPTED", name)
    def test_a_missing_pointer_is_refused_before_spend(self):
        import os
        def hook(refs, p):
            key = [k for k in self.rig.store.list_prefix("sep/mat-by-manifest/")][0]; from stage_a.storage.file_object_store import FileObjectStore as _F; os.unlink(self.rig.store._i._p(key_prefixed(key)))          # controlled test-store removal (file-backed rig); no provider claim
        p, fk, o, e = self.go(hook); self.assertEqual([k for k in self.rig.store.list_prefix("sep/mat-by-manifest/")], []); self.refused_clean(p, fk, o, e, "missing pointer")
    def test_conflicting_evidence_is_never_overwritten(self):
        keys = {}
        def hook(refs, p): k = "sep/materialization/" + refs["materialization"]; self.rewrite(k, lambda raw: raw + LF); keys["k"] = (k, self.rig.store.get(k)[0])
        p, fk, o, e = self.go(hook); self.assertEqual(self.rig.store.get(keys["k"][0])[0], keys["k"][1])

class DeclaredAndAcceptedCopy(Base):
    """R57 amendment 5 item 4: the staged DECLARATION is checked at the accept boundary (the verify child read it earlier), and the accepted copy preseeded in the separated flow is refused BEFORE the claim is consumed. The caller's `_evidence` runs on bound READBACK; the child's checks run before spend. Late races between a check and the write stay limited to the post-write conflict protection."""
    def go(self, hook):
        p, fk = self.pkg("1", 3, 1)
        def h(job): hook(dict(job.governing_refs), p)
        try: return p, fk, self.acc(p, self.queue(h)), None
        except Refusal as e: return p, fk, None, e
    def clean(self, p, fk, o, e, why):
        self.assertFalse(self.spent(p, fk), why)
        if o is not None: self.assertIsNone(o.accepted, (why, o.stage))
        st = (self.rig.claims.claim("CLAIM:" + p.request_id) or {}).get("state"); self.assertNotEqual(st, "CONSUMED", why)
    def declared_key(self): return [k for k in self.rig.store.list_prefix("sep/declared/")][0]
    def test_a_trailing_lf_or_a_changed_value_on_the_staged_declaration_is_refused_before_spend_and_never_succeeds_cold(self):
        cases = {"LF": lambda raw: raw + LF, "other graph hash": lambda raw: SH.canonical_bytes(dict(json.loads(raw), graph_hash="0" * 64)), "extra field": lambda raw: SH.canonical_bytes(dict(json.loads(raw), x="y")), "scope key": lambda raw: SH.canonical_bytes(dict(json.loads(raw), scope_key="X/Y/z/1"))}
        for name, fn in cases.items():
            with self.subTest(case=name):
                self.tearDown(); self.setUp(); p, fk, o, e = self.go(lambda refs, p, f=fn: self.rewrite(self.declared_key(), f)); self.clean(p, fk, o, e, name); before = self.snap(fk)
                try: o2 = self.acc(p); self.assertIsNone(o2.accepted, name)
                except Refusal: pass
                self.assertEqual(self.snap(fk), before, name)
    def test_the_declaration_control_is_accepted(self): p, fk, o, e = self.go(lambda refs, p: None); self.assertEqual(o.stage, "SEPARATED_ACCEPTED")
    def test_a_preseeded_accepted_copy_lf_is_refused_before_consume_exact_and_absent_succeed(self):
        for name, mk, ok in (("absent", None, True), ("exact existing bytes", lambda raw: raw, True), ("sep materialization bytes + LF", lambda raw: raw + LF, False)):
            with self.subTest(case=name):
                self.tearDown(); self.setUp()
                def hook(refs, p, m=mk):
                    if m is None: return
                    raw = self.rig.store.get("sep/materialization/" + refs["materialization"])[0]; self.assertTrue(self.rig.store.put_if_absent(accepted_materialization_key(refs["materialization"]), m(raw)))
                p, fk, o, e = self.go(hook)
                if ok: self.assertEqual(o.stage, "SEPARATED_ACCEPTED", name); self.assertEqual(len(self.accepted(fk)), 1)
                else:
                    self.clean(p, fk, o, e, name); self.assertEqual(len(self.accepted(fk)), 0); k = accepted_materialization_key([x for x in self.rig.store.list_prefix("sep/materialization/")][0].rsplit("/", 1)[1]); self.assertTrue(self.rig.store.get(k)[0].endswith(LF))          # the conflicting copy is kept, never overwritten

class SharedAccept(unittest.TestCase):
    def mat(self, rig, pkg):
        out = rig.pipe.run(pkg); return out
    def test_normal_caller_preseeded_lf_is_refused_before_consume_and_exact_or_absent_succeed(self):
        rig, pkg, fk, c, co, path = comp(); r0, p0, f0, _c, _co, _p = comp(); o0 = r0.pipe.run(p0)          # an independent identical Foreign fixture supplies the canonical record
        k = [k for k in r0.store.list_prefix("accepted-materialization/")][0]; good = r0.store.get(k)[0]
        for name, seed, ok in (("absent", None, True), ("exact existing bytes", good, True), ("canonical + LF", good + LF, False)):
            with self.subTest(case=name):
                rig, pkg, fk, c, co, path = comp()
                if seed is not None: self.assertTrue(rig.store.put_if_absent(k, seed))
                if ok: self.assertEqual(rig.pipe.run(pkg).accepted.kind, "CANONICAL_ACCEPTED")
                else:
                    with self.assertRaises(IntegrityFailure): rig.pipe.run(pkg)
                    self.assertNotEqual((rig.claims.claim("CLAIM:" + pkg.request_id) or {}).get("state"), "CONSUMED"); self.assertEqual(rig.store.get(k)[0], seed)
                    self.assertEqual(len([r for r in rig.journals.journal(fk.namespace()).read_from(1) if r.kind == "CANONICAL_ACCEPTED"]), 0)
if __name__ == "__main__": unittest.main()
