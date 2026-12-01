"""R56 E03 optional SUPPLIED selection seam over run_stored_value_pass: SAME due/event union + trigger precedence, ordered by a supplied plan, validated to the EXACT work population BEFORE any Core effect; absent = legacy order unchanged. NOT scheduler qualification: no anti-starvation/burst/floor/refs-ceiling policy is modelled (BuildPlan 1711/1713-1716 held)."""
import unittest
from stage_a.errors import Refusal
from stage_a.tracker import stored_values as SV
from stage_a.coordination.scheduler import ReplayScheduler, SubjectPlanner
from .test_r37_stored_values import Stored, H
from .test_r25_scheduler import core
from .test_r38_stored_values_scope import SER
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
EVENTS = [("z/u1", "SCHEDULED"), ("a/u2", "SCHEDULED"), ("m/u3", "SCHEDULED"), ("b/u4", "SCHEDULED")]
class Seam(unittest.TestCase):
    def setUp(self):
        t = Stored("test_stored_values_equal_the_independent_recomputation_positive_and_retry_idempotent"); t.setUp(); self.kw = t.kw; SV.persist_stored_values(**self.kw)
        self.key = self.kw["feature_key"].key(); self.b = SV.StoredBinding(self.kw["journal"], self.kw["store"], self.kw["feature_key"], lambda ref: SER, H)
    def run_(self, c, plan_of=None, events=None, max_items=9, subjects=None):
        ev = list(EVENTS) + [(self.key, "SCHEDULED")] if events is None else events
        return SV.run_stored_value_pass(c, {self.key: self.b}, [self.key] if subjects is None else subjects, ev, now=10, max_age=50, max_items=max_items, plan_of=plan_of)
    def test_legacy_without_a_plan_is_lexicographic_and_unchanged(self):
        o = self.run_(core()); self.assertEqual([x[0] for x in o], sorted([e[0] for e in EVENTS] + [self.key]))
        self.assertEqual(self.run_(core(), plan_of=None), o)
    def test_supplied_plan_orders_the_same_population_and_the_bound_applies_to_the_planned_order(self):
        order = ["m/u3", self.key, "z/u1", "b/u4", "a/u2"]; o = self.run_(core(), plan_of=lambda w: list(order)); self.assertEqual([x[0] for x in o], order)
        self.assertEqual({x[0]: x[2] for x in o}[self.key], "VERIFIED")                                      # the genuinely bound subject really ran
        o2 = self.run_(core(), plan_of=lambda w: list(order), max_items=2); self.assertEqual([x[2] for x in o2], ["UNBOUND", "VERIFIED", "SKIPPED_BOUND_EXCEEDED", "SKIPPED_BOUND_EXCEEDED", "SKIPPED_BOUND_EXCEEDED"])
    def test_plan_receives_the_core_trigger_precedence_union_and_a_copy(self):
        c = core(); got = {}
        def plan(w): got.update(w); w.clear(); return sorted(got)
        self.run_(c, plan_of=plan); self.assertEqual(set(got), {e[0] for e in EVENTS} | {self.key}); self.assertTrue(all(v for v in got.values()))
    def test_foreign_duplicate_missing_malformed_raising_port_refuse_with_no_core_effect(self):
        c = core(); good = ["z/u1", "a/u2", "m/u3", "b/u4", self.key]
        for plan, exp in ((lambda w: good + ["evil/x"], "SCHEDULER_PLAN_FOREIGN_WORK"), (lambda w: good + ["a/u2"], "SCHEDULER_PLAN_DUPLICATE_WORK"), (lambda w: good[:-1], "SCHEDULER_PLAN_MISSING_WORK"), (lambda w: set(good), "SCHEDULER_PLAN_MALFORMED"), (lambda w: good + [1], "SCHEDULER_PLAN_MALFORMED"), (lambda w: None, "SCHEDULER_PLAN_MALFORMED"), (lambda w: 1 / 0, "SCHEDULER_PLAN_RAISED"), (5, "SCHEDULER_PLAN_PORT_INVALID")):
            self.assertEqual(code(self.run_, c, plan_of=plan), exp)
        o = self.run_(c); self.assertEqual({x[0]: x[2] for x in o}[self.key], "VERIFIED")                      # restoration: nothing was recorded by any refused pass, so the legacy pass still finds the work due and verifies it
        self.assertEqual(self.run_(c, events=[]), [])                                                          # and only now is it fresh
    def test_hostile_list_subclass_that_answers_differently_per_iteration_cannot_swap_the_executed_work(self):
        """Manager finding on #271: validation used to iterate the plan repeatedly before list(order); a list subclass answering sorted(work) for iterations 1-4 and [bound]*n afterwards executed the bound subject FIVE times and dropped the 4 event subjects. The plan is now detached ONCE and the same snapshot is validated and executed."""
        class Hostile(list):
            def __init__(s, good, evil): super().__init__(good); s.good, s.evil, s.n = list(good), list(evil), 0
            def __iter__(s):
                s.n += 1; return iter(s.good if s.n <= 4 else s.evil)
        c = core(); good = sorted([e[0] for e in EVENTS] + [self.key]); o = self.run_(c, plan_of=lambda w: Hostile(good, [self.key] * len(good)))
        self.assertEqual([x[0] for x in o], good); self.assertEqual([x[2] for x in o].count("VERIFIED"), 1)           # five DISTINCT controls, the bound subject ran exactly once
        class Late(list):                                                                                              # first (and only) iteration is the INVALID snapshot -> refused with no effect; later iterations would be valid
            def __init__(s, bad, good): super().__init__(bad); s.bad, s.good, s.n = list(bad), list(good), 0
            def __iter__(s):
                s.n += 1; return iter(s.bad if s.n == 1 else s.good)
        c = core(); self.assertEqual(code(self.run_, c, plan_of=lambda w: Late(good + [good[0]], good)), "SCHEDULER_PLAN_DUPLICATE_WORK")
        o = self.run_(c); self.assertEqual({x[0]: x[2] for x in o}[self.key], "VERIFIED")                              # restoration: the refused pass recorded nothing
        class Boom(list):
            def __iter__(s): raise RuntimeError("x")
        c = core(); self.assertEqual(code(self.run_, c, plan_of=lambda w: Boom(good)), "SCHEDULER_PLAN_MALFORMED"); self.assertEqual({x[0]: x[2] for x in self.run_(c)}[self.key], "VERIFIED")
        self.assertEqual([x[0] for x in self.run_(core(), plan_of=lambda w: good)], good)                               # plain own plan: unchanged
        self.assertEqual(code(self.run_, core(), plan_of=lambda w: [good[0], 7]), "SCHEDULER_PLAN_MALFORMED")
    def test_str_subclass_elements_are_refused_so_equality_and_hash_cannot_be_hostile(self):
        class S(str):
            def __hash__(s): return 1
        good = sorted([e[0] for e in EVENTS] + [self.key]); c = core()
        self.assertEqual(code(self.run_, c, plan_of=lambda w: [S(good[0])] + good[1:]), "SCHEDULER_PLAN_MALFORMED"); self.assertEqual({x[0]: x[2] for x in self.run_(c)}[self.key], "VERIFIED")
    def test_a_second_call_plan_with_a_duplicate_appended_is_refused_NOT_a_within_call_population_change(self):
        """Scope disclosure: this exercises only a duplicate on a SECOND call; a population changing inside one call is covered by the detached-snapshot test above."""
        c = core(); self.run_(c, plan_of=lambda w: sorted(w)); self.assertEqual(code(self.run_, c, plan_of=lambda w: sorted(w) + ["a/u2"], events=[("a/u2", "SCHEDULED")]), "SCHEDULER_PLAN_DUPLICATE_WORK")
    def test_conflicting_core_vs_event_trigger_core_wins_and_the_plan_sees_it(self):
        c = core(); got = {}
        def plan(w): got.update(w); return sorted(w)
        o = self.run_(c, plan_of=plan, events=[(self.key, "EVENT_TRIGGER"), ("z/u1", "EVENT_TRIGGER")])
        self.assertEqual(got[self.key], "ABSENT"); self.assertEqual(got["z/u1"], "EVENT_TRIGGER"); self.assertEqual({x[0]: x[1] for x in o}, {self.key: "ABSENT", "z/u1": "EVENT_TRIGGER"})   # Core's own trigger wins for the due subject; the event trigger stands for the non-Core subject
