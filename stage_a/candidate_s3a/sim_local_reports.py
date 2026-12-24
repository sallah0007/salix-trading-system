"""R119 item 8 (MR09 / MR10 / MR13 local SIM reporting path; SIM synthetic; CODER_AUTHORED; `qualified` False). A bounded, READ-ONLY interface built from the Manager-supplied SIM requirements restated in R119 lines 12-17. It NEVER writes rights, regenerates a value, changes a state, appoints a verifier or edits a master document; a display never cancels demand. Anything the supplied evidence does not support is WITHHELD (typed `None` + a reason), never inferred. MR11/MR12 recipient reports are deferred (not built).
ASSUMPTIONS (each is a separate open decision, not a source reading): (1) the 55-column variable history is the 67-column destination header from `Responsible role` onward (67 - 12 leading status columns = 55); (2) Stream A is due on the UTC 15-minute grid for the effective interval (15, 60 or 120 minutes aligned from 00:00 UTC), Stream B only on a recorded on-demand demand; (3) a timestamp is `YYYY-MM-DDTHH:MM:SSZ`; (4) the status vocabulary is the nine labels in STATUSES with the precedence in `classify`."""
import datetime, decimal
from ..errors import Refusal

DESTINATION_COLUMNS = tuple("""Check date UTC|Destination|Instrument|Exact broker symbol|Variable name|Timeframe|Status|Due|Scope|Quality|Reason code|Comment|Responsible role|Case or decision ID|Scope authority|Last scheduled inclusion UTC|First excluded check UTC|Previous outcome|Disposition|Recorded UTC|Effective date UTC|Route|Selection revision|Planned refresh|Snapshot reference|Display confirmed UTC|Variable ID|Origin|Original provider|Instrument and basis|Created by|Definition state|Sample value|Input values|Lookback|Feed and adapter|Calendar|Definition first created UTC|Version|Version created UTC|Version effective from|Version effective through|Version reason|Raw field or formula|Source contract and schema|Units|Input interval|Output interval|Dispatch cadence|Request version|Requested by|Request start|First excluded date|Decision cutoff UTC|Candle close UTC|Tracker intake UTC|Value created UTC|Available UTC|Raw parent IDs|Calculation run|Value ID and revision|Package ID|Receipt ID|Dispatched UTC|Acknowledged UTC|Use confirmed UTC|Use reference""".split("|"))
COMPOSER_COLUMNS = tuple("""Instrument|Exact broker symbol|Timeframe|Variable ID|Version|Created by|Original provider|Source contract and schema|Raw field or formula|Units|Input interval|Output interval|Lookback|Candle close UTC|Value created UTC|Available UTC|Raw parent IDs|Input values|Sample value|Value ID and revision|Calculation run|Tracker order ID|Return ID|Returned UTC""".split("|"))
HISTORY_LEAD_COLUMNS = ("Dataset", "Recipient", "Date", "Sample time", "Variable", "Route", "Request reference", "Expected", "Issue recorded", "Receipt confirmed", "Use confirmed", "Status", "Reason", "Evidence reference")      # R120 (S3): the first 14 columns of the verified actual Tracker_Variable_History_Sample.csv, written out literally (independent of DESTINATION_COLUMNS)
VARIABLE_HISTORY_COLUMNS = HISTORY_LEAD_COLUMNS + DESTINATION_COLUMNS[26:]      # R120: 14 + 41 (Variable ID .. Use reference) = 55; the R119 split (DESTINATION_COLUMNS[12:]) was WRONG (Manager decision)
COMMON_COLUMNS = tuple(c for c in COMPOSER_COLUMNS if c in DESTINATION_COLUMNS)
STATUSES = ("due", "unavailable", "excluded", "held", "quarantined", "receipt-only", "missing", "displayed", "proven-use")
INTERVALS = (15, 60, 120)
def _hold(code, why=""): raise Refusal(str(why), code="SIM_LOCAL_REPORT_" + code)
def _s(v): return type(v) is str and bool(v) and v == v.strip()
def _ts(v):
    """exact SECONDS in UTC from `YYYY-MM-DD HH:MM:SS` or ISO `YYYY-MM-DDTHH:MM:SSZ`; anything else (a date only, minutes only, a fraction, an offset) is None: a missing precision is never guessed"""
    if not _s(v): return None
    if len(v) == 20 and v[10] == "T" and v[-1] == "Z": f = "%Y-%m-%dT%H:%M:%SZ"
    elif len(v) == 19 and v[10] == " ": f = "%Y-%m-%d %H:%M:%S"
    else: return None
    try: return datetime.datetime.strptime(v, f).replace(tzinfo=datetime.timezone.utc)
    except ValueError: return None

# ---- the destination / Composer row contract ---------------------------------------------------------------
def check_columns(header, expected):
    """exact header: the same strings in the same order (no extra, missing, renamed, duplicated or reordered column)"""
    return type(header) in (list, tuple) and tuple(header) == tuple(expected)
