"""BATCH 103 item 3 (Manager review of 3a1391d8): the ORDINARY `Composition.deliver` / `deliver_ml` entry points must establish or recover the governed admission and any committed result BEFORE any dependency/Health evaluation.
A fresh late identity never evaluates dependencies; a retry of a committed window never re-reads them; a timely pending window and concurrent retries do not touch them before T. The subject guard and the consumer checks stay in place.
Counting ports (an impact supplier and Core `gateway_health`) are FIXTURES. Every clock, S, certified lag and Health value here is a labelled SYNTHETIC input; nothing qualifies a provider, a clock or a grant and no gate is touched."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, durable_final_store as D
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import composition as CO
from .test_boundaries import T as TABLES, I, _entry, R
from .test_r37_sim_publication_path import supplied, F as FEAT
from .test_r38_composition import comp, AP, code
from .test_r43_ml_integration import NONE_

FENCE, S, LAG = 20, 10, 5; DUE = FENCE + S      # FIXTURE window fence (the event time passed to deliver), settlement delay and the lag it is "certified" to cover
class Clock:
    """FIXTURE governed-time port (NOT a qualified Tracker clock)."""
    def __init__(s, t=0): s.t = t
    def mint(s): return s.t
class Esc:
    def __init__(s): s.ev = []
    def emit(s, e): s.ev.append(e)
class Impact:
    """FIXTURE impact supplier (counts `decide`)."""
    def __init__(s): s.n = 0; s.use = "ALLOW_PROVEN_INDEPENDENT"
    def decide(s, mid, kind, entry): s.n += 1; return s.use, None

class Rig103:
    def __init__(self, wired=True, scoped=False, supplied_over=None, covered=None):
        self.clock = Clock(0); self.esc = Esc(); self.impact = Impact()
        rig, pkg, fk, c, co, path = comp(); self.fk, self.c, self.co = fk, c, co
        self.health_calls = 0; orig = c.gateway_health
        def counting(*a, **k): self.health_calls += 1; return orig(*a, **k)
        c.gateway_health = counting
        def gf(proj):
            g = G.SimulatedGateway(TABLES, proj, watermark=100, health_source=c, allow_shape_only_health=False, allow_simulation_status=True)
            g.final_store = D.DurableFinalResolutionStore(InMemoryObjectStore(), time_port=self.clock)
            if wired: g.set_settlement_authority(G.SettlementPolicy(S, LAG)); g.health_escalation = self.esc
            if scoped: g.scope_legacy_fixture("TEST_LEGACY_FIXTURE_BATCH103")
            return g
        co._gf = gf
        if covered is not None: co._rc = covered      # the OWNING source's supplied row-read coverage statement (Manager 10 Dec)
        self.r = co.accept_and_publish(pkg, supplied(**(supplied_over or {})), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        c.declare_ancestry_complete(fk.key(), "src"); self.b = G.HealthBinding(FEAT, fk.feature_version, I, I); c.associate_subject(fk.key(), self.b, "assoc"); self.e = _entry(fid=FEAT, ver=fk.feature_version)
        self.kw = dict(binding=self.b, now=12, ref=R("hl"), resolved_at=11, tables=TABLES)
    def idn(self, kind, n): return FI(kind, "M-A" if kind == "FW" else "D-" + n, "XAUUSD", n)
    def fw(self, rid, n, health=True, **over):
        kw = dict(self.kw); kw.update(over)
        return self.co.deliver(rid, self.idn("FW", n), self.e, I, I, 3, FENCE, self.r, health=self.impact if health else None, consumer_manifest_id="MF1" if health else None, **kw)
    def ml(self, rid, n, health=True, **over):
        kw = dict(self.kw); kw.update(over)
        return self.co.deliver_ml(rid, self.idn("ML", n), self.e, I, I, 3, FENCE, self.r, row_id="row-" + n, generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "REQUIRED_DEPENDENCY_ABSENT"), health=self.impact if health else None, consumer_manifest_id="MF1" if health else None, **kw)
    def touched(self): return (self.impact.n, self.health_calls)
    def stored(self, kind, n): return self.co.gateway.final_store.outcome_for(self.idn(kind, n))

CALLS = ("fw", "ml")

class CompositionAdmissionOrder(unittest.TestCase):
    def go(self, rg, which, rid, n, **kw): return getattr(rg, which)(rid, n, **kw)
    def test_a_fresh_late_identity_never_evaluates_dependencies_on_either_path(self):
        for which, kind in (("fw", "FW"), ("ml", "ML")):
            rg = Rig103(); rg.clock.t = FENCE      # first governed admission AT the fence = late
            with self.assertRaises(Refusal) as x: self.go(rg, which, "r1", "L1")
            self.assertEqual(x.exception.code, "RESOLUTION_BEFORE_SETTLEMENT"); self.assertEqual(rg.touched(), (0, 0), which)      # admitted, pending: no impact, no Core Health
            rg.clock.t = DUE + 400                                                                                                 # a much later worker
            try: out = self.go(rg, which, "r1", "L1")
            except Refusal as e: out = e
            self.assertEqual(rg.touched(), (0, 0), which)                                                                          # decided late with NO dependency/Health evaluation at all
            st = rg.stored(kind, "L1"); self.assertEqual((st.reason, st.admission.admitted_at, st.due_point), (G.LATE_ADMISSION_REASON, FENCE, DUE), which)
            if which == "ml": self.assertFalse(out.included)
            else: self.assertEqual(out.code, "NON_DELIVERY")
    def test_a_timely_pending_window_is_untouched_before_T_and_evaluated_once_after_with_concurrent_retries(self):
        for which, kind in (("fw", "FW"), ("ml", "ML")):
            rg = Rig103(); rg.clock.t = FENCE - 1
            for i in range(3):
                with self.assertRaises(Refusal) as x: self.go(rg, which, "t%d" % i, "T1") if i == 0 else self.go(rg, which, "t0", "T1")
                self.assertEqual(x.exception.code, "RESOLUTION_BEFORE_SETTLEMENT"); self.assertEqual(rg.touched(), (0, 0))
            rg.clock.t = DUE - 1
            with self.assertRaises(Refusal): self.go(rg, which, "t0", "T1")
            self.assertEqual(rg.touched(), (0, 0), "still before T")
            rg.clock.t = DUE + 50; out = []; errs = []
            def run():
                try: out.append(self.go(rg, which, "t0", "T1"))
                except Exception as e: errs.append(e)
            th = [threading.Thread(target=run) for _ in range(8)]; [t.start() for t in th]; [t.join() for t in th]
            self.assertEqual(errs, [], which); self.assertEqual(len(out), 8); self.assertEqual(rg.touched(), (1, 1), which)       # ONE dependency/Health evaluation for eight concurrent callers
            st = rg.stored(kind, "T1"); self.assertIsInstance(st, G.Binding); self.assertEqual(st.fence, FENCE)
    def test_a_committed_retry_returns_the_stored_decision_without_reading_dependencies(self):
        for which in CALLS:
            rg = Rig103(); rg.clock.t = FENCE - 1
            with self.assertRaises(Refusal): self.go(rg, which, "c1", "C1")
            rg.clock.t = DUE; first = self.go(rg, which, "c1", "C1"); n = rg.touched(); self.assertEqual(n, (1, 1))
            rg.impact.use = "BLOCK_PROVEN_DEPENDENCY"                                                                              # the dependency is now blocked: a RETRY must not re-ask (the decision is final)
            again = self.go(rg, which, "c1", "C1"); self.assertEqual(rg.touched(), n); self.assertEqual(type(again), type(first))
    def test_the_subject_guard_and_the_consumer_checks_still_run_first_and_mint_no_admission(self):
        rg = Rig103(); rg.clock.t = FENCE - 1; other = _entry(fid=b"\x09" * 16, ver=rg.fk.feature_version)
        with self.assertRaises(Refusal) as x: rg.co.deliver("g1", rg.idn("FW", "G1"), other, I, I, 3, FENCE, rg.r, health=rg.impact, consumer_manifest_id="MF1", **rg.kw)
        self.assertTrue(x.exception.code.startswith("COMPOSITION_")); self.assertEqual(rg.touched(), (0, 0)); self.assertIsNone(rg.co.gateway.final_store.admission_of(rg.idn("FW", "G1")))      # refused BEFORE any admission or dependency work
        with self.assertRaises(Refusal): rg.fw("b1", "B0")                                                                          # a TIMELY window (admitted before F) is pending until T
        rg.clock.t = DUE; rg.impact.use = "BLOCK_PROVEN_DEPENDENCY"                                                                # at T the impact decision BLOCKS: with no provider attestation for T the block is HELD (O-9); nothing is recorded
        with self.assertRaises(Refusal) as y: rg.fw("b1", "B0")
        self.assertEqual(y.exception.code, "HEALTH_IMPACT_AT_SETTLEMENT_UNPROVEN_HELD"); self.assertIsNone(rg.stored("FW", "B0")); self.assertEqual(rg.touched()[0], 1)
    def test_the_ordinary_factory_default_without_settlement_holds_a_fresh_window_on_both_paths(self):
        for which, kind in (("fw", "FW"), ("ml", "ML")):
            rg = Rig103(wired=False); rg.clock.t = FENCE - 1
            with self.assertRaises(Refusal) as x: self.go(rg, which, "u1", "U1")
            self.assertEqual(x.exception.code, "SETTLEMENT_NOT_WIRED_HELD"); self.assertEqual(rg.touched(), (0, 0)); self.assertIsNone(rg.stored(kind, "U1")); self.assertIsNone(rg.co.gateway.final_store.pin_of(rg.idn(kind, "U1")))
    def test_a_scoped_legacy_fixture_may_decide_and_its_decision_is_replayed_after_the_scope_is_removed(self):
        rg = Rig103(wired=False, scoped=True); first = rg.fw("s1", "S1"); self.assertIsInstance(first, G.Binding)
        rg.co.gateway.legacy_fixture_scope = None; self.assertIsInstance(rg.fw("s1", "S1"), G.Binding)                            # immutable prior final decision replayed
        with self.assertRaises(Refusal) as x: rg.fw("s2", "S2")
        self.assertEqual(x.exception.code, "SETTLEMENT_NOT_WIRED_HELD")                                                            # but a FRESH identity holds again
    def test_the_shipped_default_of_the_gateway_is_the_governed_one(self):
        self.assertIsNone(G.SimulatedGateway._shipped_default_scope)                                                               # production code ships NO legacy scope; the test package's own scoping (conftest) is explicit and labelled
        self.assertIsNone(G.SimulatedGateway.legacy_fixture_scope)                                                                 # and this strict module runs on it
if __name__ == "__main__": unittest.main()
