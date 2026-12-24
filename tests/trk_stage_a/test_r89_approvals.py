"""R89 item 7 (SIM; CODER_AUTHORED_EXECUTION; all schedules/ids/times are SYNTHETIC test parameters, no policy adopted). BASELINE on R88 code BEFORE repair (Manager): an id USED at 15 and reopened over the shared stores was reused at 20 as PAUSE_OVERRIDE (raw and derived both wrote; the override was never claimed); a fresh override stayed reusable for a second effect. Repair: every applicable authorisation of an effect is claimed once (pause overrides bound to purpose and subject), ids of one effect must be distinct, all are peeked before any is claimed, an exact retry is idempotent."""
import threading, unittest
from stage_a.errors import Refusal, UnknownCommit
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.candidate_s3a import sim_recording as R
from .test_r83_recording_policy import POL, ap, W as W83, code
def dap(kind, t, i, **o): return ap(kind, t, i, "F1", formula_version="v1", source_view="sv", **o)
class W(W83):
    def __init__(self, audit=None, derived=None, c=None, pol=None):
        super().__init__(); self.pol = pol or POL; self.audit = audit if audit is not None else InMemoryObjectStore(); self.dstore = derived if derived is not None else InMemoryObjectStore()
        if c is not None: self.c = c
        self.reopen()
    def reopen(self): self.r = R.SimRecorder(lambda inst, tf, bar, av: __import__("tests.trk_stage_a.test_r80_s0_observation_composition", fromlist=["put"]).put(self.c, tf, bar, av, instrument=inst)[0], {POL.ref: self.pol}, lambda i, t, at: True, derived_store=self.dstore, audit_store=self.audit)
    def sd(self, t, appr, value=1.5, wall=None): return self.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", t, t if wall is None else wall, value, approvals=appr, formula_version="v1", source_view="sv")
    def claims(self): return len(self.audit.list_prefix("sim-recording/audit/"))