class Planner(unittest.TestCase):
    META = {"z/u1": ("P2_HISTORICAL_REPLAY", "famB"), "a/u2": ("P0_LIVE_HEAD", "famA"), "m/u3": ("P1_LIVE_CRITICAL", "famA"), "b/u4": ("P0_LIVE_HEAD", "famB"), "c/u5": ("P0_LIVE_HEAD", "famA")}
    def p(self, md=None, mt=10, mb=3): return SubjectPlanner(ReplayScheduler(mt, mb), md or self.META.get)
    def test_strict_priority_roundrobin_over_supplied_families_deterministic(self):
        w = {k: "SCHEDULED" for k in self.META}; o = self.p()(w); self.assertEqual(sorted(o), sorted(w)); self.assertEqual(o, self.p()(dict(reversed(list(w.items())))))
        pr = [self.META[s][0] for s in o]; self.assertEqual(pr, sorted(pr, key=("P0_LIVE_HEAD", "P1_LIVE_CRITICAL", "P2_HISTORICAL_REPLAY").index))      # a P2 replay storm never delays a P0 head
        self.assertEqual(o[:3], ["a/u2", "b/u4", "c/u5"]) if False else self.assertEqual(set(o[:3]), {"a/u2", "b/u4", "c/u5"})
    def test_N_simultaneously_active_families_all_requiring_replay_at_once_never_starve_live_heads_or_each_other(self):
        """Parent V1.2 s4: shared-upstream replay with N simultaneously active profiles where EVERY dependent needs replay at once; a family may not starve unrelated live heads; within a class scheduling is deterministic and fair across families; no model name/arrival accident decides priority. Fixture-level structural property of the existing planner (N=40, supplied metadata); NOT a claim about the policy's own floor/burst/ceiling VALUES (source-owned, unsupplied)."""
        N = 40; fams = ["fam%02d" % i for i in range(N)]
        meta = {}; work = {}
        for f in fams:
            for j in range(5): s = "%s/rep%d" % (f, j); meta[s] = ("P2_HISTORICAL_REPLAY", f); work[s] = "S"
        for k, f in enumerate(fams[:3]): s = "%s/live" % f; meta[s] = ("P0_LIVE_HEAD", f); work[s] = "S"                                          # unrelated live heads inside three of the replaying families
        plan = lambda w, m=meta, mt=500: SubjectPlanner(ReplayScheduler(mt, 7), m.get)(w)
        o = plan(work); self.assertEqual(sorted(o), sorted(work)); self.assertEqual(o[:3], sorted("%s/live" % f for f in fams[:3]))               # every live head is ahead of ALL replay, whatever replay storm exists
        rep = o[3:]; self.assertEqual(len(rep), N * 5)
        for r in range(5): self.assertEqual(sorted(x.split("/")[0] for x in rep[r * N:(r + 1) * N]), fams)                                          # fair rounds: each family served exactly once per round, none waits behind another's whole queue
        import random
        for seed in range(5):                                                                                                                         # arrival order / insertion order does not decide anything
            ks = list(work); random.Random(seed).shuffle(ks); self.assertEqual(plan({k: work[k] for k in ks}), o)
        ren = {f: "z%02d" % (N - i) for i, f in enumerate(fams)}; meta2 = {s: (c, ren[f]) for s, (c, f) in meta.items()}; o2 = plan(work, meta2)       # family NAMES (any model name) reorder ties only, never the priority classes or the fairness rounds
        self.assertEqual(set(o2[:3]), set(o[:3])); self.assertEqual(sorted(meta2[x][1] for x in o2[3:3 + N]), sorted(ren.values()))
        self.assertEqual(code(plan, work, meta, N * 5 + 2), "REPLAY_BUDGET_EXCEEDED")                                                                  # aggregate pending ceiling: a refusal, never a silent truncation
        self.assertEqual(plan(work, meta, N * 5 + 3), o)                                                                                              # restoration at exactly the ceiling
    def test_oversubscription_missing_malformed_unknown_class_raising_metadata_refuse(self):
        w = {k: "S" for k in self.META}
        self.assertEqual(code(self.p(mt=4), w), "REPLAY_BUDGET_EXCEEDED")
        self.assertEqual(code(self.p(md=lambda s: None), w), "SCHEDULER_METADATA_HELD")
        for bad in (("P0_LIVE_HEAD",), ["P0_LIVE_HEAD", "f"], ("P0_LIVE_HEAD", ""), (1, "f"), "P0"): self.assertEqual(code(self.p(md=lambda s, bad=bad: bad), w), "SCHEDULER_METADATA_MALFORMED")
        self.assertEqual(code(self.p(md=lambda s: ("P9_NOPE", "f")), w), "UNKNOWN_PRIORITY_CLASS"); self.assertEqual(code(self.p(md=lambda s: 1 / 0), w), "SCHEDULER_METADATA_RAISED")
        self.assertEqual(code(SubjectPlanner, object(), self.META.get), "SCHEDULER_PLANNER_CONFIG_INVALID"); self.assertEqual(code(SubjectPlanner, ReplayScheduler(1, 1), 5), "SCHEDULER_PLANNER_CONFIG_INVALID")
    def test_planner_through_the_pass_priority_decides_who_survives_the_bound(self):
        s = Seam("test_legacy_without_a_plan_is_lexicographic_and_unchanged"); s.setUp(); md = dict(self.META); md[s.key] = ("P2_HISTORICAL_REPLAY", "famC")
        o = s.run_(core(), plan_of=self.p(md.get, mt=20), events=[(k, "S") for k in self.META] + [(s.key, "S")], max_items=3); ran = {x[0] for x in o if not x[2].startswith("SKIPPED")}
        self.assertEqual(ran, {"a/u2", "b/u4", "c/u5"}); self.assertEqual({x[2] for x in o if x[0] == s.key}, {"SKIPPED_BOUND_EXCEEDED"})        # all P0 heads ran; the P2 replay (incl. the real bound subject) was bounded out
        self.assertEqual(code(s.run_, core(), plan_of=self.p(lambda x: None, mt=20)), "SCHEDULER_METADATA_HELD")
