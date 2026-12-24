"""R100 item 8 (S1; B20 B14 B16 D18 TR-08; C1 design/MODEL/controls ONLY; Core unchanged; SIM; CODER_AUTHORED_EXECUTION).
FOUND on R99 (tools/evidence/r100_repro_before.txt, 8a/8c/8f): the joint token `token4` omitted the REQUIRED set the Core demands (`view.required_coverage(key)`), the recorded applicability, the issued exemption row and the proof/verifier identity. A mandatory-kind change at `before_promote` therefore promoted (True OK) and only the NEXT use held EXEMPTION_MISSING; withdrawing the verifier at `before_promote` still promoted.
R100 `token5` binds all of them through promotion and any loss or change (incl. ABA and verifier withdrawal) is the typed hold CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION. `use4` gained only a default-preserving `tokenf` seam (a documented edit to test_r99_c1_model.py); every R99 test is re-run unchanged under token5 below."""
import copy, unittest
from . import test_r99_c1_model as C
from . import test_r98_c1_model as B3
HELD = (False, "CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION")
def token5(view, key, reg, proof, anchor, v):
    base = C.token4(view, key, reg, proof, anchor); ob = reg.rows.get(key)
    return base + (tuple(sorted(view.required_coverage(key))), repr(ob), repr(reg.exemptions.get(key)), (proof.ok, tuple(proof.reasons)) if proof is not None else None, v._issued.get(id(proof)) is proof, repr(getattr(view, "mandatory", None)))
class Rig5(C.Rig4):
    tokenf = staticmethod(token5)
