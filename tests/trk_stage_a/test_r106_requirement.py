"""R106 S1 (B11-16 B18 D4 D5 D18 TR-08/09/11; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; D4 / Parent and independent TR-09 stay Manager work): the positive-L2 requirement has a LIFETIME.
FOUND on R105 `c9bd5764` (Manager): the requirement was keyed by the Python object identity of one store wrapper. Wrapping the same backend a second time (`SimulationStore(raw)` again) with a fresh core gave VERIFIED / HEALTHY for an EMPTY series, and the first wrapper held again; `require_positive(store, lambda *a: None)` and `adjudicate_exemption(KEY, 'UNRESOLVED')` (free text) both produced HEALTHY.
R106: the requirement is bound to the BACKEND (root of the wrapper chain) and written as a durable record in it; a new wrapper, fresh process or restart that sees the record without a rebound gate HOLDS; a bare callable is not a required gate; admission and exemption need an independent resolver port and are re-resolved at every use.
LABEL: SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE for the resolver; no appointed oracle exists. `FRESH_PROCESS_SIMULATED_BY_CLEARING_THE_PROCESS_REGISTRY` is exactly that: the registry is process memory; a real second process over a shared sqlite backend is covered for the connected worker in test_r105_joined, not for this in-memory backend."""
import unittest
from stage_a.errors import Refusal
from stage_a.composer.expression.manifest import Manifest
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.tracker import reverification as RV
from stage_a.candidate_s3a import sim_numeric as N
from .fixtures import momentum_manifest
from .test_r24_composed import core, declared
from .test_r105_positive import KEY, GOOD, OTHER, EMPTY, FixtureResolver, gate, admit, outcomes
def world(series=EMPTY):
    raw = InMemoryObjectStore(); m = Manifest.from_dict(momentum_manifest()); g = gate(lambda s: ser["v"]); ser = {"v": series}; first = SimulationStore(raw)
    return raw, m, g, ser, first
def bound(wrapper, m): return {KEY: (m, declared(m), wrapper)}
def code(fn):
    try: fn(); return None
    except Refusal as e: return e.code
class Lifetime(unittest.TestCase):
    def tearDown(self): RV._REQUIRED.clear()
    def test_1_manager_repro_a_second_wrapper_over_the_same_backend_is_held_and_the_first_stays_held(self):
        raw, m, g, ser, first = world(); admit(g, KEY, m, EMPTY); RV.require_positive(first, g)
        c1 = core(); self.assertEqual(outcomes(c1, bound(first, m)), ["PROBE_ONLY_HEALTH_HELD"]); self.assertNotEqual(c1.recording_health(KEY, "1", 11).state, "HEALTHY")
        second = SimulationStore(raw); c2 = core(); self.assertEqual(outcomes(c2, bound(second, m)), ["PROBE_ONLY_HEALTH_HELD"], "R105 gave VERIFIED here"); self.assertNotEqual(c2.recording_health(KEY, "1", 11).state, "HEALTHY")
        self.assertEqual(outcomes(core(), bound(first, m)), ["PROBE_ONLY_HEALTH_HELD"])
    def test_2_a_fresh_process_or_a_missing_rebind_holds_never_falls_back_to_legacy(self):
        raw, m, g, ser, first = world(GOOD); admit(g, KEY, m, GOOD); RV.require_positive(first, g); self.assertEqual(outcomes(core(), bound(first, m)), ["VERIFIED"])
        RV._REQUIRED.clear()      # FRESH_PROCESS_SIMULATED_BY_CLEARING_THE_PROCESS_REGISTRY
        c = core(); self.assertEqual(outcomes(c, bound(SimulationStore(raw), m)), ["PROBE_ONLY_HEALTH_HELD"], "the durable record says required; no gate was rebound")
        g2 = gate(lambda s: GOOD); admit(g2, KEY, m, GOOD); RV.require_positive(SimulationStore(raw), g2); self.assertEqual(outcomes(core(), bound(SimulationStore(raw), m)), ["VERIFIED"], "a rebound gate with resolved evidence works again")
    def test_3_a_late_requirement_after_green_is_enforced_on_every_wrapper_of_that_backend(self):
        raw, m, g, ser, first = world(GOOD); c = core(); self.assertEqual(outcomes(c, bound(first, m)), ["VERIFIED"]); self.assertEqual(c.recording_health(KEY, "1", 11).state, "HEALTHY")
        RV.require_positive(first, g, core=c, subjects=(KEY,)); self.assertNotEqual(c.recording_health(KEY, "1", 12).state, "HEALTHY", "the prior green no longer stands")
        self.assertEqual(outcomes(c, bound(SimulationStore(raw), m), now=13), ["PROBE_ONLY_HEALTH_HELD"], "no admitted evidence: held on a NEW wrapper too")
    def test_4_an_unbound_legacy_backend_stays_legacy_and_separate(self):
        raw, m, g, ser, first = world(); admit(g, KEY, m, EMPTY); RV.require_positive(first, g); other = SimulationStore(InMemoryObjectStore())
        self.assertEqual(outcomes(core(), bound(other, m)), ["VERIFIED"], "a different backend that was never bound keeps the legacy path")