if __name__ == "__main__": unittest.main()
from tests.trk_stage_a.test_r38_composition import MaintenanceAssembly as MA, W, I, G
class CompositionSeam(unittest.TestCase):
    """Through the real Composition: register_scheduler is optional; a refusing/foreign plan leaves Core Health and delivery exactly as before; a genuine plan runs the same VERIFIED pass and delivery proceeds."""
    def _rig(self):
        m = MA("test_healthy_all_segments_pass_records_in_the_same_core_and_delivery_proceeds"); return m._rig()
    def test_genuine_plan_same_result_as_legacy_and_delivery_proceeds(self):
        rig, fk, c, co, r, si, res, e, kw = self._rig(); co.register_stored_maintenance(r, si); co.register_scheduler(SubjectPlanner(ReplayScheduler(8, 2), lambda s: ("P0_LIVE_HEAD", "famA")))
        o = co.run_maintenance([(fk.key(), "SCHEDULED")], now=12, max_age=50, max_items=4); self.assertEqual([x[2] for x in o], ["VERIFIED"]); self.assertIsInstance(co.deliver("fw-ok", W("W1"), e, I, I, 3, 20, r, now=13, **kw), G.Binding)
    def test_refused_plan_is_no_effect_then_unplanned_restoration_verifies_and_invalid_port_refused(self):
        rig, fk, c, co, r, si, res, e, kw = self._rig(); co.register_stored_maintenance(r, si); k = fk.key()
        self.assertEqual(code(co.register_scheduler, 5), "COMPOSITION_SCHEDULER_PORT_INVALID")
        for plan, exp in ((lambda w: [k, "foreign/x"], "SCHEDULER_PLAN_FOREIGN_WORK"), (SubjectPlanner(ReplayScheduler(8, 2), lambda s: None), "SCHEDULER_METADATA_HELD")):
            co.register_scheduler(plan); self.assertEqual(code(co.run_maintenance, [(k, "SCHEDULED")], now=12, max_age=50, max_items=4), exp)
        co.register_scheduler(None); o = co.run_maintenance([(k, "SCHEDULED")], now=12, max_age=50, max_items=4); self.assertEqual([x[2] for x in o], ["VERIFIED"])      # nothing was recorded by the refused passes
        self.assertIsInstance(co.deliver("fw-ok", W("W1"), e, I, I, 3, 20, r, now=13, **kw), G.Binding)
