"""R80 S2 (SYNTHETIC; CODER_AUTHORED_EXECUTION): (a) the 33 Composer V9 s27 groups classified by what the Tracker code can establish; (b) bounded synthetic cadence/eligibility examples on the public admit->adapter path.
SOURCE READ LIMIT: no Drive source was opened in R80. The classification reads ONLY `stage_a/tracker/build_output_check.py` (`SECTION27_GROUPS`, `section27_status`) and the Manager-stated inventory (13 TOKEN, 9 MANIFEST, 11 PROSE = 4,5,6,18,21,23,27,28,30,32,33). `SOURCE_FIELD` = the code names a wire key; `MANIFEST_CARRIED` = carried by a verified manifest; `MISSING_WIRE_INPUT` = the source names it in prose only, so NO key exists and none is invented; a POLICY PROPOSAL needs the authority named. Nothing here is a verdict that a prose group is satisfied."""
import unittest
from stage_a.errors import Refusal
from stage_a.tracker import build_output_check as B
from stage_a.tracker.build_output_check import SECTION27_GROUPS as G
from .test_r80_s0_observation_composition import core, put, adapter, resolve

PROSE = (4, 5, 6, 18, 21, 23, 27, 28, 30, 32, 33)
class Classify(unittest.TestCase):
    def test_1_inventory_matches_the_managers_13_9_11_and_the_classes_are_exclusive(self):
        self.assertEqual(len(G), 33); self.assertEqual([g[0] for g in G], list(range(1, 34)))
        kinds = {k: [g[0] for g in G if g[2] == k] for k in ("TOKEN", "MANIFEST", "PROSE")}
        self.assertEqual((len(kinds["TOKEN"]), len(kinds["MANIFEST"]), len(kinds["PROSE"])), (13, 9, 11)); self.assertEqual(tuple(kinds["PROSE"]), PROSE)
        self.assertEqual(set(sum(kinds.values(), [])), set(range(1, 34)))
    def test_2_every_prose_group_reports_no_source_key_and_never_passes_even_for_a_fully_populated_package(self):
        bo = {k: "v" for k in B.KNOWN_TOKEN_FIELDS}; st = dict(B.section27_status(bo, learned_derived=True, manifest_verified=True))
        for n in PROSE: self.assertEqual(st[n], "NO_SOURCE_KEY", n)                                                 # a populated package cannot make a prose group PASS
        for n in (1, 2, 3, 7, 8, 9, 10, 11, 12, 13, 22, 31): self.assertEqual(st[n], "PRESENT", n)
        self.assertEqual(st[14], "CARRIED_BY_VERIFIED_MANIFEST"); self.assertEqual(st[26], "PRESENT")
        bo2 = dict(bo, PROSE_MATERIALIZATION_POLICY_REF="x", D5_MATERIALIZATION_QUERY_POLICY_REFERENCE="x"); st2 = dict(B.section27_status(bo2, learned_derived=True, manifest_verified=True))
        self.assertEqual(st2[23], "NO_SOURCE_KEY")                                                                    # group 23: a guessed key name does NOT satisfy it. Policy requirement (Composer s7A/s9) and the missing wire field are SEPARATE: absence of a key is reported, not verified, not defaulted
    def test_3_mutation_a_token_group_with_a_missing_key_is_absent_not_present(self):
        bo = {k: "v" for k in B.KNOWN_TOKEN_FIELDS}; del bo["BUILT_AT"]; self.assertEqual(dict(B.section27_status(bo, learned_derived=False, manifest_verified=True))[31], "ABSENT_TOKEN:BUILT_AT")

# bounded cadence/eligibility examples: formula eligibility (what a bar MAY feed) is separate from cadence (when bars arrive), retention, pause/backfill and rights
class Cadence(unittest.TestCase):
    def test_4_two_scopes_and_timeframes_do_not_leak_into_each_other(self):
        c = core(); put(c, "H4", "a4", 5); put(c, "H1", "a1", 8); put(c, "H4", "e4", 5, instrument="EURUSD"); put(c, "H1", "e1", 9, instrument="EURUSD")
        x = resolve(adapter(c), inst="XAUUSD"); e = resolve(adapter(c), inst="EURUSD")
        self.assertEqual((x["state"], e["state"]), ("RESOLVED", "RESOLVED")); self.assertNotEqual(x["manifest"].canonical_bar_or_event_identity, e["manifest"].canonical_bar_or_event_identity)
        self.assertEqual(resolve(adapter(c), inst="GBPUSD")["state"], "HELD_NO_RECORDED_OBSERVATIONS")                  # an unrelated scope has no rows: a held search, never an inherited result
    def test_5_duplicate_bars_are_idempotent_and_late_arrival_is_not_retroactively_available(self):
        c = core(); put(c, "H4", "p4", 5); put(c, "H1", "h1", 8); put(c, "H1", "h1", 8)                                    # a duplicate bar is REPEAT: one row
        before = resolve(adapter(c), fence=10, q=10); self.assertEqual(before["manifest"].canonical_bar_or_event_identity, c.obs_key(__import__("tests.trk_stage_a.test_r24_core", fromlist=["facts"]).facts(timeframe="H1", bar_identity="h1")))
        late_key = put(c, "H1", "late", 20)[1]                                                                             # a bar for an EARLIER time that only became available at 20
        again = resolve(adapter(c), fence=10, q=10); self.assertEqual(again["manifest"].canonical_bar_or_event_identity, before["manifest"].canonical_bar_or_event_identity)       # the earlier decision is unchanged: no retroactive availability
        after = resolve(adapter(c, wm={"H4": 9, "H1": 21}), fence=21, q=21); self.assertEqual(after["manifest"].canonical_bar_or_event_identity, late_key)                            # visible only to a later fence
    def test_6_pause_and_resume_a_gap_is_a_held_watermark_not_a_filled_bar(self):
        c = core(); put(c, "H4", "p4", 5); put(c, "H1", "h1", 8)
        with self.assertRaises(Refusal) as x: resolve(adapter(c, wm={"H4": 9}), fence=30, q=30)                          # the feed paused: no H1 watermark supplied -> controlled Refusal, no manifest
        self.assertEqual(x.exception.code, "SNAPSHOT_WATERMARK_SOURCE_RETURNED_NON_WATERMARK"); resumed = resolve(adapter(c, wm={"H4": 9, "H1": 30}), fence=30, q=30); self.assertEqual(resumed["state"], "RESOLVED")      # resume: supplying the watermark restores it; nothing was invented for the gap
    def test_7_not_modelled_here_is_reported_not_stubbed(self):
        from stage_a.core.tracker_core import OBS_FACTS_CANDIDATE as O
        for k in ("rights", "retention", "cadence", "backfill_mode", "materialization_mode"): self.assertNotIn(k, O)        # no wire key exists for rights/cadence/retention/backfill/materialization: PROPOSAL needing the Registry/Composer decision owner, never a default
