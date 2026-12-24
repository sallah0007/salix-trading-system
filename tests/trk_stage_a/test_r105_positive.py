"""R105 item 4: REQUIRED independent positive L2 on every maintenance path (B11-B16 B18 D4 TR-09; SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False; D4 / Parent and independent TR-09 stay Manager work).
LABEL: SIM_INDEPENDENT_INPUTS_NOT_AN_APPOINTED_ORACLE. No appointed oracle is invented: the independent inputs below are labelled SIM inputs; where a proof is unavailable the result is a HOLD.
FOUND on R104 `4412002` (tools/evidence/r105_repro_before.txt): with `positive=` omitted the maintenance paths recorded Health for an empty series; a caller gate returning None, an unrelated series and a caller self-exemption all gave HEALTHY.
R105: `reverification.require_positive(store, gate)` binds a required gate to a store; every path consults it whether or not `positive=` is given; a caller gate can only ADD to it. `sim_numeric.RequiredGate` binds evidence to subject, manifest digest, version and the raw-series digest; exemptions only through `adjudicate_exemption`."""
import unittest, types, math
from stage_a.errors import Refusal
from stage_a.composer.expression.manifest import Manifest
from stage_a.composer.expression import evaluator as EV
from stage_a.tracker import reverify_scheduler as S, reverification as RV
from stage_a.candidate_s3a import sim_numeric as N
from .fixtures import momentum_manifest
from .test_r24_composed import core, declared, SIMS
from .test_r103_numeric import DIV
KEY = "XAUUSD/H4/mom3/1"
class FixtureResolver:
    """R106 (dated open edit, 2026-12-17): LABELLED independent FIXTURE port (SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE) for provenance and exemption resolution; it only knows what the test issues through it"""
    LABEL = "SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE"
    def __init__(self): self.prov = set(); self.exempt = set(); self.known = {}
    def issue(self, subject, series, label): self.prov.add((subject, N.RequiredGate._dg(series), label))
    def provenance(self, subject, dg, label): return (subject, dg, label) in self.prov
    def exemption(self, subject, reference): return (subject, reference) in self.exempt
    def known_answers(self, subject): return self.known.get(subject)
def gate(series_for): return N.RequiredGate(series_for, FixtureResolver())
def admit(g, key, m, series, label="SIM_INDEPENDENT"): g._res.issue(key, series, label); g.admit(key, m, series, label)
GOOD = {"close": [float(i * i % 17 + i) for i in range(1, 90)]}
OTHER = {"close": [float(i * 3 % 19 + i) for i in range(1, 90)]}
EMPTY = {"close": [None] * 40}
SUM = {"schema": "SALIX_EXPR_MANIFEST_V1", "feature_id": "rs", "feature_version": "1", "instrument": "XAUUSD", "timeframe": "H4", "inputs": ["close"],
       "nodes": [{"id": "a", "op": "input", "name": "close"}, {"id": "b", "op": "rolling_sum", "args": ["a"], "n": 3}], "output": "b", "fit_refs": [],
       "declared_opcodes": ["input", "rolling_sum"], "declared_capabilities": ["INPUT_SERIES", "ROLLING_WINDOW"]}
SQ = {"schema": "SALIX_EXPR_MANIFEST_V1", "feature_id": "sq", "feature_version": "1", "instrument": "XAUUSD", "timeframe": "H4", "inputs": ["close"],
      "nodes": [{"id": "a", "op": "input", "name": "close"}, {"id": "b", "op": "abs", "args": ["a"]}, {"id": "c", "op": "sqrt", "args": ["b"]}], "output": "c", "fit_refs": [],
      "declared_opcodes": ["abs", "input", "sqrt"], "declared_capabilities": ["ARITH_UNARY64", "INPUT_SERIES"]}
def rig(mf=None, series=None):
    m = Manifest.from_dict(mf or momentum_manifest()); st = SIMS(); b = {KEY: (m, declared(m), st)}
    g = gate(lambda s: ser["v"]); ser = {"v": series if series is not None else GOOD}
    return m, st, b, g, ser
def outcomes(c, b, positive=None, now=10):
    return [i.outcome for i in S.run_reverification_pass(c, b, [KEY], now=now, max_age=50, positive=positive)]
class Cleanup(unittest.TestCase):
    def tearDown(self): RV._REQUIRED.clear()
