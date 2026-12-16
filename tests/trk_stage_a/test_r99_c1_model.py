"""R99 S1 / item 8 (C1 DESIGN/MODEL AND CONTROLS ONLY, over the real Core view via the R88/R97/R98 rig: no activation, no coverage-policy change, no universal ROWS requirement, no award, no new authority; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim). The R98 model (`test_r98_c1_model.Reg3/use3`) is KEPT UNCHANGED as history and is asserted AS FOUND below.
REPRODUCED on R98 (class `FoundOnR98`): (1) an exemption row whose CLAIMED grant epoch (0) differs from the issuer's ACTUAL grant epoch (3) passes `use3` (EXEMPT_COVERAGE_ONLY) because `use3` tests `claimed >= ...` instead of proving the matching historical grant; (2) an unavailable independent anchor at the FINAL read raises `LookupError` instead of a typed hold; (3) a SEGMENTS-only obligation is refused by the inherited binding rule that hardcodes ROWS.
R99 `Reg4`/`use4` repair, MODEL only: (a) the registry keeps an independent GRANT HISTORY per authority (generation, grant epoch, revocation epoch) and an OBLIGATION HISTORY per key (epoch, digest); an exemption must match the REAL historical grant exactly (generation AND grant epoch), the grant must have been live at the issuance epoch, and the stored obligation digest must equal the obligation that EXISTED at the issuance epoch and still the current one (no retroactive permission through the digest of an inconsistent row); (b) EVERY unavailable read, including the final joint read, is a TYPED hold, for the base and the exempt path; (c) applicability is EXPLICIT: the required kinds are the Core mandatory kinds UNION the kinds the recorded obligation declares applicable. There is no blanket ROWS, no bypass of Core mandatory kinds (they must be recorded), and an unknown kind or an empty applicable set is held. The R98 30-mutation matrix, regrant, replacement, half-open expiry, replay, stale-L2 and interruption controls are carried over use4."""
import copy, unittest
from . import test_r98_c1_model as B3, test_r88_c1_obligation as O, test_r86_c1_real_core as R86, test_r85_c1_recompute as M85, test_r83_c1_preuse as P
from .test_r97_c1_model import LEGIT, bad_issuer, isint

dg = B3.dg
PRED4 = B3.PRED3 + ("issuer_history", "obligation_at_issue", "applicability", "final_read_typed")
NOT4 = lambda *p: tuple(x for x in PRED4 if x not in p)
class Reg4(B3.Reg3):
    """Reg3 + independent HISTORIES. `grant_log[a]` = [{gen, grant_epoch, revoked_epoch}] and `ob_log[key]` = [(epoch_from, digest)] are appended by the supported path only (a raw row cannot forge them)."""
    def __init__(self, history="H1"): super().__init__(history); self.grant_log = {}; self.ob_log = {}
    def grant(self, a):
        super().grant(a); self.grant_log.setdefault(a, []).append(dict(gen=self.gen[a], grant_epoch=self.epoch, revoked_epoch=None))
    def revoke(self, a, at=0):
        super().revoke(a, at)
        if self.grant_log.get(a): self.grant_log[a][-1]["revoked_epoch"] = self.epoch
    def record(self, key, kinds, authority, scope="XAUUSD", applicable=None):
        super().record(key, kinds, authority, scope); app = tuple(sorted(kinds if applicable is None else applicable)); self.rows[key]["app"] = app
        self.ob_log.setdefault(key, []).append((self.epoch, dg(self.rows[key])))
    def content(self): return dg(dict(base=super().content(), gl=self.grant_log, ol=self.ob_log))
class Anchor4(B3.Anchor):
    def publish(self, reg): self._v = (reg.epoch, reg.content(), reg.history)
def token4(view, key, reg, proof, anchor):
    r = view._replay(); return (reg.epoch, reg.content(), repr(r["health"].get(key)), repr(view._j.head()), getattr(proof, "head", None), getattr(proof, "key", None), anchor.get() if anchor is not None else None)
