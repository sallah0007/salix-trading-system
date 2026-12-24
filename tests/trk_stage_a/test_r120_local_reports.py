"""R120 S3 (MR09 / MR10 / MR13 local SIM reporting; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; read only). Each test names the R119 defect it pins (all found on 6f45bb4f)."""
import copy, datetime, unittest
from stage_a.candidate_s3a import sim_local_reports as R
from stage_a.errors import Refusal
from .test_r119_local_reports import Mr10Mr13 as _M, U, GOOD, EVID, SRC, V, J, PROOF, RECORDS, VU
from .r126_dest import complete
def code(f):
    try: f()
    except Refusal as e: return e.code
    return None
class Columns(unittest.TestCase):
    def test_1_the_history_is_14_actual_columns_plus_destination_26_onward_not_the_wrong_55_split(self):
        lead = ("Dataset", "Recipient", "Date", "Sample time", "Variable", "Route", "Request reference", "Expected", "Issue recorded", "Receipt confirmed", "Use confirmed", "Status", "Reason", "Evidence reference")
        self.assertEqual(R.VARIABLE_HISTORY_COLUMNS[:14], lead); self.assertEqual((len(R.VARIABLE_HISTORY_COLUMNS), len(R.DESTINATION_COLUMNS), len(R.COMPOSER_COLUMNS)), (55, 67, 24))
        self.assertEqual(R.VARIABLE_HISTORY_COLUMNS[14:], R.DESTINATION_COLUMNS[26:]); self.assertEqual((R.VARIABLE_HISTORY_COLUMNS[14], R.VARIABLE_HISTORY_COLUMNS[-1]), ("Variable ID", "Use reference"))
        self.assertNotEqual(R.VARIABLE_HISTORY_COLUMNS, R.DESTINATION_COLUMNS[12:]); self.assertTrue(R.check_columns(list(R.VARIABLE_HISTORY_COLUMNS), R.VARIABLE_HISTORY_COLUMNS)); self.assertFalse(R.check_columns(list(R.DESTINATION_COLUMNS[12:]), R.VARIABLE_HISTORY_COLUMNS))
    def test_2_exact_seconds_utc_parse_in_both_forms_and_a_missing_precision_is_never_guessed(self):
        a, b = R._ts("2026-01-01 11:15:00"), R._ts("2026-01-01T11:15:00Z"); self.assertEqual(a, b); self.assertIsNotNone(a)
        for bad in ("2026-01-01", "2026-01-01 11:15", "2026-01-01T11:15Z", "2026-01-01 11:15:00.5", "2026-01-01T11:15:00+00:00", "2026-01-01T11:15:00", " 2026-01-01 11:15:00", "2026-13-01 11:15:00", None, 5): self.assertIsNone(R._ts(bad), bad)
class Due(unittest.TestCase):
    S, E = U(2026, 1, 1), U(2026, 1, 3)
    def st(self, **k): return dict(dict(recipient="FW", symbol="X", variable="V", interval="H1", revision="r1", cutoff=0, effective_from=self.S, interval_minutes=15, included=True, stream="A"), **k)
    def test_3_a_and_b_on_one_series_never_overwrite_each_other_and_the_input_order_does_not_matter(self):
        a, b = self.st(), self.st(stream="B", demands=[self.S + 900, self.S + 1800])
        one = R.due_checks([a, b], self.S, self.E)[0]; two = R.due_checks([b, a], self.S, self.E)[0]; self.assertEqual(one, two)
        self.assertEqual({c["stream"] for c in one}, {"A", "B"}); self.assertEqual(len([c for c in one if c["stream"] == "B"]), 2); self.assertEqual(len([c for c in one if c["stream"] == "A"]), 192)
        t = self.S + 3600; same = [dict(a, revision="rA"), dict(b, revision="rB", effective_from=t)]; self.assertEqual(R.due_checks(same, self.S, self.E)[0], R.due_checks(same[::-1], self.S, self.E)[0])
    def test_4_a_demand_before_the_setting_is_effective_is_not_due_the_900_150_930_1281_case(self):
        s = self.st(stream="B", effective_from=900, demands=[150, 930, 1281]); got = R.due_checks([s], 0, 1800)[0]; self.assertEqual([c["check"] for c in got], [930, 1281])
        self.assertEqual([c["check"] for c in R.due_checks([dict(s, demands=[1281, 930, 150])], 0, 1800)[0]], [930, 1281])
    def test_5_a_longer_cadence_needs_an_explicit_anchor_and_calendar_never_midnight(self):
        for im in (60, 120):
            self.assertEqual(code(lambda: R.due_checks([self.st(interval_minutes=im)], self.S, self.E)), "SIM_LOCAL_REPORT_SETTING_MALFORMED", im)
            self.assertEqual(code(lambda: R.due_checks([self.st(interval_minutes=im, anchor=self.S + 900)], self.S, self.E)), "SIM_LOCAL_REPORT_SETTING_MALFORMED", "no calendar")
        got = R.due_checks([self.st(interval_minutes=60, anchor=self.S + 11 * 3600 + 900, calendar="UTC-24x7")], self.S, self.E)[0]
        self.assertTrue(all((c["check"] - self.S - 900) % 3600 == 0 and c["check"] >= self.S + 11 * 3600 + 900 for c in got)); self.assertEqual(got[0]["check"], self.S + 11 * 3600 + 900)
    def test_6_two_settings_at_one_effective_time_with_different_content_are_a_held_conflict_and_identical_ones_collapse(self):
        self.assertEqual(code(lambda: R.due_checks([self.st(), self.st(revision="r2")], self.S, self.E)), "SIM_LOCAL_REPORT_SETTING_CONFLICT")
        self.assertEqual(R.due_checks([self.st(), self.st()], self.S, self.E)[0], R.due_checks([self.st()], self.S, self.E)[0])
    def test_7_exclusion_and_reinclusion_keep_the_first_excluded_check(self):
        x = self.st(included=False, effective_from=self.S + 3600, revision="r2"); y = self.st(effective_from=self.S + 7200, revision="r3")
        got, firsts = R.due_checks([self.st(), x, y], self.S, self.E); self.assertEqual(firsts[("A", ("FW", "X", "V", "H1"))], self.S + 3600); self.assertFalse([c for c in got if self.S + 3600 <= c["check"] < self.S + 7200]); self.assertTrue([c for c in got if c["check"] >= self.S + 7200])
