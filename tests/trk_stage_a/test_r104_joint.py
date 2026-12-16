"""R104 S2: the CONNECTED joint layer (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; NO authority appointed; fixtures are labelled SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE).
FOUND on R103: strict joint mode was reachable only when a caller set `joint_strict` and supplied `joint_expected`; omitting either left the object LEGACY_ABSENT and `current_eligible` accepted that. R104: `sim_sources.connect` is the one connected entry; afterwards the mode cannot be switched off, replaced or omitted, an unconfigured connected object refuses before any write, and LEGACY_ABSENT is never eligible."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_composition as M, sim_ml_standalone as S, sim_prerequisites as PQ, sim_sources as SRC
from . import test_r102_effect as E
from .test_r103_joint import EXP, full, P, T
LAB = SRC.LABEL
def fx(expected=EXP, label=LAB): return SRC.SimFixtureSources(expected, label)
def code_of(fn):
    try: fn(); return None
    except Refusal as e: return e.code
def solo_connected(b, mutate=None, sources=None):
    st = {"on": False, "kind": "direct"}; S.HS = E.E.factory(S, st)
    try:
        c, g, p, s = P.Standalone().new(); SRC.connect(c, sources or fx(), b)
        undo = T.sync_wrap(c.st, lambda key: True, mutate or (lambda: None))
        try: got = T.code(c.consume, ancestry=s.get)
        finally: undo()
        return got, c._writes, c
    finally: S.HS = E.E.ORIG["S"]
class Connected(unittest.TestCase):
    def test_1_unappointed_sources_fail_closed_and_a_fixture_must_be_labelled(self):
        b, ins = full(); c = P.Standalone().new()[0]
        self.assertEqual(code_of(lambda: SRC.connect(c, SRC.UnappointedSources(), b)), "SIM_JOINT_SOURCES_UNAPPOINTED_HELD"); self.assertFalse(c.connected)
        for lab in (None, "", "appointed", LAB.lower()): self.assertEqual(code_of(lambda: SRC.SimFixtureSources(EXP, lab)), "SIM_JOINT_FIXTURE_MUST_BE_LABELLED_NOT_AN_APPOINTED_SOURCE_HELD")
        self.assertEqual(code_of(lambda: SRC.connect(c, object(), b)), "SIM_JOINT_SOURCES_NOT_A_SOURCE_HELD")
        self.assertEqual(code_of(lambda: SRC.connect(c, fx(dict(EXP, EXTRA=("a", "b"))), b)), "SIM_JOINT_EXPECTATION_NOT_THE_EXACT_TYPED_SET_HELD")
        self.assertFalse(c.joint_strict); self.assertFalse(c.connected)
    def test_2_a_connected_standalone_publishes_once_and_is_currently_eligible(self):
        b, ins = full(); got, w, c = solo_connected(b); self.assertEqual((got, w), (None, 1)); self.assertTrue(c.connected)
        self.assertEqual((c.current_eligible()[0], c.joint_current()), (True, "ELIGIBLE"))
    def test_3_missing_changed_stale_revoked_inputs_before_and_between_writes_hold_without_a_write(self):
        def pre(name, f):
            b, ins = full(); f(ins); got, w, c = solo_connected(b); self.assertIsNotNone(got, name); self.assertEqual(w, 0, name)
        pre("withdrawn", lambda i: i["APPROVAL"].withdraw()); pre("identity", lambda i: i["AUTHORITY"].set(True, identity="OTHER")); pre("scope", lambda i: i["HEALTH"].set(True, scope="OTHER"))
        b, ins = full(); got, w, c = solo_connected(b, mutate=lambda: ins["PREREQUISITE"].withdraw()); self.assertEqual(w, 0, "revoked between the guard and the insertion")
        b, ins = full(); got, w, c = solo_connected(b, mutate=lambda: (ins["HEALTH"].withdraw(), ins["HEALTH"].set(True))); self.assertEqual(w, 0, "ABA is a stale generation")
    def test_4_restored_inputs_after_a_hold_publish_exactly_once_and_history_is_preserved(self):
        b, ins = full(); ins["APPROVAL"].withdraw(); st = {"on": False, "kind": "direct"}; S.HS = E.E.factory(S, st)
        try:
            c, g, p, s = P.Standalone().new(); SRC.connect(c, fx(), b); self.assertIsNotNone(T.code(c.consume, ancestry=s.get)); self.assertEqual(c._writes, 0)
            ins["APPROVAL"].set(True); self.assertIsNone(T.code(c.consume, ancestry=s.get)); self.assertEqual(c._writes, 1); keys = sorted(c.st._d)
            self.assertIsNone(T.code(c.consume, ancestry=s.get)); self.assertEqual((c._writes, sorted(c.st._d)), (1, keys), "exact retry: no duplicate receipts")
        finally: S.HS = E.E.ORIG["S"]
    def test_5_after_commit_a_withdrawal_makes_current_use_false_and_LEGACY_ABSENT_is_never_eligible_when_connected(self):
        b, ins = full(); got, w, c = solo_connected(b); keys = sorted(c.st._d); ins["APPROVAL"].withdraw(); ok, why = c.current_eligible()
        self.assertFalse(ok); self.assertEqual(sorted(c.st._d), keys, "history unchanged")
        b, ins = full(); got, w, c = solo_connected(b); self.assertTrue(c.current_eligible()[0])
        c2 = P.Standalone().new()[0]; self.assertFalse(c2.connected); self.assertEqual(c2.joint_current(), "LEGACY_ABSENT")
    def test_6_no_switch_or_omitted_expectation_can_make_a_held_result_eligible(self):
        b, ins = full(); got, w, c = solo_connected(b)
        for name, val in (("joint_strict", False), ("joint_expected", None), ("joint_expected", {}), ("prereq", None), ("prereq", PQ.Boundary()), ("connected", False)):
            self.assertEqual(code_of(lambda: setattr(c, name, val)), "SIM_CONNECTED_JOINT_MODE_IS_LOCKED_HELD", name)
        self.assertTrue(c.joint_strict and c.connected and c.joint_expected == EXP)
    def test_7_a_connected_object_with_an_incomplete_configuration_refuses_before_any_write(self):
        c, g, p, s = P.Standalone().new(); st = {"on": False, "kind": "direct"}; S.HS = E.E.factory(S, st)
        try:
            c.__dict__["connected"] = True; got = T.code(c.consume, ancestry=s.get)
        finally: S.HS = E.E.ORIG["S"]
        self.assertIn("SIM_CONNECTED_JOINT_NOT_CONFIGURED_HELD", str(got)); self.assertEqual(c._writes, 0)
    def test_8_a_fw_ml_object_needs_a_connected_feed_with_a_current_strict_basis(self):
        st = {"on": False, "kind": "direct"}; M.HS = E.E.factory(M, st)
        try:
            f, c, L, v, s, e = P.mk(); b, ins = full()
            self.assertEqual(code_of(lambda: SRC.connect(c, fx(), b)), "SIM_CONNECTED_NEEDS_A_CONNECTED_FEED_WITH_A_CURRENT_STRICT_BASIS_HELD"); self.assertFalse(c.connected)
        finally: M.HS = E.E.ORIG["M"]
    def test_9_a_durable_boundary_survives_restart_and_a_withdrawal_after_restart_holds_current_use(self):
        import tempfile, os
        from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
        d = tempfile.mkdtemp(); db = os.path.join(d, "s.db"); ds = DurableObjectStore(db); bd = PQ.DurableBoundary(ds)
        for n, (i, sc) in EXP.items(): bd.declare(n, i, sc, True)
        self.assertEqual(PQ.joint_problems(bd, PQ.joint_freeze(bd, EXP)), [])
        bd2 = PQ.DurableBoundary(DurableObjectStore(db)); self.assertEqual(PQ.joint_problems(bd2, PQ.joint_freeze(bd2, EXP)), [], "a restarted reader sees the same current state")
        DurableObjectStore(db).set_input("APPROVAL", None); bd3 = PQ.DurableBoundary(DurableObjectStore(db))
        self.assertNotEqual(PQ.joint_problems(bd3, PQ.joint_freeze(bd3, EXP)), [], "a revocation made by another handle is visible after restart")
        self.assertNotEqual(PQ.joint_problems(bd, PQ.joint_freeze(bd, EXP)), [], "and to the original handle")
    def test_9b_even_if_the_mode_were_bypassed_a_connected_object_is_not_eligible_as_LEGACY_ABSENT(self):
        b, ins = full(); got, w, c = solo_connected(b); self.assertTrue(c.current_eligible()[0])
        c.__dict__["joint_strict"] = False; ok, why = c.current_eligible(); self.assertEqual(why["joint"], "LEGACY_ABSENT"); self.assertFalse(ok, "defence in depth: LEGACY_ABSENT is never eligible when connected")
    def test_10_removal_controls_connect_and_the_lock_and_the_legacy_acceptance(self):
        b, ins = full(); got, w, c = solo_connected(b); ins["APPROVAL"].withdraw()
        keep = S.SimMlStandalone.current_eligible
        # without the lock a caller switch silently turns the object back to legacy: the lock test would fail
        keepset = PQ.ConnectedMixin.__setattr__; PQ.ConnectedMixin.__setattr__ = lambda self, n, v: object.__setattr__(self, n, v)
        try: c.joint_strict = False; self.assertEqual(c.joint_current(), "LEGACY_ABSENT", "control: with the lock removed the switch works")
        finally: PQ.ConnectedMixin.__setattr__ = keepset
        c.__dict__["joint_strict"] = True
        keepc = PQ.ConnectedMixin._connected_ready; PQ.ConnectedMixin._connected_ready = lambda self: None
        try:
            c2 = P.Standalone().new()[0]; c2.__dict__["connected"] = True; st = {"on": False, "kind": "direct"}; S.HS = E.E.factory(S, st)
            try: got = T.code(c2.consume, ancestry=None)
            finally: S.HS = E.E.ORIG["S"]
            self.assertNotIn("SIM_CONNECTED_JOINT_NOT_CONFIGURED_HELD", str(got), "control: the readiness check removed")
        finally: PQ.ConnectedMixin._connected_ready = keepc
if __name__ == "__main__": unittest.main()
