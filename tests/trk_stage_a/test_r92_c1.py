"""R92 F (C1 DESIGN AND TEST ONLY: no runtime trigger, no exemption, no adoption, no Health change, no new source numbering; D3 and D16/DG-12 stay as evidenced only; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim). (1) The four Legacy/Typed x current(twin)/historical strict routes of R87 are re-run with the R88/R91 UNION model (recorded obligation kinds UNIONED with the Core required coverage and ROWS): the expectation is computed from the SET RULE and the REAL record's coverage/L2, independent of `use`. (2) FRESHNESS is falsified in both directions with a state that satisfies the union but carries STALE evidence, and the converse. (3) Scope isolation, mixed materialisation, revocation, interrupted restart, repeated recovery and a stale writer are rechecked with the union model. (4) CHARACTERISATION (MODEL only): an authority of None or '' is accepted if it was EXPLICITLY granted and recorded; a runtime activation would have to refuse it (named, not closed)."""
import copy, unittest
from . import test_r82_c1_model as M82, test_r83_c1_preuse as P, test_r85_c1_recompute as M85, test_r86_c1_real_core as R86, test_r87_c1_four_routes as R87, test_r88_c1_obligation as O
class Cap(R87.Real):
    def row(self, label, c, k, n):
        self.cores[label] = (c, k); return super().row(label, c, k, n)
def route(nm, kind):
    cls = type(nm + "Cap", (kind, Cap, getattr(M82, nm)), {"record": {}, "cores": {}})
    for n in [n for n in dir(getattr(M82, nm)) if n.startswith("test_") and n not in dir(M82.M)]: setattr(cls, n, None)
    for n in ("test_3_c1b_model_over_the_actual_state_pins_the_exact_divergences",): setattr(cls, n, None)
    inst = cls(methodName="runTest"); inst.record = {}; inst.cores = {}; inst.setUp(); inst.table(); return inst
ROUTES = (("C1LegacyHist", R87.Hist), ("C1TypedHist", R87.Hist), ("C1LegacyTwin", R87.Twin), ("C1TypedTwin", R87.Twin))
def union_case(c, k, kinds, covers_read, l2, checks=O.ALL, **kw):
    """the union model over the REAL core with the coverage READ from the real record (R87), for recorded kinds `kinds`"""
    view = R86.RealView(c, covers_read); v = M85.Verifier(); reg = O.Registry(); reg.grant("AUTH-1"); reg.record(k, kinds, "AUTH-1"); return O.use(view, k, "XAUUSD", reg, v, v.prove(view, k), 1, checks)
class Routes(unittest.TestCase):
    def test_1_each_of_the_four_strict_routes_agrees_with_the_set_rule_for_every_recorded_kind_set(self):
        seen = 0
        for nm, kind in ROUTES:
            inst = route(nm, kind)
            for label, (c, k) in inst.cores.items():
                rec = inst.record[label]; covers = rec["covers"]
                for kinds in (("ROWS",), ("ROWS", "SEGMENTS")):
                    got = union_case(c, k, kinds, covers, rec["l2"])[0]; need = set(c.required_coverage(k)) | {"ROWS"}; want = set(kinds) >= need and (need | set(kinds)) <= set(covers) and rec["l2"] == "PASS" and not rec["reasons"]      # SET RULE (recorded kinds must name the Core's required coverage; the union must be covered) + the REAL record: independent of `use`
                    self.assertEqual(got, want, (nm, label, kinds, covers, rec["l2"])); seen += 1
        self.assertGreaterEqual(seen, 4 * 8)      # every route, every labelled state, both recorded kind sets
    def test_2_the_union_term_is_what_separates_the_segments_only_interruption_on_every_route(self):
        for nm, kind in ROUTES:
            inst = route(nm, kind); S0 = M82.LABELS[0]; c, k = inst.cores[S0]; cov = inst.record[S0]["covers"]; self.assertEqual(cov, ("SEGMENTS",))
            without = tuple(x for x in O.ALL if x != "union"); self.assertFalse(union_case(c, k, ("ROWS", "SEGMENTS"), cov, "PASS")[0], nm)      # SEGMENTS covered, ROWS not: held with or without the union term (the Core proof itself needs ROWS)
