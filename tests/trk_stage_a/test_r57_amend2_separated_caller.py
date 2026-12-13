"""R57 amendment 2, item 2: the separated caller binds materialization_hash and the retained evidence; pointers are hints, never evidence. Real R41Callers child-process path over a disposable file store; nothing here authorizes anything."""
import unittest
from stage_a.errors import Refusal
from . import test_r57_replay_receipt_callers as _T

ZERO = "0" * 64
class Sep(unittest.TestCase):
    setUp, tearDown, acc, pkg, accepted = _T.R41Callers.setUp, _T.R41Callers.tearDown, _T.R41Callers.acc, _T.R41Callers.pkg, _T.R41Callers.accepted
    def clean(self):
        p, fk = self.pkg("1", 3, 1); o = self.acc(p); self.assertEqual(o.stage, "SEPARATED_ACCEPTED"); w = self.acc(p); self.assertEqual(w.stage, "SEPARATED_ACCEPTED")           # clean acceptance + successful warm replay in the same operation
        self.mh = o.accepted.body()["manifest_hash"]; return p, fk, o
    def repoint(self, key, new):
        g = self.rig.store.get(key); self.assertIsNotNone(g); self.assertTrue(self.rig.store.put_if_match(key, new.encode() if isinstance(new, str) else new, g[1]))
    def snapshot(self, fk): return ([(x.seq, x.record_hash) for x in self.rig.journals.journal(fk.namespace()).read_from(1)], self.rig.claims._j.head().seq)
    def test_valid_cold_and_warm_retries_succeed_with_no_respend(self):
        p, fk, o = self.clean(); before = self.snapshot(fk); c = self.acc(p); self.assertEqual((c.stage, c.accepted.seq, c.matH, c.rh), ("SEPARATED_ACCEPTED", o.accepted.seq, o.matH, o.rh)); self.assertEqual(c.matH, o.accepted.body()["materialization_hash"]); self.assertEqual(self.snapshot(fk), before)
    def test_forged_zero_materialization_pointer_is_refused_not_accepted(self):
        p, fk, o = self.clean(); before = self.snapshot(fk); self.repoint("sep/mat-by-manifest/" + self.mh, ZERO); self.assertTrue(self.rig.store.put_if_absent("sep/ver-by-mat/" + ZERO, o.rh.encode()))
        r = self.acc(p); self.assertIsNone(r.accepted); self.assertTrue(r.stage.startswith("SEP_CALLER_ACCEPTED_RECORD_NOT_BOUND:ACCEPTED_RECORD_BINDING_MISMATCH"), r.stage); self.assertEqual(self.snapshot(fk), before)
    def test_wrong_verification_pointer_control_refuses(self):
        p, fk, o = self.clean(); self.repoint("sep/ver-by-mat/" + o.matH, "f" * 64); r = self.acc(p); self.assertIsNone(r.accepted); self.assertIn("ACCEPTED_RECORD_BINDING_MISMATCH", r.stage)
    def _alter(self, prefix, which):
        p, fk, o = self.clean(); k = prefix + getattr(o, which); g = self.rig.store.get(k); self.assertTrue(self.rig.store.put_if_match(k, b'{"x": 1}', g[1])); r = self.acc(p)
        self.assertIsNone(r.accepted, r.stage); self.assertTrue(r.stage.startswith("SEP_CALLER_ACCEPTED_RECORD_NOT_BOUND:"), r.stage); return r.stage
    def test_altered_verification_receipt_is_refused_not_skipped(self): self._alter("sep/verification/", "rh")
    def test_altered_materialization_record_is_refused_not_skipped(self): self._alter("sep/materialization/", "matH")
    def test_absent_accepted_materialization_copy_is_refused(self):
        p, fk, o = self.clean(); k = "accepted-materialization/" + o.matH; real = self.rig.store.get
        self.rig.store.get = lambda x, *a, **kw: None if x == k else real(x, *a, **kw)
        try: r = self.acc(p)
        finally: self.rig.store.get = real
        self.assertIsNone(r.accepted); self.assertIn("SEP_CALLER_ACCEPTED_MATERIALIZATION_ABSENT", r.stage)
    def test_the_consumption_witness_is_required_after_acceptance_never_skipped(self):
        p, fk = self.pkg("1", 3, 1); real = self.rig.claims.consumed_record; self.rig.claims.consumed_record = lambda cid: None          # a witness that cannot be read AFTER acceptance
        try: o = self.acc(p)
        finally: self.rig.claims.consumed_record = real
        self.assertIsNone(o.accepted); self.assertIn("SEP_CALLER_CLAIM_WITNESS_ABSENT", o.stage)
    def test_run_own_status_alone_never_makes_success(self):
        p, fk = self.pkg("1", 3, 1); calls = []
        class Fake:
            def run_until_idle(self, limit): return []                                            # no job ever reports DONE
        from stage_a.ops.separated_caller import SeparatedAcceptor
        from stage_a.tracker.quant_intake_adapter import admit
        from .fixtures import ANCHOR, SIM_CONF
        o = SeparatedAcceptor(Fake(), type("Q", (), {"submit": lambda s, j: calls.append(j)})(), self.rig.store, self.rig.journals, self.rig.claims, ANCHOR, lambda q: admit(q, accepted_fit_generations=self.rig.fits, conformance=SIM_CONF), reacquire_claims=lambda: self.rig.claims._j.acquire_epoch())(p)
        self.assertIsNone(o.accepted); self.assertTrue(o.stage.startswith("SEP_CALLER_JOB_NOT_DONE")); self.assertEqual(len(self.accepted(fk)), 0)
if __name__ == "__main__": unittest.main()
