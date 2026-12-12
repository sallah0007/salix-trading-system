"""R57 engineering item 1: actual replay and receipt callers. Isolated SIMULATION / candidate tests; nothing here qualifies or authorizes anything."""
import copy, os, tempfile, types, unittest
from stage_a.errors import Refusal
from stage_a.ops import workers as W
from stage_a.ops.process_supervisor import ProcessSupervisor
from stage_a.ops.separated_caller import SeparatedAcceptor
from stage_a.storage.file_object_store import FileObjectStore
from stage_a.storage.authority_class import approve_test_adapter
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker import composition as CO, sim_publication_path as SP
from stage_a.tracker.accepted_binding import bind_accepted
from stage_a.tracker.quant_intake_adapter import admit
from .fixtures import Rig, package, SIM_CONF, momentum_manifest, IDENTITY_FIELDS, ANCHOR
from .test_r29_intake_order import issue, br, rec
from .test_r25_scheduler import core
from .test_r37_sim_publication_path import SPEC, supplied
from .test_r38_composition import _g, AP, RES, comp
from .test_r40_separated_handlers import HS
approve_test_adapter(FileObjectStore)

class R38Replay(unittest.TestCase):
    def test_second_accept_and_publish_of_the_same_package_returns_the_exact_accepted_record_and_adds_no_acceptance(self):
        rig, pkg, fk, c, co, path = comp(); j = rig.journals.journal(fk.namespace())
        r1 = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        before = [(x.seq, x.record_hash, x.kind) for x in j.read_from(1)]
        r2 = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=2, now=10, max_age=50, l2_applicability=AP)
        self.assertEqual((r1.status, r2.status), ("PUBLISHED_SIMULATION", "PUBLISHED_SIMULATION"))
        self.assertEqual([(x.seq, x.record_hash, x.kind) for x in j.read_from(1)], before)                         # zero extra acceptance append
        self.assertEqual((r2.outcome.accepted.kind, r2.outcome.accepted.seq, r2.outcome.accepted.record_hash), (r1.outcome.accepted.kind, r1.outcome.accepted.seq, r1.outcome.accepted.record_hash))
        self.assertIs(type(r2.outcome.accepted), type(j.read_from(1)[0]))                                           # the real journal record, not a synthetic view

class Binding(unittest.TestCase):
    def _journal(self):
        rig, pkg, fk, c, co, path = comp(); co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        j = rig.journals.journal(fk.namespace()); rec_ = [x for x in j.read_from(1) if x.kind == "CANONICAL_ACCEPTED"][0]; return rig, pkg, fk, j, rec_
    def test_exact_binding_returns_the_one_record(self):
        rig, pkg, fk, j, r = self._journal(); b = r.body()
        got, _ = bind_accepted(j, feature_key=fk, manifest_hash=b["manifest_hash"], attempt_id=pkg.attempt_id, claimed=r, expect=dict(verification_hash=b["verification_hash"]))
        self.assertEqual((got.seq, got.record_hash), (r.seq, r.record_hash))
    def test_wrong_missing_and_ambiguous_are_distinct_typed_refusals(self):
        rig, pkg, fk, j, r = self._journal(); b = r.body(); ok = dict(feature_key=fk, manifest_hash=b["manifest_hash"], attempt_id=pkg.attempt_id)
        def code(**kw):
            try: bind_accepted(j, **dict(ok, **kw))
            except Refusal as e: return e.code
        self.assertEqual(code(attempt_id="ATT-OTHER"), "ACCEPTED_RECORD_BINDING_MISMATCH")
        self.assertEqual(code(manifest_hash="0" * 64), "ACCEPTED_RECORD_BINDING_MISMATCH")
        self.assertEqual(code(expect=dict(verification_hash="f" * 64)), "ACCEPTED_RECORD_BINDING_MISMATCH")
        self.assertEqual(code(claimed=types.SimpleNamespace(seq=r.seq + 1, record_hash=r.record_hash, kind="CANONICAL_ACCEPTED")), "ACCEPTED_RECORD_IS_NOT_THE_CLAIMED_ONE")
        empty = types.SimpleNamespace(read_from=lambda n: [])
        with self.assertRaises(Refusal) as x: bind_accepted(empty, **ok)
        self.assertEqual(x.exception.code, "ACCEPTED_RECORD_MISSING")
        two = types.SimpleNamespace(read_from=lambda n: [r, r])
        with self.assertRaises(Refusal) as x: bind_accepted(two, **ok)
        self.assertEqual(x.exception.code, "ACCEPTED_RECORD_AMBIGUOUS")
    def test_composition_guard_refuses_a_foreign_outcome_before_any_effect(self):
        rig, pkg, fk, c, co, path = comp(); co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP)
        j = rig.journals.journal(fk.namespace()); real = [x for x in j.read_from(1) if x.kind == "CANONICAL_ACCEPTED"][0]; heads = (j.head().seq, path._sj.head().seq)
        out = co._p.run(pkg) if False else None
        for tweak, why in ((dict(seq=real.seq + 1), "other seq"), (dict(record_hash="x" * 64), "other hash")):
            fake = types.SimpleNamespace(kind="CANONICAL_ACCEPTED", seq=tweak.get("seq", real.seq), record_hash=tweak.get("record_hash", real.record_hash))
            adm = admit(pkg, accepted_fit_generations=rig.fits, conformance=SIM_CONF)
            r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=5, now=10, max_age=50, l2_applicability=AP, accept_fn=lambda p: types.SimpleNamespace(accepted=fake, admission=adm, stage="X"))
            self.assertEqual(r.status, "ACCEPTED_RECORD_NOT_BOUND", why); self.assertEqual((j.head().seq, path._sj.head().seq), heads)       # no publication, no append

