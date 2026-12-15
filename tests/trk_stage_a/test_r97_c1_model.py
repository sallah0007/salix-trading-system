"""R97 S1 (C1 MODEL AND CONTROLS ONLY, over the real Core view via the R88 rig: no runtime trigger, no universal ROWS requirement, no activation, no exemption awarded; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim).
REPRODUCED (the Manager's finding, asserted as found on the ORIGINAL R88 model, which is left untouched): `exempt K until 5` with ROWS uncovered releases for ('ROWS',) but ALSO for ('ROWS','SEGMENTS'), a duplicate ('ROWS','ROWS') and ('ROWS','UNKNOWN') because the
original compares `uncovered <= set(kinds)` (a SUBSET test), while the documented rule is EXACT. R97 adds `Registry2`/`use2` here: grant-time validation plus use-time predicates, each independently removable. Missing and malformed are different answers."""
import copy, unittest
from . import test_r88_c1_obligation as O, test_r86_c1_real_core as R86, test_r85_c1_recompute as M85, test_r83_c1_preuse as P
LEGIT = frozenset({"ROWS", "SEGMENTS"})      # the two coverage kinds the real Core/Health records name (MODEL constant; a runtime would take it from the governed source)
PRED = ("shape", "kinds_legit", "exact_kinds", "issuer", "key", "scope", "epoch", "authority_at_instant", "window")
KEYS = {"kinds", "authority", "expires", "starts", "key", "scope", "issued_epoch"}
isint = lambda x: type(x) is int
def bad_issuer(a): return type(a) is not str or a == ""
def validate_shape(ex):
    if type(ex) is not dict or set(ex) != KEYS: return "shape"
    if type(ex["kinds"]) is not tuple or not all(type(k) is str for k in ex["kinds"]): return "shape"
    if not (isint(ex["starts"]) and isint(ex["expires"]) and isint(ex["issued_epoch"])): return "shape"
    if type(ex["key"]) is not str or type(ex["scope"]) is not str or not ex["key"] or not ex["scope"]: return "shape"
    return None
class Registry2(O.Registry):
    """grant/exempt VALIDATE at write time (so a malformed row cannot be written by the supported path); `raw_exempt` is the unsupported path (a restored/foreign/legacy row) used to prove the USE-time predicates are not redundant"""
    def __init__(self): super().__init__(); self.revoked_at = {}
    def grant(self, authority):
        if bad_issuer(authority): raise ValueError("issuer")
        super().grant(authority)
    def revoke(self, authority, at=0): self.revoked_at[authority] = at; super().revoke(authority)
    def exempt(self, key, kinds, authority, expires, starts=0, scope="XAUUSD"):
        ex = dict(kinds=tuple(kinds), authority=authority, expires=expires, starts=starts, key=key, scope=scope, issued_epoch=self.epoch)
        if validate_shape(ex): raise ValueError("shape")
        if bad_issuer(authority): raise ValueError("issuer")
        if len(set(ex["kinds"])) != len(ex["kinds"]) or not set(ex["kinds"]) <= LEGIT or not ex["kinds"]: raise ValueError("kinds_legit")
        self.exemptions[key] = ex; self.epoch += 1
    def raw_exempt(self, at_key, **row): self.exemptions[at_key] = dict(row); self.epoch += 1
    def copy(self): return copy.deepcopy(self)
