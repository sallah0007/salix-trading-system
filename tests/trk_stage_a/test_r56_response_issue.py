"""R56: B21 integration (formula identity comes only from a SUPPLIED relationship port; the delivered-entry hash is a separate correlation, never the formula identity): consumer request -> real Gateway resolution -> ISSUED ResponsePackage -> real FW desk / ML consumer readback before effects. SUPPLIED hasher/content/successor ports; 
Restart level honest: in-memory, one process; a fresh issuer holds nothing (not durable cold recovery). Registry p320/p321 not mapped."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.gateway import consumer_request as CR, response_issue as RI, contracts as G
from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
from stage_a.fw import outcome_desk as OD
from . import test_boundaries as TB
from .test_r56_consumer_request import LA, MB, H, content, req
from .test_r36_outcome_desk import pkg, ctx
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
CTX = dict(build="b", run="r", attempt="a", policy="p")
def registry(require=False):
    return CR.ManifestRegistry(label_access_classes=LA, missingness_behaviors=MB, feature_key_of=lambda e: (e.feature_id.hex(), int(e.feature_version[1:])), instrument_of=lambda b: {TB.I: "XAUUSD", TB.J: "EURUSD"}.get(b, "?"), timeframe_of=lambda b: {TB.I: "H4"}.get(b, "?"), require=require)
def manifest(**k): return req(features=((TB.I.hex(), 1, "REQUIRED"),), timeframes=("H4",), **k)
def issuer(g, reg, **k):
    kw = dict(gateway=g, registry=reg, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=lambda e: OWNING_FORMULAS.get((e.feature_id.hex(), e.feature_version)), resolver_policy="rp", label_access_classes=LA, missingness_behaviors=MB); kw.update(k); return RI.ResponseIssuer(**kw)
K = (TB.I.hex(), 1)
OWNING_FORMULAS = {(TB.I.hex(), "f1"): "FORMULA-ID-OF-OWNING-ARTIFACT-F1"}      # SUPPLIED test relationship keyed to feature/version (not a governed identity)
class Issue(unittest.TestCase):
    def _fw(self):
        g = TB._gw(); g.final_store = FinalResolutionStore(); reg = registry(); g.request_manifests = reg; reg.register("rq1", manifest()); w = FI("FW", "M1", "XAUUSD", "W1")
        b = g.resolve_window("rq1", w, TB._entry(), TB.I, TB.I, 3, 10, TB._health()); self.assertIsInstance(b, G.Binding); return g, reg, w, b
    def test_gateway_issue_is_from_stored_outcomes_once_and_retry_is_identical(self):
        g, reg, w, b = self._fw(); iss = issuer(g, reg); p = iss.issue("rq1", {K: "rq1"}, query_asof=15)
        self.assertEqual((p.features[0][:2], p.features[0][2], p.instrument, p.timeframes), (K, "FORMULA-ID-OF-OWNING-ARTIFACT-F1", "XAUUSD", ("H4",))); self.assertNotEqual(p.features[0][2], b.delivered_feature_hash.hex()); self.assertIs(iss.issue("rq1", {K: "rq1"}, query_asof=15), p)
        self.assertEqual(code(iss.issue, "rq1", {K: "rq1"}, query_asof=16), "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY"); self.assertEqual(code(iss.issue, "rq1", {K: "other"}, query_asof=15), "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY")
        self.assertEqual(code(iss.issue, "rq1", {("zz", 1): "rq1"}, query_asof=15), "RESPONSE_ISSUE_SUB_REQUEST_MAP_NOT_THE_MANIFEST_FEATURES"); self.assertEqual(code(iss.issue, "nope", {K: "x"}, query_asof=15), "CONSUMER_REQUEST_MANIFEST_MISSING")
        self.assertEqual(code(iss.issue, "rq1", {K: "rq1"}, query_asof=99), "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY")
        fresh = issuer(g, reg); self.assertEqual(code(fresh.readback, "rq1", "FW", p, CTX), "CONSUMER_RESPONSE_NOT_ISSUED")         # restart level: a fresh issuer holds nothing; it never re-derives
    def test_issue_refuses_unresolved_and_non_delivered_required_and_out_of_window_asof(self):
        g, reg, w, b = self._fw(); reg.register("rq2", manifest()); self.assertEqual(code(issuer(g, reg).issue, "rq2", {K: "rq2"}, query_asof=15), "RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED")
        g3 = TB._gw(); g3.final_store = FinalResolutionStore(); g3.set_watermark(1); r3 = registry(); g3.request_manifests = r3; r3.register("rq1", manifest()); nd = g3.resolve_window("rq1", w, TB._entry(), TB.I, TB.I, 3, 10, TB._health()); self.assertEqual(type(nd).__name__, "NonDeliveryResolution")
        self.assertEqual(code(issuer(g3, r3).issue, "rq1", {K: "rq1"}, query_asof=15), "CONSUMER_RESPONSE_REQUIRED_FEATURE_UNAVAILABLE"); self.assertEqual(code(issuer(g, reg).issue, "rq1", {K: "rq1"}, query_asof=99), "CONSUMER_RESPONSE_ASOF_OUTSIDE_REQUEST")
        self.assertEqual(code(issuer, g, reg, hasher=None), "RESPONSE_ISSUER_PORTS_NOT_SUPPLIED_HELD"); self.assertEqual(code(issuer, g, None), "RESPONSE_ISSUER_PORTS_NOT_SUPPLIED_HELD")
    def test_fw_desk_requires_the_issued_package_before_any_effect_and_the_ungated_desk_is_unchanged(self):
        g, reg, w, b = self._fw(); iss = issuer(g, reg); p = iss.issue("rq1", {K: "rq1"}, query_asof=15)
        d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w)
        for pk, cx, c in ((None, CTX, "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"), (dataclasses.replace(p, query_asof=16), CTX, "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"), (p, None, "CONSUMER_RESPONSE_CONTEXT_NOT_SUPPLIED_HELD"), (p, {**CTX, "run": "r2"}, "CONSUMER_RESPONSE_CONTEXT_MISMATCH:RUN"), (p, {**CTX, "attempt": "a2"}, "CONSUMER_RESPONSE_CONTEXT_MISMATCH:ATTEMPT"), (p, {**CTX, "build": "b2"}, "CONSUMER_RESPONSE_CONTEXT_MISMATCH:BUILD"), (p, {**CTX, "policy": "p2"}, "CONSUMER_RESPONSE_CONTEXT_MISMATCH:POLICY")):
            self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, response_package=pk, response_context=cx), c); self.assertIsNone(d.return_for("rq1"))
        self.assertEqual(code(OD.OutcomeSeriesDesk(g, issuer=iss).request, "rq9", pkg(), ctx(), identity=w, response_package=p, response_context=CTX), "OUTCOME_REQUEST_NOT_ISSUED_TO_FW_WINDOW")      # the desk's own earlier correlation refuses first
        r = d.request("rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX); self.assertFalse(r.delivered); self.assertIs(d.request("rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX), r)       # genuine + unchanged retry
        iss2 = issuer(g, reg); d2 = OD.OutcomeSeriesDesk(g, issuer=iss2); d2.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w); self.assertEqual(code(d2.request, "rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX), "CONSUMER_RESPONSE_NOT_ISSUED")         # restart level: fresh issuer
        self.assertFalse(OD.OutcomeSeriesDesk(g).register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", "M1"), identity=w) is None)                                              # unrelated: the ungated desk still builds and works
    def test_changed_outcome_or_foreign_consumer_after_issue_refuses(self):
        g, reg, w, b = self._fw(); iss = issuer(g, reg); p = iss.issue("rq1", {K: "rq1"}, query_asof=15)
        self.assertEqual(code(iss.readback, "rq1", "ML", p, CTX), "CONSUMER_RESPONSE_FOREIGN_CONSUMER"); self.assertEqual(code(iss.readback, "rq1", None, p, CTX), "CONSUMER_RESPONSE_FOREIGN_CONSUMER")
        self.assertIs(iss.readback("rq1", "FW", p, CTX), p); self.assertIs(iss.readback("rq1", "FW", p, CTX, b), p)
        self.assertEqual(code(iss.readback, "rq1", "FW", p, CTX, G.Binding("rq1", b.entry, b.delivered_feature_hash, b.fence)), "CONSUMER_RESPONSE_OUTCOME_NOT_IN_ISSUED_PACKAGE")      # equal-looking copy is not the pinned outcome
        g._window_issued[("FW", "rq1")] = G.Binding("rq1", b.entry, b"\x01" * 32, b.fence)                                                 # simulate a changed stored payload in the owning store
        self.assertEqual(code(iss.readback, "rq1", "FW", p, CTX), "CONSUMER_RESPONSE_OUTCOME_CHANGED_SINCE_ISSUE")
    def test_sub_requests_resolve_under_the_parent_manifest_and_are_bound_once(self):
        g = TB._gw(); reg = registry(); g.request_manifests = reg; reg.register("q1", manifest()); reg.bind_sub("q1a", "q1"); reg.bind_sub("q1a", "q1")
        self.assertEqual(code(reg.bind_sub, "q1a", "q2"), "CONSUMER_REQUEST_SUB_BINDING_INVALID"); self.assertEqual(code(reg.bind_sub, "zz", "nope"), "CONSUMER_REQUEST_SUB_BINDING_INVALID")
        self.assertEqual(code(g.resolve, "q1a", TB._entry(), TB.J, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), "CONSUMER_REQUEST_INSTRUMENT_NOT_IN_MANIFEST"); self.assertEqual(code(g.resolve, "q1a", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="ML"), "CONSUMER_REQUEST_FOREIGN_CONSUMER")
from .test_r56_revocation_currentness import Currentness as _Cur
from stage_a.ml import consumer_path as CP
from .test_r41_separated_caller import T as _T
class MLIssue(_Cur):
    test_required_use_fail_closed_and_honest_controls = None
    test_malformed_policy_clock_and_moving_head_refuse = None
    test_a_foreign_gate_and_its_own_observation_cannot_certify_the_route = None
    def _route(self, env, iss):
        cob, eb, ob, reg, wf, dsr, auth = env
        return CP.MLConsumerPath(gateway=cob.gateway, final_store=cob.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=_T, issuer=iss)
    def test_ml_consume_requires_the_issued_package_and_the_actual_outcome_before_effects(self):
        from .test_r41_separated_caller import R, AP
        from .test_r29_generation_lifecycle import ev
        from .test_r35_dataset_manifest import ds
        from .test_r43_ml_integration import NONE_, EXCL
        from . import health_fixtures as HF
        env = self._env(); cob, eb, ob = env[0], env[1], env[2]; gw = cob.gateway; reg = registry(); fkey = (ob.entry.feature_id.hex(), int(ob.entry.feature_version))
        reg._fk = lambda e: (e.feature_id.hex(), int(e.feature_version))
        gw.request_manifests = reg; m = req(consumer="ML", features=((fkey[0], fkey[1], "REQUIRED"),), timeframes=("H4",)); reg.register(ob.request_id, m)
        MLF = lambda e: "FORMULA-ML-" + e.feature_id.hex() + "-" + e.feature_version      # SUPPLIED relationship stub
        iss = issuer(gw, reg, formula_identity_of=MLF); p = iss.issue(ob.request_id, {fkey: ob.request_id}, query_asof=15)
        def run(path, **k):
            kw = dict(row_id="row-i", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, catalog_snapshot={(eb.feature_id.hex(), eb.feature_version): ("d", "f", "g")}, health=HF.ml_supplier(eb, "D1"))
            kw.update(k); j = self.joins(eb, "BIND-B1", "D1", "G1", env[3].manifest_of("G1"), env[3]); return path.consume("w", ds("D1"), eb, ob, ob.request_id, joins=j, **kw)
        path = self._route(env, iss)
        for pk, cx, c in ((None, CTX, "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"), (dataclasses.replace(p, query_asof=16), CTX, "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"), (p, None, "CONSUMER_RESPONSE_CONTEXT_NOT_SUPPLIED_HELD"), (p, {**CTX, "run": "x"}, "CONSUMER_RESPONSE_CONTEXT_MISMATCH:RUN")):
            self.assertEqual(code(run, path, response_package=pk, response_context=cx), c)
        self.assertEqual(code(iss.readback, ob.request_id, "FW", p, CTX), "CONSUMER_RESPONSE_FOREIGN_CONSUMER")                      # the manifest consumer is ML
        x = run(path, response_package=p, response_context=CTX); self.assertEqual(x.blockers, ()); self.assertTrue(x.usable_for_simulation); self.assertFalse(x.qualified)
        self.assertEqual(run(self._route(env, None)).blockers, ())                                                                  # unrelated BASE: a route without an issuer is unchanged
        g2 = TB._gw(); r2 = registry(); g2.request_manifests = r2; self.assertEqual(code(self._route, env, issuer(g2, r2, formula_identity_of=MLF)), "ML_ISSUER_NOT_BOUND_TO_THIS_ROUTES_GATEWAY"); self.assertEqual(code(self._route, env, issuer(gw, r2, formula_identity_of=MLF)), "ML_ISSUER_NOT_BOUND_TO_THIS_ROUTES_GATEWAY")      # foreign issuer / half replacement
        fresh = self._route(env, issuer(gw, reg, formula_identity_of=MLF)); self.assertEqual(code(run, fresh, response_package=p, response_context=CTX), "CONSUMER_RESPONSE_NOT_ISSUED")       # restart level: a fresh issuer holds nothing

class Formula(unittest.TestCase):
    def test_formula_identity_is_the_supplied_relationship_not_the_delivered_entry_hash_and_survives_different_rows(self):
        gws = []
        for step in (3, 4):
            g = TB._gw(); g.publish(TB._row(step=step)); reg = registry(); g.request_manifests = reg; reg.register("q", manifest()); b = g.resolve("q", TB._entry(), TB.I, TB.I, step, 50, TB._health(), True, consumer_id="FW"); self.assertIsInstance(b, G.Binding); gws.append((g, reg, b))
        (g1, r1, b1), (g2, r2, b2) = gws; self.assertNotEqual(b1.delivered_feature_hash, b2.delivered_feature_hash)                      # different genuine rows/materializations
        p1 = issuer(g1, r1).issue("q", {K: "q"}, query_asof=15); p2 = issuer(g2, r2).issue("q", {K: "q"}, query_asof=15)
        self.assertEqual(p1.features[0][2], p2.features[0][2]); self.assertEqual(p1.features[0][2], "FORMULA-ID-OF-OWNING-ARTIFACT-F1"); self.assertNotIn(p1.features[0][2], (b1.delivered_feature_hash.hex(), b2.delivered_feature_hash.hex()))
    def test_missing_foreign_blank_or_drifting_formula_identity_refuses_and_a_later_change_is_detected(self):
        g = TB._gw(); reg = registry(); g.request_manifests = reg; reg.register("q", manifest()); g.resolve("q", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW")
        for bad in (None, "", 5, ["x"]): self.assertEqual(code(issuer(g, reg, formula_identity_of=lambda e, bad=bad: bad).issue, "q", {K: "q"}, query_asof=15), "RESPONSE_ISSUE_FORMULA_IDENTITY_HELD")
        self.assertEqual(code(issuer(g, reg, formula_identity_of=lambda e: OWNING_FORMULAS.get((e.feature_id.hex(), "zz"))).issue, "q", {K: "q"}, query_asof=15), "RESPONSE_ISSUE_FORMULA_IDENTITY_HELD")      # foreign/unknown feature key
        import itertools; n = itertools.count(); self.assertEqual(code(issuer(g, reg, formula_identity_of=lambda e: "F%d" % next(n)).issue, "q", {K: "q"}, query_asof=15), "RESPONSE_ISSUE_FORMULA_IDENTITY_DRIFTS")
        self.assertEqual(code(RI.ResponseIssuer, gateway=g, registry=reg, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=None, resolver_policy="rp", label_access_classes=LA, missingness_behaviors=MB), "RESPONSE_ISSUER_PORTS_NOT_SUPPLIED_HELD")
        state = {"f": "FORMULA-A"}; iss = issuer(g, reg, formula_identity_of=lambda e: state["f"]); p = iss.issue("q", {K: "q"}, query_asof=15); self.assertIs(iss.readback("q", "FW", p, CTX), p)
        state["f"] = "FORMULA-B"; self.assertEqual(code(iss.readback, "q", "FW", p, CTX), "CONSUMER_RESPONSE_FORMULA_IDENTITY_CHANGED")      # the owning relationship moved after issue

class Foreign(unittest.TestCase):
    def _route(self, step):
        g = TB._gw(); g.publish(TB._row(step=step)); g.final_store = FinalResolutionStore(); reg = registry(); g.request_manifests = reg; reg.register("rq1", manifest()); w = FI("FW", "M1", "XAUUSD", "W1")
        b = g.resolve_window("rq1", w, TB._entry(), TB.I, TB.I, step, 50, TB._health()); iss = issuer(g, reg); p = iss.issue("rq1", {K: "rq1"}, query_asof=15); return g, reg, w, b, iss, p
    def _desk(self, g, w, iss):
        d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", "M1"), identity=w); return d
    def test_foreign_issuer_with_its_own_valid_package_cannot_certify_this_route_and_own_issuer_still_works(self):
        A, B = self._route(3), self._route(4); (gA, rA, wA, bA, iA, pA), (gB, rB, wB, bB, iB, pB) = A, B
        self.assertNotEqual(bA.delivered_feature_hash, bB.delivered_feature_hash); self.assertEqual(wA, wB)
        self.assertEqual(code(OD.OutcomeSeriesDesk, gA, issuer=iB), "FW_ISSUER_NOT_BOUND_TO_THIS_ROUTES_GATEWAY")                       # foreign issuer + its own package: refused at construction
        half = issuer(gB, rA); self.assertEqual(code(OD.OutcomeSeriesDesk, gA, issuer=half), "FW_ISSUER_NOT_BOUND_TO_THIS_ROUTES_GATEWAY"); half2 = issuer(gA, rB); self.assertEqual(code(OD.OutcomeSeriesDesk, gA, issuer=half2), "FW_ISSUER_NOT_BOUND_TO_THIS_ROUTES_GATEWAY")     # half replacements
        d = self._desk(gA, wA, iA); self.assertEqual(pA, pB)      # LIMIT (p321 open): the package carries no row/snapshot identity, so equal-content packages are equal; correlation to THIS route comes from the bound issuer + pinned outcome membership, not from package bytes
        self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=wA, response_package=dataclasses.replace(pB, query_asof=16), response_context=CTX), "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"); self.assertIsNone(d.return_for("rq1"))
        r = d.request("rq1", pkg(), ctx(), identity=wA, response_package=pA, response_context=CTX); self.assertFalse(r.delivered); self.assertIs(d.return_for("rq1"), r); self.assertIs(d.request("rq1", pkg(), ctx(), identity=wA, response_package=pA, response_context=CTX), r)
        self.assertEqual(code(OD.OutcomeSeriesDesk, gA, issuer=iA.__class__(gateway=gA, registry=rA, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=lambda e: "F", resolver_policy="rp", label_access_classes=LA, missingness_behaviors=MB)), None)      # a fresh, correctly bound issuer constructs (it holds nothing issued)
    def test_the_route_outcome_must_be_a_member_of_the_issued_package(self):
        g, reg, w, b, iss, p = self._route(3); d = self._desk(g, w, iss)
        g._window_issued[("FW", "rq1")] = G.Binding("rq1", b.entry, b"\x02" * 32, b.fence)          # the owning route's window outcome is no longer the pinned one
        self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX), "CONSUMER_RESPONSE_OUTCOME_CHANGED_SINCE_ISSUE")
        self.assertIsNone(d.return_for("rq1"))
    def test_ml_route_also_refuses_a_foreign_issuer_and_the_ungated_desk_is_unchanged(self):
        from .test_r56_revocation_currentness import Currentness as C
        g, reg, w, b, iss, p = self._route(3); g2, reg2, *_ = self._route(4)
        self.assertIsNotNone(OD.OutcomeSeriesDesk(g).register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", "M1"), identity=w))
        self.assertTrue(iss.bound_to(g)); self.assertFalse(iss.bound_to(g2)); self.assertFalse(iss.bound_to(None))