class RV4(R86.RealView):
    """the read surface over a REAL core; `mandatory` (a test seam) overrides the Core's mandatory kinds and is CARRIED into every recompute snapshot"""
    mandatory = None
    def required_coverage(self, k): return self.core.required_coverage(k) if self.mandatory is None else frozenset(self.mandatory)
    def snapshot(self):
        s = RV4(R86.rebuilt(self.core), self._covers); s.mandatory = self.mandatory; return s
def prove4(view, k, reg):
    """the R83 proof with the REQUIRED SET taken from the explicit applicability of the recorded obligation (no hardcoded ROWS)"""
    r = view._replay(); h = r["health"].get(k) or {}; head = view._j.head(); bad = []
    ob = reg.rows.get(k); req, why = applicability(view, ob) if ob is not None else (None, "OBLIGATION_NOT_DURABLE")
    if req is None: bad.append("APPLICABILITY_HELD:" + why)
    elif not req <= frozenset(h.get("covers") or ()): bad.append("COVERAGE_INCOMPLETE")
    if h.get("l1") != "PASS": bad.append("L1_NOT_PASS")
    if h.get("l2") != "PASS": bad.append("L2_NOT_PASS")
    if view.awaiting(k) or not isinstance(h.get("seq"), int) or h.get("seq") <= r["reverify"].get(k, -1): bad.append("REQUEST_NEWER_THAN_VERIFICATION")
    return P.Proof(k, not bad, bad, head)
class Verifier4:
    def __init__(self, reg): self._issued = {}; self.reg = reg
    def prove(self, view, key): p = prove4(view, key, self.reg); self._issued[id(p)] = p; return p
def use_recomputed4(view, key, proof, verifier, reg):
    try: snap = view.snapshot()
    except Exception: return False, "STATE_UNREADABLE_HELD"
    if not isinstance(proof, P.Proof): return False, "PROOF_MISSING"
    if verifier._issued.get(id(proof)) is not proof: return False, "PROOF_NOT_ISSUED_BY_VERIFIER"
    if proof.key != key: return False, "PROOF_FOR_ANOTHER_KEY"
    if proof.head != snap._j.head(): return False, "PROOF_HEAD_STALE"
    fresh = prove4(snap, key, reg)
    if (fresh.ok, fresh.reasons, fresh.head, fresh.key) != (proof.ok, proof.reasons, proof.head, proof.key): return False, "PROOF_CONTENT_DIFFERS_FROM_RECOMPUTE"
    if not fresh.ok: return False, "RECOMPUTED_PROOF_NOT_OK"
    return True, "OK"
def applicability(view, ob):
    """-> (required kinds | None, reason). EXPLICIT: Core mandatory kinds must be RECORDED (never bypassed) and are required; the declared applicable kinds are required; nothing else (no blanket ROWS)."""
    core = frozenset(view.required_coverage(ob["key"])); rec = set(ob["kinds"]); app = ob.get("app")
    if type(app) is not tuple or not app or not all(type(k) is str for k in app): return None, "OBLIGATION_APPLICABILITY_UNKNOWN_HELD"
    if not set(app) <= LEGIT or not rec <= LEGIT: return None, "OBLIGATION_UNKNOWN_KIND_HELD"
    if not set(app) <= rec or not core <= rec: return None, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"
    return core | frozenset(app), None
def history_problem(reg, ex, preds):
    if "issuer_history" in preds:
        ent = next((e for e in reg.grant_log.get(ex["authority"], []) if e["gen"] == ex["issuer_gen"]), None)
        if ent is None or ent["grant_epoch"] != ex["grant_epoch"] or not ent["grant_epoch"] <= ex["issued_epoch"] or (ent["revoked_epoch"] is not None and not ex["issued_epoch"] < ent["revoked_epoch"]): return "issuer_history"
    if "obligation_at_issue" in preds:
        then = [d for e, d in reg.ob_log.get(ex["key"], []) if e <= ex["issued_epoch"]]
        if not then or then[-1] != ex["ob"]: return "obligation_at_issue"
    return None
