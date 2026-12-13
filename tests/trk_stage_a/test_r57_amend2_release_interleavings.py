"""R57 amendment 2, item 3: authority lost DURING separated certification/staging never poisons a valid distinct request. Real R41 child-process caller; interleavings are injected by wrapping the caller's own steps. The release-after-the-last-read window stays HELD (not atomic fencing; nothing atomic is invented)."""
import unittest
from unittest import mock
from stage_a.ops import separated_caller as SC
from stage_a.ops import workers as W
from stage_a.ops.process_supervisor import ProcessSupervisor
from . import test_r57_replay_receipt_callers as _T
from .test_r40_separated_handlers import HS

class Rel(unittest.TestCase):
    setUp, tearDown, acc, pkg, accepted = _T.R41Callers.setUp, _T.R41Callers.tearDown, _T.R41Callers.acc, _T.R41Callers.pkg, _T.R41Callers.accepted
    def two(self): a, fk = self.pkg("1", 3, 1); b, _ = self.pkg("1", 3, 2); return a, b, fk
    def rel(self, n): self.assertTrue(self.rig.claims.release("CLAIM:REQ-%d" % n, "TEST_INTERLEAVING"))
    def staged(self): return sorted(k for k in self.rig.store.list_prefix("sep/acceptin/"))
    def state(self, n): return (self.rig.claims.claim("CLAIM:REQ-%d" % n) or {}).get("state")
    def test_release_during_certification_refuses_a_before_staging_and_b_is_accepted(self):
        a, b, fk = self.two(); real = SC.certify
        def cert_then_release(*x, **k):
            r = real(*x, **k); self.rel(1); return r
        with mock.patch.object(SC, "certify", cert_then_release): oa = self.acc(a)
        self.assertIsNone(oa.accepted); self.assertEqual(oa.stage, "SEP_CALLER_AUTHORITY_LOST_BEFORE_STAGING"); self.assertEqual(self.staged(), [])           # nothing keyed by this operation or manifest was staged
        ob = self.acc(b); self.assertEqual(ob.stage, "SEPARATED_ACCEPTED"); self.assertEqual(len(self.accepted(fk)), 1); self.assertEqual((self.state(1), self.state(2)), ("RELEASED", "CONSUMED"))      # no revival of A, no foreign release
    def test_release_just_after_the_recheck_stages_only_its_own_operation_and_spends_nothing(self):
        a, b, fk = self.two(); real = SC.SeparatedAcceptor._put; n = [0]
        def put(self_, key, v):
            if n[0] == 0: n[0] = 1; self.rel(1)                 # the claim is lost AFTER the pre-staging recheck passed and BEFORE the first staged write
            return real(self_, key, v)
        with mock.patch.object(SC.SeparatedAcceptor, "_put", put): oa = self.acc(a)
        self.assertIsNone(oa.accepted); self.assertEqual(oa.stage, "SEP_CALLER_AUTHORITY_LOST_BEFORE_ACCEPT_JOB"); self.assertEqual(len(self.accepted(fk)), 0)
        self.assertEqual(len(self.staged()), 1)                  # only A's own operation-bound input exists
        ob = self.acc(b); self.assertEqual(ob.stage, "SEPARATED_ACCEPTED"); self.assertEqual(len(self.staged()), 2); self.assertEqual(len(self.accepted(fk)), 1)
    def test_release_after_the_accept_job_is_submitted_leaves_a_dead_job_that_does_not_block_b(self):
        a, b, fk = self.two(); q = W.JobQueue(); sup = ProcessSupervisor(q, HS, reply_timeout=60, max_attempts=1); self.sups.append(sup); real = q.submit
        def submit(job):
            if job.kind == "tracker.accept" and self.state(1) == "BOUND": self.rel(1)
            return real(job)
        q.submit = submit
        oa = self.acc(a, q, sup); self.assertIsNone(oa.accepted); self.assertTrue(oa.stage.startswith("SEP_CALLER_ACCEPTED_RECORD_NOT_BOUND:"), oa.stage); self.assertEqual(len(self.accepted(fk)), 0)        # the child accept is DEAD, zero acceptances
        ob = self.acc(b, q, sup); self.assertEqual(ob.stage, "SEPARATED_ACCEPTED"); self.assertNotIn("CONFLICT", ob.stage); self.assertEqual(len(self.accepted(fk)), 1)       # same queue, same child supervisor: A's dead job and staging do not touch B
    def test_a_second_request_while_a_holds_the_subject_stages_nothing_and_touches_nothing(self):
        a, b, fk = self.two(); oa = self.acc(a); self.assertEqual(oa.stage, "SEPARATED_ACCEPTED"); snap = (oa.accepted.seq, oa.accepted.record_hash); ob = self.acc(b)
        self.assertIsNone(ob.accepted); self.assertEqual(ob.stage, "SEP_CALLER_AUTHORITY_NOT_RESERVED")          # while A holds the subject B reserves nothing and stages nothing
        self.assertEqual(len(self.accepted(fk)), 1); self.assertEqual(self.accepted(fk)[0].seq, snap[0]); self.assertEqual((self.state(1), self.state(2)), ("CONSUMED", None))      # A untouched (no foreign overwrite or release); B created no claim
    def test_restart_after_the_loss_refuses_a_again_without_staging_and_b_still_succeeds(self):
        a, b, fk = self.two(); real = SC.certify
        def cert_then_release(*x, **k):
            r = real(*x, **k); self.rel(1); return r
        with mock.patch.object(SC, "certify", cert_then_release): self.acc(a)
        for _ in range(2):                                       # fresh queue and fresh child supervisors each time
            o = self.acc(a); self.assertIsNone(o.accepted); self.assertTrue(o.stage.startswith("SEP_CALLER_CLAIM_NOT_ACTIVE:RELEASED") or o.stage == "SEP_CALLER_AUTHORITY_LOST_BEFORE_STAGING", o.stage); self.assertEqual(self.staged(), [])
        self.assertEqual(self.acc(b).stage, "SEPARATED_ACCEPTED")
    def test_an_acceptance_input_under_a_key_it_does_not_name_is_refused_by_the_handler(self):
        from stage_a.errors import Refusal
        from stage_a.ops import separated_handlers as SH
        a, b, fk = self.two(); o = self.acc(a); self.assertEqual(o.stage, "SEPARATED_ACCEPTED"); k = self.staged()[0]; g = self.rig.store.get(k); other = "sep/acceptin/" + "9" * 64
        self.assertTrue(self.rig.store.put_if_absent(other, g[0]))
        with self.assertRaises(Refusal) as x: SH.accept(W.Job("a-x", "tracker.accept", "idem-a-x", (("verification", o.rh), ("materialization", o.matH), ("acceptin", "9" * 64))))
        self.assertEqual(x.exception.code, "SEP_ACCEPTIN_NOT_BOUND_TO_ITS_KEY")
if __name__ == "__main__": unittest.main()
