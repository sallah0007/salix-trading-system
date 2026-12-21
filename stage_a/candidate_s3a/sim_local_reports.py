"""R119 item 8 (MR09 / MR10 / MR13 local SIM reporting path; SIM synthetic; CODER_AUTHORED; `qualified` False). A bounded, READ-ONLY interface built from the Manager-supplied SIM requirements restated in R119 lines 12-17. It NEVER writes rights, regenerates a value, changes a state, appoints a verifier or edits a master document; a display never cancels demand. Anything the supplied evidence does not support is WITHHELD (typed `None` + a reason), never inferred. MR11/MR12 recipient reports are deferred (not built).
ASSUMPTIONS (each is a separate open decision, not a source reading): (1) the 55-column variable history is the 67-column destination header from `Responsible role` onward (67 - 12 leading status columns = 55); (2) Stream A is due on the UTC 15-minute grid for the effective interval (15, 60 or 120 minutes aligned from 00:00 UTC), Stream B only on a recorded on-demand demand; (3) a timestamp is `YYYY-MM-DDTHH:MM:SSZ`; (4) the status vocabulary is the nine labels in STATUSES with the precedence in `classify`."""
import datetime, decimal
from ..errors import Refusal

DESTINATION_COLUMNS = tuple("""Check date UTC|Destination|Instrument|Exact broker symbol|Variable name|Timeframe|Status|Due|Scope|Quality|Reason code|Comment|Responsible role|Case or decision ID|Scope authority|Last scheduled inclusion UTC|First excluded check UTC|Previous outcome|Disposition|Recorded UTC|Effective date UTC|Route|Selection revision|Planned refresh|Snapshot reference|Display confirmed UTC|Variable ID|Origin|Original provider|Instrument and basis|Created by|Definition state|Sample value|Input values|Lookback|Feed and adapter|Calendar|Definition first created UTC|Version|Version created UTC|Version effective from|Version effective through|Version reason|Raw field or formula|Source contract and schema|Units|Input interval|Output interval|Dispatch cadence|Request version|Requested by|Request start|First excluded date|Decision cutoff UTC|Candle close UTC|Tracker intake UTC|Value created UTC|Available UTC|Raw parent IDs|Calculation run|Value ID and revision|Package ID|Receipt ID|Dispatched UTC|Acknowledged UTC|Use confirmed UTC|Use reference""".split("|"))
COMPOSER_COLUMNS = tuple("""Instrument|Exact broker symbol|Timeframe|Variable ID|Version|Created by|Original provider|Source contract and schema|Raw field or formula|Units|Input interval|Output interval|Lookback|Candle close UTC|Value created UTC|Available UTC|Raw parent IDs|Input values|Sample value|Value ID and revision|Calculation run|Tracker order ID|Return ID|Returned UTC""".split("|"))
VARIABLE_HISTORY_COLUMNS = DESTINATION_COLUMNS[12:]      # ASSUMPTION (1)
COMMON_COLUMNS = tuple(c for c in COMPOSER_COLUMNS if c in DESTINATION_COLUMNS)
STATUSES = ("due", "unavailable", "excluded", "held", "quarantined", "receipt-only", "missing", "displayed", "proven-use")
INTERVALS = (15, 60, 120)
def _hold(code, why=""): raise Refusal(str(why), code="SIM_LOCAL_REPORT_" + code)
def _s(v): return type(v) is str and bool(v) and v == v.strip()
def _ts(v):
    """strict `YYYY-MM-DDTHH:MM:SSZ` -> aware datetime, or None (second precision only; a fractional second or an offset is not accepted)"""
    if not _s(v) or len(v) != 20 or v[10] != "T" or v[-1] != "Z": return None
    try: return datetime.datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except ValueError: return None

# ---- the destination / Composer row contract ---------------------------------------------------------------
def check_columns(header, expected):
    """exact header: the same strings in the same order (no extra, missing, renamed, duplicated or reordered column)"""
    return type(header) in (list, tuple) and tuple(header) == tuple(expected)
def validate_composer_row(row, *, evidence=None, destination=None):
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
    if destination is not None:
        if type(destination) is not dict: P.append("DESTINATION_ROW_MALFORMED")
        else:
            for k in COMMON_COLUMNS:
                if k not in destination or destination[k] != row[k]: P.append("COMMON_FIELD_DIFFERS:" + k)
    return {"problems": P, "verified_use": not P and not W, "withheld": W}
def _arith(inputs, sample):
    """`A minus B` / `A plus B` with `sample` the exact decimal result: True / False, or None when the text is not that closed form (then not decided)"""
    parts = inputs.replace(" = ", " ").split()
    try:
        if len(parts) >= 3 and parts[1] in ("minus", "plus"):
            x, y = decimal.Decimal(parts[0]), decimal.Decimal(parts[2]); r = x - y if parts[1] == "minus" else x + y
            return r == decimal.Decimal(sample)
    except decimal.InvalidOperation: return False
    return None
