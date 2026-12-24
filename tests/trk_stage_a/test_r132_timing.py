"""R132 item 1 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETIC; `qualified` False): the effective-dated, versioned, immutable timing registry `sim_timing_rules` and its use by `bind_source_facts(timing=...)`.
REPRODUCED on d1e6622c (TB74 / R107 fixture): local P1 12:00 with an independent offset of +2h must be 10:00Z; shifting BOTH the facts table and `A.facts` to 12:00Z under the same rule version stayed COMPLETE_VERIFIED with 113/993 on both feeds because the carrier compares the facts with themselves. With a registry the same bind is a typed hold.
Every offset below is a SYNTHETIC CONTROL, not a broker rule."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_assembly as A, sim_timing_rules as T
from .test_r107_source import make, run, code
S = {"provider": "SIM", "server": "SRV1", "dataset": "TEST-PLUS-02"}
SW = T.parse_utc("2026-06-01T00:00:00Z")           # synthetic switch boundary, an independent UTC instant
BIG = 10 ** 10
def reg(extra=None):
    r = T.Registry()
    r.append("CONVERSION", S, [{"start": 0, "end": SW, "offset_s": 7200, "label": "BROKER_WALL"}, {"start": SW, "end": BIG, "offset_s": 10800, "label": "BROKER_WALL"}], "EV-SYN-1", 1)
    return r
def hold(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
REAL = A.facts
def table(rev, utc_p1="2026-01-01T10:00:00Z", utc_p2="2026-01-01T14:00:00Z"):
    t = {}
    for bar, wall, utc in (("P1", "2026-01-01T12:00:00", utc_p1), ("P2", "2026-01-01T16:00:00", utc_p2), ("P4", "2026-01-01T16:00:00", "2026-01-01T14:00:00Z")):
        f = dict(REAL(timeframe="H4" if bar == "P4" else "H1", bar_identity=bar, instrument="XAUUSD")); f.update(broker_time=wall, utc_time=utc, broker_utc_rule=rev); t[bar] = f
    return t
class Registry(unittest.TestCase):
    def test_1_wall_label_converts_by_the_rule_before_at_and_after_the_switch(self):
        r = reg()
        self.assertEqual(r.wall_to_utc(S, "2026-01-01T12:00:00")[3], "2026-01-01T10:00:00Z")
        self.assertEqual(r.wall_to_utc(S, "2026-05-31T23:59:59")[3], "2026-05-31T21:59:59Z")        # last second before the boundary: +2h
        self.assertEqual(r.wall_to_utc(S, "2026-06-01T03:00:00")[3], "2026-06-01T00:00:00Z")        # exactly AT the boundary: +3h
        self.assertEqual(r.wall_to_utc(S, "2026-06-01T12:00:00")[3], "2026-06-01T09:00:00Z")
    def test_2_a_skipped_local_hour_is_held(self):
        r = reg()
        for w in ("2026-06-01T02:00:00", "2026-06-01T02:30:00", "2026-06-01T02:59:59"): self.assertEqual(hold(r.wall_to_utc, S, w), "SIM_TIMING_LOCAL_TIME_SKIPPED_OR_NO_RULE_HELD", w)
    def test_3_a_repeated_local_hour_is_ambiguous_unless_the_independent_utc_selects_one(self):
        r = T.Registry(); sw = SW      # fall back: +3h then +2h: wall 02:00..03:00 occurs twice
        r.append("CONVERSION", S, [{"start": 0, "end": sw, "offset_s": 10800, "label": "BROKER_WALL"}, {"start": sw, "end": BIG, "offset_s": 7200, "label": "BROKER_WALL"}], "EV-SYN-2", 1)
        self.assertEqual(hold(r.wall_to_utc, S, "2026-06-01T02:30:00"), "SIM_TIMING_LOCAL_TIME_REPEATED_AMBIGUOUS_HELD")
        self.assertEqual(r.wall_to_utc(S, "2026-06-01T02:30:00", "2026-05-31T23:30:00Z")[3], "2026-05-31T23:30:00Z")
        self.assertEqual(r.wall_to_utc(S, "2026-06-01T02:30:00", "2026-06-01T00:30:00Z")[3], "2026-06-01T00:30:00Z")
        self.assertEqual(hold(r.wall_to_utc, S, "2026-06-01T02:30:00", "2026-06-01T01:30:00Z"), "SIM_TIMING_CLAIMED_UTC_DIFFERS_FROM_THE_RULE_HELD")
    def test_4_unknown_scope_gap_and_overlap_are_holds_and_nothing_is_guessed(self):
        r = reg()
        self.assertEqual(hold(r.wall_to_utc, {"provider": "OTHER", "server": "SRV1"}, "2026-01-01T12:00:00"), "SIM_TIMING_SCOPE_UNKNOWN_HELD")
        self.assertEqual(hold(r.resolve, "CONVERSION", S, -5), "SIM_TIMING_INSTANT_NOT_COVERED_HELD")
        self.assertEqual(hold(r.resolve, "CONVERSION", S, BIG), "SIM_TIMING_INSTANT_NOT_COVERED_HELD")
        g = T.Registry(); g.append("CONVERSION", S, [{"start": 0, "end": 100, "offset_s": 0, "label": "UTC_ALREADY"}, {"start": 200, "end": 300, "offset_s": 0, "label": "UTC_ALREADY"}], "EV", 1)
        self.assertEqual(hold(g.resolve, "CONVERSION", S, 150), "SIM_TIMING_INSTANT_NOT_COVERED_HELD")
        self.assertEqual(hold(T.Registry().append, "CONVERSION", S, [{"start": 0, "end": 100, "offset_s": 0, "label": "UTC_ALREADY"}, {"start": 50, "end": 300, "offset_s": 0, "label": "UTC_ALREADY"}], "EV", 1), "SIM_TIMING_ENTRIES_OVERLAP_HELD")
        self.assertEqual(hold(T.Registry().append, "CONVERSION", {"group": "XAU"}, [{"start": 0, "end": 1, "offset_s": 0, "label": "UTC_ALREADY"}], "EV", 1), "SIM_TIMING_SCOPE_HAS_NO_SOURCE_IDENTITY_HELD")
        self.assertEqual(hold(T.Registry().append, "CONVERSION", S, [{"start": 0, "end": 1, "offset_s": 0, "label": "UTC_ALREADY"}], "", 1), "SIM_TIMING_EVIDENCE_REFERENCE_MISSING_HELD")
        self.assertEqual(hold(T.Registry().append, "CONVERSION", S, [{"start": 0, "end": 1, "offset_s": 60, "label": "UTC_ALREADY"}], "EV", 1), "SIM_TIMING_CONVERSION_ENTRY_MALFORMED_HELD")     # an 'already UTC' stamp can never carry an offset
    def test_5_an_already_utc_dataset_and_a_broker_wall_dataset_are_different_scopes(self):
        r = reg(); u = {"provider": "SIM", "server": "SRV1", "dataset": "API-UTC"}
        r.append("CONVERSION", u, [{"start": 0, "end": BIG, "offset_s": 0, "label": "UTC_ALREADY"}], "EV-SYN-3", 2)
        self.assertEqual(r.wall_to_utc(u, "2026-01-01T12:00:00")[3], "2026-01-01T12:00:00Z"); self.assertEqual(r.wall_to_utc(S, "2026-01-01T12:00:00")[3], "2026-01-01T10:00:00Z")
    def test_6_revisions_are_immutable_and_hash_chained_and_a_tampered_copy_breaks_the_chain(self):
        r = reg(); r.verify_chain(); out = r.revisions(); out[0]["entries"][0]["offset_s"] = 0            # a returned copy is a copy
        self.assertEqual(r.revisions()[0]["entries"][0]["offset_s"], 7200); r.verify_chain()
        r._r[0]["entries"][0]["offset_s"] = 0
        self.assertEqual(hold(r.verify_chain), "SIM_TIMING_CHAIN_BROKEN_HELD")
    def test_7_a_correction_is_a_linked_new_revision_and_as_known_replay_keeps_the_old_answer(self):
        r = reg(); old = r.revisions()[0]["rev_id"]
        pre = r.preview("CONVERSION", S, [{"start": 0, "end": BIG, "offset_s": 7200, "label": "BROKER_WALL"}], "EV-SYN-4", 10, supersedes=old, reason="synthetic: the switch never happened")
        self.assertEqual(pre["diff"], [(SW, BIG, "CHANGED")]); self.assertEqual(len(r.revisions()), 1)              # preview writes nothing
        new = r.append("CONVERSION", S, pre["revision"]["entries"], "EV-SYN-4", 10, supersedes=old, reason="synthetic: the switch never happened")
        self.assertEqual(r.wall_to_utc(S, "2026-06-01T12:00:00", as_known_at=5)[3], "2026-06-01T09:00:00Z")        # as known then
        self.assertEqual(r.wall_to_utc(S, "2026-06-01T12:00:00")[3], "2026-06-01T10:00:00Z")                          # corrected
        self.assertEqual((r.revisions()[0], r.revisions()[1]["supersedes"]), (reg().revisions()[0], old)); self.assertNotEqual(new["rev_id"], old)
        self.assertEqual(hold(r.append, "CONVERSION", S, new["entries"], "EV", 11, supersedes=old, reason="again"), "SIM_TIMING_SUPERSEDES_ALREADY_SUPERSEDED_HELD")
        self.assertEqual(hold(r.append, "CONVERSION", S, new["entries"], "EV", 11, supersedes=new["rev_id"]), "SIM_TIMING_CORRECTION_REASON_MISSING_HELD")
    def test_8_rollback_is_a_new_revision_and_a_second_source_is_untouched(self):
        r = reg(); old = r.revisions()[0]["rev_id"]; o = {"provider": "SIM", "server": "SRV2", "dataset": "TEST-OTHER"}
        r.append("CONVERSION", o, [{"start": 0, "end": BIG, "offset_s": 3600, "label": "BROKER_WALL"}], "EV-SYN-5", 2)
        new = r.append("CONVERSION", S, [{"start": 0, "end": BIG, "offset_s": 0, "label": "BROKER_WALL"}], "EV-SYN-6", 3, supersedes=old, reason="synthetic wrong")
        self.assertEqual(r.wall_to_utc(S, "2026-01-01T12:00:00")[3], "2026-01-01T12:00:00Z")
        back = r.rollback(old, "EV-SYN-7", 4, "synthetic: restore"); self.assertEqual(back["supersedes"], new["rev_id"]); self.assertEqual(len(r.revisions()), 4)
        self.assertEqual(r.wall_to_utc(S, "2026-01-01T12:00:00")[3], "2026-01-01T10:00:00Z"); self.assertEqual(r.wall_to_utc(o, "2026-01-01T12:00:00")[3], "2026-01-01T11:00:00Z")
        self.assertEqual(hold(r.rollback, back["rev_id"], "EV", 5, "x"), "SIM_TIMING_ROLLBACK_TARGET_IS_THE_CURRENT_REVISION_HELD")
    def test_9_midnight_week_and_month_boundaries_and_a_late_old_record(self):
        r = reg()
        for w, u in (("2026-01-01T02:00:00", "2026-01-01T00:00:00Z"), ("2026-01-01T01:59:59", "2025-12-31T23:59:59Z"), ("2026-02-28T23:59:59", "2026-02-28T21:59:59Z"), ("2026-03-01T01:00:00", "2026-02-28T23:00:00Z"), ("2026-01-04T00:00:00", "2026-01-03T22:00:00Z")): self.assertEqual(r.wall_to_utc(S, w)[3], u, w)
        late = r.provenance(S, "2026-03-01T01:00:00", "2026-02-28T23:00:00Z", as_known_at=1)     # arrives long after the switch: the rule of ITS OWN instant applies, by event time
        self.assertEqual((late["entry"], late["utc"]), (0, "2026-02-28T23:00:00Z"))
    def test_10_the_four_kinds_are_separate_and_a_schedule_must_sit_inside_its_own_entry(self):
        r = reg(); ok = [{"start": 0, "end": 1000, "instants": [100, 200]}]
        r.append("BAR_CLOSE", S, ok, "EV-SYN-8", 2); r.append("DELIVERY_SCHEDULE", S, ok, "EV-SYN-9", 2); r.append("SESSION_CALENDAR", S, [{"start": 0, "end": 1000, "record": {"note": "source-owned"}}], "EV-SYN-10", 2)
        self.assertEqual(r.resolve("BAR_CLOSE", S, 5)[0]["kind"], "BAR_CLOSE"); self.assertEqual(hold(r.wall_to_utc, S, "2026-01-01T12:00:00", kind="BAR_CLOSE"), "SIM_TIMING_WALL_CONVERSION_IS_CONVERSION_ONLY_HELD")
        for bad in ([{"start": 0, "end": 1000, "instants": [200, 100]}], [{"start": 0, "end": 1000, "instants": [100, 1000]}], [{"start": 0, "end": 1000, "instants": []}]): self.assertEqual(hold(T.Registry().append, "BAR_CLOSE", S, bad, "EV", 1), "SIM_TIMING_SCHEDULE_ENTRY_MALFORMED_HELD", bad)
    def test_11_restart_rebuilds_the_same_chain_from_the_revisions(self):
        r = reg(); r.append("CONVERSION", {"provider": "SIM", "server": "S9"}, [{"start": 0, "end": BIG, "offset_s": 0, "label": "UTC_ALREADY"}], "EV", 2)
        h = r.verify_chain(); b = T.Registry()
        for x in r.revisions(): b.append(x["kind"], x["scope"], x["entries"], x["evidence_ref"], x["recorded_at"], x["supersedes"], x["reason"])
        self.assertEqual((b.verify_chain(), [x["rev_id"] for x in b.revisions()]), (h, [x["rev_id"] for x in r.revisions()]))
class Feeds(unittest.TestCase):
    def bound(self, kind, r, t, **k):
        f = make(kind); f.bind_source_facts(t, timing=r, timing_scope=S, **k); return f
    def test_12_the_clean_table_under_the_rule_completes_both_feeds_and_records_the_rule_used(self):
        r = reg(); rev = r.revisions()[0]["rev_id"]
        for kind in ("fw", "ml"):
            tb = table(rev); f = self.bound(kind, r, tb); real = A.facts
            A.facts = lambda **k: dict(real(**k), **{x: tb[k["bar_identity"]][x] for x in ("broker_time", "utc_time", "broker_utc_rule")}) if k.get("bar_identity") in tb else real(**k)
            try: self.assertIsNone(code(run, f, kind), kind)
            finally: A.facts = real
            self.assertEqual((f.values, f.read()["status"]), ([113.0, 993.0], "COMPLETE_VERIFIED")); self.assertEqual([x[1:3] for x in f.facts_timing_used], [(rev, 0)] * 3)
    def test_13_both_shifted_to_12z_under_the_same_rule_version_is_held_at_bind_not_complete(self):
        r = reg(); rev = r.revisions()[0]["rev_id"]
        for kind in ("fw", "ml"):
            self.assertEqual(hold(self.bound, kind, r, table(rev, "2026-01-01T12:00:00Z", "2026-01-01T16:00:00Z")), "SIM_TIMING_CLAIMED_UTC_DIFFERS_FROM_THE_RULE_HELD", kind)
    def test_14_shifting_only_the_utc_a_wrong_rule_version_or_an_unscoped_bind_are_held(self):
        r = reg(); rev = r.revisions()[0]["rev_id"]
        self.assertEqual(hold(self.bound, "fw", r, table(rev, utc_p2="2026-01-01T15:00:00Z")), "SIM_TIMING_CLAIMED_UTC_DIFFERS_FROM_THE_RULE_HELD")
        self.assertEqual(hold(self.bound, "fw", r, table("TR-9999-wrong")), "SIM_TIMING_FACT_RULE_VERSION_DIFFERS_FROM_THE_RULE_USED_HELD")
        f = make("fw"); self.assertEqual(hold(f.bind_source_facts, table(rev), timing=r), "SIM_FEED_SOURCE_FACTS_TIMING_SCOPE_MISSING_HELD")
    def test_15_a_rebind_under_another_rule_or_knowledge_time_is_held_and_an_as_known_bind_uses_the_old_revision(self):
        r = reg(); old = r.revisions()[0]["rev_id"]
        new = r.append("CONVERSION", S, [{"start": 0, "end": BIG, "offset_s": 7200, "label": "BROKER_WALL"}], "EV-SYN-11", 10, supersedes=old, reason="synthetic")
        f = make("fw"); f.bind_source_facts(table(old), timing=r, timing_scope=S, as_known_at=5)           # as known: the old revision explains the facts
        self.assertEqual(hold(f.bind_source_facts, table(old), timing=r, timing_scope=S), "SIM_TIMING_FACT_RULE_VERSION_DIFFERS_FROM_THE_RULE_USED_HELD")     # corrected replay: the facts name the superseded version
        g = make("fw"); g.bind_source_facts(table(new["rev_id"]), timing=r, timing_scope=S); self.assertNotEqual(f.facts_timing_used, g.facts_timing_used)
    def test_16_a_cross_boundary_snapshot_resolves_each_input_by_its_own_instant(self):
        r = reg(); rev = r.revisions()[0]["rev_id"]; t = table(rev, "2026-05-31T21:59:59Z", "2026-06-01T00:00:00Z"); t["P1"]["broker_time"] = "2026-05-31T23:59:59"; t["P2"]["broker_time"] = "2026-06-01T03:00:00"
        f = self.bound("fw", r, t); self.assertEqual([(x[0], x[2]) for x in f.facts_timing_used], [("P1", 0), ("P2", 1), ("P4", 0)])
    def test_17_control_without_a_registry_the_both_shifted_facts_still_complete_this_is_the_named_residual(self):
        rev = reg().revisions()[0]["rev_id"]
        for kind in ("fw", "ml"):
            tb = table(rev, "2026-01-01T12:00:00Z", "2026-01-01T16:00:00Z"); tb["P4"]["utc_time"] = "2026-01-01T16:00:00Z"; f = make(kind); f.bind_source_facts(tb); real = A.facts
            A.facts = lambda **k: dict(real(**k), **{x: tb[k["bar_identity"]][x] for x in ("broker_time", "utc_time", "broker_utc_rule")}) if k.get("bar_identity") in tb else real(**k)
            try: self.assertIsNone(code(run, f, kind), kind)
            finally: A.facts = real
            self.assertEqual((f.values, f.read()["status"], f.facts_timing_used), ([113.0, 993.0], "COMPLETE_VERIFIED", None), kind)     # an unbound registry is NOT protection: a caller who omits `timing=` gets the legacy self-comparison
if __name__ == "__main__": unittest.main()
