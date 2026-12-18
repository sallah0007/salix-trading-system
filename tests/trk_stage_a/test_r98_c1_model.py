"""R98 S1 / item 7 (C1 DESIGN/MODEL AND CONTROLS ONLY, over the real Core view via the R88/R97 rig: no activation, no universal ROWS requirement, no award, no new authority; SIM; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim). The R97 model (`test_r97_c1_model.Registry2/use2`) is KEPT UNCHANGED as history.
REPRODUCED on the R97 model (asserted as found in `Found`): an exemption written BEFORE its issuer is granted passes once the issuer is granted later (retroactive approval); `issued_epoch=-1` passes; `now=True` passes. Future epoch, wrong kinds (SEGMENTS) and a revoked issuer are held.
R98 `Reg3`/`use3` repair, in the MODEL only: (1) exact domain: `now` and every epoch are non-bool non-negative ints; (2) the issuer must be live AT ISSUANCE (the supported path refuses otherwise) and the stored row carries the issuer GENERATION, the grant must be no later than the issuance epoch, and a regrant (new generation) or replacement invalidates the row;
(3) the row is bound to the exact obligation (digest of key, kinds, authority, scope) and to its history id; (4) an INDEPENDENT anchor (epoch + content digest + history id, published through a separate code path) must be available and equal to the registry's current content; missing anchor holds (equal counters in different histories differ in content digest);
(5) ONE joint decision: approval, Health coverage, authority and proof are read at one `now`; evidence is read in stages and a joint token (registry epoch/digest, Health record, journal head, proof head, anchor) is re-read immediately before promotion: any change between the evidence reads and promotion HOLDS (`CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION`)."""
import copy, hashlib, json, unittest
from . import test_r88_c1_obligation as O, test_r86_c1_real_core as R86, test_r85_c1_recompute as M85, test_r83_c1_preuse as P
from .test_r97_c1_model import Rig2, Registry2, LEGIT, bad_issuer, isint

def dg(o): return hashlib.sha256(json.dumps(o, sort_keys=True, default=repr, separators=(",", ":")).encode()).hexdigest()
PRED3 = ("domain", "shape", "kinds_legit", "exact_kinds", "issuer", "issuer_live_at_issuance", "issuer_generation", "bound_obligation", "history", "key", "scope", "epoch", "authority_at_instant", "window", "anchor", "joint_token")
KEYS3 = {"kinds", "authority", "expires", "starts", "key", "scope", "issued_epoch", "issuer_gen", "grant_epoch", "ob", "history"}
def shape3(ex):
    if type(ex) is not dict or set(ex) != KEYS3: return "shape"
    if type(ex["kinds"]) is not tuple or not all(type(k) is str for k in ex["kinds"]): return "shape"
    if not all(isint(ex[k]) and ex[k] >= 0 for k in ("starts", "expires", "issued_epoch", "issuer_gen", "grant_epoch")): return "shape"
    if not all(type(ex[k]) is str and ex[k] for k in ("key", "scope", "ob", "history")): return "shape"
    return None
class Reg3(Registry2):
    def __init__(self, history="H1"): super().__init__(); self.history = history; self.gen = {}; self.grant_epoch = {}; self.revoked_epoch = {}
    def grant(self, a):
        super().grant(a); self.gen[a] = self.gen.get(a, 0) + 1; self.grant_epoch[a] = self.epoch; self.revoked.discard(a)
    def revoke(self, a, at=0): super().revoke(a, at); self.revoked_epoch[a] = self.epoch
    def exempt(self, key, kinds, authority, expires, starts=0, scope="XAUUSD"):
        if bad_issuer(authority): raise ValueError("issuer")
        if authority not in self.live or authority in self.revoked: raise ValueError("issuer_live_at_issuance")      # no exemption by an issuer that is not granted NOW
        ob = self.rows.get(key)
        if ob is None: raise ValueError("no_obligation")
        ex = dict(kinds=tuple(kinds), authority=authority, expires=expires, starts=starts, key=key, scope=scope, issued_epoch=self.epoch, issuer_gen=self.gen[authority], grant_epoch=self.grant_epoch[authority], ob=dg(ob), history=self.history)
        if shape3(ex): raise ValueError("shape")
        if len(set(ex["kinds"])) != len(ex["kinds"]) or not set(ex["kinds"]) <= LEGIT or not ex["kinds"]: raise ValueError("kinds_legit")
        self.exemptions[key] = ex; self.epoch += 1
    def content(self): return dg(dict(rows=self.rows, ex=self.exemptions, live=sorted(self.live), rev=sorted(self.revoked), at=self.revoked_at, gen=self.gen, ge=self.grant_epoch, epoch=self.epoch, history=self.history))
