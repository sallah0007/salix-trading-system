"""R79-3: C1 conformance controls with ACTUAL CALLER INTERRUPTION (DESIGN ONLY: nothing in stage_a changed; no universal trigger, no default/runtime policy change, no exemption authority, no adoption, no migration).
The real `Composition.run_maintenance` -> `record_row_maintenance` path is cut immediately BEFORE and immediately AFTER the durable `core.require_coverage(key, "ROWS")` (row_maintenance.py, the line after the request), on the current Twin routes and the emulated historical routes, Legacy and Typed. OBSERVED (Coder execution): cut BEFORE = the request is durable and the requirement is not: a reader in the same process and a fresh Core are HELD, but a restart (SEGMENTS-only recovery) heals the subject and new FW/ML deliver; cut AFTER = the requirement is durable: a restart is held. The in-process requirement-only window is R78 control 1. SIM fixtures; CODER_AUTHORED_EXECUTION."""
import unittest
from stage_a.core.tracker_core import TrackerCore
from . import test_r76_upgrade_timing as TT

class Crash(BaseException): pass

class Cut:
    def core(self): return self.o["B"][1]._core
    def key(self): return self.o["B"][0].key()
    def cut(self, where, during=None):
        """run the REAL maintenance with the process 'dying' at require_coverage(ROWS): `before` = the call never executes, `after` = it executes then the process dies; `during` runs at the cut point (an intervening reader)"""
        c, k = self.core(), self.key(); real = c.require_coverage; seen = []
        def hook(key, kind, *a, **kw):
            if kind != "ROWS": return real(key, kind, *a, **kw)
            seen.append(where)
            if where == "after": real(key, kind, *a, **kw)
            if during: during(c, k)
            raise Crash(where)
        c.require_coverage = hook
        try: self.maint(16); self.fail("maintenance was not interrupted")
        except Crash: pass
        finally: del c.require_coverage
        self.assertEqual(seen, [where]); return c, k
    def start(self):
        co2, res = self.restart(); self.assertTrue(res.recovery_health_reaffirmed); self.register(); return self.core(), self.key()
    def test_1_cut_before_the_requirement_leaves_a_durable_request_and_in_process_and_fresh_readers_are_held(self):
        self.start(); readers = []
        def during(c, k): readers.append((tuple(c.awaiting(k)) if False else bool(c.awaiting(k)), "ROWS" in c.required_coverage(k)))                           # a simultaneous reader at the cut point
        c, k = self.cut("before", during); self.assertEqual(readers, [(True, False)])                                    # request visible, requirement not yet written
        self.assertTrue(c.awaiting(k)); self.assertNotIn("ROWS", c.required_coverage(k))
        self.denied("B", "i0", 0, 17); self.denied("B", "i1", 1, 17)                                                      # the same-process reader after the crash point: HELD
        other = TrackerCore(c._j, simulation=True); self.assertTrue(other.awaiting(k)); self.assertNotIn("ROWS", other.required_coverage(k))      # a fresh Core reads the durable request and no requirement
    def test_2_cut_before_then_restart_heals_through_segments_only_recovery_and_delivers_new_windows(self):
        self.start(); c, k = self.cut("before"); co2, res = self.restart()
        self.assertTrue(res.recovery_health_reaffirmed); self.assertFalse(self.core().awaiting(k)); self.assertNotIn("ROWS", self.core().required_coverage(k))
        self.delivered("B", "j0", 0, 18); self.delivered("B", "j1", 1, 18)                                                 # OBSERVED (Manager-reproduced): new FW Binding and ML inclusion after restart
    def test_3_cut_after_the_requirement_is_held_in_process_across_restart_and_for_fresh_readers(self):
        self.start(); readers = []
        c, k = self.cut("after", lambda c, k: readers.append((bool(c.awaiting(k)), "ROWS" in c.required_coverage(k)))); self.assertEqual(readers, [(True, True)])
        self.denied("B", "k0", 0, 17); self.assertIn("ROWS", TrackerCore(c._j, simulation=True).required_coverage(k))
        co2, res = self.restart(); self.assertFalse(res.recovery_health_reaffirmed); self.assertIn("ROWS", self.core().required_coverage(k)); self.assertTrue(self.core().awaiting(k))
        self.denied("B", "k1", 0, 19); self.denied("B", "k2", 1, 19)
        self.register(); self.assertEqual([x[2] for x in self.maint(20)], ["RECORDED_NOT_PASS" if self.ERA else "VERIFIED"])        # the interrupted subject changes only by a COMPLETED maintenance: verified on current twins, recorded non-pass on emulated historical rows
        (self.denied if self.ERA else self.delivered)("B", "k3", 0, 21)
    def test_4_a_restart_between_the_request_and_the_requirement_of_a_maintenance_that_then_continues(self):
        """an intervening RECOVERY (not just a reader) at the cut point: the owning connection restarts while the old maintenance is still in flight, then the old caller completes its writes"""
        self.start(); c, k = self.core(), self.key(); real = c.require_coverage; seen = []
        def hook(key, kind, *a, **kw):
            if kind == "ROWS" and not seen:
                seen.append(1); self.restart()                         # recovery heals SEGMENTS-only while the old request is durable
            return real(key, kind, *a, **kw)
        c.require_coverage = hook
        try: out = self.maint(16)
        except BaseException as e: out = type(e).__name__
        finally: del c.require_coverage
        self.assertEqual(seen, [1]); self.observed = out
        c2 = self.core(); self.assertIn("ROWS", c2.required_coverage(k))                                              # the late requirement still landed durably
        got = [(x[2], x[3]) for x in out]
        if self.ERA: self.assertEqual(got, [("RECORDED_NOT_PASS", "FAIL")]); self.denied("B", "m0", 0, 25)             # emulated historical rows: the late maintenance recorded a non-pass and new windows are held
        else:
            self.assertEqual(got, [("REFUSED", "VERIFICATION_SUPERSEDED")])                                           # the recovery superseded the old token, so the old caller cannot promote...
            self.assertFalse(self.core().awaiting(k)); self.assertIn("ROWS", self.core().required_coverage(k))       # ...yet its LATE requirement write is durable while the live Core shows no hold:
            self.delivered("B", "m0", 0, 25); self.delivered("B", "m1", 1, 25)                                       # OBSERVED WINDOW (a finding, not a repair): requirement durable, subject not held, new FW/ML deliver until the next restart or maintenance
            self.restart(); self.denied("B", "m2", 0, 27)                                                             # the next restart's SEGMENTS-only recovery does hold it (requirement durable, ROWS unanswered)
    def test_5_the_control_that_can_fail_a_single_durable_transition_would_have_no_window(self):
        """the DESIGN criterion, stated as a checkable property: at EVERY observable intermediate state of the real maintenance (before request, after request, after requirement, after restart of each) the subject is either HEALTHY with no row requirement or HELD with it; the R78/R79 observations are the counter-examples for the two-write ordering"""
        self.start(); c, k = self.core(), self.key(); states = {}
        states["initial"] = (bool(c.awaiting(k)), "ROWS" in c.required_coverage(k))
        c.require_coverage(k, "ROWS"); states["requirement-only in process"] = (bool(c.awaiting(k)), "ROWS" in c.required_coverage(k))           # R78 control 1: requirement durable, health NOT held
        self.assertEqual(states["requirement-only in process"], (False, True))          # a window for a simultaneous reader (ordering requirement-first)
        self.assertEqual(states["initial"], (False, False))
        self.restart(); states["requirement-only after restart"] = (bool(self.core().awaiting(k)), "ROWS" in self.core().required_coverage(k)); self.assertEqual(states["requirement-only after restart"], (True, True))      # closed by restart recovery
    def test_6_mixed_materializations_share_one_subject_key_so_the_requirement_and_the_hold_are_shared(self):
        self.start(); fk = self.o["B"][0]; k = self.key(); self.assertEqual(k, "%s/%s/%s" % (fk.scope.key(), fk.feature_id, fk.feature_version))
        c, _ = self.cut("after"); other = TrackerCore(c._j, simulation=True)
        self.assertEqual(other.required_coverage(k), c.required_coverage(k))                                          # an EXEMPT materialization of the same feature version would be held too: the key has no materialization component (needs a governed exemption design, not made here)
        self.assertFalse(hasattr(c, "waive_coverage") or hasattr(c, "remove_coverage"))

def _mk(name, base):
    cls = type(name, (Cut, base), {})
    for n in [n for n in dir(base) if n.startswith("test_")]: setattr(cls, n, None)
    for n, f in Cut.__dict__.items():
        if n.startswith("test_"): setattr(cls, n, f)
    return cls
CutLegacyHist = _mk("CutLegacyHist", TT.HistLegacy); CutTypedHist = _mk("CutTypedHist", TT.HistTyped); CutLegacyTwin = _mk("CutLegacyTwin", TT.TwinLegacy); CutTypedTwin = _mk("CutTypedTwin", TT.TwinTyped)
