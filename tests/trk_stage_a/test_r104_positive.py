"""R104 S2: the numeric / Health discrepancy on the accepted, pinned, scheduled and renewal maintenance paths (B11-B16 B18 D4 TR-09 TR-13; SIM; CODER_AUTHORED_EXECUTION; opt-in; `qualified` stays False; D4 / Parent and independent TR-09 stay Manager work).
FOUND on R103 `9f71c8ae` (tools/evidence/r104_repro_before.txt): the verifier PASS recorded Health for a program whose independent numeric check says NO_POSITIVE_ORACLE_HELD (a series with no defined value: the verifier and the producer agree on refusals / missing values, which compares nothing), on the pinned path, the scheduled path (`reverify_manifest`), the accepted path and the renewal path.
R104: `positive=` (opt-in, default unchanged) on `reverify_pinned / reverify_manifest / reverify_accepted / run_reverification_pass / run_triggered_pass`; the PASS is NOT recorded as Health when the gate does not establish the positive comparison (the earlier verdicts stand, like a held scope; a FAIL is still recorded; the gate sits before the renewal exemption). `sim_numeric.PositiveGate` is the SIM adapter; the series is SUPPLIED (no governed oracle is appointed). Explicit exemptions are preserved and labelled."""
import unittest
from stage_a.errors import Refusal
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker import reverify_scheduler as S, reverification as RV
from stage_a.candidate_s3a import sim_numeric as N
from .fixtures import momentum_manifest
from .test_r24_composed import core, declared, SIMS
KEY = "XAUUSD/H4/mom3/1"
GOOD = {"close": [float(i * i % 17 + i) for i in range(1, 90)]}
EMPTY = {"close": [None] * 40}      # no defined value: matched refusals / missing values only
class Discrepancy(unittest.TestCase):
    def setUp(self): self.m = Manifest.from_dict(momentum_manifest()); self.b = {KEY: (self.m, declared(self.m), SIMS())}
    def test_1_before_the_gate_the_verifier_pass_is_recorded_while_the_numeric_check_says_no_positive_oracle(self):
        self.assertEqual(N.check(self.m.data, EMPTY)["status"], N.NO_ORACLE); self.assertEqual(N.check(self.m.data, GOOD)["status"], N.VERIFIED)
        c = core(); r = S.run_reverification_pass(c, self.b, [KEY], now=10, max_age=50)      # default (no gate): unchanged behaviour, the legacy result
        self.assertEqual([(i.outcome, i.detail) for i in r], [("VERIFIED", "PASS")])
    def test_2_scheduled_and_pinned_paths_do_not_record_health_without_an_established_positive_comparison_and_do_with_one(self):
        for series, want in ((EMPTY, "PROBE_ONLY_HEALTH_HELD"), ({}, "PROBE_ONLY_HEALTH_HELD"), (GOOD, "VERIFIED")):
            c = core(); g = N.PositiveGate(lambda s, ser=series: ser); r = S.run_reverification_pass(c, self.b, [KEY], now=10, max_age=50, positive=g)
            self.assertEqual([(i.subject, i.outcome) for i in r], [(KEY, want)], series if series is not GOOD else "good"); self.assertEqual(g.calls, [KEY])
        c = core(); S.run_reverification_pass(c, self.b, [KEY], now=10, max_age=50, positive=N.PositiveGate(lambda s: EMPTY))
        self.assertEqual([i.trigger for i in S.run_reverification_pass(c, self.b, [KEY], now=11, max_age=50)], ["ABSENT"], "nothing was recorded, so the subject is still due (no stale healthy standing)")
    def test_3_the_triggered_pass_and_a_direct_pinned_call_use_the_same_gate(self):
        c = core(); slots = {"max_age": {"value": 50, "source_ref": "T"}, "max_items": {"value": 4, "source_ref": "T"}, "max_cost": {"value": 4, "source_ref": "T"}}
        r = S.run_triggered_pass(c, self.b, [KEY], [(KEY, "MANUAL")], slots=slots, costs={KEY: 1}, now=10, pass_id="P1", positive=N.PositiveGate(lambda s: EMPTY)); self.assertEqual([i.outcome for i in r], ["PROBE_ONLY_HEALTH_HELD"])
        c2 = core(); RV.reverify_pinned(c2, manifest=self.m, declared=declared(self.m), store=self.b[KEY][2], now=10, max_age=50, positive=N.PositiveGate(lambda s: EMPTY)); self.assertEqual(c2.known_scope_keys(KEY) or (), ()); self.assertFalse(c2.gateway_health(KEY, "1", 11, __import__("tests.trk_stage_a.test_boundaries", fromlist=["R"]).R("hl"), 10).acceptable)
    def test_4_a_raising_malformed_or_foreign_gate_is_a_problem_not_a_pass(self):
        def boom(*a): raise RuntimeError("x")
        for gate in (boom, lambda *a: "", lambda *a: 7, lambda *a: False):
            c = core(); r = S.run_reverification_pass(c, self.b, [KEY], now=10, max_age=50, positive=gate); self.assertEqual([i.outcome for i in r], ["PROBE_ONLY_HEALTH_HELD"], gate)
        self.assertEqual(code(N.PositiveGate, 5), "SIM_POSITIVE_GATE_MALFORMED_HELD"); self.assertEqual(code(N.PositiveGate, lambda s: GOOD, ["a"]), "SIM_POSITIVE_GATE_MALFORMED_HELD")
    def test_5_a_legitimate_exemption_is_preserved_labelled_and_never_covers_another_subject(self):
        g = N.PositiveGate(lambda s: EMPTY, exempt=frozenset({KEY})); c = core(); r = S.run_reverification_pass(c, self.b, [KEY], now=10, max_age=50, positive=g)
        self.assertEqual([i.outcome for i in r], ["VERIFIED"]); self.assertEqual(g.exempted, [KEY])
        g2 = N.PositiveGate(lambda s: EMPTY, exempt=frozenset({"OTHER/H4/x/1"})); c = core(); self.assertEqual([i.outcome for i in S.run_reverification_pass(c, self.b, [KEY], now=10, max_age=50, positive=g2)], ["PROBE_ONLY_HEALTH_HELD"]); self.assertEqual(g2.exempted, [])
    def test_6_a_fail_is_still_recorded_under_the_gate(self):
        class Tamper(__import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore):
            def get(self, k):
                g = super().get(k); return None if g is None else (g[0][:-1] + bytes([g[0][-1] ^ 1]),) + tuple(g[1:])
        from stage_a.storage.authority_class import approve_test_adapter, SimulationStore; approve_test_adapter(Tamper)
        c = core(); b = {KEY: (self.m, declared(self.m), SimulationStore(Tamper()))}; r = S.run_reverification_pass(c, b, [KEY], now=10, max_age=50, positive=N.PositiveGate(lambda s: GOOD))
        self.assertEqual(r[0].outcome, "VERIFIED"); self.assertNotEqual(r[0].detail, "PASS")      # the failure is committed as evidence (NOT_HEALTHY); the gate never converts it