def validate_composer_row(row, *, evidence=None, destination=None, source_values=None, request=None):
    """-> {'problems': [...], 'verified_use': bool, 'withheld': [...]}. `row` is a dict keyed by the 24 COMPOSER_COLUMNS; `evidence` the independent order/return evidence {'order_id','return_id','returned_utc'}; `destination` an optional destination row compared on the 21 common fields. Fail-closed: any problem means verified_use False."""
    P = []; W = []
    if type(row) is not dict or tuple(row) != COMPOSER_COLUMNS: return {"problems": ["COLUMNS_NOT_THE_24_COMPOSER_STRINGS_IN_ORDER"], "verified_use": False, "withheld": list(COMPOSER_COLUMNS)}
    for c in COMPOSER_COLUMNS:
        if not _s(row[c]): P.append("NOT_A_TRIMMED_NONBLANK_STRING:" + c)
    if P: return {"problems": P, "verified_use": False, "withheld": []}
    a, b, c3 = row["Calculation run"], row["Tracker order ID"], row["Return ID"]
    if len({a, b, c3}) != 3: P.append("CALCULATION_ORDER_RETURN_NOT_DISTINCT")
    created, avail, ret = _ts(row["Value created UTC"]), _ts(row["Available UTC"]), _ts(row["Returned UTC"])
    for n, t in (("Value created UTC", created), ("Available UTC", avail), ("Returned UTC", ret)):
        if t is None: P.append("TIMESTAMP_NOT_SECOND_PRECISION_UTC:" + n)
    if created and avail and ret and not (created <= ret <= avail): P.append("RETURNED_UTC_OUTSIDE_CREATION_AND_AVAILABILITY")
    if created and avail and created > avail: P.append("CREATED_AFTER_AVAILABLE")
    if evidence is None: W.append("ORDER_RETURN_EVIDENCE_NOT_SUPPLIED")
    elif type(evidence) is not dict or set(evidence) != {"order_id", "return_id", "returned_utc"} or any(not _s(evidence[k]) for k in evidence): P.append("ORDER_RETURN_EVIDENCE_MALFORMED")
    else:
        for k, col in (("order_id", "Tracker order ID"), ("return_id", "Return ID"), ("returned_utc", "Returned UTC")):
            if evidence[k] != row[col]: P.append("ORDER_RETURN_EVIDENCE_DIFFERS:" + col)
    m = _arith(row["Input values"], row["Sample value"])
    if m is False: P.append("SAMPLE_VALUE_NOT_THE_INPUT_ARITHMETIC")
    if m is None: P.append("ARITHMETIC_NOT_RESOLVABLE")      # R121 (item 6): 'not available' or any text that is not the closed form is a problem, never a pass
    q = _request_problems(row, request, created)      # R122 (L11): the AUTHORISED request (ordered parents, exact formula, symbol, timeframe, candle close, order) is compared with the row BEFORE the source arithmetic
    if q is None: W.append("AUTHORISED_REQUEST_NOT_SUPPLIED_NO_REQUEST_COMPARISON")
    else: P.extend(q)
    r = _reprove(row, source_values)
    if r is None: W.append("SOURCE_VALUES_NOT_SUPPLIED_NO_INDEPENDENT_REPROOF")
    elif r: P.extend(r)
    if destination is not None:
        if type(destination) is not dict: P.append("DESTINATION_ROW_MALFORMED")
        else:
            for k in COMMON_COLUMNS:
                if k not in destination or destination[k] != row[k]: P.append("COMMON_FIELD_DIFFERS:" + k)
    return {"problems": P, "verified_use": not P and not W, "withheld": W}
REQUEST_KEYS = {"order_id", "parents", "formula", "symbol", "timeframe", "candle_close", "instrument", "variable_id", "version", "units", "input_interval", "output_interval", "value_revision", "calculation_run"}      # R123: the WHOLE authorised identity of the value, not only its parents and formula
def _request_problems(row, rq, created):
    """R122 (L11): None = no authorised request supplied; else the typed problems. A coherent edit of the second parent, the Input values AND the Sample value, a changed symbol / timeframe / formula, or a candle close later than the value's creation are each a problem."""
    if rq is None: return None
    if type(rq) is not dict or set(rq) != REQUEST_KEYS or any(not _s(rq[k]) for k in REQUEST_KEYS - {"parents"}) or type(rq["parents"]) is not list or not rq["parents"] or any(not _s(x) for x in rq["parents"]): return ["AUTHORISED_REQUEST_MALFORMED"]
    out = []
    if row["Raw parent IDs"].split(",") != rq["parents"]: out.append("RAW_PARENTS_NOT_THE_AUTHORISED_ORDERED_PARENTS")
    if row["Raw field or formula"] != rq["formula"]: out.append("FORMULA_NOT_THE_AUTHORISED_FORMULA")
    if row["Exact broker symbol"] != rq["symbol"]: out.append("SYMBOL_NOT_THE_AUTHORISED_SYMBOL")
    if row["Timeframe"] != rq["timeframe"]: out.append("TIMEFRAME_NOT_THE_AUTHORISED_TIMEFRAME")
    if row["Tracker order ID"] != rq["order_id"]: out.append("ORDER_NOT_THE_AUTHORISED_ORDER")
    for col, k, code in (("Instrument", "instrument", "INSTRUMENT"), ("Variable ID", "variable_id", "VARIABLE_ID"), ("Version", "version", "VERSION"), ("Units", "units", "UNITS"), ("Input interval", "input_interval", "INPUT_INTERVAL"), ("Output interval", "output_interval", "OUTPUT_INTERVAL"), ("Value ID and revision", "value_revision", "VALUE_REVISION"), ("Calculation run", "calculation_run", "CALCULATION_RUN")):
        if row[col] != rq[k]: out.append(code + "_NOT_THE_AUTHORISED_" + code)      # R123: e.g. Instrument EURUSD while the exact broker symbol stays gold is no longer accepted
    if row["Candle close UTC"] != rq["candle_close"]: out.append("CANDLE_CLOSE_NOT_THE_AUTHORISED_CANDLE_CLOSE")
    cc = _ts(row["Candle close UTC"])
    if cc is None: out.append("CANDLE_CLOSE_NOT_SECOND_PRECISION_UTC")
    elif created is not None and cc > created: out.append("CANDLE_CLOSE_AFTER_THE_VALUE_WAS_CREATED")      # a candle that had not closed cannot have produced the value
    return out
def _reprove(row, src):
    """R121: re-derive the value from INDEPENDENT source values keyed by the raw parent IDs ({'RAW-1': '2565.24', ...}); the formula is `A minus B` / `A plus B` over the parents in order. None = not supplied; else a list of problems (a coherent edit of Input values AND Sample value is still caught)"""
    if src is None: return None
    if type(src) is not dict or any(not _s(k) or not _s(v) for k, v in src.items()): return ["SOURCE_VALUES_MALFORMED"]
    parents = row["Raw parent IDs"].split(","); f = row["Raw field or formula"].split()
    if len(parents) != 2 or len(f) != 3 or f[1] not in ("minus", "plus") or any(p not in src for p in parents): return ["SOURCE_VALUES_DO_NOT_COVER_THE_PARENTS_OR_THE_FORMULA"]
    try: x, y = decimal.Decimal(src[parents[0]]), decimal.Decimal(src[parents[1]])
    except decimal.InvalidOperation: return ["SOURCE_VALUES_NOT_NUMERIC"]
    want = x - y if f[1] == "minus" else x + y; out = []
    if decimal.Decimal(row["Sample value"]) != want if _isdec(row["Sample value"]) else True: out.append("SAMPLE_VALUE_NOT_THE_INDEPENDENT_SOURCE_ARITHMETIC")
    want_inputs = "%s %s %s = %s" % (src[parents[0]], f[1], src[parents[1]], want)
    if row["Input values"] != want_inputs: out.append("INPUT_VALUES_NOT_THE_INDEPENDENT_SOURCE_VALUES")
    return out
