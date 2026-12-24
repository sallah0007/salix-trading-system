"""R88 item 7 / C1 (DESIGN AND TEST ONLY: no runtime trigger, no adoption, no exemption granted, no Health change; a MODEL over the REAL core of test_r86_c1_real_core; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim).
Reproduced limit (R87 four-route table): a pre-mark interruption recovered with SEGMENTS only passes both strict checks, while a durable ROWS seeding earlier holds all four routes. The model below makes the authorised durable OBLIGATION exist BEFORE exposure and gates every use on: durable obligation, current authority, binding to the key and kinds, mixed applicability, a fresh recomputed proof at use, and an explicit expiring exemption that never excuses a failing check. Each term has a removal control."""
import copy, unittest
from . import test_r83_c1_preuse as P, test_r85_c1_recompute as M85, test_r86_c1_real_core as R86

ALL = ("durable", "authority", "binding", "applicable", "fresh", "exemption_scope", "union")      # R91: "union" = the recorded obligation kinds are UNIONED with the Core required coverage BEFORE success
class Registry:
    """durable obligations written BEFORE exposure; copy() is the restart path (what survived). R89: `live` holds the AFFIRMATIVELY granted authorities (an authority that is not listed is unknown and refuses), every mutation bumps the epoch so a stale restore is detectable from outside"""
    def __init__(self): self.rows = {}; self.revoked = set(); self.exemptions = {}; self.live = set(); self.epoch = 0
    def grant(self, authority): self.live.add(authority); self.epoch += 1
    def record(self, key, kinds, authority, scope="XAUUSD"): self.rows[key] = dict(key=key, kinds=tuple(sorted(kinds)), authority=authority, scope=scope); self.epoch += 1
    def revoke(self, authority): self.revoked.add(authority); self.epoch += 1
    def exempt(self, key, kinds, authority, expires, starts=0): self.exemptions[key] = dict(kinds=tuple(sorted(kinds)), authority=authority, expires=expires, starts=starts); self.epoch += 1
    def copy(self): return copy.deepcopy(self)
def use(view, key, scope, reg, v, proof, now, checks=ALL, epoch=None):
    """-> (allowed, reason). `view` is the RealView over the real core (supplied coverage labelled). ONE consistent state: the proof is computed once and every term below is read from it. R89: an authority must be AFFIRMATIVELY live; an exemption covers EXACTLY the uncovered kinds (never more, never a kind it does not name), is bounded [starts, expires), is for THIS key, and never excuses any other failure."""
    ob = reg.rows.get(key)
    if "durable" in checks and ob is None: return False, "OBLIGATION_NOT_DURABLE"
    if ob is None: return False, "OBLIGATION_NOT_DURABLE"
    if epoch is not None and reg.epoch != epoch: return False, "REGISTRY_STALE_HELD"
    if "authority" in checks and (ob["authority"] not in reg.live or ob["authority"] in reg.revoked): return False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"
    if "binding" in checks and (ob["key"] != key or not set(ob["kinds"]) >= (set(view.core.required_coverage(key)) | {"ROWS"})): return False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"
    if "applicable" in checks and ob["scope"] != scope: return False, "OBLIGATION_NOT_APPLICABLE_TO_SCOPE"
    snap = P.prove(view, key); req = frozenset(view.core.required_coverage(key)) | frozenset(ob["kinds"]) | {"ROWS"}; got = frozenset((view._replay()["health"].get(key) or {}).get("covers") or ())
    ok, why = M85.use_recomputed(view, key, proof, v, factory=lambda c: R86.RealView(R86.rebuilt(c.core), c._covers)) if "fresh" in checks else (True, "SKIPPED")
    if ok and ("union" not in checks or req <= got): return True, "OK"      # R91: success needs the UNION (recorded kinds + Core required + ROWS) covered, not only the Core's own requirement (R88 limit: recorded (ROWS,SEGMENTS) with covers (ROWS,) passed)
    ex = reg.exemptions.get(key); uncovered = req - got
    if ok:      # the Core proof passed but the recorded obligation names a kind that is NOT covered: only an explicit, current, bounded exemption naming exactly the uncovered kinds can allow it
        if "exemption_scope" in checks and ex and ex["authority"] in reg.live and ex["authority"] not in reg.revoked and ex["starts"] <= now < ex["expires"] and uncovered and uncovered <= set(ex["kinds"]): return True, "EXEMPT_COVERAGE_ONLY"
        return False, "RECOMPUTED_PROOF_NOT_OK"
    if "exemption_scope" in checks and ex and ex["authority"] in reg.live and ex["authority"] not in reg.revoked and ex["starts"] <= now < ex["expires"] and why == "RECOMPUTED_PROOF_NOT_OK" and snap.reasons == ("COVERAGE_INCOMPLETE",) and uncovered and uncovered <= set(ex["kinds"]): return True, "EXEMPT_COVERAGE_ONLY"
    return False, why

