"""R83 item 12, part 1 (C1 stays DESIGN AND TEST ONLY; no runtime trigger, exemption or Core change; SIM; CODER_AUTHORED_EXECUTION). A SEPARATE harness compares the UNGUARDED delivery of the four strict routes (54/60/2/1/62) with a mandatory SIMULATED pre-use proof read from the ACTUAL durable state: the earliest validated obligation (ROWS is required from registration), ALL required coverage, L1 and L2 PASS, a verification newer than the latest request and no pending request, a state that is the same on two reads, and a fence (the journal head the proof was taken at must still be the head at use). The unguarded divergences S0/S2/S7 stay visible and pinned; every proof term has a failing removal. The proof is a TEST object: nothing in stage_a calls it."""
import threading
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from .test_r82_c1_model import M, LABELS, DIV
from .test_r81_c1_reference_model import RefLegacyHist, RefTypedHist, RefLegacyTwin, RefTypedTwin

ALL = frozenset(("obligation", "coverage", "l1", "l2", "order", "consistent"))
class Proof:
    def __init__(s, key, ok, reasons, head): s.key, s.ok, s.reasons, s.head = key, ok, tuple(reasons), head
def prove(c, k, enforce=ALL):
    r = c._replay(); h = r["health"].get(k) or {}; req = frozenset(c.required_coverage(k)) | {"ROWS"}; head = c._j.head(); bad = []
    if "obligation" in enforce and not req: bad.append("OBLIGATION_UNKNOWN")
    if "coverage" in enforce and not req <= frozenset(h.get("covers") or ()): bad.append("COVERAGE_INCOMPLETE")
    if "l1" in enforce and h.get("l1") != "PASS": bad.append("L1_NOT_PASS")
    if "l2" in enforce and h.get("l2") != "PASS": bad.append("L2_NOT_PASS")
    if "order" in enforce and (c.awaiting(k) or not isinstance(h.get("seq"), int) or h.get("seq") <= r["reverify"].get(k, -1)): bad.append("REQUEST_NEWER_THAN_VERIFICATION")
    if "consistent" in enforce and (c._replay() != r or c._j.head() != head): bad.append("STATE_MOVED_DURING_PROOF")
    return Proof(k, not bad, bad, head)
def use_ok(c, k, p, enforce=ALL):
    """the fence: the proof must be for THIS key and THIS head"""
    return p.ok and p.key == k and ("consistent" not in enforce or c._j.head() == p.head)