class AcceptedAndRenewal(unittest.TestCase):
    def acc(self):
        from . import test_r33_composed as T; return T.AcceptedRecordVerification("test_genuine_accepted_record_passes_and_a_restarted_core_passes_again").accepted()
    def test_7_the_accepted_path_does_not_record_health_without_the_positive_comparison_and_does_with_it_and_the_scheduler_passes_it_through(self):
        for series, want in ((EMPTY, "NOT_HEALTHY"), (GOOD, "HEALTHY")):
            rig, fk, j, body = self.acc(); c = core(); g = N.PositiveGate(lambda s, ser=series: ser)
            res, st = RV.reverify_accepted(c, journal=j, store=rig.store, feature_key=fk, now=10, max_age=50, positive=g); self.assertEqual((res.status, st), ("PASS", "ACCEPTED_RECORD_AS_FOUND")); self.assertEqual(g.calls, [fk.key()])
            self.assertEqual(c.recording_health(fk.key(), "1", 11).state == "HEALTHY", want == "HEALTHY", (want, c.recording_health(fk.key(), "1", 11).state))
        rig, fk, j, body = self.acc(); c = core(); b = {fk.key(): S.AcceptedBinding(j, rig.store, fk)}; r = S.run_reverification_pass(c, b, [fk.key()], now=10, max_age=50, positive=N.PositiveGate(lambda s: EMPTY)); self.assertEqual([i.outcome for i in r], ["PROBE_ONLY_HEALTH_HELD"])
    def test_8_the_gate_sits_before_the_renewal_exemption_so_a_renewal_needs_the_positive_comparison_too(self):
        keep = (RV.prototype_held, RV.exempt_renewal); calls = []
        RV.prototype_held = lambda *a, **k: True; RV.exempt_renewal = lambda *a, **k: (calls.append(1), None)[1]
        try:
            m = Manifest.from_dict(momentum_manifest()); b = (m, declared(m), SIMS())
            for series, n in ((EMPTY, 0), (GOOD, 1)):
                calls.clear(); c = core(); RV.reverify_manifest(c, manifest=m, declared=b[1], store=b[2], now=10, max_age=50, positive=N.PositiveGate(lambda s, ser=series: ser)); self.assertEqual(len(calls), n, series is GOOD)
        finally: RV.prototype_held, RV.exempt_renewal = keep
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
if __name__ == "__main__": unittest.main()
