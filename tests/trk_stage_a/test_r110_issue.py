"""R110 11a/b NEW (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): (1) the bind POLICY is persisted with a version in the issue record: a record issued WITH the bind is refused by a fresh issuer with the bind OFF (downgrade; Manager: all 18 changes were accepted again) and a record whose version is missing or unknown is refused on the strict edge, also from a cold issuer; (2) a NonDeliveryResolution child that belongs to another feature or consumer (swapped / reused / same-reason) is refused BEFORE durable issuance on the strict edge; (3) the bind digest is a canonical TYPED encoding (no repr). Strict edge only: the unbound issuer is unchanged. NOT built: the real-resolution fixture for c and connected use without the legacy fixture (OPEN)."""
import dataclasses, json, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, response_issue as RI
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r56_step1_batch106_g4_aggregate_issue import Agg, KINDS, code
from .test_r109_recovery import CHANGES, nd_changes
_KEEP = []
def setUpModule():      # R111: standalone-run parity with the package conftest; this is the EXPLICIT legacy-fixture label, NOT real settlement (real a,b,c settlement is OPEN, see the R111 closeout)
    from stage_a.gateway import contracts as _G
    _KEEP.append(_G.SimulatedGateway.legacy_fixture_scope)
    if _G.SimulatedGateway.legacy_fixture_scope is None: _G.SimulatedGateway.legacy_fixture_scope = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"
def tearDownModule():
    from stage_a.gateway import contracts as _G
    _G.SimulatedGateway.legacy_fixture_scope = _KEEP.pop()
class Policy(unittest.TestCase):
    def _issue(self, kind, bind=True):
        store = InMemoryObjectStore(); a = Agg(kind, durable=store); iss = a.issuer(); iss.bind_outcomes = bind; p = a.issue(iss, a.decl()); return a, store, p
    def _fresh(self, a, bind): f = a.issuer(); f.bind_outcomes = bind; return f
    def _rewrite(self, a, store, edit):
        key = "issue/package/rqM"; got = store.get(key); rec = RI._dec(got[0], "rqM"); rec.pop("check"); edit(rec); rec["check"] = a.issuer()._h(rec)
    def test_1_a_downgrade_to_unbound_at_fresh_recovery_is_refused_for_every_change(self):
        n = 0
        for kind in KINDS:
            a, store, p = self._issue(kind, True)
            for name, mut in CHANGES:
                f = self._fresh(a, False); real = f._outcome
                def alt(sub, consumer, real=real, mut=mut):
                    o = real(sub, consumer); return mut(o) if isinstance(o, G.Binding) else o
                f._outcome = alt; self.assertEqual(code(f.recover, "rqM"), "CONSUMER_RESPONSE_OUTCOME_BIND_DOWNGRADE_HELD", (kind, name)); self.assertNotIn("rqM", f._issued); n += 1
        self.assertGreater(n, 0)
    def test_2_a_clean_unbound_record_still_recovers_unbound_and_a_clean_bound_one_recovers_bound(self):
        for kind in KINDS:
            a, store, p = self._issue(kind, False); self.assertEqual(self._fresh(a, False).recover("rqM").package_hash, p.package_hash)
            a, store, p = self._issue(kind, True); self.assertEqual(self._fresh(a, True).recover("rqM").package_hash, p.package_hash)
    def test_3_the_record_carries_the_policy_version(self):
        a, store, p = self._issue(KINDS[0], True); rec = RI._dec(store.get("issue/package/rqM")[0], "rqM"); self.assertEqual(rec["outcome_bind_version"], RI.OUTCOME_BIND_VERSION)
    def test_4_a_missing_or_unknown_version_is_refused_on_a_cold_strict_edge(self):
        for kind in KINDS:
            for label, edit in (("missing", lambda r: r.pop("outcome_bind_version")), ("unknown", lambda r: r.__setitem__("outcome_bind_version", 1))):
                a, store, p = self._issue(kind, True)
                key = "issue/package/rqM"; rec = RI._dec(store.get(key)[0], "rqM"); rec.pop("check"); edit(rec); rec["check"] = a.issuer()._h(rec); data = RI._enc(rec)
                self.assertTrue(store.put_if_match(key, data, store.get(key)[1])); f = self._fresh(a, True); self.assertEqual(code(f.recover, "rqM"), "CONSUMER_RESPONSE_OUTCOME_BIND_VERSION_MISSING_OR_UNKNOWN_HELD", (kind, label))
class Swapped(unittest.TestCase):
    def _nd(self, kind, bind, mut):
        a = Agg(kind, durable=InMemoryObjectStore()); iss = a.issuer(); iss.bind_outcomes = bind; real = iss._outcome; hit = []
        def alt(sub, consumer):
            o = real(sub, consumer)
            if not hit and isinstance(o, G.Binding):
                hit.append(1); return mut(o, consumer)
            return o
        iss._outcome = alt; return code(a.issue, iss, a.decl()), hit
    def test_7_a_swapped_or_foreign_consumer_omission_is_refused_before_durable_issuance_on_the_strict_edge(self):
        for kind in KINDS:
            for label, mut in (("other_feature", lambda o, c: G.NonDeliveryResolution(request_id=o.request_id, feature_id=b"z" * 16, feature_version=o.entry.feature_version, reason="r", fence=1, consumer_id=c)),
                               ("other_version", lambda o, c: G.NonDeliveryResolution(request_id=o.request_id, feature_id=o.entry.feature_id, feature_version="99", reason="r", fence=1, consumer_id=c)),
                               ("other_consumer", lambda o, c: G.NonDeliveryResolution(request_id=o.request_id, feature_id=o.entry.feature_id, feature_version=o.entry.feature_version, reason="r", fence=1, consumer_id=c + "x"))):
                c, hit = self._nd(kind, True, mut); self.assertTrue(hit); self.assertEqual(c, "RESPONSE_ISSUE_OMISSION_IS_NOT_THE_REQUESTED_FEATURE_OR_CONSUMER", (kind, label))
                c0, _ = self._nd(kind, False, mut); self.assertNotEqual(c0, "RESPONSE_ISSUE_OMISSION_IS_NOT_THE_REQUESTED_FEATURE_OR_CONSUMER", (kind, label, "the unbound edge is unchanged"))
class Canon(unittest.TestCase):
    def test_5_the_canonical_encoding_keeps_types_distinct_and_refuses_the_unknown(self):
        self.assertNotEqual(RI._canon(1), RI._canon(True)); self.assertNotEqual(RI._canon(b"a"), RI._canon("61")); self.assertNotEqual(RI._canon((1,)), RI._canon([1])); self.assertNotEqual(RI._canon(1.0), RI._canon(1))
        with self.assertRaises(Refusal) as cm: RI._canon(object())
        self.assertEqual(cm.exception.code, "RESPONSE_ISSUE_OUTCOME_NOT_CANONICALLY_ENCODABLE_HELD")
    def test_6_every_nd_field_change_changes_the_digest(self):
        a = Agg(KINDS[0], durable=InMemoryObjectStore())
        base = G.NonDeliveryResolution(request_id="r", feature_id=b"f" * 16, feature_version="v", reason="x", fence=1)
        for name, o in nd_changes(base): self.assertNotEqual(RI._canon(o), RI._canon(base), name)
if __name__ == "__main__": unittest.main()