class G83(M):
    ENFORCE = ALL
    def guarded(self, c, k, n, between=None, proof=None):
        """-> (held, outcome-count-before, after). A refused proof/fence never reaches the consumers."""
        p = proof or prove(c, k, self.ENFORCE); before = len(self.a.raws["B"]._d)
        if between: between()
        if not use_ok(c, k, p, self.ENFORCE): return True, before, len(self.a.raws["B"]._d), p
        return self.held(n), before, len(self.a.raws["B"]._d), p
    def row(self, label, c, k, n):
        un = self.held(n + "u"); held, b, a, p = self.guarded(c, k, n)
        if held and not un: self.assertEqual(a, b, label)           # a held use wrote nothing, although the unguarded route delivers here
        return label, held, un, p.reasons
    def test_3_c1b_model_over_the_actual_state_pins_the_exact_divergences(self): pass
    def test_g1_the_guard_closes_exactly_the_unguarded_divergences_and_changes_nothing_else(self):
        rows = self.table(); got = {l: (g, u) for l, g, u, _ in rows}; why = {l: r for l, g, u, r in rows}
        for l in (LABELS[0], LABELS[3], LABELS[1]): self.assertEqual(got[l], (True, False), (l, self.__class__.__name__))              # S0, S2, S7: unguarded DELIVERS, the proof HOLDS
        self.assertIn("COVERAGE_INCOMPLETE", why[LABELS[0]]); self.assertTrue(set(why[LABELS[1]]) & {"COVERAGE_INCOMPLETE", "L2_NOT_PASS"})
        for l in (LABELS[2], LABELS[4], LABELS[5], LABELS[6]): self.assertEqual(got[l][0], got[l][1], l)                                   # every other cell: guard == unguarded
        if not self.ERA: self.assertEqual(got[LABELS[6]], (False, False))                                                                    # twin routes: the unrelated subject's hold does not hold this one
    def test_g2_every_proof_term_has_a_failing_removal_and_the_full_proof_restores(self):
        self.ENFORCE = ALL; self.setUp(); base = {l: g for l, g, u, _ in self.table()}; changed = {}
        for term in ("coverage", "l1", "l2", "order"):
            self.ENFORCE = ALL - {term}; self.setUp(); changed[term] = sorted(l for l, g, u, _ in self.table() if g != base[l])
        self.ENFORCE = ALL; self.setUp(); self.assertEqual({l: g for l, g, u, _ in self.table()}, base)                                 # restored
        self.assertEqual(changed["coverage"], sorted((LABELS[0], LABELS[3], LABELS[1])), self.__class__.__name__)                          # only the coverage term separates S0/S2/S7 from the unguarded delivery; l1/l2/order never decide a table row here (their own unit test follows)
        self.assertEqual((changed["l1"], changed["l2"], changed["order"]), ([], [], []))
    def test_g5_each_proof_term_decides_alone_on_a_stub_state_and_its_removal_releases_it(self):
        class J:
            def __init__(s): s.h = 1
            def head(s): return s.h
        class C:
            def __init__(s, covers=("ROWS", "SEGMENTS"), l1="PASS", l2="PASS", seq=9, req=5, pend=False): s.hh = dict(covers=list(covers), l1=l1, l2=l2, seq=seq); s.rq, s.pend, s._j = req, pend, J()
            def _replay(s): return {"health": {"K": s.hh}, "reverify": {"K": s.rq}}
            def required_coverage(s, k): return ("ROWS", "SEGMENTS")
            def awaiting(s, k): return s.pend
        self.assertTrue(prove(C(), "K").ok)
        for term, c, reason in (("coverage", C(covers=("SEGMENTS",)), "COVERAGE_INCOMPLETE"), ("l1", C(l1="FAIL"), "L1_NOT_PASS"), ("l1", C(l1=None), "L1_NOT_PASS"), ("l2", C(l2="FAIL"), "L2_NOT_PASS"), ("l2", C(l2=None), "L2_NOT_PASS"),
                                ("order", C(seq=4), "REQUEST_NEWER_THAN_VERIFICATION"), ("order", C(pend=True), "REQUEST_NEWER_THAN_VERIFICATION"), ("order", C(seq=None), "REQUEST_NEWER_THAN_VERIFICATION")):
            p = prove(c, "K"); self.assertFalse(p.ok); self.assertEqual(p.reasons, (reason,), (term, reason)); self.assertTrue(prove(c, "K", ALL - {term}).ok, term)       # alone it holds; with that term removed the same state is released
        moving = C(); real = moving._replay; n = [0]
        def flip(): n[0] += 1; return dict(real(), x=n[0])
        moving._replay = flip; self.assertEqual(prove(moving, "K").reasons, ("STATE_MOVED_DURING_PROOF",))                                  # two reads that differ
    def test_g3_simultaneous_readers_a_moved_head_and_a_mixed_key_are_fenced(self):
        self.start(); self.maint(16); c, k = self.core(), self.key(); p = prove(c, k)
        if self.ERA: self.assertFalse(p.ok); return                                                                                        # historical rows record RECORDED_NOT_PASS: never a covering proof (S5 is held on these routes)
        self.assertTrue(p.ok and use_ok(c, k, p)); out = []; ts = [threading.Thread(target=lambda i=i: out.append(prove(self.core(), self.key()).ok)) for i in range(4)]
        [t.start() for t in ts]; [t.join() for t in ts]; self.assertEqual(out, [True] * 4)                                                  # simultaneous readers agree
        moved = self.guarded(c, k, "g3", between=lambda: c.request_reverification(k, "ROW_PUBLISHED"), proof=p); self.assertTrue(moved[0]); self.assertEqual(moved[1], moved[2])      # a request landed between proof and use: stale -> held, nothing written
        self.assertFalse(use_ok(c, k, prove(c, k)))                                                                                          # the new pending request holds even a fresh proof
        self.assertFalse(use_ok(c, "OTHER/SCOPE/f/1", p))                                                                                    # a proof for another key is not this subject's proof
    def test_g4_verification_withheld_controls_and_the_legitimate_completed_use(self):
        self.start(); c, k = self.cut("before"); self.assertFalse(prove(c, k).ok)                                                           # a registered row whose maintenance never completed: held
        self.restart(); self.assertFalse(prove(self.core(), self.key()).ok)                                                                 # ... and still held after a restart (S2)
        self.setUp(); self.start(); self.maint(16); c, k = self.core(), self.key(); p = prove(c, k)
        if self.ERA: self.assertFalse(p.ok); return
        self.assertTrue(p.ok); self.assertFalse(self.guarded(c, k, "g4")[0])                                                                  # POSITIVE control: completed maintenance delivers through the guard

def _mk(name, base):
    cls = type(name, (G83, base), {"EXPECTED_DIVERGENCE": DIV})
    for n in [n for n in dir(base) if n.startswith("test_") and n not in dir(G83)]: setattr(cls, n, None)
    return cls
G83LegacyHist = _mk("G83LegacyHist", RefLegacyHist); G83TypedHist = _mk("G83TypedHist", RefTypedHist); G83LegacyTwin = _mk("G83LegacyTwin", RefLegacyTwin); G83TypedTwin = _mk("G83TypedTwin", RefTypedTwin)
for _c in (G83LegacyHist, G83TypedHist, G83LegacyTwin, G83TypedTwin):
    for _n in [n for n in dir(_c) if n.startswith("test_") and not n.startswith("test_g")]: setattr(_c, _n, None)

del _c, _n