class Anchor:
    """an INDEPENDENT epoch/content witness: published through its own path and read back; `down` models an unavailable source"""
    def __init__(self): self._v = None; self.down = False
    def publish(self, reg): self._v = (reg.epoch, reg.content(), reg.history)
    def get(self):
        if self.down or self._v is None: raise LookupError("anchor unavailable")
        return self._v
def token(view, key, reg, proof, anchor):
    r = view._replay(); return (reg.epoch, reg.content(), repr(r["health"].get(key)), repr(view._j.head()), getattr(proof, "head", None), getattr(proof, "key", None), anchor.get() if anchor is not None else None)
def use3(view, key, scope, reg, v, proof, now, preds=PRED3, epoch=None, anchor=None, hooks=None):
    """-> (allowed, reason). `hooks[stage]()` is called after each evidence stage (a test seam for a mutation BETWEEN reads); `before_promote` is the last."""
    H = hooks or {}; hk = lambda s: H[s]() if s in H else None
    if "domain" in preds and (type(now) is not int or now < 0 or (epoch is not None and (type(epoch) is not int or epoch < 0))): return False, "TIME_OR_EPOCH_DOMAIN_HELD"
    if "anchor" in preds:
        try: a = anchor.get() if anchor is not None else None
        except Exception: a = None
        if a is None: return False, "ANCHOR_UNAVAILABLE_HELD"
        if a != (reg.epoch, reg.content(), reg.history): return False, "ANCHOR_MISMATCH_HELD"
    try: t0 = token(view, key, reg, proof, anchor if "anchor" in preds else None)
    except Exception: return False, "STATE_UNREADABLE_HELD"
    plain = copy.copy(reg); plain.exemptions = {}
    ok0, why0 = O.use(view, key, scope, plain, v, proof, now, O.ALL, epoch); hk("after_base")
    if ok0 or why0 != "RECOMPUTED_PROOF_NOT_OK":
        if ok0 and "joint_token" in preds:
            hk("before_promote")
            if token(view, key, reg, proof, anchor if "anchor" in preds else None) != t0: return False, "CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION"
        return ok0, why0
    snap = P.prove(view, key); got = frozenset((view._replay()["health"].get(key) or {}).get("covers") or ()); ob = reg.rows[key]; hk("after_health")
    req = frozenset(view.core.required_coverage(key)) | frozenset(ob["kinds"]) | {"ROWS"}; uncovered = req - got
    ok, why = M85.use_recomputed(view, key, proof, v, factory=lambda c: R86.RealView(R86.rebuilt(c.core), c._covers)); hk("after_proof")
    if not (ok or (why == "RECOMPUTED_PROOF_NOT_OK" and snap.reasons == ("COVERAGE_INCOMPLETE",))) or not uncovered: return False, why0
    ex = copy.deepcopy(reg.exemptions.get(key)); hk("after_exemption")
    if ex is None: return False, "EXEMPTION_MISSING"
    held = lambda p: (False, "EXEMPTION_MALFORMED:" + p)
    if shape3(ex): return held("shape")      # structural floor (named; not removable)
    if "kinds_legit" in preds and (len(set(ex["kinds"])) != len(ex["kinds"]) or not set(ex["kinds"]) <= LEGIT): return held("kinds_legit")
    if "exact_kinds" in preds and set(ex["kinds"]) != uncovered: return held("exact_kinds")
    if "exact_kinds" not in preds and not uncovered <= set(ex["kinds"]): return held("subset_floor")
    if "issuer" in preds and bad_issuer(ex["authority"]): return held("issuer")
    if "issuer_live_at_issuance" in preds and not (ex["grant_epoch"] <= ex["issued_epoch"] and ex["authority"] in reg.grant_epoch and reg.grant_epoch[ex["authority"]] >= ex["grant_epoch"]): return held("issuer_live_at_issuance")      # the grant must PRECEDE the issuance (no retroactive approval from a later grant)
    if "issuer_generation" in preds and reg.gen.get(ex["authority"]) != ex["issuer_gen"]: return held("issuer_generation")      # a regrant or replacement is a new generation
    if "bound_obligation" in preds and dg(ob) != ex["ob"]: return held("bound_obligation")
    if "history" in preds and ex["history"] != reg.history: return held("history")
    if "key" in preds and ex["key"] != key: return held("key")
    if "scope" in preds and ex["scope"] != scope: return held("scope")
    if "epoch" in preds and not (ex["issued_epoch"] <= reg.epoch): return held("epoch")
    if "authority_at_instant" in preds and (ex["authority"] not in reg.live or (ex["authority"] in reg.revoked and now >= reg.revoked_at.get(ex["authority"], 0))): return held("authority_at_instant")
    if "window" in preds and not (ex["starts"] <= now < ex["expires"]): return held("window")
    hk("before_promote")
    if "joint_token" in preds and token(view, key, reg, proof, anchor if "anchor" in preds else None) != t0: return False, "CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION"
    return True, "EXEMPT_COVERAGE_ONLY"
