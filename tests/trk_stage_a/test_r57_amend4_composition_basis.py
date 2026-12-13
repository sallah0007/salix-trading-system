"""R57 amendment 4, item 1: Composition publishes from ONE independently verified basis (package-derived admission, durable record, rebuilt safe intake report); the supplied outcome is read exactly once and is UNTRUSTED metadata, never carried through as evidence. Real Core, journal, status path and Gateway are observed. Isolated SIMULATION; nothing here authorizes anything."""
import copy, types, unittest
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker.quant_intake_adapter import admit
from .fixtures import package, SIM_CONF, momentum_manifest, IDENTITY_FIELDS
from .test_r29_intake_order import issue, br, rec
from .test_r37_sim_publication_path import supplied
from .test_r38_composition import comp, AP

class Flip:
    """An outcome whose chosen attribute answers with `first` once and `later` on every further read (the Manager's witness shape)."""
    def __init__(self, base, attr, first, later): self._b, self._a, self._f, self._l, self._n = base, attr, first, later, 0
    def __getattr__(self, name):
        if name == self._a:
            self._n += 1; return self._f if self._n == 1 else self._l
        return getattr(self._b, name)

class Basis(unittest.TestCase):
    def setUp(self):
        self.rig, self.p0, self.fk0, self.c, self.co, self.path = comp()
        self.p1, self.fk1 = self.mk("1", 3, 1); self.p2, self.fk2 = self.mk("2", 4, 2)
        self.o1 = self.rig.pipe.run(self.p1); self.o2 = self.rig.pipe.run(self.p2)
        self.assertEqual((self.o1.accepted.kind, self.o2.accepted.kind, self.fk1.feature_version, self.fk2.feature_version), ("CANONICAL_ACCEPTED", "CANONICAL_ACCEPTED", "1", "2"))
        self.assertEqual(self.fk1.namespace(), self.fk2.namespace())
    def mk(self, version, window, n):
        oid = OA.order_id_for("cand-%d" % n)
        p = package(momentum_manifest(version=version, window=window), identity_fields=dict(IDENTITY_FIELDS, parameters={"lookback_bars": window}), request_id="REQ-%d" % n, attempt_id="ATT-%d" % n, order_id=oid)
        a = admit(p, accepted_fit_generations=self.rig.fits, conformance=SIM_CONF); issue(self.rig.claims, rec(CANDIDATE_IDENTITY="cand-%d" % n), subject_key=a.subject_key); abs_(self.rig.claims, oid, br(CANDIDATE_IDENTITY="cand-%d" % n)); return p, a.feature_key
    def state(self): return (self.c._j.head().seq, tuple(sorted(self.c._replay()["health"])), self.path._sj.head().seq, self.rig.journals.journal(self.fk1.namespace()).head().seq)
    def pub(self, pkg, fn, seq=1): return self.co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=seq, now=10, max_age=50, l2_applicability=AP, accept_fn=fn)
    def assert_v1_only(self, r, why):
        self.assertEqual(r.status, "PUBLISHED_SIMULATION", (why, r.steps)); self.assertEqual(r.feature_key.feature_version, "1", why); self.assertEqual(r.outcome.admission.feature_key.feature_version, "1", why)
        self.assertEqual(r.outcome.accepted.body()["feature_version"], "1", why); self.assertEqual(self.state()[1], (self.fk1.key(),), why); self.assertEqual(r.published_rows, 1, why); self.assertIsNotNone(self.co.gateway, why)
        self.assertEqual((r.outcome.accepted.seq, r.outcome.accepted.record_hash), (self.o1.accepted.seq, self.o1.accepted.record_hash), why)          # the returned receipt is the real v1 record
        self.assertFalse(r.outcome.untrusted, why); self.assertTrue(r.untrusted_supplied is not None, why)
    def assert_nothing(self, r, before, why):
        self.assertEqual(r.status, "ACCEPTED_RECORD_NOT_BOUND", (why, r.steps)); self.assertEqual(self.state(), before, why); self.assertIsNone(self.co.gateway, why)
    def test_stable_v1_publishes_and_whole_v2_is_refused(self):
        before = self.state(); self.assert_nothing(self.pub(self.p1, lambda p: self.o2), before, "whole v2 outcome with the v1 package")
        r = self.pub(self.p1, lambda p: self.o1); self.assert_v1_only(r, "stable v1")
    def test_an_admission_that_changes_between_reads_never_publishes_v2(self):
        o = Flip(self.o1, "admission", self.o1.admission, self.o2.admission); r = self.pub(self.p1, lambda p: o); self.assert_v1_only(r, "admission flips v1 -> v2 after the first read")
        before = self.state(); o = Flip(self.o1, "admission", self.o2.admission, self.o1.admission); self.setUp(); before = self.state(); r = self.pub(self.p1, lambda p: Flip(self.o1, "admission", self.o2.admission, self.o1.admission)); self.assert_nothing(r, before, "first read is v2")
    def test_every_other_attribute_that_changes_between_reads_is_read_once(self):
        v2 = self.o2
        for attr, first, later in (("accepted", self.o1.accepted, v2.accepted), ("verification", self.o1.verification, v2.verification), ("certification", self.o1.certification, v2.certification), ("report", self.o1.report, v2.report), ("stage", "X", "Y")):
            with self.subTest(attr=attr):
                self.setUp(); r = self.pub(self.p1, lambda p, a=attr, f=first, l=later: Flip(self.o1, a, f, l)); self.assert_v1_only(r, attr)
    def test_a_property_that_raises_on_the_second_read_is_never_reached(self):
        class Boom:
            n = 0
            accepted = property(lambda s: s._o.accepted); stage = "X"; verification = property(lambda s: s._o.verification); certification = property(lambda s: s._o.certification); report = property(lambda s: s._o.report)
            def __init__(s, o): s._o = o
            @property
            def admission(s):
                Boom.n += 1
                if Boom.n > 1: raise RuntimeError("second read")
                return s._o.admission
        r = self.pub(self.p1, lambda p: Boom(self.o1)); self.assert_v1_only(r, "single read"); self.assertEqual(Boom.n, 1)
    def test_an_unreadable_outcome_is_refused_not_raised(self):
        class Bad:
            @property
            def accepted(s): raise RuntimeError("boom")
        before = self.state(); self.assert_nothing(self.pub(self.p1, lambda p: Bad()), before, "unreadable")

