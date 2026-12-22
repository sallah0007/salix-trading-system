"""R111 10/11 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): profile `SIM_STRICT_CONNECTED_V5` = V4 + ONE supplied RESPONSE GATE called by the ACTUAL connected route before EVERY consumer effect (each fresh leg, its receipt, the consumed record, the actual record / issue / consumer receipt, incl. resume). The gate must answer exactly True. Manager finding (R110 item 24): with a,b unresolved the parent response cannot be issued (`RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED`) yet both consumers consumed c and received. Here a REAL `ResponseIssuer` (test_r56 Agg fixture, its own SIM world) is the gate source: an unresolved or unissued parent holds the real feed BEFORE any delivery. LABEL: the issuer world is the Agg fixture, NOT the feed's own Gateway; real a/b resolution through the feed's Gateway and the settled a,b,c construction are OPEN. NOT built: durable response issue per feed operation, readback across replacement at final receipt."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_strict_profile as SP
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r107_source import run, code
from .r126_clock import AV_CLOCK
from .test_r110_connected import Closure
from .test_r109_failed import FID
from .test_r56_step1_batch106_g4_aggregate_issue import Agg, KINDS
_KEEP = []
def setUpModule():      # R111: standalone-run parity with the package conftest; this is the EXPLICIT legacy-fixture label, NOT real settlement (real a,b,c settlement is OPEN, see the R111 closeout)
    from stage_a.gateway import contracts as _G
    _KEEP.append(_G.SimulatedGateway.legacy_fixture_scope)
    if _G.SimulatedGateway.legacy_fixture_scope is None: _G.SimulatedGateway.legacy_fixture_scope = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"
def tearDownModule():
    from stage_a.gateway import contracts as _G
    _G.SimulatedGateway.legacy_fixture_scope = _KEEP.pop()
class Gate(unittest.TestCase):
    def v5(self, k, gate):
        c = Closure(); from .test_r107_source import make
        from .test_r107_facts import table; from .test_r107_profile import ed; from .test_r108_receipts import receipts, CONTRACTS
        return SP.enter(make(k), steps=F.STEPS, facts=table(), expected_delivery=ed(k), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=lambda: (), failed_closure={FID: ()}, response_gate=gate)
    def counted(self, f):
        n = {"deliver": 0}; real = f.r.ports["deliver"]
        def dl(*a, **kw): n["deliver"] += 1; return real(*a, **kw)
        f.r.ports["deliver"] = dl; return n
    def test_1_a_true_gate_completes_and_is_asked_before_every_effect(self):
        for k in ("fw", "ml"):
            seen = []
            def rec(kind, where, seen=seen): seen.append((kind, where)); return True
            f = self.v5(k, rec); self.assertIsNone(code(run, f, k), k); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", k)
            self.assertTrue(any(w.startswith("LEG") for _, w in seen) and any(w.startswith("RECEIPT") for _, w in seen) and any(w.startswith("PROGRESS") for _, w in seen), seen)
            self.assertGreaterEqual(len(seen), 4)
    def test_2_a_false_none_or_raising_gate_holds_before_any_delivery(self):
        for label, gate in (("false", lambda *a: False), ("none", lambda *a: None), ("truthy", lambda *a: 1), ("raises", lambda *a: 1 / 0)):
            for k in ("fw", "ml"):
                f = self.v5(k, gate); n = self.counted(f); c = code(run, f, k); self.assertIn(c, ("SIM_FEED_RESPONSE_NOT_ISSUED_OR_NOT_CURRENT_HELD", "SIM_FEED_RESPONSE_GATE_UNREADABLE_HELD"), (label, k)); self.assertEqual(n["deliver"], 0, (label, k)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED")
    def test_3_a_response_that_stops_being_current_after_the_first_leg_holds_the_second(self):
        ok = [True]; f = self.v5("fw", lambda kind, where: ok[0]); n = self.counted(f)
        def st(l):
            if l == "legFW_done": ok[0] = False
        self.assertEqual(code(run, f, "fw", stages=st), "SIM_FEED_RESPONSE_NOT_ISSUED_OR_NOT_CURRENT_HELD"); self.assertEqual(n["deliver"], 1, "the FW effect is kept honestly; ML never delivered")
    def test_4_the_gate_cannot_be_removed_or_rebound(self):
        f = self.v5("fw", lambda *a: True); f._gate_port = None; self.assertEqual(code(run, f, "fw"), "SIM_FEED_RESPONSE_GATE_REMOVED_HELD")
        g = self.v5("fw", lambda *a: True)
        with self.assertRaises(Refusal) as cm: g.bind_response_gate(lambda *a: True)
        self.assertEqual(cm.exception.code, "SIM_FEED_RESPONSE_GATE_REBOUND_HELD")
    def test_5_a_real_response_issuer_is_the_gate_source_unissued_parent_holds_before_delivery(self):
        for kind in KINDS:
            a = Agg(kind, durable=InMemoryObjectStore()); iss = a.issuer(); iss.bind_outcomes = True; state = {"issued": False}
            def gate(k, w, a=a, iss=iss, state=state):
                if not state["issued"]:
                    a.issue(iss, a.decl()); state["issued"] = True      # the REAL issuer issues the parent once, then reads it back
                return iss.recover("rqM").package_hash is not None
            f = self.v5("fw", gate); self.assertIsNone(code(run, f, "fw"), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
            def closed(k, w, iss=Agg(kind, durable=InMemoryObjectStore()).issuer()): return iss.recover("rqM").package_hash is not None      # a parent that was NEVER issued
            g = self.v5("fw", closed); n = self.counted(g); c = code(run, g, "fw"); self.assertIsNotNone(c, kind); self.assertEqual(n["deliver"], 0, "no consumer effect without the issued parent"); self.assertNotEqual(g.read()["status"], "COMPLETE_VERIFIED")
if __name__ == "__main__": unittest.main()
