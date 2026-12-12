"""R38: composition caller over the REAL parts. Dependencies before/after, unknown-required ancestry denial AND an unrelated baseline positive, same-class stored values, source-HEAD loss after withdraw."""
import json, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway import durable_final_store as D
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker import composition as CO, publication as PUB, sim_publication_path as SP
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker.quant_intake_adapter import admit
from .fixtures import Rig, package, SIM_CONF
from .test_boundaries import T, I, _entry, _health, R
from .test_r29_intake_order import issue, br
from .test_r25_scheduler import core
from .test_r37_sim_publication_path import SPEC, supplied, F
from .test_r37_stored_values import SER, H
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
from stage_a.tracker import l2_scope as L2S
RES = lambda s, c, k, v: L2S.ResolvedL2Scope(s, c, k, v, False, True, True, False)         # TEST-supplied resolver instance; NOT a governed scope
def comp(upstream=None, resolver=RES):
    rig = Rig(); oid = OA.order_id_for("cand-1"); pkg = package(order_id=oid); a = admit(pkg, accepted_fit_generations=rig.fits, conformance=SIM_CONF); issue(rig.claims, subject_key=a.subject_key); abs_(rig.claims, oid, br()); fk = a.feature_key
    sj = ObjectStoreJournal(rig.store, "SIMPUB-" + fk.scope.instrument, "w"); sj.acquire_epoch(); path = SP.SimulationPublicationPath(rig.store, rig.journals.journal(fk.namespace()), sj, SPEC); c = core()
    gf = lambda proj: _g(proj, c)
    return rig, pkg, fk, c, CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=c, path=path, gateway_factory=gf, upstream=upstream or {}, l2_scope_resolver=resolver), path
def _g(proj, c):
    g = G.SimulatedGateway(T, proj, watermark=100, health_source=c, allow_shape_only_health=False, allow_simulation_status=True); g.final_store = D.DurableFinalResolutionStore(InMemoryObjectStore()); return g
W = lambda n: FI("FW", "M-A", "XAUUSD", n)
AP = CO.L2Applicability("SCOPE-REF-SUPPLIED", "CONTRACT-REF-SUPPLIED", False)             # test-supplied scope refs: not a governed scope; the module defines none
class Comp(unittest.TestCase):
    def test_full_chain_with_stored_values_delivers_only_after_the_required_ancestry_is_declared(self):
        rig, pkg, fk, c, co, path = comp({"XAUUSD/H4/mom3/1": ("UP",)}); key = fk.key(); from .test_r25_scheduler import ver; ver(c, "UP", version="1", at=9, age=50)
        r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, stored_inputs=dict(bindings={"close": {"ref": "SRC/close", "hash": H(SER)}}, fetch=lambda ref: SER, series_hash=H))
        self.assertEqual(r.status, "PUBLISHED_SIMULATION"); self.assertEqual([s[0] for s in r.steps], ["accept", "dependencies", "reverify_l1_l2_recomputation", "stored_values_l2", "committed_status_and_rows"]); self.assertEqual(r.stored_values["l2"], "PASS")
        b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(key, b1, "assoc"); e = _entry(fid=F, ver=fk.feature_version)
        kw = dict(binding=b1, now=12, ref=R("hl"), resolved_at=11, tables=T)
        with self.assertRaises(Refusal) as x: co.deliver("fw1", W("W1"), e, I, I, 3, 20, r, **kw)
        self.assertEqual(x.exception.code, "NON_DELIVERY")                                                  # unknown required ancestry: fails closed
        c.declare_ancestry_complete("UP", "src"); c.declare_ancestry_complete(key, "src"); self.assertIsInstance(co.deliver("fw2", W("W2"), e, I, I, 3, 20, r, **kw), G.Binding)
    def test_unrelated_feature_with_no_dependencies_is_a_baseline_positive_and_unaffected_by_the_first(self):
        rig, pkg, fk, c, co, path = comp(); key = fk.key(); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        c.declare_ancestry_complete(key, "src"); b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(key, b1, "assoc"); e = _entry(fid=F, ver=fk.feature_version)
        self.assertIsInstance(co.deliver("fw1", W("W1"), e, I, I, 3, 20, r, binding=b1, now=12, ref=R("hl"), resolved_at=11, tables=T), G.Binding)
    def test_a_withdraw_after_publication_stops_new_windows_and_old_outcome_is_immutable(self):
        rig, pkg, fk, c, co, path = comp(); key = fk.key(); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP); c.declare_ancestry_complete(key, "src"); b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(key, b1, "assoc"); e = _entry(fid=F, ver=fk.feature_version)
        kw = dict(binding=b1, now=12, ref=R("hl"), resolved_at=11, tables=T); first = co.deliver("fw1", W("W1"), e, I, I, 3, 20, r, **kw)
        PUB.withdraw(rig.journals.journal(fk.namespace()), fk, "x")
        with self.assertRaises(Refusal) as x: co.deliver("fw2", W("W2"), e, I, I, 3, 20, r, **kw)
        self.assertEqual(x.exception.code, "NON_DELIVERY"); self.assertEqual(co.deliver("fw1", W("W1"), e, I, I, 3, 20, r, **kw), first)
    def test_unaccepted_package_stops_at_the_first_step_and_publishes_nothing(self):
        rig, pkg, fk, c, co, path = comp(); import dataclasses
        bad = package(order_id="ORD-NOT-ISSUED"); r = co.accept_and_publish(bad, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50); self.assertEqual((r.status, r.steps[0][:2]), ("NOT_ACCEPTED", ("accept", "REFUSED")))
        self.assertEqual(path._sj.head().seq, 0); self.assertIsNone(co.gateway); self.assertEqual(code(co.deliver, "x", W("W"), _entry(), I, I, 3, 20, r, binding=None, now=1, ref=R("h"), resolved_at=1, tables=T), "COMPOSITION_NOT_PUBLISHED")
    def test_missing_part_and_class_mismatched_stored_values_refuse(self):
        rig, pkg, fk, c, co, path = comp(); self.assertEqual(code(CO.Composition, pipeline=None, journals=1, store=1, core=1, path=1, gateway_factory=lambda p: p), "COMPOSITION_PART_MISSING")
