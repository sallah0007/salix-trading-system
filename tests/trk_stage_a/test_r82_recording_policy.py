"""R82 item 13: TEST-ONLY recording-policy ILLUSTRATIONS (explicitly authorized by Manager 72; SYNTHETIC; CODER_AUTHORED_EXECUTION). NO schedule, field, retention, rights or backfill policy is adopted: every number below (10/20/30, budget 2, expiry 25) is an isolated SIM parameter written in this file.
SOURCE vs EXAMPLE vs MISSING INPUT: SOURCE = nothing was opened in R82 (Composer ~88368 mutant 83, Registry ~8319-9528 are Manager-cited, not read); EXAMPLE = the model below; MISSING = a governed policy reference, rights authority, retention rule, backfill authorization, cadence. The model is a tests-only reference model: the recording rule itself is not in the Core (reported), only admission/availability/half-open-fence history is, and those are exercised on the REAL Core and adapter.
Formula approval and recording permission are two SEPARATE booleans; neither implies the other."""
import dataclasses as dc, unittest
from stage_a.errors import Refusal
from stage_a.tracker import build_output_check as B
from .test_r80_s0_observation_composition import core, put, adapter, resolve

@dc.dataclass(frozen=True)
class Policy: ref: str; pairs: tuple; mode: str; times: tuple = (); expires: int = 10**9; paused: tuple = ()
KNOWN = {"POLICY-SIM-1"}
class Model:
    """supplied-parameter recording model over the real Core. `enforce` toggles each protection for the mutation controls"""
    def __init__(self, c, budget=2, rights=lambda inst, tf: True, enforce=None): self.c, self.budget, self.rights, self.audit, self.log = c, budget, rights, [], []; self.enforce = enforce or {"policy_for_excess", "known_policy", "rights", "backfill_auth", "expiry", "paused"}
    def authorize(self, formula_pairs, policy):
        need = set(formula_pairs)
        if "policy_for_excess" in self.enforce and len(need) > self.budget and policy is None: raise Refusal("%d>%d" % (len(need), self.budget), code="SIM_RECORDING_EXCESS_WITHOUT_POLICY")           # mutant 83 model: breadth/cost beyond the supplied budget needs a policy ref
        if policy is not None:
            if "known_policy" in self.enforce and policy.ref not in KNOWN: raise Refusal(policy.ref, code="SIM_RECORDING_POLICY_UNKNOWN_HELD")
            if not need <= set(policy.pairs): raise Refusal("pairs", code="SIM_RECORDING_POLICY_DOES_NOT_COVER_FORMULA")
        return True
    def record(self, policy, inst, tf, bar, t, on_demand=False, backfill_auth=None):
        if "rights" in self.enforce and not self.rights(inst, tf): raise Refusal(inst, code="SIM_RECORDING_RIGHTS_MISSING")
        if (inst, tf) not in policy.pairs: raise Refusal(inst + tf, code="SIM_RECORDING_PAIR_NOT_IN_POLICY")
        if "expiry" in self.enforce and t >= policy.expires: raise Refusal(str(t), code="SIM_RECORDING_POLICY_EXPIRED")
        if policy.mode == "AUTOMATIC" and not on_demand and t not in policy.times: raise Refusal(str(t), code="SIM_RECORDING_NOT_A_SCHEDULED_TIME")
        if policy.mode == "ON_DEMAND" and not on_demand: raise Refusal(str(t), code="SIM_RECORDING_ON_DEMAND_ONLY")
        if "paused" in self.enforce and t in policy.paused and backfill_auth is None: raise Refusal(str(t), code="SIM_RECORDING_PAUSED_HELD")
        r, k = put(self.c, tf, bar, t, instrument=inst); self.log.append((inst, tf, bar, t, r)); return r, k
    def backfill(self, policy, inst, tf, bar, observed_at, wall_now, auth):
        if "backfill_auth" in self.enforce and (auth is None or auth.get("policy") != policy.ref or not auth.get("audit_id")): raise Refusal("auth", code="SIM_BACKFILL_NOT_AUTHORIZED")
        r, k = put(self.c, tf, bar, wall_now, instrument=inst)                  # the bar is available only from the time it was actually admitted (wall_now): no backdated availability
        self.audit.append({"audit_id": auth["audit_id"], "policy": policy.ref, "bar": bar, "observed_at": observed_at, "available_asof": wall_now}); return r, k

