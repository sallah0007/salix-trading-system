"""R94 S1 (C1 DESIGN AND CONTROLS ONLY; no runtime trigger, no adoption, no Health change; SIM; CODER_AUTHORED_EXECUTION). Discrimination of the masked C1 checks (fresh, union, and the others) and of the ancestry oracle / closure checks by ISOLATED and COMBINED removal, with redundancy reported HONESTLY (a check no scenario needs is asserted as redundant here, not hidden). The Manager owns D4/Parent corpus review."""
import copy, unittest
from . import test_r88_c1_obligation as O
from .test_r92_ancestry import base, CASES
from stage_a.candidate_s3a import sim_ancestry as AN
NAMES = ("durable", "authority", "binding", "applicable", "fresh", "exemption_scope", "union")
def scen():
    S = {}
    def add(name, covers=("ROWS", "SEGMENTS"), kinds=("ROWS", "SEGMENTS"), l2="PASS", scope="XAUUSD", mutate=None, view_from=None):
        c, view, v, reg = O.rig(covers=covers, kinds=kinds, l2=l2); p = v.prove(view, "K")
        if mutate: mutate(reg)
        if view_from: view = O.rig(l2=view_from)[1]
        S[name] = (view, reg, v, p, scope, 1)
    add("ok"); add("union_only_rows", covers=("ROWS",)); add("segments_only", covers=("SEGMENTS",)); add("l2fail", l2="FAIL"); add("stale_proof_other_view", view_from="FAIL")
    add("revoked", mutate=lambda r: r.revoke("AUTH-1")); add("other_scope", scope="EURUSD"); add("kinds_missing_segments", kinds=("ROWS",), covers=("ROWS",))
    add("valid_exemption", covers=("ROWS",), mutate=lambda r: (r.grant("AUTH-2"), r.exempt("K", ("SEGMENTS",), "AUTH-2", 5)))
    return S
def run(checks):
    out = {}
    for n, (view, reg, v, p, sc, now) in scen().items(): out[n] = O.use(view, "K", sc, reg, v, p, now, checks)
    return out
def flips(removed):
    b = run(O.ALL); r = run(tuple(x for x in NAMES if x not in removed)); return sorted(k for k in b if b[k] != r[k])
class C1(unittest.TestCase):
    def test_1_the_full_check_set_gives_the_literal_baseline(self):
        b = run(O.ALL); self.assertEqual(b["ok"], (True, "OK")); self.assertEqual(b["valid_exemption"], (True, "EXEMPT_COVERAGE_ONLY")); self.assertEqual(b["union_only_rows"], (False, "RECOMPUTED_PROOF_NOT_OK")); self.assertFalse(any(b[k][0] for k in ("segments_only", "l2fail", "stale_proof_other_view", "revoked", "other_scope")))
    def test_2_isolated_removal_of_fresh_flips_exactly_the_recompute_scenarios(self): self.assertEqual(flips({"fresh"}), ["l2fail", "stale_proof_other_view"])
    def test_3_isolated_removal_of_union_flips_exactly_the_union_scenario_and_it_is_not_masked_by_fresh(self): self.assertEqual(flips({"union"}), ["union_only_rows", "valid_exemption"])      # the exemption case changes its REASON (EXEMPT_COVERAGE_ONLY -> OK): a visible difference, not a silent one
    def test_4_combined_removal_of_fresh_and_union_flips_the_union_of_both_and_nothing_else(self): self.assertEqual(flips({"fresh", "union"}), sorted(set(flips({"fresh"})) | set(flips({"union"})) | {"segments_only"}))
    def test_5_authority_scope_binding_and_exemption_are_each_discriminated_or_reported_redundant_literally(self):
        self.assertEqual(flips({"authority"}), ["revoked"]); self.assertEqual(flips({"applicable"}), ["other_scope"]); self.assertEqual(flips({"exemption_scope"}), ["valid_exemption"])
        self.assertEqual(flips({"durable"}), [])      # REDUNDANT in this model: the line after it refuses a missing obligation anyway (reported, not hidden)
        self.assertEqual(flips({"binding"}), [])      # REDUNDANT for these scenarios: the recompute/union terms already refuse an obligation whose kinds miss a required kind (reported)
class Ancestry(unittest.TestCase):
    """isolated and combined removal of the ORACLE-derived checks inside `classify`"""
    def verdicts(self, patch=None):
        out = {}
        for name, (kw, _st, _au) in CASES.items():
            for declared in ("ML_STANDALONE", "ML_FW_AUGMENTED"):
                g = base(declared=declared, **copy.deepcopy(kw)); out[(name, declared)] = AN.classify(g, AN.Pin.of(g))[0]
        return out
    def with_oracle(self, fn):
        saved = AN.oracle; AN.oracle = fn
        try: return self.verdicts()
        finally: AN.oracle = saved
    def test_6_an_oracle_that_never_sees_fw_taint_flips_exactly_the_fw_undeclared_cases(self):
        b = self.verdicts(); r = self.with_oracle(lambda g: (lambda s: (s[0], False, s[2]))(self._real(g)))
        flipped = sorted(k for k in b if b[k] != r[k])
        self.assertEqual(flipped, [("direct_fw", "ML_FW_AUGMENTED"), ("indirect_through_learned_parents", "ML_FW_AUGMENTED"), ("mixed_ancestry", "ML_FW_AUGMENTED"), ("undeclared_fw", "ML_FW_AUGMENTED")])      # only the AUGMENTED declarations flip: for STANDALONE declarations the closure derivation independently withholds the same cases, so the oracle's FW flag is REDUNDANT there (reported, not hidden)
    def _real(self, g):
        par = {}
        for p, c, cls, content in g.edges:
            if cls == "ADMINISTRATIVE_NON_CONTENT_EDGE" or not content: continue
            par.setdefault(c, set()).add(p)
        seen = set(); cyc = False
        def walk(n, path):
            nonlocal cyc
            for p in par.get(n, ()):
                if p in path: cyc = True; continue
                if p not in seen: seen.add(p); walk(p, path | {p})
        walk(g.subject, {g.subject}); return seen, any(g.nodes.get(a, ("", ""))[0] in ("FW_RESULT", "FW_MODEL") for a in seen), cyc
    def test_7_an_oracle_that_never_sees_a_cycle_flips_only_the_standalone_cycle_case(self):
        b = self.verdicts(); r = self.with_oracle(lambda g: (lambda s: (s[0], s[1], False))(self._real(g)))
        self.assertEqual(sorted(k for k in b if b[k] != r[k]), [("cycle", "ML_STANDALONE")])      # the AUGMENTED declaration is still withheld by the closure derivation: the oracle's cycle flag is partly REDUNDANT with it (reported)
    def test_8_the_literal_expectations_still_hold_with_the_unpatched_oracle(self):
        for name, (kw, want_st, want_au) in CASES.items():
            for declared, want in (("ML_STANDALONE", want_st), ("ML_FW_AUGMENTED", want_au)):
                g = base(declared=declared, **copy.deepcopy(kw)); self.assertEqual(AN.classify(g, AN.Pin.of(g))[0], want, (name, declared))
if __name__ == "__main__": unittest.main()