def use4(view, key, scope, reg, v, proof, now, preds=PRED4, epoch=None, anchor=None, hooks=None, tokenf=None):      # R100: `tokenf` is the (documented, default-preserving) seam for a stronger joint token
    """-> (allowed, reason). Every stage read is guarded; `hooks[stage]()` is the mutation seam of R98 (after_base, after_health, after_proof, after_exemption, before_promote)."""
    H = hooks or {}; hk = lambda s: H[s]() if s in H else None
    if "domain" in preds and (type(now) is not int or now < 0 or (epoch is not None and (type(epoch) is not int or epoch < 0))): return False, "TIME_OR_EPOCH_DOMAIN_HELD"
    ap = anchor if "anchor" in preds else None
    if "anchor" in preds:
        try: a = anchor.get() if anchor is not None else None
        except Exception: a = None
        if a is None: return False, "ANCHOR_UNAVAILABLE_HELD"
        if a != (reg.epoch, reg.content(), reg.history): return False, "ANCHOR_MISMATCH_HELD"
    try:
        tk = tokenf or (lambda *a: token4(*a[:5])); t0 = tk(view, key, reg, proof, ap, v); ob = reg.rows.get(key)
        if ob is None: return False, "OBLIGATION_NOT_DURABLE"
        if epoch is not None and reg.epoch != epoch: return False, "REGISTRY_STALE_HELD"
        if ob["authority"] not in reg.live or ob["authority"] in reg.revoked: return False, "OBLIGATION_AUTHORITY_NOT_AFFIRMATIVELY_CURRENT"
        if ob["scope"] != scope: return False, "OBLIGATION_NOT_APPLICABLE_TO_SCOPE"
        if "applicability" in preds:
            req, why = applicability(view, ob)
            if req is None: return False, why
        else: req = frozenset(view.required_coverage(key)) | frozenset(ob["kinds"]) | {"ROWS"}      # the R98 blanket shape (removal control only)
        got = frozenset((view._replay()["health"].get(key) or {}).get("covers") or ()); hk("after_base"); hk("after_health")
        ok, why = use_recomputed4(view, key, proof, v, reg); hk("after_proof")
        uncovered = req - got; res = None
        if ok and not uncovered: res = (True, "OK")
        elif not ok and not (why == "RECOMPUTED_PROOF_NOT_OK" and proof.reasons == ("COVERAGE_INCOMPLETE",)): return False, why
        elif not uncovered: return False, why
        else:
            ex = copy.deepcopy(reg.exemptions.get(key)); hk("after_exemption")
            if ex is None: return False, "EXEMPTION_MISSING"
            held = lambda p: (False, "EXEMPTION_MALFORMED:" + p)
            if B3.shape3(ex): return held("shape")
            if "kinds_legit" in preds and (len(set(ex["kinds"])) != len(ex["kinds"]) or not set(ex["kinds"]) <= LEGIT): return held("kinds_legit")
            if "exact_kinds" in preds and set(ex["kinds"]) != uncovered: return held("exact_kinds")
            if "exact_kinds" not in preds and not uncovered <= set(ex["kinds"]): return held("subset_floor")
            if "issuer" in preds and bad_issuer(ex["authority"]): return held("issuer")
            if "issuer_live_at_issuance" in preds and not (ex["grant_epoch"] <= ex["issued_epoch"] and ex["authority"] in reg.grant_epoch and reg.grant_epoch[ex["authority"]] >= ex["grant_epoch"]): return held("issuer_live_at_issuance")
            if "issuer_generation" in preds and reg.gen.get(ex["authority"]) != ex["issuer_gen"]: return held("issuer_generation")
            hp = history_problem(reg, ex, preds)
            if hp: return held(hp)
            if "bound_obligation" in preds and dg(ob) != ex["ob"]: return held("bound_obligation")
            if "history" in preds and ex["history"] != reg.history: return held("history")
            if "key" in preds and ex["key"] != key: return held("key")
            if "scope" in preds and ex["scope"] != scope: return held("scope")
            if "epoch" in preds and not (ex["issued_epoch"] <= reg.epoch): return held("epoch")
            if "authority_at_instant" in preds and (ex["authority"] not in reg.live or (ex["authority"] in reg.revoked and now >= reg.revoked_at.get(ex["authority"], 0))): return held("authority_at_instant")
            if "window" in preds and not (ex["starts"] <= now < ex["expires"]): return held("window")
            res = (True, "EXEMPT_COVERAGE_ONLY")
        hk("before_promote")
    except Exception: return False, "STATE_UNREADABLE_HELD"
    if "joint_token" in preds:
        if "final_read_typed" in preds:
            try: t1 = tk(view, key, reg, proof, ap, v)
            except Exception: return False, "FINAL_READ_UNAVAILABLE_HELD"
        else: t1 = tk(view, key, reg, proof, ap, v)      # removal control: the R98 shape raises
        if t1 != t0: return False, "CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION"
    return res