class R41Callers(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.root = os.path.join(self.d.name, "store"); os.environ["SALIX_SEP_ROOT"] = self.root
        self.rig = Rig(store=FileObjectStore(self.root)); self.c = core(); self.sups = []
    def tearDown(self):
        for s in self.sups: s.close()
        os.environ.pop("SALIX_SEP_ROOT", None); self.d.cleanup()
    def acc(self, pkg, q=None, sup=None):
        q = q or W.JobQueue(); sup = sup or ProcessSupervisor(q, HS, reply_timeout=60, max_attempts=1); self.sups.append(sup)         # FRESH queue and real child processes over ONE store
        return SeparatedAcceptor(sup, q, self.rig.store, self.rig.journals, self.rig.claims, ANCHOR, lambda p: admit(p, accepted_fit_generations=self.rig.fits, conformance=SIM_CONF), reacquire_claims=lambda: self.rig.claims._j.acquire_epoch())(pkg)
    def pkg(self, version, window, n):
        oid = OA.order_id_for("cand-%d" % n); p = package(momentum_manifest(version=version, window=window), identity_fields=dict(IDENTITY_FIELDS, parameters={"lookback_bars": window}), request_id="REQ-%d" % n, attempt_id="ATT-%d" % n, order_id=oid)
        a = admit(p, accepted_fit_generations=self.rig.fits, conformance=SIM_CONF); issue(self.rig.claims, rec(CANDIDATE_IDENTITY="cand-%d" % n), subject_key=a.subject_key); abs_(self.rig.claims, oid, br(CANDIDATE_IDENTITY="cand-%d" % n)); return p, a.feature_key
    def accepted(self, fk): return [x for x in self.rig.journals.journal(fk.namespace()).read_from(1) if x.kind == "CANONICAL_ACCEPTED"]
    def test_v1_then_v2_then_v1_replay_returns_v1s_own_record_not_the_last_record(self):
        p1, fk1 = self.pkg("1", 3, 1); p2, fk2 = self.pkg("2", 4, 2)
        o1 = self.acc(p1); o2 = self.acc(p2); self.assertEqual((o1.stage, o2.stage), ("SEPARATED_ACCEPTED", "SEPARATED_ACCEPTED"))
        before = [(x.seq, x.record_hash) for x in self.accepted(fk1)]; self.assertEqual(len(before), 2)
        o3 = self.acc(p1)                                                                               # cold replay: new queue, new child processes
        self.assertEqual(o3.stage, "SEPARATED_ACCEPTED"); self.assertEqual((o3.accepted.seq, o3.accepted.record_hash), (o1.accepted.seq, o1.accepted.record_hash))
        self.assertEqual(o3.accepted.body()["verification_hash"], o1.accepted.body()["verification_hash"]); self.assertNotEqual(o3.accepted.seq, o2.accepted.seq)
        self.assertEqual([(x.seq, x.record_hash) for x in self.accepted(fk1)], before)                   # no repeat effect
    def test_extra_same_manifest_materialize_job_does_not_cause_a_false_refusal(self):
        p1, fk1 = self.pkg("1", 3, 1); q = W.JobQueue(); sup = ProcessSupervisor(q, HS, reply_timeout=60, max_attempts=1); mh = None
        from stage_a.composer.expression.canonical_encoding import encode_manifest
        from stage_a.tracker.verification.independent_hashing import manifest_digest
        mh = manifest_digest(encode_manifest(admit(p1, accepted_fit_generations=self.rig.fits, conformance=SIM_CONF).manifest))
        q.submit(W.Job("extra0", "tracker.materialize", "idem-extra0", (("manifest", mh),)))          # an unrelated job over the same manifest, queued before the operation's own jobs
        o = self.acc(p1, q, sup); self.assertEqual(o.stage, "SEPARATED_ACCEPTED"); self.assertEqual(len(self.accepted(fk1)), 1)
    def test_warm_retry_with_an_empty_queue_returns_the_durable_acceptance(self):
        p1, fk1 = self.pkg("1", 3, 1); o1 = self.acc(p1); q = W.JobQueue(); sup = ProcessSupervisor(q, HS, reply_timeout=60, max_attempts=1)
        o2 = self.acc(p1, q, sup); self.assertEqual((o2.stage, o2.accepted.seq), ("SEPARATED_ACCEPTED", o1.accepted.seq)); self.assertEqual(len(self.accepted(fk1)), 1)
    def test_unrelated_done_results_never_make_a_failed_own_job_succeed(self):
        p1, fk1 = self.pkg("1", 3, 1); calls = []
        class Fake:                                                                                        # three unrelated DONE results, none of them this operation's own job
            def run_until_idle(self, limit): return [("idem-unrelated-%d" % i, "DONE") for i in range(3)]
        q = types.SimpleNamespace(submit=lambda j: calls.append(j.idempotency_key))
        o = SeparatedAcceptor(Fake(), q, self.rig.store, self.rig.journals, self.rig.claims, ANCHOR, lambda p: admit(p, accepted_fit_generations=self.rig.fits, conformance=SIM_CONF), reacquire_claims=lambda: self.rig.claims._j.acquire_epoch())(p1)
        self.assertIsNone(o.accepted); self.assertTrue(o.stage.startswith("SEP_CALLER_JOB_NOT_DONE:")); self.assertEqual(len(self.accepted(fk1)), 0)
    def test_composition_refuses_v2_receipt_offered_for_v1_before_any_effect(self):
        p1, fk1 = self.pkg("1", 3, 1); p2, fk2 = self.pkg("2", 4, 2); self.acc(p1); o2 = self.acc(p2)
        a1 = admit(p1, accepted_fit_generations=self.rig.fits, conformance=SIM_CONF); sj = ObjectStoreJournal(self.rig.store, "SIMPUB-R57", "w"); sj.acquire_epoch()
        path = SP.SimulationPublicationPath(self.rig.store, self.rig.journals.journal(fk1.namespace()), sj, SPEC)
        co = CO.Composition(pipeline=self.rig.pipe, journals=self.rig.journals, store=self.rig.store, core=self.c, path=path, gateway_factory=lambda proj: _g(proj, self.c), l2_scope_resolver=RES)
        r = co.accept_and_publish(p1, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=lambda p: types.SimpleNamespace(accepted=o2.accepted, admission=a1, stage="SEPARATED_ACCEPTED", rh=o2.rh))
        self.assertEqual(r.status, "ACCEPTED_RECORD_NOT_BOUND"); self.assertEqual(sj.head().seq, 0)
if __name__ == "__main__": unittest.main()