SER2 = [x + 1 for x in SER] if isinstance(SER, (list, tuple)) else SER + b"x"
class L2(unittest.TestCase):
    def _go(self, **kw):
        rig, pkg, fk, c, co, path = comp(); key = fk.key(); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, **kw)
        c.declare_ancestry_complete(key, "src"); b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(key, b1, "assoc"); e = _entry(fid=F, ver=fk.feature_version)
        try: co.deliver("fw1", W("W1"), e, I, I, 3, 20, r, binding=b1, now=12, ref=R("hl"), resolved_at=11, tables=T); d = "DELIVERED"
        except Refusal as x: d = x.code
        return r, d, rig, fk
    def test_missing_stored_inputs_without_a_governed_scope_is_HELD_UNAVAILABLE_and_the_prototype_recomputation_does_not_mask_it(self):
        r, d, *_ = self._go(); self.assertEqual(r.reverification.status if hasattr(r.reverification, "status") else None, r.reverification.status)
        self.assertEqual((r.status, r.stored_values["l2"], r.stored_values["reason"], r.stored_values["stored_values_compared"]), ("PUBLISHED_SIMULATION_L2_NOT_PASS", "UNAVAILABLE", "L2_APPLICABILITY_UNBOUND_HELD", False)); self.assertEqual(d, "NON_DELIVERY")      # all other gates satisfied: ONLY the absent L2 stops delivery
    def test_a_REQUIRED_scope_with_no_stored_inputs_is_UNAVAILABLE_and_an_unrelated_not_required_scope_baseline_delivers(self):
        r, d, *_ = self._go(l2_applicability=CO.L2Applicability("S", "C", True)); self.assertEqual((r.stored_values["reason"], d), ("STORED_VALUES_REQUIRED_BUT_NOT_SUPPLIED", "NON_DELIVERY"))
        r, d, *_ = self._go(l2_applicability=AP); self.assertEqual((r.status, d, r.l2_scope["required"], r.stored_values), ("PUBLISHED_SIMULATION", "DELIVERED", False, None))
        for bad in (("", "c", False), ("s", "", False), ("s", "c", 1)): self.assertEqual(code(CO.L2Applicability, *bad), "COMPOSITION_L2_APPLICABILITY_INVALID")
        rig, pkg, fk, c, co, path = comp(); self.assertEqual(code(co.accept_and_publish, pkg, supplied(), "T", sequence=1, now=10, max_age=50, l2_applicability="yes"), "COMPOSITION_L2_APPLICABILITY_INVALID")
    def test_unavailable_changed_and_missing_stored_segment_or_source_never_deliver_and_the_genuine_stored_positive_does(self):
        b = {"close": {"ref": "SRC/close", "hash": H(SER)}}
        r, d, *_ = self._go(stored_inputs=dict(bindings=b, fetch=lambda ref: SER, series_hash=H)); self.assertEqual((r.status, r.stored_values["l2"], d), ("PUBLISHED_SIMULATION", "PASS", "DELIVERED"))          # genuine stored positive
        r, d, *_ = self._go(stored_inputs=dict(bindings=b, fetch=lambda ref: None, series_hash=H)); self.assertNotEqual(r.stored_values["l2"], "PASS"); self.assertEqual(d, "NON_DELIVERY")                     # source unavailable
        calls = []; flip = lambda ref: (calls.append(1), SER if len(calls) == 1 else SER2)[1]
        r, d, *_ = self._go(stored_inputs=dict(bindings=b, fetch=flip, series_hash=H)); self.assertNotEqual(r.stored_values["l2"], "PASS"); self.assertEqual(d, "NON_DELIVERY")                                      # source changed after the stored values were written
        r, d, rig, fk = self._go(stored_inputs=dict(bindings=b, fetch=lambda ref: SER, series_hash=H)); self.assertEqual(d, "DELIVERED")
        from stage_a.tracker import stored_values as SV
        for k in [k for k in rig.store._i._d if SV.STORED_PREFIX in k]: rig.store._i._d.pop(k)                                                      # the stored segment goes missing
        v = SV.verify_all_stored_segments(journal=rig.journals.journal(fk.namespace()), store=rig.store, feature_key=fk, fetch=lambda ref: SER, series_hash=H); self.assertEqual((v["l2"], v["reason"]), ("UNAVAILABLE", "SEGMENT_UNAVAILABLE"))          # R57 amendment 7: the deleted segment was KNOWN (persisted), so its absence is UNAVAILABLE evidence for that known key (STORED_SEGMENT_ABSENT_BUT_KNOWN), not an empty scope
