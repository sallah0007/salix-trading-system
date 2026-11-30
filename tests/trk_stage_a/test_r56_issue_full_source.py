"""R56 Registry p320/p321 through the ACTUAL issue -> readback -> FW desk path: the requested full path (manifest carries raw_semantic_requirements) needs a SUPPLIED source readback; legacy requests on the same gateway are unchanged. Source values are TEST values (no wire/identity/vocabulary); real snapshot/lineage/Event-Context/policy instances stay HELD."""
import unittest
from stage_a.fw import outcome_desk as OD
from stage_a.gateway import response_issue as RI, contracts as G
from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
from . import test_boundaries as TB
from .test_r36_outcome_desk import pkg, ctx
from .test_r56_consumer_request import req
from .test_r56_response_issue import registry, issuer, code, K, CTX, manifest
KINDS = frozenset({"RAW", "SEMANTIC"})
class Src:
    raw_semantic_kinds = KINDS
    def __init__(s): s.snap = ("H4", "BAR-3"); s.lin = "LIN-1"; s.tie = None; s.ec = ((), "NONE_REQUESTED"); s.pol = {"p": "HASH-P", "rp": "HASH-RP"}; s.cur = {"W-100"}
    def snapshot_of(s, e): return s.snap
    def lineage_of(s, e): return s.lin
    def tie_break_of(s, e): return s.tie
    def event_context_of(s, m): return s.ec
    def policy_hash_of(s, p): return s.pol.get(p)
    def watermark_ref_of(s, w): return "W-%d" % w
    def watermarks_current(s, ref): return ref in s.cur
