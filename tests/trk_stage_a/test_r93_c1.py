"""R93 P5 (C1 DESIGN AND TEST ONLY: no runtime trigger, no exemption, no adoption, no Health change, no new source numbering; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim). The R92 CHARACTERISATION (test_r92_c1 test_5) stays: the unguarded MODEL accepts a None or empty issuer once explicitly granted and recorded. R93 adds a SEPARATE model guard `guarded_use` in front of it: the issuer must be a non-empty `str`, must be in an issuer set PINNED OUTSIDE the registry, must not be revoked and the registry epoch must be the one the caller verified, EVEN WHEN the registry grants and records it. The guard is a model object here; nothing activates it at runtime."""
import unittest
from . import test_r88_c1_obligation as O, test_r92_c1 as C92, test_r87_c1_four_routes as R87
PINNED = frozenset({"AUTH-1", "AUTH-2"})
def guarded_use(view, key, scope, reg, v, proof, now, pinned=PINNED, epoch=None, checks=O.ALL, guard=True):
    ob = reg.rows.get(key)
    if guard and ob is not None:
        a = ob["authority"]
        if type(a) is not str or a == "": return False, "ISSUER_NOT_A_NONEMPTY_STRING"
        if a not in pinned: return False, "ISSUER_NOT_IN_THE_PINNED_SET"
        if a in reg.revoked: return False, "ISSUER_REVOKED"
        if epoch is not None and reg.epoch != epoch: return False, "ISSUER_REGISTRY_STALE"
    return O.use(view, key, scope, reg, v, proof, now, checks, epoch)
def world(auth="AUTH-1", **kw):
    c, view, v, reg = O.rig(**kw)
    if auth != "AUTH-1": reg = O.Registry(); reg.grant(auth); reg.record("K", kw.get("kinds", ("ROWS", "SEGMENTS")), auth)
    return c, view, v, reg
class Guard(unittest.TestCase):
    def test_1_none_empty_wrong_revoked_and_stale_issuers_are_refused_even_when_granted_and_recorded(self):
        for auth, want in ((None, "ISSUER_NOT_A_NONEMPTY_STRING"), ("", "ISSUER_NOT_A_NONEMPTY_STRING"), (7, "ISSUER_NOT_A_NONEMPTY_STRING"), ("AUTH-X", "ISSUER_NOT_IN_THE_PINNED_SET")):
            c, view, v, reg = world(auth); p = v.prove(view, "K")
            self.assertEqual(O.use(view, "K", "XAUUSD", reg, v, p, 1) if auth in (None, "", "AUTH-X", 7) else None, (True, "OK"), auth)      # the UNGUARDED model still accepts it (kept characterisation)
            self.assertEqual(guarded_use(view, "K", "XAUUSD", reg, v, p, 1), (False, want), auth)
        c, view, v, reg = world(); p = v.prove(view, "K"); self.assertEqual(guarded_use(view, "K", "XAUUSD", reg, v, p, 1), (True, "OK"))      # the control
        reg.revoke("AUTH-1"); self.assertEqual(guarded_use(view, "K", "XAUUSD", reg, v, p, 1), (False, "ISSUER_REVOKED"))
        c, view, v, reg = world(); p = v.prove(view, "K"); stale = reg.epoch; reg.grant("AUTH-2"); self.assertEqual(guarded_use(view, "K", "XAUUSD", reg, v, p, 1, epoch=stale), (False, "ISSUER_REGISTRY_STALE"))
    def test_2_removing_the_guard_lets_each_bad_issuer_through_so_the_guard_is_load_bearing(self):
        for auth in (None, "", "AUTH-X"):
            c, view, v, reg = world(auth); p = v.prove(view, "K"); self.assertTrue(guarded_use(view, "K", "XAUUSD", reg, v, p, 1, guard=False)[0], auth)