def verified_use(destination_row, *, cadence_known, calendar_known, adapter_known, base):
    """a destination use is VERIFIED only with the Composer base row verified AND dispatch cadence, calendar and feed adapter all KNOWN; any missing one WITHHOLDS verified use (never defaulted)"""
    if not (base or {}).get("verified_use"): return {"verified_use": False, "why": ["COMPOSER_ROW_NOT_VERIFIED"]}
    why = [n for n, k in (("DISPATCH_CADENCE_MISSING", cadence_known), ("CALENDAR_UNKNOWN", calendar_known), ("FEED_ADAPTER_UNKNOWN", adapter_known)) if k is not True]
    return {"verified_use": not why, "why": why}
def swap_findings(fw, ml):
    """FW vs ML destination rows: every unique key (receipt, package, use reference, requester, request version, destination) must differ between the two sides; a swapped or duplicated one is reported separately per field"""
    out = []
    for k in ("Receipt ID", "Package ID", "Use reference", "Requested by", "Request version", "Destination"):
        if k not in fw or k not in ml: out.append("MISSING:" + k)
        elif k in ("Receipt ID", "Package ID", "Use reference") and fw[k] == ml[k]: out.append("DUPLICATE_ACROSS_SIDES:" + k)
    return out

# ---- MR09: independent enumeration of due checks --------------------------------------------------------------
def due_checks(settings, start, end):
    """Stream A: every UTC 15-minute tick in [start, end) at which a series' EFFECTIVE setting includes it and the tick is aligned to its interval; Stream B: only the recorded on-demand demands. `settings` is a list of dicts {recipient, symbol, variable, interval, revision, cutoff, effective_from, interval_minutes (15|60|120), included (bool), stream ('A'|'B'), cancelled_from (optional), demands (B only: list of check times), chart_hidden (ignored)}. -> (checks, firsts) with checks sorted and each carrying its inclusion setting; `firsts[series]` the first excluded check after a lawful inclusion."""
    if end <= start or start % 900 or end % 900: _hold("WINDOW_NOT_ON_THE_15_MINUTE_GRID")
    checks = []; firsts = {}
    for s in settings:
        if s.get("stream") not in ("A", "B") or s.get("interval_minutes") not in INTERVALS: _hold("SETTING_MALFORMED", str(s.get("variable")))
    series = {}
    for s in settings: series.setdefault((s["recipient"], s["symbol"], s["variable"], s["interval"]), []).append(s)
    for key, hist in sorted(series.items()):
        hist = sorted(hist, key=lambda x: x["effective_from"]); last_incl = None
        if hist[0]["stream"] == "B":
            for s in hist:
                for t in s.get("demands", ()):
                    if start <= t < end and s["included"] and not (s.get("cancelled_from") is not None and t >= s["cancelled_from"]): checks.append({"series": key, "check": t, "stream": "B", "revision": s["revision"], "cutoff": s["cutoff"], "interval_minutes": None})
            continue
        for t in range(start, end, 900):
            cur = [s for s in hist if s["effective_from"] <= t]
            if not cur: continue
            s = cur[-1]
            if s.get("cancelled_from") is not None and t >= s["cancelled_from"]: s = dict(s, included=False)
            if not s["included"]:
                if last_incl is not None and key not in firsts: firsts[key] = t
                continue
            if t % (s["interval_minutes"] * 60): continue      # not aligned to this series' interval
            last_incl = t; checks.append({"series": key, "check": t, "stream": "A", "revision": s["revision"], "cutoff": s["cutoff"], "interval_minutes": s["interval_minutes"]})
    checks.sort(key=lambda c: (c["check"], c["series"], c["stream"])); return checks, firsts
def classify(check, evidence):
    """-> one of STATUSES. Precedence (a stronger proof first): proven-use > displayed > receipt-only > quarantined > held > excluded > unavailable > missing > due. `evidence` is a dict of booleans/refs for THIS check: use_confirmed, display_confirmed, receipt, quarantined, held, excluded, unavailable, produced. A hidden chart (`chart_hidden`) is NOT evidence of anything."""
    e = evidence or {}
    if e.get("use_confirmed") and e.get("receipt"): return "proven-use"
    if e.get("display_confirmed") and e.get("receipt"): return "displayed"
    if e.get("receipt"): return "receipt-only"
    if e.get("quarantined"): return "quarantined"
    if e.get("held"): return "held"
    if e.get("excluded"): return "excluded"
    if e.get("unavailable"): return "unavailable"
    if e.get("produced") is False: return "missing"
    return "due"
