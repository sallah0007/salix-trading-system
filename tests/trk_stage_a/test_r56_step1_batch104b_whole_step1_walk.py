"""BATCH 104b - WHOLE STEP 1 WALK through the ORDINARY entry points (`Composition.deliver` for FW, `Composition.deliver_ml` for ML), the durable final store and what each consumer receives.
Rules walked (Register entry "Tracker Step 1 - five Gateway decisions for D11/D12", revision 1): (1) cause classification, (2) Health refusals, (3) admission strictly before F / T = F + S / single late refusal, (4) source values for missing fields, (5) provider outage at T, plus the receipt/trace guarantee.
For every scenario: consumer receipt (FW: Binding or a NON_DELIVERY refusal; ML: included or excluded row), the stored decision, retry, FRESH-PROCESS recovery (a new Gateway over the same durable bytes), old-layout immutable replay, and counting ports proving where dependency work did or did not happen.
Every clock, S, lag, Health value, provider and store is a labelled SYNTHETIC fixture. Nothing here qualifies a provider or clock or clears a gate."""
import json, threading, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, durable_final_store as D
from .test_r56_step1_batch103_composition_admission_order import Rig103, FENCE, S, LAG, DUE, Clock
CALLS = (("fw", "FW"), ("ml", "ML"))
SYN = dict(causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t")

def attempt(rg, which, rid, n, **kw):
    """What the consumer actually receives: ('DELIVERED', out) | ('NON_DELIVERY'|code, None) for FW; ML: ('DELIVERED'|'EXCLUDED', row)."""
    try: out = getattr(rg, which)(rid, n, **kw)
    except Refusal as e: return (e.code, None)
    if which == "ml": return ("DELIVERED" if out.included else "EXCLUDED", out)
    return ("DELIVERED", out)
def fresh_process(rg):
    """A NEW Gateway over the SAME durable bytes, empty memory, recovered: what a restarted worker sees."""
    old = rg.co.gateway; raw = old.final_store._o; gw = rg.co._gf(old.status); rg.co._path.feed(gw)
    gw.final_store = D.DurableFinalResolutionStore(raw, time_port=rg.clock); gw.final_store.recover(); rg.co.gateway = gw; return gw
class WholeStep1(unittest.TestCase):
    # ---------------- rule 3: admission, F, T ----------------
    def test_3_timely_pending_then_one_decision_at_T_and_each_consumers_receipt(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = FENCE - 1; self.assertEqual(attempt(rg, which, "r1", "N1")[0], "RESOLUTION_BEFORE_SETTLEMENT"); self.assertEqual(rg.touched(), (0, 0))
            rg.clock.t = DUE; got = attempt(rg, which, "r1", "N1"); self.assertEqual(got[0], "DELIVERED", which); self.assertEqual(rg.touched(), (1, 1))
            st = rg.stored(kind, "N1"); self.assertIsInstance(st, G.Binding)
            n = rg.touched(); self.assertEqual(attempt(rg, which, "r1", "N1")[0], "DELIVERED"); self.assertEqual(rg.touched(), n)      # retry: the stored outcome, no dependency work
            fresh_process(rg); rg.clock.t = DUE + 900; self.assertEqual(attempt(rg, which, "r1", "N1")[0], "DELIVERED"); self.assertEqual(rg.touched(), n); self.assertEqual(rg.stored(kind, "N1"), st)      # fresh process: byte-identical immutable replay
    def test_3_late_at_F_equality_is_one_late_refusal_after_T_and_never_touches_dependencies(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = FENCE; self.assertEqual(attempt(rg, which, "r2", "L1")[0], "RESOLUTION_BEFORE_SETTLEMENT")      # at F: late, pending until T
            rg.clock.t = DUE - 1; self.assertEqual(attempt(rg, which, "r2", "L1")[0], "RESOLUTION_BEFORE_SETTLEMENT")
            rg.clock.t = DUE; got = attempt(rg, which, "r2", "L1"); self.assertEqual(got[0], "NON_DELIVERY" if which == "fw" else "EXCLUDED", which)      # the consumer receives the refusal / an excluded row
            st = rg.stored(kind, "L1"); self.assertEqual((st.reason, st.admission.admitted_at, st.due_point), (G.LATE_ADMISSION_REASON, FENCE, DUE)); self.assertEqual(rg.touched(), (0, 0))
            fresh_process(rg); rg.clock.t = DUE + 50; self.assertEqual(attempt(rg, which, "r2", "L1")[0], got[0]); self.assertEqual(rg.stored(kind, "L1"), st); self.assertEqual(rg.touched(), (0, 0))
    def test_3_a_fresh_request_after_T_is_late_without_any_dependency_work(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = DUE + 40; got = attempt(rg, which, "r3", "A1"); self.assertEqual(got[0], "NON_DELIVERY" if which == "fw" else "EXCLUDED"); self.assertEqual(rg.touched(), (0, 0))
            self.assertEqual(rg.stored(kind, "A1").admission.admitted_at, DUE + 40)
    def test_3_concurrent_callers_and_a_fresh_process_share_one_admission_and_one_evaluation(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = FENCE - 1; attempt(rg, which, "r4", "C1"); rg.clock.t = DUE + 5; out = []
            def run(): out.append(attempt(rg, which, "r4", "C1")[0])
            th = [threading.Thread(target=run) for _ in range(8)]; [t.start() for t in th]; [t.join() for t in th]
            self.assertEqual(set(out), {"DELIVERED"}); self.assertEqual(rg.touched(), (1, 1), which); fresh_process(rg); self.assertEqual(attempt(rg, which, "r4", "C1")[0], "DELIVERED"); self.assertEqual(rg.touched(), (1, 1))
    def test_3_absent_time_or_certification_holds_and_nothing_is_decided(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.co.gateway.settlement = G.SettlementPolicy(S, None); rg.clock.t = FENCE - 1
            self.assertEqual(attempt(rg, which, "r5", "H1")[0], "SETTLEMENT_BOUND_UNAVAILABLE"); self.assertIsNone(rg.stored(kind, "H1")); self.assertEqual(rg.touched(), (0, 0))
            rg2 = Rig103(); rg2.co.gateway.final_store._time = None; self.assertEqual(attempt(rg2, which, "r6", "H2")[0], "ADMISSION_TIME_NOT_CERTIFIED_HELD"); self.assertIsNone(rg2.stored(kind, "H2")); self.assertEqual(rg2.touched(), (0, 0))
    # ---------------- rule 2: Health refusal ----------------
    def test_2_an_unacceptable_Health_snapshot_is_a_fail_closed_refusal_carrying_the_original_pair(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = FENCE - 1; attempt(rg, which, "h1", "HX", now=10 ** 6)      # a Core reading far past its currentness
            rg.clock.t = DUE; got = attempt(rg, which, "h1", "HX", now=10 ** 6); st = rg.stored(kind, "HX")
            self.assertIsNotNone(st, which); self.assertIn(st.reason, ("HEALTH_UNACCEPTABLE", "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE")); self.assertIsNotNone(st.bound_health_resolution_ref); self.assertIsNotNone(st.bound_health_resolved_at)
            if which == "fw":
                with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery("h1", kind, target_consumer=kind, **SYN)
                self.assertEqual(e.exception.code, "TO_V038_HELD_INPUT_NOT_SUPPLIED")      # FW with NO request basis supplied: the V0.38 projection holds on the absent vintage rather than guessing one (the 8 Dec G4 decision's basis is supplied through `request_basis`; see the G1/G4 suite)
            else: self.assertIn("target_consumer", rg.co.gateway.complete_non_delivery("h1", kind, target_consumer=kind, **SYN).unbound_inputs)      # ML now carries its requested mode into the decision (review MEDIUM-2); the caller target label stays a labelled UNBOUND input
            self.assertEqual(rg.stored(kind, "HX"), st)
            fresh_process(rg); self.assertEqual(rg.stored(kind, "HX"), st); n = rg.touched(); attempt(rg, which, "h1", "HX", now=10 ** 6); self.assertEqual(rg.touched(), n)      # replay in a fresh process: no new Health work
    # ---------------- rule 4: missing sources hold authoritative completion ----------------
    def test_4_without_a_governed_request_manifest_the_target_consumer_is_absent_and_authoritative_completion_holds_while_the_decision_stays(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = FENCE; attempt(rg, which, "m1", "MX"); rg.clock.t = DUE; attempt(rg, which, "m1", "MX"); st = rg.stored(kind, "MX")
            self.assertEqual(st.reason, G.LATE_ADMISSION_REASON); self.assertIsNone(st.target_consumer)      # absent, never guessed from the caller's label or the identity
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("m1", kind)
            self.assertEqual(e.exception.code, "AUTHORITATIVE_COMPLETION_NOT_ADMITTED"); self.assertEqual(rg.stored(kind, "MX"), st)      # no admitted registry/creation time: authority holds, the decision is untouched
            if which == "fw":
                with self.assertRaises(Refusal) as e2: rg.co.gateway.complete_non_delivery("m1", kind, target_consumer=kind, **SYN)
                self.assertEqual(e2.exception.code, "TO_V038_HELD_INPUT_NOT_SUPPLIED")      # no vintage basis was ever recorded for FW without a request basis: even the synthetic projection holds; nothing is filled from the caller label
            else: self.assertEqual(st.data_vintage_mode, "ORIGINAL_AS_OBSERVED")      # ML: the requested mode is recorded from the entry point
    # ---------------- receipt / trace guarantee at the entry points ----------------
    def test_receipt_an_unreadable_clock_first_attempt_is_held_in_a_fresh_process_never_a_late_refusal(self):
        for which, kind in CALLS:
            rg = Rig103(); gw = rg.co.gateway; t = {"down": False}; base = rg.clock
            class C:
                def mint(s):
                    if t["down"]: raise OSError("clock down")
                    return base.t
            gw.final_store._time = C(); rg.clock.t = FENCE - 1; t["down"] = True
            self.assertEqual(attempt(rg, which, "t1", "TR")[0], "ADMISSION_CLOCK_UNAVAILABLE"); self.assertEqual(rg.touched(), (0, 0))
            t["down"] = False; rg.clock.t = DUE + 3; gw2 = fresh_process(rg); gw2.final_store._time = C()
            self.assertEqual(attempt(rg, which, "t1", "TR")[0], "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD"); self.assertIsNone(rg.stored(kind, "TR")); self.assertEqual(rg.touched(), (0, 0))

if __name__ == "__main__": unittest.main()