NOT3 = lambda *p: tuple(x for x in PRED3 if x not in p)

class Rig3:
    def __init__(self, covers=("SEGMENTS",), kinds=("ROWS", "SEGMENTS"), history="H1"):
        self.c = R86.real(l2="PASS"); self.view = R86.RealView(self.c, covers); self.v = M85.Verifier(); self.reg = Reg3(history); self.reg.grant("AUTH-1"); self.reg.record("K", kinds, "AUTH-1"); self.reg.grant("X"); self.anchor = Anchor(); self.anchor.publish(self.reg)
    def exempt(self, *a, **k): self.reg.exempt("K", *a, **k); self.anchor.publish(self.reg)
    def mut(self, f): f(); self.anchor.publish(self.reg)      # a legitimate, announced mutation (the anchor follows)
    def use(self, now=1, preds=PRED3, reg=None, scope="XAUUSD", proof=None, epoch=None, anchor="own", hooks=None):
        return use3(self.view, "K", scope, reg or self.reg, self.v, proof or self.v.prove(self.view, "K"), now, preds, epoch, self.anchor if anchor == "own" else anchor, hooks)
def raw3(r, **over):
    row = dict(kinds=("ROWS",), authority="X", expires=5, starts=0, key="K", scope="XAUUSD", issued_epoch=0, issuer_gen=1, grant_epoch=0, ob=dg(r.reg.rows["K"]), history=r.reg.history); row.update(over); r.reg.raw_exempt("K", **row); r.anchor.publish(r.reg)

class Found(unittest.TestCase):
    """the Manager's reproductions, asserted AS FOUND on the unchanged R97 model"""
    def test_1_exempt_before_grant_then_grant_passes_and_so_do_a_negative_epoch_and_now_true_while_the_rest_hold(self):
        r = Rig2(); r.reg = Registry2(); r.reg.grant("AUTH-1"); r.reg.record("K", ("ROWS", "SEGMENTS"), "AUTH-1")
        r.reg.exempt("K", ("ROWS",), "Y", 5); r.reg.grant("Y"); self.assertEqual(r.use(now=1, epoch=r.reg.epoch), (True, "EXEMPT_COVERAGE_ONLY"))      # RETROACTIVE approval (as found)
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5); r.reg.exemptions["K"]["issued_epoch"] = -1; self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY"))      # negative epoch passes (as found)
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5); self.assertEqual(r.use(now=True), (True, "EXEMPT_COVERAGE_ONLY"))      # bool time passes (as found)
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5); r.reg.exemptions["K"]["issued_epoch"] = 10 ** 6; self.assertFalse(r.use()[0])
        r = Rig2(); r.reg.exempt("K", ("SEGMENTS",), "X", 5); self.assertFalse(r.use()[0])
        r = Rig2(); r.reg.exempt("K", ("ROWS",), "X", 5); r.reg.revoke("X"); self.assertFalse(r.use()[0])