def _isdec(v):
    try: decimal.Decimal(v); return True
    except decimal.InvalidOperation: return False
def _arith(inputs, sample):
    """`A minus B` / `A plus B` with `sample` the exact decimal result: True / False, or None when the text is not that closed form (then not decided)"""
    parts = inputs.replace(" = ", " ").split()
    try:
        if len(parts) >= 3 and parts[1] in ("minus", "plus"):
            x, y = decimal.Decimal(parts[0]), decimal.Decimal(parts[2]); r = x - y if parts[1] == "minus" else x + y
            return r == decimal.Decimal(sample)
    except decimal.InvalidOperation: return False
    return None
DEST_KEYS = ("Receipt ID", "Package ID", "Use reference", "Requested by", "Request version", "Destination")
PLACEHOLDERS = {"n/a", "na", "not available", "missing", "none", "null", "tbd", "x", "-", "unknown", "held", "quarantined", "receipt only", "false", "0"}
IDENTITY_COLUMNS = ("Instrument", "Exact broker symbol", "Timeframe", "Variable ID", "Check date UTC", "Decision cutoff UTC", "Units", "Value ID and revision", "Calculation run")
CLOCK_COLUMNS = {"Check date UTC": "check", "Decision cutoff UTC": "cutoff"}      # identity["check"] / ["cutoff"] are epoch seconds UTC
def _utc_text(n):
    import datetime
    try: return datetime.datetime.fromtimestamp(n, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OverflowError, OSError, ValueError): return None      # R127: an unrepresentable instant is a typed hold, never an exception out of the verifier
