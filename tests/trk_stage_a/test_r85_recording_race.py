"""R85 item 11 (SIM; CODER_AUTHORED_EXECUTION): the source view and the formula identity/version come from the ACTUAL route (a label that agrees with the approvals is not enough); every check runs before the calculation; the numeric domain is exact; a durable race is resolved from the store (nothing local is published before durable success); a lost acknowledgement recovers the exact winner. NO policy is adopted."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_recording as R
from stage_a.storage import object_store as OS, authority_class as AC
from . import test_r83_recording_policy as RP, test_r83_strict_route as S

code, ap, W = RP.code, RP.ap, RP.W
def route_world():
    sw, r, (d, v, h) = S.world(); fid, fver, sv = R.SimRecorder.route_identity(r, d); w = W(); inner = OS.InMemoryObjectStore(); st = AC.SimulationStore(inner); w.r._store = st
    P = lambda tag: (ap("CALCULATE", 10, "C" + tag, fid, source_view=sv, formula_version=fver), ap("PERSIST_DERIVED", 10, "P" + tag, fid, source_view=sv, formula_version=fver))
    return sw, r, d, w, inner, st, fid, fver, sv, P
class T(unittest.TestCase):
    def test_1_foreign_source_view_or_formula_label_agreeing_with_the_approvals_is_still_refused_before_calculation(self):
        sw, r, d, w, inner, st, fid, fver, sv, P = route_world(); calls = []; orig = r.evaluate; r.evaluate = lambda dd: (calls.append(1), orig(dd))[1]
        F = ap("CALCULATE", 10, "CF", fid, source_view="foreign", formula_version=fver), ap("PERSIST_DERIVED", 10, "PF", fid, source_view="foreign", formula_version=fver)
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=F, source_view="foreign"), "SIM_RECORDING_SOURCE_VIEW_NOT_THE_ROUTES_HELD")      # the Manager probe: R84 saved 113
        W2 = ap("CALCULATE", 10, "CW", "F", source_view=sv, formula_version="v9"), ap("PERSIST_DERIVED", 10, "PW", "F", source_view=sv, formula_version="v9")
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, approvals=W2, formula_version="v9"), "SIM_RECORDING_FORMULA_NOT_THE_ROUTES_HELD")
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=P("x"), formula_version="v9"), "SIM_RECORDING_FORMULA_VERSION_NOT_THE_ROUTES_HELD")
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "EURUSD", "H1", fid, 10, 10, approvals=P("y")), "SIM_RECORDING_SCOPE_NOT_THE_DERIVATIONS_HELD")
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-9", 1, "XAUUSD", "H1", fid, 10, 10, approvals=P("z")), "SIM_RECORDING_POLICY_UNKNOWN_HELD")
        self.assertEqual(code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=()), "SIM_RECORDING_CALCULATE_NOT_APPROVED")
        self.assertEqual((calls, w.r.derived, len(inner._d)), ([], {}, 0))                                                              # NOTHING was calculated or persisted
        self.assertEqual(w.r.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=P("ok")), (113.0, 10)); self.assertEqual(calls, [1])      # positive control
    def test_2_numeric_domain_is_exact_nan_inf_huge_int_bool_and_signed_zero(self):
        w = W(); w.r._store = AC.SimulationStore(OS.InMemoryObjectStore()); c, p = ap("CALCULATE", 10, "C", "F"), ap("PERSIST_DERIVED", 10, "P", "F")
        for bad, want in ((float("nan"), "SIM_RECORDING_VALUE_NOT_FINITE_HELD"), (float("inf"), "SIM_RECORDING_VALUE_NOT_FINITE_HELD"), (-float("inf"), "SIM_RECORDING_VALUE_NOT_FINITE_HELD"), (10 ** 400, "SIM_RECORDING_ARGUMENTS_MALFORMED"), (2 ** 53 + 1, "SIM_RECORDING_ARGUMENTS_MALFORMED"), (True, "SIM_RECORDING_ARGUMENTS_MALFORMED"), ("1", "SIM_RECORDING_ARGUMENTS_MALFORMED"), (None, "SIM_RECORDING_ARGUMENTS_MALFORMED")):
            self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, bad, approvals=(c, p)), want, repr(bad))
        self.assertEqual(w.r.derived, {}); self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 0.0, approvals=(c, p)), (0.0, 10))
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, -0.0, approvals=(ap("CALCULATE", 10, "C2", "F"), ap("PERSIST_DERIVED", 10, "P2", "F"))), "SIM_RECORDING_DERIVED_CONFLICT_HELD")      # +0.0 and -0.0 are different content (bits)
        self.assertEqual(code(w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, -0.0, approvals=(c, p)), "SIM_RECORDING_APPROVAL_ID_REUSED")
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 0, approvals=(c, p)), (0.0, 10))                                            # int 0 == float 0.0 exactly
    def test_3_the_durable_race_loser_publishes_nothing_local_and_recovers_the_exact_winner_on_retry(self):
        inner = OS.InMemoryObjectStore(); st = AC.SimulationStore(inner); w1, w2 = W(), W(); w1.r._store = st; w2.r._store = st
        a = lambda t: (ap("CALCULATE", 10, "C" + t, "F"), ap("PERSIST_DERIVED", 10, "P" + t, "F")); Pw, Pl = a("W"), a("L")
        orig = w2.r._persist
        def lose(key, value, wall, content):
            w1.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=Pw)                         # the winner saves 113 immediately before the loser's write
            return orig(key, value, wall, content)
        w2.r._persist = lose
        self.assertEqual(code(w2.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 993.0, approvals=Pl), "SIM_RECORDING_DERIVED_CONFLICT_HELD")
        self.assertEqual((w2.r.derived, w2.r.audit), ({}, {}))                                                                      # R84 left 993 in the loser's local cache
        w2.r._persist = orig
        self.assertEqual(code(w2.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 993.0, approvals=Pl), "SIM_RECORDING_DERIVED_CONFLICT_HELD")      # R84 returned 993 from the local cache here
        self.assertEqual(w2.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=Pl), (113.0, 10))        # the exact winner, under the loser's own approvals
        self.assertEqual(w2.r.derived[("XAUUSD", "H1", "F", 10)][0], 113.0); self.assertEqual(w1.r.derived[("XAUUSD", "H1", "F", 10)][0], 113.0)
    def test_4_lost_acknowledgement_store_interruption_fresh_service_and_audit_id_reuse(self):
        inner = OS.InMemoryObjectStore(); st = AC.SimulationStore(inner); w = W(); w.r._store = st; c, p = ap("CALCULATE", 10, "C", "F"), ap("PERSIST_DERIVED", 10, "P", "F")
        real = st.put_if_absent
        def lost_ack(k, b): real(k, b); return False                                                                                # the write COMMITTED but the acknowledgement said no
        st.put_if_absent = lost_ack; self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(c, p)), (113.0, 10)); st.put_if_absent = real      # our own record is recognised, not a conflict
        w2 = W(); w2.r._store = st; self.assertEqual(w2.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(c, p)), (113.0, 10))
        w3 = W(); st3 = AC.SimulationStore(OS.InMemoryObjectStore()); w3.r._store = st3
        def boom(k, b): raise RuntimeError("store down")
        st3.put_if_absent = boom; self.assertEqual(code(w3.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 5.0, approvals=(c, p)), "SIM_RECORDING_STORE_WRITE_FAILED_HELD"); self.assertEqual((w3.r.derived, w3.r.audit), ({}, {}))
        st3.put_if_absent = lambda k, b: AC.SimulationStore.put_if_absent(st3, k, b); st3.put_if_absent = type(st3).put_if_absent.__get__(st3)
        self.assertEqual(w3.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 5.0, approvals=(c, p)), (5.0, 10))
        self.assertEqual(code(w3.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 11, 11, 6.0, approvals=(ap("CALCULATE", 11, "C", "F"), ap("PERSIST_DERIVED", 11, "P", "F"))), "SIM_RECORDING_APPROVAL_ID_REUSED")      # audit id reused for another content
    def test_5_a_stale_local_cache_never_answers_over_the_durable_record(self):
        inner = OS.InMemoryObjectStore(); st = AC.SimulationStore(inner); w = W(); w.r._store = st; c, p = ap("CALCULATE", 10, "C", "F"), ap("PERSIST_DERIVED", 10, "P", "F")
        w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(c, p)); w.r.derived[("XAUUSD", "H1", "F", 10)] = (993.0, 10)       # poison the local cache
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(c, p)), (113.0, 10))
    def test_6_malformed_durable_record_and_read_interruption_are_typed_holds(self):
        inner = OS.InMemoryObjectStore(); st = AC.SimulationStore(inner); w = W(); w.r._store = st; c, p = ap("CALCULATE", 10, "C", "F"), ap("PERSIST_DERIVED", 10, "P", "F")
        w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(c, p)); k = [k for k in inner._d if "sim-recording/derived" in k][0]; inner._d[k] = (b"not json", 1); w2 = W(); w2.r._store = st
        self.assertEqual(code(w2.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(c, p)), "SIM_RECORDING_DERIVED_RECORD_MALFORMED_HELD")
        real = st.get; st.get = lambda k: (_ for _ in ()).throw(RuntimeError("read down")); self.assertEqual(code(w2.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 113.0, approvals=(c, p)), "SIM_RECORDING_STORE_READ_FAILED_HELD"); st.get = real
if __name__ == "__main__": unittest.main()
