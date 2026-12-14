"""R84 item 5 (SIM; CODER_AUTHORED_EXECUTION): recording-policy rehearsal hardened (exact types, time/period-bound derived approvals, pause, immutable derived results) and integrated with the ACTUAL strict derived result + reopen. No policy is adopted: every parameter is an isolated SIM number; group 23 stays NO_SOURCE_KEY. BASELINE (R83) probes are reproduced as the REFUSALS they now are."""
import copy, unittest
from stage_a.candidate_s3a import sim_recording as R
from stage_a.storage import object_store as OS, authority_class as AC
from . import test_r83_recording_policy as RP, test_r83_strict_route as S

code = RP.code; ap = RP.ap; W = RP.W
class Rec(unittest.TestCase):
    def test_1_bool_version_cannot_match_version_one_and_loose_shapes_are_ignored(self):
        w = RP.W(policies={"POLICY-SIM-1": R.SimPolicy("POLICY-SIM-1", 1, RP.P2, "ON_DEMAND")})
        self.assertEqual(code(w.rec, "a11", 11, approvals=(ap("ON_DEMAND", 11, "OD-T", version=True),)), "SIM_RECORDING_ON_DEMAND_APPROVAL_REQUIRED")          # the Manager probe: True == 1
        self.assertEqual(w.n(), 0)
        for bad in (dict(scope=[("XAUUSD", "H1")]), dict(scope=(["XAUUSD", "H1"],)), dict(original_time=True), dict(approval_id=b"x"), dict(subject=None), dict(period=[1, 2])): self.assertEqual(code(w.rec, "a11", 11, approvals=(ap("ON_DEMAND", 11, "OD-X", **bad),)), "SIM_RECORDING_ON_DEMAND_APPROVAL_REQUIRED", repr(bad))
        self.assertEqual(w.rec("a11", 11, approvals=(ap("ON_DEMAND", 11, "OD-OK"),)), "NEW")                                                       # positive control
    def test_2_derived_approvals_need_an_exact_time_or_bounded_period_and_cannot_cover_any_time_or_a_paused_time(self):
        w = W(); c, p = ap("CALCULATE", None, "C", "F"), ap("PERSIST_DERIVED", None, "P", "F")
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 11, 7.5, approvals=(c, p)), "SIM_RECORDING_CALCULATE_NOT_APPROVED"); self.assertEqual(w.r.derived, {})   # BASELINE: None-time approvals matched any time
        c10, p10 = ap("CALCULATE", 10, "C10", "F"), ap("PERSIST_DERIVED", 10, "P10", "F")
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 20, 20, 7.5, approvals=(c10, p10)), "SIM_RECORDING_CALCULATE_NOT_APPROVED")       # another time
        cp, pp = ap("CALCULATE", None, "CP", "F", period=(15, 25)), ap("PERSIST_DERIVED", None, "PP", "F", period=(15, 25))
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 20, 20, 7.5, approvals=(cp, pp)), "SIM_RECORDING_PAUSED_HELD")                      # inside the period but PAUSED
        ov = ap("PAUSE_OVERRIDE", 20, "OV"); self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 20, 20, 7.5, approvals=(cp, pp, ov)), (7.5, 20))
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 30, 30, 7.5, approvals=(cp, pp)), "SIM_RECORDING_POLICY_EXPIRED")                  # expiry stays enforced
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 7.5, approvals=(cp, pp)), "SIM_RECORDING_CALCULATE_NOT_APPROVED")               # outside the period
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 11, 7.5, approvals=(c10, p10)), (7.5, 11))                                                # exact time, later wall: positive control
    def test_3_formula_version_and_source_view_are_bound(self):
        w = W(); c = lambda **k: ap("CALCULATE", 10, "C" + str(k), "F", **k); p = lambda **k: ap("PERSIST_DERIVED", 10, "P" + str(k), "F", **k); both = lambda **k: (c(**k), p(**k))
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 7.5, approvals=both(formula_version="v1"), formula_version="v2"), "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 7.5, approvals=both(source_view="V1"), source_view="V2"), "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 7.5, approvals=both(formula_version="v1", source_view="V1"), formula_version="v1", source_view="V1"), (7.5, 10))
    def test_4_derived_results_are_immutable_the_p1_p2_p1_probe_returns_the_original_and_never_overwrites(self):
        w = W(); a = lambda i: (ap("CALCULATE", 10, "C" + i, "F"), ap("PERSIST_DERIVED", 10, "P" + i, "F")); P1, P2 = a("1"), a("2")
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=P1), (113.0, 10))
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 993.0, approvals=P2), "SIM_RECORDING_DERIVED_CONFLICT_HELD")             # BASELINE: P2 overwrote 113 with 993
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=P1), (113.0, 10)); self.assertEqual(w.r.derived[("XAUUSD", "H1", "F", 10)], (113.0, 10))
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=P2), (113.0, 10))                                                  # same value under another approval: the original result, no second effect
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 11, 113.0, approvals=P2), "SIM_RECORDING_DERIVED_CONFLICT_HELD")                    # a different wall (availability) is a different content: held
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, True, approvals=P2), "SIM_RECORDING_ARGUMENTS_MALFORMED")
    def test_5_a_durable_derived_store_survives_a_fresh_recorder_and_a_second_writer_loses(self):
        inner = OS.InMemoryObjectStore(); st = AC.SimulationStore(inner); w = W(); w.r._store = st; P1 = (ap("CALCULATE", 10, "C1", "F"), ap("PERSIST_DERIVED", 10, "P1", "F"))
        w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=P1)
        w2 = W(); w2.r._store = st; self.assertEqual(w2.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=P1), (113.0, 10))                  # fresh recorder, same durable record
        P2 = (ap("CALCULATE", 10, "C2", "F"), ap("PERSIST_DERIVED", 10, "P2", "F")); w3 = W(); w3.r._store = st; self.assertEqual(code(w3.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 993.0, approvals=P2), "SIM_RECORDING_DERIVED_CONFLICT_HELD")
    def test_6_the_actual_strict_chain_value_is_what_is_persisted_and_a_revoked_program_persists_nothing(self):
        sw, r, (d, v, h) = S.world(); w = W(); inner = OS.InMemoryObjectStore(); w.r._store = AC.SimulationStore(inner); fid, fver, sv = R.SimRecorder.route_identity(r, d)          # identities DERIVED from the route (R85)
        P = (ap("CALCULATE", 10, "CS", fid, source_view=sv, formula_version=fver), ap("PERSIST_DERIVED", 10, "PS", fid, source_view=sv, formula_version=fver))
        sw.auth.mutate_program(S.B79.RA, revoked=True)
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=P), "CAND_BOUND_ARTIFACT_REVOKED"); self.assertEqual((w.r.derived, len(inner._d)), ({}, 0))
        sw.auth.mutate_program(S.B79.RA, revoked=False); r.evaluate(d)
        self.assertEqual(w.r.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=P), (113.0, 10)); self.assertEqual(w.r.derived[("XAUUSD", "H1", fid, 10)][0], 113.0)
        w2 = W(); w2.r._store = AC.SimulationStore(inner); self.assertEqual(w2.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, 113.0, approvals=P, source_view=sv, formula_version=fver), (113.0, 10))      # reopen: the same original
        self.assertEqual(code(w2.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, 993.0, approvals=P, source_view=sv, formula_version=fver), "SIM_RECORDING_DERIVED_CONFLICT_HELD")
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=(ap("CALCULATE", 10, "CX", fid), ap("PERSIST_DERIVED", 10, "PX", fid))), "SIM_RECORDING_CALCULATE_NOT_APPROVED")     # formula approval alone (no source view) is not recording
    def test_7_raw_calculate_persist_stay_separate_and_formula_approval_never_implies_permanent_recording(self):
        w = W(); c = ap("CALCULATE", 10, "C", "F")
        self.assertEqual(w.r.calculate("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, lambda: 7.5, approvals=(c,)), 7.5); self.assertEqual((w.r.derived, w.n()), ({}, 0))
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 7.5, approvals=(c,)), "SIM_RECORDING_PERSIST_NOT_APPROVED")
if __name__ == "__main__": unittest.main()
