"""R57 fail-closed correction: `TrackerPipeline._accept` returned an existing accepted record on MANIFEST EQUALITY ALONE (a false success / stale-authority path).

Two operations can share a manifest and a feature key yet be different subjects (price_basis BID vs ASK). Before this correction the second operation
was reported as accepted with the first one's authority reference while its own claim stayed BOUND, or was spent and then handed the winner's record.
The existing record is now returned only as THIS operation's own recorded acceptance (same claim row, same consumption witness, same attempt and feature key,
same recorded result). Everything else is refused, nothing is attached to the other authority, and nothing spent is released or relabelled.

CODER_AUTHORED_EXECUTION through the real `TrackerPipeline.run` (SIMULATION rig, FixedClock, supplied ABSENT). Qualifies nothing; no cross-head atomicity is claimed:
the guard only refuses to treat someone else's acceptance as this operation's.
"""
import copy
import json
import unittest
from unittest import mock

from stage_a.clocks import FixedClock
from stage_a.errors import Refusal

from .fixtures import Rig, package

NS = "XAUUSD/H4/mom3"


def pair(rig, b_basis="ASK", issue_b=True):
    a = package()
    b = package(request_id="REQ-2", attempt_id="ATT-2", order_id="ORD-2")
    b.identity_fields["price_basis"] = b_basis
    rig.issue(a)
    if issue_b:
        rig.issue(b)
    return a, b


def n_records(rig):
    return rig.journals.journal(NS).read_from(1)


def comp_kinds(rig):
    return [r.kind for r in rig.claims_journal.read_from(1)]


def cold(rig):
    """A cold replica over the same raw store: new journals, new claim service, nothing cached."""
    return Rig(store=rig.raw_store)