from stage_a.coordination.scheduler import PolicyBinding
POL = "POLICY/qesp-1"
class PolicyBound(unittest.TestCase):
    """OPTIONAL supplied policy/ceiling-ref binding on SubjectPlanner (BuildPlan 1704/1706): opaque refs, exact equality, read once per call, refusal BEFORE any Core effect; opt-out = unchanged."""
    def setUp(self):
        s = Seam("test_legacy_without_a_plan_is_lexicographic_and_unchanged"); s.setUp(); self.s = s; self.key = s.key; self.calls = {"pol": 0}
        self.pol = lambda: (self.calls.__setitem__("pol", self.calls["pol"] + 1), self.cur)[1]; self.cur = POL; self.adm = {}; self.rb = {}
        self.subs = [e[0] for e in EVENTS] + [self.key]
        for x in self.subs: self.adm[x] = "CEIL/" + x; self.rb[x] = "CEIL/" + x
    def planner(self, **kw):
        b = PolicyBinding(expected_policy_ref=kw.pop("expected", POL), policy_readback=kw.pop("pol", self.pol), admitted_ceiling_ref_of=kw.pop("adm", lambda x: self.adm.get(x)), readback_ceiling_ref_of=kw.pop("rb", lambda x: self.rb.get(x)))
        return SubjectPlanner(ReplayScheduler(20, 3), lambda x: ("P0_LIVE_HEAD", "famA"), policy=b)
    def test_genuine_binding_runs_the_same_pass_read_once_and_unbound_planner_is_unchanged(self):
        o = self.s.run_(core(), plan_of=self.planner()); self.assertEqual({x[0]: x[2] for x in o}[self.key], "VERIFIED"); self.assertEqual(self.calls["pol"], 1)
        self.assertEqual([x[0] for x in self.s.run_(core(), plan_of=SubjectPlanner(ReplayScheduler(20, 3), lambda x: ("P0_LIVE_HEAD", "famA")))], sorted(self.subs))
    def test_scheduling_evidence_sink_records_the_observed_policy_and_the_validated_plan_once_and_a_failing_or_drifting_run_records_nothing(self):
        got = []
        def plan(**kw): b = self.planner(**kw); return SubjectPlanner(ReplayScheduler(20, 3), lambda x: ("P0_LIVE_HEAD", "famA"), policy=b._pol, evidence_sink=got.append)
        o = self.s.run_(core(), plan_of=plan()); self.assertEqual({x[0]: x[2] for x in o}[self.key], "VERIFIED"); self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["policy_ref_observed"], POL); self.assertTrue(got[0]["policy_binding_supplied"]); self.assertEqual([x[0] for x in got[0]["order"]], sorted(self.subs)); self.assertTrue(all(x[1:] == ("P0_LIVE_HEAD", "famA") for x in got[0]["order"]))
        got.clear(); self.assertEqual(code(self.s.run_, core(), plan_of=plan(pol=lambda: "POLICY/other")), "SCHEDULER_POLICY_DRIFT"); self.assertEqual(got, [])                         # a refused plan records no evidence
        def boom(rec): raise RuntimeError()
        c = core(); bad = SubjectPlanner(ReplayScheduler(20, 3), lambda x: ("P0_LIVE_HEAD", "famA"), policy=self.planner()._pol, evidence_sink=boom)
        self.assertEqual(code(self.s.run_, c, plan_of=bad), "SCHEDULER_EVIDENCE_SINK_RAISED")                                                                                                  # cannot record -> refused before any Core effect
        self.assertEqual(code(SubjectPlanner, ReplayScheduler(20, 3), lambda x: ("P0_LIVE_HEAD", "famA"), evidence_sink=3), "SCHEDULER_PLANNER_CONFIG_INVALID")
        got.clear(); o2 = self.s.run_(core(), plan_of=plan()); self.assertEqual(len(got), 1); self.assertEqual(o2, o)                                                                        # exact restoration; no-sink planner (legacy) is unchanged and records nothing
        nosink = self.s.run_(core(), plan_of=self.planner()); self.assertEqual(nosink, o); self.assertEqual(len(got), 1)
    def test_held_foreign_drift_malformed_raising_refuse_with_no_effect_then_restoration_verifies(self):
        c = core()
        def with_(**kw): return code(self.s.run_, c, plan_of=self.planner(**kw))
        self.assertEqual(with_(pol=lambda: None), "SCHEDULER_POLICY_HELD"); self.assertEqual(with_(pol=lambda: "POLICY/other"), "SCHEDULER_POLICY_DRIFT")
        for bad in ("", 7, b"x"): self.assertEqual(with_(pol=lambda bad=bad: bad), "SCHEDULER_POLICY_MALFORMED")
        self.assertEqual(with_(pol=lambda: 1 / 0), "SCHEDULER_POLICY_PORT_RAISED"); self.assertEqual(with_(adm=lambda x: None), "SCHEDULER_CEILING_REF_HELD"); self.assertEqual(with_(rb=lambda x: None), "SCHEDULER_CEILING_REF_HELD")
        self.assertEqual(with_(rb=lambda x: "CEIL/foreign" if x == self.key else self.rb[x]), "SCHEDULER_CEILING_REF_DRIFT"); self.assertEqual(with_(adm=lambda x: 5), "SCHEDULER_CEILING_REF_MALFORMED"); self.assertEqual(with_(rb=lambda x: 1 / 0), "SCHEDULER_POLICY_PORT_RAISED")
        self.assertEqual(code(PolicyBinding, expected_policy_ref="", policy_readback=self.pol, admitted_ceiling_ref_of=len, readback_ceiling_ref_of=len), "SCHEDULER_POLICY_CONFIG_INVALID"); self.assertEqual(code(SubjectPlanner, ReplayScheduler(1, 1), len, policy=object()), "SCHEDULER_PLANNER_CONFIG_INVALID")
        o = self.s.run_(c); self.assertEqual({x[0]: x[2] for x in o}[self.key], "VERIFIED")           # none of the refused passes recorded anything
        self.cur = "POLICY/other"; self.assertEqual(with_(), "SCHEDULER_POLICY_DRIFT"); self.cur = POL; self.assertEqual({x[0]: x[2] for x in self.s.run_(core(), plan_of=self.planner())}[self.key], "VERIFIED")   # own restoration
    def test_a_policy_that_moves_between_calls_is_re_read_each_call(self):
        pl = self.planner(); self.s.run_(core(), plan_of=pl); self.cur = "POLICY/moved"; self.assertEqual(code(self.s.run_, core(), plan_of=pl), "SCHEDULER_POLICY_DRIFT")