def fullm(**k): return manifest(raw_semantic_requirements=((TB.I.hex(), 1, "RAW"),), **k)
class FullIssue(unittest.TestCase):
    def _fw(self, m=None):
        g = TB._gw(); g.final_store = FinalResolutionStore(); reg = registry(); reg._rsk = KINDS; g.request_manifests = reg; reg.register("rq1", m or fullm()); w = FI("FW", "M1", "XAUUSD", "W1")
        b = g.resolve_window("rq1", w, TB._entry(), TB.I, TB.I, 3, 10, TB._health()); self.assertIsInstance(b, G.Binding); return g, reg, w, b
    def test_requested_full_path_issues_reads_back_and_feeds_the_real_desk(self):
        g, reg, w, b = self._fw(); src = Src(); iss = issuer(g, reg, full_source=src); p = iss.issue("rq1", {K: "rq1"}, query_asof=15)
        self.assertEqual((p.request_policy_hash, p.resolver_policy_hash, p.watermarks, p.snapshots, p.lineage, p.coverage_state), ("HASH-P", "HASH-RP", ("W-100",), (("H4", "BAR-3"),), ((K[0], 1, "LIN-1"),), "NONE_REQUESTED")); self.assertIs(iss.readback("rq1", "FW", p, CTX), p)
        d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w)
        r = d.request("rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX); self.assertFalse(r.delivered)                      # the real desk path accepts the full package (delivery decision itself unchanged)
    def test_missing_source_is_held_only_on_the_requested_full_path_and_legacy_is_unchanged(self):
        g, reg, w, b = self._fw(); self.assertEqual(code(issuer(g, reg).issue, "rq1", {K: "rq1"}, query_asof=15), "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD")
        g2, reg2, w2, b2 = self._fw(manifest()); p = issuer(g2, reg2).issue("rq1", {K: "rq1"}, query_asof=15); self.assertIsNone(p.watermarks)             # legacy request, no source, still issues
        p3 = issuer(g2, reg2, full_source=Src()).issue("rq1", {K: "rq1"}, query_asof=15); self.assertIs(p3.lineage, None)                                  # a supplied source does not force the full path on a legacy request
        self.assertEqual(code(issuer, g, reg, full_source=object()), "RESPONSE_ISSUER_FULL_SOURCE_INVALID")
    def test_source_failures_and_foreign_values_refuse_before_storing_then_restore(self):
        g, reg, w, b = self._fw(); src = Src(); iss = issuer(g, reg, full_source=src)
        for attr, val, c in (("lin", "", "RESPONSE_ISSUE_FULL_SOURCE_HELD:lineage_of"), ("snap", ("D1", "X"), "CONSUMER_RESPONSE_SNAPSHOT_FOR_UNREQUESTED_TIMEFRAME"), ("snap", "BAR", "RESPONSE_ISSUE_FULL_SOURCE_HELD:snapshot_of"), ("ec", ((), ""), "RESPONSE_ISSUE_FULL_SOURCE_HELD:event_context_of"), ("ec", (("E1",), "COVERED"), "CONSUMER_RESPONSE_EVENT_CONTEXT_NOT_REQUESTED"), ("pol", {"p": "HASH-P"}, "RESPONSE_ISSUE_FULL_SOURCE_HELD:policy_hash_of"), ("cur", set(), "CONSUMER_RESPONSE_WATERMARK_NOT_CURRENT")):
            old = getattr(src, attr); setattr(src, attr, val); self.assertEqual(code(iss.issue, "rq1", {K: "rq1"}, query_asof=15), c, attr); setattr(src, attr, old)
        self.assertEqual(iss._issued, {})                                                                                                                       # nothing stored by any refusal
        n = iter(range(99)); src.lineage_of = lambda e: "L%d" % next(n); self.assertEqual(code(iss.issue, "rq1", {K: "rq1"}, query_asof=15), "RESPONSE_ISSUE_FULL_SOURCE_DRIFTS"); del src.lineage_of
        p = iss.issue("rq1", {K: "rq1"}, query_asof=15); self.assertIs(iss.readback("rq1", "FW", p, CTX), p)                                                 # restoration
    def test_drift_after_issue_refuses_at_readback_and_restores(self):
        g, reg, w, b = self._fw(); src = Src(); iss = issuer(g, reg, full_source=src); p = iss.issue("rq1", {K: "rq1"}, query_asof=15)
        for attr, val, c in (("lin", "LIN-2", "CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:LINEAGE"), ("snap", ("H4", "BAR-4"), "CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:SNAPSHOTS"), ("tie", "T9", "CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:TIE_BREAK"), ("ec", (("E",), "COVERED"), "CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:EVENT_CONTEXT"), ("cur", set(), "CONSUMER_RESPONSE_WATERMARK_NOT_CURRENT")):
            old = getattr(src, attr); setattr(src, attr, val); self.assertEqual(code(iss.readback, "rq1", "FW", p, CTX), c, attr); setattr(src, attr, old)
        src.pol = {"p": "HASH-P", "rp": "OTHER"}; self.assertEqual(code(iss.readback, "rq1", "FW", p, CTX), "CONSUMER_RESPONSE_RESOLVER_POLICY_HASH_MISMATCH"); src.pol = {"p": "HASH-P", "rp": "HASH-RP"}
        self.assertIs(iss.readback("rq1", "FW", p, CTX), p)
    def test_full_path_durable_recover_in_a_fresh_issuer_and_registry_same_process(self):
        """SAME-PROCESS reconstruction (fresh issuer + fresh registry over the same object store); NOT an OS-worker restart (the legacy durable path has the child-process test)."""
        from stage_a.storage.object_store import InMemoryObjectStore
        st = InMemoryObjectStore(); g, reg, w, b = self._fw(); src = Src(); iss = issuer(g, reg, full_source=src, durable=st); p = iss.issue("rq1", {K: "rq1"}, query_asof=15)
        reg2 = registry(); reg2._rsk = KINDS; g.request_manifests = reg2; fresh = issuer(g, reg2, full_source=src, durable=st)
        self.assertIs(fresh.readback("rq1", "FW", p, CTX).__class__, p.__class__); self.assertEqual(fresh.readback("rq1", "FW", p, CTX), p)           # recovered from the durable record (manifest re-registered)
        reg3 = registry(); reg3._rsk = KINDS; g.request_manifests = reg3                                                                             # a fresh issuer WITHOUT the source cannot recover the full path
        self.assertEqual(code(issuer(g, reg3, durable=st).readback, "rq1", "FW", p, CTX), "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD")
        reg4 = registry(); reg4._rsk = KINDS; g.request_manifests = reg4; src.cur = set()                                                           # non-current watermark at recovery refuses
        self.assertEqual(code(issuer(g, reg4, full_source=src, durable=st).readback, "rq1", "FW", p, CTX), "CONSUMER_RESPONSE_WATERMARK_NOT_CURRENT")

from .test_r56_response_issue import MLIssue
from .test_r56_consumer_request import LA, MB
class MLFull(MLIssue):
    """The SAME p320/p321 full-source package through the ACTUAL MLConsumerPath.consume (existing issuer/registry/Gateway; no helper route)."""
    def test_ml_consume_full_source_package_genuine_missing_foreign_drift_restore_and_legacy_base(self):
        from .test_r41_separated_caller import R
        from .test_r29_generation_lifecycle import ev
        from .test_r35_dataset_manifest import ds
        from .test_r43_ml_integration import NONE_, EXCL
        from . import health_fixtures as HF
        env = self._env(); cob, eb, ob = env[0], env[1], env[2]; gw = cob.gateway; fkey = (ob.entry.feature_id.hex(), int(ob.entry.feature_version))
        mkreg = lambda: (lambda r: (setattr(r, "_rsk", KINDS), setattr(r, "_fk", lambda e: (e.feature_id.hex(), int(e.feature_version))), r)[2])(registry())
        reg = mkreg(); gw.request_manifests = reg
        m = req(consumer="ML", features=((fkey[0], fkey[1], "REQUIRED"),), timeframes=("H4",), raw_semantic_requirements=((fkey[0], fkey[1], "RAW"),)); reg.register(ob.request_id, m)
        MLF = lambda e: "FORMULA-ML-" + e.feature_id.hex() + "-" + e.feature_version
        from stage_a.storage.object_store import InMemoryObjectStore
        st = InMemoryObjectStore(); src = Src(); src.cur = {"W-%d" % gw.watermark}; iss = issuer(gw, reg, formula_identity_of=MLF, full_source=src, durable=st); p = iss.issue(ob.request_id, {fkey: ob.request_id}, query_asof=15)
        def run(path, **k):
            kw = dict(row_id="row-i", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, catalog_snapshot={(eb.feature_id.hex(), eb.feature_version): ("d", "f", "g")}, health=HF.ml_supplier(eb, "D1"))
            kw.update(k); j = self.joins(eb, "BIND-B1", "D1", "G1", env[3].manifest_of("G1"), env[3]); return path.consume("w", ds("D1"), eb, ob, ob.request_id, joins=j, **kw)
        path = self._route(env, iss)
        x = run(path, response_package=p, response_context=CTX); self.assertEqual(x.blockers, ()); self.assertTrue(x.usable_for_simulation); self.assertFalse(x.qualified)               # genuine own full package
        self.assertEqual(code(issuer(gw, reg, formula_identity_of=MLF, durable=st).issue, ob.request_id, {fkey: ob.request_id}, query_asof=15), "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD"); self.assertEqual(code(run, self._route(env, issuer(gw, reg, formula_identity_of=MLF, durable=st)), response_package=p, response_context=CTX), "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD")      # missing full source, issue side and consume side
        foreign = Src(); foreign.cur = set(src.cur); foreign.lin = "OTHER-LINEAGE"                                                                                                      # a different source readback
        self.assertEqual(code(run, self._route(env, issuer(gw, reg, formula_identity_of=MLF, full_source=foreign, durable=st)), response_package=p, response_context=CTX), "CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:LINEAGE")
        for attr, val, c in (("snap", ("H4", "BAR-9"), "CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:SNAPSHOTS"), ("cur", set(), "CONSUMER_RESPONSE_WATERMARK_NOT_CURRENT"), ("ec", (("E",), "COVERED"), "CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:EVENT_CONTEXT")):
            old = getattr(src, attr); setattr(src, attr, val); self.assertEqual(code(run, path, response_package=p, response_context=CTX), c, attr); setattr(src, attr, old)                # drift / currentness
        self.assertEqual(run(path, response_package=p, response_context=CTX).blockers, ())                                                                                           # restoration
        reg2 = mkreg(); gw.request_manifests = reg2; leg = req(consumer="ML", features=((fkey[0], fkey[1], "REQUIRED"),), timeframes=("H4",)); reg2.register(ob.request_id, leg)    # unrelated legacy BASE on the same gateway: no source needed
        p2 = issuer(gw, reg2, formula_identity_of=MLF).issue(ob.request_id, {fkey: ob.request_id}, query_asof=15); self.assertIsNone(p2.watermarks); i2 = issuer(gw, reg2, formula_identity_of=MLF); i2.issue(ob.request_id, {fkey: ob.request_id}, query_asof=15); self.assertEqual(run(self._route(env, i2), response_package=p2, response_context=CTX).blockers, ())
for _n in [n for n in dir(MLIssue) if n.startswith("test_") and n != "test_ml_consume_full_source_package_genuine_missing_foreign_drift_restore_and_legacy_base"]: setattr(MLFull, _n, None)