P4 = (("XAUUSD", "H1"), ("XAUUSD", "H4"), ("EURUSD", "H1"), ("EURUSD", "H4")); P2 = P4[:2]
class T(unittest.TestCase):
    def test_1_formula_approval_and_recording_permission_are_separate_and_neither_implies_the_other(self):
        import inspect
        c = core(); m = Model(c); pol = Policy("POLICY-SIM-1", P2, "AUTOMATIC", (10, 20, 30))
        self.assertTrue(m.authorize(P2, None)); self.assertEqual((m.log, c.observations_for("XAUUSD")), ([], []))                 # a formula that is approved (authorize) records NOTHING
        self.assertNotIn("formula_pairs", inspect.signature(Model.record).parameters)                                              # recording never consults a formula approval
        self.assertEqual(m.record(pol, "XAUUSD", "H1", "r10", 10)[0], "NEW")                                                       # a recording permission with NO formula approval step records
        with self.assertRaises(Refusal) as r: m.authorize(P4, None)
        self.assertEqual(r.exception.code, "SIM_RECORDING_EXCESS_WITHOUT_POLICY"); self.assertEqual(len(m.log), 1)               # and a refused formula authorization does not remove what a recording permission recorded
        with self.assertRaises(Refusal) as r: m.record(dc.replace(pol, pairs=()), "XAUUSD", "H1", "x", 10)
        self.assertEqual(r.exception.code, "SIM_RECORDING_PAIR_NOT_IN_POLICY")                                                     # a pair outside the policy does not record even though the formula authorize() above passed
    def test_2_mutant_83_two_by_two_against_a_budget_of_two_needs_a_policy_ref(self):
        m = Model(core(), budget=2)
        with self.assertRaises(Refusal) as r: m.authorize(P4, None)
        self.assertEqual(r.exception.code, "SIM_RECORDING_EXCESS_WITHOUT_POLICY")
        self.assertTrue(m.authorize(P2, None))                                                                              # within budget: no policy needed (positive control)
        self.assertTrue(m.authorize(P4, Policy("POLICY-SIM-1", P4, "ON_DEMAND")))                                           # with a known covering policy: allowed
        for bad, c in ((Policy("POLICY-UNKNOWN", P4, "ON_DEMAND"), "SIM_RECORDING_POLICY_UNKNOWN_HELD"), (Policy("POLICY-SIM-1", P2, "ON_DEMAND"), "SIM_RECORDING_POLICY_DOES_NOT_COVER_FORMULA")):
            with self.assertRaises(Refusal) as r: m.authorize(P4, bad)
            self.assertEqual(r.exception.code, c)
    def test_3_automatic_10_20_30_versus_on_demand_idempotent_repeats(self):
        c = core(); m = Model(c); auto = Policy("POLICY-SIM-1", P2, "AUTOMATIC", (10, 20, 30)); od = Policy("POLICY-SIM-1", P2, "ON_DEMAND")
        for t in (10, 20, 30): self.assertEqual(m.record(auto, "XAUUSD", "H1", "a%d" % t, t)[0], "NEW")
        with self.assertRaises(Refusal) as r: m.record(auto, "XAUUSD", "H1", "a25", 25)
        self.assertEqual(r.exception.code, "SIM_RECORDING_NOT_A_SCHEDULED_TIME"); self.assertEqual(m.record(auto, "XAUUSD", "H1", "a25", 25, on_demand=True)[0], "NEW")      # an explicit on-demand request is a different path
        with self.assertRaises(Refusal) as r: m.record(od, "XAUUSD", "H1", "o1", 10)
        self.assertEqual(r.exception.code, "SIM_RECORDING_ON_DEMAND_ONLY"); self.assertEqual(m.record(od, "XAUUSD", "H1", "o1", 10, on_demand=True)[0], "NEW")
        n = len(c.observations_for("XAUUSD")); self.assertEqual(m.record(auto, "XAUUSD", "H1", "a10", 10)[0], "IDEMPOTENT_REPEAT"); self.assertEqual(len(c.observations_for("XAUUSD")), n)      # the Core's idempotent REPEAT: no duplicate
    def test_4_pause_at_20_holds_the_watermark_and_a_gap_is_not_filled_and_expiry_deletes_nothing(self):
        c = core(); m = Model(c); pol = Policy("POLICY-SIM-1", P2, "AUTOMATIC", (10, 20, 30), expires=25, paused=(20,))
        m.record(pol, "XAUUSD", "H1", "a10", 10)
        with self.assertRaises(Refusal) as r: m.record(pol, "XAUUSD", "H1", "a20", 20)
        self.assertEqual(r.exception.code, "SIM_RECORDING_PAUSED_HELD")
        with self.assertRaises(Refusal) as r: m.record(pol, "XAUUSD", "H1", "a30", 30)
        self.assertEqual(r.exception.code, "SIM_RECORDING_POLICY_EXPIRED")                                                  # expired: no new record ...
        self.assertEqual([k for k, f, av, v in c.observations_for("XAUUSD")].__len__(), 1); self.assertEqual(c.observations_for("XAUUSD")[0][2], 10)       # ... and the earlier record is NOT deleted; the 20 gap is absent, not synthesised
    def test_5_authorized_backfill_is_audited_separately_and_cannot_change_an_earlier_view(self):
        c = core(); m = Model(c); pol = Policy("POLICY-SIM-1", P2, "AUTOMATIC", (10, 20, 30), paused=(20,)); put(c, "H4", "p4", 5)
        m.record(pol, "XAUUSD", "H1", "a10", 10); before = resolve(adapter(c), q=22, fence=22)["resolved_manifest_hash"]
        with self.assertRaises(Refusal) as r: m.backfill(pol, "XAUUSD", "H1", "a20", 20, 40, None)
        self.assertEqual(r.exception.code, "SIM_BACKFILL_NOT_AUTHORIZED"); self.assertEqual(m.audit, [])
        m.backfill(pol, "XAUUSD", "H1", "a20", 20, 40, {"policy": "POLICY-SIM-1", "audit_id": "AUD-1"})
        self.assertEqual(m.audit, [{"audit_id": "AUD-1", "policy": "POLICY-SIM-1", "bar": "a20", "observed_at": 20, "available_asof": 40}])      # a SEPARATE audit record
        self.assertEqual(resolve(adapter(c), q=22, fence=22)["resolved_manifest_hash"], before)                              # historical isolation: the view at fence 22 is unchanged (the backfilled bar is available from 40)
        self.assertNotEqual(resolve(adapter(c), q=45, fence=45)["resolved_manifest_hash"], before)                           # a LATER view sees it
    def test_6_missing_rights_and_unknown_pairs_refuse_before_any_admission(self):
        c = core(); m = Model(c, rights=lambda i, t: i != "EURUSD"); pol = Policy("POLICY-SIM-1", P4, "ON_DEMAND")
        with self.assertRaises(Refusal) as r: m.record(pol, "EURUSD", "H1", "e", 10, on_demand=True)
        self.assertEqual(r.exception.code, "SIM_RECORDING_RIGHTS_MISSING"); self.assertEqual(c.observations_for("EURUSD"), [])
        self.assertEqual(m.record(pol, "XAUUSD", "H1", "x", 10, on_demand=True)[0], "NEW")                                   # control: rights present
    def test_7_each_protection_can_fail_when_removed_mutation_controls(self):
        for drop, run, want in (("policy_for_excess", lambda m: m.authorize(P4, None), "SIM_RECORDING_EXCESS_WITHOUT_POLICY"), ("known_policy", lambda m: m.authorize(P4, Policy("POLICY-UNKNOWN", P4, "ON_DEMAND")), "SIM_RECORDING_POLICY_UNKNOWN_HELD"),
                                ("rights", lambda m: m.record(Policy("POLICY-SIM-1", P2, "ON_DEMAND"), "XAUUSD", "H1", "x", 10, on_demand=True), "SIM_RECORDING_RIGHTS_MISSING"), ("expiry", lambda m: m.record(Policy("POLICY-SIM-1", P2, "ON_DEMAND", expires=5), "XAUUSD", "H1", "x", 10, on_demand=True), "SIM_RECORDING_POLICY_EXPIRED"),
                                ("backfill_auth", lambda m: m.backfill(Policy("POLICY-SIM-1", P2, "ON_DEMAND"), "XAUUSD", "H1", "x", 1, 2, None), "SIM_BACKFILL_NOT_AUTHORIZED"),
                                ("paused", lambda m: m.record(Policy("POLICY-SIM-1", P2, "ON_DEMAND", paused=(10,)), "XAUUSD", "H1", "x", 10, on_demand=True), "SIM_RECORDING_PAUSED_HELD")):
            on = Model(core(), rights=lambda i, t: False if drop == "rights" else True); off = Model(core(), rights=lambda i, t: False if drop == "rights" else True, enforce={"policy_for_excess", "known_policy", "rights", "backfill_auth", "expiry", "paused"} - {drop})
            with self.assertRaises(Refusal) as r: run(on)
            self.assertEqual(r.exception.code, want, drop)
            try: run(off); removed_passes = True
            except (Refusal, TypeError, KeyError) as e: removed_passes = getattr(e, "code", "") != want
            self.assertTrue(removed_passes, drop)                                                                           # with the protection removed the SAME call no longer refuses with that code
    def test_8_the_33_section_27_classes_and_group_23_are_unchanged_by_any_example(self):
        from stage_a.tracker.build_output_check import SECTION27_GROUPS as G
        self.assertEqual((len(G), sum(1 for g in G if g[2] == "PROSE")), (33, 11))
        bo = {k: "v" for k in B.KNOWN_TOKEN_FIELDS}; bo.update(PROSE_MATERIALIZATION_POLICY_REF="POLICY-SIM-1", D5_MATERIALIZATION_QUERY_POLICY_REFERENCE="POLICY-SIM-1")
        st = dict(B.section27_status(bo, learned_derived=True, manifest_verified=True))
        self.assertEqual([n for n in (4, 5, 6, 18, 21, 23, 27, 28, 30, 32, 33) if st[n] != "NO_SOURCE_KEY"], [])          # the recording policy example is NOT a source key and moves no group: the D5 change note is not a key either