class Evidence(unittest.TestCase):
    setUp = Basis.setUp; mk = Basis.mk; state = Basis.state; pub = Basis.pub; assert_nothing = Basis.assert_nothing; assert_v1_only = Basis.assert_v1_only
    def test_a_report_whose_content_was_changed_but_hash_kept_is_never_carried_through(self):
        rep = copy.deepcopy(self.o1.report); self.assertIn("INTAKE_VERDICT", rep); before = self.state()
        for field, val in (("INTAKE_VERDICT", "REJECT_FAIL_CLOSED"), ("IDENTITY_DECISION", "OTHER"), ("SAFE_INTAKE_REPORT_ID", "TSIR:forged")):
            with self.subTest(field=field):
                bad = dict(rep, **{field: val}); self.assertEqual(bad["FINAL_REPORT_HASH"], rep["FINAL_REPORT_HASH"])
                r = self.pub(self.p1, lambda p, b=bad: types.SimpleNamespace(accepted=self.o1.accepted, admission=self.o1.admission, rh=self.o1.verification.result_hash, certification=self.o1.certification, report=b, stage="X")); self.assert_nothing(r, before, field)
                self.assertEqual(r.steps[-1][2], "OUTCOME_REPORT_NOT_THE_REBUILT_REPORT")
    def test_contradictory_verification_or_certification_status_is_refused(self):
        before = self.state(); v, c = self.o1.verification, self.o1.certification
        for name, kw in (("verification FAIL", dict(verification=types.SimpleNamespace(result_hash=v.result_hash, status="FAIL"), certification=c)), ("verification other hash", dict(verification=types.SimpleNamespace(result_hash="0" * 64, status="PASS"), certification=c)),
                         ("certification not certified", dict(verification=v, certification=types.SimpleNamespace(cert_hash=c.cert_hash, status="REJECTED"))), ("report malformed type", dict(verification=v, certification=c, report="x"))):
            with self.subTest(case=name):
                r = self.pub(self.p1, lambda p, k=kw: types.SimpleNamespace(accepted=self.o1.accepted, admission=self.o1.admission, stage="X", report=k.pop("report", self.o1.report) if False else self.o1.report, **{a: b for a, b in k.items() if a != "report"}) if "report" not in k else types.SimpleNamespace(accepted=self.o1.accepted, admission=self.o1.admission, stage="X", verification=k["verification"], certification=k["certification"], report=k["report"]))
                self.assert_nothing(r, before, name)
    def test_returned_evidence_is_the_independent_one_and_untrusted_metadata_is_separate(self):
        extra = types.SimpleNamespace(accepted=self.o1.accepted, admission=self.o1.admission, rh=self.o1.verification.result_hash, certification=self.o1.certification, report=self.o1.report, stage="X", note="caller metadata")
        r = self.pub(self.p1, lambda p: extra); self.assert_v1_only(r, "valid supplied outcome"); self.assertIs(r.untrusted_supplied, extra); self.assertFalse(hasattr(r.outcome, "note")); self.assertEqual(r.outcome.report, self.o1.report); self.assertEqual(r.outcome.source, "DERIVED_FROM_PACKAGE_AND_DURABLE_EVIDENCE")
    def test_legitimate_normal_path_and_exact_replay_are_unchanged(self):
        r = self.co.accept_and_publish(self.p1, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP); self.assertEqual(r.status, "PUBLISHED_SIMULATION"); self.assertEqual(r.feature_key.feature_version, "1")
        r2 = self.co.accept_and_publish(self.p1, supplied(), "SIM_CUR", sequence=2, now=10, max_age=50, l2_applicability=AP); self.assertEqual((r2.outcome.accepted.seq, r2.outcome.accepted.record_hash), (r.outcome.accepted.seq, r.outcome.accepted.record_hash))
if __name__ == "__main__": unittest.main()