SERIES_COLUMNS = {"Exact broker symbol": 1, "Variable ID": 2, "Timeframe": 3}      # identity["series"] = (recipient, symbol, variable, interval)
def verified_use(destination_row, *, cadence_known, calendar_known, adapter_known, base, expected=None, proof=None, identity=None, producer=None, producer_required=False):
    """R121 (item 6): a destination use is VERIFIED only when (1) the row is the EXPECTED delivery and destination: every DEST_KEYS value equals the independent `expected` record for that side and none is a placeholder; (2) the Composer base row verified (typed True); (3) cadence, calendar and adapter typed True; (4) `proof` is the report row for THIS delivery with status proven-use and current CURRENT_PROOF (Missing, Held, Quarantined, Receipt only and absent proof all withhold). Nothing is defaulted."""
    why = []
    if type(destination_row) is not dict or any(not _s(destination_row.get(k)) or destination_row[k].strip().lower() in PLACEHOLDERS for k in DEST_KEYS): why.append("DESTINATION_ROW_MISSING_INCOMPLETE_OR_PLACEHOLDER")
    if expected is None: why.append("EXPECTED_DELIVERY_NOT_SUPPLIED")
    elif type(expected) is not dict or any(type(destination_row) is not dict or destination_row.get(k) != expected.get(k) or not _s(expected.get(k)) for k in DEST_KEYS): why.append("DESTINATION_NOT_THE_EXPECTED_DELIVERY")
    if type(base) is not dict or base.get("verified_use") is not True: why.append("COMPOSER_ROW_NOT_VERIFIED")
    if type(proof) is not dict: why.append("PROOF_NOT_SUPPLIED")
    elif proof.get("status") != "proven-use" or proof.get("current") != "CURRENT_PROOF": why.append("PROOF_NOT_CURRENT_PROVEN_USE:" + str(proof.get("status")) + "/" + str(proof.get("current")))
    if type(proof) is dict:      # R122 (L11): the proof row must be for THIS delivery: series (recipient, symbol, variable, interval), stream, receipt and sample are compared with the independent identity; a proven-use row of another delivery proves nothing here
        if type(identity) is not dict or set(identity) != {"series", "stream", "receipt", "sample", "check", "revision", "cutoff", "route", "cadence"}: why.append("PROOF_IDENTITY_NOT_SUPPLIED")
        else:
            for k in ("series", "stream", "receipt", "sample", "check", "revision", "cutoff", "route", "cadence"):      # R124: the route and the dispatch cadence are part of the delivery identity too; R123: the check, the effective row revision and the cutoff are part of the delivery identity (the same receipt at check 1000 and 2000, or at an OLD revision, is not this delivery)
                if type(proof.get(k)) is not type(identity[k]) or proof.get(k) != identity[k] or (k in ("stream", "receipt", "sample", "revision") and not _s(identity[k])) or (k in ("check", "cutoff") and (type(identity[k]) is not int or isinstance(identity[k], bool))) or (k == "series" and (type(identity[k]) is not tuple or len(identity[k]) != 4)): why.append("PROOF_NOT_FOR_THIS_DELIVERY:" + k)
            if type(destination_row) is dict:      # R124: the typed FULL destination. Status, Sample value, Route, Dispatch cadence and Selection revision are REQUIRED on the delivered row (an absent column is a hold, never a pass) and each must equal the independent identity: the same receipt and sample on another route, cadence or selection revision is not this delivery
                for col, want in (("Status", "proven-use"), ("Sample value", identity["sample"]), ("Route", identity["route"]), ("Dispatch cadence", identity["cadence"]), ("Selection revision", identity["revision"])):
                    if col not in destination_row or not _s(destination_row.get(col)): why.append("DESTINATION_" + col.upper().replace(" ", "_") + "_MISSING")
                    else:
                        if type(expected) is dict and expected.get(col) != want: why.append("DESTINATION_" + col.upper().replace(" ", "_") + "_EXPECTED_NOT_THE_PROVEN_ONE")      # R127: the independent expected record must equal the proven identity value too, not only the row
                        if destination_row[col] != want: why.append({"Sample value": "DESTINATION_SAMPLE_VALUE_NOT_THE_PROVEN_SAMPLE", "Status": "DESTINATION_STATUS_NOT_PROVEN_USE"}.get(col, "DESTINATION_" + col.upper().replace(" ", "_") + "_NOT_THE_PROVEN_ONE"))
            if type(expected) is dict and identity.get("receipt") != expected.get("Receipt ID"): why.append("PROOF_NOT_FOR_THIS_DELIVERY:expected_receipt")
    if type(destination_row) is dict:      # R126 (S3): a COMPLETE typed delivery. Every identity column must be PRESENT (an omitted column is a hold, never a skipped comparison: a partial legacy display cannot prove use), equal the independent `expected` record and, where the proof identity names it, the proven series, the check / cutoff clocks, the recipient and the route/stream pair. R125: Instrument, Exact broker symbol, Timeframe, Variable ID, Check date UTC, Decision cutoff UTC, Units, Value ID and revision, Calculation run
        ser = identity.get("series") if type(identity) is dict else None; idn = identity if type(identity) is dict else {}
        for col in IDENTITY_COLUMNS:
            tag = "DESTINATION_" + col.upper().replace(" ", "_")
            v = destination_row.get(col)
            if not _s(v) or v.strip().lower() in PLACEHOLDERS: why.append(tag + "_MISSING"); continue
            if type(expected) is not dict or not _s(expected.get(col)) or v != expected[col]: why.append(tag + "_NOT_THE_EXPECTED_ONE")
            elif col in SERIES_COLUMNS and type(ser) is tuple and len(ser) == 4 and v != ser[SERIES_COLUMNS[col]]: why.append(tag + "_NOT_THE_PROVEN_SERIES")
            elif col in CLOCK_COLUMNS and type(idn.get(CLOCK_COLUMNS[col])) is int and not isinstance(idn.get(CLOCK_COLUMNS[col]), bool) and (_utc_text(idn[CLOCK_COLUMNS[col]]) is None or v != _utc_text(idn[CLOCK_COLUMNS[col]])): why.append(tag + "_NOT_THE_PROVEN_CLOCK")
        if type(ser) is tuple and len(ser) == 4 and destination_row.get("Destination") != ser[0]: why.append("DESTINATION_NOT_THE_PROVEN_RECIPIENT")
        if idn.get("route") is not None and idn.get("route") != idn.get("stream"): why.append("DESTINATION_ROUTE_NOT_THE_PROVEN_STREAM")
    prod = "NOT_SUPPLIED"
    if producer is not None or producer_required:      # R128: a row, its expected record, the identity and the proof can be rewritten TOGETHER (11.25 -> 109). The INDEPENDENTLY STORED producer record of the receipt (one per Receipt ID, written by the producer before delivery and never by the verifier's caller) is the only thing that does not move with them: the delivered row, the expected record, the identity and the proof must ALL equal it
        if type(producer) is not dict or type(identity) is not dict or type(destination_row) is not dict or not _s(destination_row.get("Receipt ID")): why.append("PRODUCER_RECORD_NOT_SUPPLIED_OR_MALFORMED"); prod = "HELD"
        else:
            rec = producer.get(destination_row["Receipt ID"])
            if type(rec) is not dict or set(rec) != {"row", "identity"}: why.append("PRODUCER_RECORD_NOT_FOUND_FOR_RECEIPT"); prod = "HELD"
            else:
                bad = [k for k in sorted(set(rec["identity"]) | set(identity)) if rec["identity"].get(k) != identity.get(k) or type(rec["identity"].get(k)) is not type(identity.get(k))]
                if bad: why.append("IDENTITY_NOT_THE_PRODUCED_ONE:" + ",".join(str(b) for b in bad))
                if type(proof) is dict and any(proof.get(k) != rec["identity"].get(k) for k in rec["identity"]): why.append("PROOF_NOT_THE_PRODUCED_ONE")
                badc = [k for k in sorted(set(rec["row"]) | set(destination_row)) if rec["row"].get(k) != destination_row.get(k)]
                if badc: why.append("DESTINATION_ROW_NOT_THE_PRODUCED_ONE:" + ",".join(badc))
                if type(expected) is dict and any(expected.get(k) != rec["row"].get(k) for k in rec["row"]): why.append("EXPECTED_NOT_THE_PRODUCED_ONE")
                prod = "HELD" if any(w.startswith(("IDENTITY_NOT_THE_PRODUCED", "PROOF_NOT_THE_PRODUCED", "DESTINATION_ROW_NOT_THE_PRODUCED", "EXPECTED_NOT_THE_PRODUCED")) for w in why) else "EQUAL"
    why += [n for n, k in (("DISPATCH_CADENCE_MISSING", cadence_known), ("CALENDAR_UNKNOWN", calendar_known), ("FEED_ADAPTER_UNKNOWN", adapter_known)) if k is not True]
    return {"verified_use": not why, "why": why, "producer_record": prod}
def swap_findings(fw, ml, expected=None):
    """FW vs ML destination rows. Without independent records: a missing field, a duplicate receipt / package / use reference across sides, and a row whose requester or destination names the OTHER side. With `expected` = {"FW": {...six fields}, "ML": {...}} from independent records: EACH of the six fields is compared per side and an exchange of any one field between FW and ML is reported separately as SWAPPED:<field>; a value that matches neither record is WRONG_FOR_SIDE (R120: the R119 version detected none of the six exchanges)."""
    out = []
    for k in DEST_KEYS:
        if k not in fw or k not in ml: out.append("MISSING:" + k)
        elif k in ("Receipt ID", "Package ID", "Use reference") and fw[k] == ml[k]: out.append("DUPLICATE_ACROSS_SIDES:" + k)
    for side, row in (("FW", fw), ("ML", ml)):
        other = "ML" if side == "FW" else "FW"
        for k in ("Requested by", "Destination"):
            if row.get(k) == other and "SWAPPED:" + k not in out: out.append("SWAPPED:" + k)
    if expected is not None:
        if type(expected) is not dict or set(expected) != {"FW", "ML"} or any(type(expected[x]) is not dict or any(not _s(expected[x].get(k)) for k in DEST_KEYS) for x in expected): out.append("EXPECTED_RECORDS_MALFORMED"); return out
        for k in DEST_KEYS:
            if k not in fw or k not in ml: continue
            f_ok, m_ok = fw[k] == expected["FW"][k], ml[k] == expected["ML"][k]
            if f_ok and m_ok: continue
            if fw[k] == expected["ML"][k] and ml[k] == expected["FW"][k] and expected["FW"][k] != expected["ML"][k]: f = "SWAPPED:" + k
            else:
                f = "WRONG_FOR_SIDE:" + k
            if f not in out: out.append(f)
    return out

