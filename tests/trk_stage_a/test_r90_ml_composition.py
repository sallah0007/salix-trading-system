"""R90 item A/B/C (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED). BASELINE on the R89 code (reproduced before repair, /tmp probes): (A) the handshake probe consumed on the Feed Gateway only through test fixtures, and omitting `consumer_h1` still wrote both effects; (B) of the eight accepted/issued/readback triples AAA,BBB passed correctly and ABB and BAA (accepted construction differs from the issued pair, readback echoes the issued pair) FALSELY wrote both effects. Repair: `upstream_relation(accepted_upstream=...)` re-resolves the issuance and reads the STORED accepted basis at the effect instant; `sim_ml_composition.SimFwMlConsume` (non-test, opt-in) runs the REAL MLConsumerPath.consume over the Feed's own Gateway/final store with the Gateway-pinned H1."""
import ast, inspect, itertools, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_fw_ml as X
from . import test_r84_fw_ml_bridge as BR
from .test_r87_fw_ml_connected import Conn
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
PAIR = ("MODEL-R86", "GEN-R86")
RB = lambda pair=PAIR, **o: (lambda fid, ver, ev: dict(dict(FEATURE=(fid, ver), EVENT=ev, UPSTREAM_MODEL_ID=pair[0], UPSTREAM_GENERATION_ID=pair[1], CAUSAL_FOR_EVALUATED_FORECAST=True), **o))
def world(cls="ML_FW_AUGMENTED", structural="pass", issue=True):
    f = F.Feed.new(config={"fw_ml": cls}); f.run(); c = M.SimFwMlConsume(f, structural=structural)
    if issue: c.issue()
    return f, c
class Alt(BR.Consumed):
    def _feature(self, fid, n, up=("MODEL-A", "GEN-A"), retained_up=None): return super()._feature(fid, n, up=("MODEL-B", "GEN-B"))
