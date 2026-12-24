"""R110 item 13 NEW (04/13 and 07/08/09 timing; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the Manager repro on R109 - a failed subject appended, or a second matching contract registered, at finalFW_before_receipt / legFW_done / finalML_before_receipt / legML_done (pair) and finalML_before_receipt / legML_done / consumed (solo) - still delivered ML and issued both receipts. Now the route calls the strict-profile `pre_effect` port before EVERY fresh leg and before its receipt, and the feed gates the recording of the consumed identities: scoped receipts are re-resolved and the shared failed-subject source is asked for THAT leg NOW. Completed earlier effects are kept honestly (not rolled back); the next effect is held. Profile V4 = V3 + a SUPPLIED dependency closure (replaces the fixture-only closure). NOT built: durable incident/escalation, shared seal across processes (OPEN)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_strict_profile as SP
from .test_r107_source import make, run, code
from .r126_clock import AV_CLOCK
from .test_r107_facts import table
from .test_r107_profile import ed
from .test_r108_receipts import receipts, CONTRACTS, FP
from .test_r109_failed import strict3, FID
TIMINGS = {"fw": ("finalFW_before_receipt", "legFW_done", "finalML_before_receipt", "legML_done"), "ml": ("finalML_before_receipt", "legML_done", "consumed")}
def late(f): f.w.obs.register_contract("SRC-C2", "v1", FP, 10, True)
def legs(f):
    op = f.r.ledger.op_get(f.op); return {} if op is None else {k: v["state"] for k, v in op["legs"].items()}
_KEEP = []
def setUpModule():      # R111: standalone-run parity with the package conftest; this is the EXPLICIT legacy-fixture label, NOT real settlement (real a,b,c settlement is OPEN, see the R111 closeout)
    from stage_a.gateway import contracts as _G
    _KEEP.append(_G.SimulatedGateway.legacy_fixture_scope)
    if _G.SimulatedGateway.legacy_fixture_scope is None: _G.SimulatedGateway.legacy_fixture_scope = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"
def tearDownModule():
    from stage_a.gateway import contracts as _G
    _G.SimulatedGateway.legacy_fixture_scope = _KEEP.pop()
class Timing(unittest.TestCase):
    def test_1_a_failed_subject_appended_at_every_timing_holds_the_next_effect_both_feeds(self):
        for k, labels in TIMINGS.items():
            for lab in labels:
                fail = []; f = strict3(k, lambda: tuple(fail))
                def st(l, fail=fail, lab=lab):
                    if l == lab: fail.append(FID)
                c = code(run, f, k, stages=st); self.assertIsNotNone(c, (k, lab)); self.assertIn("FAILED_SUBJECT", c.replace("PROVEN_DEPENDENCY_ON_FAILED_SUBJECT", "FAILED_SUBJECT"), (k, lab)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", (k, lab))
    def test_2_the_pair_keeps_the_completed_fw_leg_and_never_starts_the_ml_leg(self):
        fail = []; f = strict3("fw", lambda: tuple(fail))
        def st(l):
            if l == "legFW_done": fail.append(FID)
        self.assertIsNotNone(code(run, f, "fw", stages=st)); s = legs(f); self.assertEqual(s.get("FW"), "DONE", "the completed FW effect is kept honestly"); self.assertNotEqual(s.get("ML"), "DONE")
    def _count(self, f):
        calls = {"deliver": 0, "receipt": 0}
        for n in calls:
            real = f.r.ports[n]
            def w(*a, real=real, n=n, **kw): calls[n] += 1; return real(*a, **kw)
            f.r.ports[n] = w
        return calls
    def test_2b_the_next_delivery_and_the_next_receipt_are_never_attempted_after_the_failure(self):
        fail = []; f = strict3("fw", lambda: tuple(fail)); c = self._count(f)
        def st(l):
            if l == "legFW_done": fail.append(FID)
        self.assertIsNotNone(code(run, f, "fw", stages=st)); self.assertEqual(c["deliver"], 1, "only the FW leg (before the failure) was delivered; the ML leg never"); self.assertEqual(c["receipt"], 1)
        fail2 = []; g = strict3("fw", lambda: tuple(fail2)); c2 = self._count(g); real = g.r.ports["deliver"]
        def dl(*a, **kw): o = real(*a, **kw); fail2.append(FID); return o      # the subject fails AFTER the leg is delivered and BEFORE its receipt
        g.r.ports["deliver"] = dl
        self.assertIsNotNone(code(run, g, "fw")); self.assertEqual(c2["receipt"], 0, "no leg receipt was written after the failed subject appeared"); self.assertNotEqual(g.read()["status"], "COMPLETE_VERIFIED")
    def test_3_a_late_second_contract_at_every_timing_holds_the_next_effect_both_feeds(self):
        for k, labels in TIMINGS.items():
            for lab in labels:
                # R111 dated edit: the solo `consumed` case is NO LONGER skipped (R110 wrongly claimed no later effect: the consumer receipt is a later effect, now gated)
                f = strict3(k, lambda: ())
                def st(l, f=f, lab=lab):
                    if l == lab: late(f)
                c = code(run, f, k, stages=st); self.assertIsNotNone(c, (k, lab)); self.assertIn("MULTI_MATCH", c, (k, lab)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", (k, lab))
    def test_4_unrelated_and_untouched_positives_still_complete(self):
        for k in ("fw", "ml"):
            f = strict3(k, lambda: (b"other-subject-xx",)); self.assertIsNone(code(run, f, k), k); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", k)
class Closure(unittest.TestCase):
    DEP = b"dependency-id-xx"
    def v4(self, k, fn, closure): return SP.enter(make(k), steps=F.STEPS, facts=table(), expected_delivery=ed(k), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=fn, failed_closure=closure)
    def test_5_a_failed_dependency_in_the_supplied_closure_blocks_and_an_unrelated_one_passes(self):
        for k in ("fw", "ml"):
            c = code(run, self.v4(k, lambda: (self.DEP,), {FID: (self.DEP,), self.DEP: ()}), k); self.assertIsNotNone(c, k)
            f = self.v4(k, lambda: (b"unrelated-xxxxxx",), {FID: (self.DEP,), self.DEP: ()}); self.assertIsNone(code(run, f, k), k); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", k)
            self.assertEqual(f.plan()["config"]["profile"], SP.PROFILE_V4)
            g = self.v4(k, lambda: (b"unrelated-xxxxxx",), {FID: (self.DEP,)}); self.assertIn("UNPROVEN_INDEPENDENCE", code(run, g, k) or "", "a dependency the closure does not resolve is HELD, never assumed independent")
    def test_6_a_missing_or_malformed_closure_is_held_and_v3_stays_isolated(self):
        f = make("fw")
        for bad in ({}, {b"x": ()}, {FID: ("str",)}, [FID], {FID: [1]}):
            with self.assertRaises(Refusal) as cm: f.bind_failed_subjects(lambda: (), bad)
            self.assertEqual(cm.exception.code, "SIM_FEED_FAILED_SUBJECT_CLOSURE_MALFORMED_HELD", repr(bad))
        with self.assertRaises(Refusal) as cm: SP.enter(make("fw"), steps=F.STEPS, facts=table(), expected_delivery=ed("fw"), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_closure={FID: ()})
        self.assertEqual(cm.exception.code, "SIM_STRICT_PROFILE_V4_NEEDS_THE_FAILED_SUBJECT_SOURCE_HELD")
        f3 = strict3("fw", lambda: ()); self.assertEqual(f3._profile, "SIM_STRICT_CONNECTED_V3")
if __name__ == "__main__": unittest.main()