class Repaired(unittest.TestCase):
    def test_2_each_found_case_is_held_with_its_own_named_reason(self):
        r = Rig3()
        with self.assertRaises(ValueError) as e: r.reg.exempt("K", ("ROWS",), "Y", 5)
        self.assertEqual(str(e.exception), "issuer_live_at_issuance")      # the supported path refuses an exemption by a not-yet-granted issuer
        r.reg.raw_exempt("K", **dict(kinds=("ROWS",), authority="Y", expires=5, starts=0, key="K", scope="XAUUSD", issued_epoch=r.reg.epoch, issuer_gen=1, grant_epoch=r.reg.epoch + 1, ob=dg(r.reg.rows["K"]), history="H1"))      # the row as the R97 path would have stored it
        r.mut(lambda: r.reg.grant("Y")); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:issuer_live_at_issuance"))      # a LATER grant is not a retroactive approval
        r = Rig3(); r.exempt(("ROWS",), "X", 5); r.reg.exemptions["K"]["issued_epoch"] = -1; r.anchor.publish(r.reg); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:shape"))
        r = Rig3(); r.exempt(("ROWS",), "X", 5); self.assertEqual(r.use(now=True), (False, "TIME_OR_EPOCH_DOMAIN_HELD")); self.assertEqual(r.use(epoch=True), (False, "TIME_OR_EPOCH_DOMAIN_HELD")); self.assertEqual(r.use(epoch=-1), (False, "TIME_OR_EPOCH_DOMAIN_HELD")); self.assertEqual(r.use(now=1.0), (False, "TIME_OR_EPOCH_DOMAIN_HELD"))
        r = Rig3(); r.exempt(("ROWS",), "X", 5); r.reg.exemptions["K"]["issued_epoch"] = 10 ** 6; r.anchor.publish(r.reg); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:epoch"))
        r = Rig3(); r.exempt(("SEGMENTS",), "X", 5); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:exact_kinds"))
        r = Rig3(); r.exempt(("ROWS",), "X", 5); r.mut(lambda: r.reg.revoke("X", at=0)); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:authority_at_instant"))
        r = Rig3(); r.exempt(("ROWS",), "X", 5); self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY")); self.assertEqual(r.use(epoch=r.reg.epoch), (True, "EXEMPT_COVERAGE_ONLY"))
    def test_3_the_exemption_is_bound_to_obligation_issuer_generation_and_history(self):
        r = Rig3(); r.exempt(("ROWS",), "X", 5); self.assertTrue(r.use()[0])
        r.mut(lambda: r.reg.grant("X")); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:issuer_generation"))      # regranted (new generation): the old evidence is stale
        r = Rig3(); r.exempt(("ROWS",), "X", 5); r.mut(lambda: r.reg.record("K", ("ROWS", "SEGMENTS"), "AUTH-1", scope="XAUUSD")); self.assertTrue(r.use()[0])      # an identical obligation re-record keeps the digest
        r.mut(lambda: r.reg.rows["K"].update(authority="AUTH-1", kinds=("ROWS", "SEGMENTS", "X"))); self.assertFalse(r.use()[0])
        r = Rig3(); r.exempt(("ROWS",), "X", 5); r.mut(lambda: r.reg.exemptions["K"].update(history="OTHER")); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:history"))
        r = Rig3(); r.exempt(("ROWS",), "X", 5); r.mut(lambda: r.reg.grant("Z")); r.exempt(("ROWS",), "Z", 5); self.assertEqual(r.reg.exemptions["K"]["authority"], "Z"); self.assertTrue(r.use()[0])      # a REPLACEMENT is its own fresh, valid row
        r.mut(lambda: r.reg.revoke("Z", at=0)); self.assertFalse(r.use()[0], "the replaced-then-revoked issuer holds; the earlier X row does not come back")
    def test_4_equal_counters_in_different_histories_and_an_unavailable_anchor_hold(self):
        a = Rig3(history="H1"); a.exempt(("ROWS",), "X", 5); b = Rig3(history="H1"); b.exempt(("ROWS",), "X", 9)      # same epoch, different content
        self.assertEqual(a.reg.epoch, b.reg.epoch); self.assertNotEqual(a.reg.content(), b.reg.content())
        self.assertEqual(a.use(reg=b.reg), (False, "ANCHOR_MISMATCH_HELD"))      # A's independent anchor against B's registry
        c = Rig3(history="H2"); c.exempt(("ROWS",), "X", 5); self.assertEqual(a.use(reg=c.reg), (False, "ANCHOR_MISMATCH_HELD"))      # same content, different history id
        a.anchor.down = True; self.assertEqual(a.use(), (False, "ANCHOR_UNAVAILABLE_HELD")); a.anchor.down = False; self.assertTrue(a.use()[0])
        self.assertEqual(a.use(anchor=None), (False, "ANCHOR_UNAVAILABLE_HELD")); self.assertEqual(Rig3().use(anchor=Anchor()), (False, "ANCHOR_UNAVAILABLE_HELD"))
        rolled = a.reg.copy(); a.mut(lambda: a.reg.grant("W")); self.assertEqual(a.use(reg=rolled), (False, "ANCHOR_MISMATCH_HELD"))      # a rolled-back registry against the current anchor
        self.assertEqual(a.use(reg=a.reg.copy()), a.use())      # a faithful restart copy is accepted