class Omitted(Cleanup):
    def test_1_before_the_binding_an_omitted_gate_records_health_and_after_it_an_empty_series_is_held_with_positive_omitted(self):
        m, st, b, g, ser = rig(); ser["v"] = EMPTY; admit(g, KEY, m, EMPTY)
        self.assertEqual(outcomes(core(), b), ["VERIFIED"], "R104 behaviour: nothing requires the comparison (the defect)")
        RV.require_positive(st, g); self.assertEqual(outcomes(core(), b), ["PROBE_ONLY_HEALTH_HELD"]); self.assertEqual(g.evaluations, 1)
        ser["v"] = GOOD; admit(g, KEY, m, GOOD); self.assertEqual(outcomes(core(), b), ["VERIFIED"], "a legitimate independent comparison still records")
    def test_2_a_caller_gate_that_returns_none_never_weakens_the_requirement(self):
        m, st, b, g, ser = rig(); ser["v"] = EMPTY; admit(g, KEY, m, EMPTY); RV.require_positive(st, g)
        for weak in (lambda *a: None, N.PositiveGate(lambda s: GOOD), N.PositiveGate(lambda s: EMPTY, exempt=frozenset({KEY}))):      # a lambda, a passing gate and a caller SELF-EXEMPTION
            self.assertEqual(outcomes(core(), b, positive=weak), ["PROBE_ONLY_HEALTH_HELD"], weak)
    def test_3_a_gate_that_is_required_and_a_caller_gate_that_fails_both_must_pass(self):
        m, st, b, g, ser = rig(); admit(g, KEY, m, GOOD); RV.require_positive(st, g)
        self.assertEqual(outcomes(core(), b, positive=lambda *a: "CALLER_SAYS_NO"), ["PROBE_ONLY_HEALTH_HELD"]); self.assertEqual(outcomes(core(), b, positive=lambda *a: None), ["VERIFIED"])
    def test_4_an_unrelated_or_altered_series_and_an_unadmitted_subject_are_held_and_the_gate_binds_the_manifest_version(self):
        m, st, b, g, ser = rig(); admit(g, KEY, m, GOOD); RV.require_positive(st, g)
        ser["v"] = OTHER; self.assertEqual(g(KEY, None, st, m), "POSITIVE_SERIES_NOT_THE_ADMITTED_RAW_SERIES"); self.assertEqual(outcomes(core(), b), ["PROBE_ONLY_HEALTH_HELD"])
        ser["v"] = {"close": GOOD["close"][:-1] + [GOOD["close"][-1] + 1.0]}; self.assertEqual(g(KEY, None, st, m), "POSITIVE_SERIES_NOT_THE_ADMITTED_RAW_SERIES")
        ser["v"] = GOOD; self.assertIsNone(g(KEY, None, st, m)); self.assertEqual(g("OTHER/H4/x/1", None, st, m), "POSITIVE_SUBJECT_NOT_ADMITTED")
        d = momentum_manifest(); d["feature_version"] = "2"; self.assertEqual(g(KEY, None, st, Manifest.from_dict(d)), "POSITIVE_MANIFEST_NOT_THE_ADMITTED_ONE")
        d = momentum_manifest(window=5); self.assertEqual(g(KEY, None, st, Manifest.from_dict(d)), "POSITIVE_MANIFEST_NOT_THE_ADMITTED_ONE")
    def test_5_an_adjudicated_exemption_is_preserved_labelled_logged_and_never_a_caller_parameter(self):
        m, st, b, g, ser = rig(); ser["v"] = EMPTY; RV.require_positive(st, g)
        for bad in ("", None, 3):
            with self.assertRaises(Refusal) as cm: g.adjudicate_exemption(KEY, bad)
            self.assertEqual(cm.exception.code, "SIM_POSITIVE_EXEMPTION_UNADJUDICATED_HELD")
        self.assertEqual(outcomes(core(), b), ["PROBE_ONLY_HEALTH_HELD"]); g._res.exempt.add((KEY, "SIM_ADJUDICATION_REF_1")); g.adjudicate_exemption(KEY, "SIM_ADJUDICATION_REF_1")
        self.assertEqual(outcomes(core(), b), ["VERIFIED"]); self.assertEqual(g.exempted, [(KEY, "SIM_ADJUDICATION_REF_1")]); self.assertEqual(g.LABEL, "SIM_INDEPENDENT_INPUTS_NOT_AN_APPOINTED_ORACLE")
        self.assertEqual([p for p in __import__("inspect").signature(N.RequiredGate.__init__).parameters], ["self", "series_for", "resolver", "require_known_answers"], "no exemption parameter exists")
    def test_6_the_binding_is_not_silently_replaceable_and_binds_per_store(self):
        m, st, b, g, ser = rig(); RV.require_positive(st, g); RV.require_positive(st, g)
        with self.assertRaises(Refusal) as cm: RV.require_positive(st, gate(lambda s: GOOD))
        self.assertEqual(cm.exception.code, "SIM_POSITIVE_REQUIREMENT_REBIND_REFUSED_HELD")
        with self.assertRaises(Refusal): RV.require_positive(st, 5)
        other = SIMS(); b2 = {KEY: (m, declared(m), other)}; self.assertEqual(outcomes(core(), b2), ["VERIFIED"], "an independent store keeps the legacy path (independent subjects are untouched)")