def use2(view, key, scope, reg, v, proof, now, preds=PRED, epoch=None):
    """-> (allowed, reason). Base checks (durable/authority/binding/applicable/fresh/union) are the R88 model's own, run WITHOUT any exemption; an exemption is considered only for a COVERAGE-only shortfall and only if every predicate holds."""
    plain = copy.copy(reg); plain.exemptions = {}
    ok0, why0 = O.use(view, key, scope, plain, v, proof, now, O.ALL, epoch)
    if ok0 or why0 != "RECOMPUTED_PROOF_NOT_OK": return ok0, why0
    snap = P.prove(view, key); got = frozenset((view._replay()["health"].get(key) or {}).get("covers") or ()); ob = reg.rows[key]
    req = frozenset(view.core.required_coverage(key)) | frozenset(ob["kinds"]) | {"ROWS"}; uncovered = req - got
    ok, why = M85.use_recomputed(view, key, proof, v, factory=lambda c: R86.RealView(R86.rebuilt(c.core), c._covers))
    if not (ok or (why == "RECOMPUTED_PROOF_NOT_OK" and snap.reasons == ("COVERAGE_INCOMPLETE",))) or not uncovered: return False, why0
    ex = reg.exemptions.get(key)
    if ex is None: return False, "EXEMPTION_MISSING"
    def held(p): return False, "EXEMPTION_MALFORMED:" + p
    if "shape" in preds and validate_shape(ex): return held("shape")
    if validate_shape(ex): return held("shape")      # structural floor: a row that is not even addressable cannot be read further (named: not removable, otherwise the later predicates would raise)
    if "kinds_legit" in preds and (len(set(ex["kinds"])) != len(ex["kinds"]) or not set(ex["kinds"]) <= LEGIT): return held("kinds_legit")
    if "exact_kinds" in preds and set(ex["kinds"]) != uncovered: return held("exact_kinds")
    if "exact_kinds" not in preds and not uncovered <= set(ex["kinds"]): return held("subset_floor")
    if "issuer" in preds and bad_issuer(ex["authority"]): return held("issuer")
    if "key" in preds and ex["key"] != key: return held("key")
    if "scope" in preds and ex["scope"] != scope: return held("scope")
    if "epoch" in preds and not (ex["issued_epoch"] <= reg.epoch): return held("epoch")
    if "authority_at_instant" in preds and (ex["authority"] not in reg.live or (ex["authority"] in reg.revoked and now >= reg.revoked_at.get(ex["authority"], 0))): return held("authority_at_instant")
    if "window" in preds and not (ex["starts"] <= now < ex["expires"]): return held("window")
    return True, "EXEMPT_COVERAGE_ONLY"
NOT = lambda p: tuple(x for x in PRED if x != p)

class Rig2:
    def __init__(self, covers=("SEGMENTS",), kinds=("ROWS", "SEGMENTS")):
        self.c = R86.real(l2="PASS"); self.view = R86.RealView(self.c, covers); self.v = M85.Verifier(); self.reg = Registry2(); self.reg.grant("AUTH-1"); self.reg.record("K", kinds, "AUTH-1"); self.reg.grant("X")
    def use(self, now=1, preds=PRED, reg=None, scope="XAUUSD", proof=None, epoch=None):
        reg = reg or self.reg; return use2(self.view, "K", scope, reg, self.v, proof or self.v.prove(self.view, "K"), now, preds, epoch)

class Reproduced(unittest.TestCase):
    def test_1_the_original_model_releases_for_a_superset_a_duplicate_and_an_unknown_kind_as_the_manager_reproduced(self):
        for kinds, want in ((("ROWS",), True), (("SEGMENTS",), False), (("ROWS", "SEGMENTS"), True), (("ROWS", "ROWS"), True), (("ROWS", "UNKNOWN"), True)):
            c, view, v, reg = O.rig(covers=("SEGMENTS",)); reg.grant("X"); reg.exempt("K", kinds, "X", 5)
            self.assertEqual(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 1)[0], want, kinds)      # as found: SUBSET semantics (lines 29/31) vs the documented exact rule
        for kinds, want in ((("SEGMENTS",), True), (("ROWS",), False), (("ROWS", "SEGMENTS"), True)):      # symmetric, ROWS covered
            c, view, v, reg = O.rig(covers=("ROWS",)); reg.grant("X"); reg.exempt("K", kinds, "X", 5)
            self.assertEqual(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 1)[0], want, kinds)
    def test_2_expiry_at_five_and_revocation_hold_in_the_original(self):
        c, view, v, reg = O.rig(covers=("SEGMENTS",)); reg.grant("X"); reg.exempt("K", ("ROWS",), "X", 5)
        self.assertTrue(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 4)[0]); self.assertFalse(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 5)[0])
        reg.revoke("X"); self.assertFalse(O.use(view, "K", "XAUUSD", reg, v, v.prove(view, "K"), 1)[0])

