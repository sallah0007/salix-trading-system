"""R57 amendment 3, items 2 and 3: the separated child binds the WHOLE staged acceptance input (and re-derives its operation id) against a digest the caller derived, and the verification receipt is checked as typed, faithfully re-encoded data, before any claim spend or journal append. Real R41Callers child-process path over a disposable file store. Isolated SIMULATION; no privileged-access or atomicity claim; nothing here authorizes anything."""
import json, unittest
from stage_a.errors import Refusal
from stage_a.ops import workers as W, separated_handlers as SH
from . import test_r57_replay_receipt_callers as _T

ZERO = "0" * 64
class Base(unittest.TestCase):
    setUp, tearDown, acc, pkg, accepted = _T.R41Callers.setUp, _T.R41Callers.tearDown, _T.R41Callers.acc, _T.R41Callers.pkg, _T.R41Callers.accepted
    def queue(self, hook):
        class Q(W.JobQueue):
            def submit(s, job):
                if job.kind == "tracker.accept": hook(job)          # runs after the caller staged and digested, immediately BEFORE the job is forwarded
                return super().submit(job)
        return Q()
    def rewrite(self, key, fn):
        g = self.rig.store.get(key); self.assertIsNotNone(g, key); self.assertTrue(self.rig.store.put_if_match(key, fn(g[0]), g[1]), key)
    def jrewrite(self, key, fn): self.rewrite(key, lambda raw: SH.canonical_bytes(fn(json.loads(raw))))          # canonical re-encoding: the TAMPER is the value, not the byte layout
    def spent(self, p, fk): return (self.rig.claims.claim("CLAIM:" + p.request_id) or {}).get("state") == "CONSUMED" or len(self.accepted(fk)) > 0
    def snap(self, fk): return ([(x.seq, x.record_hash) for x in self.rig.journals.journal(fk.namespace()).read_from(1)], self.rig.claims._j.head().seq)

class StagedAcceptance(Base):
    def run_tampered(self, fn):
        p, fk = self.pkg("1", 3, 1)
        def hook(job): self.jrewrite("sep/acceptin/" + dict(job.governing_refs)["acceptin"], fn)
        o = self.acc(p, self.queue(hook)); return p, fk, o
    def test_control_with_no_tampering_is_accepted(self):
        p, fk = self.pkg("1", 3, 1); o = self.acc(p, self.queue(lambda job: None)); self.assertEqual(o.stage, "SEPARATED_ACCEPTED"); self.assertEqual(len(self.accepted(fk)), 1)
    def test_each_substituted_or_malformed_staged_field_is_refused_before_any_spend_or_append(self):
        cases = {"attempt_id": lambda d: dict(d, attempt_id="ATT-FOREIGN"), "cert_hash": lambda d: dict(d, cert_hash=ZERO), "report_hash": lambda d: dict(d, report_hash=ZERO), "request_id": lambda d: dict(d, request_id="REQ-FOREIGN"),
                 "instrument": lambda d: dict(d, instrument="EURUSD"), "timeframe": lambda d: dict(d, timeframe="M1"), "feature_id": lambda d: dict(d, feature_id="other"), "feature_version": lambda d: dict(d, feature_version="999"),
                 "manifest_hash": lambda d: dict(d, manifest_hash=ZERO), "operation": lambda d: dict(d, operation=ZERO), "extra field": lambda d: dict(d, extra="x"), "dropped field": lambda d: {k: v for k, v in d.items() if k != "cert_hash"},
                 "non-string field": lambda d: dict(d, attempt_id=1)}
        for name, fn in cases.items():
            with self.subTest(field=name):
                self.tearDown(); self.setUp()
                p, fk, o = self.run_tampered(fn); self.assertIsNone(o.accepted, (name, o.stage)); self.assertFalse(self.spent(p, fk), name)          # claim not CONSUMED and no CANONICAL_ACCEPTED: the child refused first
    def test_a_refused_operation_is_never_overwritten_by_a_retry(self):
        p, fk, o = self.run_tampered(lambda d: dict(d, attempt_id="ATT-FOREIGN")); before = self.snap(fk); k = [k for k in self.rig.store.list_prefix("sep/acceptin/")][0]; staged = self.rig.store.get(k)[0]
        with self.assertRaises(Refusal) as x: self.acc(p)                                                          # a fresh caller finds different bytes under its own operation key: refused, evidence kept
        self.assertEqual(x.exception.code, "SEP_CALLER_STAGED_INPUT_CONFLICT"); self.assertEqual(self.rig.store.get(k)[0], staged); self.assertEqual(self.snap(fk), before)
    def job(self, **over):
        p, fk = self.pkg("1", 3, 1); o = self.acc(p); self.assertEqual(o.stage, "SEPARATED_ACCEPTED"); k = [k for k in self.rig.store.list_prefix("sep/acceptin/")][0]; aid = k.rsplit("/", 1)[1]; ai = json.loads(self.rig.store.get(k)[0])
        refs = [("verification", o.rh), ("materialization", o.matH), ("acceptin", aid), ("acceptdigest", SH.acceptin_digest(ai))]; return p, fk, aid, ai, refs
    def test_handler_refs_missing_duplicate_or_wrong_are_typed_refusals_with_no_effect(self):
        p, fk, aid, ai, refs = self.job(); before = self.snap(fk)
        self.assertEqual(SH.operation_id(ai["request_id"], ai["attempt_id"], ai["manifest_hash"]), aid)
        for name, rs, code in (("digest missing (no downgrade to legacy)", [r for r in refs if r[0] != "acceptdigest"], "SEP_ACCEPTIN_DIGEST_REF_MISSING"), ("digest duplicated", refs + [("acceptdigest", refs[3][1])], "SEP_JOB_REF_MISSING_OR_DUPLICATE"),
                               ("digest wrong", refs[:3] + [("acceptdigest", ZERO)], "SEP_ACCEPTIN_DIFFERS_FROM_THE_CALLER_DERIVED_DIGEST"), ("acceptin missing", [r for r in refs if r[0] != "acceptin"], "SEP_JOB_REF_MISSING_OR_DUPLICATE"),
                               ("acceptin duplicated", refs + [("acceptin", aid)], "SEP_JOB_REF_MISSING_OR_DUPLICATE"), ("acceptin names another key", refs[:2] + [("acceptin", "9" * 64)] + refs[3:], "SEP_ACCEPTIN_ABSENT")):
            with self.subTest(case=name):
                with self.assertRaises(Refusal) as x: SH.accept(W.Job("a-x", "tracker.accept", "idem-a-x", tuple(rs)))
                self.assertEqual(x.exception.code, code); self.assertEqual(self.snap(fk), before)
    def test_a_bound_input_cannot_be_downgraded_to_the_legacy_form_by_restaging_under_the_manifest_key(self):
        p, fk, aid, ai, refs = self.job(); before = self.snap(fk); self.assertTrue(self.rig.store.put_if_absent("sep/acceptin/" + ai["manifest_hash"], SH.canonical_bytes(ai)))
        with self.assertRaises(Refusal) as x: SH.accept(W.Job("a-x", "tracker.accept", "idem-a-x", (("verification", refs[0][1]), ("materialization", refs[1][1]), ("acceptin", ai["manifest_hash"]))))
        self.assertEqual(x.exception.code, "SEP_ACCEPTIN_NOT_BOUND_TO_ITS_KEY"); self.assertEqual(self.snap(fk), before)