class Paths(Cleanup):
    def test_7_the_pinned_triggered_and_direct_paths_enforce_it_without_positive(self):
        m, st, b, g, ser = rig(); ser["v"] = EMPTY; admit(g, KEY, m, EMPTY); RV.require_positive(st, g)
        slots = {"max_age": {"value": 50, "source_ref": "T"}, "max_items": {"value": 4, "source_ref": "T"}, "max_cost": {"value": 4, "source_ref": "T"}}
        r = S.run_triggered_pass(core(), b, [KEY], [(KEY, "MANUAL")], slots=slots, costs={KEY: 1}, now=10, pass_id="P1"); self.assertEqual([i.outcome for i in r], ["PROBE_ONLY_HEALTH_HELD"])
        c = core(); RV.reverify_pinned(c, manifest=m, declared=declared(m), store=st, now=10, max_age=50); self.assertEqual(c.known_scope_keys(KEY) or (), ())
        c = core(); RV.reverify_manifest(c, manifest=m, declared=declared(m), store=st, now=10, max_age=50); self.assertEqual(c.known_scope_keys(KEY) or (), ())
    def test_8_the_accepted_path_enforces_it_without_positive_and_a_late_requirement_invalidates_a_prior_green(self):
        from . import test_r33_composed as T
        rig_, fk, j, body = T.AcceptedRecordVerification("test_genuine_accepted_record_passes_and_a_restarted_core_passes_again").accepted()
        c = core(); res, st_ = RV.reverify_accepted(c, journal=j, store=rig_.store, feature_key=fk, now=10, max_age=50)
        self.assertEqual(c.recording_health(fk.key(), "1", 11).state, "HEALTHY", "prior green recorded before any requirement")
        g = gate(lambda s: EMPTY); RV.require_positive(rig_.store, g, core=c, subjects=(fk.key(),))
        self.assertNotEqual(c.recording_health(fk.key(), "1", 12).state, "HEALTHY", "the late requirement durably requested reverification: the prior green no longer stands")
        RV.reverify_accepted(c, journal=j, store=rig_.store, feature_key=fk, now=13, max_age=50); self.assertNotEqual(c.recording_health(fk.key(), "1", 14).state, "HEALTHY", "not restored without admitted evidence"); self.assertEqual(g.calls, [fk.key()])
    def test_9_the_renewal_path_needs_it_too_and_a_restarted_core_does_not_renew_without_it(self):
        keep = (RV.prototype_held, RV.exempt_renewal); calls = []
        RV.prototype_held = lambda *a, **k: True; RV.exempt_renewal = lambda *a, **k: (calls.append(1), None)[1]
        try:
            m, st, b, g, ser = rig(); ser["v"] = EMPTY; admit(g, KEY, m, EMPTY); RV.require_positive(st, g)
            outcomes(core(), b); self.assertEqual(calls, [], "no renewal without the independent comparison"); ser["v"] = GOOD; admit(g, KEY, m, GOOD); outcomes(core(), b); self.assertEqual(calls, [1])
            outcomes(core(), b, now=20); self.assertEqual(calls, [1, 1], "a restarted Core (fresh) over the same bound store reaches the renewal only with the comparison"); ser["v"] = OTHER; outcomes(core(), b, now=30); self.assertEqual(calls, [1, 1], "an unrelated series after the restart is held")
        finally: RV.prototype_held, RV.exempt_renewal = keep
    def test_10_a_fail_is_still_recorded_under_the_requirement_and_history_is_preserved(self):
        class Tamper(__import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore):
            def get(self, k):
                g = super().get(k); return None if g is None else (g[0][:-1] + bytes([g[0][-1] ^ 1]),) + tuple(g[1:])
        from stage_a.storage.authority_class import approve_test_adapter, SimulationStore; approve_test_adapter(Tamper)
        m = Manifest.from_dict(momentum_manifest()); st = SimulationStore(Tamper()); b = {KEY: (m, declared(m), st)}; g = gate(lambda s: GOOD); admit(g, KEY, m, GOOD); RV.require_positive(st, g)
        r = S.run_reverification_pass(core(), b, [KEY], now=10, max_age=50); self.assertEqual(r[0].outcome, "VERIFIED"); self.assertNotEqual(r[0].detail, "PASS")
        m2, st2, b2, g2, ser2 = rig(); admit(g2, KEY, m2, GOOD); RV.require_positive(st2, g2); c = core(); outcomes(c, b2)
        h = c.recording_health(KEY, "1", 11).state; ser2["v"] = OTHER; outcomes(c, b2, now=12); self.assertEqual(h, c.recording_health(KEY, "1", 11).state, "an earlier recorded verdict is not rewritten by a later hold")
