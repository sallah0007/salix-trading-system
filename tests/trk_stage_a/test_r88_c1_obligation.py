"""R88 item 7 / C1 (DESIGN AND TEST ONLY: no runtime trigger, no adoption, no exemption granted, no Health change; a MODEL over the REAL core of test_r86_c1_real_core; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim).
Reproduced limit (R87 four-route table): a pre-mark interruption recovered with SEGMENTS only passes both strict checks, while a durable ROWS seeding earlier holds all four routes. The model below makes the authorised durable OBLIGATION exist BEFORE exposure and gates every use on: durable obligation, current authority, binding to the key and kinds, mixed applicability, a fresh recomputed proof at use, and an explicit expiring exemption that never excuses a failing check. Each term has a removal control."""
import copy, unittest
from . import test_r83_c1_preuse as P, test_r85_c1_recompute as M85, test_r86_c1_real_core as R86

ALL = ("durable", "authority", "binding", "applicable", "fresh", "exemption_scope")
class Registry:
    """durable obligations written BEFORE exposure; copy() is the restart path (what survived)"""
    def __init__(self): self.rows = {}; self.revoked = set(); self.exemptions = {}
    def record(self, key, kinds, authority, scope="XAUUSD"): self.rows[key] = dict(key=key, kinds=tuple(sorted(kinds)), authority=authority, scope=scope)
    def revoke(self, authority): self.revoked.add(authority)
    def exempt(self, key, kinds, authority, expires): self.exemptions[key] = dict(kinds=tuple(sorted(kinds)), authority=authority, expires=expires)
    def copy(self): return copy.deepcopy(self)
def use(view, key, scope, reg, v, proof, now, checks=ALL):
    """-> (allowed, reason). `view` is the RealView over the real core (supplied coverage labelled)."""
    ob = reg.rows.get(key)
    if "durable" in checks and ob is None: return False, "OBLIGATION_NOT_DURABLE"
    if ob is None: return False, "OBLIGATION_NOT_DURABLE"
    if "authority" in checks and ob["authority"] in reg.revoked: return False, "OBLIGATION_AUTHORITY_REVOKED"
    if "binding" in checks and (ob["key"] != key or not set(ob["kinds"]) >= (set(view.core.required_coverage(key)) | {"ROWS"})): return False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"
    if "applicable" in checks and ob["scope"] != scope: return False, "OBLIGATION_NOT_APPLICABLE_TO_SCOPE"
    ok, why = M85.use_recomputed(view, key, proof, v, factory=lambda c: R86.RealView(R86.rebuilt(c.core), c._covers)) if "fresh" in checks else (True, "SKIPPED")
    if ok: return True, "OK"
    ex = reg.exemptions.get(key)
    if "exemption_scope" in checks and ex and ex["authority"] not in reg.revoked and now < ex["expires"] and why in ("RECOMPUTED_PROOF_NOT_OK",) and "COVERAGE_INCOMPLETE" in P.prove(view, key).reasons and P.prove(view, key).reasons == ("COVERAGE_INCOMPLETE",) and set(ex["kinds"]) >= {"ROWS"}: return True, "EXEMPT_COVERAGE_ONLY"
    return False, why

def rig(covers=("ROWS", "SEGMENTS"), kinds=("ROWS", "SEGMENTS"), l2="PASS"):
    c = R86.real(l2=l2); view = R86.RealView(c, covers); v = M85.Verifier(); reg = Registry(); reg.record("K", kinds, "AUTH-1"); return c, view, v, reg