class Rig4(B3.Rig3):
    def __init__(self, covers=("SEGMENTS",), kinds=("ROWS", "SEGMENTS"), history="H1", applicable=None):
        self.c = R86.real(l2="PASS"); self.view = RV4(self.c, covers); self.reg = Reg4(history); self.v = Verifier4(self.reg); self.reg.grant("AUTH-1"); self.reg.record("K", kinds, "AUTH-1", applicable=applicable); self.reg.grant("X"); self.anchor = Anchor4(); self.anchor.publish(self.reg)
    def use(self, now=1, preds=PRED4, reg=None, scope="XAUUSD", proof=None, epoch=None, anchor="own", hooks=None):
        return use4(self.view, "K", scope, reg or self.reg, self.v, proof or self.v.prove(self.view, "K"), now, preds, epoch, self.anchor if anchor == "own" else anchor, hooks, getattr(self, "tokenf", None))
def raw4(r, **over):
    row = dict(kinds=("ROWS",), authority="X", expires=5, starts=0, key="K", scope="XAUUSD", issued_epoch=0, issuer_gen=1, grant_epoch=0, ob=dg(r.reg.rows["K"]), history=r.reg.history); row.update(over); r.reg.raw_exempt("K", **row); r.anchor.publish(r.reg)

class FoundOnR98(unittest.TestCase):
    """the Manager's three reproductions, asserted AS FOUND on the UNCHANGED R98 model"""
    def test_1_a_claimed_grant_epoch_zero_against_an_actual_grant_epoch_three_passes_use3(self):
        r = B3.Rig3(); B3.raw3(r); self.assertEqual(r.reg.grant_epoch["X"], 3); self.assertEqual(r.reg.exemptions["K"]["grant_epoch"], 0); self.assertEqual(r.reg.exemptions["K"]["issued_epoch"], 0)
        self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY"))      # AS FOUND: use3 compares >= and never proves the matching historical grant
    def test_2_the_final_read_with_the_anchor_down_raises_lookuperror_on_r98(self):
        r = B3.Rig3(); r.exempt(("ROWS",), "X", 5)
        with self.assertRaises(LookupError): r.use(hooks={"before_promote": lambda: setattr(r.anchor, "down", True)})
    def test_3_a_segments_only_obligation_is_refused_by_the_inherited_rows_binding(self):
        self.assertEqual(B3.Rig3(kinds=("SEGMENTS",)).use(), (False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"))

class HistoricalGrant(unittest.TestCase):
    def test_4_the_inconsistent_row_is_held_and_each_history_term_is_load_bearing_alone(self):
        r = Rig4(); raw4(r); self.assertEqual(r.reg.grant_epoch["X"], 3); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:issuer_history"))      # claimed grant epoch 0, actual 3
        self.assertEqual(r.use(preds=NOT4("issuer_history")), (False, "EXEMPTION_MALFORMED:obligation_at_issue"), "issued at epoch 0 BEFORE any obligation existed")
        self.assertTrue(r.use(preds=NOT4("obligation_at_issue", "issuer_history"))[0], "removing the two history terms lets the inconsistent row through (the R98 behaviour)")
        raw4(r, issued_epoch=r.reg.epoch, ob=r.reg.ob_log["K"][-1][1]); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:issuer_history")); self.assertTrue(r.use(preds=NOT4("issuer_history"))[0], "removing ONLY issuer_history lets the claimed-vs-actual grant mismatch through")
        raw4(r, issued_epoch=r.reg.epoch, grant_epoch=3, ob=r.reg.ob_log["K"][-1][1]); self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY"), "the SAME row with the TRUE historical grant epoch passes (the control is not a blanket refusal)")
        raw4(r, issued_epoch=r.reg.epoch, grant_epoch=3, ob="0" * 64); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:obligation_at_issue"))
    def test_5_the_supported_path_passes_and_a_grant_that_was_revoked_before_issuance_or_issued_later_is_held(self):
        r = Rig4(); r.exempt(("ROWS",), "X", 5); self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY")); self.assertEqual(r.reg.exemptions["K"]["grant_epoch"], r.reg.grant_log["X"][0]["grant_epoch"])
        r = Rig4(); e = r.reg.epoch; raw4(r, grant_epoch=3, issued_epoch=2, ob=r.reg.ob_log["K"][-1][1]); self.assertIn(r.use()[1], ("EXEMPTION_MALFORMED:issuer_live_at_issuance", "EXEMPTION_MALFORMED:issuer_history"), "the grant (epoch 3) did not precede the issuance (epoch 2)"); self.assertFalse(r.use(preds=NOT4("issuer_live_at_issuance"))[0]); self.assertEqual(r.use(preds=NOT4("issuer_live_at_issuance")), (False, "EXEMPTION_MALFORMED:issuer_history"))
        r = Rig4(); r.mut(lambda: r.reg.revoke("X", at=9)); r.mut(lambda: r.reg.grant("X")); raw4(r, issuer_gen=1, grant_epoch=3, issued_epoch=r.reg.epoch, ob=r.reg.ob_log["K"][-1][1]); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:issuer_generation"))
        r = Rig4(); r.exempt(("ROWS",), "X", 5); r.reg.grant_log["X"][0]["grant_epoch"] += 1; r.anchor.publish(r.reg); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:issuer_history"), "a tampered history entry no longer matches the stored row")
    def test_6_the_obligation_digest_must_be_the_one_that_existed_at_issuance_not_only_the_current_one(self):
        r = Rig4(); r.exempt(("ROWS",), "X", 5); first = r.reg.exemptions["K"]["ob"]
        r.mut(lambda: r.reg.record("K", ("ROWS", "SEGMENTS"), "AUTH-1")); self.assertEqual(r.use()[0], True, "an identical re-record keeps the digest")
        r.mut(lambda: r.reg.record("K", ("ROWS", "SEGMENTS"), "AUTH-1", scope="XAUUSD", applicable=("ROWS", "SEGMENTS")))
        r.mut(lambda: r.reg.rows["K"].update(authority="AUTH-1")); self.assertEqual(r.reg.exemptions["K"]["ob"], first)

class FinalRead(unittest.TestCase):
    STAGES = ("after_base", "after_health", "after_proof", "after_exemption", "before_promote")
    def test_7_an_unavailable_final_read_is_a_typed_hold_for_the_exempt_and_the_base_path_and_removal_restores_the_raise(self):
        def mkex():
            r = Rig4(); r.exempt(("ROWS",), "X", 5); return r
        for mk, label in ((mkex, "exempt"), (lambda: Rig4(covers=("ROWS", "SEGMENTS")), "base")):
            r = mk(); got = r.use(hooks={"before_promote": lambda: setattr(r.anchor, "down", True)}); self.assertEqual(got, (False, "FINAL_READ_UNAVAILABLE_HELD"), label)
            r = mk();
            with self.assertRaises(LookupError): r.use(preds=NOT4("final_read_typed"), hooks={"before_promote": lambda: setattr(r.anchor, "down", True)})      # the control can fail
            r = mk(); self.assertTrue(r.use()[0], label + " restored")
    def test_8_a_view_that_raises_at_any_stage_is_a_typed_hold_and_30_mutations_hold_at_every_stage(self):
        r = Rig4(); r.exempt(("ROWS",), "X", 5)
        def boom(): raise OSError("store down")
        for st in self.STAGES: self.assertIn(r.use(hooks={st: boom}), ((False, "STATE_UNREADABLE_HELD"),), st)
        n = 0
        for name in ("revoke", "regrant", "replace", "coverage", "proof", "unrelated_epoch"):
            for st in self.STAGES:
                r = Rig4(); r.exempt(("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); m = B3.Joint().mutations(r)[name]
                got = r.use(proof=p, hooks={st: m}); self.assertFalse(got[0], (name, st, got)); n += 1
        self.assertEqual(n, 30)
    def test_9_without_the_joint_token_the_late_mutations_pass_so_the_control_can_fail(self):
        r = Rig4(); r.exempt(("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); m = B3.Joint().mutations(r)["replace"]
        self.assertTrue(r.use(proof=p, hooks={"before_promote": m}, preds=NOT4("joint_token"))[0])
        r = Rig4(); r.exempt(("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); m = B3.Joint().mutations(r)["replace"]
        self.assertEqual(r.use(proof=p, hooks={"before_promote": m}), (False, "CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION"))

class Applicability(unittest.TestCase):
    def test_10_a_legitimately_non_row_obligation_passes_with_its_own_coverage_and_holds_without_it(self):
        r = Rig4(covers=("SEGMENTS",), kinds=("SEGMENTS",)); self.assertEqual(r.use(), (True, "OK"), "SEGMENTS-only obligation, SEGMENTS covered: no blanket ROWS")
        r = Rig4(covers=("ROWS",), kinds=("SEGMENTS",)); self.assertEqual(r.use(), (False, "EXEMPTION_MISSING"), "ROWS covered does not satisfy a SEGMENTS obligation")
        r = Rig4(covers=("SEGMENTS",), kinds=("SEGMENTS",)); self.assertEqual(B3.Rig3(covers=("SEGMENTS",), kinds=("SEGMENTS",)).use(), (False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"), "the R98 model held the same obligation")
    def test_11_mixed_unknown_and_exact_uncovered_kinds(self):
        r = Rig4(covers=("SEGMENTS",), kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",)); self.assertEqual(r.use(), (True, "OK"), "mixed: ROWS recorded but declared not applicable")
        r = Rig4(covers=("SEGMENTS",), kinds=("ROWS", "SEGMENTS")); self.assertEqual(r.use(), (False, "EXEMPTION_MISSING"), "mixed: both applicable, ROWS uncovered"); r.exempt(("ROWS",), "X", 5); self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY"))
        r = Rig4(); r.exempt(("SEGMENTS",), "X", 5); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:exact_kinds"), "an exemption for a covered kind is not the exact uncovered set")
        r = Rig4(covers=("ROWS", "SEGMENTS")); r.reg.rows["K"]["app"] = ("ROWS", "WEIRD"); r.anchor.publish(r.reg); self.assertEqual(r.use(), (False, "OBLIGATION_UNKNOWN_KIND_HELD"))
        r = Rig4(covers=("ROWS", "SEGMENTS")); r.reg.rows["K"]["app"] = (); r.anchor.publish(r.reg); self.assertEqual(r.use(), (False, "OBLIGATION_APPLICABILITY_UNKNOWN_HELD"))
        r = Rig4(covers=("ROWS", "SEGMENTS")); del r.reg.rows["K"]["app"]; r.anchor.publish(r.reg); self.assertEqual(r.use(), (False, "OBLIGATION_APPLICABILITY_UNKNOWN_HELD"), "an obligation that does not declare applicability is unknown, never assumed ROWS")
        r = Rig4(covers=("ROWS", "SEGMENTS"), applicable=("ROWS",), kinds=("ROWS", "SEGMENTS")); r.reg.rows["K"]["app"] = ("ROWS", "SEGMENTS", "ROWS"); r.anchor.publish(r.reg); self.assertEqual(r.use()[0], True)
    def test_12_core_mandatory_kinds_cannot_be_bypassed_by_a_narrower_obligation(self):
        r = Rig4(covers=("SEGMENTS",), kinds=("SEGMENTS",)); saved = None
        try:
            r.view.mandatory = frozenset({"ROWS", "SEGMENTS"})      # the Core makes ROWS mandatory
            self.assertEqual(r.use(), (False, "OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS"), "an obligation that does not record a Core-mandatory kind is held")
            r2 = Rig4(covers=("SEGMENTS",), kinds=("ROWS", "SEGMENTS"), applicable=("SEGMENTS",)); r2.view.mandatory = frozenset({"ROWS", "SEGMENTS"})
            self.assertEqual(r2.use(), (False, "EXEMPTION_MISSING"), "declaring ROWS not applicable does not drop the Core-mandatory ROWS (it is uncovered, so only an exact exemption could release it)")
        finally: r.view.mandatory = saved
    def test_13_removal_control_the_blanket_rows_shape_holds_the_legitimate_non_row_obligation_again(self):
        r = Rig4(covers=("SEGMENTS",), kinds=("SEGMENTS",)); self.assertEqual(r.use(), (True, "OK")); self.assertEqual(r.use(preds=NOT4("applicability")), (False, "EXEMPTION_MISSING"))      # the applicability term is what admits the legitimate non-row case

class Carried(unittest.TestCase):
    def test_14_half_open_expiry_replay_regrant_replacement_stale_l2_and_the_four_interruption_points(self):
        r = Rig4(); r.exempt(("ROWS",), "X", 5, starts=2); self.assertEqual([r.use(now=n)[0] for n in (1, 2, 4, 5, 6)], [False, True, True, False, False])
        before = copy.deepcopy(r.reg.__dict__); [r.use(reg=r.reg.copy()) for _ in range(3)]; self.assertEqual(before, r.reg.__dict__, "a use and a replay are read-only")
        r = Rig4(); r.exempt(("ROWS",), "X", 5); r.mut(lambda: r.reg.grant("X")); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:issuer_generation"))
        r = Rig4(); r.exempt(("ROWS",), "X", 5); r.mut(lambda: r.reg.grant("Z")); r.exempt(("ROWS",), "Z", 5); self.assertTrue(r.use()[0]); r.mut(lambda: r.reg.revoke("Z", at=0)); self.assertFalse(r.use()[0])
        r = Rig4(covers=("ROWS", "SEGMENTS")); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p), (True, "OK")); R86.C24.ver(r.c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)
        self.assertFalse(r.use(proof=p)[0]); self.assertEqual(tuple(r.view._replay()["health"]["K"]["covers"]), ("ROWS", "SEGMENTS")); R86.C24.ver(r.c, "K", version="1", req="REQUIRED", l2="PASS", l1="PASS", at=12, age=5); self.assertFalse(r.use(proof=p)[0]); self.assertEqual(r.use(), (True, "OK"))
        for point in range(4):
            q = Rig4.__new__(Rig4); q.c = R86.real(l2="PASS"); q.view = RV4(q.c, ("SEGMENTS",)); q.reg = Reg4(); q.v = Verifier4(q.reg); q.anchor = Anchor4()
            steps = [lambda: q.reg.grant("AUTH-1"), lambda: q.reg.record("K", ("ROWS", "SEGMENTS"), "AUTH-1"), lambda: (q.reg.grant("X"), q.reg.exempt("K", ("ROWS",), "X", 5)), lambda: q.anchor.publish(q.reg)]
            for s in steps[:point]: s()
            self.assertFalse(q.use()[0], point)
        for s in steps[point:]: s()
        self.assertEqual(q.use(), (True, "EXEMPT_COVERAGE_ONLY"))
if __name__ == "__main__": unittest.main()