class Discriminating(Cleanup):
    def test_11_div_by_zero_direct_pinned_scheduler_no_accepted_div(self):
        m = Manifest.from_dict(DIV); st = SIMS(); ser = {"close": [5., 5., 6.], "ref": [4., 4., 6.]}; g = gate(lambda s: ser); admit(g, KEY, m, ser); RV.require_positive(st, g)
        self.assertEqual(g(KEY, None, st, m), "NO_POSITIVE_ORACLE_HELD" if N.NO_ORACLE == "NO_POSITIVE_ORACLE_HELD" else N.NO_ORACLE)
        c = core(); RV.reverify_pinned(c, manifest=m, declared=declared(m), store=st, now=10, max_age=50); self.assertEqual(c.known_scope_keys(KEY) or (), (), "matched DOMAIN refusals / zero output are no positive comparison")
    def test_12_the_order_sensitive_sum_and_the_exact_binary64_values(self):
        a = ORDER = N.ORDER_TRIPLE; asc = 0.0
        for x in a: asc += x
        desc = 0.0
        for x in reversed(a): desc += x
        self.assertEqual((asc, desc), (300.0, 300.00000000000006)); mf = SUM
        self.assertEqual(N.check_required(mf, GOOD)["status"], N.VERIFIED)
        real = EV._window_value
        def reversed_sum(node, op, t, get):
            if op == "rolling_sum":
                n = node["n"]
                if t - n + 1 < 0: return None
                s = 0.0
                for i in range(t, t - n, -1): s = s + get(node["args"][0], i)
                return s
            return real(node, op, t, get)
        EV._window_value = reversed_sum
        try: r = N.check_required(mf, GOOD)
        finally: EV._window_value = real
        self.assertEqual(r["status"], N.MISMATCH, r); self.assertIn("order", r["why"]); self.assertEqual(N.check_required(mf, GOOD)["status"], N.VERIFIED, "restored")
    def test_13_a_wrong_square_root_producer_on_perfect_squares_is_detected_through_the_required_gate_even_when_the_supplied_series_has_none(self):
        NONSQ = {"close": [float(2 + i + (i // 7)) if math.isqrt(2 + i + (i // 7)) ** 2 != 2 + i + (i // 7) else 2.5 + i for i in range(80)]}
        self.assertFalse(any(math.sqrt(v) == int(math.sqrt(v)) for v in NONSQ["close"])); self.assertEqual(N.check_required(SQ, NONSQ)["status"], N.VERIFIED); keep = EV.math
        def bad(x): return math.sqrt(x) + (1e-12 if x >= 4.0 and math.sqrt(x) == int(math.sqrt(x)) else 0.0)
        m = Manifest.from_dict(SQ); st = SIMS(); g = gate(lambda s: NONSQ); admit(g, KEY, m, NONSQ); self.assertIsNone(g(KEY, None, st, m))
        EV.math = types.SimpleNamespace(sqrt=bad, isfinite=math.isfinite)
        try: r = N.check_required(SQ, NONSQ); held = g(KEY, None, st, m)
        finally: EV.math = keep
        self.assertEqual(r["status"], N.MISMATCH, r); self.assertEqual(held, N.MISMATCH); self.assertIn("differences", r["varied_why"]); self.assertEqual(N.check_required(SQ, NONSQ)["status"], N.VERIFIED)
    def test_14_removal_control_without_the_adversarial_challenge_the_order_mutant_verifies(self):
        real = EV._window_value; keep = N._adversarial; N._adversarial = lambda mf, names: None
        def rev(node, op, t, get):
            if op == "rolling_sum":
                n = node["n"]
                if t - n + 1 < 0: return None
                s = 0.0
                for i in range(t, t - n, -1): s = s + get(node["args"][0], i)
                return s
            return real(node, op, t, get)
        EV._window_value = rev
        try: r = N.check_required(SUM, GOOD)
        finally: EV._window_value = real; N._adversarial = keep
        self.assertEqual(r["status"], N.VERIFIED, "integer-valued inputs cannot tell the order: this is why the R105 challenge exists")
if __name__ == "__main__": unittest.main()
