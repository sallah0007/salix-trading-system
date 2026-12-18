"""R81 item 10 (C1 stays DESIGN-ONLY; tests-only; no stage_a change): a REFERENCE MODEL of the proposed C1-B read ("a registered row is held for NEW use until a verification newer than its latest request covers every durable required kind") compared with the ACTUAL current behaviour on the four strict routes. The model is a pure function of what the scenario did; the actual outcome is read from the real Core and the real consumers (exact FW NON_DELIVERY / ML excluded, or Binding / included).
The expected DIVERGENCES are pinned EXACTLY (route x scenario): they ARE the demonstrated gaps; a change in the divergence set (a gap closing or a new one) fails the suite. R80's `cut-before == physical loss` is NOT assumed here: see `test_r81_saved_journal_reopen`. SYNTHETIC strict values 54/60/2/1/62."""
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from . import test_r80_c1_strict_settlement_controls as S, test_r79_c1_interruption_controls as C

def model_holds(*, registered, verified_after_last_request, pending_request):
    """C1-B with the earliest validated obligation: held while a request is pending, or while a REGISTERED row has no covering verification newer than the latest request. An unregistered subject is not held."""
    return pending_request or (registered and not verified_after_last_request)

class Ref(S.Strict):
    def actual_held(self, n):
        fw, ml = self.sdeliver("B", n, 0)
        if isinstance(fw, G.Binding): self.assertTrue(ml.included, ml); return False
        self.assertIsInstance(fw, Refusal, fw); self.assertEqual(fw.code, "NON_DELIVERY"); self.assertFalse(ml.included); return True            # exact denial, never any exception
    def check(self, label, n, **m):
        got, want = self.actual_held(n), model_holds(**m); return label, got, want
    def test_1_scenario_table_against_actual_behaviour_pins_the_exact_divergences(self):
        rows = []; ERA = self.ERA
        c, k = self.start(); rows.append(self.check("S0 registered, no maintenance yet", "n0", registered=True, verified_after_last_request=True, pending_request=False))                  # registration verified at start()
        c, k = self.cut("before"); rows.append(self.check("S1 cut before ROWS, same process", "n1", registered=True, verified_after_last_request=False, pending_request=True))
        self.restart(); rows.append(self.check("S2 cut before, after restart", "n2", registered=True, verified_after_last_request=False, pending_request=False))
        self.setUp(); self.start(); c, k = self.cut("after"); rows.append(self.check("S3 cut after ROWS, same process", "n3", registered=True, verified_after_last_request=False, pending_request=False))
        self.restart(); self.restart(); rows.append(self.check("S3r cut after, repeated restart", "n3r", registered=True, verified_after_last_request=False, pending_request=False))
        self.setUp(); self.start(); c0 = self.core(); real = c0.require_coverage; seen = []
        def hook(key, kind, *a, **kw):
            if kind == "ROWS" and not seen: seen.append(1); self.restart()
            return real(key, kind, *a, **kw)
        c0.require_coverage = hook
        try: self.maint(16)
        finally: del c0.require_coverage                                                                       # the hook lives on the ORIGINAL core object (a restart builds a new one)
        rows.append(self.check("S4 stale writer's late requirement, live core", "n4", registered=True, verified_after_last_request=False, pending_request=False))
        self.restart(); rows.append(self.check("S4r stale writer, after restart", "n4r", registered=True, verified_after_last_request=False, pending_request=False))
        self.setUp(); self.start(); self.maint(16); rows.append(self.check("S5 completed maintenance (verified)", "n5", registered=True, verified_after_last_request=not ERA, pending_request=False))      # the emulated HISTORICAL rows record RECORDED_NOT_PASS (R79 test_2): not a covering verification
        self.setUp(); self.start(); self.core().require_coverage("OTHER/SCOPE/f/1", "ROWS"); self.core().request_reverification("OTHER/SCOPE/f/1", "ROW_PUBLISHED"); rows.append(self.check("S6 unrelated subject held, this one not", "n6", registered=True, verified_after_last_request=True, pending_request=False))
        div = sorted(l for l, got, want in rows if got != want); expected = {False: ["S2 cut before, after restart"], True: []}
        twin = ["S2 cut before, after restart", "S4 stale writer's late requirement, live core"]; hist = ["S2 cut before, after restart"]
        self.assertEqual(div, sorted(hist if ERA else twin), (self.__class__.__name__, [r for r in rows]))        # EXACT divergence set per route
        for l, got, want in rows:
            if l.startswith("S1") or l.startswith("S3") or l.startswith("S5") or l.startswith("S6") or l.startswith("S0"): self.assertEqual(got, want, l)      # every other cell agrees
    def test_2_binding_defect_and_owner_are_a_separate_target_not_yet_exercisable_REPORTED(self):
        c, k = self.start(); self.assertTrue(hasattr(c, "required_coverage")); self.assertFalse(any(n in dir(c) for n in ("binding_defect",)))              # no `binding_defect` validator exists in the Core today: a legitimate-vs-illegitimate WRITER test cannot be written against actual behaviour: HELD target (INSUFFICIENT_EVIDENCE), first test target once the validator exists

def _mk2(name, base):
    cls = type(name, (Ref, base), {})
    for n in [n for n in dir(base) + dir(C.Cut) + dir(S.Strict) if n.startswith("test_")]: setattr(cls, n, None)
    for n, f in Ref.__dict__.items():
        if n.startswith("test_"): setattr(cls, n, f)
    return cls
RefLegacyHist = _mk2("RefLegacyHist", S.TT.HistLegacy); RefTypedHist = _mk2("RefTypedHist", S.TT.HistTyped); RefLegacyTwin = _mk2("RefLegacyTwin", S.TT.TwinLegacy); RefTypedTwin = _mk2("RefTypedTwin", S.TT.TwinTyped)
