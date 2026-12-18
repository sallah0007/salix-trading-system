"""Synthetic checks over real Gateway windows and the R53 feature view."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import json
from threading import Barrier
import unittest

from stage_a.gateway import request_basis as basis
from stage_a.gateway.durable_final_store import DurableFinalResolutionStore
from stage_a.ml import tracker_ml_contract as ml
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r53_tracker_ml_contract as views
from . import test_r56_response_issue as route

SUBS = {route.K: "rq1"}
PREFIX = "issue/package/"
CONFLICT = "CONSUMER_RESPONSE_SUB_REQUEST_IN_MORE_THAN_ONE_PARENT"


def window(raw, parent="parent", run="r", constraints=()):
    base = route.TB
    gateway = base._gw()
    gateway.final_store = DurableFinalResolutionStore(raw)
    gateway.final_store.recover()
    registry = route.registry(require=True)
    gateway.request_manifests = registry
    registry.register(parent, route.manifest(run=run, source_provider_constraints=constraints))
    if parent != "rq1":
        registry.bind_sub("rq1", parent)
    identity = route.FI("FW", "M1", "XAUUSD", "W1")
    outcome = gateway.resolve_window("rq1", identity, base._entry(), base.I, base.I, 3, 10, base._health())
    return route.issuer(gateway, registry, durable=raw), outcome, identity


class FeatureKeys(unittest.TestCase):
    def test_structured_vintage_and_supplied_key_require_an_integer_version(self):
        req = basis.VintageRequirement(route.K[0], 1, basis.ORIGINAL)
        good = route.manifest(vintage_requirements=(req,))
        self.assertIsNone(basis.from_manifest(good, route.K).held)
        for version in (True, 1.0):
            with self.subTest(version=version):
                bad = replace(req, feature_version=version)
                for requirements in ((bad,), (req, bad)):
                    other = replace(good, vintage_requirements=requirements)
                    self.assertIsNotNone(basis.from_manifest(other, route.K).held)
                self.assertIsNotNone(basis.from_manifest(good, (route.K[0], version)).held)

    def test_no_window_attachment_for_malformed_feature_key(self):
        base = route.TB
        for consumer in ("FW", "ML"):
            for version in (True, 1.0):
                with self.subTest(consumer=consumer, version=version):
                    reg = route.registry(require=True)
                    reg.register("q", route.manifest(consumer=consumer))
                    reg._fk = lambda entry: (route.K[0], version)
                    gateway = base._gw()
                    gateway.final_store = route.FinalResolutionStore()
                    gateway.request_manifests = reg
                    identity = route.FI(consumer, "M1", "XAUUSD", "W1")
                    result = route.code(gateway.resolve_window, "q", identity, base._entry(),
                                        base.I, base.I, 3, 10, base._health())
                    self.assertEqual(result, "CONSUMER_REQUEST_FEATURE_KEY_INVALID")
                    self.assertIsNone(gateway.final_store.identity_of(consumer, "q"))


class Ownership(unittest.TestCase):
    def test_registered_and_issued_request_detach_caller_and_check_results(self):
        raw = InMemoryObjectStore()
        source = {"provider": "A"}
        issuer, outcome, _ = window(raw, constraints=(source,))
        package = issuer.issue("parent", SUBS, query_asof=15)
        source["provider"] = "B"
        base = route.TB
        checked = issuer._r.check("rq1", "FW", base._entry(), base.I, base.I)
        self.assertEqual(checked.source_provider_constraints, ({"provider": "A"},))
        checked.source_provider_constraints[0]["provider"] = "C"
        for name in ("B", "C"):
            other = route.manifest(source_provider_constraints=({"provider": name},))
            self.assertEqual(route.code(issuer._r.register, "parent", other),
                             "CONSUMER_REQUEST_ID_REBOUND_TO_DIFFERENT_MANIFEST")
        self.assertIs(issuer.issue("parent", SUBS, query_asof=15), package)
        self.assertIs(issuer.readback("rq1", "FW", package, route.CTX, outcome), package)
        fresh, _, _ = window(raw, constraints=({"provider": "A"},))
        self.assertEqual(fresh.recover("parent"), package)

    def test_durable_issue_requires_exact_manifest_round_trip(self):
        raw = InMemoryObjectStore()
        issuer, _, _ = window(raw, constraints=(["A"],))
        self.assertEqual(route.code(issuer.issue, "parent", SUBS, query_asof=15),
                         "RESPONSE_ISSUE_MANIFEST_ROUNDTRIP_HELD")
        self.assertIsNone(raw.get(PREFIX + "parent"))
        self.assertEqual(issuer._issued, {})
        good, _, _ = window(raw, constraints=(("A",),))
        package = good.issue("parent", SUBS, query_asof=15)
        fresh, _, _ = window(raw, constraints=(("A",),))
        self.assertEqual(fresh.recover("parent"), package)

    def test_both_orders_and_both_consumers(self):
        for consumer in ("FW", "ML"):
            for direct_first in (True, False):
                with self.subTest(consumer=consumer, direct_first=direct_first):
                    reg = route.registry(require=True)
                    reg.register("parent", route.manifest(consumer=consumer))
                    direct = reg.register, "rq1", route.manifest(consumer=consumer, instrument="EURUSD", run="new")
                    bind = reg.bind_sub, "rq1", "parent"
                    first, last = (direct, bind) if direct_first else (bind, direct)
                    first[0](*first[1:])
                    expected = ("CONSUMER_REQUEST_SUB_BINDING_INVALID" if direct_first
                                else "CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST")
                    self.assertEqual(route.code(*last), expected)
                    first[0](*first[1:])

    def test_restart_blocks_second_parent_and_direct_issue_but_preserves_retry(self):
        raw = InMemoryObjectStore()
        original, outcome, _ = window(raw)
        package = original.issue("parent", SUBS, query_asof=15)
        self.assertIs(original.readback("rq1", "FW", package, route.CTX, outcome), package)
        record = raw.get(PREFIX + "parent")
        fresh, replay, _ = window(raw)
        retry = fresh.issue("parent", SUBS, query_asof=15)
        self.assertEqual(package, retry)
        self.assertIs(fresh.readback("rq1", "FW", retry, route.CTX, replay), retry)
        self.assertEqual(record, raw.get(PREFIX + "parent"))
        for parent in ("second", "rq1"):
            with self.subTest(parent=parent):
                other, _, _ = window(raw, parent, "new")
                self.assertEqual(route.code(other.issue, parent, SUBS, query_asof=15), CONFLICT)
                self.assertIsNone(raw.get(PREFIX + parent))
                self.assertEqual(other._issued, {})

    def test_existing_conflict_refuses_either_recovery_order_and_warm_desk(self):
        raw, legacy = InMemoryObjectStore(), InMemoryObjectStore()
        first, outcome, identity = window(raw)
        package = first.issue("parent", SUBS, query_asof=15)
        other, _, _ = window(legacy, "second", "new")
        other.issue("second", SUBS, query_asof=15)
        key = PREFIX + "second"
        self.assertTrue(raw.put_if_absent(key, legacy.get(key)[0]))
        for parent in ("parent", "second"):
            fresh, _, _ = window(raw, parent, "r" if parent == "parent" else "new")
            self.assertEqual(route.code(fresh.recover, parent), CONFLICT)
            self.assertEqual(fresh._issued, {})
        self.assertEqual(route.code(first.readback, "rq1", "FW", package, route.CTX, outcome), CONFLICT)
        desk = route.OD.OutcomeSeriesDesk(first._g, issuer=first)
        binding = route.OD.ConsumerBindingRecord("B1", "FW", "rq1", identity.manifest_or_dataset_binding_id)
        desk.register_consumer_binding(binding, identity=identity)
        self.assertEqual(route.code(desk.request, "rq1", route.pkg(), route.ctx(), identity=identity,
                                    response_package=package, response_context=route.CTX), CONFLICT)
        self.assertIsNone(desk.return_for("rq1"))

    def test_warm_parent_retry_and_readback_recheck_every_window(self):
        raw, legacy = InMemoryObjectStore(), InMemoryObjectStore()
        first, _, _ = window(raw)
        package = first.issue("parent", SUBS, query_asof=15)
        self.assertIs(first.readback("parent", "FW", package, route.CTX), package)
        self.assertIs(first.issue("parent", SUBS, query_asof=15), package)
        original = raw.get(PREFIX + "parent")
        other, _, _ = window(legacy, "second", "new")
        other.issue("second", SUBS, query_asof=15)
        self.assertTrue(raw.put_if_absent(PREFIX + "second", legacy.get(PREFIX + "second")[0]))
        self.assertEqual(route.code(first.readback, "parent", "FW", package, route.CTX), CONFLICT)
        self.assertEqual(route.code(first.issue, "parent", SUBS, query_asof=15), CONFLICT)
        self.assertEqual(raw.get(PREFIX + "parent"), original)

    def test_nested_publication_during_listing_cannot_create_a_second_package(self):
        raw = InMemoryObjectStore()
        first, _, _ = window(raw)
        other, _, _ = window(raw, "other", "new")
        listing = raw.list_prefix
        nested = []

        def during_scan(prefix):
            keys = listing(prefix)
            if prefix == PREFIX:
                raw.list_prefix = listing
                nested.append(route.code(other.issue, "other", SUBS, query_asof=15))
            return keys

        raw.list_prefix = during_scan
        first.issue("parent", SUBS, query_asof=15)
        self.assertEqual(nested, ["RESPONSE_ISSUE_REENTRANT_HELD"])
        self.assertEqual(listing(PREFIX), [PREFIX + "parent"])

    def test_absent_listing_cannot_establish_exclusivity(self):
        raw = InMemoryObjectStore()
        issuer, _, _ = window(raw)
        raw.list_prefix = None
        self.assertEqual(route.code(issuer.issue, "parent", SUBS, query_asof=15),
                         "RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD")
        self.assertIsNone(raw.get(PREFIX + "parent"))

    def test_concurrent_issuers_share_one_store(self):
        raw = InMemoryObjectStore()
        pair = [(window(raw, name, name)[0], name) for name in ("parent", "second")]
        ready = Barrier(2)

        def attempt(item):
            issuer, parent = item
            ready.wait(timeout=5)
            return route.code(issuer.issue, parent, SUBS, query_asof=15)

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(attempt, pair), [None, CONFLICT])
        self.assertEqual(len(raw.list_prefix(PREFIX)), 1)


class ViewIdentity(unittest.TestCase):
    def setUp(self):
        self.view, self.resolvers, self.store, *_ = views.setup()
        self.alias = replace(self.view, splits=(("train", False, 100),) + self.view.splits[1:])

    def test_immutable_duty_uses_exact_content(self):
        for view, status in ((self.alias, ml.FAIL), (self.view, ml.PASS)):
            report = views.ev(view, self.resolvers, self.store)
            self.assertEqual(views.status(report, "p337"), status)

    def test_drift_never_replaces_cached_manifest(self):
        raw = InMemoryObjectStore()

        def encode(view):
            return json.dumps(asdict(view), sort_keys=True).encode()

        def decode(data):
            return ml.FeatureViewManifest(**json.loads(data))

        store = ml.FeatureViewStore({"ml-writer"}, durable=(raw, encode, decode))
        store.register("ml-writer", self.view)
        mid = self.view.manifest_id
        key = store._key(mid)
        self.assertTrue(raw.put_if_match(key, encode(self.alias), raw.get(key)[1]))
        self.assertEqual(route.code(store.get, mid), "FEATURE_VIEW_DURABLE_DRIFT_FROM_CACHE")
        self.assertEqual(route.code(store.register, "ml-writer", self.alias), "FEATURE_VIEW_MANIFEST_IMMUTABLE")
        self.assertTrue(raw.put_if_match(key, encode(self.view), raw.get(key)[1]))
        self.assertIs(type(store.get(mid).splits[0][1]), int)