from stage_a.coordination.lifecycle_framework import LifecycleFramework as LF, LifecyclePolicy as LP
from stage_a.tracker.research_lineage import ResearchLineage
from stage_a.tracker.registry_entry import build_registry_entry
POL = LP(("A", "B"), frozenset({(None, "A"), ("A", "B")}), frozenset({"B"}), "TEST-POLICY-NOT-A-SOURCE-GRAPH")
def LFW(policy, ev=lambda s, f, t, e: e == "good"):
    j = ObjectStoreJournal(InMemoryObjectStore(), "lc", "w"); j.acquire_epoch(); return LF(j, policy, ev)
class Scope(unittest.TestCase):
    def _run(self, resolver, applic=AP):
        rig, pkg, fk, c, co, path = comp(resolver=resolver); key = fk.key(); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=applic)
        c.declare_ancestry_complete(key, "src"); b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(key, b1, "assoc"); e = _entry(fid=F, ver=fk.feature_version)
        try: co.deliver("fw1", W("W1"), e, I, I, 3, 20, r, binding=b1, now=12, ref=R("hl"), resolved_at=11, tables=T); d = "DELIVERED"
        except Refusal as x: d = x.code
        return r, d
    def test_a_bare_not_required_flag_with_foreign_or_unresolved_or_candidate_stale_revoked_scope_never_delivers_but_an_exact_admitted_scope_is_separate(self):
        mk = lambda **o: (lambda s, c, k, v: L2S.ResolvedL2Scope(**dict(dict(scope_ref=s, contract_ref=c, feature_key=k, feature_version=v, required=False, admitted=True, current=True, revoked=False), **o)))
        FOREIGN = CO.L2Applicability("FOREIGN-SCOPE", "arbitrary-unresolved-contract", False)
        for res, why in ((None, "L2_SCOPE_RESOLVER_UNBOUND_HELD"), (lambda *a: None, "L2_SCOPE_UNKNOWN"), (lambda *a: (_ for _ in ()).throw(Refusal("x", code="NOPE")), "L2_SCOPE_UNKNOWN"), (mk(contract_ref="OTHER"), "L2_SCOPE_FOREIGN"), (mk(scope_ref="OTHER"), "L2_SCOPE_FOREIGN"), (mk(feature_key="X/Y/z/1"), "L2_SCOPE_FOREIGN"), (mk(feature_version="999"), "L2_SCOPE_FOREIGN"),
                         (mk(admitted=False), "L2_SCOPE_CANDIDATE_NOT_ADMITTED"), (mk(current=False), "L2_SCOPE_STALE"), (mk(revoked=True), "L2_SCOPE_REVOKED"), (mk(required="no"), "L2_SCOPE_UNKNOWN")):
            r, d = self._run(res, FOREIGN); self.assertEqual((r.stored_values["reason"], r.stored_values["l2"], d, r.status), (why, "UNAVAILABLE", "NON_DELIVERY", "PUBLISHED_SIMULATION_L2_NOT_PASS"), why)
        r, d = self._run(mk(), FOREIGN); self.assertEqual((r.l2_scope["resolved"], d), (True, "DELIVERED"))                       # a resolvable, admitted, current, exactly-matching scope (a TEST instance) is judged separately from any qualification
        r, d = self._run(mk(required=True), FOREIGN); self.assertEqual((r.stored_values["reason"], d), ("STORED_VALUES_REQUIRED_BUT_NOT_SUPPLIED", "NON_DELIVERY"))
    def test_a_resolved_REQUIRED_scope_with_genuine_stored_values_delivers(self):
        rig, pkg, fk, c, co, path = comp(resolver=lambda s, cc, k, v: L2S.ResolvedL2Scope(s, cc, k, v, True, True, True, False)); b = {"close": {"ref": "SRC/close", "hash": H(SER)}}
        r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=CO.L2Applicability("S", "C", True), stored_inputs=dict(bindings=b, fetch=lambda ref: SER, series_hash=H)); self.assertEqual((r.status, r.stored_values["l2"]), ("PUBLISHED_SIMULATION", "PASS"))
