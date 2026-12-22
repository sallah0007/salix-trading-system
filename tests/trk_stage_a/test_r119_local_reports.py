"""R119 item 8 (MR09 / MR10 / MR13 local SIM report path; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Permanent tests of `sim_local_reports`: the 67 destination headers and 24 Composer strings (counts independently asserted against the brief text, order, 21 common, 55-column history), the Composer row contract with the line-17 example, the MR09 independent enumeration over six months at 15/60/120 minutes (counts computed independently by arithmetic, overlap, change, cancellation, hidden chart, duplicates, late), the MR10 join and the MR13 forward/reverse lookups. Each negative control is paired with a restored positive."""
import copy, datetime, unittest
from stage_a.candidate_s3a import sim_local_reports as R
from stage_a.errors import Refusal
from .r126_dest import complete

def U(y, m, d, h=0, mi=0): return int(datetime.datetime(y, m, d, h, mi, tzinfo=datetime.timezone.utc).timestamp())
def code(fn):
    try: fn(); return None
    except Refusal as e: return e.code
BRIEF67 = "Check date UTC|Destination|Instrument|Exact broker symbol|Variable name|Timeframe|Status|Due|Scope|Quality|Reason code|Comment|Responsible role|Case or decision ID|Scope authority|Last scheduled inclusion UTC|First excluded check UTC|Previous outcome|Disposition|Recorded UTC|Effective date UTC|Route|Selection revision|Planned refresh|Snapshot reference|Display confirmed UTC|Variable ID|Origin|Original provider|Instrument and basis|Created by|Definition state|Sample value|Input values|Lookback|Feed and adapter|Calendar|Definition first created UTC|Version|Version created UTC|Version effective from|Version effective through|Version reason|Raw field or formula|Source contract and schema|Units|Input interval|Output interval|Dispatch cadence|Request version|Requested by|Request start|First excluded date|Decision cutoff UTC|Candle close UTC|Tracker intake UTC|Value created UTC|Available UTC|Raw parent IDs|Calculation run|Value ID and revision|Package ID|Receipt ID|Dispatched UTC|Acknowledged UTC|Use confirmed UTC|Use reference"
GOOD = {"Instrument": "XAUUSD.test", "Exact broker symbol": "XAUUSD.test", "Timeframe": "H1", "Variable ID": "RANGE", "Version": "v1", "Created by": "SIM-DESK", "Original provider": "SIM-PROVIDER", "Source contract and schema": "SIM-CONTRACT/1", "Raw field or formula": "high minus low", "Units": "price", "Input interval": "H1", "Output interval": "H1", "Lookback": "1", "Candle close UTC": "2026-01-01T11:00:00Z", "Value created UTC": "2026-01-01T11:00:05Z", "Available UTC": "2026-01-01T11:00:30Z", "Raw parent IDs": "RAW-1,RAW-2", "Input values": "2565.24 minus 2553.99 = 11.25", "Sample value": "11.25", "Value ID and revision": "VAL-1/1", "Calculation run": "SIM-BUILD-202601011100", "Tracker order ID": "ORD-1", "Return ID": "RET-1", "Returned UTC": "2026-01-01T11:00:10Z"}
EVID = {"order_id": "ORD-1", "return_id": "RET-1", "returned_utc": "2026-01-01T11:00:10Z"}
SRC = {"RAW-1": "2565.24", "RAW-2": "2553.99"}      # R121: the independent source values of the two raw parents
IDENT = {"series": ("FW", "XAUUSD.test", "RANGE", "H1"), "stream": "A", "receipt": "RC-F", "sample": "11.25", "check": 1000, "revision": "r1", "cutoff": 0, "route": "A", "cadence": "15"}      # R122 (L11): the independent delivery identity the legacy fixtures use; the legacy helper VU passes it
PROOF = {"status": "proven-use", "current": "CURRENT_PROOF", **IDENT}
def VU(*a, **k): return R.verified_use(*a, **dict(dict(identity=IDENT), **k))
AUTH = {"order_id": "ORD-1", "parents": ["RAW-1", "RAW-2"], "formula": "high minus low", "symbol": "XAUUSD.test", "timeframe": "H1", "candle_close": GOOD["Candle close UTC"], "instrument": GOOD["Instrument"], "variable_id": GOOD["Variable ID"], "version": GOOD["Version"], "units": GOOD["Units"], "input_interval": GOOD["Input interval"], "output_interval": GOOD["Output interval"], "value_revision": GOOD["Value ID and revision"], "calculation_run": GOOD["Calculation run"]}      # R122 (L11): the authorised request of this fixture; the legacy helper `V` is scoped to pass it so the R119/R121 assertions keep their meaning
def V(row, **k): return R.validate_composer_row(row, **dict(dict(source_values=SRC, request=AUTH), **k))