class Exact(unittest.TestCase):
    def test_3_exact_kind_set_both_directions_and_the_three_false_positives_are_held_with_a_named_reason(self):
        for covers, uncovered, right, wrong in ((("SEGMENTS",), "ROWS", ("ROWS",), ("SEGMENTS",)), (("ROWS",), "SEGMENTS", ("SEGMENTS",), ("ROWS",))):
            r = Rig2(covers); r.reg.exempt("K", right, "X", 5); self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY"), covers)
            r = Rig2(covers); r.reg.exempt("K", wrong, "X", 5); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:exact_kinds"), covers)
            r = Rig2(covers); r.reg.exempt("K", ("ROWS", "SEGMENTS"), "X", 5); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:exact_kinds"), covers)
        r = Rig2(); r.reg.raw_exempt("K", kinds=("ROWS", "ROWS"), authority="X", expires=5, starts=0, key="K", scope="XAUUSD", issued_epoch=0); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:kinds_legit"))
        r = Rig2(); r.reg.raw_exempt("K", kinds=("ROWS", "UNKNOWN"), authority="X", expires=5, starts=0, key="K", scope="XAUUSD", issued_epoch=0); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:kinds_legit"))
    def test_4_grant_time_validation_refuses_malformed_input_and_missing_differs_from_malformed(self):
        r = Rig2()
        for bad in (None, "", True, 1, 1.5, b"X", ("X",)):
            with self.assertRaises(ValueError): r.reg.grant(bad)
            with self.assertRaises(ValueError): r.reg.exempt("K", ("ROWS",), bad, 5)
        for kinds in ((), ("ROWS", "ROWS"), ("ROWS", "UNKNOWN"), ["ROWS"][0]):
            with self.assertRaises(ValueError): r.reg.exempt("K", kinds, "X", 5)
        for k, e in (("", 5), (None, 5), ("K", True), ("K", 5.0)):
            with self.assertRaises(ValueError): r.reg.exempt(k, ("ROWS",), "X", e)
        self.assertEqual(r.use(), (False, "EXEMPTION_MISSING"))      # nothing written: MISSING, not malformed
        r.reg.raw_exempt("K", kinds=("ROWS",)); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:shape"))      # present but malformed

class Necessity(unittest.TestCase):
    """each predicate removed ALONE (the supported grant path is retained) on a row that violates only it, then restored"""
    def row(self, **over):
        base = dict(kinds=("ROWS",), authority="X", expires=5, starts=0, key="K", scope="XAUUSD", issued_epoch=0); base.update(over); return base
    def test_5_every_use_time_predicate_is_load_bearing_alone_or_labelled_redundant(self):
        cases = {"kinds_legit": self.row(kinds=("ROWS", "ROWS")), "issuer": self.row(authority=""), "key": self.row(key="OTHER"), "scope": self.row(scope="EURUSD"),
                 "epoch": self.row(issued_epoch=10 ** 6), "window": self.row(starts=7, expires=9)}
        status = {}
        for p, row in cases.items():
            r = Rig2(); r.reg.raw_exempt("K", **row)
            if p == "issuer": r.reg.live.add("")      # a restored registry that still lists the empty issuer as live: without the predicate it would be accepted
            with_p = r.use(); without = r.use(preds=NOT(p))
            self.assertEqual(with_p, (False, "EXEMPTION_MALFORMED:" + p), p); status[p] = "LOAD_BEARING" if without[0] else "REDUNDANT_GUARD"
            self.assertEqual(r.use(), with_p, p + " restored")
        r = Rig2(); r.reg.exempt("K", ("ROWS", "SEGMENTS"), "X", 5); self.assertTrue(r.use(preds=NOT("exact_kinds"))[0]); status["exact_kinds"] = "LOAD_BEARING"      # removing ONLY the predicate: the superset passes again
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5); r.reg.revoke("X", at=0); self.assertTrue(r.use(preds=NOT("authority_at_instant"))[0]); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:authority_at_instant")); status["authority_at_instant"] = "LOAD_BEARING"
        self.assertEqual(sorted(status), sorted(p for p in PRED if p != "shape")); self.assertTrue(all(v == "LOAD_BEARING" for v in status.values()), status)
        # `shape` is a structural floor (not removable: later predicates would raise on an unaddressable row); named, not hidden. `key` and `scope` are ALSO enforced by the base durable/applicable checks for the obligation row; here they guard the EXEMPTION row.

