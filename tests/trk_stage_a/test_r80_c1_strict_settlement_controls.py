"""R81 NOTE: harness repaired (final-store recover after wire; exact denial; replay test_7). R80 D-C1 (DESIGN AND CONFORMANCE ONLY; nothing in stage_a changed; no runtime trigger, adoption, exemption or policy change): the R79 interruption controls reproduced on the STRICT SETTLEMENT route with the legacy request-id shortcut OFF (default gateway, `set_settlement_authority(SettlementPolicy(S, lag))`, a governed clock). Synthetic fixture values, NOT official: first admission 54, fence 60, settlement delay 2, certified lag 1, observation 62 (Manager's example values; the health `now` is a separate input held at 20 because the rig's recovery evidence is dated there). Each window is admitted at 54 (pending, RESOLUTION_BEFORE_SETTLEMENT) and decided at 62.
Adds: repeated restart, the Manager's suppressed-late-requirement control (proves why the REQUIREMENT must never be fenced by the verification token), unrelated-subject over-blocking, immutable replay, and three EXPECTED-FAILURE specification tests for the proposed C1-B read (they fail today by design; a pass later flips them to 'unexpected success'). SIM; CODER_AUTHORED_EXECUTION."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from stage_a.gateway import contracts as G, durable_final_store as D
from . import test_r79_c1_interruption_controls as C
from .test_r53_row_l2_maintenance import GTAB, FI, I, R, NONE_
from .test_r56_step1_batch103_composition_admission_order import Clock, Esc

FENCE, S, LAG, FIRST, OBS, NOW = 60, 2, 1, 54, 62, 20

class Strict(C.Cut):
    def setUp(self): super().setUp(); self.wire()
    def wire(self, tag="B"):
        co = self.o[tag][1]; g = co.gateway; self.clock = Clock(FIRST)
        g.final_store = D.DurableFinalResolutionStore(self.a.raws[tag], time_port=self.clock); g.set_settlement_authority(G.SettlementPolicy(S, LAG)); g.health_escalation = Esc(); g.legacy_fixture_scope = None; self.recovered = g.final_store.recover()      # R81 harness repair (Manager evidence): the replacement store must RECOVER the durable decisions once, or a replay of an earlier window is an INTEGRITY_FAILURE of the harness, not of the runtime                    # the rig's gateway is scoped as a PRE_REV1 legacy fixture; turn the shortcut OFF
        self.assertIsNone(g.legacy_fixture_scope)                                                          # the legacy request-id shortcut is OFF (default)
    def restart(self, tag="B"):
        r = super().restart(tag); self.wire(tag); return r
    def sdeliver(self, tag, n, step):
        fk, co, r0, b, e = self.o[tag]; e = dataclasses.replace(e, expected_projection=self.chain[tag][0][0].published_projection_name); k = dict(binding=b, now=NOW, ref=R("hl-" + n), resolved_at=NOW - 1, tables=GTAB); res = self.res[tag]
        fw = lambda: co.deliver("fw-" + n, FI("FW", "M-" + n, "XAUUSD", "W" + n), e, I, I, step, FENCE, res, **k)
        ml = lambda: co.deliver_ml("ml-" + n, FI("ML", "D-" + n, "XAUUSD", "W" + n), e, I, I, step, FENCE, res, row_id="row-" + n, generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "L2_ROW"), **k)
        out = []
        for f in (fw, ml):
            self.clock.t = FIRST
            try: f()
            except Refusal as x: self.assertEqual(x.code, "RESOLUTION_BEFORE_SETTLEMENT")                       # admitted, pending, not evaluated before T
            self.clock.t = OBS
            try: out.append(f())
            except Exception as x: out.append(x)
        return out
    def sdelivered(self, n, step=0):
        fw, ml = self.sdeliver("B", n, step); self.assertIsInstance(fw, G.Binding, fw); self.assertTrue(ml.included)
    def sdenied(self, n, step=0):
        fw, ml = self.sdeliver("B", n, step); self.assertIsInstance(fw, Refusal, fw); self.assertEqual(fw.code, "NON_DELIVERY"); self.assertFalse(ml.included, ml)      # R81: EXACT denial (FW NON_DELIVERY, ML excluded), never any exception
    def sfw(self, n, step=0): return self.sdeliver("B", n, step)

    # ---- the interruption controls on the strict route -------------------------------------------------
    def test_1_strict_baseline_and_cut_before_then_restart_delivers_while_the_same_process_and_a_fresh_core_are_held(self):
        c, k = self.start(); self.sdelivered("a0")                                                          # control: the strict route delivers a healthy subject
        c, k = self.cut("before"); self.sdenied("a1"); self.assertTrue(TrackerCore(c._j, simulation=True).awaiting(k)); self.assertNotIn("ROWS", TrackerCore(c._j, simulation=True).required_coverage(k))
        self.restart(); self.assertNotIn("ROWS", self.core().required_coverage(k)); self.sdelivered("a2", 0); self.sdelivered("a3", 1)      # OBSERVED (Manager-reproduced): new FW/ML deliver after the restart
        self.restart(); self.sdelivered("a4", 0)                                                           # repeated restart: the window is persistent, not transient
    def test_2_cut_after_is_held_in_process_across_a_restart_and_a_repeated_restart(self):
        c, k = self.start(); c, k = self.cut("after"); self.sdenied("b0")
        for i in (1, 2): self.restart(); self.assertIn("ROWS", self.core().required_coverage(k)); self.sdenied("b%d" % i, 0); self.sdenied("b%dm" % i, 1)
    def test_3_a_recovery_between_the_request_and_the_requirement_with_the_old_caller_then_completing(self):
        self.start(); c, k = self.core(), self.key(); real = c.require_coverage; seen = []
        def hook(key, kind, *a, **kw):
            if kind == "ROWS" and not seen: seen.append(1); self.restart()
            return real(key, kind, *a, **kw)
        c.require_coverage = hook
        try: out = self.maint(16)
        finally: del c.require_coverage
        got = [(x[2], x[3]) for x in out]; self.assertIn("ROWS", self.core().required_coverage(k))
        if self.ERA: self.assertEqual(got, [("RECORDED_NOT_PASS", "FAIL")]); self.sdenied("c0")
        else:
            self.assertEqual(got, [("REFUSED", "VERIFICATION_SUPERSEDED")]); self.sdelivered("c0"); self.sdelivered("c1", 1)           # OBSERVED WINDOW on the strict route too: durable requirement, no hold, new use delivers
            self.restart(); self.sdenied("c2")                                                              # the next restart holds it
    def test_4_the_manager_suppression_control_proves_the_requirement_must_not_be_fenced_by_the_token(self):
        """suppress the late ROWS requirement of the superseded caller (what 'fence before durable effect' on the REQUIREMENT would do): the subject is then NEVER required to answer ROWS, so even a further restart delivers (the window becomes permanent). Without the suppression a further restart holds"""
        for suppress in (True, False):
            self.setUp(); self.start(); c, k = self.core(), self.key(); real = c.require_coverage; seen = []
            def hook(key, kind, *a, **kw):
                if kind == "ROWS" and not seen:
                    seen.append(1); self.restart()
                    if suppress: return None                                                                  # the late requirement is FENCED OUT
                return real(key, kind, *a, **kw)
            c.require_coverage = hook
            try: self.maint(16)
            finally: del c.require_coverage
            self.restart(); self.restart()
            if suppress and not self.ERA: self.assertNotIn("ROWS", self.core().required_coverage(k)); self.sdelivered("d0")      # CURRENT twins: a permanent window (Manager-reproduced)
            elif suppress: self.assertNotIn("ROWS", self.core().required_coverage(k)); self.sdenied("d1")                     # emulated historical rows: held anyway, the late maintenance recorded a non-pass (independent of the requirement)
            else: self.assertIn("ROWS", self.core().required_coverage(k)); self.sdenied("d2")                                  # control: unsuppressed, held after the repeated restarts on every route
    def test_5_the_lost_tail_restore_is_the_cut_before_state(self):
        """a journal restored WITHOUT its last record (the ROWS requirement) is, by construction, the cut-BEFORE state: request durable, requirement absent. Not executed through a real truncation here (the rig's journal has no truncate port): INSUFFICIENT_EVIDENCE for a physical lost-tail run, covered by equivalence with test_1"""
        c, k = self.start(); c, k = self.cut("before"); self.assertTrue(self.core().awaiting(k)); self.assertNotIn("ROWS", self.core().required_coverage(k))
    def test_6_unrelated_subject_requirements_do_not_over_block_and_replay_of_an_immutable_outcome_is_unchanged(self):
        c, k = self.start(); fw0, ml0 = self.sdeliver("B", "e0", 0); self.assertIsInstance(fw0, G.Binding)
        c.require_coverage("OTHER/SCOPE/feature/1", "ROWS"); c.request_reverification("OTHER/SCOPE/feature/1", "ROW_PUBLISHED"); self.sdelivered("e1")      # another subject key held: this one is not over-blocked
        c, k = self.cut("after"); self.sdenied("e2")                                                         # now this subject is held for NEW windows
        fw1, ml1 = self.sdeliver("B", "e0", 0); self.assertIsInstance(fw1, G.Binding); self.assertEqual(fw1, fw0)                                    # the SAME window request returns the immutable earlier outcome
    def test_7_immutable_replay_after_cut_and_restart_is_exact_and_a_blank_store_is_a_harness_integrity_failure(self):
        c, k = self.start(); orig = self.sdeliver("B", "old", 0); self.assertIsInstance(orig[0], G.Binding); self.assertTrue(orig[1].included)
        self.cut("after"); self.restart(); self.assertEqual(self.recovered, 2)                                    # both durable decisions (FW and ML) were recovered
        replay = self.sdeliver("B", "old", 0); self.assertEqual(replay[0], orig[0]); self.assertEqual(replay[1], orig[1])      # EXACT replay of the earlier outcomes, unchanged by the held state
        self.sdenied("fresh1", 0)                                                                                  # fresh ids are denied after cut-after (exact reasons)
        g = self.o["B"][1].gateway; g.final_store = D.DurableFinalResolutionStore(self.a.raws["B"], time_port=self.clock)        # CONTROL: the harness defect (no recover)
        blank = self.sdeliver("B", "old", 0); self.assertEqual(type(blank[0]).__name__, "IntegrityFailure"); self.assertIn("INTEGRITY_FAILURE", str(blank[0]))
    # ---- specification tests for the PROPOSED C1-B read (expected to fail today) ------------------------
    def spec(self, f, gap=True):
        """a SPECIFICATION of the proposed C1-B read: it must FAIL today where `gap` (a route-specific expected failure) and PASS where the current behaviour already holds; a pass where a gap is expected means the gap CLOSED and this test must be flipped"""
        if not gap: return f()
        try: f()
        except AssertionError: return
        self.fail("C1-B specification now PASSES where a gap was expected: flip this test")
    def test_spec_1_a_durable_unanswered_requirement_holds_a_same_process_reader_with_no_request(self):
        c, k = self.start(); c.require_coverage(k, "ROWS"); self.spec(lambda: self.sdenied("s0"))                              # C1-B: required kinds not covered by a newer verification = held, whatever was cached
    def test_spec_2_a_superseded_writers_late_requirement_holds_new_use_on_the_live_core(self):
        self.start(); c, k = self.core(), self.key(); real = c.require_coverage; seen = []
        def hook(key, kind, *a, **kw):
            if kind == "ROWS" and not seen: seen.append(1); self.restart()
            return real(key, kind, *a, **kw)
        c.require_coverage = hook
        try: self.maint(16)
        finally: del c.require_coverage
        self.spec(lambda: self.sdenied("s1"), gap=not self.ERA)                                             # C1-B on the live Core: the twins deliver today (gap); the historical routes already hold
    def test_spec_3_a_registered_row_binding_is_held_after_cut_before_and_restart(self):
        self.start(); self.cut("before"); self.restart(); self.spec(lambda: self.sdenied("s2"))                                # needs the requirement recorded at REGISTRATION (before exposure), not at first maintenance

def _mk(name, base):
    cls = type(name, (Strict, base), {})
    for n in [n for n in dir(base) + dir(C.Cut) if n.startswith("test_")]: setattr(cls, n, None)
    for n, f in Strict.__dict__.items():
        if n.startswith("test_"): setattr(cls, n, f)
    return cls
from . import test_r76_upgrade_timing as TT
StrictLegacyHist = _mk("StrictLegacyHist", TT.HistLegacy); StrictTypedHist = _mk("StrictTypedHist", TT.HistTyped); StrictLegacyTwin = _mk("StrictLegacyTwin", TT.TwinLegacy); StrictTypedTwin = _mk("StrictTypedTwin", TT.TwinTyped)