class ExactReplayGuard(unittest.TestCase):
    # ------------------------------------------------------------------ the reproduced false success
    def _loser(self, first, second, rig):
        w = rig.pipe.run(first)
        self.assertTrue(w.accepted_ok)
        with self.assertRaises(Refusal) as cm:
            rig.pipe.run(second)
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        return w

    def test_same_manifest_other_subject_is_refused_a_then_b(self):
        rig = Rig(); a, b = pair(rig, "ASK")
        self.assertNotEqual(a.identity_fields["price_basis"], b.identity_fields["price_basis"])
        w = self._loser(a, b, rig)
        recs = n_records(rig)
        self.assertEqual(len(recs), 1)                                                              # ONE namespace record, A's attempt
        self.assertEqual(json.loads(recs[0].body_json)["attempt_id"], "ATT-1")
        self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")
        self.assertEqual(rig.claims.claim("CLAIM:REQ-2")["state"], "RELEASED")                       # the UNSPENT loser is released as for VERSION_CONFLICT; never reported accepted
        self.assertEqual(comp_kinds(rig).count("CLAIM_CONSUMED"), 1)
        self.assertTrue(w.authority_ref.startswith("ACCEPTED:%s#1:" % NS))

    def test_equal_price_basis_is_the_same_subject_and_is_excluded_at_reserve(self):
        """Control: with equal identity fields the subject key is equal, so the second claim is excluded earlier (SUBJECT_ALREADY_CLAIMED); the false-success path needs DIFFERENT subjects."""
        rig = Rig(); a, b = pair(rig, "BID")
        self.assertTrue(rig.pipe.run(a).accepted_ok)
        o = rig.pipe.run(b)
        self.assertFalse(o.accepted_ok); self.assertIn(("CONSTRUCTION_AUTHORITY", "SUBJECT_ALREADY_CLAIMED"), o.failures)
        self.assertEqual(len(n_records(rig)), 1)

    def test_same_manifest_other_subject_is_refused_b_then_a(self):
        rig = Rig(); a, b = pair(rig)
        w = self._loser(b, a, rig)
        self.assertEqual(json.loads(n_records(rig)[0].body_json)["attempt_id"], "ATT-2")
        self.assertEqual(rig.claims.claim("CLAIM:REQ-2")["state"], "CONSUMED")
        self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "RELEASED")
        self.assertEqual(len(n_records(rig)), 1)

    def test_cold_replica_loser_never_receives_the_winners_reference(self):
        for first, second in (("a", "b"), ("b", "a")):
            rig = Rig(); a, b = pair(rig); ops = {"a": a, "b": b}
            self.assertTrue(rig.pipe.run(ops[first]).accepted_ok)
            c = cold(rig)                                                                                 # restart: nothing cached; orders and claims come back from the journals
            with self.assertRaises(Refusal) as cm:
                c.pipe.run(ops[second])
            self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
            self.assertEqual(len(n_records(c)), 1)

    # ------------------------------------------------------------------ true interleavings (paused after the spend, at the first namespace append)
    def _interleave(self, paused, other, paused_attempt, other_attempt):
        rig = Rig(); a, b = pair(rig); ops = {"a": a, "b": b}
        j = rig.journals.journal(NS); real = j.append; seen = {}
        def pausing_append(head, kind, body):
            if "other" not in seen:
                j.append = real                                                                            # restore the real append, then run the OTHER operation to completion
                seen["other"] = rig.pipe.run(ops[other])
            return real(head, kind, body)                                                                  # resume the paused operation against its ORIGINAL head => HeadMismatch
        j.append = pausing_append
        try:
            with self.assertRaises(Refusal) as cm:
                rig.pipe.run(ops[paused])
        finally:
            j.append = real
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        self.assertTrue(seen["other"].accepted_ok)
        recs = n_records(rig)
        self.assertEqual(len(recs), 1)                                                                     # ONE N record: the completed operation's
        self.assertEqual(json.loads(recs[0].body_json)["attempt_id"], other_attempt)
        win, lose = ("CLAIM:REQ-2", "CLAIM:REQ-1") if other == "b" else ("CLAIM:REQ-1", "CLAIM:REQ-2")
        self.assertEqual(rig.claims.claim(win)["state"], "CONSUMED")
        self.assertEqual(rig.claims.claim(lose)["state"], "CONSUMED")                                      # the SPENT loser stays CONSUMED: not released, not relabelled, not given the winner's reference
        self.assertEqual(comp_kinds(rig).count("CLAIM_CONSUMED"), 2)
        self.assertNotIn("CLAIM_RELEASED", comp_kinds(rig))
        c = cold(rig)                                                                                      # cold replay of the loser: still refused, nothing new written
        with self.assertRaises(Refusal) as cm2:
            c.pipe.run(ops[paused])
        self.assertEqual(cm2.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        self.assertEqual(len(n_records(c)), 1)
        self.assertEqual(comp_kinds(c).count("CLAIM_CONSUMED"), 2)

    def test_a_paused_after_spend_b_completes_a_resumes(self):
        self._interleave("a", "b", "ATT-1", "ATT-2")

    def test_b_paused_after_spend_a_completes_b_resumes(self):
        self._interleave("b", "a", "ATT-2", "ATT-1")

    # ------------------------------------------------------------------ exact replay is preserved (zero extra spend, zero extra accept)
    def test_exact_replay_warm_and_cold_returns_the_same_authority_with_no_extra_records(self):
        rig = Rig(); a = package(); rig.issue(a)
        first = rig.pipe.run(a); n0, k0 = len(n_records(rig)), comp_kinds(rig)
        again = rig.pipe.run(a)
        self.assertTrue(again.accepted_ok); self.assertEqual(again.authority_ref, first.authority_ref)
        self.assertEqual((len(n_records(rig)), comp_kinds(rig)), (n0, k0))
        c = cold(rig); restarted = c.pipe.run(a)
        self.assertEqual(restarted.authority_ref, first.authority_ref)
        self.assertEqual((len(n_records(c)), comp_kinds(c)), (n0, k0))

    def test_changed_attempt_on_the_same_operation_is_refused(self):
        rig = Rig(); a = package(); rig.issue(a); rig.pipe.run(a)
        changed = package(attempt_id="ATT-9")
        with self.assertRaises(Refusal) as cm:
            rig.pipe.run(changed)
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        self.assertEqual(len(n_records(rig)), 1)

    def test_changed_report_or_time_is_held_not_attached_to_the_old_authority(self):
        rig = Rig(); a = package(); rig.issue(a); rig.pipe.run(a)
        rig.pipe._clock = FixedClock("2026-02-02T00:00:00+00:00")                                          # the report is rebuilt with a different SAFE_INTAKE_TS => different FINAL_REPORT_HASH
        with self.assertRaises(Refusal) as cm:
            rig.pipe.run(a)
        self.assertEqual(cm.exception.code, "REPLAY_EVIDENCE_MISMATCH")
        self.assertEqual(len(n_records(rig)), 1); self.assertEqual(comp_kinds(rig).count("CLAIM_CONSUMED"), 1)

    def test_pre_released_claim_cannot_return_another_operations_acceptance(self):
        rig = Rig(); a, b = package(), package(request_id="REQ-2", attempt_id="ATT-2", order_id="ORD-2")
        b.identity_fields["price_basis"] = "ASK"
        adm_a = rig.issue(a); rig.issue(b)
        rig.claims.reserve(subject_key=adm_a.subject_key, request_id="REQ-1", order_id="ORD-1", lookup_outcome=a.lookup_outcome)
        rig.claims.release("CLAIM:REQ-1", "TEST_PRE_RELEASE")
        self.assertTrue(rig.pipe.run(b).accepted_ok)
        o = rig.pipe.run(a)                                                                                 # refused at the actual caller before any new work
        self.assertEqual(o.stage, "CLAIM_NOT_ACTIVE"); self.assertFalse(o.accepted_ok)
        self.assertEqual(len(n_records(rig)), 1)

    def test_revocation_after_acceptance_does_not_break_replay_and_revoked_loser_is_refused_at_reserve(self):
        rig = Rig(); a, b = pair(rig)
        w = rig.pipe.run(a)
        with self.assertRaises(Exception):
            rig.claims.revoke_order("ORD-1", "TEST")                                                       # consumed order: audit-only (ORDER_TERMINAL_AUDIT_ONLY)
        self.assertEqual(rig.pipe.run(a).authority_ref, w.authority_ref)
        rig.claims.revoke_order("ORD-2", "TEST")                                                           # B's order revoked while B is unspent
        o = rig.pipe.run(b)
        self.assertFalse(o.accepted_ok); self.assertEqual(len(n_records(rig)), 1)

    def test_different_program_same_key_is_still_a_version_conflict(self):
        from .fixtures import momentum_manifest
        rig = Rig(); a = package(); rig.issue(a); rig.pipe.run(a)
        b = package(momentum_manifest(window=4), request_id="REQ-2", attempt_id="ATT-2", order_id="ORD-2"); rig.issue(b)
        with self.assertRaises(Refusal) as cm:
            rig.pipe.run(b)
        self.assertEqual(cm.exception.code, "VERSION_CONFLICT")
        self.assertEqual(len(n_records(rig)), 1)

    # ------------------------------------------------------------------ the guard itself, against corrupt or missing proof
    def _accepted(self):
        rig = Rig(); a = package(); rig.issue(a); o = rig.pipe.run(a)
        body = json.loads(n_records(rig)[0].body_json)
        import types
        pkg = types.SimpleNamespace(request_id="REQ-1", attempt_id="ATT-1", order_id="ORD-1")
        return rig, o, body, pkg

    def _guard(self, rig, o, body, pkg, **over):
        import types
        adm = types.SimpleNamespace(subject_key=over.get("subject_key", o.admission.subject_key))
        return rig.pipe._require_exact_replay(pkg, adm, o.certification, o.materialization, o.verification,
                                              over.get("report", o.report), o.admission.feature_key, over.get("claim_id", "CLAIM:REQ-1"), body)

    def test_guard_accepts_the_exact_replay_and_refuses_each_mismatch(self):
        rig, o, body, pkg = self._accepted()
        self._guard(rig, o, body, pkg)                                                                      # control: exact replay passes (and writes nothing)
        import types
        def refused(code, **over):
            b = over.pop("body", body); pk = over.pop("pkg", pkg)
            with self.assertRaises(Refusal) as cm: self._guard(rig, o, b, pk, **over)
            self.assertEqual(cm.exception.code, code)
        refused("ACCEPTED_BY_OTHER_OPERATION", body={**body, "claim_witness": "claims#99:" + "0" * 64})       # corrupt witness
        b = dict(body); b.pop("claim_witness"); refused("ACCEPTED_BY_OTHER_OPERATION", body=b)               # missing witness
        refused("ACCEPTED_BY_OTHER_OPERATION", body={**body, "attempt_id": "ATT-X"})
        refused("ACCEPTED_BY_OTHER_OPERATION", body={**body, "feature_key": "other/key/1"})
        refused("ACCEPTED_BY_OTHER_OPERATION", claim_id="CLAIM:NO-SUCH")
        refused("ACCEPTED_BY_OTHER_OPERATION", pkg=types.SimpleNamespace(request_id="REQ-1", attempt_id="ATT-1", order_id="ORD-OTHER"))
        refused("ACCEPTED_BY_OTHER_OPERATION", pkg=types.SimpleNamespace(request_id="REQ-OTHER", attempt_id="ATT-1", order_id="ORD-1"))
        refused("ACCEPTED_BY_OTHER_OPERATION", subject_key="0" * 64)
        rep = copy.deepcopy(o.report); rep["FINAL_REPORT_HASH"] = "f" * 64
        refused("REPLAY_EVIDENCE_MISMATCH", report=rep)
        for k in ("verification_hash", "certification_hash", "materialization_hash", "graph_hash", "program_hash"):
            refused("REPLAY_EVIDENCE_MISMATCH", body={**body, k: "e" * 64})                                 # actual recorded result differs


if __name__ == "__main__":
    unittest.main()