class Necessity(unittest.TestCase):
    """each NEW predicate removed alone lets its bad case through; restoring it holds again; `shape` stays a named structural floor"""
    def test_5_every_new_predicate_is_load_bearing_alone(self):
        cases = {}
        def case(name, setup, pred, ok_without=True):
            r = Rig3(); setup(r); held = r.use(); wo = r.use(preds=NOT3(pred)); cases[name] = (held, wo)
            self.assertFalse(held[0], name); self.assertTrue(wo[0], name + ": removing ONLY " + pred + " must let the bad case through"); self.assertEqual(r.use(), held, name + " restored")
        case("retro", lambda r: (raw3(r, grant_epoch=99, issued_epoch=0)), "issuer_live_at_issuance")
        case("regrant", lambda r: (r.exempt(("ROWS",), "X", 5), r.mut(lambda: r.reg.grant("X"))), "issuer_generation")
        case("ob", lambda r: (r.exempt(("ROWS",), "X", 5), r.mut(lambda: r.reg.rows["K"].update(authority="X"))), "bound_obligation")
        case("history", lambda r: (r.exempt(("ROWS",), "X", 5), r.mut(lambda: r.reg.exemptions["K"].update(history="Q"))), "history")
        r = Rig3(); r.exempt(("ROWS",), "X", 5); self.assertTrue(r.use(now=True, preds=NOT3("domain"))[0]); self.assertEqual(r.use(now=True), (False, "TIME_OR_EPOCH_DOMAIN_HELD"))
        r = Rig3(); r.exempt(("ROWS",), "X", 5); r.reg.rows["K"]["kinds"] = ("ROWS", "SEGMENTS"); other = Rig3(history="H1"); other.exempt(("ROWS",), "X", 9)
        self.assertTrue(r.use(reg=other.reg, preds=NOT3("anchor"))[0]); self.assertFalse(r.use(reg=other.reg)[0])      # anchor removed: a different history with the same counters is accepted
        self.assertEqual(sorted(PRED3), sorted(set(PRED3)))
    def test_6_the_unsupported_missing_vs_malformed_split_and_exact_uncovered_set_both_ways_hold(self):
        for covers, right, wrong in ((("SEGMENTS",), ("ROWS",), ("SEGMENTS",)), (("ROWS",), ("SEGMENTS",), ("ROWS",))):
            r = Rig3(covers); r.exempt(right, "X", 5); self.assertEqual(r.use(), (True, "EXEMPT_COVERAGE_ONLY"))
            r = Rig3(covers); r.exempt(wrong, "X", 5); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:exact_kinds"))
            r = Rig3(covers); r.exempt(("ROWS", "SEGMENTS"), "X", 5); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:exact_kinds"))
        r = Rig3(); self.assertEqual(r.use(), (False, "EXEMPTION_MISSING")); r.reg.raw_exempt("K", kinds=("ROWS",)); r.anchor.publish(r.reg); self.assertEqual(r.use(), (False, "EXEMPTION_MALFORMED:shape"))

