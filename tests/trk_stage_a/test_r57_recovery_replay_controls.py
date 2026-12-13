"""R57 execution-evidence controls for existing code: spent-before-N crash recovery, UnknownCommit followed by replay, and the actual separated acceptor's replay limits.

EXISTING coverage at the head this file was written against (cited, not duplicated here):
  * same-request crash after consumption before N, restart completes once ........ tests/trk_stage_a/test_pipeline.py::test_crash_after_consume_before_accept_then_restart_completes_once
  * unknown commit, ack lost / write dropped, resolved ............................ test_pipeline.py::test_unknown_commit_ack_lost_is_resolved_to_committed, ::test_unknown_commit_dropped_write_is_retried_not_assumed
  * unknown commit landed (same record and time) / not landed (new time) ......... test_r52_pipeline_attempt_time.py, test_r52_attempt_time.py (attempt-position resolution)
  * exact replay warm ............................................................ test_pipeline.py::test_rerun_is_idempotent
  * separated acceptor: crash-after-effect retries once; duplicate accept job idempotent; tampered inputs refused ... test_r40_separated_handlers.py
MISSING before this file (added below): changed attempt / changed report after a spent-before-N crash; replay after a landed UnknownCommit warm and cold; the separated acceptor replayed
with a changed request / attempt / report and what it cannot assert (order id, subject key).

CODER_AUTHORED_EXECUTION. These PIN what the candidate code does today, including acknowledged legacy limitations (named in each test); they implement no recovery protocol and relax nothing.
"""
import json
import os
import tempfile
import types
import unittest
from unittest import mock

from stage_a.clocks import FixedClock
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.errors import Refusal, UnknownCommit
from stage_a.ops import separated_handlers as SH
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.storage.file_object_store import FileObjectStore

from .fixtures import Rig, package
from .test_r40_separated_handlers import job, seed

NS = "XAUUSD/H4/mom3"


def n_accepted(rig):
    return [r for r in rig.journals.journal(NS).read_from(1) if r.kind == "CANONICAL_ACCEPTED"]


def c_kinds(rig):
    return [r.kind for r in rig.claims_journal.read_from(1)]


def crash_before_n(rig, pkg):
    """Spend the claim, then crash at the first namespace append (the spent-before-N state)."""
    j = rig.journals.journal(NS)
    j.append = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("crash"))
    with unittest.TestCase().assertRaises(RuntimeError):
        rig.pipe.run(pkg)
    assert rig.claims.claim("CLAIM:" + pkg.request_id)["state"] == "CONSUMED" and n_accepted(rig) == []


