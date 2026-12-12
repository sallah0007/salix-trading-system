"""R57 CHARACTERIZATION (tests only): the optional baseline caller `TrackerPipeline._register_baseline` and `_reject`.

Pins what the code does TODAY at the real caller (`pipeline.run`, real stores, SIMULATION rig, FixedClock, stub duty evidence, supplied ABSENT lookup outcome).
It is CODER_AUTHORED_EXECUTION. It qualifies nothing, grants nothing, and proposes no behaviour change: the intentional direct-store hold
(`_governed_construction_authority` is always False) is preserved and no automatic release is added. Where the pinned behaviour is a limitation, the test says so;
a later change to the pinned behaviour must change the test deliberately.

HISTORY (kept deliberately): revision 5 (c33faeca) pinned two LIMITATIONS here: F-R5-2 (a same-request replay under a RELEASED component claim was allowed to submit and run all the work) and
F-R5-4 (the replay then issued a second ACTIVE structural claim that its own older RELEASED/EXPIRED claim shadowed, stranding it and blocking other requests). The R57 fail-closed correction in
`TrackerPipeline.run` refuses a request whose claim is neither BOUND nor CONSUMED BEFORE any new work or baseline lookup, so those two tests were CHANGED DELIBERATELY below (marked CORRECTED) and a
third test pins the Manager's B-first scenario. Everything else is unchanged. The direct-store hold and ABA protection, baseline claim handling and order lifecycle labels are untouched.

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

    # ------------------------------------------------- same request, component replay (CORRECTED by the R57 fail-closed fix)
    def test_same_request_replay_under_a_released_claim_is_refused_before_any_work_or_baseline_claim(self):
        """CORRECTED. Rev 5 pinned: replay allowed to submit, not re-bound, baseline PENDING_CLAIM_EXISTS. Now: refused at the actual caller, immediately after reserve and before certification,
        materialization or any baseline lookup, so NO new baseline claim and no side effect."""
        self.rig.pipe.run(self.p1)
        first_claim = self.bb.store.claims[0].claim_id
        kinds_before = self.comp_kinds()
        self.assertEqual(kinds_before, ["ORDER_ISSUED", "CLAIM_BOUND", "CLAIM_RELEASED"])
        import stage_a.tracker.pipeline as PL
        with mock.patch.object(PL, "certify", side_effect=AssertionError("certify must not run")), mock.patch.object(PL.TrackerPipeline, "_register_baseline", side_effect=AssertionError("baseline must not run")):
            o = self.rig.pipe.run(self.p1)
        self.assertEqual(o.stage, "CLAIM_NOT_ACTIVE")
        self.assertFalse(o.accepted_ok)
        self.assertEqual(o.failures, [("CONSTRUCTION_AUTHORITY", "CLAIM_NOT_BOUND:RELEASED")])
        self.assertEqual(self.comp_kinds(), kinds_before)                                          # nothing rebound, released again or relabelled
        self.assertEqual(self.rig.claims.claim("CLAIM:REQ-1")["state"], "RELEASED")
        self.assertEqual(_states(self.bb), [("REQ-1", "ACTIVE")])                                   # no second baseline claim; the first stays ACTIVE (no automatic release)
        self.assertEqual(self.bb.store.claims[0].claim_id, first_claim)
        self.assert_no_birth()

    def test_b_reserved_first_is_not_blocked_by_a_stale_replay_and_reaches_the_construction_refusal(self):
        """The Manager's F-R5-4 scenario. A fails as documented; a TEST-ONLY exact release of A's structural claim; B (same subject) is reserved FIRST so B's component claim is BOUND.
        A's replay used to issue another ACTIVE structural claim and then fail on its older RELEASED one, so B hit PENDING_CLAIM_EXISTS and was released. Now A's replay is refused before it
        touches the baseline, and B reaches the intentional CLAIM_NOT_CONSTRUCTION_AUTHORIZED refusal."""
        self.rig.pipe.run(self.p1)
        self.assertTrue(self.bb.store.release_claim(claim_id=self.bb.store.claims[0].claim_id, reason="TEST_CONTROL_RELEASE"))
        p2 = self.p2()
        adm_subject = self.rig.claims.claim("CLAIM:REQ-1")["subject_key"]
        bound = self.rig.claims.reserve(subject_key=adm_subject, request_id="REQ-2", order_id="ORD-2", lookup_outcome=p2.lookup_outcome)
        self.assertEqual(bound["state"], "BOUND")
        a_replay = self.rig.pipe.run(self.p1)
        self.assertEqual(a_replay.stage, "CLAIM_NOT_ACTIVE")
        self.assertEqual(_states(self.bb), [("REQ-1", "RELEASED")])                                 # A's replay created NO structural claim
        self.assertEqual(self.rig.claims.claim("CLAIM:REQ-2")["state"], "BOUND")                    # B untouched by A
        b = self.rig.pipe.run(p2)
        self.assertEqual(b.failures, [("BASELINE_REGISTRATION", "REGISTRATION_REFUSED:CLAIM_NOT_CONSTRUCTION_AUTHORIZED")])
        self.assertEqual(_states(self.bb), [("REQ-1", "RELEASED"), ("REQ-2", "ACTIVE")])
        self.assert_no_birth()

    def test_valid_bound_claim_still_proceeds_and_consumed_claims_are_not_blocked_by_the_new_check(self):
        """Preserved separately: a BOUND claim runs the whole path (control: it reaches the baseline step); an exact recorded replay / consumed crash recovery is decided by _accept's guard, not the new check."""
        p2 = self.p2()
        o = self.rig.pipe.run(p2)                                                                  # fresh BOUND claim reaches the baseline stage
        self.assertEqual(o.stage, "BASELINE_REGISTRATION")
        rig = Rig(); p = package(); rig.issue(p)
        first = rig.pipe.run(p)
        self.assertTrue(first.accepted_ok)
        self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")
        self.assertEqual(rig.pipe.run(p).authority_ref, first.authority_ref)                       # CONSUMED passes the new check; exact replay still succeeds with zero extra records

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

    # ---------------------------------------------------------------- expiry (CORRECTED by the R57 fail-closed fix)
    def test_expiry_permits_a_new_lookup_for_another_request_but_never_construction(self):
        """CORRECTED. Rev 5 pinned that a same-request replay after expiry issued a new ACTIVE claim shadowed by the EXPIRED one. Now the same request is refused before any lookup; another request gets a new lookup,
        and construction stays unauthorized."""
        clock = _Clock(datetime.now(timezone.utc))
        with mock.patch.object(baseline_store, "_wall_now", clock):
            self.rig.pipe.run(self.p1)
            clock.advance(baseline_store.DEFAULT_CLAIM_TTL_SECONDS + 1)
            o = self.rig.pipe.run(self.p1)
            self.assertEqual(o.stage, "CLAIM_NOT_ACTIVE")                                           # the component claim is RELEASED; refused before the baseline
            o2 = self.rig.pipe.run(self.p2())
            self.assertEqual(o2.failures, [("BASELINE_REGISTRATION", "REGISTRATION_REFUSED:CLAIM_NOT_CONSTRUCTION_AUTHORIZED")])
            self.assertEqual(_states(self.bb), [("REQ-1", "EXPIRED"), ("REQ-2", "ACTIVE")])
        self.assert_no_birth()

    # ---------------------------------------------------------------- exact release control
    def test_exact_release_control_does_not_let_a_stale_same_request_replay_issue_another_claim(self):
        """CORRECTED. Rev 5 pinned `CLAIM_NOT_ACTIVE:RELEASED` after a second structural claim was issued and stranded. Now the replay is refused before the lookup, so no second claim is issued."""
        self.rig.pipe.run(self.p1)
        exact = self.bb.store.claims[0].claim_id
        self.assertTrue(self.bb.store.release_claim(claim_id=exact, reason="TEST_CONTROL_RELEASE"))      # TEST CONTROL, not a pipeline action
        self.assertFalse(self.bb.store.release_claim(claim_id=exact, reason="TEST_CONTROL_RELEASE"))     # once only
        self.assertEqual(_states(self.bb), [("REQ-1", "RELEASED")])
        o = self.rig.pipe.run(self.p1)
        self.assertEqual(o.stage, "CLAIM_NOT_ACTIVE")
        self.assertEqual(_states(self.bb), [("REQ-1", "RELEASED")])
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