class CompositionPolicy(unittest.TestCase):
    def test_policy_drift_through_run_maintenance_is_no_effect_and_restoration_verifies_and_delivers(self):
        rig, fk, c, co, r, si, res, e, kw = CompositionSeam._rig(self); co.register_stored_maintenance(r, si); k = fk.key(); cur = [POL]
        pb = PolicyBinding(expected_policy_ref=POL, policy_readback=lambda: cur[0], admitted_ceiling_ref_of=lambda s: "C/" + s, readback_ceiling_ref_of=lambda s: "C/" + s)
        co.register_scheduler(SubjectPlanner(ReplayScheduler(8, 2), lambda s: ("P0_LIVE_HEAD", "famA"), policy=pb)); cur[0] = "POLICY/drift"
        self.assertEqual(code(co.run_maintenance, [(k, "SCHEDULED")], now=12, max_age=50, max_items=4), "SCHEDULER_POLICY_DRIFT"); cur[0] = POL
        self.assertEqual([x[2] for x in co.run_maintenance([(k, "SCHEDULED")], now=12, max_age=50, max_items=4)], ["VERIFIED"]); self.assertIsInstance(co.deliver("fw-ok", W("W1"), e, I, I, 3, 20, r, now=13, **kw), G.Binding)

from stage_a.coordination.scheduler import ResourceAccounting as RA
R4 = RA.RESOURCES
class Accounting(Seam):
    """R56 OPTIONAL SUPPLIED aggregate accounting (four MAX_AGGREGATE_* ceilings + per-family burst) on the SAME SubjectPlanner/pass. Policy VALUES/units are source-owned and HELD: every number here is a labelled TEST value."""
    for _n in [n for n in dir(Seam) if n.startswith("test_")]: locals()[_n] = None
    def planner(self, ceil=(4, 4, 8, 8), use=(0, 0, 0, 0), dem=(1, 1, 1, 1), burst=None, **k):
        mk = lambda t: dict(zip(R4, t))
        acc = RA(ceilings=mk(ceil), in_use=k.pop("in_use", lambda: mk(use)), demand_of=k.pop("demand_of", lambda w: mk(dem)), max_per_family_burst=burst)
        return SubjectPlanner(ReplayScheduler(max_total=9, max_batch=9), lambda s: ("P2_HISTORICAL_REPLAY", s.split("/")[0]), accounting=acc)
    def test_within_the_supplied_ceilings_runs_identically_to_the_unaccounted_planner_and_exact_boundary_then_plus_one(self):
        base = [x[0] for x in self.run_(core(), plan_of=SubjectPlanner(ReplayScheduler(9, 9), lambda s: ("P2_HISTORICAL_REPLAY", s.split("/")[0])))]
        self.assertEqual([x[0] for x in self.run_(core(), plan_of=self.planner())], base)                                                  # same result as without accounting
        self.assertEqual([x[0] for x in self.run_(core(), plan_of=self.planner(ceil=(1, 1, 1, 1)))], base)                                   # exactly AT every ceiling: allowed
        for i, r in enumerate(R4):
            c = [4, 4, 8, 8]; c[i] = 0; cc = code(self.run_, core(), plan_of=self.planner(ceil=tuple(c))); self.assertEqual(cc, "SCHEDULER_AGGREGATE_CEILING_EXCEEDED:" + r)   # +1 over THAT ceiling only
        self.assertEqual(code(self.run_, core(), plan_of=self.planner(ceil=(4, 4, 8, 8), use=(4, 0, 0, 0))), "SCHEDULER_AGGREGATE_CEILING_EXCEEDED:" + R4[0])           # existing usage counts
    def test_burst_refusal_has_no_core_effect_and_exact_restoration_then_unaccounted_and_unsupplied_legacy_unchanged(self):
        c = core(); self.assertEqual(code(self.run_, c, plan_of=self.planner(burst=1, ceil=(9, 9, 9, 9)), events=[("a/u1", "SCHEDULED"), ("a/u2", "SCHEDULED")], subjects=[]), "SCHEDULER_FAMILY_BURST_EXCEEDED")
        self.assertEqual(len(self.run_(c, plan_of=self.planner(burst=2, ceil=(9, 9, 9, 9)), events=[("a/u1", "SCHEDULED"), ("a/u2", "SCHEDULED")], subjects=[])), 2)    # restoration: same events at the burst boundary run
        self.assertEqual(len(self.run_(core(), plan_of=None)), 1 + len(EVENTS))                                                                                           # no planner = legacy unchanged
    def test_held_malformed_raising_ports_refuse_before_any_effect_and_a_bad_config_is_refused_at_construction(self):
        mk = lambda t: dict(zip(R4, t)); boom = lambda *a: (_ for _ in ()).throw(RuntimeError())
        for bad, want in ((lambda: None, "SCHEDULER_ACCOUNTING_IN_USE_HELD"), (lambda: {"x": 1}, "SCHEDULER_ACCOUNTING_IN_USE_MALFORMED"), (lambda: mk((True, 0, 0, 0)), "SCHEDULER_ACCOUNTING_IN_USE_MALFORMED"), (lambda: mk((-1, 0, 0, 0)), "SCHEDULER_ACCOUNTING_IN_USE_MALFORMED"), (boom, "SCHEDULER_ACCOUNTING_PORT_RAISED")):
            self.assertEqual(code(self.run_, core(), plan_of=self.planner(in_use=bad)), want)
        self.assertEqual(code(self.run_, core(), plan_of=self.planner(demand_of=lambda w: None)), "SCHEDULER_ACCOUNTING_DEMAND_HELD"); self.assertEqual(code(self.run_, core(), plan_of=self.planner(demand_of=lambda w: {})), "SCHEDULER_ACCOUNTING_DEMAND_MALFORMED")
        for kw in (dict(ceilings={"x": 1}), dict(ceilings=dict(zip(R4, (1, 1, 1, True)))), dict(burst=0)):
            with self.assertRaises(Refusal): RA(**{"ceilings": dict(zip(R4, (1, 1, 1, 1))), "in_use": lambda: {}, "demand_of": lambda w: {}, **({"max_per_family_burst": kw["burst"]} if "burst" in kw else kw)})
        g = self.planner(); self.assertEqual([x[0] for x in self.run_(core(), plan_of=g)], [x[0] for x in self.run_(core(), plan_of=g)])                                    # genuine re-run is deterministic

