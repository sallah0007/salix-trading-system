"""R107 DAILY SIM PACKAGE (SIM; CODER_AUTHORED; SYNTHETIC values only; `qualified` False; imports nothing from fw/ml/tests/gateway; NOT a frozen-contract change: six native intervals are a SEPARATE versioned simulation, Manager ruling). Six DIRECT native streams M15 H1 H4 D1 W1 MN1; NO aggregation, substitution, retired IC defaults or mixing of old exports. One exact eligible snapshot per stream (mature close, available STRICTLY before the cutoff, required contiguous history against a SUPPLIED expected-close calendar). A missing or malformed stream holds the PACKAGE; a feature whose own inputs are short holds only itself unless it is explicitly OPTIONAL with a permission id. Snapshot ids and times are preserved when no new close is due. FW and ML demand are recorded SEPARATELY and unknown (None) is not none (()).
LIMITS (named): the calendars (DST, short sessions, holidays are expressed as supplied expected UTC close times), raw sources and permissions are supplied synthetic references; no real MT5 export, provider, rights or clock is used; ML training requires actual run evidence which this module does not produce."""
import hashlib, json
from ..errors import Refusal
INTERVALS = ("M15", "H1", "H4", "D1", "W1", "MN1")
REFUSED_SOURCES = ("IC_DEFAULT", "OLD_EXPORT")
VERSION = "SIM_DAILY_PACKAGE_V1"
def _h(*a): return hashlib.sha256(json.dumps(a, sort_keys=True, default=repr).encode()).hexdigest()
def _hold(code, what=""): raise Refusal(what or code, code="SIM_DAILY_" + code)
class Stream:
    """one DIRECT native stream: bars = ((close_utc, close, available_utc), ...); `calendar` = the independently supplied expected close times (UTC ints) of the session calendar (a holiday has none, a short session fewer); `raw_ref` the source parent ref."""
    def __init__(self, interval, bars, calendar, *, native=True, source="MT5_NATIVE", raw_ref="RAW-SYN", derived_from=None, label=None):
        self.interval, self.bars, self.calendar, self.native, self.source, self.raw_ref, self.derived_from, self.label = interval, tuple(tuple(b) for b in bars), tuple(calendar), native, source, raw_ref, derived_from, label or interval
class Feature:
    """one variable definition: `interval` (the ONLY stream it may read), `n` (lookback closes), `formula` (name), optional + permission for the explicit-optional case"""
    def __init__(self, fid, version, interval, n, formula, units="price", optional=False, permission=None):
        self.fid, self.version, self.interval, self.n, self.formula, self.units, self.optional, self.permission = fid, version, interval, n, formula, units, optional, permission
FORMULAS = {"last": lambda xs: xs[-1], "mean": lambda xs: sum(xs) / len(xs)}
def _check_stream(name, s):
    if name not in INTERVALS: _hold("INTERVAL_NOT_SUPPORTED_HELD", name)      # e.g. H12
    if s.interval != name or s.label != name: _hold("STREAM_INTERVAL_REFERENCE_SWAPPED_HELD", name)
    if s.native is not True or s.derived_from is not None: _hold("STREAM_NOT_DIRECT_NATIVE_HELD", name)      # no aggregation, no substitution
    if s.source in REFUSED_SOURCES or s.source != "MT5_NATIVE": _hold("RETIRED_OR_UNKNOWN_SOURCE_HELD", name)
    ts = [b[0] for b in s.bars]
    if len(set(ts)) != len(ts): _hold("DUPLICATE_CLOSE_HELD", name)
    if ts != sorted(ts): _hold("BARS_NOT_ORDERED_HELD", name)
    if any(a < c for c, _x, a in s.bars): _hold("AVAILABLE_BEFORE_CLOSE_HELD", name)      # no forward knowledge
def _eligible(name, s, cutoff):
    return [b for b in s.bars if b[0] <= cutoff and b[2] < cutoff]      # mature AND available STRICTLY before the cutoff (equal is not eligible)