class Routes(unittest.TestCase):
    def test_3_all_four_routes_agree_with_the_guarded_model_and_a_bad_issuer_is_refused_on_each(self):
        seen = 0
        for nm, kind in C92.ROUTES:
            inst = C92.route(nm, kind)
            for label, (c, k) in inst.cores.items():
                rec = inst.record[label]; view = C92.R86.RealView(c, rec["covers"]); v = C92.M85.Verifier()
                for auth in ("AUTH-1", None, "", "AUTH-X"):
                    reg = O.Registry(); reg.grant(auth); reg.record(k, ("ROWS", "SEGMENTS"), auth); p = v.prove(view, k)
                    plain = O.use(view, k, "XAUUSD", reg, v, p, 1); g = guarded_use(view, k, "XAUUSD", reg, v, p, 1)
                    if auth == "AUTH-1": self.assertEqual(g, plain, (nm, label)); seen += 1
                    else: self.assertFalse(g[0], (nm, label, auth)); self.assertEqual(g[1].startswith("ISSUER_"), True, (nm, label, auth)); seen += 1
        self.assertGreaterEqual(seen, 4 * 8 * 4)
class Operational(unittest.TestCase):
    def test_4_the_full_rows_plus_segments_obligation_is_durable_before_interruption_and_a_rows_only_record_is_refused(self):
        c, view, v, reg = O.rig(); r2 = reg.copy(); p = v.prove(view, "K"); self.assertEqual(guarded_use(view, "K", "XAUUSD", r2, v, p, 1), (True, "OK"))      # the restart path (copy) keeps the full requirement
        self.assertEqual(tuple(r2.rows["K"]["kinds"]), ("ROWS", "SEGMENTS"))
        inst = C92.route("C1LegacyHist", C92.R87.Hist)
        for label, (c, k) in inst.cores.items():
            rec = inst.record[label]; view = C92.R86.RealView(c, rec["covers"]); v = C92.M85.Verifier(); need = set(c.required_coverage(k)) | {"ROWS"}
            for kinds in (("ROWS",), ("ROWS", "SEGMENTS")):
                reg = O.Registry(); reg.grant("AUTH-1"); reg.record(k, kinds, "AUTH-1"); got = guarded_use(view, k, "XAUUSD", reg, v, v.prove(view, k), 1)
                if not set(kinds) >= need: self.assertEqual(got, (False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"), (label, kinds))      # a ROWS-only record while the Core requires SEGMENTS
                else: self.assertEqual(got[0], set(rec["covers"]) >= need and rec["l2"] == "PASS" and not rec["reasons"], (label, kinds, rec))      # the full obligation is durable BEFORE the interruption; allowed only where the coverage, L2 and reasons agree (the R92 set rule)
    def test_5_stale_verification_is_refused_and_a_fresh_proof_at_promotion_keeps_the_legitimate_coverage(self):
        c, view, v, reg = O.rig(); old = v.prove(view, "K"); self.assertTrue(guarded_use(view, "K", "XAUUSD", reg, v, old, 1)[0])
        O.R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)      # a LATER failing L2
        self.assertFalse(guarded_use(view, "K", "XAUUSD", reg, v, old, 1)[0])      # the OLD proof is stale
        c2, view2, v2, reg2 = O.rig(); self.assertTrue(guarded_use(view2, "K", "XAUUSD", reg2, v2, v2.prove(view2, "K"), 1)[0])      # a FRESH proof over the legitimately covered state is allowed again
    def test_6_mixed_applicability_scope_and_clean_replay(self):
        c, view, v, reg = O.rig(); p = v.prove(view, "K"); self.assertFalse(guarded_use(view, "K", "EURUSD", reg, v, p, 1)[0])      # another scope
        c3, view3, v3, reg3 = O.rig(covers=("ROWS",), kinds=("ROWS",)); self.assertTrue(guarded_use(view3, "K", "XAUUSD", reg3, v3, v3.prove(view3, "K"), 1)[0])      # a ROWS-only obligation for a ROWS-only key
        first = guarded_use(view, "K", "XAUUSD", reg, v, p, 1); again = guarded_use(view, "K", "XAUUSD", reg.copy(), v, v.prove(view, "K"), 1); self.assertEqual((first, again), ((True, "OK"), (True, "OK")))
if __name__ == "__main__": unittest.main()