class Comp(unittest.TestCase):
    def test_1_the_composition_is_non_test_and_default_feed_behaviour_is_unchanged(self):
        tree = ast.parse(inspect.getsource(M)); names = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names] + [(n.module or "") for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        self.assertFalse([m for m in names if m.split(".")[0] == "tests" or "tests" in m.split(".")]); self.assertIsNone(F.DEFAULT_CFG["fw_ml"])
        f = F.Feed.new(); f.run(); self.assertEqual(code(M.SimFwMlConsume, f), "SIM_ML_COMPOSITION_FEED_HAS_NO_H1_CARRIERS_HELD"); self.assertEqual(f._ml_h1(), "SIM_FEED_ML_LEG_HAS_NO_H1_HELD")      # the old default stays held
    def test_2_the_real_consume_runs_over_the_feeds_own_gateway_with_derived_identities(self):
        f, c = world(); self.assertIs(c.gw, f.w.o["B"][1].gateway); self.assertIs(c.fs, c.gw.final_store)
        z = c.consume(readback=RB(), accepted_upstream=lambda: PAIR); self.assertEqual((z.blockers, z.qualified, c.effects()), ((), False, (1, 1)))
        self.assertEqual((c.mlid.consumer_id, c.mlid.manifest_or_dataset_binding_id, c.h1ml["ELIGIBILITY_AS_OF_T"], c.f.issued.result.forecast_time), ("ML", "D-a", 60, 60))      # derived from the stored final and its pin, equal by derivation
    def test_3_the_pinned_h1_is_the_one_used_an_omitted_or_different_one_is_not_a_silent_pass(self):
        f, c = world(); self.assertEqual(code(c.consume, readback=RB(), accepted_upstream=lambda: PAIR, consumer_h1=dict(c.h1ml, ELIGIBILITY_AS_OF_T=61)), "SIM_ML_CONSUME_H1_DIFFERS_FROM_THE_GATEWAY_PIN_HELD"); self.assertEqual(c.effects(), (0, 0))
        z = c.consume(readback=RB(), accepted_upstream=lambda: PAIR, consumer_h1=dict(c.h1ml)); self.assertEqual(z.blockers, ())
        orig = c._pinned_h1; c.fs.pin_of = lambda ident, o=c.fs.pin_of: [{}] ; self.assertEqual(code(M.SimFwMlConsume, f), "SIM_ML_CONSUME_PINNED_H1_MISSING_HELD")      # no pinned H1 -> held, never an unpinned consume
    def test_4_missing_ports_unissued_and_unknown_are_held_before_any_effect(self):
        f, c = world(); self.assertEqual(code(c.consume, readback=None, accepted_upstream=lambda: PAIR), "SIM_ML_CONSUME_INDEPENDENT_READBACK_REQUIRED_HELD"); self.assertEqual(code(c.consume, readback=RB(), accepted_upstream=None), "SIM_ML_CONSUME_ACCEPTED_BASIS_REQUIRED_HELD")
        f2, c2 = world(issue=False); f2.issuer_store._d.clear(); self.assertEqual(code(c2.consume, readback=RB(), accepted_upstream=lambda: PAIR), "SIM_ML_CONSUME_NO_ISSUANCE_HELD"); self.assertEqual((c.effects(), c2.effects()), ((0, 0), (0, 0)))
        for bad, want in ((lambda: None, "SIM_ML_CONSUME_ACCEPTED_BASIS_UNKNOWN_HELD"), (lambda: ("MODEL-R86",), "SIM_ML_CONSUME_ACCEPTED_BASIS_UNKNOWN_HELD"), (lambda: 1 / 0, "SIM_ML_CONSUME_ACCEPTED_BASIS_RAISED_HELD"), (lambda: ("", "x"), "SIM_ML_CONSUME_ACCEPTED_BASIS_UNKNOWN_HELD")):
            f3, c3 = world(); self.assertEqual(code(c3.consume, readback=RB(), accepted_upstream=bad), want); self.assertEqual(c3.effects(), (0, 0))      # R91: an unusable basis is a typed hold at the DECISION, before any staging
        f3, c3 = world(); z = c3.consume(readback=RB(), accepted_upstream=lambda: ("MODEL-X", "GEN-X")); self.assertEqual(z.blockers, ("UPSTREAM_FORECAST_RELATION_HELD:EXPECTED_BASIS_UNAVAILABLE",)); self.assertEqual(c3.effects(), (0, 0))
    def test_5_the_accepted_basis_is_reread_at_the_effect_instant_loss_substitution_and_mutation_hold(self):
        f, c = world(); state = {"v": PAIR}; calls = []
        def acc(): calls.append(1); return state["v"]
        rel = c.adapter().upstream_relation("ml", c.aug, RB(), as_of=c.asof(), accepted_upstream=acc); self.assertEqual(calls, [])      # nothing is read at construction: the effect-time callback reads
        state["v"] = ("MODEL-B", "GEN-B"); self.assertEqual(code(rel["expected_upstream"]), "SIM_AUG_ACCEPTED_BASIS_DIFFERS_FROM_ISSUED_HELD")      # substituted after relation construction
        state["v"] = PAIR; self.assertEqual(rel["expected_upstream"](), PAIR); state["v"] = None; self.assertEqual(code(rel["expected_upstream"]), "SIM_AUG_ACCEPTED_BASIS_UNKNOWN_HELD")      # lost
        z = c.consume(readback=RB(), accepted_upstream=lambda: PAIR); self.assertEqual(z.blockers, ())
        f2, c2 = world(); flips = {"n": 0}
        def flaky(): flips["n"] += 1; return PAIR if flips["n"] == 1 else ("MODEL-B", "GEN-B")      # changes DURING the consume (a second read would differ): one read per effect instant
        self.assertEqual(code(c2.consume, readback=RB(), accepted_upstream=flaky), "SIM_ML_CONSUME_ACCEPTED_BASIS_CHANGED_BEFORE_ADOPTION_HELD"); self.assertEqual(c2.effects(), (0, 0))      # R91: the basis is re-read inside the adoption section; a changed answer is held with zero writes
    def test_6_issuance_changed_after_the_relation_is_held(self):
        f, c = world(); rel = c.adapter().upstream_relation("ml", c.aug, RB(), as_of=c.asof(), accepted_upstream=lambda: PAIR)
        k = [k for k in c.f.issuer_store._d if "issu" in str(k).lower() or "sim" in str(k).lower()]; self.assertTrue(k)
        c.f.issuer_store._d.clear(); self.assertTrue(code(rel["expected_upstream"]).startswith("SIM_AUG_"))      # the persisted issuance is gone: nothing to resolve
    def test_7_wrong_class_and_withheld_fw_are_held(self):
        f, c = world("ML_STANDALONE"); self.assertTrue(code(c.consume, readback=RB(), accepted_upstream=lambda: PAIR).startswith("SIM_AUG_")); self.assertEqual(c.effects(), (0, 0))
        f2, c2 = world(structural="withheld"); self.assertEqual(code(c2.consume, readback=RB(), accepted_upstream=lambda: PAIR), "SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD"); self.assertEqual(c2.effects(), (0, 0))
class Triples(unittest.TestCase):
    """the eight accepted(A/B) x issued(A/B) x readback(A/B) triples on the REAL learned consume world (accepted construction anchored through upstream_basis.expected_upstream_from_retained inside `stored_up`)"""
    def run_triple(self, a, i, r, bound=True):
        l = (Alt if a == "B" else BR.Consumed)(); l.setUp(); self.addCleanup(l.tearDown); go, fv, *_ = l.build()
        c = Conn(); c.issue(model_id="MODEL-" + i, generation_id="GEN-" + i)
        rr = (Alt if r == "B" else BR.Consumed)(); rr.setUp(); self.addCleanup(rr.tearDown); _, rfv, *_ = rr.build(); rb = rr.relation(rfv, rfv["symbol_of"])["readback"]
        kw = dict(accepted_upstream=lambda: l.stored_up(l.parts["fkb"])) if bound else {}
        rel = c.adapter().upstream_relation("ml", c.aug, rb, as_of=c.asof(), **kw); s0 = l.state(); z = go("exact", feature_view=fv, upstream_forecast_relation=rel); return z.blockers, l.state() != s0
    def test_8_all_eight_triples_only_aaa_and_bbb_write_when_the_accepted_basis_is_bound(self):
        got = {a + i + r: self.run_triple(a, i, r) for a, i, r in itertools.product("AB", "AB", "AB")}
        for k, (bl, wrote) in got.items(): self.assertEqual(wrote, k in ("AAA", "BBB"), (k, bl)); self.assertEqual(bl == (), k in ("AAA", "BBB"), k)
    def test_9_the_unbound_legacy_relation_reproduces_the_two_false_passes_and_is_labelled(self):
        for k in ("ABB", "BAA"):
            bl, wrote = self.run_triple(k[0], k[1], k[2], bound=False); self.assertEqual((bl, wrote), ((), True), k)      # REPRODUCED: false pass of the legacy relation (kept as the characterisation, never strict evidence)
        c = Conn(); c.issue(); self.assertFalse(c.adapter().upstream_relation("ml", c.aug, RB(), as_of=c.asof())["accepted_basis_bound"])
class Time(unittest.TestCase):
    """R90 item C. BASELINE (R89 code): Conn(ml_as_of=t, fw_as_of=t) + issue(eligible_from=t) + resolve(as_of=t) succeeded at 60, 61 and 1000 with the Gateway window fence still 60 (three caller echoes agreed). Now: source fence (Gateway-issued binding), forecast time, FW event/availability and eligibility are separate; a forecast time different from the fence needs an independently pinned decision record."""
    def conn(self, t):
        c = Conn(ml_as_of=t, fw_as_of=t); c.issue(forecast_time=t, eligible_from=t); return c
    def test_10_joint_shift_without_evidence_is_held_at_61_and_1000_and_equal_to_the_fence_passes(self):
        for t in (61, 1000): c = self.conn(t); self.assertEqual((c.mlb.fence, code(c.adapter().resolve, "ml", c.aug, as_of=t)), (60, "SIM_AUG_FORECAST_TIME_NOT_INDEPENDENTLY_PINNED_HELD"), t)
        c = self.conn(60); self.assertTrue(c.adapter().resolve("ml", c.aug, as_of=60).usable_for_simulation)      # equal to the Gateway fence: that IS the independent pin
    def test_11_legitimate_different_times_need_an_exact_record_and_any_mismatch_holds(self):
        for t in (61, 1000):
            c = self.conn(t); fd = X.SimForecastDecisions(c.store.__class__()); a = lambda: X.SimAugmentedAdapter(c.desk, c.od, c.gw, X.SimPredictiveIssuer(c.store), fd)
            self.assertEqual(code(a().resolve, "ml", c.aug, as_of=t), "SIM_AUG_FORECAST_TIME_NOT_INDEPENDENTLY_PINNED_HELD")      # no record yet
            fd.record("ml-a", c.mlb, t); self.assertTrue(a().resolve("ml", c.aug, as_of=t).usable_for_simulation)
            self.assertEqual(code(fd.record, "ml-a", c.mlb, t + 1), "SIM_AUG_FORECAST_DECISION_ALREADY_RECORDED_DIFFERENTLY_HELD")      # first writer wins
    def test_12_a_record_for_another_time_binding_or_request_and_a_time_before_the_fence_hold(self):
        c = self.conn(61); st = c.store.__class__(); fd = X.SimForecastDecisions(st); a = lambda: X.SimAugmentedAdapter(c.desk, c.od, c.gw, X.SimPredictiveIssuer(c.store), fd)
        fd.record("ml-a", c.mlb, 62); self.assertEqual(code(a().resolve, "ml", c.aug, as_of=61), "SIM_AUG_FORECAST_TIME_NOT_INDEPENDENTLY_PINNED_HELD")      # record names 62, issuance and pins say 61
        c2 = self.conn(61); fd2 = X.SimForecastDecisions(c2.store.__class__()); fd2._st.put_if_absent(fd2._key("ml-a"), fd.lookup("ml-a") and __import__("json").dumps(dict(fd.lookup("ml-a"), forecast_time=61, binding_digest="0" * 64), sort_keys=True, separators=(",", ":")).encode())
        self.assertEqual(code(X.SimAugmentedAdapter(c2.desk, c2.od, c2.gw, X.SimPredictiveIssuer(c2.store), fd2).resolve, "ml", c2.aug, as_of=61), "SIM_AUG_FORECAST_TIME_NOT_INDEPENDENTLY_PINNED_HELD")      # another binding's digest
        for t in (59, 30):
            c3 = Conn(ml_as_of=t, fw_as_of=t); c3.issue(forecast_time=t, eligible_from=33); fd3 = X.SimForecastDecisions(c3.store.__class__()); fd3.record("ml-a", c3.mlb, t)
            self.assertEqual(code(X.SimAugmentedAdapter(c3.desk, c3.od, c3.gw, X.SimPredictiveIssuer(c3.store), fd3).resolve, "ml", c3.aug, as_of=40), "SIM_AUG_FORECAST_BEFORE_THE_SOURCE_FENCE_HELD", t)      # a record never licenses a forecast before the knowledge fence
    def test_13_source_fence_event_availability_forecast_and_eligibility_are_distinct_quantities(self):
        c = Conn(); self.assertEqual((c.mlb.fence, c.fwb.entry.event_time, c.fwb.entry.available_asof, c.h1ml["ELIGIBILITY_AS_OF_T"]), (60, 31, 22, 60)); self.assertEqual(len({c.mlb.fence, c.fwb.entry.event_time, c.fwb.entry.available_asof}), 3)
        c.issue(eligible_from=33); self.assertTrue(c.adapter().resolve("ml", c.aug, as_of=33).usable_for_simulation); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=32), "SIM_AUG_PREDICTIVE_NOT_CAUSALLY_ELIGIBLE_HELD")      # eligibility 33 vs as_of 32: not the fence, not the forecast time
if __name__ == "__main__": unittest.main()