class Headers(unittest.TestCase):
    def test_1_the_67_and_24_strings_equal_the_brief_in_order_with_21_common_and_a_55_column_history(self):
        self.assertEqual(len(R.DESTINATION_COLUMNS), 67); self.assertEqual(R.DESTINATION_COLUMNS, tuple(BRIEF67.split("|"))); self.assertEqual(len(set(R.DESTINATION_COLUMNS)), 67)
        self.assertEqual((len(R.COMPOSER_COLUMNS), len(set(R.COMPOSER_COLUMNS))), (24, 24)); self.assertEqual(len(R.COMMON_COLUMNS), 21); self.assertEqual(len(R.VARIABLE_HISTORY_COLUMNS), 55)
        self.assertEqual(R.COMPOSER_COLUMNS[-3:], ("Tracker order ID", "Return ID", "Returned UTC"), "the three Composer-only fields close the list")
    def test_2_a_header_that_is_renamed_reordered_short_or_duplicated_is_not_the_contract(self):
        h = list(R.DESTINATION_COLUMNS); self.assertTrue(R.check_columns(h, R.DESTINATION_COLUMNS))
        for bad in (h[:-1], h + ["x"], [h[1], h[0]] + h[2:], h[:5] + ["Variable  name"] + h[6:], h[:-1] + [h[0]]): self.assertFalse(R.check_columns(bad, R.DESTINATION_COLUMNS))
