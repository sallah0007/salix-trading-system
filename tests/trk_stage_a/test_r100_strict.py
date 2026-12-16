"""R100 item 14 (S3; B14 B15 B21 TR-07/11/13; SIM; CODER_AUTHORED_EXECUTION; NOT a Tracker readiness claim).
FOUND on R99 (tools/evidence/r100_repro_before.txt 14a-14c): (a) `c.strict_integrated = True; c.require_ancestry_when_strict = True; c.consume(..., ancestry=lambda: s.get())` wrote (1,1): an UNFENCED callable passed the strict consumer (only the `StrictIntegrated` ENTRY refused it) and the composite still sealed it COMPLETE; (b) a standalone strict `lambda`/tuple wrote and read VERIFIED, with no strict issuance evidence in its request; (c) `k.run(); k.entry.anchor = None` left `current_use()['eligible']` True (the report did not apply the entry's own preconditions).
R100: the STRICT CONSUMER itself (not only the entry) requires the bound, versioned, authoritative source: a lambda, a tuple, a bare callable or no ancestry is a typed hold with ZERO writes whatever `require_ancestry_when_strict` or the provider type says; the standalone request now carries the strict ISSUANCE evidence (`integrated`: the independently CARRIED pin, the graph and every learned link issued) and a strict standalone reader refuses a record without it; `report()` / `current_use()` apply `StrictIntegrated._preconditions` (strict provider bound at construction, the carried anchor, the fenced source, complete integrated evidence). The optional (non-strict) routes are UNCHANGED and stay PARTIAL: a tuple still runs there and the composite cannot seal it.
NAMED LIMIT: a fenced source proves the source is versioned and in-process; the CONTENT of the authoritative evidence is a SIM fixture (no governed ancestry resolver is appointed)."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ancestry as AN, sim_composite as K, sim_integrated as SI, sim_ml_standalone as S
from .r91_world import world, go
from .test_r98_ancestry import expected, code
from .test_r98_integrated import mk
from . import test_r93_standalone as ST
def aug(strict=True, req=True):
    f, c = world(True); c.strict_integrated = strict; c.require_ancestry_when_strict = req; return f, c
class Consumer(unittest.TestCase):
    def test_1_the_strict_composition_consumer_refuses_every_unfenced_form_with_zero_writes_whatever_the_flag(self):
        for req in (True, False):
            f, c = aug(req=req); g, p = expected(c, "direct"); s = AN.AuthoritativeSource(g, p)
            forms = {"lambda_over_get": lambda: s.get(), "tuple": (g, p), "none": None, "bound_method_of_other": (lambda: (g, p))}
            for name, anc in forms.items():
                out = code(go, c, ancestry=anc); self.assertEqual(out, "SIM_ML_CONSUME_STRICT_REQUIRES_A_BOUND_FENCED_SOURCE_HELD", (req, name)); self.assertEqual(c.effects(), (0, 0), (req, name)); self.assertEqual(c._writes, 0)
            z = go(c, ancestry=s.get); self.assertEqual((z.blockers, c.effects(), c.read()["status"]), ((), (1, 1), "VERIFIED"), req)
    def test_2_the_strict_standalone_consumer_refuses_every_unfenced_form_and_writes_the_issuance_evidence_when_fenced(self):
        for name in ("lambda_over_get", "tuple", "none"):
            u = S.SimMlStandalone.new(); u.strict_integrated = True; g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); s = AN.AuthoritativeSource(g, p)
            anc = {"lambda_over_get": lambda: s.get(), "tuple": (g, p), "none": None}[name]
            self.assertEqual(code(u.consume, ancestry=anc), "SIM_MLSA_STRICT_REQUIRES_A_BOUND_FENCED_SOURCE_HELD", name); self.assertEqual((u._writes, u.read()["status"]), (0, "ABSENT"), name)
        u = S.SimMlStandalone.new(); u.strict_integrated = True; g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); s = AN.AuthoritativeSource(g, p)
        z = u.consume(ancestry=s.get); self.assertEqual((z["writes"], u.read()["status"]), (1, "VERIFIED")); rec = u._load(u._k(u.identity()[0]))
        self.assertTrue(AN.strict_evidence_ok(rec["request"]["ancestry"])); self.assertEqual(rec["request"]["ancestry"]["integrated"]["pin_origin"], "CARRIED")
    def test_3_a_strict_reader_refuses_a_record_written_without_the_strict_issuance_evidence(self):
        u = S.SimMlStandalone.new(); g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); z = u.consume(ancestry=(g, p)); self.assertEqual(z["writes"], 1)      # the OPTIONAL (non-strict) route: a tuple still works and is not strict
        self.assertEqual(u.read()["status"], "VERIFIED"); self.assertNotIn("integrated", u._load(u._k(u.identity()[0]))["request"]["ancestry"])
        u.strict_integrated = True; r = u.read(); self.assertEqual((r["status"], r["problems"]), ("INCONSISTENT", ["NO_STRICT_ENTRY_EVIDENCE"]))
    def test_4_the_optional_composition_route_is_unchanged_and_is_not_sealable_as_strict(self):
        f, c = aug(strict=False, req=False); g, p = expected(c, "direct"); z = go(c, ancestry=(g, p)); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)))
        self.assertFalse(AN.strict_evidence_ok(c._load(c._k(c.identity(c._issued())[0], "prepared"))["request"].get("ancestry")), "the optional route carries no strict evidence")
    def test_5_removal_control_without_the_requirement_the_r99_lambda_and_tuple_write(self):
        from stage_a.candidate_s3a import sim_ml_composition as M
        for form in ("lambda", "tuple"):
            f, c = aug(); g, p = expected(c, "direct"); s = AN.AuthoritativeSource(g, p); keep = M.SimFwMlConsume._take_fence; c._take_fence = lambda a: 1      # DELIBERATE BREAK: a constant token stands in for the fence (R99 behaviour: no requirement)
            z = go(c, ancestry=(lambda: s.get()) if form == "lambda" else (g, p)); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)), form + ": the R99 defect (unfenced strict write)")
class Entry(unittest.TestCase):
    def test_6_clearing_the_entry_anchor_after_a_run_is_not_current_eligible_and_a_run_is_held(self):
        f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); k.run(); self.assertTrue(k.current_use()["eligible"]); self.assertEqual(k.current_use()["entry"], "ELIGIBLE")
        k.entry.anchor = None; cu = k.current_use(); self.assertFalse(cu["eligible"]); self.assertEqual(cu["entry"], "HELD:SIM_INTEGRATED_PROVIDER_SUBSTITUTED_HELD", "the entry's carried anchor no longer is the one its provider was bound to")
        f3, c3, L3, v3, s3, e3 = mk(); k3 = K.Composite(f3, c3, L3, v3, s3.get); k3.run(); k3.entry.anchor = None; k3.entry._provider.anchor = None; self.assertEqual(k3.current_use()["entry"], "HELD:SIM_INTEGRATED_ANCHOR_MISSING_OR_FOREIGN_HELD")      # both cleared: the new anchor check
        f2, c2, L2, v2, s2, e2 = mk(); k2 = K.Composite(f2, c2, L2, v2, s2.get); k2.entry.anchor = None
        with self.assertRaises(Refusal) as cm: k2.run()
        self.assertEqual(cm.exception.code, "SIM_INTEGRATED_PROVIDER_SUBSTITUTED_HELD"); self.assertEqual(c2.effects(), (0, 0))
    def test_7_the_report_applies_the_entrys_own_preconditions_substituted_provider_and_an_unfenced_source(self):
        f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); k.run()
        k.entry._provider = type("P", (), {"__call__": lambda *a: None})()
        self.assertFalse(k.current_use()["eligible"]); self.assertIn("PROVIDER", k.current_use()["entry"])
        f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); k.run(); k.entry.src = (lambda: s.get()); cu = k.current_use(); self.assertFalse(cu["eligible"]); self.assertIn("NOT_FENCED", cu["entry"])
    def test_8_removal_control_without_the_entry_check_the_cleared_anchor_stays_eligible(self):
        keep = SI.StrictIntegrated._preconditions; SI.StrictIntegrated._preconditions = lambda self, rb: None
        try:
            f, c, L, v, s, e = mk(); k = K.Composite(f, c, L, v, s.get); k.run(); k.entry.anchor = None; self.assertTrue(k.current_use()["eligible"], "the R99 defect")
        finally: SI.StrictIntegrated._preconditions = keep
if __name__ == "__main__": unittest.main()
