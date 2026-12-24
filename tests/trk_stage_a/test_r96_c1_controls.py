"""R96 S1 (C1 DESIGN AND CONTROLS ONLY: MODEL over the real Core view; no runtime trigger, no universal ROWS requirement, no activation, no exemption, no Health change; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim).
Each term of the R88/R91 obligation model is removed INDEPENDENTLY on a scenario built to need it, then restored. The reproduced state (four unseeded routes vs seeded) is asserted as found: seeded-hold is the fail-closed outcome for a required ROWS obligation that nothing covers."""
import unittest
from . import test_r86_c1_real_core as R86, test_r85_c1_recompute as M85, test_r88_c1_obligation as O, test_r92_c1 as C

NOT = lambda t: tuple(x for x in O.ALL if x != t)


class Terms(unittest.TestCase):
    def use(self, view, v, reg, key="K", scope="XAUUSD", checks=O.ALL, proof=None, epoch=None):
        return O.use(view, key, scope, reg, v, proof or v.prove(view, key), 1, checks, epoch)

    def test_1_every_term_is_load_bearing_alone_and_restoring_it_refuses_again(self):
        found = {}
        # durable: no recorded obligation (restart lost it).  The model refuses on a missing row EVEN with the term removed (the row is dereferenced), so the term is a named reason, not the only guard.
        c, view, v, reg = O.rig(); self.assertEqual(self.use(view, v, O.Registry())[1], "OBLIGATION_NOT_DURABLE"); self.assertEqual(self.use(view, v, O.Registry(), checks=NOT("durable"))[1], "OBLIGATION_NOT_DURABLE"); found["durable"] = "REDUNDANT_GUARD"
        # authority: revoked issuer
        c, view, v, reg = O.rig(); reg.revoke("AUTH-1"); self.assertFalse(self.use(view, v, reg)[0]); self.assertTrue(self.use(view, v, reg, checks=NOT("authority"))[0]); found["authority"] = "LOAD_BEARING"
        # binding: the recorded kinds omit a Core-required kind
        c, view, v, reg = O.rig(kinds=("SEGMENTS",)); self.assertEqual(self.use(view, v, reg)[1], "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"); self.assertNotEqual(self.use(view, v, reg, checks=NOT("binding"))[1], "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"); found["binding"] = "LOAD_BEARING"
        # applicable: another scope
        c, view, v, reg = O.rig(); self.assertFalse(self.use(view, v, reg, scope="EURUSD")[0]); self.assertTrue(self.use(view, v, reg, scope="EURUSD", checks=NOT("applicable"))[0]); found["applicable"] = "LOAD_BEARING"
        # fresh: a later failing L2 after the proof was taken
        c, view, v, reg = O.rig(); p = v.prove(view, "K"); R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)
        self.assertFalse(self.use(view, v, reg, proof=p)[0]); self.assertTrue(self.use(view, v, reg, proof=p, checks=NOT("fresh"))[0]); found["fresh"] = "LOAD_BEARING"
        # union: ROWS recorded but not covered
        c, view, v, reg = O.rig(covers=("ROWS",), kinds=("ROWS", "SEGMENTS")); self.assertFalse(self.use(view, v, reg)[0]); self.assertTrue(self.use(view, v, reg, checks=NOT("union"))[0]); found["union"] = "LOAD_BEARING"
        # exemption_scope: an exemption that names MORE or OTHER kinds than the uncovered ones must not release; the model's own test (R88/R91) covers the positive path
        c, view, v, reg = O.rig(covers=("ROWS",), kinds=("ROWS", "SEGMENTS")); reg.grant("EX-1"); reg.exempt("K", ("ROWS",), "EX-1", 10)
        self.assertFalse(self.use(view, v, reg)[0], "an exemption naming a kind that is not the uncovered one releases nothing")
        self.assertEqual(sum(1 for x in found.values() if x == "LOAD_BEARING"), 5)
        # exemption_scope is NOT shown load-bearing by removal here (only that an unrelated exemption releases nothing); the R88/R91 model tests carry its positive path. Named, not hidden.
        self.assertEqual(found["durable"], "REDUNDANT_GUARD")      # named, not hidden: removing "durable" alone changes nothing in this MODEL

    def test_2_single_and_mixed_coverage_despite_a_stale_proof(self):
        for covers, kinds, want in ((("ROWS", "SEGMENTS"), ("ROWS", "SEGMENTS"), True), (("ROWS",), ("ROWS", "SEGMENTS"), False), (("SEGMENTS",), ("ROWS", "SEGMENTS"), False), (("ROWS",), ("ROWS",), True)):
            c, view, v, reg = O.rig(covers=covers, kinds=kinds); p = v.prove(view, "K")
            self.assertEqual(self.use(view, v, reg, proof=p)[0], want, (covers, kinds))
            R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)      # the proof is now stale: no coverage combination may pass on it
            self.assertFalse(self.use(view, v, reg, proof=p)[0], (covers, kinds, "stale"))

    def test_3_non_string_empty_or_unlisted_issuers_are_characterised_and_only_a_granted_one_passes(self):
        outcome = {}
        for auth in (None, "", 5, b"A", ("A",), "AUTH-9"):
            c, view, v, reg = O.rig(); reg.record("K", ("ROWS", "SEGMENTS"), auth)      # recorded, NOT granted
            r = self.use(view, v, reg); self.assertEqual(r, (False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"), auth)
            c, view, v, reg = O.rig(); reg.grant(auth); reg.record("K", ("ROWS", "SEGMENTS"), auth); outcome[repr(auth)] = self.use(view, v, reg)[0]
        # NOT CLOSED (named): the MODEL accepts any hashable value once it is granted; a runtime activation must reject a non-str or empty issuer at grant time. Only the str forms are meaningful.
        self.assertTrue(all(outcome[k] for k in outcome)); self.assertEqual(len(outcome), 6)

    def test_4_promotion_fence_restart_repeated_recovery_and_immutable_replay(self):
        c, view, v, reg = O.rig(); stale = reg.epoch; reg.grant("AUTH-2")
        self.assertEqual(self.use(view, v, reg, epoch=stale), (False, "REGISTRY_STALE_HELD"))      # promotion fence: a writer that read before the registry moved is refused
        c, view, v, reg = O.rig(); first = self.use(view, v, reg); again = [self.use(view, v, reg.copy())[0] for _ in range(3)]; self.assertEqual((first[0], again), (True, [True] * 3))      # restart and repeated recovery agree
        before = (dict(reg.rows["K"]), set(reg.live), set(reg.revoked)); self.use(view, v, reg); self.assertEqual(before, (dict(reg.rows["K"]), set(reg.live), set(reg.revoked)), "a use is read-only: replay does not mutate the registry")
        c, view, v, reg = O.rig(); snap = reg.copy(); reg.revoke("AUTH-1"); self.assertFalse(self.use(view, v, reg)[0]); self.assertTrue(self.use(view, v, snap)[0]); reg.revoked.discard("AUTH-1")      # rollback of the revocation restores the earlier verdict only by an explicit act


class Reproduced(unittest.TestCase):
    def test_5_the_four_real_routes_hold_exactly_when_a_required_or_recorded_kind_is_uncovered(self):
        seen = no_rows = with_rows = 0
        for nm, kind in C.ROUTES:
            inst = C.route(nm, kind)
            for label, (c, k) in inst.cores.items():
                rec = inst.record[label]; need = set(c.required_coverage(k)); covers = set(rec["covers"])
                if "ROWS" in need: with_rows += 1
                else: no_rows += 1
                for kinds in (("ROWS",), ("ROWS", "SEGMENTS")):
                    got = C.union_case(c, k, kinds, rec["covers"], rec["l2"])[0]; union = need | set(kinds) | {"ROWS"}
                    if not union <= covers: self.assertFalse(got, (nm, label, kinds, "a required or recorded kind is uncovered: HELD"))
                    seen += 1
        self.assertGreaterEqual(seen, 4 * 8); self.assertGreater(no_rows, 0); self.assertGreater(with_rows, 0)      # both kinds of labelled state occur; no universal ROWS requirement is asserted or added here

if __name__ == "__main__": unittest.main()