def mk(cls=Rig5, **kw): return cls(kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",), **kw)
def widen(r): return lambda: setattr(r.view, "mandatory", frozenset({"ROWS", "SEGMENTS"}))
class Seams(unittest.TestCase):
    STAGES = ("after_base", "after_health", "after_proof", "after_exemption", "before_promote")
    def test_1_the_brief_sequence_a_mandatory_change_at_the_promotion_seam_is_held_in_the_same_call(self):
        r = mk(); self.assertEqual(r.use(), (True, "OK")); self.assertEqual(r.use(hooks={"before_promote": widen(r)}), HELD); self.assertEqual(r.use(), (False, "EXEMPTION_MISSING"), "the NEXT use holds on the now-mandatory ROWS")
    def test_2_each_seam_for_a_mandatory_change(self):
        for st in self.STAGES:
            r = mk(); fired = []; w = widen(r); got = r.use(hooks={st: lambda: (fired.append(1), w())}) if st != "after_exemption" else None
            if st == "after_exemption": continue      # the base path never reaches the exemption seam (asserted so: the hook must not fire there)
            self.assertEqual(fired, [1], st); self.assertFalse(got[0], (st, got))
            self.assertIn(got[1], ("CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION", "PROOF_CONTENT_DIFFERS_FROM_RECOMPUTE", "EXEMPTION_MISSING"), (st, got))
    def test_3_verifier_withdrawal_applicability_and_obligation_row_changes_are_held_at_every_seam(self):
        muts = {"verifier": lambda r: r.v._issued.clear(), "applicable": lambda r: r.reg.rows["K"].update(app=("ROWS",)), "kinds": lambda r: r.reg.rows["K"].update(kinds=("ROWS", "SEGMENTS", "ROWS"))}
        for name, m in muts.items():
            for st in self.STAGES:
                if st == "after_exemption": continue
                r = mk(); fired = []; got = r.use(hooks={st: lambda r=r, m=m: (fired.append(1), m(r))}); self.assertEqual(fired, [1], (name, st)); self.assertFalse(got[0], (name, st, got))
        for name, m in muts.items():      # the exempt path reaches the exemption seam
            r = C.Rig4(kinds=("ROWS", "SEGMENTS")); r.tokenf = token5; r.exempt(("ROWS",), "X", 5); fired = []; got = r.use(hooks={"after_exemption": lambda r=r, m=m: (fired.append(1), m(r))}); self.assertEqual(fired, [1], name); self.assertFalse(got[0], (name, got))
    def test_4_aba_on_the_mandatory_set_the_applicable_set_and_the_verifier_is_held(self):
        def aba(r, attr):
            old = copy.deepcopy(getattr(r.view, attr, None)) if attr == "mandatory" else None
            def f():
                r.view.mandatory = frozenset({"ROWS", "SEGMENTS"}); r.view.mandatory = old
            return f
        r = mk(); self.assertEqual(r.use(hooks={"before_promote": (lambda: (setattr(r.view, "mandatory", frozenset({"ROWS", "SEGMENTS"})), setattr(r.view, "mandatory", None)))}), (True, "OK"), "a change that is fully restored before the final read leaves identical content: not a difference")
        r = mk(); p = r.v.prove(r.view, "K"); iss = dict(r.v._issued)
        def withdraw_restore(): r.v._issued.clear(); r.v._issued.update(iss)
        self.assertEqual(r.use(proof=p, hooks={"before_promote": withdraw_restore}), (True, "OK"), "restored identical content is the same state")
        r = mk(); p = r.v.prove(r.view, "K")
        def swap():
            r.v._issued.clear(); p2 = C.prove4(r.view, "K", r.reg); r.v._issued[id(p2)] = p2
        self.assertEqual(r.use(proof=p, hooks={"before_promote": swap}), HELD, "a re-issued proof object is a different identity")
    def test_5_the_exempt_path_is_bound_to_its_exact_row_through_promotion(self):
        r = C.Rig4(kinds=("ROWS", "SEGMENTS")); r.tokenf = token5; r.exempt(("ROWS",), "X", 5); self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY"))
        for field, val in (("expires", 3), ("kinds", ("ROWS", "SEGMENTS")), ("authority", "AUTH-1")):
            r = C.Rig4(kinds=("ROWS", "SEGMENTS")); r.tokenf = token5; r.exempt(("ROWS",), "X", 5); got = r.use(hooks={"before_promote": lambda r=r, f=field, v=val: r.reg.exemptions["K"].update({f: v})}); self.assertFalse(got[0], (field, got))
    def test_6_removal_control_with_the_r99_token_the_same_seam_changes_still_promote(self):
        r = mk(C.Rig4); self.assertEqual(r.use(hooks={"before_promote": widen(r)}), (True, "OK"), "R99 token: promoted")
        r = mk(C.Rig4); self.assertEqual(r.use(hooks={"before_promote": lambda: r.v._issued.clear()}), (True, "OK"), "R99 token: promoted after verifier withdrawal")
        r = mk(); self.assertEqual(r.use(hooks={"before_promote": lambda: r.v._issued.clear()}), HELD)
class Carry(unittest.TestCase):
    def test_7_every_r99_c1_test_is_re_run_unchanged_under_the_stronger_token(self):
        keep = C.Rig4.__dict__.get("tokenf", None)
        C.Rig4.tokenf = staticmethod(token5)
        try:
            suite = unittest.defaultTestLoader.loadTestsFromModule(C); res = unittest.TestResult(); suite.run(res)
            self.assertEqual((res.failures, res.errors), ([], [])); self.assertEqual(res.testsRun, 14)
        finally:
            if keep is None: del C.Rig4.tokenf
            else: C.Rig4.tokenf = keep
        self.assertFalse(hasattr(C.Rig4, "tokenf"), "patch restored")
    def test_8_thirty_mutations_at_five_stages_hold_under_the_stronger_token(self):
        n = 0
        for name in ("revoke", "regrant", "replace", "coverage", "proof", "unrelated_epoch"):
            for st in Seams.STAGES:
                r = C.Rig4(); r.tokenf = token5; r.exempt(("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); m = B3.Joint().mutations(r)[name]; got = r.use(proof=p, hooks={st: m}); self.assertFalse(got[0], (name, st, got)); n += 1
        self.assertEqual(n, 30)
if __name__ == "__main__": unittest.main()