class Composer(unittest.TestCase):
    def test_3_the_line_17_example_verifies_and_every_single_defect_withholds_it_with_a_restored_positive(self):
        ok = V(dict(GOOD), evidence=dict(EVID)); self.assertEqual((ok["problems"], ok["verified_use"]), ([], True))
        muts = {"untrimmed": dict(GOOD, Units=" price"), "blank": dict(GOOD, Units=""), "non_str": dict(GOOD, Version=1), "calc_eq_order": dict(GOOD, **{"Calculation run": "ORD-1"}), "order_eq_return": dict(GOOD, **{"Return ID": "ORD-1"}), "returned_before_created": dict(GOOD, **{"Returned UTC": "2026-01-01T11:00:04Z"}), "returned_after_available": dict(GOOD, **{"Returned UTC": "2026-01-01T11:00:31Z"}), "fractional": dict(GOOD, **{"Returned UTC": "2026-01-01T11:00:10.5Z"}), "wrong_arithmetic": dict(GOOD, **{"Sample value": "11.26"}), "wrong_unit_calc": dict(GOOD, **{"Input values": "2565.24 plus 2553.99 = 11.25"})}
        for n, row in muts.items():
            got = V(row, evidence=dict(EVID, returned_utc=row["Returned UTC"])); self.assertFalse(got["verified_use"], n); self.assertTrue(got["problems"], n)      # the independent evidence AGREES with the mutated row, so only the row's own rule can refuse it
            if n.startswith("returned_") or n == "fractional": self.assertTrue(any(x.startswith(("RETURNED_UTC_OUTSIDE", "TIMESTAMP_NOT_SECOND")) for x in got["problems"]), (n, got))
        self.assertTrue(V(dict(GOOD), evidence=dict(EVID))["verified_use"], "restored")
        for k in ("order_id", "return_id", "returned_utc"):
            self.assertFalse(V(dict(GOOD), evidence=dict(EVID, **{k: "OTHER-1" if k != "returned_utc" else "2026-01-01T11:00:11Z"}))["verified_use"], k)
        self.assertFalse(V(dict(GOOD))["verified_use"], "no independent order/return evidence: withheld"); self.assertEqual(V(dict(GOOD))["withheld"], ["ORDER_RETURN_EVIDENCE_NOT_SUPPLIED"])
        self.assertFalse(V({k: GOOD[k] for k in reversed(list(GOOD))}, evidence=dict(EVID))["verified_use"], "columns out of order")
    def test_4_the_21_common_fields_are_compared_with_the_destination_row_one_at_a_time(self):
        dest = {k: GOOD[k] for k in R.COMMON_COLUMNS}
        self.assertTrue(V(dict(GOOD), evidence=dict(EVID), destination=dict(dest))["verified_use"])
        for k in R.COMMON_COLUMNS:
            got = V(dict(GOOD), evidence=dict(EVID), destination=dict(dest, **{k: dest[k] + "x"})); self.assertIn("COMMON_FIELD_DIFFERS:" + k, got["problems"]); self.assertFalse(got["verified_use"], k)
    def test_5_missing_cadence_or_unknown_calendar_or_adapter_withholds_verified_use_and_swapped_unique_keys_are_found(self):
        base = V(dict(GOOD), evidence=dict(EVID))
        DEST = complete({"Receipt ID": "RC-F", "Package ID": "PK-F", "Use reference": "U-F", "Requested by": "FW", "Request version": "v1", "Destination": "FW", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
        self.assertTrue(VU(DEST, expected=DEST, proof=PROOF, cadence_known=True, calendar_known=True, adapter_known=True, base=base)["verified_use"])
        for kw in (dict(cadence_known=False), dict(calendar_known=False), dict(adapter_known=False), dict(cadence_known=None)):
            got = VU(DEST, expected=DEST, proof=PROOF, base=base, **dict(dict(cadence_known=True, calendar_known=True, adapter_known=True), **kw)); self.assertFalse(got["verified_use"], kw); self.assertTrue(got["why"], kw)
        fw = complete({"Receipt ID": "RC-F", "Package ID": "PK-F", "Use reference": "U-F", "Requested by": "FW", "Request version": "v1", "Destination": "FW", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"}); ml = complete({"Receipt ID": "RC-M", "Package ID": "PK-M", "Use reference": "U-M", "Requested by": "ML", "Request version": "v1", "Destination": "ML", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
        self.assertEqual(R.swap_findings(fw, ml), [])
        for k in ("Receipt ID", "Package ID", "Use reference"): self.assertEqual(R.swap_findings(dict(fw, **{k: ml[k]}), ml), ["DUPLICATE_ACROSS_SIDES:" + k])
class Enumeration(unittest.TestCase):
    S, E = U(2026, 1, 1), U(2026, 7, 1)      # six months: 181 days
    def setting(self, im, **k): return dict(dict(anchor=self.S, calendar="UTC-24x7", recipient="FW", symbol="XAUUSD.test", variable="RANGE", interval="H1", revision="r1", cutoff=0, effective_from=self.S, interval_minutes=im, included=True, stream="A"), **k)
    def test_6_six_months_at_15_60_and_120_minutes_are_counted_independently(self):
        for im, per_day in ((15, 96), (60, 24), (120, 12)):
            checks, firsts = R.due_checks([self.setting(im)], self.S, self.E); self.assertEqual(len(checks), 181 * per_day, im); self.assertEqual(firsts, {}); self.assertTrue(all(c["check"] % (im * 60) == 0 for c in checks))
    def test_7_a_change_overlap_cancellation_and_a_hidden_chart_are_counted_as_the_settings_say(self):
        ch = U(2026, 4, 1)
        checks, f = R.due_checks([self.setting(15), self.setting(60, effective_from=ch, revision="r2")], self.S, self.E); a = [c for c in checks if c["check"] < ch]; b = [c for c in checks if c["check"] >= ch]
        self.assertEqual((len(a), len(b)), (90 * 96, 91 * 24)); self.assertEqual({c["revision"] for c in a}, {"r1"}); self.assertEqual({c["revision"] for c in b}, {"r2"})
        cx = U(2026, 3, 1); checks, f = R.due_checks([self.setting(15, cancelled_from=cx)], self.S, self.E); self.assertEqual(len(checks), 59 * 96); self.assertEqual(f[("A", ("FW", "XAUUSD.test", "RANGE", "H1"))], cx, "the first excluded check")
        checks, f = R.due_checks([self.setting(15, chart_hidden=True)], self.S, self.E); self.assertEqual(len(checks), 181 * 96, "hiding a chart does not cancel demand")
        two, f = R.due_checks([self.setting(15), self.setting(60, recipient="ML")], self.S, self.E); self.assertEqual(len(two), 181 * 96 + 181 * 24, "two recipients overlap without merging")
    def test_8_stream_b_is_on_demand_only_per_recipient_and_a_cancelled_demand_is_not_due(self):
        t1, t2, t3 = U(2026, 2, 3, 10, 15), U(2026, 2, 3, 11, 0), U(2026, 5, 1)
        s = self.setting(15, stream="B", demands=[t1, t2, t3], cancelled_from=U(2026, 4, 1)); checks, _ = R.due_checks([s], self.S, self.E); self.assertEqual([c["check"] for c in checks], [t1, t2]); self.assertEqual({c["stream"] for c in checks}, {"B"})
        self.assertEqual(R.due_checks([self.setting(15, stream="B", demands=[])], self.S, self.E)[0], [])
    def test_9_status_precedence_duplicates_late_and_a_future_check_is_never_missing_and_drill_down_keeps_the_history(self):
        c = {"series": ("FW", "XAUUSD.test", "RANGE", "H1"), "check": U(2026, 2, 1), "stream": "A", "revision": "r1", "cutoff": 0, "interval_minutes": 15}
        E = {"proven-use": dict(use_confirmed=True, receipt="R"), "displayed": dict(display_confirmed=True, receipt="R"), "receipt-only": dict(receipt="R"), "quarantined": dict(quarantined=True), "held": dict(held=True), "excluded": dict(excluded=True), "unavailable": dict(unavailable=True), "missing": dict(produced=False), "due": {}}
        self.assertEqual(sorted(R.STATUSES), sorted(E))
        for want, ev in E.items(): self.assertEqual(R.classify(c, ev), want)
        self.assertEqual(R.classify(c, dict(use_confirmed=True)), "due", "a use claim without a receipt proves nothing")
        k = R.ckey(c); rep = R.report([c, dict(c)], {k: dict(receipt="R", late=True)}, now=c["check"] + 10); self.assertEqual((len(rep["rows"]), rep["duplicates"], rep["rows"][0]["late"], rep["rows"][0]["status"]), (1, [k], True, "receipt-only"))
        self.assertEqual(R.report([c], {k: dict(produced=False)}, now=c["check"] - 1)["rows"][0]["status"], "due"); self.assertEqual(R.report([c], {k: dict(produced=False)}, now=c["check"] + 1)["rows"][0]["status"], "missing")
        row = R.report([c], {k: dict(produced=False)}, now=c["check"] + 1)["rows"][0]; d = R.drill_down(row, {("A", c["series"]): 5}, [dict(series=c["series"], stream="A", revision="r1", cutoff=0, check=c["check"] - 900, status="held")], {R.ckey(c): dict(reason="NO_FEED", case="CASE-1", role="OPS")})
        self.assertEqual((d["instrument"], d["timeframe"], d["reason"], d["case"], d["role"], d["first_excluded_check_utc"], len(d["prior"])), ("XAUUSD.test", "H1", "NO_FEED", "CASE-1", "OPS", 5, 1)); self.assertIsNone(R.drill_down(row, {}, [], {})["case"], "unsupported values are withheld, never invented")
    def test_10_a_window_off_the_15_minute_grid_is_held(self):
        self.assertEqual(code(lambda: R.due_checks([self.setting(15)], self.S + 1, self.E)), "SIM_LOCAL_REPORT_WINDOW_NOT_ON_THE_15_MINUTE_GRID"); self.assertEqual(code(lambda: R.due_checks([self.setting(30)], self.S, self.E)), "SIM_LOCAL_REPORT_SETTING_MALFORMED")
RECORDS = {}
def J(chain, records=None):
    return R.join_mr10(chain, records=RECORDS if records is None else records)
class Mr10Mr13(unittest.TestCase):
    CH = dict(purpose="P", requester="agent-1", idea="IDEA-1", tracker_order="ORD-1", authority="AUTH-1", ordered_inputs=["RAW-1", "RAW-2"], formula_version="RANGE/v1", validation=True, return_id="RET-1", returned_utc="2026-01-01T11:00:10Z", tracker_acceptance=True, final_use="USE-1", evidence={n: "EV-" + n for n in ("purpose", "requester", "idea", "tracker_order", "authority", "ordered_inputs", "formula_version", "validation", "return_id", "returned_utc", "tracker_acceptance", "final_use")})
    def test_11_the_mr10_join_is_complete_only_with_every_link_and_withholds_missing_conflicting_and_failed_chains(self):
        self.assertTrue(J(dict(self.CH))["complete"])
        for n in R.MR10_LINKS:
            got = J({k: v for k, v in self.CH.items() if k != n}); self.assertEqual((got["complete"], got["withheld"]), (False, [n]), n); self.assertIsNone(got["links"][n])
        got = J(dict(self.CH, authority={"AUTH-1", "AUTH-2"})); self.assertEqual((got["complete"], got["conflicts"], got["links"]["authority"]), (False, ["authority"], None), "a conflict is preserved, the value withheld")
        got = J(dict(self.CH, failure_or_supersession="SUPERSEDED-BY-2")); self.assertEqual((got["complete"], got["failure_or_supersession"]), (False, "SUPERSEDED-BY-2"))
        self.assertFalse(J(dict(self.CH, return_id="ORD-1"))["complete"], "order and return distinct")
    def test_12_the_mr13_lookups_are_read_only_withhold_unsupported_values_and_keep_separate_health_references(self):
        e = [dict(symbol="XAUUSD.test", timeframe="H1", version="v1", variable_id="RANGE", effective_from=10, effective_through=20, value="11.25", supported=True, health_ref="H-1"), dict(symbol="XAUUSD.test", timeframe="H1", version="v1", variable_id="SMA", effective_from=10, effective_through=None, value="9", supported=False, health_ref="H-2")]
        before = copy.deepcopy(e); got = R.forward_lookup(e, "XAUUSD.test", "H1", "v1", 15)
        self.assertEqual([(g["variable_id"], g["value"], g["withheld"], g["health_ref"]) for g in got], [("RANGE", "11.25", False, "H-1"), ("SMA", None, True, "H-2")]); self.assertEqual(R.forward_lookup(e, "XAUUSD.test", "H1", "v1", 20)[0]["variable_id"], "SMA"); self.assertEqual(e, before, "read only")
        rv = R.reverse_lookup(e + [dict(e[0], value="12.0", effective_from=15, effective_through=30)], "RANGE"); self.assertEqual(len(rv["where"]), 2); self.assertEqual(rv["conflicts"], [(10, 15)])
RECORDS.update({"EV-" + n: {"link": n, "value": v} for n, v in Mr10Mr13.CH.items() if n not in ("evidence", "failure_or_supersession")})
if __name__ == "__main__": unittest.main()