class Evidence(unittest.TestCase):
    def tearDown(self): RV._REQUIRED.clear()
    def test_5_an_arbitrary_callable_is_not_a_required_gate(self):
        raw, m, g, ser, first = world()
        for bad in (lambda *a: None, lambda *a: "x", print): self.assertEqual(code(lambda b=bad: RV.require_positive(first, b)), "SIM_POSITIVE_REQUIREMENT_MALFORMED_HELD")
        self.assertEqual(outcomes(core(), bound(first, m)), ["VERIFIED"], "nothing was bound")
    def test_6_admission_and_exemption_need_an_independent_resolver_and_are_revocable_and_not_self_issued(self):
        raw, m, g, ser, first = world(EMPTY)
        self.assertEqual(code(lambda: g.adjudicate_exemption(KEY, "UNRESOLVED")), "SIM_POSITIVE_EXEMPTION_UNADJUDICATED_HELD", "free text is not an adjudication")
        self.assertEqual(code(lambda: g.admit(KEY, m, EMPTY, "SELF_ISSUED")), "SIM_POSITIVE_ADMISSION_UNRESOLVED_HELD", "nobody independent issued that series")
        norm = N.RequiredGate(lambda s: EMPTY); self.assertEqual(code(lambda: norm.adjudicate_exemption(KEY, "REF")), "SIM_POSITIVE_EXEMPTION_UNADJUDICATED_HELD", "no resolver, no exemption")
        g._res.exempt.add((KEY, "REF-1")); g.adjudicate_exemption(KEY, "REF-1"); RV.require_positive(first, g); self.assertEqual(outcomes(core(), bound(first, m)), ["VERIFIED"]); self.assertEqual(g.exempted, [(KEY, "REF-1")])
        g._res.exempt.clear(); self.assertEqual(outcomes(core(), bound(first, m), now=20), ["PROBE_ONLY_HEALTH_HELD"], "revoked: the exemption no longer applies")
    def test_7_the_same_value_from_a_foreign_source_is_held(self):
        raw, m, g, ser, first = world(GOOD); admit(g, KEY, m, GOOD, "SOURCE-A"); RV.require_positive(first, g); self.assertEqual(outcomes(core(), bound(first, m)), ["VERIFIED"])
        self.assertEqual(code(lambda: g.admit(KEY, m, GOOD, "SOURCE-B-FOREIGN")), "SIM_POSITIVE_ADMISSION_UNRESOLVED_HELD", "same bytes, but source B never issued them for this subject")
        g._res.prov.clear(); self.assertEqual(outcomes(core(), bound(first, m), now=30), ["PROBE_ONLY_HEALTH_HELD"], "the issuing source's provenance was revoked")
    def test_8_producer_and_reference_wrong_together_are_caught_only_by_independent_known_answers(self):
        import math, types
        from stage_a.composer.expression import evaluator as EV
        from .test_r105_positive import SQ
        m = Manifest.from_dict(SQ); series = {"close": [float(i + 2) for i in range(60)]}; raw = InMemoryObjectStore(); st = SimulationStore(raw)
        g = gate(lambda s: series); admit(g, KEY, m, series); g._res.known[KEY] = {"series": {"close": [4.0, 9.0, 16.0, 25.0]}, "expected": [2.0, 3.0, 4.0, 5.0]}
        self.assertIsNone(g(KEY, None, st, m), "clean producer: known answers match")
        from stage_a.tracker.verification import independent_traversal as IT
        keep, keep_ref = EV.math, IT._sqrt_ref; wrong = lambda x: math.sqrt(x) * (1 + 1e-12)
        EV.math = types.SimpleNamespace(sqrt=wrong, isfinite=math.isfinite); IT._sqrt_ref = wrong      # producer AND reference wrong in the SAME way: the reference comparison cannot see it
        try: both = N.check_required(SQ, series); held = g(KEY, None, st, m)
        finally: EV.math, IT._sqrt_ref = keep, keep_ref
        self.assertEqual(both["status"], N.VERIFIED, "the producer-vs-reference comparison alone is fooled"); self.assertEqual(held, "POSITIVE_KNOWN_ANSWER_MISMATCH", "the independent known answers catch it")
        g2 = gate(lambda s: series); admit(g2, KEY, m, series); self.assertIsNone(g2(KEY, None, st, m)); g3 = N.RequiredGate(lambda s: series, g2._res, require_known_answers=True); g3._adm = g2._adm
        self.assertEqual(g3(KEY, None, st, m), "POSITIVE_KNOWN_ANSWER_MISSING", "where independent known answers are required and none exist the result is a HOLD, never a pass")
if __name__ == "__main__": unittest.main()