class Operational(unittest.TestCase):
    def test_6_one_defined_instant_expiry_revocation_and_mixed_applicability(self):
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5)
        self.assertEqual([r.use(now=n)[0] for n in (0, 1, 4, 5, 6)], [True, True, True, False, False])      # half-open window: expiry at 5 is HELD
        r.reg.revoke("X", at=3); self.assertEqual([r.use(now=n)[0] for n in (1, 2, 3, 4)], [True, True, False, False])      # revocation effective AT its instant, not after
        self.assertEqual(r.use(scope="EURUSD", now=1), (False, "OBLIGATION_NOT_APPLICABLE_TO_SCOPE"))      # mixed applicability: the obligation's scope governs first
        r2 = Rig2(covers=("ROWS", "SEGMENTS")); r2.reg.exempt("K", ("ROWS",), "X", 5); self.assertEqual(r2.use(), (True, "OK"))      # full coverage never needs (or consults) the exemption
    def test_7_stale_proof_with_legitimate_coverage_retained_and_fresh_recomputation(self):
        r = Rig2(covers=("ROWS", "SEGMENTS")); p = r.v.prove(r.view, "K"); self.assertTrue(r.use(proof=p)[0])
        R86.C24.ver(r.c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5); self.assertFalse(r.use(proof=p)[0])      # coverage is still legitimate, the proof is stale: HELD
        self.assertFalse(r.use()[0], "a fresh recomputation sees the failing L2")
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); self.assertTrue(r.use(proof=p)[0])
        R86.C24.ver(r.c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5); self.assertFalse(r.use(proof=p)[0], "an exemption never rescues a stale or failing proof")
    def test_8_promotion_fence_restart_loss_rollback_and_immutable_replay(self):
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5); stale = r.reg.epoch; first = r.use(epoch=stale); self.assertEqual(first, (True, "EXEMPT_COVERAGE_ONLY"))
        snap = r.reg.copy(); before = copy.deepcopy(r.reg.__dict__); self.assertEqual([r.use(reg=snap.copy(), epoch=stale) for _ in range(3)], [first] * 3)      # restart and repeated recovery
        self.assertEqual(before, r.reg.__dict__, "a use is read-only")
        r.reg.grant("AUTH-2"); self.assertEqual(r.use(epoch=stale), (False, "REGISTRY_STALE_HELD"))      # promotion fence: a writer that read before the registry moved is refused
        self.assertEqual(r.use(reg=snap, epoch=r.reg.epoch), (False, "REGISTRY_STALE_HELD"), "a ROLLED-BACK registry (older epoch) is not accepted against the current epoch")
        lost = Rig2(); lost.reg.exemptions.clear(); self.assertEqual(lost.use(), (False, "EXEMPTION_MISSING"))      # loss
        lost.reg.rows.clear(); self.assertEqual(lost.use(), (False, "OBLIGATION_NOT_DURABLE"))
        r = Rig2(); src = ("ROWS",); r.reg.exempt("K", src, "X", 5); r.reg.exemptions["K"]["kinds"] = ("SEGMENTS",); self.assertFalse(r.use()[0])      # a post-grant mutation of the stored row is detected by the exact predicate (the row is data, not trust)
    def test_9_joint_instant_approval_health_and_authority_are_read_at_one_now(self):
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5, starts=2); r.reg.revoke("X", at=4)
        self.assertEqual([r.use(now=n)[0] for n in (1, 2, 3, 4)], [False, True, True, False])      # approval window [2,5) intersected with authority [0,4) and the Health coverage read once per use: all at the same now or HELD
if __name__ == "__main__": unittest.main()
