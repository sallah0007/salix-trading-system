"""R56 B07 (Registry p132 seven duties): OPTIONAL SUPPLIED fitting-manifest readback through the ACTUAL admit/pipeline intake. Candidate duty labels, OPAQUE values, no fitting algorithm/carrier/codec; real fitting-manifest instances and their owner stay HELD. Legacy (no source) admission is unchanged."""
import copy, dataclasses, unittest
from stage_a.tracker.quant_intake_adapter import admit, FITTING_DUTY_KEYS
from tests.trk_stage_a.fixtures import package, momentum_manifest, SIM_CONF
from tests.trk_stage_a.test_r54_ancestry import FITS, FR, genuine_resolver, Rig
PERMIT = "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT"
def rec(**k):
    d = dict(generation=2, ref_hash="b" * 64, fitting_window=(0, 90), target_outcome_consulted=False, data_vintage="ORIGINAL_AS_OBSERVED", instrument_set=("XAUUSD",), holdout_exposure_state="NONE_RECORDED", attempt_identity="ATT-1", code_formula_hash="c" * 64); d.update(k); return d
def adm(src, *, access=None, both=False, fit_refs=FR, **kw):
    p = package(momentum_manifest(fit_refs=fit_refs))
    if access is not None: p = dataclasses.replace(p, request_record=dict(p.request_record or {}, OUTCOME_INFORMATION_ACCESS=access), **({"build_output": dict(p.build_output, OUTCOME_INFORMATION_ACCESS=access)} if both else {}))
    return admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF, fitting_source=src, **kw)