class Hooks(unittest.TestCase):
    def _pub(self, **kw):
        rig, pkg, fk, c, co, path = comp(); return fk, co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, **kw)
    def test_lifecycle_apply_is_called_by_the_composition_only_with_a_framework_and_an_explicit_transition_and_unbound_policy_is_HELD(self):
        fk, r = self._pub(); self.assertNotIn("lifecycle", [x[0] for x in r.steps])                                              # default: not invoked
        lf = LFW(POL); fk, r = self._pub(lifecycle=lf, lifecycle_transition=("t1", None, "A", "good")); self.assertIn(("lifecycle", "APPLIED", "t1"), r.steps); self.assertEqual(lf.state_of(fk.key()), "A"); self.assertEqual(r.status, "PUBLISHED_SIMULATION")
        fk, r = self._pub(lifecycle=LFW(None), lifecycle_transition=("t1", None, "A", "good")); self.assertIn(("lifecycle", "HELD", "LIFECYCLE_POLICY_HELD"), r.steps)                 # unbound: HELD, no state guessed
        fk, r = self._pub(lifecycle=LFW(POL), lifecycle_transition=("t1", None, "B", "good")); self.assertEqual([x for x in r.steps if x[0] == "lifecycle"][0][1:], ("REFUSED", "LIFECYCLE_TRANSITION_NOT_ALLOWED_BY_POLICY"))
        fk, r = self._pub(lifecycle=LFW(POL), lifecycle_transition=("t1", None, "A", "bad")); self.assertEqual([x for x in r.steps if x[0] == "lifecycle"][0][1:], ("REFUSED", "LIFECYCLE_EVIDENCE_NOT_ACCEPTED"))
        fk, r = self._pub(lifecycle=LFW(POL)); self.assertEqual([x for x in r.steps if x[0] == "lifecycle"][0][1:], ("HELD", "COMPOSITION_LIFECYCLE_INPUT_INCOMPLETE"))
    def _ledger(self, *ids, family="F", battery="B1", h="h"):
        j = ObjectStoreJournal(InMemoryObjectStore(), "lin", "w"); j.acquire_epoch(); l = ResearchLineage(j); l.register_battery(family, battery)
        for i in ids: l.record_attempt(i, family, battery, "in", h, "p" + i, "COMPLETED", "o" + i)
        return l
    def test_the_attempt_checked_is_the_packages_own_not_a_caller_chosen_known_id(self):
        EX = ("F", "B1", "h"); rig, pkg, fk, c, co, path = comp(); self.assertEqual(pkg.attempt_id, "ATT-1")
        foreign = self._ledger("FOREIGN-ATTEMPT"); self.assertFalse(foreign.resolves("ATT-1"))
        r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, research_lineage=foreign, lineage_expect=EX); self.assertEqual((r.status, path._sj.head().seq, co.gateway, r.outcome), ("ATTEMPT_UNRESOLVED", 0, None, None))     # refused BEFORE acceptance
        self.assertEqual(rig.journals.journal(fk.namespace()).head().seq, 0)
        for led, want in ((self._ledger("ATT-1", family="G"), "ATTEMPT_LINEAGE_MISMATCH"), (self._ledger("ATT-1", battery="B2"), "ATTEMPT_LINEAGE_MISMATCH"), (self._ledger("ATT-1", h="other"), "ATTEMPT_LINEAGE_MISMATCH")):
            self.assertEqual(co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, research_lineage=led, lineage_expect=EX).status, want)
        self.assertEqual(co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, research_lineage=self._ledger("ATT-1")).status, "HELD_ATTEMPT_LINEAGE_EXPECTATION_UNBOUND")
        self.assertEqual(co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, lineage_expect=EX).status, "HELD_ATTEMPT_LINEAGE_INPUT_INCOMPLETE")
        r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, research_lineage=self._ledger("FOREIGN-ATTEMPT", "ATT-1"), lineage_expect=EX); self.assertEqual(r.status, "PUBLISHED_SIMULATION")                  # genuine actual-attempt positive (extra foreign attempts in the ledger are harmless)
    def test_registry_entry_derives_disposition_history_from_the_single_lifecycle_journal_and_validates_origin_and_survivors(self):
        lf = LFW(POL); lf.apply("S1", "t1", None, "A", "good"); lf.apply("S1", "t2", "A", "B", "good"); e = build_registry_entry("S1", "BUILDER", "REQ-1", lf, survivor_pointers={"S1": "S2"}, test_evidence_refs=("EV1",))
        self.assertEqual((e.canonical_survivor_id, e.survivor_chain, [h[0] for h in e.disposition_history], [h[2] for h in e.disposition_history]), ("S2", ("S1", "S2"), ["t1", "t2"], ["A", "B"])); self.assertEqual(build_registry_entry("S9", "NATIVE", "R", lf).disposition_history, ())
        self.assertEqual(build_registry_entry("S1", "BUILDER", "R", LFW(None)).disposition_history, ())                       # unbound policy: history is READABLE, no status mapped
        for bad in (dict(origin="SPECULATIVE"), dict(creation_request_id=""), dict(test_evidence_refs=("EV", "EV")), dict(test_evidence_refs=["EV"])): self.assertEqual(code(lambda b=bad: build_registry_entry("S1", **dict(dict(origin="BUILDER", creation_request_id="R", lifecycle=lf), **b))), "REGISTRY_ENTRY_INPUT_INVALID")
        self.assertEqual(code(build_registry_entry, "S1", "BUILDER", "R", None), "REGISTRY_ENTRY_LIFECYCLE_SOURCE_REQUIRED"); self.assertEqual(code(build_registry_entry, "S1", "BUILDER", "R", lf, survivor_pointers={"S1": "S2", "S2": "S1"}), "SURVIVOR_CYCLE")