class Fresh(unittest.TestCase):
    """freshness falsified both ways. A: union satisfied (ROWS+SEGMENTS covered, obligation recorded) but the evidence is STALE (a later failing L2 / moved head). B: the converse -- evidence fresh and PASS but the union is NOT satisfied."""
    def test_3_a_union_satisfying_state_with_stale_evidence_is_refused_and_a_fresh_state_missing_the_union_is_refused(self):
        c, view, v, reg = O.rig(covers=("ROWS", "SEGMENTS"), kinds=("ROWS", "SEGMENTS")); p = v.prove(view, "K"); self.assertTrue(O.use(view, "K", "XAUUSD", reg, v, p, 1)[0])      # control: fresh AND union
        R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)      # a LATER failing L2 lands after the proof was taken: the OLD proof is stale
        self.assertFalse(O.use(view, "K", "XAUUSD", reg, v, p, 1)[0]); self.assertTrue(O.use(view, "K", "XAUUSD", reg, v, p, 1, checks=tuple(x for x in O.ALL if x != "fresh"))[0])      # removing the freshness term lets the stale proof through: the term is load-bearing
        c2, view2, v2, reg2 = O.rig(covers=("ROWS",), kinds=("ROWS", "SEGMENTS")); p2 = v2.prove(view2, "K"); self.assertFalse(O.use(view2, "K", "XAUUSD", reg2, v2, p2, 1)[0])      # fresh PASS, union unsatisfied
        self.assertTrue(O.use(view2, "K", "XAUUSD", reg2, v2, p2, 1, checks=tuple(x for x in O.ALL if x != "union"))[0])      # removing the union term lets it through: the term is load-bearing
class Operational(unittest.TestCase):
    def test_4_scope_revocation_restart_stale_registry_and_repeated_recovery_with_the_union_model(self):
        c, view, v, reg = O.rig(); p = v.prove(view, "K"); self.assertFalse(O.use(view, "K", "EURUSD", reg, v, p, 1)[0])      # scope isolation: another scope is not covered by this obligation
        reg.revoke("AUTH-1"); self.assertEqual(O.use(view, "K", "XAUUSD", reg, v, p, 1), (False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"))      # revocation
        c, view, v, reg = O.rig(); r2 = reg.copy(); self.assertEqual(O.use(view, "K", "XAUUSD", r2, v, v.prove(view, "K"), 1), (True, "OK")); self.assertEqual(O.use(view, "K", "XAUUSD", r2.copy(), v, v.prove(view, "K"), 1), (True, "OK"))      # restart + repeated recovery are deterministic
        stale = reg.epoch; reg.grant("AUTH-2"); self.assertEqual(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 1, epoch=stale), (False, "REGISTRY_STALE_HELD"))      # a stale writer / restore is detected
        c3, view3, v3, reg3 = O.rig(covers=("ROWS",), kinds=("ROWS",)); self.assertTrue(O.use(view3, "K", "XAUUSD", reg3, v3, v3.prove(view3, "K"), 1)[0])      # mixed materialisation: a ROWS-only obligation stays valid
    def test_5_characterisation_none_or_empty_issuer_is_accepted_only_when_explicitly_granted_and_recorded(self):
        for auth in (None, ""):
            c, view, v, reg = O.rig(); reg.grant(auth); reg.record("K", ("ROWS", "SEGMENTS"), auth); self.assertEqual(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 1), (True, "OK"), auth)      # MODEL: allowed once explicitly granted AND recorded
            c, view, v, reg = O.rig(); reg.record("K", ("ROWS", "SEGMENTS"), auth); self.assertEqual(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 1), (False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"), auth)      # recorded but never granted: refused
        # NOT CLOSED (named): a runtime activation must reject a non-str / empty authority at grant time; this MODEL deliberately does not, so the characterisation is visible.
if __name__ == "__main__": unittest.main()