def report(checks, evidence_by_check, now):
    """one row per check with its status; a check whose time is after `now` is `due` and never `missing`; duplicates (the same check key twice) and late responses (a receipt after `late_after`) are listed separately, never merged"""
    rows = []; seen = {}; dup = []
    for c in checks:
        k = (c["series"], c["check"], c["stream"])
        if k in seen: dup.append(k); continue
        seen[k] = 1; ev = dict(evidence_by_check.get(k) or {}); st = classify(c, ev)
        if st == "missing" and c["check"] > now: st = "due"
        rows.append({"check": c["check"], "series": c["series"], "stream": c["stream"], "status": st, "revision": c["revision"], "cutoff": c["cutoff"], "late": bool(ev.get("late"))})
    return {"rows": rows, "duplicates": dup}
def drill_down(row, firsts, history, cases):
    """the exact instrument, timeframe, reason, case, role, settings and PRIOR history for one report row, even when it was missed; a value the evidence does not contain is withheld (None), never invented"""
    sym, var, interval = row["series"][1], row["series"][2], row["series"][3]; key = row["series"]
    prior = [h for h in history if h.get("series") == key and h.get("check") < row["check"]]
    case = cases.get((key, row["check"])) or {}
    return {"instrument": sym, "variable": var, "timeframe": interval, "status": row["status"], "reason": case.get("reason"), "case": case.get("case"), "role": case.get("role"), "settings": {"revision": row["revision"], "cutoff": row["cutoff"]}, "first_excluded_check_utc": firsts.get(key), "prior": prior}

# ---- MR10: join purpose -> final use --------------------------------------------------------------------------
MR10_LINKS = ("purpose", "requester", "idea", "tracker_order", "authority", "ordered_inputs", "formula_version", "validation", "return_id", "returned_utc", "tracker_acceptance", "final_use")
def join_mr10(chain):
    """-> {'links': {...}, 'withheld': [names], 'conflicts': [...], 'complete': bool}. Every link must be supplied; a missing link is WITHHELD with its name, a failure or supersession is shown, never dropped; two values for one link (a SET of >1 alternatives) are preserved as a conflict and the link is withheld. `complete` is True only with every link present, no conflict and no failure."""
    links = {}; withheld = []; conflicts = []
    for n in MR10_LINKS:
        v = chain.get(n)
        if isinstance(v, (set, frozenset)) and len(v) > 1: conflicts.append(n); withheld.append(n); links[n] = None      # two different values supplied for one link (a set of alternatives)
        elif v in (None, "", [], (), set(), frozenset()): withheld.append(n); links[n] = None
        else: links[n] = next(iter(v)) if isinstance(v, (set, frozenset)) else v
    fs = chain.get("failure_or_supersession")
    if links["return_id"] is not None and links["tracker_order"] is not None and links["return_id"] == links["tracker_order"]: conflicts.append("return_id_equals_tracker_order")
    return {"links": links, "withheld": withheld, "conflicts": conflicts, "failure_or_supersession": fs, "complete": not withheld and not conflicts and not fs}

# ---- MR13: read-only forward and reverse lookup -----------------------------------------------------------------
def forward_lookup(entries, symbol, timeframe, version, asof):
    """symbol/timeframe/version/as-of -> the entries (variables) effective then, with the SEPARATE Health reference of each; a value without support is withheld; nothing is changed"""
    out = []
    for e in entries:
        if e["symbol"] == symbol and e["timeframe"] == timeframe and e["version"] == version and e["effective_from"] <= asof and (e.get("effective_through") is None or asof < e["effective_through"]):
            out.append({"variable_id": e["variable_id"], "value": e.get("value") if e.get("supported") is True else None, "withheld": e.get("supported") is not True, "health_ref": e.get("health_ref")})
    return out
def reverse_lookup(entries, variable_id):
    """variable -> every (symbol, timeframe, version, window) it appears under; conflicts (the same variable id with two different definitions in an overlapping window) are preserved"""
    hits = [e for e in entries if e["variable_id"] == variable_id]; conflicts = []
    for i, a in enumerate(hits):
        for b in hits[i + 1:]:
            if (a["symbol"], a["timeframe"], a["version"]) == (b["symbol"], b["timeframe"], b["version"]) and a.get("value") != b.get("value") and a["effective_from"] < (b.get("effective_through") or 1 << 62) and b["effective_from"] < (a.get("effective_through") or 1 << 62): conflicts.append((a["effective_from"], b["effective_from"]))
    return {"where": [(e["symbol"], e["timeframe"], e["version"], e["effective_from"], e.get("effective_through"), e.get("health_ref")) for e in hits], "conflicts": conflicts}