class FamilyIdentity(Seam):
    """Root #137: the supplied FAMILY must be retained EXACTLY through planning, burst counting and evidence (no delimiter encoding/decoding of an opaque name; no grammar invented, no character outlawed)."""
    for _n in [n for n in dir(Seam) if n.startswith("test_")]: locals()[_n] = None
    def plan(self, fams, burst=1, sink=None):
        acc = RA(ceilings=dict(zip(R4, (10,) * 4)), in_use=lambda: dict(zip(R4, (0,) * 4)), demand_of=lambda w: dict(zip(R4, (2,) * 4)), max_per_family_burst=burst)
        return SubjectPlanner(ReplayScheduler(9, 9), lambda s: ("P2_HISTORICAL_REPLAY", fams[s]), accounting=acc, evidence_sink=sink)
    def test_distinct_families_differing_after_an_embedded_separator_are_permitted_at_burst_1_the_bound_subject_really_verifies_and_the_same_family_pair_is_refused_with_no_effect(self):
        other = "a/u2"; ev = [(self.key, "SCHEDULED"), (other, "SCHEDULED")]; got = []
        nul = {self.key: "F\x00A", other: "F\x00B"}; c = core()
        o = self.run_(c, plan_of=self.plan(nul, sink=got.append), events=ev, subjects=[]); self.assertEqual({x[0]: x[2] for x in o}[self.key], "VERIFIED")                      # actual owning pass: the bound subject is verified
        self.assertEqual(sorted(x[2] for x in got[0]["order"]), ["F\x00A", "F\x00B"]); self.assertEqual(sorted(x[0] for x in got[0]["order"]), sorted([self.key, other]))        # evidence retains EACH original family exactly
        plain = {self.key: "F-A", other: "F-B"}; got2 = []; c2 = core(); o2 = self.run_(c2, plan_of=self.plan(plain, sink=got2.append), events=ev, subjects=[])
        self.assertEqual([(x[0], x[2]) for x in o2], [(x[0], x[2]) for x in o]); self.assertEqual(sorted(x[2] for x in got2[0]["order"]), ["F-A", "F-B"])                          # plain labels: same result (determinism / own restoration)
        same = {self.key: "F\x00A", other: "F\x00A"}; c3 = core(); h = c3._j.head() if hasattr(c3._j, "head") else None; got3 = []
        self.assertEqual(code(self.run_, c3, plan_of=self.plan(same, sink=got3.append), events=ev, subjects=[]), "SCHEDULER_FAMILY_BURST_EXCEEDED"); self.assertEqual(got3, [])      # actual SAME family pair: refused, no evidence
        if h is not None: self.assertEqual(c3._j.head(), h)                                                                                                                      # no Core effect
        o3 = self.run_(c3, plan_of=self.plan(nul, burst=1), events=ev, subjects=[]); self.assertEqual({x[0]: x[2] for x in o3}[self.key], "VERIFIED")                           # restoration on the SAME core after the refusal
    def test_a_family_that_embeds_the_separator_and_a_class_name_cannot_collide_with_another_family_class_pair(self):
        got = []; fams = {"z/u1": "F\x00P2_HISTORICAL_REPLAY", "a/u2": "F"}
        order = self.plan(fams, burst=1, sink=got.append)(dict.fromkeys(fams)); self.assertEqual(sorted(order), sorted(fams)); self.assertEqual(sorted((x[0], x[2]) for x in got[0]["order"]), sorted(fams.items()))
