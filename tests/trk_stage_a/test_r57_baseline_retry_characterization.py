"""R57 CHARACTERIZATION (tests only): the optional baseline caller `TrackerPipeline._register_baseline` and `_reject`.

Pins what the code does TODAY at the real caller (`pipeline.run`, real stores, SIMULATION rig, FixedClock, stub duty evidence, supplied ABSENT lookup outcome).
It is CODER_AUTHORED_EXECUTION. It qualifies nothing, grants nothing, and proposes no behaviour change: the intentional direct-store hold
(`_governed_construction_authority` is always False) is preserved and no automatic release is added. Where the pinned behaviour is a limitation, the test says so;
a later change to the pinned behaviour must change the test deliberately.

Limits: ERA_1_ONLY structural lookup only; the baseline store is an in-memory `CanonicalIdentityStore`; claim expiry uses the documented test-only `_wall_now` replacement;
the exact-claim release is a TEST CONTROL calling the store's own `release_claim`, never a pipeline action.
"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import tracker_identity.store as baseline_store
from tracker_identity import CanonicalIdentityStore

from .fixtures import Rig, package
from .test_pipeline import baseline_binding

NS = "XAUUSD/H4/mom3"


class _Clock:
    def __init__(self, at): self.at = at
    def __call__(self): return self.at
    def advance(self, seconds): self.at = self.at + timedelta(seconds=seconds)


def _states(bb):
    return [(c.request_id, c.state) for c in bb.store.claims]


class BaselineRetryCharacterization(unittest.TestCase):
    def setUp(self):
        self.bb = baseline_binding()
        self.rig = Rig(baseline=self.bb)
        self.p1 = package()                                         # REQ-1 / ORD-1 / ATT-1
        self.rig.issue(self.p1)

    def p2(self, n=2):
        p = package(request_id="REQ-%d" % n, attempt_id="ATT-%d" % n, order_id="ORD-%d" % n)   # same manifest => same subject; new order and request
        self.rig.issue(p)
        return p

    def assert_no_birth(self):
        """No identity, no creation record, no accepted namespace record, no component final: nothing was issued or accepted."""
        self.assertEqual(self.bb.store.all(), ())
        self.assertEqual(self.bb.store.creation_records, [])
        self.assertEqual(self.rig.journals.journal(NS).read_from(1), [])
        kinds = [r.kind for r in self.rig.claims_journal.read_from(1)]
        for forbidden in ("CLAIM_CONSUMED", "REPORT_DISPOSITION"):
            self.assertNotIn(forbidden, kinds)

    def comp_kinds(self):
        return [r.kind for r in self.rig.claims_journal.read_from(1)]

    # ---------------------------------------------------------------- first run
    def test_first_run_refused_component_released_baseline_claim_active(self):
        before = len(self.bb.store.claims)
        o = self.rig.pipe.run(self.p1)
        self.assertEqual(before, 0)                                # §5.3 characterization: the baseline step is MUTATION-CAPABLE, not pure staging (see test_baseline_step_mutates_even_when_refused)
        self.assertEqual(o.stage, "BASELINE_REGISTRATION")
        self.assertFalse(o.accepted_ok)
        self.assertEqual(o.failures, [("BASELINE_REGISTRATION", "REGISTRATION_REFUSED:CLAIM_NOT_CONSTRUCTION_AUTHORIZED")])
        self.assertEqual(self.rig.claims.claim("CLAIM:REQ-1")["state"], "RELEASED")     # the COMPONENT claim is released by _reject
        self.assertEqual(_states(self.bb), [("REQ-1", "ACTIVE")])                         # the BASELINE structural claim is a different claim and stays ACTIVE
        self.assert_no_birth()

    def test_baseline_step_mutates_even_when_refused(self):
        """`_register_baseline` calls identity_lookup, which issues a store claim (a mutation) BEFORE registration is refused. It cannot be used as pure staging."""
        self.assertEqual(self.bb.store.claims, [])
        self.rig.pipe.run(self.p1)
        self.assertEqual(len(self.bb.store.claims), 1)
        self.assertEqual(self.bb.store.all(), ())

    def test_pipeline_never_releases_the_baseline_claim(self):
        """No automatic release: neither _reject nor any other pipeline step calls the baseline store's release_claim."""
        with mock.patch.object(CanonicalIdentityStore, "release_claim", autospec=True, side_effect=CanonicalIdentityStore.release_claim) as spy:
            self.rig.pipe.run(self.p1)
            self.rig.pipe.run(self.p1)
            self.rig.pipe.run(self.p2())
        self.assertEqual(spy.call_count, 0)
        self.assertEqual(_states(self.bb), [("REQ-1", "ACTIVE")])

    # ------------------------------------------------- same request, component replay
    def test_same_request_replay_is_allowed_to_submit_but_not_rebound_and_baseline_stays_pending(self):
        self.rig.pipe.run(self.p1)
        first_claim = self.bb.store.claims[0].claim_id
        kinds_before = self.comp_kinds()
        self.assertEqual(kinds_before, ["ORDER_ISSUED", "CLAIM_BOUND", "CLAIM_RELEASED"])
        o = self.rig.pipe.run(self.p1)                              # allowed to SUBMIT: it passes reserve and runs certify/materialize/verify again
        self.assertEqual(o.stage, "BASELINE_REGISTRATION")
        self.assertEqual(o.failures, [("BASELINE_REGISTRATION", "PENDING_CLAIM_EXISTS:" + first_claim)])
        # ...but it was NOT immediately able to reserve: reserve() is idempotent per request_id and returns the existing RELEASED claim without a new CLAIM_BOUND.
        self.assertEqual(self.comp_kinds(), kinds_before)
        again = self.rig.claims.reserve(subject_key=self.rig.claims.claim("CLAIM:REQ-1")["subject_key"], request_id="REQ-1", order_id="ORD-1",
                                        lookup_outcome=self.p1.lookup_outcome)
        self.assertEqual(again["state"], "RELEASED")               # LIMITATION pinned: a replay proceeds under a RELEASED claim (it could not consume)
        self.assertEqual(self.comp_kinds(), kinds_before)
        self.assertEqual(_states(self.bb), [("REQ-1", "ACTIVE")])   # no second baseline claim, same claim id
        self.assertEqual(self.bb.store.claims[0].claim_id, first_claim)
        self.assert_no_birth()

    # ---------------------------------------------------------------- different request
    def test_different_request_is_rebound_at_component_but_baseline_pending_and_foreign_claim_untouched(self):
        self.rig.pipe.run(self.p1)
        first_claim = self.bb.store.claims[0].claim_id
        o = self.rig.pipe.run(self.p2())
        self.assertEqual(o.stage, "BASELINE_REGISTRATION")
        self.assertEqual(o.failures, [("BASELINE_REGISTRATION", "PENDING_CLAIM_EXISTS:" + first_claim)])
        self.assertEqual(self.comp_kinds().count("CLAIM_BOUND"), 2)             # the component DID bind a new claim for REQ-2 (reserve succeeded)
        self.assertEqual(self.rig.claims.claim("CLAIM:REQ-2")["state"], "RELEASED")
        self.assertEqual(_states(self.bb), [("REQ-1", "ACTIVE")])               # no baseline claim for REQ-2, and REQ-1's claim was not released by REQ-2's failure
        self.assert_no_birth()

    def test_store_refuses_release_of_a_claim_it_did_not_issue(self):
        self.rig.pipe.run(self.p1)
        self.assertFalse(self.bb.store.release_claim(claim_id="claim-not-issued-here", reason="TEST_CONTROL_RELEASE"))
        self.assertEqual(_states(self.bb), [("REQ-1", "ACTIVE")])

    # ---------------------------------------------------------------- expiry
    def test_expiry_permits_a_new_lookup_but_never_construction(self):
        clock = _Clock(datetime.now(timezone.utc))
        with mock.patch.object(baseline_store, "_wall_now", clock):
            self.rig.pipe.run(self.p1)
            clock.advance(baseline_store.DEFAULT_CLAIM_TTL_SECONDS + 1)
            o = self.rig.pipe.run(self.p1)
            # Characterized limitation: for the SAME request the first authentic claim (now EXPIRED) shadows the newly issued ACTIVE one at registration.
            self.assertEqual(o.failures, [("BASELINE_REGISTRATION", "REGISTRATION_REFUSED:CLAIM_NOT_ACTIVE:EXPIRED")])
            self.assertEqual(_states(self.bb), [("REQ-1", "EXPIRED"), ("REQ-1", "ACTIVE")])
            o2 = self.rig.pipe.run(self.p2())                       # the newly issued claim again blocks a different request until it expires
            self.assertEqual(o2.failures[0][1].split(":")[0], "PENDING_CLAIM_EXISTS")
        self.assert_no_birth()

    # ---------------------------------------------------------------- exact release control
    def test_exact_release_control_permits_another_lookup_but_still_no_construction(self):
        self.rig.pipe.run(self.p1)
        exact = self.bb.store.claims[0].claim_id
        self.assertTrue(self.bb.store.release_claim(claim_id=exact, reason="TEST_CONTROL_RELEASE"))      # TEST CONTROL, not a pipeline action
        self.assertFalse(self.bb.store.release_claim(claim_id=exact, reason="TEST_CONTROL_RELEASE"))     # once only
        self.assertEqual(_states(self.bb), [("REQ-1", "RELEASED")])
        o = self.rig.pipe.run(self.p1)
        self.assertEqual(o.stage, "BASELINE_REGISTRATION")
        # same request: a new lookup claim is issued, but the released one shadows it at registration (pinned limitation)
        self.assertEqual(o.failures, [("BASELINE_REGISTRATION", "REGISTRATION_REFUSED:CLAIM_NOT_ACTIVE:RELEASED")])
        self.assertEqual([(r, s) for r, s in _states(self.bb)], [("REQ-1", "RELEASED"), ("REQ-1", "ACTIVE")])
        self.assertNotEqual(self.bb.store.claims[1].claim_id, exact)
        self.assert_no_birth()

    def test_exact_release_then_different_request_gets_a_claim_but_construction_stays_unauthorized(self):
        self.rig.pipe.run(self.p1)
        self.assertTrue(self.bb.store.release_claim(claim_id=self.bb.store.claims[0].claim_id, reason="TEST_CONTROL_RELEASE"))
        o = self.rig.pipe.run(self.p2())
        self.assertEqual(o.failures, [("BASELINE_REGISTRATION", "REGISTRATION_REFUSED:CLAIM_NOT_CONSTRUCTION_AUTHORIZED")])
        self.assertEqual(_states(self.bb), [("REQ-1", "RELEASED"), ("REQ-2", "ACTIVE")])
        self.assert_no_birth()

    # ---------------------------------------------------------------- hold preserved / normal branch
    def test_direct_store_hold_is_preserved(self):
        self.assertIs(baseline_store._governed_construction_authority({}), False)

    def test_normal_branch_without_baseline_is_unchanged_and_has_no_baseline_surface(self):
        rig = Rig()
        p = package(); rig.issue(p)
        o = rig.pipe.run(p)
        self.assertTrue(o.accepted_ok)
        self.assertEqual(o.stage, "CANONICAL_ACCEPTANCE")
        self.assertIsNone(rig.pipe._baseline)


if __name__ == "__main__":
    unittest.main()