class T(unittest.TestCase):
    def test_1_manager_case_a_spent_id_cannot_become_a_pause_override_after_reopen_on_either_route(self):
        w = W(); self.assertEqual(w.rec("a15", 15, approvals=(ap("ON_DEMAND", 15, "USED"),)), "NEW"); w2 = W(w.audit, w.dstore, w.c); n = w2.n()
        self.assertEqual(code(w2.rec, "a20", 20, approvals=(ap("PAUSE_OVERRIDE", 20, "USED"),)), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(w2.n(), n)
        self.assertEqual(code(w2.sd, 20, (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-1"), ap("PAUSE_OVERRIDE", 20, "USED"))), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(len(w2.dstore.list_prefix("sim-recording/derived/")), 0)
        self.assertEqual(w2.claims(), 1)      # nothing but the original USED claim: the loser claimed nothing
    def test_2_a_fresh_override_serves_one_effect_and_an_exact_retry_is_idempotent(self):
        w = W(); ov = ap("PAUSE_OVERRIDE", 20, "OV-1"); self.assertEqual(w.rec("a20", 20, approvals=(ov,)), "NEW"); n = w.n(); w2 = W(w.audit, w.dstore, w.c)
        self.assertIn(w2.rec("a20", 20, approvals=(ov,)), ("NEW", "IDEMPOTENT_REPEAT")); self.assertEqual(w2.n(), n)                    # exact retry: no second observation
        self.assertEqual(code(w2.sd, 20, (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-1"), ov)), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(code(w2.rec, "b20", 20, approvals=(ov,)), "SIM_RECORDING_APPROVAL_ID_REUSED")
    def test_3_derived_at_a_paused_time_claims_override_calculate_and_persist_once_and_retry_is_the_original(self):
        w = W(); ap3 = (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-1"), ap("PAUSE_OVERRIDE", 20, "OV-1")); r1 = w.sd(20, ap3); self.assertEqual(w.claims(), 3); w2 = W(w.audit, w.dstore, w.c); self.assertEqual(w2.sd(20, ap3), r1); self.assertEqual(w2.claims(), 3)
        self.assertEqual(code(w2.sd, 20, ap3, 9.0), "SIM_RECORDING_APPROVAL_ID_REUSED")      # same ids, other value: REUSED before the conflict question
        self.assertEqual(code(w2.sd, 20, (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-2"), ap("PAUSE_OVERRIDE", 20, "OV-2")), 9.0), "SIM_RECORDING_DERIVED_CONFLICT_HELD"); self.assertEqual(w2.claims(), 3)      # fresh ids, other value at the key: the original stands and nothing new is claimed
    def test_4_one_id_for_two_roles_is_refused_before_any_claim(self):
        w = W(); self.assertEqual(code(w.sd, 10, (dap("CALCULATE", 10, "SAME"), dap("PERSIST_DERIVED", 10, "SAME"))), "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD"); self.assertEqual(w.claims(), 0)
        self.assertEqual(code(w.sd, 20, (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-1"), ap("PAUSE_OVERRIDE", 20, "C-1"))), "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD"); self.assertEqual(w.claims(), 0)
    def test_5_calculation_alone_and_on_demand_alone_cannot_persist(self):
        w = W(); self.assertEqual(code(w.sd, 10, (dap("CALCULATE", 10, "C-1"),)), "SIM_RECORDING_PERSIST_NOT_APPROVED"); self.assertEqual(code(w.sd, 10, (ap("ON_DEMAND", 10, "OD"),)), "SIM_RECORDING_CALCULATE_NOT_APPROVED"); self.assertEqual((w.claims(), len(w.dstore.list_prefix("sim-recording/derived/"))), (0, 0))
    def test_6_an_interrupted_claim_sequence_is_completed_by_the_exact_retry_once(self):
        w = W(); ap3 = (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-1"), ap("PAUSE_OVERRIDE", 20, "OV-1")); st = w.audit; o = st.put_if_absent; n = [0]
        def flaky(k, b):
            n[0] += 1
            if n[0] == 5: raise OSError("interrupted after the first claim")      # R93: puts 1-2 are the two exclusive RESERVATIONS, put 3 the output-key DECISION, put 4 the first claim, put 5 the second claim
            return o(k, b)
        st.put_if_absent = flaky
        try: self.assertEqual(code(w.sd, 20, ap3), "SIM_RECORDING_STORE_WRITE_FAILED_HELD")
        finally: st.put_if_absent = o
        self.assertEqual(w.claims(), 1); self.assertEqual(len(w.dstore.list_prefix("sim-recording/derived/")), 0)
        w2 = W(w.audit, w.dstore, w.c); r = w2.sd(20, ap3); self.assertEqual((w2.claims(), len(w2.dstore.list_prefix("sim-recording/derived/"))), (3, 1)); self.assertEqual(w2.sd(20, ap3), r)
    def test_7_lost_acknowledgement_on_a_claim_reconciles_by_exact_content_without_a_second_effect(self):
        w = W(); ap3 = (dap("CALCULATE", 10, "C-1"), dap("PERSIST_DERIVED", 10, "P-1")); st = w.audit; o = st.put_if_absent
        def lost(k, b): o(k, b); raise OSError("lost ack")
        st.put_if_absent = lost
        try: self.assertEqual(code(w.sd, 10, ap3), "SIM_RECORDING_STORE_WRITE_FAILED_HELD")
        finally: st.put_if_absent = o
        r = W(w.audit, w.dstore, w.c).sd(10, ap3); self.assertTrue(r); self.assertEqual(len(w.dstore.list_prefix("sim-recording/derived/")), 1)
    def test_8_two_recorders_racing_for_one_override_id_exactly_one_effect(self):
        base = W(); outs = []; bar = threading.Barrier(2)
        def go(bn):
            w = W(base.audit, base.dstore, base.c)
            try: bar.wait(); outs.append(w.rec(bn, 20, approvals=(ap("PAUSE_OVERRIDE", 20, "OV-R"),)))
            except Refusal as e: outs.append(e.code)
        ts = [threading.Thread(target=go, args=(b,)) for b in ("x20", "y20")]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertIn(sorted(o for o in outs), (sorted(["NEW", "SIM_RECORDING_APPROVAL_ID_REUSED"]), sorted(["NEW", "SIM_RECORDING_APPROVAL_CONTENDED_HELD"]))); self.assertEqual(base.claims(), 1)      # R92: a loser that meets the winner's LIVE reservation is CONTENDED (retryable); once the winner has claimed, the same loser is REUSED
        loser = "x20" if "x20" not in [k for k in ()] else "y20"; self.assertEqual(code(W(base.audit, base.dstore, base.c).rec, "z20", 20, approvals=(ap("PAUSE_OVERRIDE", 20, "OV-R"),)), "SIM_RECORDING_APPROVAL_ID_REUSED")
    def test_9_malformed_approvals_are_ignored_not_claimed(self):
        w = W(); bad = R.Approval(kind="PAUSE_OVERRIDE", policy_ref="POLICY-SIM-1", version=True, scope=(("XAUUSD", "H1"),), approval_id="OVx", original_time=20)
        self.assertEqual(code(w.rec, "a20", 20, approvals=(bad,)), "SIM_RECORDING_PAUSED_HELD"); self.assertEqual(w.claims(), 0)
    def test_10_backfill_is_a_separate_later_documented_write_never_retrospective_eligibility(self):
        w = W(); self.assertEqual(w.r.backfill("POLICY-SIM-1", 1, "XAUUSD", "H1", "h5", 5, 22, ap("BACKFILL", 5, "BF-1", "h5")), "NEW")
        o = w.c.observations_for("XAUUSD")[0]; self.assertEqual(o[2], 22)      # availability is the actual LATER write time
        self.assertEqual(code(w.r.backfill, "POLICY-SIM-1", 1, "XAUUSD", "H1", "h5", 5, 22, ap("BACKFILL", 5, "BF-1", "other")), "SIM_BACKFILL_NOT_AUTHORIZED"); self.assertEqual(code(w.rec, "h6", 5), "SIM_RECORDING_NOT_A_SCHEDULED_TIME")
    def test_11_an_unscheduled_paused_time_needs_both_claims_distinct_and_a_conflict_claims_nothing(self):
        pol = R.SimPolicy("POLICY-SIM-1", 1, POL.pairs, "AUTOMATIC", (10, 20, 30), 25, (15,)); w = W(pol=pol)
        self.assertEqual(code(w.rec, "a15", 15, approvals=(ap("ON_DEMAND", 15, "X"), ap("PAUSE_OVERRIDE", 15, "X"))), "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD"); self.assertEqual((w.claims(), w.n()), (0, 0))
        w.audit.put_if_absent(R.SimRecorder._akey("USED"), b"other-content-digest")
        self.assertEqual(code(w.rec, "a15", 15, approvals=(ap("ON_DEMAND", 15, "OD-9"), ap("PAUSE_OVERRIDE", 15, "USED"))), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual((w.claims(), w.n()), (1, 0))      # the fresh ON_DEMAND was NOT claimed by the loser
        self.assertEqual(w.rec("a15", 15, approvals=(ap("ON_DEMAND", 15, "OD-9"), ap("PAUSE_OVERRIDE", 15, "OV-9"))), "NEW"); self.assertEqual(w.claims(), 3)
if __name__ == "__main__": unittest.main()