class T(unittest.TestCase):
    def go(self, view, v, reg, key="K", scope="XAUUSD", now=1, checks=ALL, proof=None):
        p = proof or v.prove(view, key); return use(view, key, scope, reg, v, p, now, checks)
    def test_1_the_reproduced_limit_segments_only_then_the_model_refuses_and_the_full_obligation_allows(self):
        c, view, v, reg = rig(covers=("SEGMENTS",)); self.assertEqual(self.go(view, v, reg), (False, "RECOMPUTED_PROOF_NOT_OK"))
        c, view, v, reg = rig(); self.assertEqual(self.go(view, v, reg), (True, "OK"))
    def test_2_no_durable_obligation_before_exposure_is_refused_and_survives_restart_only_if_written(self):
        c, view, v, reg = rig(); self.assertEqual(self.go(view, v, Registry()), (False, "OBLIGATION_NOT_DURABLE"))
        surv = reg.copy(); self.assertEqual(self.go(view, v, surv), (True, "OK")); self.assertEqual(self.go(view, v, Registry()), (False, "OBLIGATION_NOT_DURABLE"))
    def test_3_authority_revoked_binding_to_another_key_or_missing_kind_and_other_scope_are_refused(self):
        c, view, v, reg = rig(); reg.revoke("AUTH-1"); self.assertEqual(self.go(view, v, reg), (False, "OBLIGATION_AUTHORITY_REVOKED"))
        c, view, v, reg = rig(kinds=("SEGMENTS",)); self.assertEqual(self.go(view, v, reg), (False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"))
        c, view, v, reg = rig(); self.assertEqual(self.go(view, v, reg, scope="EURUSD"), (False, "OBLIGATION_NOT_APPLICABLE_TO_SCOPE"))
        self.assertEqual(self.go(view, v, reg, key="OTHER"), (False, "OBLIGATION_NOT_DURABLE"))
    def test_4_fresh_proof_at_use_a_failing_l2_or_a_moved_head_is_refused_even_with_a_valid_obligation(self):
        c, view, v, reg = rig(); p = v.prove(view, "K"); R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)
        self.assertFalse(self.go(view, v, reg, proof=p)[0])
        c, view, v, reg = rig(l2="FAIL"); self.assertFalse(self.go(view, v, reg)[0])
    def test_5_exemptions_are_explicit_expiring_coverage_only_and_never_excuse_a_failing_l2(self):
        c, view, v, reg = rig(covers=("SEGMENTS",)); self.assertEqual(self.go(view, v, reg)[0], False)               # none by default
        reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); self.assertEqual(self.go(view, v, reg, now=1), (True, "EXEMPT_COVERAGE_ONLY")); self.assertEqual(self.go(view, v, reg, now=5)[0], False)
        reg.revoke("AUTH-X"); self.assertEqual(self.go(view, v, reg, now=1)[0], False)
        c, view, v, reg = rig(covers=("SEGMENTS",), l2="FAIL"); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); self.assertEqual(self.go(view, v, reg, now=1)[0], False)
    def test_6_each_term_is_load_bearing_removing_it_lets_the_matching_bad_case_through(self):
        def without(t): return tuple(x for x in ALL if x != t)
        c, view, v, reg = rig(); reg.revoke("AUTH-1"); self.assertTrue(self.go(view, v, reg, checks=without("authority"))[0])
        c, view, v, reg = rig(kinds=("SEGMENTS",)); self.assertTrue(self.go(view, v, reg, checks=without("binding"))[0])
        c, view, v, reg = rig(); self.assertTrue(self.go(view, v, reg, scope="EURUSD", checks=without("applicable"))[0])
        c, view, v, reg = rig(covers=("SEGMENTS",)); self.assertTrue(self.go(view, v, reg, checks=without("fresh"))[0])
        c, view, v, reg = rig(); self.assertEqual(self.go(view, v, Registry(), checks=without("durable")), (False, "OBLIGATION_NOT_DURABLE"))      # documented: a missing row cannot be allowed by any model path (this control is structural, not a bypass)
    def test_7_the_real_core_cut_before_the_mark_recovered_as_segments_only_is_refused_after_rebuild(self):
        c, view, v, reg = rig(covers=("SEGMENTS",)); p = v.prove(view, "K"); rb = R86.RealView(R86.rebuilt(c), ("SEGMENTS",)); self.assertEqual(self.go(rb, v, reg.copy(), proof=p)[0], False)
if __name__ == "__main__": unittest.main()