class Status(unittest.TestCase):
    C = {"series": ("FW", "X", "V", "H1"), "check": 1000, "stream": "A", "revision": "r1", "cutoff": 0, "interval_minutes": 15}
    def test_8_string_false_flags_are_malformed_and_never_proven_use(self):
        for ev in (dict(use_confirmed="False", receipt="R"), dict(use_confirmed=True, receipt="False"), dict(use_confirmed=True, receipt=False), dict(display_confirmed="False", receipt=True)): self.assertNotIn(R.classify(self.C, ev), ("proven-use", "displayed"), ev)
        self.assertEqual(R.classify(self.C, dict(use_confirmed=True, receipt=True)), "proven-use"); self.assertEqual(R.classify(self.C, dict(use_confirmed=True, receipt="R-1")), "proven-use")
    def test_9_a_blocker_or_a_contradiction_never_gives_current_green_proof_and_history_stays_separate(self):
        k = R.ckey(self.C)
        for blocker in R.BLOCKERS:
            ev = {"use_confirmed": True, "receipt": True, blocker: True}; row = R.report([self.C], {k: ev}, now=2000)["rows"][0]; self.assertEqual(row["status"], "proven-use"); self.assertEqual(row["current"], "NOT_CURRENT:" + blocker.upper(), blocker)
        self.assertEqual(R.report([self.C], {k: dict(use_confirmed=True, receipt=True)}, now=2000)["rows"][0]["current"], "CURRENT_PROOF")
        self.assertEqual(R.report([self.C], {k: dict(use_confirmed=True)}, now=2000)["rows"][0]["current"], "NOT_CURRENT:CONTRADICTORY_USE_OR_DISPLAY_WITHOUT_RECEIPT")
        self.assertEqual(R.report([self.C], {k: dict(use_confirmed="False", receipt=True)}, now=2000)["rows"][0]["status"], "held")
    def test_10_a_missed_drilldown_keeps_recipient_stream_revision_instrument_and_timeframe(self):
        row = R.report([self.C], {}, now=2000)["rows"][0]; d = R.drill_down(row, {}, [], {}); self.assertEqual((d["recipient"], d["stream"], d["settings"]["revision"], d["instrument"], d["timeframe"]), ("FW", "A", "r1", "X", "H1"))
