"""R87 C1 (DESIGN AND TEST ONLY: no runtime trigger, no exemption, no C1 adoption, no Health change; SIM; CODER_AUTHORED_EXECUTION). The R85 recompute model is exercised on the REAL core of each of the FOUR strict routes of `test_r82_c1_model` (legacy/typed x historical/twin). CORRECTION of my R86 claim 'a real PASS/PASS stays HELD COVERAGE_INCOMPLETE because covers has no real source': WRONG. `TrackerCore.record_verification` snapshots and persists `covers` when supplied (tracker_core.py 476-485), and row maintenance passes ROWS (and possibly SEGMENTS); coverage is read from the real record. COVERAGE and INDEPENDENCE are separate questions: a covered, PASS/PASS record can still be CALLER_ASSERTED."""
import unittest
from . import test_r82_c1_model as M82, test_r83_c1_preuse as P, test_r85_c1_recompute as R85, test_r86_c1_real_core as R86
class Real:
    """the real-core row: the model proof is RECOMPUTED over a rebuilt snapshot of the real durable journal (one immutable snapshot for every check), then the OBSERVED delivery of the strict route"""
    def row(self, label, c, k, n):
        v = R85.Verifier(); p = v.prove(c, k); s = R85.use_recomputed(c, k, p, v, factory=R86.rebuilt); h = c._replay()["health"].get(k) or {}
        observed = self.held(n); req, cov, pend, l1, l2 = self.state(c, k)
        self.record[label] = dict(model_allowed=s, reasons=p.reasons, covers=tuple(sorted(h.get("covers") or ())), l2=h.get("l2"), evidence_class=h.get("evidence_class"), held=observed)
        return label, observed, M82.c1b_holds(req, cov, pend, l1, l2), (sorted(req), sorted(cov), pend, l1, l2)
S0, S7, S2, S5, S6 = M82.LABELS[0], M82.LABELS[1], M82.LABELS[3], M82.LABELS[6], M82.LABELS[7]
class Checks:
    def test_real_core_rows_pin_the_model_verdict_the_observed_delivery_and_the_coverage_read_from_the_real_record(self):
        rows = self.table(); r = self.record
        self.assertEqual(sorted(l for l, a, m, _ in rows if a != m), sorted((S0, S2, S7)))                                             # EXACTLY three divergences on every route
        for l in (S0, S7, S2):
            self.assertEqual(r[l]["model_allowed"], (False, "RECOMPUTED_PROOF_NOT_OK")); self.assertEqual(r[l]["reasons"], ("COVERAGE_INCOMPLETE",)); self.assertFalse(r[l]["held"], l)      # the model refuses, FW/ML are DELIVERED
            self.assertEqual(r[l]["covers"], ("SEGMENTS",), l)                                                                         # coverage READ from the real record: SEGMENTS only
        for l in (S5, S6): self.assertEqual(r[l]["covers"], ("ROWS", "SEGMENTS"), l)                                                   # ROWS and SEGMENTS after maintenance
        self.assertEqual(r[S0]["evidence_class"], "CALLER_ASSERTED")                                                                    # coverage and independence are separate: covered PASS records are still CALLER_ASSERTED
    def test_the_model_never_allows_what_the_real_record_does_not_prove_and_agrees_where_it_does(self):
        self.table()
        for l, v in self.record.items():
            if v["model_allowed"][0]: self.assertEqual((v["covers"], v["l2"]), (("ROWS", "SEGMENTS"), "PASS"), l)
class Hist(Checks):
    def test_historical_routes_fail_l2_after_maintenance_and_the_unrelated_scope_is_held_by_its_own_failure(self):
        self.table()
        for l in (S5, S6): self.assertEqual((self.record[l]["l2"], self.record[l]["reasons"], self.record[l]["model_allowed"][0], self.record[l]["held"]), ("FAIL", ("L2_NOT_PASS",), False, True), l)
class Twin(Checks):
    def test_twin_routes_pass_after_maintenance_with_a_caller_asserted_l2_and_the_model_allows_it(self):
        self.table()
        for l in (S5, S6): self.assertEqual((self.record[l]["l2"], self.record[l]["model_allowed"], self.record[l]["held"], self.record[l]["evidence_class"]), ("PASS", (True, "OK"), False, "CALLER_ASSERTED"), l)
def _mk(nm, kind):
    cls = type(nm + "Real", (kind, Real, getattr(M82, nm)), {}); cls.record = {}
    for n in [n for n in dir(getattr(M82, nm)) if n.startswith("test_") and n not in dir(M82.M)]: setattr(cls, n, None)
    return cls
C1LegacyHistReal = _mk("C1LegacyHist", Hist); C1TypedHistReal = _mk("C1TypedHist", Hist); C1LegacyTwinReal = _mk("C1LegacyTwin", Twin); C1TypedTwinReal = _mk("C1TypedTwin", Twin)
for _c in (C1LegacyHistReal, C1TypedHistReal, C1LegacyTwinReal, C1TypedTwinReal):
    for _n in ("test_3_c1b_model_over_the_actual_state_pins_the_exact_divergences",): setattr(_c, _n, None)
del _c, _n
class Recompute(unittest.TestCase):
    """one immutable snapshot, supersession, ownership, tampering and unrelated scope, each over the REAL core (R86 file keeps the stale-writer and restart controls)"""
    def test_forged_and_superseded_proofs_are_refused_over_a_real_core(self):
        c = R86.real(); view = R86.RealView(c); v = R85.Verifier(); p = v.prove(view, "K"); fac = lambda x: R86.RealView(R86.rebuilt(x.core), x._covers)
        self.assertEqual(R85.use_recomputed(view, "K", p, v, factory=fac), (True, "OK"))
        self.assertEqual(R85.use_recomputed(view, "K", P.Proof("K", True, (), view._j.head()), v, factory=fac), (False, "PROOF_NOT_ISSUED_BY_VERIFIER"))
        self.assertEqual(R85.use_recomputed(view, "OTHER", p, v, factory=fac), (False, "PROOF_FOR_ANOTHER_KEY"))
        R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)
        self.assertFalse(R85.use_recomputed(view, "K", p, v, factory=fac)[0])
    def test_the_snapshot_is_taken_once_per_use(self):
        c = R86.real(); view = R86.RealView(c); v = R85.Verifier(); p = v.prove(view, "K"); n = []
        def fac(x): n.append(1); return R86.RealView(R86.rebuilt(x.core), x._covers)
        R85.use_recomputed(view, "K", p, v, factory=fac); self.assertEqual(len(n), 1)
if __name__ == "__main__": unittest.main()