class SpentBeforeNCrash(unittest.TestCase):
    def setUp(self):
        self.rig = Rig(); self.a = package(); self.rig.issue(self.a)
        crash_before_n(self.rig, self.a)
        self.kinds_crash = c_kinds(self.rig)
        self.assertEqual(self.kinds_crash.count("CLAIM_CONSUMED"), 1)

    def test_same_request_restart_completes_once_and_replay_is_exact_warm_and_cold(self):
        r2 = Rig(store=self.rig.raw_store)                                                    # cold restart
        o = r2.pipe.run(self.a)
        self.assertTrue(o.accepted_ok); self.assertEqual(len(n_accepted(r2)), 1)
        self.assertEqual(c_kinds(r2).count("CLAIM_CONSUMED"), 1)                              # no second spend
        again = r2.pipe.run(self.a); self.assertEqual(again.authority_ref, o.authority_ref)  # warm exact replay
        self.assertEqual((len(n_accepted(r2)), c_kinds(r2).count("CLAIM_CONSUMED")), (1, 1))
        r3 = Rig(store=self.rig.raw_store); self.assertEqual(r3.pipe.run(self.a).authority_ref, o.authority_ref)       # cold exact replay
        self.assertEqual(len(n_accepted(r3)), 1)

    def test_LIMIT_changed_attempt_after_the_crash_completes_the_spent_claim_and_the_original_attempt_is_then_refused(self):
        """ACKNOWLEDGED LEGACY LIMIT (spec 3.3b): the consumption witness binds neither attempt nor report, so a later run with the same request/order/subject but a CHANGED attempt completes the spent
        authority. This is pinned, not endorsed. Consequence also pinned: the ORIGINAL attempt, never recorded in N, is thereafter refused (it can no longer be replayed)."""
        changed = package(attempt_id="ATT-9")
        r2 = Rig(store=self.rig.raw_store)
        o = r2.pipe.run(changed)
        self.assertTrue(o.accepted_ok)
        recs = n_accepted(r2); self.assertEqual(len(recs), 1)
        self.assertEqual(json.loads(recs[0].body_json)["attempt_id"], "ATT-9")
        self.assertEqual(c_kinds(r2).count("CLAIM_CONSUMED"), 1)
        self.assertEqual(r2.pipe.run(changed).authority_ref, o.authority_ref)                  # the recorded attempt replays exactly
        with self.assertRaises(Refusal) as cm:
            Rig(store=self.rig.raw_store).pipe.run(self.a)                                      # the original attempt is refused (cold)
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        self.assertEqual(len(n_accepted(r2)), 1)

    def test_LIMIT_changed_report_or_time_after_the_crash_completes_with_the_new_report(self):
        """ACKNOWLEDGED LEGACY LIMIT: nothing was recorded in N before the crash, so there is no prior report to mismatch; the completion records the NEW report hash. Pinned, not endorsed."""
        r2 = Rig(store=self.rig.raw_store); r2.pipe._clock = FixedClock("2026-03-03T00:00:00+00:00")
        o = r2.pipe.run(self.a); self.assertTrue(o.accepted_ok)
        rep_new = json.loads(n_accepted(r2)[0].body_json)["safe_intake_report_hash"]
        fresh = Rig(); fp = package(); fresh.issue(fp); fresh.pipe.run(fp)
        rep_orig = json.loads(n_accepted(fresh)[0].body_json)["safe_intake_report_hash"]
        self.assertNotEqual(rep_new, rep_orig)
        self.assertEqual(c_kinds(r2).count("CLAIM_CONSUMED"), 1)
        with self.assertRaises(Refusal) as cm:
            Rig(store=self.rig.raw_store).pipe.run(self.a)                                      # the original-clock report is now a REPLAY_EVIDENCE_MISMATCH (cold)
        self.assertEqual(cm.exception.code, "REPLAY_EVIDENCE_MISMATCH")
        self.assertEqual(len(n_accepted(r2)), 1)

    def test_a_rival_subject_completes_first_and_the_spent_claim_is_refused_not_released(self):
        b = package(request_id="REQ-2", attempt_id="ATT-2", order_id="ORD-2"); b.identity_fields["price_basis"] = "ASK"
        r2 = Rig(store=self.rig.raw_store); r2.issue(b)
        self.assertTrue(r2.pipe.run(b).accepted_ok)
        with self.assertRaises(Refusal) as cm:
            r2.pipe.run(self.a)
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        self.assertEqual(r2.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")                  # spent, never released or relabelled
        self.assertNotIn("CLAIM_RELEASED", c_kinds(r2))
        self.assertEqual(len(n_accepted(r2)), 1)


class Port:
    def __init__(self, v=100): self.n = v - 1
    def mint(self): self.n += 1; return self.n


class UnknownCommitThenReplay(unittest.TestCase):
    def test_landed_unknown_commit_then_warm_and_cold_replay_return_the_same_authority_with_no_extra_records(self):
        rig = Rig(attempt_time_port=Port()); p = package(); rig.issue(p)
        real = ObjectStoreJournal.append
        def app(self, head, kind, body):
            rec = real(self, head, kind, body)
            if kind == "CANONICAL_ACCEPTED": raise UnknownCommit("ack lost")
            return rec
        with mock.patch.object(ObjectStoreJournal, "append", app):
            o = rig.pipe.run(p)                                                                # landed: resolved to THE SAME record (existing R52 control)
        self.assertTrue(o.accepted_ok); self.assertEqual(len(n_accepted(rig)), 1)
        kinds = c_kinds(rig)
        warm = rig.pipe.run(p)
        self.assertEqual(warm.authority_ref, o.authority_ref)
        cold_rig = Rig(store=rig.raw_store, attempt_time_port=Port(500))                       # a different time port: replay never mints or compares a time
        cold = cold_rig.pipe.run(p)
        self.assertEqual(cold.authority_ref, o.authority_ref)
        self.assertEqual((len(n_accepted(cold_rig)), c_kinds(cold_rig)), (1, kinds))

    def test_unlanded_unknown_commit_is_retried_and_a_rival_cannot_take_the_record(self):
        rig = Rig(); p = package(); rig.issue(p)
        b = package(request_id="REQ-2", attempt_id="ATT-2", order_id="ORD-2"); b.identity_fields["price_basis"] = "ASK"; rig.issue(b)
        real = ObjectStoreJournal.append; st = {"n": 0}
        def app(self, head, kind, body):
            if kind == "CANONICAL_ACCEPTED" and st["n"] == 0:
                st["n"] = 1; raise UnknownCommit("dropped")                                    # NOT landed
            return real(self, head, kind, body)
        with mock.patch.object(ObjectStoreJournal, "append", app):
            o = rig.pipe.run(p)
        self.assertTrue(o.accepted_ok); self.assertEqual(len(n_accepted(rig)), 1)
        with self.assertRaises(Refusal) as cm: rig.pipe.run(b)
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        self.assertEqual(len(n_accepted(rig)), 1)


class SeparatedAcceptorReplay(unittest.TestCase):
    """The ACTUAL `separated_handlers.accept` (in-process, same code the child processes run) over a FileObjectStore; each call builds a fresh pipeline, so every replay is cold by construction."""
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.root = os.path.join(self.d.name, "store"); os.environ["SALIX_SEP_ROOT"] = self.root
        self.rig, self.pkg, self.adm, self.mh = seed(self.root); self.ns = self.adm.feature_key.namespace()
        SH.materialize(job("tracker.materialize", "m", ("manifest", self.mh)))
        self.matH = self._ptr("mat-by-manifest"); SH.verify(job("tracker.verify", "v", ("materialization", self.matH), ("declared", self.mh))); self.rh = self._ptr("ver-by-mat", self.matH)
        self.addCleanup(lambda: (os.environ.pop("SALIX_SEP_ROOT", None), self.d.cleanup()))
    def _ptr(self, kind, h=None):
        g = self.rig.store.get("sep/%s/%s" % (kind, h or self.mh)); return None if g is None else g[0].decode()
    def _acc(self): return SH.accept(job("tracker.accept", "a", ("verification", self.rh), ("materialization", self.matH), ("acceptin", self.mh)))
    def _acceptin(self, fn):
        raw = self.rig.store._i; k = "SIMULATION/sep/acceptin/" + self.mh; cur = raw.get(k); raw.put_if_match(k, canonical_bytes(fn(json.loads(cur[0]))), cur[1])
    def _n(self): return [r for r in self.rig.journals.journal(self.ns).read_from(1) if r.kind == "CANONICAL_ACCEPTED"]
    def _consumed(self): return [r for r in self.rig.claims_journal.read_from(1) if r.kind == "CLAIM_CONSUMED"]

    def test_first_accept_then_exact_replay_adds_nothing(self):
        self._acc(); self.assertEqual((len(self._n()), len(self._consumed())), (1, 1))
        ref = (self._n()[0].seq, self._n()[0].record_hash)
        self._acc()                                                                              # exact replay: zero extra spend or append
        self.assertEqual((len(self._n()), len(self._consumed()), (self._n()[0].seq, self._n()[0].record_hash)), (1, 1, ref))

    def _refused_after_first(self, edit, code):
        self._acc(); before = (len(self._n()), len(self._consumed()))
        self._acceptin(edit)
        with self.assertRaises(Refusal) as cm: self._acc()
        self.assertEqual(cm.exception.code, code); self.assertEqual((len(self._n()), len(self._consumed())), before)

    def test_changed_attempt_is_refused(self): self._refused_after_first(lambda a: dict(a, attempt_id="ATT-OTHER"), "ACCEPTED_BY_OTHER_OPERATION")
    def test_changed_request_is_refused(self): self._refused_after_first(lambda a: dict(a, request_id="REQ-OTHER"), "ACCEPTED_BY_OTHER_OPERATION")
    def test_changed_report_is_held(self): self._refused_after_first(lambda a: dict(a, report_hash="d" * 64), "REPLAY_EVIDENCE_MISMATCH")
    def test_changed_certification_is_held(self): self._refused_after_first(lambda a: dict(a, cert_hash="c" * 64), "REPLAY_EVIDENCE_MISMATCH")

    def test_LIMIT_the_handler_payload_carries_no_order_or_subject_so_the_guard_cannot_assert_them_here(self):
        """ACKNOWLEDGED LIMIT (spec 3.3a). The handler calls `_accept` with objects that have no `order_id` / `subject_key`, so the guard asserts only request id + attempt + the claim's own witness + recorded hashes.
        Pinned by calling the guard exactly as the handler does: it PASSES without order/subject, and REFUSES as soon as a caller does supply a wrong one (what `TrackerPipeline.run` always does)."""
        self._acc()
        body = json.loads(self._n()[0].body_json); rec = json.loads(self.rig.store.get("sep/materialization/" + self.matH)[0])
        pipe = Rig(store=self.rig.raw_store).pipe
        base = dict(cert=types.SimpleNamespace(cert_hash=body["certification_hash"]), rec=rec, ver=types.SimpleNamespace(result_hash=body["verification_hash"]),
                    report={"FINAL_REPORT_HASH": body["safe_intake_report_hash"]}, fk=self.adm.feature_key, claim_id="CLAIM:" + self.pkg.request_id, body=body)
        def call(pkg, adm): return pipe._require_exact_replay(pkg, adm, base["cert"], base["rec"], base["ver"], base["report"], base["fk"], base["claim_id"], base["body"])
        handler_pkg = types.SimpleNamespace(request_id=self.pkg.request_id, attempt_id=self.pkg.attempt_id)
        call(handler_pkg, types.SimpleNamespace(feature_key=self.adm.feature_key))              # as the handler calls it: passes
        with self.assertRaises(Refusal) as cm:
            call(types.SimpleNamespace(request_id=self.pkg.request_id, attempt_id=self.pkg.attempt_id, order_id="ORD-OTHER"), types.SimpleNamespace(feature_key=self.adm.feature_key))
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")
        with self.assertRaises(Refusal) as cm:
            call(handler_pkg, types.SimpleNamespace(feature_key=self.adm.feature_key, subject_key="0" * 64))
        self.assertEqual(cm.exception.code, "ACCEPTED_BY_OTHER_OPERATION")


if __name__ == "__main__":
    unittest.main()