class Composer(unittest.TestCase):
    DEST = complete({"Receipt ID": "RC-F", "Package ID": "PK-F", "Use reference": "U-F", "Requested by": "FW", "Request version": "v1", "Destination": "FW", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
    ML = complete({"Receipt ID": "RC-M", "Package ID": "PK-M", "Use reference": "U-M", "Requested by": "ML", "Request version": "v2", "Destination": "ML", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
    def test_11_a_verified_use_needs_a_real_destination_and_typed_true_flags(self):
        base = V(dict(GOOD), evidence=dict(EVID)); ok = dict(cadence_known=True, calendar_known=True, adapter_known=True)
        self.assertFalse(VU({}, expected=self.DEST, proof=PROOF, base=base, **ok)["verified_use"]); self.assertIn("DESTINATION_ROW_MISSING_INCOMPLETE_OR_PLACEHOLDER", VU({}, expected=self.DEST, proof=PROOF, base=base, **ok)["why"])
        self.assertTrue(VU(self.DEST, expected=self.DEST, proof=PROOF, base=base, **ok)["verified_use"]); self.assertFalse(VU(self.DEST, expected=self.DEST, proof=PROOF, base=dict(base, verified_use="False"), **ok)["verified_use"])
        for k in ok: self.assertFalse(VU(self.DEST, expected=self.DEST, proof=PROOF, base=base, **dict(ok, **{k: "True"}))["verified_use"], k)
    def test_12_exchange_of_each_of_the_six_identity_fields_between_fw_and_ml_is_detected_individually(self):
        exp = {"FW": self.DEST, "ML": self.ML}; self.assertEqual(R.swap_findings(self.DEST, self.ML, exp), [])
        for k in R.DEST_KEYS:
            fw, ml = dict(self.DEST, **{k: self.ML[k]}), dict(self.ML, **{k: self.DEST[k]}); got = R.swap_findings(fw, ml, exp); self.assertIn("SWAPPED:" + k, got, (k, got)); self.assertEqual(len([g for g in got if g.endswith(":" + k)]), 1, (k, got))
            only = R.swap_findings(dict(self.DEST, **{k: "ZZ"}), self.ML, exp); self.assertIn("WRONG_FOR_SIDE:" + k, only, k)
class Mr10(unittest.TestCase):
    CH = _M.CH
    def test_13_each_link_ill_typed_or_unevidenced_keeps_the_chain_incomplete(self):
        self.assertTrue(J(dict(self.CH))["complete"])
        for n, bad in (("validation", False), ("tracker_acceptance", False), ("returned_utc", "bad"), ("ordered_inputs", "missing"), ("validation", "True"), ("returned_utc", "2026-01-01"), ("ordered_inputs", ["", "X"])):
            got = J(dict(self.CH, **{n: bad})); self.assertFalse(got["complete"], (n, bad)); self.assertIn(n, got["invalid"]); self.assertIsNone(got["links"][n])
        for n in R.MR10_LINKS:
            ev = {k: v for k, v in self.CH["evidence"].items() if k != n}; got = J(dict(self.CH, evidence=ev)); self.assertFalse(got["complete"], n); self.assertIn("EVIDENCE:" + n, got["withheld"])
        self.assertFalse(J({k: v for k, v in self.CH.items() if k != "evidence"})["complete"])
        self.assertTrue(J(dict(self.CH, returned_utc="2026-01-01 11:00:10"), records=dict(RECORDS, **{"EV-returned_utc": {"link": "returned_utc", "value": "2026-01-01 11:00:10"}}))["complete"], "the space form is exact seconds too")
class Mr13(unittest.TestCase):
    E = lambda self, value, **k: dict(dict(variable_id="V1", symbol="X", timeframe="H1", version="v1", effective_from=0, effective_through=None, value=value, supported=True, health_ref="HR-" + str(value), evidence_ref="EV-" + str(value)), **k)
    def test_14_same_scope_overlapping_values_102_and_109_are_withheld_in_both_directions_with_details_and_health(self):
        es = [self.E("102"), self.E("109", effective_from=50)]
        fw = R.forward_lookup(es, "X", "H1", "v1", 100); self.assertEqual([r["value"] for r in fw], [None, None]); self.assertTrue(all(r["withheld"] for r in fw))
        self.assertEqual([c["other_value"] for c in fw[0]["conflict"]], ["109"]); self.assertEqual([r["health_ref"] for r in fw], ["HR-102", "HR-109"]); self.assertEqual({(r["asof"], r["version"], r["symbol"], r["timeframe"]) for r in fw}, {(100, "v1", "X", "H1")})
        rv = R.reverse_lookup(es, "V1"); self.assertEqual(rv["conflicts"], [(0, 50)]); self.assertEqual({w[6] for w in rv["where"]}, {"EV-102", "EV-109"})
        self.assertEqual(R.forward_lookup(es, "X", "H1", "v1", 10)[0]["value"], "102", "before the overlap there is no conflict"); self.assertEqual(R.forward_lookup(es[::-1], "X", "H1", "v1", 100)[0]["withheld"], True)
    def test_15_a_different_scope_is_not_a_conflict_and_local_export_import_round_trips_with_a_reverse_trace(self):
        es = [self.E("102"), self.E("109", version="v2"), self.E("7", variable_id="V2", effective_through=500, supported=False, health_ref=None)]
        self.assertEqual(R.forward_lookup(es, "X", "H1", "v1", 100)[0]["value"], "102"); text = R.export_entries(es); back = R.import_entries(text); self.assertEqual(back, es); self.assertEqual(R.export_entries(back), text)
        for f in (lambda: R.import_entries("a,b\n1,2\n"), lambda: R.import_entries(text.replace("\n0,", "\nx,", 1).replace(",0,", ",zz,", 1))): self.assertTrue((code(f) or "").startswith("SIM_LOCAL_REPORT_IMPORT"))
        for e in es:
            fw = R.forward_lookup(back, e["symbol"], e["timeframe"], e["version"], 100); hit = [r for r in fw if r["variable_id"] == e["variable_id"]]
            if hit: self.assertIn((e["symbol"], e["timeframe"], e["version"]), [w[:3] for w in R.reverse_lookup(back, hit[0]["variable_id"])["where"]])