def rig(covers=("ROWS", "SEGMENTS"), kinds=("ROWS", "SEGMENTS"), l2="PASS"):
    c = R86.real(l2=l2); view = R86.RealView(c, covers); v = M85.Verifier(); reg = Registry(); reg.grant("AUTH-1"); reg.record("K", kinds, "AUTH-1"); return c, view, v, reg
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
        c, view, v, reg = rig(); reg.revoke("AUTH-1"); self.assertEqual(self.go(view, v, reg), (False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"))
        c, view, v, reg = rig(kinds=("SEGMENTS",)); self.assertEqual(self.go(view, v, reg), (False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"))
        c, view, v, reg = rig(); self.assertEqual(self.go(view, v, reg, scope="EURUSD"), (False, "OBLIGATION_NOT_APPLICABLE_TO_SCOPE"))
        self.assertEqual(self.go(view, v, reg, key="OTHER"), (False, "OBLIGATION_NOT_DURABLE"))
    def test_4_fresh_proof_at_use_a_failing_l2_or_a_moved_head_is_refused_even_with_a_valid_obligation(self):
        c, view, v, reg = rig(); p = v.prove(view, "K"); R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)
        self.assertFalse(self.go(view, v, reg, proof=p)[0])
        c, view, v, reg = rig(l2="FAIL"); self.assertFalse(self.go(view, v, reg)[0])
    def test_5_exemptions_are_explicit_expiring_coverage_only_and_never_excuse_a_failing_l2(self):
        c, view, v, reg = rig(covers=("SEGMENTS",)); self.assertEqual(self.go(view, v, reg)[0], False)               # none by default
        reg.grant("AUTH-X"); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); self.assertEqual(self.go(view, v, reg, now=1), (True, "EXEMPT_COVERAGE_ONLY")); self.assertEqual(self.go(view, v, reg, now=5)[0], False)
        reg.revoke("AUTH-X"); self.assertEqual(self.go(view, v, reg, now=1)[0], False)
        c, view, v, reg = rig(covers=("SEGMENTS",), l2="FAIL"); reg.grant("AUTH-X"); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); self.assertEqual(self.go(view, v, reg, now=1)[0], False)
    def test_6_each_term_is_load_bearing_removing_it_lets_the_matching_bad_case_through(self):
        def without(t): return tuple(x for x in ALL if x != t)
        c, view, v, reg = rig(); reg.revoke("AUTH-1"); self.assertTrue(self.go(view, v, reg, checks=without("authority"))[0])
        c, view, v, reg = rig(kinds=("SEGMENTS",)); self.assertTrue(self.go(view, v, reg, checks=without("binding"))[0])
        c, view, v, reg = rig(); self.assertTrue(self.go(view, v, reg, scope="EURUSD", checks=without("applicable"))[0])
        c, view, v, reg = rig(covers=("SEGMENTS",)); self.assertFalse(self.go(view, v, reg, checks=without("fresh"))[0]); self.assertTrue(self.go(view, v, reg, checks=tuple(x for x in ALL if x not in ("fresh", "union")))[0])      # R91: "union" is now a SECOND guard for the same case, so removing "fresh" alone no longer lets it through (disclosed redundancy); removing both does
        c, view, v, reg = rig(); self.assertEqual(self.go(view, v, Registry(), checks=without("durable")), (False, "OBLIGATION_NOT_DURABLE"))      # documented: a missing row cannot be allowed by any model path (this control is structural, not a bypass)
    def test_7_the_real_core_cut_before_the_mark_recovered_as_segments_only_is_refused_after_rebuild(self):
        c, view, v, reg = rig(covers=("SEGMENTS",)); p = v.prove(view, "K"); rb = R86.RealView(R86.rebuilt(c), ("SEGMENTS",)); self.assertEqual(self.go(rb, v, reg.copy(), proof=p)[0], False)
    # ---- R89 (Manager repro on the R88 model: ROWS-only coverage with SEGMENTS explicitly required for K and ROWS exempted until 5 was ALLOWED at 1 as EXEMPT_COVERAGE_ONLY, also for EMPTY coverage; a full-coverage use with an authority that was never granted passed) ----
    def seg_rig(self, covers):
        c, view, v, reg = rig(covers=covers); c.require_coverage("K", "SEGMENTS"); reg.grant("AUTH-X"); return c, view, v, reg
    def test_8_an_exemption_cannot_mask_a_kind_it_does_not_name_including_empty_coverage(self):
        for covers in (("ROWS",), ()):
            c, view, v, reg = self.seg_rig(covers); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); self.assertEqual(self.go(view, v, reg, now=1)[0], False, covers)
        c, view, v, reg = self.seg_rig(("ROWS",)); reg.exempt("K", ("ROWS", "SEGMENTS"), "AUTH-X", expires=5); self.assertEqual(self.go(view, v, reg, now=1), (True, "EXEMPT_COVERAGE_ONLY"))      # naming the exact uncovered kind is what allows it
        c, view, v, reg = self.seg_rig(("SEGMENTS",)); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); self.assertEqual(self.go(view, v, reg, now=1), (True, "EXEMPT_COVERAGE_ONLY"))
    def test_9_an_authority_never_granted_or_revoked_is_refused_for_the_obligation_and_the_exemption(self):
        c, view, v, reg = rig(); reg.live.discard("AUTH-1"); self.assertEqual(self.go(view, v, reg), (False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"))
        c, view, v, reg = self.seg_rig(("SEGMENTS",)); reg.exempt("K", ("ROWS",), "AUTH-UNKNOWN", expires=5); self.assertEqual(self.go(view, v, reg, now=1)[0], False)
        reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); reg.revoke("AUTH-X"); self.assertEqual(self.go(view, v, reg, now=1)[0], False)
    def test_10_bounds_subject_scope_and_failed_l2_are_each_exact(self):
        c, view, v, reg = self.seg_rig(("SEGMENTS",)); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5, starts=2)
        self.assertEqual([self.go(view, v, reg, now=n)[0] for n in (1, 2, 4, 5, 6)], [False, True, True, False, False])      # [starts, expires): expiry at 5 is excluded
        self.assertEqual(self.go(view, v, reg, key="OTHER", now=3)[0], False); self.assertEqual(self.go(view, v, reg, scope="EURUSD", now=3)[0], False)
        c, view, v, reg = self.seg_rig(("SEGMENTS",)); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5); self.assertEqual(self.go(view, v, reg, now=1, proof=None)[0], False)
    def test_11_a_stale_registry_restore_is_detected_and_repeated_recovery_is_deterministic(self):
        c, view, v, reg = self.seg_rig(("SEGMENTS",)); reg.exempt("K", ("ROWS",), "AUTH-X", expires=5); stale = reg.copy(); reg.revoke("AUTH-X"); latest = reg.epoch
        self.assertEqual(self.go(view, v, stale, now=1)[0], True)                                                   # the stale copy alone would allow ...
        self.assertEqual(use(view, "K", "XAUUSD", stale, v, v.prove(view, "K"), 1, epoch=latest), (False, "REGISTRY_STALE_HELD"))      # ... but the epoch supplied from OUTSIDE exposes it
        r1, r2 = reg.copy(), reg.copy().copy(); self.assertEqual([self.go(view, v, r, now=1) for r in (reg, r1, r2)], [self.go(view, v, reg, now=1)] * 3)
        c, view, v, empty = rig(); self.assertEqual(self.go(view, v, Registry()), (False, "OBLIGATION_NOT_DURABLE"))      # interrupted before the obligation was written: nothing is exposed