def build(streams: dict, features, cutoff: int, *, demand=None, previous=None, max_lag=None):
    if type(cutoff) is not int or isinstance(cutoff, bool): _hold("CUTOFF_MALFORMED_HELD")
    if previous is not None and cutoff <= previous["cutoff"]: _hold("CUTOFF_NOT_AFTER_THE_PREVIOUS_HELD")      # stale or equal cutoff
    missing = [n for n in INTERVALS if n not in streams]
    extra = [n for n in streams if n not in INTERVALS]
    if extra: _hold("INTERVAL_NOT_SUPPORTED_HELD", ",".join(sorted(map(str, extra))))
    if missing: _hold("STREAM_MISSING_PACKAGE_HELD", ",".join(missing))
    snaps = {}
    for n in INTERVALS:
        s = streams[n]; _check_stream(n, s); el = _eligible(n, s, cutoff)
        if not el: _hold("NO_ELIGIBLE_SNAPSHOT_PACKAGE_HELD", n)
        last = el[-1]; due = [c for c in s.calendar if c <= cutoff]
        if not due or last[0] != due[-1]: _hold("LATEST_EXPECTED_CLOSE_NOT_AVAILABLE_PACKAGE_HELD", n)
        if max_lag is not None and cutoff - last[0] > max_lag.get(n, 10**18): _hold("STREAM_STALE_PACKAGE_HELD", n)
        snaps[n] = {"interval": n, "close_utc": last[0], "available_utc": last[2], "close": last[1], "raw_ref": s.raw_ref, "snapshot_id": _h(n, last[0], last[1], s.raw_ref)}      # id/time depend ONLY on the latest close: preserved when no new close is due
    out = []
    for f in features:
        if f.interval not in INTERVALS: _hold("INTERVAL_NOT_SUPPORTED_HELD", f.interval)
        if f.formula not in FORMULAS: _hold("FORMULA_UNKNOWN_HELD", f.fid)
        s = streams[f.interval]; el = _eligible(f.interval, s, cutoff); cal = [c for c in s.calendar if c <= cutoff][-f.n:]; have = [b for b in el if b[0] in set(cal)]
        reason = None
        if len(cal) < f.n: reason = "CALENDAR_HAS_FEWER_THAN_LOOKBACK_CLOSES"
        elif len(have) < f.n:
            if not _coverage_complete(s, cutoff): _hold("RAW_COVERAGE_NOT_INDEPENDENTLY_COMPLETE_PACKAGE_HELD", f.fid)
            reason = "INPUT_CLOSES_MISSING:%d_OF_%d" % (len(have), f.n)
        rec = {"variable_definition_id": f.fid, "version": f.version, "units": f.units, "formula": f.formula, "input_interval": f.interval, "output_interval": f.interval, "lookback": f.n, "ordered_inputs": [b[0] for b in have] if reason is None else [], "raw_parent_ref": s.raw_ref, "cutoff": cutoff}
        if reason is None:
            v = FORMULAS[f.formula]([b[1] for b in have]); rec.update(status="ISSUED", value=v, value_id=_h(f.fid, f.version, [b[0] for b in have], v), reasons=[])
        elif f.optional and type(f.permission) is str and f.permission: rec.update(status="EXCLUDED_OPTIONAL", value=None, value_id=None, reasons=[reason, "PERMISSION:" + f.permission])
        else: rec.update(status="HELD_FEATURE", value=None, value_id=None, reasons=[reason])
        out.append(rec)
    dm = demand or {}
    dem = {side: (None if dm.get(side, "unknown") == "unknown" else tuple(dm[side])) for side in ("FW", "ML")}      # None = UNKNOWN, () = explicitly none
    used = {side: (None if dem[side] is None else tuple(r["variable_definition_id"] for r in out if r["variable_definition_id"] in dem[side] and r["status"] == "ISSUED")) for side in dem}
    excl = {side: (None if dem[side] is None else tuple((r["variable_definition_id"], r["reasons"]) for r in out if r["variable_definition_id"] in dem[side] and r["status"] != "ISSUED")) for side in dem}
    pkg = {"version": VERSION, "cutoff": cutoff, "snapshots": snaps, "features": out, "demand": dem, "requested": {k: (None if v is None else tuple(v)) for k, v in dem.items()}, "available": tuple(r["variable_definition_id"] for r in out if r["status"] == "ISSUED"), "issued": tuple(r["variable_definition_id"] for r in out if r["status"] == "ISSUED"), "received": None, "used": used, "excluded": excl, "qualified": False}
    pkg["digest"] = _h(pkg["version"], {k: v["snapshot_id"] for k, v in snaps.items()}, [(r["variable_definition_id"], r["status"], r["value_id"]) for r in out]); pkg["downstream_ref"] = "PKG:" + pkg["digest"][:16]
    return pkg
def _coverage_complete(s, cutoff):
    """independent coverage: every expected close up to the cutoff has a bar in the RAW stream at all (available or not yet): the raw source is complete although some closes are not yet eligible"""
    have = set(b[0] for b in s.bars); return all(c in have for c in s.calendar if c <= cutoff)