class ReceiptStrictness(Base):
    def forms(self):
        def prepend_dup(d): d["subject"] = [["materialization_hash", ZERO]] + d["subject"]; return d
        def false_str(d): d["checks"][0][1] = "False"; return d
        def check_int(d): d["checks"][0][1] = 1; return d
        def dupkey(raw): return raw[:-1] + b', "status": "PASS"}'
        return {"string False check": ("j", false_str), "int 1 as check": ("j", check_int), "contradictory duplicate subject pair": ("j", prepend_dup), "duplicate JSON key": ("b", dupkey), "invalid UTF-8": ("b", lambda raw: raw + b"\xff"),
                "truncated": ("b", lambda raw: raw[:20]), "not an object": ("b", lambda raw: b"[1]"), "float": ("b", lambda raw: raw[:-1] + b', "x": 1.5}')}
    def apply(self, key, kind, fn):
        (self.jrewrite if kind == "j" else self.rewrite)(key, fn)
    def test_tampered_receipt_before_the_accept_job_is_refused_with_no_spend(self):
        for name, (kind, fn) in self.forms().items():
            with self.subTest(form=name):
                self.tearDown(); self.setUp(); p, fk = self.pkg("1", 3, 1)
                def hook(job): self.apply("sep/verification/" + dict(job.governing_refs)["verification"], kind, fn)
                o = self.acc(p, self.queue(hook)); self.assertIsNone(o.accepted, (name, o.stage)); self.assertFalse(self.spent(p, fk), name)
    def test_tampered_receipt_before_cold_replay_is_refused_with_no_new_effect(self):
        for name, (kind, fn) in self.forms().items():
            with self.subTest(form=name):
                self.tearDown(); self.setUp(); p, fk = self.pkg("1", 3, 1); o = self.acc(p); self.assertEqual(o.stage, "SEPARATED_ACCEPTED"); before = self.snap(fk)
                self.apply("sep/verification/" + o.rh, kind, fn); r = self.acc(p); self.assertIsNone(r.accepted, (name, r.stage)); self.assertTrue(r.stage.startswith("SEP_CALLER_ACCEPTED_RECORD_NOT_BOUND:"), r.stage); self.assertEqual(self.snap(fk), before)
    def test_malformed_retained_pointers_are_typed_refusals_not_decode_exceptions(self):
        for ptr, bad in (("mat-by-manifest", b"\xff"), ("mat-by-manifest", b"short"), ("mat-by-manifest", b"G" * 64), ("ver-by-mat", b"\xff"), ("ver-by-mat", b"A" * 64)):
            with self.subTest(pointer=ptr, value=bad[:6]):
                self.tearDown(); self.setUp(); p, fk = self.pkg("1", 3, 1); o = self.acc(p); mh = o.accepted.body()["manifest_hash"]; before = self.snap(fk)
                self.rewrite("sep/%s/%s" % (ptr, mh if ptr == "mat-by-manifest" else o.matH), lambda raw, b=bad: b); r = self.acc(p)
                self.assertIsNone(r.accepted); self.assertTrue(r.stage.startswith("SEP_CALLER_POINTER_MALFORMED") or r.stage.startswith("SEP_CALLER_ACCEPTED_RECORD_NOT_BOUND:"), r.stage); self.assertEqual(self.snap(fk), before)
    def test_the_untampered_receipt_is_still_accepted_cold_and_warm(self):
        p, fk = self.pkg("1", 3, 1); o = self.acc(p); self.assertEqual((o.stage, self.acc(p).stage), ("SEPARATED_ACCEPTED", "SEPARATED_ACCEPTED")); self.assertEqual(len(self.accepted(fk)), 1)
if __name__ == "__main__": unittest.main()