class Joint(unittest.TestCase):
    STAGES = ("after_base", "after_health", "after_proof", "after_exemption", "before_promote")
    def mutations(self, r):
        def revoke(): r.reg.revoke("X", at=0)
        def regrant(): r.reg.grant("X")
        def replace(): r.reg.exemptions["K"]["expires"] = 9
        def coverage(): r.view._covers = ("ROWS", "SEGMENTS")
        def proof(): R86.C24.ver(r.c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)
        def unrelated_epoch(): r.reg.grant("Z")
        return dict(revoke=revoke, regrant=regrant, replace=replace, coverage=coverage, proof=proof, unrelated_epoch=unrelated_epoch)
    def test_7_a_mutation_between_the_evidence_reads_and_promotion_holds_at_every_stage(self):
        n = 0
        for name in ("revoke", "regrant", "replace", "coverage", "proof", "unrelated_epoch"):
            for st in self.STAGES:
                r = Rig3(); r.exempt(("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); m = self.mutations(r)[name]
                got = r.use(proof=p, hooks={st: m}); self.assertFalse(got[0], (name, st, got)); n += 1
        self.assertEqual(n, 30)
    def test_8_removing_the_joint_token_lets_the_late_mutations_through_so_the_control_can_fail(self):
        passed = []
        for name in ("replace", "unrelated_epoch"):
            r = Rig3(); r.exempt(("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); got = r.use(proof=p, hooks={"before_promote": self.mutations(r)[name]}, preds=NOT3("joint_token"))
            passed.append((name, got))
        self.assertTrue(any(g[0] for _, g in passed), passed)      # at least one late mutation is only caught by the final token (anchor is read at entry)
        for name in ("replace", "unrelated_epoch"):
            r = Rig3(); r.exempt(("ROWS",), "X", 5); p = r.v.prove(r.view, "K"); got = r.use(proof=p, hooks={"before_promote": self.mutations(r)[name]}); self.assertEqual(got, (False, "CHANGED_BETWEEN_EVIDENCE_READS_AND_PROMOTION"), name)
    def test_9_stale_verification_retains_legitimate_coverage_but_cannot_promote_until_a_fresh_proof(self):
        r = Rig3(covers=("ROWS", "SEGMENTS")); p = r.v.prove(r.view, "K"); self.assertEqual(r.use(proof=p), (True, "OK"))
        R86.C24.ver(r.c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)
        self.assertFalse(r.use(proof=p)[0]); self.assertEqual(tuple(r.view._replay()["health"]["K"]["covers"]), ("ROWS", "SEGMENTS"))      # coverage retained, the old proof cannot promote
        self.assertFalse(r.use()[0], "a fresh proof of a failing L2 does not promote either")
        R86.C24.ver(r.c, "K", version="1", req="REQUIRED", l2="PASS", l1="PASS", at=12, age=5); self.assertEqual(r.use(proof=p)[0], False, "the pre-repair proof is still stale"); self.assertEqual(r.use(), (True, "OK"))      # fresh proof after the repair promotes
        r2 = Rig3(); r2.exempt(("ROWS",), "X", 5); p2 = r2.v.prove(r2.view, "K"); R86.C24.ver(r2.c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5); self.assertFalse(r2.use(proof=p2)[0], "an exemption never rescues a stale proof")
    def test_10_one_defined_instant_expiry_restart_loss_rollback_replay_and_the_interruption_points(self):
        r = Rig3(); r.exempt(("ROWS",), "X", 5, starts=2); self.assertEqual([r.use(now=n)[0] for n in (1, 2, 4, 5, 6)], [False, True, True, False, False])      # half-open [2,5)
        r.mut(lambda: r.reg.revoke("X", at=4)); self.assertEqual([r.use(now=n)[0] for n in (2, 3, 4)], [True, True, False])
        before = copy.deepcopy(r.reg.__dict__); [r.use(reg=r.reg.copy()) for _ in range(3)]; self.assertEqual(before, r.reg.__dict__, "a use and a replay are read-only")
        lost = Rig3(); lost.exempt(("ROWS",), "X", 5); lost.reg.exemptions.clear(); self.assertEqual(lost.use(), (False, "ANCHOR_MISMATCH_HELD")); lost.anchor.publish(lost.reg); self.assertEqual(lost.use(), (False, "EXEMPTION_MISSING"))
        # four interruption points of the grant -> record -> exempt -> publish sequence (MODEL points; the R87 four-route real-core tests are unchanged and still run)
        for point in range(4):
            q = Rig3.__new__(Rig3); q.c = R86.real(l2="PASS"); q.view = R86.RealView(q.c, ("SEGMENTS",)); q.v = M85.Verifier(); q.reg = Reg3(); q.anchor = Anchor()
            steps = [lambda: q.reg.grant("AUTH-1"), lambda: q.reg.record("K", ("ROWS", "SEGMENTS"), "AUTH-1"), lambda: (q.reg.grant("X"), q.reg.exempt("K", ("ROWS",), "X", 5)), lambda: q.anchor.publish(q.reg)]
            for s in steps[:point]: s()
            self.assertFalse(q.use()[0], point)      # any interruption before the anchor is published holds
        for s in steps[point:]: s()
        self.assertEqual(q.use(), (True, "EXEMPT_COVERAGE_ONLY"))      # the full sequence passes
if __name__ == "__main__": unittest.main()
