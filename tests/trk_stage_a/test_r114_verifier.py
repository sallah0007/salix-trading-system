"""R114 item 14 (#cause74 #receiptScope74; package level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False): the verifier fingerprint is deterministic across fresh interpreters, covers captured closure values, and is NEVER an authority; an independent approval (policy) is required when supplied. OPEN (owner/source): which independent policy record is authoritative (Manager-owned); until then replay without a policy is labelled by what it proves (code identity only)."""
import os, shutil, subprocess, sys, unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r110_ledger_schedule import full, pk
from .test_r107_daily_package import code
P = "SIM_DAILY_"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def mk(prefix):
    return lambda rid, kind, ref, want, ids: ref.startswith(prefix)
def mkn(prefix):
    return lambda rid, kind, ref, want, ids: (lambda r: r.startswith(prefix))(ref)      # a NESTED code object: the old fingerprint embedded its memory address
class Fingerprint(unittest.TestCase):
    def test_1_a_changed_closure_prefix_is_a_different_verifier(self):
        a, b = mk("RC-"), mk("R"); self.assertNotEqual(D._fp(a), D._fp(b)); self.assertEqual(D._fp(a), D._fp(mk("RC-")), "equal code and closure values give one identity")
        p = pk(); L, _ = full(p, a); e = L.export_bound(); self.assertEqual(code(D.ConsumerLedger.replay, p, e, strict=True, receipt_verify=b, verifier_id="V1"), P + "CONSUMER_REPLAY_VERIFIER_CODE_DIFFERS_HELD", "'RC-' -> 'R' used to pass")
    def test_2_defaults_and_nested_code_are_covered_and_an_unfingerprintable_capture_is_refused(self):
        def mk2(d): return lambda x, y=d: (lambda z: z == d)(y)
        self.assertNotEqual(D._fp(mk2(1)), D._fp(mk2(2)))
        class Box: pass
        box = Box(); bad = lambda *a: box
        self.assertEqual(code(D._fp, bad), P + "VERIFIER_NOT_FINGERPRINTABLE_HELD")
    def test_3_the_identity_is_the_same_in_fresh_interpreters_on_every_available_python(self):
        from . import r115_interp as I      # R115 (item 6): EVERY launched child is judged (exit code, version, digest, same-version stability, cross-version control); an interpreter that is present and fails is a FAILURE, never silently dropped
        runs = I.collect(); self.assertEqual(I.judge(runs), [], runs); self.assertGreaterEqual(len(runs), 2)
class Authority(unittest.TestCase):
    def setup(self):
        rv = mk("RC-"); p = pk(); L, _ = full(p, rv); return rv, p, L.export_bound()
    def test_4_an_independent_approval_is_required_when_supplied_and_code_alone_is_not_enough(self):
        rv, p, e = self.setup(); fp = D._fp(rv)
        ok = lambda vid: {"status": "APPROVED", "verifier": vid, "fp": fp}
        self.assertEqual(D.ConsumerLedger.replay(p, e, strict=True, receipt_verify=rv, verifier_id="V1", verifier_authority=ok).account("r")["used"], ("H1_LAST",))
        for label, auth in (("missing", lambda vid: None), ("revoked", lambda vid: dict(ok(vid), status="REVOKED")), ("changed fp", lambda vid: dict(ok(vid), fp="0" * 64)), ("other id", lambda vid: dict(ok(vid), verifier="V9")), ("not a dict", lambda vid: "APPROVED")):
            self.assertEqual(code(D.ConsumerLedger.replay, p, e, strict=True, receipt_verify=rv, verifier_id="V1", verifier_authority=auth), P + "CONSUMER_REPLAY_VERIFIER_NOT_APPROVED_HELD", label)
        self.assertEqual(code(D.ConsumerLedger.replay, p, e, strict=True, receipt_verify=rv, verifier_id="V1", verifier_authority="yes"), P + "CONSUMER_REPLAY_VERIFIER_AUTHORITY_MALFORMED_HELD")
    def test_5_an_approved_policy_does_not_rescue_a_substitute_verifier(self):
        rv, p, e = self.setup(); sub = lambda *a: True
        self.assertEqual(code(D.ConsumerLedger.replay, p, e, strict=True, receipt_verify=sub, verifier_id="V1", verifier_authority=lambda vid: {"status": "APPROVED", "verifier": vid, "fp": D._fp(rv)}), P + "CONSUMER_REPLAY_VERIFIER_CODE_DIFFERS_HELD")