if __name__ == "__main__": unittest.main()
class Union(unittest.TestCase):
    """R91 item F (C1 DESIGN/TEST ONLY; no runtime trigger, no activation; D3 provisional). Cross the recorded obligation kinds with the covers; the strict expectation is computed from the SET RULE (allowed iff ROWS and every recorded kind are covered), independent of `use`."""
    KINDS = (("ROWS",), ("ROWS", "SEGMENTS")); COVERS = ((), ("ROWS",), ("SEGMENTS",), ("ROWS", "SEGMENTS"))
    def test_12_union_of_recorded_obligations_and_core_required_coverage_is_enforced_for_every_kinds_by_covers_cell_and_rows_only_stays_valid(self):
        seen = {}
        for kinds in self.KINDS:
            for covers in self.COVERS:
                c, view, v, reg = rig(covers=covers, kinds=kinds); got = T().go(view, v, reg)[0]; want = {"ROWS"} | set(kinds) <= set(covers); seen[(kinds, covers)] = got; self.assertEqual(got, want, (kinds, covers))
        self.assertTrue(seen[(("ROWS",), ("ROWS",))])      # a valid ROWS-only obligation covered by ROWS is preserved
        self.assertFalse(seen[(("ROWS", "SEGMENTS"), ("ROWS",))])      # the R88 limit: SEGMENTS recorded, ROWS only covered
    def test_13_the_union_term_is_load_bearing_and_core_required_kinds_join_the_recorded_ones(self):
        c, view, v, reg = rig(covers=("ROWS",), kinds=("ROWS", "SEGMENTS")); without = tuple(x for x in ALL if x != "union"); self.assertTrue(T().go(view, v, reg, checks=without)[0]); self.assertFalse(T().go(view, v, reg)[0])
        c, view, v, reg = rig(covers=("ROWS",), kinds=("ROWS",)); c.require_coverage("K", "SEGMENTS"); self.assertFalse(T().go(view, v, reg)[0])      # a Core-required kind the record does not name still binds
    def test_14_authority_none_or_empty_after_grant_and_record_and_a_true_time_are_refused_and_each_strict_route_is_a_real_failure(self):
        for auth in (None, ""):
            c, view, v, reg = rig(); reg.rows["K"]["authority"] = auth; self.assertEqual(T().go(view, v, reg), (False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"), auth)
        c, view, v, reg = T().seg_rig(("ROWS",)); reg.exempt("K", ("SEGMENTS",), "AUTH-X", expires=5); self.assertEqual(T().go(view, v, reg, now=1), (True, "EXEMPT_COVERAGE_ONLY")); self.assertEqual(T().go(view, v, reg, now=True), (True, "EXEMPT_COVERAGE_ONLY"))      # DOCUMENTED: bool is an int in Python (True == 1); the MODEL does not type-check times: a runtime activation would have to (named, not closed)
        reg.exempt("K", ("SEGMENTS",), "UNRELATED", expires=5); self.assertEqual(T().go(view, v, reg, now=1)[0], False)      # an exemption by an UNKNOWN authority never allows
        c, view, v, reg = T().seg_rig(("ROWS",)); reg.exempt("K", ("SEGMENTS",), "AUTH-X", expires=5); R86.C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5); self.assertFalse(T().go(view, v, reg, now=1)[0]); reg.revoke("AUTH-X"); self.assertFalse(T().go(view, v, reg, now=1)[0])
if __name__ == "__main__": unittest.main()