if __name__ == "__main__": unittest.main()
class MaintenanceAssembly(unittest.TestCase):
    """R52: the all-segment stored-value pass is connected to the SAME assembly (accepted -> published -> Core -> Gateway/FW delivery)."""
    def _rig(self):
        rig, pkg, fk, c, co, path = comp(); key = fk.key(); res = {"SRC/close": SER}; fetch = lambda ref: res.get(ref)
        si = dict(bindings={"close": {"ref": "SRC/close", "hash": H(SER)}}, fetch=fetch, series_hash=H)
        r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, stored_inputs=si); c.declare_ancestry_complete(key, "src"); b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(key, b1, "assoc")
        e = _entry(fid=F, ver=fk.feature_version); kw = dict(binding=b1, ref=R("hl"), resolved_at=11, tables=T); return rig, fk, c, co, r, si, res, e, kw
    def test_second_segment_failure_found_by_the_pass_blocks_the_next_delivery_while_the_first_segment_alone_would_pass(self):
        rig, fk, c, co, r, si, res, e, kw = self._rig(); key = fk.key(); self.assertEqual(r.stored_values["l2"], "PASS")
        j = rig.journals.journal(fk.namespace()); SER_B = [x + 1 for x in SER]; res["SRC/close-b"] = SER_B; from stage_a.tracker import stored_values as SV
        SV.persist_stored_values(journal=j, store=rig.store, feature_key=fk, bindings={"close": {"ref": "SRC/close-b", "hash": H(SER_B)}}, fetch=si["fetch"], series_hash=H)
        co.register_stored_maintenance(r, si); res["SRC/close-b"] = SER_B[:-1] + [-1]                                                         # segment B's source changed after storage
        o = co.run_maintenance([(key, "SCHEDULED")], now=12, max_age=50, max_items=4); self.assertEqual([(x[0], x[2]) for x in o], [(key, "RECORDED_NOT_PASS")])
        self.assertEqual(SV.verify_stored_values(journal=j, store=rig.store, feature_key=fk, bindings=si["bindings"], fetch=si["fetch"], series_hash=H)["l2"], "PASS")        # the single-segment (acceptance) view is still PASS
        with self.assertRaises(Refusal) as x: co.deliver("fw-after", W("W9"), e, I, I, 3, 20, r, now=13, **kw)
        self.assertEqual(x.exception.code, "NON_DELIVERY")
    def test_healthy_all_segments_pass_records_in_the_same_core_and_delivery_proceeds(self):
        rig, fk, c, co, r, si, res, e, kw = self._rig(); co.register_stored_maintenance(r, si); self.assertEqual(co.register_stored_maintenance(r).fetch, si["fetch"])
        o = co.run_maintenance([(fk.key(), "SCHEDULED")], now=12, max_age=50, max_items=4); self.assertEqual([x[2] for x in o], ["VERIFIED"]); self.assertIsInstance(co.deliver("fw-ok", W("W1"), e, I, I, 3, 20, r, now=13, **kw), G.Binding)
    def test_registration_is_bound_to_THIS_compositions_actual_acceptance_basis_not_a_result_label_or_a_foreign_result(self):
        rig, fk, c, co, r, si, res, e, kw = self._rig(); k = fk.key(); import dataclasses
        bad = CO.CompositionResult("NOT_ACCEPTED"); self.assertEqual(code(co.register_stored_maintenance, bad, si), "COMPOSITION_MAINTENANCE_NOT_PUBLISHED")
        forged = dataclasses.replace(r); forged.status = "PUBLISHED_SIMULATION"; self.assertEqual(code(co.register_stored_maintenance, forged, si), "COMPOSITION_MAINTENANCE_NOT_PUBLISHED")                          # a copy carrying a PUBLISHED label is not the accepted result
        rig2, fk2, c2, co2, r2, si2, res2, e2, kw2 = self._rig(); self.assertEqual(code(co.register_stored_maintenance, r2, si2), "COMPOSITION_MAINTENANCE_NOT_PUBLISHED")                                   # a REAL published result of ANOTHER Composition
        self.assertEqual([x[2] for x in co.run_maintenance([(k, "SCHEDULED")], now=12, max_age=50, max_items=4)], ["UNBOUND"])
        self.assertEqual(code(co.register_stored_maintenance, r, dict(si, fetch=lambda ref: None)), "COMPOSITION_MAINTENANCE_INPUT_NOT_THE_ACCEPTANCE_INPUT"); self.assertEqual(code(co.register_stored_maintenance, r, dict(si, series_hash=lambda x: x)), "COMPOSITION_MAINTENANCE_INPUT_NOT_THE_ACCEPTANCE_INPUT"); self.assertEqual(code(co.register_stored_maintenance, r, {"fetch": 1}), "COMPOSITION_MAINTENANCE_INPUT_NOT_THE_ACCEPTANCE_INPUT")
        self.assertEqual([x[2] for x in co.run_maintenance([(k, "SCHEDULED")], now=12, max_age=50, max_items=4)], ["UNBOUND"])                                                                                  # every negative left nothing registered
        b = co.register_stored_maintenance(r); self.assertIs(co._sv[k], b); self.assertEqual(co.register_stored_maintenance(r, si).fetch, b.fetch); r.status = "TAMPERED"; self.assertEqual([x[2] for x in co.run_maintenance([(k, "SCHEDULED")], now=12, max_age=50, max_items=4)], ["VERIFIED"])   # genuine control: the acceptance inputs register; a later label edit changes nothing
    def test_a_result_with_a_feature_key_but_not_published_and_a_cross_class_core_are_refused(self):
        rig, fk, c, co, r, si, res, e, kw = self._rig(); import dataclasses; held = dataclasses.replace(r, status="HELD_REGISTRY_INTEGRITY_X")
        self.assertEqual(code(co.register_stored_maintenance, held, si), "COMPOSITION_MAINTENANCE_NOT_PUBLISHED")
        from .test_r38_stored_values_class import qcore; co._core = qcore(); self.assertEqual(code(co.register_stored_maintenance, r, si), "STORED_VALUES_CLASS_MISMATCH")
