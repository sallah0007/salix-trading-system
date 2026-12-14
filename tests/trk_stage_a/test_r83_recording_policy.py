"""R83 item 11 (SIM; CODER_AUTHORED_EXECUTION): the recording-policy REHEARSAL `candidate_s3a/sim_recording.py` over the real Core. Every number (10/20/30, expiry 25, pause 20, versions, ids) is an isolated SIM parameter written here; NO policy is adopted, §27 group 23 stays NO_SOURCE_KEY and the 33-group map and mutant 83 are untouched. Reproduces the Manager's six R82 'NEW' cases and requires each to be refused BEFORE any effect."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_recording as R
from stage_a.tracker import build_output_check as B
from .test_r80_s0_observation_composition import core, put, adapter, resolve

P2 = (("XAUUSD", "H1"), ("XAUUSD", "H4")); POL = R.SimPolicy("POLICY-SIM-1", 1, P2, "AUTOMATIC", (10, 20, 30), 25, (20,))
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def ap(kind, t=None, i="AP-1", subject="", **o):
    d = dict(kind=kind, policy_ref="POLICY-SIM-1", version=1, scope=(("XAUUSD", "H1"),), approval_id=i, original_time=t, subject=subject); d.update(o); return R.Approval(**d)
class W:
    def __init__(self, rights=lambda i, t, at: True, policies=None):
        self.c = core(); self.r = R.SimRecorder(lambda inst, tf, bar, av: put(self.c, tf, bar, av, instrument=inst)[0], policies or {POL.ref: POL}, rights)
    def n(self): return len(self.c.observations_for("XAUUSD")) + len(self.c.observations_for("EURUSD"))
    def rec(self, bar, t, wall=None, inst="XAUUSD", tf="H1", **k): return self.r.record_raw("POLICY-SIM-1", 1, inst, tf, bar, t, t if wall is None else wall, **k)
class T(unittest.TestCase):
    def refused(self, w, want, f, *a, **k):
        before = (w.n(), len(w.r.audit), len(w.r.derived)); self.assertEqual(code(f, *a, **k), want); self.assertEqual((w.n(), len(w.r.audit), len(w.r.derived)), before)      # refused BEFORE any effect
    def test_1_the_six_manager_cases_are_refused_before_any_effect_and_each_has_a_positive_control(self):
        w = W(); self.assertEqual(w.rec("a10", 10), "NEW")                                                                                                                       # control: a scheduled, known, unpaused bar
        self.refused(w, "SIM_RECORDING_POLICY_UNKNOWN_HELD", w.r.record_raw, "POLICY-UNKNOWN", 1, "XAUUSD", "H1", "u10", 10, 10)
        wm = W(policies={"M": R.SimPolicy("M", 1, P2, "WEEKLY", (15,))}); self.refused(wm, "SIM_RECORDING_POLICY_MODE_UNKNOWN_HELD", wm.r.record_raw, "M", 1, "XAUUSD", "H1", "m15", 15, 15)
        for bad in ((), ({},), (True,), (None,), ("AP",)): self.refused(w, "SIM_RECORDING_PAUSED_HELD", w.rec, "a20", 20, approvals=bad)                                             # `backfill_auth={}` (any non-typed value) is not an override
        self.assertEqual(w.rec("a20", 20, approvals=(ap("PAUSE_OVERRIDE", 20, "OV-1"),)), "NEW")                                                                                # explicit typed override for that exact time
        for bad in ((), (True,), ({},)): self.refused(w, "SIM_RECORDING_NOT_A_SCHEDULED_TIME", w.rec, "a15", 15, approvals=bad)                                                      # on_demand=True is not an approval
        self.assertEqual(w.rec("a15", 15, approvals=(ap("ON_DEMAND", 15, "OD-1"),)), "NEW")
        wr = W(rights=lambda i, t, at: at != 20); wn = W(); self.refused(wn, "SIM_BACKFILL_NOT_AUTHORIZED", wn.r.backfill, "POLICY-SIM-1", 1, "XAUUSD", "H1", "b20", 20, 24, {})                    # no typed approval
        self.refused(wr, "SIM_RECORDING_RIGHTS_MISSING", wr.r.backfill, "POLICY-SIM-1", 1, "XAUUSD", "H1", "b20", 20, 24, ap("BACKFILL", 20, "BF-1", "b20"))                           # right approval, rights False at the original time
        wo = W(rights=lambda i, t, at: False); self.refused(wo, "SIM_RECORDING_PAIR_NOT_IN_POLICY", wo.rec, "m30", 30, inst="XAUUSD", tf="M15")
    def test_2_original_time_and_wall_time_rights_are_both_required(self):
        for name, rights in (("revoked at the original time", lambda i, t, at: at != 10), ("revoked at the wall time", lambda i, t, at: at < 11)):
            w = W(rights=rights); self.refused(w, "SIM_RECORDING_RIGHTS_MISSING", w.rec, "a10", 10, wall=12)
        w = W(); self.assertEqual(w.rec("a10", 10, wall=12), "NEW"); self.assertEqual(w.c.observations_for("XAUUSD")[0][2], 12)                                                  # control; availability is the WALL time (no backdating)
        for bad in (1, None, "yes", [True]):
            w = W(rights=lambda i, t, at, b=bad: b); self.refused(w, "SIM_RECORDING_RIGHTS_MISSING", w.rec, "a10", 10)                                                              # only exact True is rights
        w = W(rights=lambda *a: 1 / 0); self.refused(w, "SIM_RECORDING_RIGHTS_CALLBACK_RAISED_HELD", w.rec, "a10", 10)
        self.refused(W(), "SIM_RECORDING_ARGUMENTS_MALFORMED", lambda: W().r.record_raw("POLICY-SIM-1", 1, "XAUUSD", "H1", "a", 10, 9))                                              # wall before the original time
    def test_3_typed_approvals_are_bound_to_policy_version_scope_time_and_kind(self):
        w = W()
        for name, a in (("version", ap("ON_DEMAND", 15, version=2)), ("policy", ap("ON_DEMAND", 15, policy_ref="OTHER")), ("scope", ap("ON_DEMAND", 15, scope=(("XAUUSD", "H4"),))), ("time", ap("ON_DEMAND", 16)), ("kind", ap("BACKFILL", 15)), ("empty id", ap("ON_DEMAND", 15, i=""))):
            self.refused(w, "SIM_RECORDING_NOT_A_SCHEDULED_TIME", w.rec, "a15", 15, approvals=(a,))
        self.refused(w, "SIM_RECORDING_POLICY_VERSION_DIFFERS_HELD", w.r.record_raw, "POLICY-SIM-1", 2, "XAUUSD", "H1", "a10", 10, 10)
        self.assertEqual(w.rec("a15", 15, approvals=(ap("ON_DEMAND", 99, version=2), ap("ON_DEMAND", 15))), "NEW")                                                           # the matching one among others
    def test_4_approval_ids_are_unique_and_retries_are_idempotent(self):
        w = W(); a = ap("ON_DEMAND", 15, "OD-7"); first = w.rec("a15", 15, approvals=(a,)); n = w.n(); self.assertEqual(w.rec("a15", 15, approvals=(a,)), first); self.assertEqual(w.n(), n)
        self.refused(w, "SIM_RECORDING_APPROVAL_ID_REUSED", w.rec, "other", 15, approvals=(a,))                                                                                      # the same id for different content
        b = ap("BACKFILL", 20, "BF-2", "b20"); r1 = w.r.backfill("POLICY-SIM-1", 1, "XAUUSD", "H1", "b20", 20, 24, b); self.assertEqual(w.r.backfill("POLICY-SIM-1", 1, "XAUUSD", "H1", "b20", 20, 24, b), r1)
        self.refused(w, "SIM_RECORDING_APPROVAL_ID_REUSED", w.r.backfill, "POLICY-SIM-1", 1, "XAUUSD", "H1", "b20", 20, 24 - 1, b)
    def test_5_synthetic_profile_raw_calculate_and_persist_are_three_separate_things(self):
        w = W(); ev = lambda: 7.5
        self.assertEqual(w.rec("a10", 10), "NEW")                                                                                                                                # raw admission needs neither derived approval
        c, p = ap("CALCULATE", None, "C-1", "F1"), ap("PERSIST_DERIVED", None, "P-1", "F1")
        self.refused(w, "SIM_RECORDING_CALCULATE_NOT_APPROVED", w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", 10, 10, 7.5, approvals=(p,))
        self.refused(w, "SIM_RECORDING_PERSIST_NOT_APPROVED", w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", 10, 10, 7.5, approvals=(c,))                                  # calculating is not persisting
        self.assertEqual(w.r.calculate("POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", 10, 10, ev, approvals=(c,)), 7.5); self.assertEqual(w.r.derived, {})                                 # on-demand calculation is ephemeral
        self.refused(w, "SIM_RECORDING_CALCULATE_NOT_APPROVED", w.r.calculate, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", 10, 10, ev, approvals=(p,))
        self.refused(w, "SIM_RECORDING_CALCULATE_NOT_APPROVED", w.r.calculate, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F2", 10, 10, ev, approvals=(c,))                                   # another formula
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", 10, 10, 7.5, approvals=(c, p)), (7.5, 10)); self.assertEqual(w.r.derived, {("XAUUSD", "H1", "F1", 10): (7.5, 10)})
        self.assertEqual(w.r.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", 10, 10, 7.5, approvals=(c, p)), (7.5, 10)); self.assertEqual(len(w.r.derived), 1)                    # idempotent retry
        self.refused(w, "SIM_RECORDING_APPROVAL_ID_REUSED", w.r.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F1", 10, 10, 9.9, approvals=(c, p))
    def test_6_expiry_deletes_nothing_and_a_backfill_cannot_change_an_earlier_view(self):
        w = W(); put(w.c, "H4", "p4", 5); w.rec("a10", 10); before = resolve(adapter(w.c), q=22, fence=22)["resolved_manifest_hash"]
        self.refused(w, "SIM_RECORDING_POLICY_EXPIRED", w.rec, "a30", 30); self.assertEqual(sorted(o[2] for o in w.c.observations_for("XAUUSD")), [5, 10])                                      # expiry: nothing new, nothing deleted
        w.r.backfill("POLICY-SIM-1", 1, "XAUUSD", "H1", "a20", 20, 24, ap("BACKFILL", 20, "BF-9", "a20"))
        self.assertEqual(resolve(adapter(w.c), q=22, fence=22)["resolved_manifest_hash"], before); self.assertNotEqual(resolve(adapter(w.c), q=45, fence=45)["resolved_manifest_hash"], before)   # historical isolation; a LATER view sees it
        self.refused(w, "SIM_RECORDING_POLICY_EXPIRED", w.r.backfill, "POLICY-SIM-1", 1, "XAUUSD", "H1", "a21", 21, 26, ap("BACKFILL", 21, "BF-10", "a21"))
    def test_7_section_27_group_23_and_the_33_group_map_are_unchanged(self):
        G = B.SECTION27_GROUPS; self.assertEqual((len(G), sum(1 for g in G if g[2] == "PROSE")), (33, 11))
        bo = {k: "v" for k in B.KNOWN_TOKEN_FIELDS}; bo.update(PROSE_MATERIALIZATION_POLICY_REF="POLICY-SIM-1", D5_MATERIALIZATION_QUERY_POLICY_REFERENCE="POLICY-SIM-1")
        st = dict(B.section27_status(bo, learned_derived=True, manifest_verified=True)); self.assertEqual([n for n in (4, 5, 6, 18, 21, 23, 27, 28, 30, 32, 33) if st[n] != "NO_SOURCE_KEY"], [])