# ---- MR09: independent enumeration of due checks --------------------------------------------------------------
def _setting_ok(x):
    if type(x) is not dict or x.get("stream") not in ("A", "B") or x.get("interval_minutes") not in INTERVALS: return False
    if type(x.get("included")) is not bool or type(x.get("effective_from")) is not int: return False
    if x["stream"] == "B" and x.get("recipient") != "FW": return False      # R124: Stream B exploration belongs to Forward Walk only; an ML Stream B setting is malformed, never scheduled
    if any(type(t) is not int for t in x.get("demands", ())): return False      # R124: a demand time is an int (True is not 1)
    if x["stream"] == "A" and x["interval_minutes"] != 15 and not (type(x.get("anchor")) is int and x["anchor"] % 900 == 0 and _s(x.get("calendar"))): return False      # a longer cadence needs an explicit effective ANCHOR and CALENDAR, never an assumed midnight
    return True
class _Firsts(dict):
    """R122: {(stream, series): first excluded check} as before, plus `.episodes` {(stream, series): [(first_excluded_check, revision_in_force_then)]}: an exclusion belongs to the revision that carried it"""
    def __init__(self): super().__init__(); self.episodes = {}
def due_checks(settings, start, end):
    """Stream A: every tick of the EFFECTIVE setting for a series: the standard 15-minute UTC quarter-hour base, or, for 60 / 120 minutes, ticks `anchor + n * interval` for the explicit effective anchor (R120: no midnight assumption; a missing anchor or calendar is held). Stream B: only the RECORDED in-scope demands, independent of Stream A and judged against the setting effective AT THE DEMAND (a demand before the setting's effective_from is not due: R119 wrongly counted it). Series are keyed by stream AND series, so A and B on one series never overwrite each other and the result does not depend on input order; two settings with the same effective_from but different content are a held conflict. `settings`: dicts {recipient, symbol, variable, interval, revision, cutoff, effective_from, interval_minutes, included, stream, anchor, calendar, cancelled_from?, demands?}."""
    settings = list(settings)      # R121: a generator is consumed ONCE; the validation pass no longer empties it
    if end <= start or start % 900 or end % 900: _hold("WINDOW_NOT_ON_THE_15_MINUTE_GRID")
    for x in settings:
        if not _setting_ok(x): _hold("SETTING_MALFORMED", str((x or {}).get("variable") if type(x) is dict else x))
    checks = []; firsts = _Firsts(); series = {}
    for x in settings: series.setdefault((x["stream"], (x["recipient"], x["symbol"], x["variable"], x["interval"])), []).append(x)
    for (stream, key), hist in sorted(series.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        uniq = []
        for x in sorted(hist, key=lambda x: (x["effective_from"], str(x["revision"]))):
            if uniq and uniq[-1]["effective_from"] == x["effective_from"]:
                if {k: v for k, v in uniq[-1].items() if k != "demands"} != {k: v for k, v in x.items() if k != "demands"}: _hold("SETTING_CONFLICT", str(key) + "@" + str(x["effective_from"]))
                uniq[-1] = dict(uniq[-1], demands=tuple(sorted(set(uniq[-1].get("demands", ())) | set(x.get("demands", ())))))
            else: uniq.append(x)
        hist = uniq; last_incl = None
        def eff(t):
            cur = [x for x in hist if x["effective_from"] <= t]
            if not cur: return None
            x = cur[-1]
            return dict(x, included=False) if x.get("cancelled_from") is not None and t >= x["cancelled_from"] else x
        if stream == "B":
            ds = sorted({(t, x["revision"], x["cutoff"]) for x in hist for t in x.get("demands", ())}, key=lambda d: (d[0], str(d[1]), str(d[2])))      # a demand belongs to the revision AND cutoff it was RECORDED under (R122); a repeat inside one revision and cutoff is one idempotent request
            for t, rv, co in ds:
                if not (start <= t < end): continue
                x = eff(t)
                if x is None or x["revision"] != rv: continue      # R121: a demand recorded under a superseded revision is never borrowed by the later one
                if not x["included"]:
                    if (stream, key) not in firsts: firsts[(stream, key)] = t
                    firsts.episodes.setdefault((stream, key), []).append((t, x["revision"])); continue
                checks.append({"series": key, "check": t, "stream": "B", "revision": x["revision"], "cutoff": co, "interval_minutes": None})      # R122: the cutoff the demand was recorded under; a later cutoff of the SAME revision is never moved onto it (no new demand)
            continue
        pre = eff(start - 900)      # R122: an exclusion that begins AT the query start still follows an inclusion that began before it
        if pre is not None and pre["included"]: last_incl = start - 900
        was_excl = False
        for t in range(start, end, 900):
            x = eff(t)
            if x is None: continue
            if not x["included"]:
                if last_incl is not None and not was_excl:
                    if (stream, key) not in firsts: firsts[(stream, key)] = t
                    firsts.episodes.setdefault((stream, key), []).append((t, x["revision"]))
                was_excl = True; continue
            was_excl = False
            if x["interval_minutes"] != 15 and (t < x["anchor"] or (t - x["anchor"]) % (x["interval_minutes"] * 60)): continue
            if x["interval_minutes"] == 15 and t % 900: continue
            last_incl = t; checks.append({"series": key, "check": t, "stream": "A", "revision": x["revision"], "cutoff": x["cutoff"], "interval_minutes": x["interval_minutes"]})
    checks.sort(key=lambda c: (c["check"], c["series"], c["stream"])); return checks, firsts
BLOCKERS = ("quarantined", "held", "excluded", "unavailable")
def _real_ref(v): return _s(v) and any(ch.isalnum() for ch in v) and v.strip().lower() not in PLACEHOLDERS      # R122: a punctuation-only string (an em dash, '-', '...') or a placeholder is not a receipt reference
def _rec(e): return e.get("receipt") is True or _real_ref(e.get("receipt"))      # a receipt is a typed True or a real reference string; the string 'False' is not a receipt
def _typed(e):
    """every flag is a real bool (or absent); a string such as 'False' is MALFORMED and fails closed"""
    return [k for k in ("use_confirmed", "display_confirmed", "produced") + BLOCKERS if k in e and e[k] is not None and type(e[k]) is not bool] + (["receipt"] if "receipt" in e and e["receipt"] is not None and type(e["receipt"]) is not bool and not _s(e["receipt"]) else [])
def classify(check, evidence):
    """-> one of STATUSES = the HISTORICAL action. Typed booleans only (R120: the string 'False' no longer returns proven-use; a malformed record is `held`). Precedence: proven-use > displayed > receipt-only > quarantined > held > excluded > unavailable > missing > due. A use or display WITHOUT its receipt proves nothing. A hidden chart (`chart_hidden`) is NOT evidence of anything. Whether the proof is CURRENT is separate: see `current_eligibility`."""
    e = evidence or {}
    if type(e) is not dict or _typed(e): return "held"
    if e.get("produced") is False and (e.get("use_confirmed") is True or e.get("display_confirmed") is True or _rec(e)): return "held"      # R122: 'not produced' contradicts a receipt, a display and a use: never a proof, shown as held
    if e.get("use_confirmed") is True and _rec(e): return "proven-use"
    if e.get("display_confirmed") is True and _rec(e): return "displayed"
    if _rec(e): return "receipt-only"
    if e.get("quarantined") is True: return "quarantined"
    if e.get("held") is True: return "held"
    if e.get("excluded") is True: return "excluded"
    if e.get("unavailable") is True: return "unavailable"
    if e.get("produced") is False: return "missing"
    return "due"
def current_eligibility(status, evidence):
    """the CURRENT proof, kept apart from the historical action: green (`CURRENT_PROOF`) only for proven-use / displayed with NO active quarantine, hold, exclusion or unavailability and no contradiction; otherwise `NOT_CURRENT:<reasons>`"""
    e = evidence or {}
    if type(e) is not dict or _typed(e): return "NOT_CURRENT:MALFORMED_EVIDENCE"
    bl = [k.upper() for k in BLOCKERS if e.get(k) is True]
    if e.get("produced") is False and (e.get("use_confirmed") is True or e.get("display_confirmed") is True or _rec(e)): return "NOT_CURRENT:CONTRADICTORY_NOT_PRODUCED_WITH_RECEIPT_USE_OR_DISPLAY"
    if (e.get("use_confirmed") is True or e.get("display_confirmed") is True) and not _rec(e): return "NOT_CURRENT:CONTRADICTORY_USE_OR_DISPLAY_WITHOUT_RECEIPT"
    if status not in ("proven-use", "displayed"): return "NOT_CURRENT:" + (status.upper() if status else "NONE")
    return "NOT_CURRENT:" + ",".join(bl) if bl else "CURRENT_PROOF"
def ckey(c): return (c["series"], c["check"], c["stream"], c["revision"], c["cutoff"])
def report(checks, evidence_by_check, now):
    """one row per check IDENTITY = (series, tick, stream, revision, cutoff); evidence is looked up by that full key only (R121: evidence for r1 / cutoff 0 is never borrowed by r2 / cutoff 50, nor across streams). The same identity twice is an idempotent repeat listed under `duplicates`; the same series/tick/stream with another revision or cutoff is a `conflicts` entry and BOTH rows stay. A check after `now` is `due`, never `missing`; late responses are flagged, never merged."""
    try: checks = list(checks)      # R125: a one-shot iterator was consumed by the receipt-reuse pass and the row pass then saw nothing (zero rows, silently)
    except TypeError: _hold("CHECKS_NOT_ITERABLE")
    rows = []; seen = {}; dup = []; conflicts = []; slots = {}
    users = {}      # R124: ONE receipt can prove ONE delivery identity; a receipt reference carried by evidence of several different checks is not current proof for any of them
    for c in checks:
        r_ = (evidence_by_check.get(ckey(c)) or {}).get("receipt")
        if _real_ref(r_): users.setdefault(r_, set()).add(ckey(c))
    for k_, e_ in (evidence_by_check.items() if type(evidence_by_check) is dict else ()):      # R125: the receipt is counted across ALL the evidence supplied, not only the checks listed (filtering the report to one of two checks that share a receipt hid the reuse)
        r_ = e_.get("receipt") if type(e_) is dict else None
        if _real_ref(r_): users.setdefault(r_, set()).add(k_)
    for c in checks:
        k = ckey(c)
        if k in seen: dup.append(k); continue
        seen[k] = 1; slot = k[:3]
        if slot in slots: conflicts.append((slots[slot], k[3:]))
        slots.setdefault(slot, k[3:])
        ev = dict(evidence_by_check.get(k) or {}); st = classify(c, ev); cur = current_eligibility(st, ev)
        if _real_ref(ev.get("receipt")) and len(users.get(ev["receipt"], ())) > 1 and cur == "CURRENT_PROOF": cur = "NOT_CURRENT:RECEIPT_REUSED_ACROSS_CHECKS"
        if st == "missing" and c["check"] > now: st = "due"
        if c["check"] > now and (_rec(ev) or ev.get("use_confirmed") is True or ev.get("display_confirmed") is True): st = "held"; cur = "NOT_CURRENT:EVIDENCE_FOR_A_CHECK_AFTER_NOW"      # R122: a check that has not happened yet cannot have been received, displayed or used
        rows.append({"check": c["check"], "series": c["series"], "stream": c["stream"], "status": st, "current": cur, "receipt": ev.get("receipt") if _real_ref(ev.get("receipt")) else None, "sample": ev.get("sample") if _s(ev.get("sample")) else None, "revision": c["revision"], "cutoff": c["cutoff"], "route": c["stream"], "cadence": (str(c["interval_minutes"]) if type(c.get("interval_minutes")) is int and not isinstance(c.get("interval_minutes"), bool) else None), "late": ev.get("late") is True})      # R125: the row carries the route and the dispatch cadence of its check, so the proof the report itself produces can be verified (it used to omit them and fail its own verifier)
    return {"rows": rows, "duplicates": dup, "conflicts": conflicts}
def _first_for(firsts, row, key):
    """R122: the first excluded check shown for a row is the one of an exclusion EPISODE carried by THIS row's revision; a reactivated later revision never borrows an earlier revision's exclusion. A plain dict (no episodes) keeps the former lookup."""
    ep = getattr(firsts, "episodes", None)
    if ep is None: return firsts.get((row["stream"], key))
    mine = [t for t, rv in ep.get((row["stream"], key), ()) if rv == row["revision"]]
    return min(mine) if mine else None
def drill_down(row, firsts, history, cases):
    """the exact instrument, timeframe, reason, case, role, settings and PRIOR history for one report row, even when it was missed. R121: history, cases and the first-excluded date are matched on series AND stream AND revision AND cutoff (cases keyed (series, tick, stream, revision, cutoff); `firsts` keyed (stream, series)); another revision's or stream's record is never borrowed. A value the evidence does not contain is withheld (None)."""
    key = row["series"]; sym, var, interval = key[1], key[2], key[3]
    prior = [h for h in history if h.get("series") == key and h.get("stream") == row["stream"] and h.get("revision") == row["revision"] and h.get("cutoff") == row["cutoff"] and h.get("check") < row["check"]]
    case = cases.get(ckey(row)) or {}
    return {"instrument": sym, "variable": var, "timeframe": interval, "status": row["status"], "reason": case.get("reason"), "case": case.get("case"), "role": case.get("role"), "recipient": key[0], "stream": row["stream"], "current": row.get("current"), "settings": {"revision": row["revision"], "cutoff": row["cutoff"]}, "first_excluded_check_utc": _first_for(firsts, row, key), "prior": prior}

# ---- MR10: join purpose -> final use --------------------------------------------------------------------------
MR10_LINKS = ("purpose", "requester", "idea", "tracker_order", "authority", "ordered_inputs", "formula_version", "validation", "return_id", "returned_utc", "tracker_acceptance", "final_use")
def _link_ok(n, v):
    """R120: typed links. validation / tracker_acceptance must be the bool True (False, 'True', 1 are not); returned_utc must be exact seconds UTC; ordered_inputs a non-empty list/tuple of trimmed strings (never the string 'missing'); every other link a trimmed non-blank string"""
    if n in ("validation", "tracker_acceptance"): return v is True
    if n == "returned_utc": return _ts(v) is not None
    if n == "ordered_inputs": return type(v) in (list, tuple) and bool(v) and all(_s(x) for x in v)
    return _s(v)
def join_mr10(chain, records=None, strict_scope=False):
    """-> {'links': {...}, 'withheld': [names], 'invalid': [names], 'conflicts': [...], 'complete': bool}. Every link must be supplied, TYPED (see _link_ok) and carry a linked independent evidence reference in chain['evidence'][link]; a missing link is WITHHELD with its name, an ill-typed one is INVALID and withheld, a link without evidence is `EVIDENCE:<link>`; a failure or supersession is shown, never dropped; two values for one link (a SET of >1 alternatives) are preserved as a conflict and the link is withheld. `complete` is True only with every link present, typed, evidenced, no conflict and no failure."""
    links = {}; withheld = []; conflicts = []; invalid = []; order0 = chain.get("tracker_order"); order0 = next(iter(order0)) if isinstance(order0, (set, frozenset)) and len(order0) == 1 else order0; ev = chain.get("evidence") if type(chain.get("evidence")) is dict else {}
    rq0 = chain.get("requester"); rq0 = next(iter(rq0)) if isinstance(rq0, (set, frozenset)) and len(rq0) == 1 else rq0; rid0 = chain.get("request_id")
    for n in MR10_LINKS:
        v = chain.get(n)
        if isinstance(v, (set, frozenset)) and len(v) > 1: conflicts.append(n); withheld.append(n); links[n] = None      # two different values supplied for one link (a set of alternatives)
        elif v in (None, "", [], (), set(), frozenset()) and v is not False: withheld.append(n); links[n] = None
        else:
            v = next(iter(v)) if isinstance(v, (set, frozenset)) else v
            if not _link_ok(n, v): invalid.append(n); withheld.append(n); links[n] = None
            else: links[n] = v
        if links[n] is not None and not _s(ev.get(n)): withheld.append("EVIDENCE:" + n)
        elif links[n] is not None:      # R121 (item 6): the evidence string must RESOLVE to an independent record for THIS link and carry THIS value
            rec = (records or {}).get(ev.get(n)) if type(records) is dict else None
            if type(rec) is not dict or rec.get("link") != n or type(rec.get("value")) is not type(links[n]) or rec.get("value") != links[n]: withheld.append("EVIDENCE_UNRESOLVED_OR_DIFFERENT:" + n)      # R122: typed equality, the integer 1 is not the boolean True
            elif rec.get("order") is not None and rec.get("order") != order0: withheld.append("EVIDENCE_FOR_ANOTHER_ORDER:" + n)      # R122: a record names the order it belongs to; a record of another chain is no evidence here
            elif strict_scope and any(rec.get(k) is None for k in ("order", "requester", "request_id")): withheld.append("EVIDENCE_SCOPE_NOT_BOUND:" + n)
            elif rec.get("requester") is not None and rq0 is not None and rec.get("requester") != rq0: withheld.append("EVIDENCE_FOR_ANOTHER_REQUESTER:" + n)      # R123: the record names the requester and the request it belongs to
            elif rec.get("request_id") is not None and rid0 is not None and rec.get("request_id") != rid0: withheld.append("EVIDENCE_FOR_ANOTHER_REQUEST:" + n)
    fs = chain.get("failure_or_supersession")
    if links["return_id"] is not None and links["tracker_order"] is not None and links["return_id"] == links["tracker_order"]: conflicts.append("return_id_equals_tracker_order")
    return {"links": links, "withheld": withheld, "invalid": invalid, "conflicts": conflicts, "failure_or_supersession": fs, "complete": not withheld and not conflicts and not fs}

# ---- MR13: read-only forward and reverse lookup -----------------------------------------------------------------
def _overlap(a, b): return a["effective_from"] < (b.get("effective_through") or 1 << 62) and b["effective_from"] < (a.get("effective_through") or 1 << 62)
def _same_scope(a, b): return (a["symbol"], a["timeframe"], a["version"]) == (b["symbol"], b["timeframe"], b["version"])
def _conflicting(entries):
    """pairs (i, j) of entries with the SAME scope (symbol, timeframe, version), overlapping windows and a different value (the same variable id or two ids claiming one slot)"""
    out = []
    for i, a in enumerate(entries):
        for j in range(i + 1, len(entries)):
            b = entries[j]
            if _same_scope(a, b) and a["variable_id"] == b["variable_id"] and a.get("value") != b.get("value") and _overlap(a, b): out.append((i, j))
    return out
def forward_lookup(entries, symbol, timeframe, version, asof):
    """symbol/timeframe/version/as-of -> the entries effective then. R120: an entry that conflicts (same scope and variable, overlapping, different value) with another is WITHHELD on BOTH sides with the conflict details retained, exactly as the reverse lookup reports it; the Health reference stays SEPARATE; as-of, version, symbol, timeframe and the evidence reference are bound in every row."""
    bad = {}
    live = lambda e: e["effective_from"] <= asof and (e.get("effective_through") is None or asof < e["effective_through"])      # a conflict withholds at the as-of only where BOTH entries are effective; the reverse lookup reports the whole overlapping window
    for i, j in _conflicting(entries):
        if live(entries[i]) and live(entries[j]): bad.setdefault(i, []).append(j); bad.setdefault(j, []).append(i)
    out = []
    for n, e in enumerate(entries):
        if e["symbol"] == symbol and e["timeframe"] == timeframe and e["version"] == version and e["effective_from"] <= asof and (e.get("effective_through") is None or asof < e["effective_through"]):
            conflict = [{"other_value": entries[o].get("value"), "other_effective_from": entries[o]["effective_from"], "other_health_ref": entries[o].get("health_ref")} for o in bad.get(n, ())]
            ok = e.get("supported") is True and not conflict
            out.append({"variable_id": e["variable_id"], "value": e.get("value") if ok else None, "withheld": not ok, "conflict": conflict, "health_ref": e.get("health_ref"), "symbol": symbol, "timeframe": timeframe, "version": version, "asof": asof, "evidence_ref": e.get("evidence_ref")})
    return out
def reverse_lookup(entries, variable_id):
    """variable -> every (symbol, timeframe, version, window) it appears under with its evidence reference; conflicts (the same variable id with two different values in an overlapping window of one scope) are preserved"""
    idx = [n for n, e in enumerate(entries) if e["variable_id"] == variable_id]; hits = [entries[n] for n in idx]; conflicts = []
    for a_, b_ in _conflicting(entries):
        if a_ in idx and b_ in idx: conflicts.append((entries[a_]["effective_from"], entries[b_]["effective_from"]))
    return {"where": [(e["symbol"], e["timeframe"], e["version"], e["effective_from"], e.get("effective_through"), e.get("health_ref"), e.get("evidence_ref")) for e in hits], "conflicts": conflicts}
LOOKUP_FIELDS = ("variable_id", "symbol", "timeframe", "version", "effective_from", "effective_through", "value", "supported", "health_ref", "evidence_ref")
def export_entries(entries):
    """local CSV text (header + rows, the fields above in order); None is an empty cell, booleans `True`/`False`, integers decimal"""
    import csv, io
    b = io.StringIO(); w = csv.writer(b, lineterminator="\n"); w.writerow(LOOKUP_FIELDS)
    for e in entries: w.writerow(["" if e.get(k) is None else str(e.get(k)) for k in LOOKUP_FIELDS])
    return b.getvalue()
def import_entries(text):
    """the inverse of export_entries; a wrong header, a short row, a non-integer time or a non-bool `supported` is held, never repaired"""
    import csv, io
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or tuple(rows[0]) != LOOKUP_FIELDS: _hold("IMPORT_HEADER_NOT_THE_LOOKUP_FIELDS")
    out = []
    for r in rows[1:]:
        if len(r) != len(LOOKUP_FIELDS): _hold("IMPORT_ROW_SHAPE")
        d = dict(zip(LOOKUP_FIELDS, r))
        try: e = {"variable_id": d["variable_id"], "symbol": d["symbol"], "timeframe": d["timeframe"], "version": d["version"], "effective_from": int(d["effective_from"]), "effective_through": int(d["effective_through"]) if d["effective_through"] != "" else None, "value": d["value"] if d["value"] != "" else None, "supported": {"True": True, "False": False, "": None}[d["supported"]], "health_ref": d["health_ref"] or None, "evidence_ref": d["evidence_ref"] or None}
        except (ValueError, KeyError): _hold("IMPORT_FIELD_MALFORMED")
        out.append(e)
    return out

def export_rows(columns, rows):
    """full-width CSV (55 history / 67 destination / 24 Composer): header = `columns` exactly; every row a dict with EXACTLY those keys and string values; commas, quotes and newlines survive"""
    import csv, io
    b = io.StringIO(); w = csv.writer(b, lineterminator="\n"); w.writerow(columns)
    for r in rows:
        if type(r) is not dict or tuple(r) != tuple(columns) or any(type(v) is not str for v in r.values()): _hold("EXPORT_ROW_NOT_THE_EXACT_COLUMNS")
        w.writerow([r[c] for c in columns])
    return b.getvalue()
def import_rows(columns, text):
    """inverse of export_rows: a wrong, reordered, renamed, duplicated, missing or extra header column, or a short or long row, is held; unknown keys are rejected, never ignored"""
    import csv, io
    if type(text) is str and text.startswith("\ufeff"): text = text[1:]      # R122: ONE leading byte-order mark (a utf-8-sig file read as text) is removed; a mark anywhere else, or a second one, still fails the exact-header check
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or tuple(rows[0]) != tuple(columns): _hold("IMPORT_HEADER_NOT_THE_EXACT_COLUMNS")
    out = []
    for r in rows[1:]:
        if len(r) != len(columns): _hold("IMPORT_ROW_SHAPE")
        out.append(dict(zip(columns, r)))
    return out