def fm(a): return [x for x in a.failed if x[0] == "FITTING_MANIFEST"]
class Fitting(unittest.TestCase):
    def test_genuine_record_passes_and_legacy_without_a_source_is_unchanged(self):
        base = adm(None); self.assertEqual(fm(base), []); self.assertEqual(base.failed, adm(lambda g, h: rec()).failed)                      # same other failures (ancestry etc.), no fitting failure
        self.assertEqual(fm(adm(lambda g, h: rec())), []); self.assertEqual(fm(adm(lambda g, h: rec(), fit_refs=[])), [])                      # no fit refs: the source is never consulted
        seen = []; adm(lambda g, h: seen.append((g, h)) or rec()); self.assertEqual(seen, [(2, "b" * 64)])                                   # read once per reference
    def test_missing_each_duty_is_HELD_foreign_malformed_and_raising_refuse(self):
        for k in FITTING_DUTY_KEYS:
            r = rec(); r.pop(k); self.assertEqual(fm(adm(lambda g, h, r=r: r)), [("FITTING_MANIFEST", "FITTING_MANIFEST_HELD:MISSING:" + k)], k)
            self.assertEqual(fm(adm(lambda g, h, k=k: rec(**{k: None}))), [("FITTING_MANIFEST", "FITTING_MANIFEST_HELD:MISSING:" + k)], k)
        self.assertEqual(fm(adm(lambda g, h: None)), [("FITTING_MANIFEST", "FITTING_MANIFEST_HELD:NO_RECORD:2")]); self.assertEqual(fm(adm(lambda g, h: "x")), [("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED")])
        self.assertEqual(fm(adm(lambda g, h: rec(generation=1))), [("FITTING_MANIFEST", "FITTING_MANIFEST_FOREIGN_TO_FIT_REF:2")]); self.assertEqual(fm(adm(lambda g, h: rec(ref_hash="a" * 64))), [("FITTING_MANIFEST", "FITTING_MANIFEST_FOREIGN_TO_FIT_REF:2")])
        def boom(g, h): raise RuntimeError()
        self.assertEqual(fm(adm(boom)), [("FITTING_MANIFEST", "FITTING_MANIFEST_SOURCE_RAISED")])
        for bad in (dict(target_outcome_consulted=0), dict(target_outcome_consulted="no")): self.assertEqual(fm(adm(lambda g, h, bad=bad: rec(**bad))), [("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED:target_outcome_consulted")])
        self.assertEqual(fm(adm(lambda g, h: rec(instrument_set="XAUUSD"))), [("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED:instrument_set")]); self.assertEqual(fm(adm(lambda g, h: rec(instrument_set=("EURUSD",)))), [("FITTING_MANIFEST", "FITTING_MANIFEST_INSTRUMENT_NOT_IN_FITTING_SET")])
        self.assertEqual(fm(adm(lambda g, h: rec(attempt_identity=5))), [("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED:identity")])
    def test_outcome_consulted_must_not_contradict_the_orders_outcome_access_declaration(self):
        outcome = lambda g, h: rec(target_outcome_consulted=True)
        self.assertEqual(fm(adm(outcome, access="FORBIDDEN")), [("FITTING_MANIFEST", "FITTING_MANIFEST_CONTRADICTS_OUTCOME_ACCESS_DECLARATION")])
        self.assertEqual(fm(adm(outcome)), [("FITTING_MANIFEST", "FITTING_MANIFEST_CONTRADICTS_OUTCOME_ACCESS_DECLARATION")])                      # no declaration at all is not permission
        self.assertEqual(fm(adm(outcome, access=PERMIT)), [])                                                                                        # declared permitted: consistent
        self.assertEqual(fm(adm(lambda g, h: rec(), access="FORBIDDEN")), [])                                                                        # FORBIDDEN + not consulted: consistent (restoration)
    def test_the_source_result_is_snapshotted_so_a_later_mutation_cannot_change_the_verdict(self):
        r = rec(); a = adm(lambda g, h: r); r["target_outcome_consulted"] = True; self.assertEqual(fm(a), [])         # SCOPE: only proves the RETURNED verdict object is unchanged by a post-return mutation of the source dict; it does not test an in-flight race
    def test_the_actual_pipeline_route_with_a_real_issued_order_correlates_the_order_constraint(self):
        from stage_a.composer import order_authority as OA
        from stage_a.composer.build_gate import accept_build_start as abs_
        from tests.trk_stage_a.test_r29_intake_order import issue, br
        def run(src, *, ordered=True):
            rig = Rig(fits=FITS, ancestry_resolver=lambda *a: genuine_resolver(*a)); rig.pipe._fitting_source = src; oid = OA.order_id_for("cand-1"); p = package(momentum_manifest(fit_refs=FR), order_id=oid)
            if ordered: sk = admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF).subject_key; issue(rig.claims, subject_key=sk); abs_(rig.claims, oid, br())
            else: rig.issue(p)
            return rig.pipe.run(p), rig, p
        o, rig, p = run(lambda g, h: rec()); self.assertEqual(rig.claims.verified_order(p.order_id).constraints["OUTCOME_INFORMATION_ACCESS"], "FORBIDDEN"); self.assertTrue(o.accepted_ok, o.failures)             # the order's OWN constraint == the package declaration
        self.assertTrue(run(None)[0].accepted_ok)                                                                                                                                                         # legacy BASE: no source, unchanged
        bad = run(lambda g, h: rec(code_formula_hash=None))[0]; self.assertFalse(bad.accepted_ok); self.assertIn(("FITTING_MANIFEST", "FITTING_MANIFEST_HELD:MISSING:code_formula_hash"), bad.failures)
        con = run(lambda g, h: rec(target_outcome_consulted=True))[0]; self.assertFalse(con.accepted_ok); self.assertIn(("FITTING_MANIFEST", "FITTING_MANIFEST_CONTRADICTS_OUTCOME_ACCESS_DECLARATION"), con.failures)   # order says FORBIDDEN, the fit consulted the outcome
        un = run(lambda g, h: rec(), ordered=False)[0]; self.assertFalse(un.accepted_ok); self.assertIn(("FITTING_MANIFEST", "FITTING_PACKAGE_ACCESS_DECLARATION_DIFFERS_FROM_ORDER"), un.failures)       # an order that stores no such constraint cannot confirm the package's supplied declaration
        self.assertTrue(run(lambda g, h: rec())[0].accepted_ok)                                                                                                                                          # restoration
    def test_PERMITTED_declaration_stays_hard_refused_by_the_existing_conformance_check_even_with_a_consistent_seven_field_record(self):
        a = adm(lambda g, h: rec(target_outcome_consulted=True), access=PERMIT); self.assertEqual(fm(a), []); self.assertIn(("BUILD_CONFORMANCE", "OUTCOME_ACCESS_DECLARATION_CONFLICT"), a.failed)      # the hold is NOT released by the seam: with this fixture the build output declares FORBIDDEN so the EXISTING check refuses with CONFLICT (the BOTH-PERMITTED case is driven in the next test)
    def test_BOTH_declarations_PERMITTED_hits_the_actual_hard_hold_PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE(self):
        a = adm(lambda g, h: rec(target_outcome_consulted=True), access=PERMIT, both=True)
        self.assertEqual(fm(a), [])                                                                                                                  # seam consistent...
        self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE"), a.failed)                                                  # ...and the EXISTING conformance check still hard-holds (not CONFLICT)
        self.assertNotIn(("BUILD_CONFORMANCE", "OUTCOME_ACCESS_DECLARATION_CONFLICT"), a.failed)
        b = adm(lambda g, h: rec(), access=PERMIT, both=True); self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE"), b.failed)   # a not-consulted record does not release it either
        self.assertNotIn(("BUILD_CONFORMANCE", "PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE"), adm(lambda g, h: rec()).failed)                          # restoration: FORBIDDEN both has no such hold
    def test_BOTH_PERMITTED_with_a_supplied_ordered_contract_readback_for_THIS_order_and_build_is_released_only_by_that_relation(self):
        def pc(**o): return lambda order_id, gens: dict(dict(order_id=order_id, declaration=PERMIT, fit_generations=gens, contract_ref="OPAQUE-CONTRACT-REF"), **o)
        bc = lambda a: [x for x in a.failed if x[0] == "BUILD_CONFORMANCE"]
        ok = adm(lambda g, h: rec(target_outcome_consulted=True), access=PERMIT, both=True, permitted_contract_source=pc(), order_access_of=lambda o: PERMIT); self.assertEqual(bc(ok), []); self.assertEqual(fm(ok), [])                    # genuine ordered contract: released
        seen = []; adm(lambda g, h: rec(), access=PERMIT, both=True, permitted_contract_source=lambda o, g: seen.append((o, g)) or pc()(o, g), order_access_of=lambda o: PERMIT); self.assertEqual(seen, [("ORD-1", (2,))])       # bound to THIS order and the build's fit generations
        raising = lambda o, g: (_ for _ in ()).throw(RuntimeError())
        for src, code in ((lambda o, g: None, "PERMITTED_FITTING_CONTRACT_HELD:NO_RECORD"), (raising, "PERMITTED_FITTING_CONTRACT_SOURCE_RAISED"), (lambda o, g: "x", "PERMITTED_FITTING_CONTRACT_MALFORMED"), (pc(contract_ref=""), "PERMITTED_FITTING_CONTRACT_MALFORMED"), (pc(contract_ref=3), "PERMITTED_FITTING_CONTRACT_MALFORMED"),
                          (pc(order_id="ORD-OTHER"), "PERMITTED_FITTING_CONTRACT_FOREIGN_TO_THIS_ORDER_OR_BUILD"), (pc(declaration="FORBIDDEN"), "PERMITTED_FITTING_CONTRACT_FOREIGN_TO_THIS_ORDER_OR_BUILD"), (pc(fit_generations=(9,)), "PERMITTED_FITTING_CONTRACT_FOREIGN_TO_THIS_ORDER_OR_BUILD")):
            a = adm(lambda g, h: rec(), access=PERMIT, both=True, permitted_contract_source=src, order_access_of=lambda o: PERMIT); self.assertIn(("BUILD_CONFORMANCE", code), a.failed, code)
        self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE"), adm(lambda g, h: rec(), access=PERMIT, both=True).failed)                                 # no relation supplied: the hard hold is unchanged
        self.assertEqual(bc(adm(lambda g, h: rec(), permitted_contract_source=pc(), order_access_of=lambda o: PERMIT)), [])                                                                                                    # FORBIDDEN both: the relation is never consulted/required (legacy unaffected)
        self.assertEqual(bc(adm(lambda g, h: rec(target_outcome_consulted=True), access=PERMIT, both=True, permitted_contract_source=pc(), order_access_of=lambda o: PERMIT)), [])                                                # restoration
    def test_ACTUAL_PIPELINE_PERMITTED_contract_source_never_overrides_the_stored_order_even_without_a_fitting_source(self):
        """Root #295: with fitting_source=None a supplied contract echo must not override the ORDER's stored OIA constraint (read through ClaimService.verified_order BEFORE the contract is consulted). SUPPLIED TEST contract; SIM, unqualified, no norm/carrier/principal invented."""
        from stage_a.composer import order_authority as OA
        from stage_a.composer.build_gate import accept_build_start as abs_
        from tests.trk_stage_a.test_r29_intake_order import issue, br, rec as orec
        PC = lambda o, g: dict(order_id=o, fit_generations=g, declaration=PERMIT, contract_ref="SUPPLIED-TEST-CONTRACT")
        def run(stored, declared, *, src=PC, ordered=True):
            rig = Rig(fits=FITS, ancestry_resolver=lambda *a: genuine_resolver(*a)); oid = OA.order_id_for("cand-1"); p0 = package(momentum_manifest(fit_refs=FR), order_id=oid)
            if src is not None: rig.pipe._permitted_source = src
            if ordered: sk = admit(p0, accepted_fit_generations=FITS, conformance=SIM_CONF).subject_key; issue(rig.claims, orec(**({} if stored is None else {"OUTCOME_INFORMATION_ACCESS": stored, "RESEARCH_FAMILY_REFERENCE": "fam-1"})), subject_key=sk); abs_(rig.claims, oid, br(OUTCOME_INFORMATION_ACCESS=stored, RESEARCH_FAMILY_REFERENCE="fam-1"))
            else: rig.issue(p0)
            p = dataclasses.replace(p0, request_record=dict(p0.request_record or {}, OUTCOME_INFORMATION_ACCESS=declared), build_output=dict(p0.build_output, OUTCOME_INFORMATION_ACCESS=declared))
            o = rig.pipe.run(p); return o, rig, oid, None
        o, rig, oid, _ = run("FORBIDDEN", "FORBIDDEN", src=None); self.assertTrue(o.accepted_ok, o.failures)                                                                            # legacy FORBIDDEN restoration
        o, rig, oid, _ = run("PERMITTED_UNDER_DECLARED_FITTING_CONTRACT", PERMIT); self.assertEqual(rig.claims.verified_order(oid).constraints["OUTCOME_INFORMATION_ACCESS"], PERMIT); self.assertTrue(o.accepted_ok, o.failures)   # genuine matching PERMITTED stored order: positive
        lin = rig.claims.lineage(oid)
        o, rig, oid, _ = run("FORBIDDEN", PERMIT); self.assertEqual(rig.claims.verified_order(oid).constraints["OUTCOME_INFORMATION_ACCESS"], "FORBIDDEN")
        self.assertFalse(o.accepted_ok); self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_PACKAGE_ACCESS_DECLARATION_DIFFERS_FROM_ORDER"), o.failures); self.assertIsNone(o.accepted); self.assertIsNone(o.materialization)   # contradictory FORBIDDEN order refuses BEFORE materialization/acceptance
        self.assertEqual(rig.claims.lineage(oid), lin)                                                                                                                     # no claim/lineage effect from the refused run
        seen = []; o, *_ = run("FORBIDDEN", PERMIT, src=lambda oo, g: seen.append(oo) or PC(oo, g)); self.assertEqual(seen, []); self.assertFalse(o.accepted_ok)                      # the contract source is NOT consulted once the order contradicts
        o, *_ = run("FORBIDDEN", PERMIT, ordered=False); self.assertFalse(o.accepted_ok); self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_PACKAGE_ACCESS_DECLARATION_DIFFERS_FROM_ORDER"), o.failures)
        o, *_ = run("FORBIDDEN", PERMIT, src=None); self.assertFalse(o.accepted_ok); self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE"), o.failures)  # no contract port: the hard hold is unchanged
        # unreadable / foreign order: the readback raises (no such order) -> HELD, never defaulted
        rig = Rig(fits=FITS, ancestry_resolver=lambda *a: genuine_resolver(*a)); rig.pipe._permitted_source = PC; p0 = package(momentum_manifest(fit_refs=FR), order_id="ORD-NEVER-ISSUED")
        p = dataclasses.replace(p0, request_record=dict(p0.request_record or {}, OUTCOME_INFORMATION_ACCESS=PERMIT), build_output=dict(p0.build_output, OUTCOME_INFORMATION_ACCESS=PERMIT)); o = rig.pipe.run(p); self.assertFalse(o.accepted_ok)
        self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_ORDER_ACCESS_READBACK_HELD"), o.failures)
        # admit-level: BOTH declarations must equal the stored order value (a half-declared PERMITTED package is refused by the order relation itself, not only by the declaration-conflict check)
        pcs = lambda o, g: dict(order_id=o, fit_generations=g, declaration=PERMIT, contract_ref="X"); DIFF = ("BUILD_CONFORMANCE", "PERMITTED_PACKAGE_ACCESS_DECLARATION_DIFFERS_FROM_ORDER")
        self.assertIn(DIFF, adm(lambda g, h: rec(), access=PERMIT, both=False, permitted_contract_source=pcs, order_access_of=lambda o: PERMIT).failed)                                        # request_record PERMITTED, build_output FORBIDDEN
        p1 = package(momentum_manifest(fit_refs=FR)); p1 = dataclasses.replace(p1, build_output=dict(p1.build_output, OUTCOME_INFORMATION_ACCESS=PERMIT))
        self.assertIn(DIFF, admit(p1, accepted_fit_generations=FITS, conformance=SIM_CONF, permitted_contract_source=pcs, order_access_of=lambda o: PERMIT).failed)                           # build_output PERMITTED, request_record FORBIDDEN
        self.assertNotIn(DIFF, adm(lambda g, h: rec(), access=PERMIT, both=True, permitted_contract_source=pcs, order_access_of=lambda o: PERMIT).failed)                                       # restoration
        # admit-level: contract source without any order readback port is HELD (no silent skip)
        a = adm(lambda g, h: rec(), access=PERMIT, both=True, permitted_contract_source=lambda o, g: dict(order_id=o, fit_generations=g, declaration=PERMIT, contract_ref="X")); self.assertIn(("BUILD_CONFORMANCE", "PERMITTED_ORDER_ACCESS_READBACK_NOT_SUPPLIED_HELD"), a.failed)
    def test_a_dict_subclass_record_is_refused_because_it_could_answer_differently_per_call(self):
        class H(dict): pass
        self.assertEqual(fm(adm(lambda g, h: H(rec()))), [("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED")])
    def test_order_readback_port_held_differs_and_authoritative_value_on_admit(self):
        outcome = lambda g, h: rec(target_outcome_consulted=True)
        self.assertEqual(fm(adm(lambda g, h: rec(), access="FORBIDDEN", order_access_of=lambda oid: "FORBIDDEN")), [])
        self.assertEqual(fm(adm(lambda g, h: rec(), access="FORBIDDEN", order_access_of=lambda oid: PERMIT)), [("FITTING_MANIFEST", "FITTING_PACKAGE_ACCESS_DECLARATION_DIFFERS_FROM_ORDER")])
        def boom(oid): raise RuntimeError()
        self.assertEqual(fm(adm(lambda g, h: rec(), access="FORBIDDEN", order_access_of=boom)), [("FITTING_MANIFEST", "FITTING_ORDER_READBACK_HELD")])
        self.assertEqual(fm(adm(outcome, access=PERMIT, order_access_of=lambda oid: PERMIT)), [])
if __name__ == "__main__": unittest.main()
