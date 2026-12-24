"""R107 DAILY SIM PACKAGE (SIM; CODER_AUTHORED; SYNTHETIC values only; `qualified` False; imports nothing from fw/ml/tests/gateway; NOT a frozen-contract change: six native intervals are a SEPARATE versioned simulation, Manager ruling). Six DIRECT native streams M15 H1 H4 D1 W1 MN1; NO aggregation, substitution, retired IC defaults or mixing of old exports. One exact eligible snapshot per stream (mature close, available STRICTLY before the cutoff, required contiguous history against a SUPPLIED expected-close calendar). A missing or malformed stream holds the PACKAGE; a feature whose own inputs are short holds only itself unless it is explicitly OPTIONAL with a permission id. Snapshot ids and times are preserved when no new close is due. FW and ML demand are recorded SEPARATELY and unknown (None) is not none (()).
LIMITS (named): the calendars (DST, short sessions, holidays are expressed as supplied expected UTC close times), raw sources and permissions are supplied synthetic references; no real MT5 export, provider, rights or clock is used; ML training requires actual run evidence which this module does not produce."""
import hashlib, json, math, struct
from ..errors import Refusal
INTERVALS = ("M15", "H1", "H4", "D1", "W1", "MN1")
PROFILES = {"DEFAULT_THREE_V1": ("M15", "H1", "H4"), "OPT_IN_SIX_V1": INTERVALS}      # R116 (item 13)
REFUSED_SOURCES = ("IC_DEFAULT", "OLD_EXPORT")
VERSION = "SIM_DAILY_PACKAGE_V1"
def _h(*a): return hashlib.sha256(json.dumps(a, sort_keys=True, default=repr).encode()).hexdigest()
_PLAIN = (str, int, float, bool, bytes, type(None))
def _plain(v, depth=0):
    """R114 (14): a closure / default / constant value is part of the fingerprint ONLY as plain, address-free data; anything else cannot be fingerprinted and is refused (never repr'd with a memory address)"""
    if type(v) in _PLAIN: return repr(v)
    if type(v) in (tuple, list, frozenset, set) and depth < 4: return type(v).__name__ + "(" + ",".join(sorted(_plain(x, depth + 1) for x in v) if type(v) in (frozenset, set) else [_plain(x, depth + 1) for x in v]) + ")"
    if type(v) is dict and depth < 4: return "dict(" + ",".join(sorted(_plain(k, depth + 1) + ":" + _plain(x, depth + 1) for k, x in v.items())) + ")"
    if callable(v) and hasattr(v, "__code__") and depth < 4: return "fn:" + _fp(v)
    raise Refusal("verifier", code="SIM_DAILY_VERIFIER_NOT_FINGERPRINTABLE_HELD")
def _code_fp(c, depth=0):
    if depth > 6: raise Refusal("verifier", code="SIM_DAILY_VERIFIER_NOT_FINGERPRINTABLE_HELD")
    consts = tuple(("code:" + _code_fp(x, depth + 1)) if hasattr(x, "co_code") else _plain(x) for x in c.co_consts)      # nested code objects by CONTENT, never by their address
    return hashlib.sha256(repr((c.co_code.hex(), consts, c.co_names, c.co_varnames, c.co_freevars, c.co_argcount, c.co_kwonlyargcount)).encode()).hexdigest()
def _fp(fn):
    """R114 (14): a CODE-ONLY identity, deterministic across interpreter restarts (no object addresses) and covering the captured closure VALUES, defaults and keyword defaults. It is NOT an authority: whether a verifier is approved is an independent policy (`verifier_authority`)."""
    if fn is None: return None
    c = fn.__code__; cells = tuple(_plain(x.cell_contents) for x in (fn.__closure__ or ()))
    return hashlib.sha256(repr((getattr(fn, "__module__", None), fn.__qualname__, _code_fp(c), cells, _plain(fn.__defaults__ or ()), _plain(fn.__kwdefaults__ or {}))).encode()).hexdigest()
def _exact(a, b):
    """R116 (item 12): TYPED, recursive equality. `1 == True`, `22 == 22.0` and a list equal to a tuple are NOT equal here: a binding the verifier sees (and the one recorded) must be the exact value, never a loosely-equal one."""
    if type(a) is not type(b): return False
    if type(a) is dict: return set(a) == set(b) and all(_exact(a[k], b[k]) for k in a)      # R117: the exact typed key SET and typed values; mapping INSERTION ORDER is not part of the value (R116 held a correct binding whose keys were built in another order)
    if type(a) in (list, tuple): return len(a) == len(b) and all(_exact(x, y) for x, y in zip(a, b))
    return a == b
def _dv_identity(fn):
    """R117 (item 9): a delivery verifier's authority identity = its CODE fingerprint AND the digest of its DECLARED immutable settings (`fn.settings()` -> plain data, e.g. the allow set it consults). Settings the verifier consults but does not declare cannot be bound (named limit); a verifier that declares none is held (never code-only authority)."""
    st = getattr(fn, "settings", None)
    if not callable(st): raise Refusal("verifier", code="SIM_DAILY_CONSUMER_DELIVERY_VERIFIER_SETTINGS_NOT_DECLARED_HELD")
    return hashlib.sha256(repr((_fp(fn), _plain(st()))).encode()).hexdigest()
def _plain_id(v): return type(v) is str and bool(v) and v == v.strip() and v.isprintable() and len(v) <= 128      # R115: an identifier / grant is a canonical printable string (no leading or trailing space, no control character)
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
    for b in s.bars:      # R108: exact typed inputs: integer close/availability instants (never bool), a finite real close (never bool, nan, inf)
        if len(b) != 3 or any(type(b[i]) is not int for i in (0, 2)) or type(b[1]) not in (int, float) or not math.isfinite(b[1]): _hold("BAR_NOT_EXACT_FINITE_TYPED_HELD", name)
    ts = [b[0] for b in s.bars]
    if len(set(ts)) != len(ts): _hold("DUPLICATE_CLOSE_HELD", name)
    if ts != sorted(ts): _hold("BARS_NOT_ORDERED_HELD", name)
    if any(a < c for c, _x, a in s.bars): _hold("AVAILABLE_BEFORE_CLOSE_HELD", name)      # no forward knowledge
def _eligible(name, s, cutoff):
    return [b for b in s.bars if b[0] <= cutoff and b[2] < cutoff]      # mature AND available STRICTLY before the cutoff (equal is not eligible)
def _check_feature(f, seen):
    if type(f.fid) is not str or not f.fid or type(f.version) is not str or not f.version or f.fid in seen: _hold("FEATURE_IDENTITY_MALFORMED_OR_DUPLICATE_HELD", str(f.fid))
    if type(f.n) is not int or not 1 <= f.n <= 10**4: _hold("LOOKBACK_INVALID_HELD", f.fid)
    seen.add(f.fid)
def build(streams: dict, features, cutoff: int, *, demand=None, previous=None, max_lag=None, required=None, coverage_window=None, definitions=None, due_schedule=None, profile=None, manifest=None):
    if profile is not None and profile not in PROFILES: _hold("PROFILE_UNKNOWN_HELD", str(profile))      # R116 (item 13): the Owner's default is the ORIGINAL three native exports; the six-interval package is a SEPARATE, explicitly versioned opt-in profile; no profile = the legacy unlabelled six (named, not a pass)
    ivs = INTERVALS if profile is None else PROFILES[profile]
    if type(cutoff) is not int or isinstance(cutoff, bool): _hold("CUTOFF_MALFORMED_HELD")
    if isinstance(features, (str, bytes, dict)) or not hasattr(features, "__iter__"): _hold("FEATURES_MALFORMED_HELD")
    features = tuple(features)      # R114 (12): ONE-SHOT iterators are materialised exactly once, BEFORE any validation consumes them (a drained iterator used to issue an empty package)
    if previous is not None and cutoff <= previous["cutoff"]: _hold("CUTOFF_NOT_AFTER_THE_PREVIOUS_HELD")      # stale or equal cutoff
    missing = [n for n in ivs if n not in streams]
    extra = [n for n in streams if n not in ivs]
    if extra: _hold("INTERVAL_NOT_SUPPORTED_HELD", ",".join(sorted(map(str, extra))))
    if missing: _hold("STREAM_MISSING_PACKAGE_HELD", ",".join(missing))
    snaps = {}
    for n in ivs:
        s = streams[n]; _check_stream(n, s); el = _eligible(n, s, cutoff)
        if not el: _hold("NO_ELIGIBLE_SNAPSHOT_PACKAGE_HELD", n)
        last = el[-1]; due = [c for c in s.calendar if c <= cutoff]
        if not due or last[0] != due[-1]: _hold("LATEST_EXPECTED_CLOSE_NOT_AVAILABLE_PACKAGE_HELD", n)
        if max_lag is not None and cutoff - last[0] > max_lag.get(n, 10**18): _hold("STREAM_STALE_PACKAGE_HELD", n)
        snaps[n] = {"interval": n, "close_utc": last[0], "available_utc": last[2], "close": last[1], "raw_ref": s.raw_ref, "snapshot_id": _h(n, last[0], last[1], s.raw_ref)}      # id/time depend ONLY on the latest close: preserved when no new close is due
    if due_schedule is not None and coverage_window is None: _hold("DUE_SCHEDULE_WITHOUT_A_COVERAGE_WINDOW_HELD")
    if due_schedule is not None and (type(due_schedule) is not dict or set(due_schedule) - set(ivs) or any(not callable(v) for v in due_schedule.values())): _hold("DUE_SCHEDULE_MALFORMED_HELD")
    if profile == "OPT_IN_SIX_V1":      # R116 (item 13): on the strict native six the independent due history is MANDATORY for every stream, never optional
        if coverage_window is None or set(coverage_window) != set(ivs): _hold("PROFILE_COVERAGE_WINDOW_REQUIRED_HELD", profile)
        if due_schedule is None or set(due_schedule) != set(ivs): _hold("PROFILE_DUE_SCHEDULE_REQUIRED_HELD", profile)
    cov = {}; basis = {}; dues = {}
    def _due(n):      # R132 item 2: the independent schedule is MATERIALISED ONCE per stream and validated ONCE; the coverage window and every feature lookback read the SAME tuple (a stateful or re-asking schedule can no longer pass one check and fail the other)
        if n not in dues:
            try: want = tuple(due_schedule[n](cutoff))
            except Exception: _hold("DUE_SCHEDULE_RAISED_HELD", n)
            if any(type(c) is not int or isinstance(c, bool) for c in want) or any(b <= a for a, b in zip(want, want[1:])) or any(c > cutoff for c in want): _hold("DUE_SCHEDULE_MALFORMED_HELD", n)
            dues[n] = want
        return dues[n]
    if coverage_window is not None:      # R113 (2): the REQUIRED coverage window is validated per stream INDEPENDENTLY of any feature length (a missing fifth bar of twelve is never hidden behind a lookback-one LAST)
        if type(coverage_window) is not dict or set(coverage_window) - set(ivs) or any(type(v) is not int or isinstance(v, bool) or not 1 <= v <= 10**4 for v in coverage_window.values()): _hold("COVERAGE_WINDOW_MALFORMED_HELD")
        for n, w in coverage_window.items():
            s = streams[n]; full = [c for c in s.calendar if c <= cutoff]
            if any(b <= a for a, b in zip(full, full[1:])): _hold("COVERAGE_WINDOW_CALENDAR_NOT_STRICTLY_ORDERED_HELD", n)      # R114 (12): a duplicated or out-of-order due close can never count as two distinct bars
            cal = full[-w:]; have = {b[0] for b in _eligible(n, s, cutoff)}
            if len(cal) < w: _hold("COVERAGE_WINDOW_CALENDAR_TOO_SHORT_HELD", n)
            if any(c not in have for c in cal): _hold("COVERAGE_WINDOW_INCOMPLETE_HELD", n)
            basis[n] = "STREAM_SUPPLIED_CALENDAR"
            if due_schedule is not None and n in due_schedule:      # R115 (item 5): the expected closes are read from an INDEPENDENT due schedule (a source that is not the stream), so deleting or shifting a bar AND its matching calendar entry in the stream cannot make a shorter or moved history look complete
                want = _due(n)
                if len(want) < w: _hold("COVERAGE_WINDOW_DUE_SCHEDULE_TOO_SHORT_HELD", n)
                if tuple(full[-w:]) != want[-w:]: _hold("COVERAGE_WINDOW_DUE_SCHEDULE_DIFFERS_HELD", n)
                basis[n] = "INDEPENDENT_DUE_SCHEDULE"
            cov[n] = _h("COV", n, w, tuple(full[-w:]), tuple(b for b in s.bars if b[0] in set(full[-w:])), s.raw_ref)      # R115: the window CONTENT (closes and bars) is part of the package identity
    scope = {n: (coverage_window or {}).get(n, "FEATURE_LENGTH_ONLY") for n in ivs}      # marks the NARROWER supported scope explicitly when no window was required
    if definitions is not None:      # R113 (2): a feature id is bound to ONE approved definition (version, interval, lookback, formula); any other binding is an unapproved rebinding
        if type(definitions) is not dict: _hold("DEFINITIONS_MALFORMED_HELD")
        for f in features:
            if definitions.get(f.fid) != (f.version, f.interval, f.n, f.formula): _hold("FEATURE_DEFINITION_REBINDING_HELD", str(f.fid))
    out = []; seen = set()
    for f in features:
        _check_feature(f, seen)
        if f.interval not in ivs: _hold("INTERVAL_NOT_SUPPORTED_HELD", f.interval)
        if f.formula not in FORMULAS: _hold("FORMULA_UNKNOWN_HELD", f.fid)
        s = streams[f.interval]; el = _eligible(f.interval, s, cutoff); cal = [c for c in s.calendar if c <= cutoff][-f.n:]; have = [b for b in el if b[0] in set(cal)]
        reason = None; dw = _due(f.interval) if due_schedule is not None and f.interval in due_schedule else None
        if dw is not None and len(dw) < f.n: reason = "DUE_SCHEDULE_SHORTER_THAN_LOOKBACK"      # R132 item 2: the lookback may be LONGER than the validated coverage window (window 6, mean 7 or 12): the older bars were never compared with the independent schedule
        elif dw is not None and tuple(cal) != tuple(dw[-f.n:]): reason = "STREAM_CALENDAR_DIFFERS_FROM_DUE_SCHEDULE_FOR_LOOKBACK"
        elif len(cal) < f.n: reason = "CALENDAR_HAS_FEWER_THAN_LOOKBACK_CLOSES"
        elif dw is not None and [b[0] for b in have] == list(dw[-f.n:]) and len(have) == f.n: pass      # the ACTUAL ordered parents equal the independent suffix of the required lookback: only now may the formula run
        elif dw is not None and len(have) == f.n: reason = "PARENTS_DIFFER_FROM_DUE_SCHEDULE_FOR_LOOKBACK"
        elif len(have) < f.n:
            if not _coverage_complete(s, cutoff): _hold("RAW_COVERAGE_NOT_INDEPENDENTLY_COMPLETE_PACKAGE_HELD", f.fid)
            reason = "INPUT_CLOSES_MISSING:%d_OF_%d" % (len(have), f.n)
        rec = {"parents": (), "parents_digest": None, "variable_definition_id": f.fid, "version": f.version, "units": f.units, "formula": f.formula, "input_interval": f.interval, "output_interval": f.interval, "lookback": f.n, "ordered_inputs": [b[0] for b in have] if reason is None else [], "raw_parent_ref": s.raw_ref, "cutoff": cutoff}
        if reason is None:
            v = FORMULAS[f.formula]([b[1] for b in have])
            if type(v) not in (int, float) or not math.isfinite(v): _hold("RESULT_NOT_FINITE_HELD", f.fid)      # R108: an overflowing or non-finite result is never issued
            parents = tuple((b[0], struct.pack(">d", float(b[1])).hex(), b[2], s.raw_ref) for b in have); pd = _h("PARENTS", f.fid, f.version, f.units, f.formula, f.interval, f.n, parents)      # R111 (28): the ORDERED parents (close time, exact value bits, availability, raw reference) are part of the value identity: a different history with the same mean is a different value
            rec.update(status="ISSUED", value=v, value_id=_h(f.fid, f.version, f.interval, f.n, f.formula, [b[0] for b in have], v, pd), reasons=[], parents=parents, parents_digest=pd)
        elif f.optional and type(f.permission) is str and f.permission: rec.update(status="EXCLUDED_OPTIONAL", value=None, value_id=None, reasons=[reason, "PERMISSION:" + f.permission])
        else: rec.update(status="HELD_FEATURE", value=None, value_id=None, reasons=[reason])
        out.append(rec)
    obligations = None
    if manifest is not None:      # R124 (S1-4): the obligations come from an INDEPENDENT effective manifest {side: {"required": ids, "optional": ids}}; the caller's `demand` / `required` can no longer shrink them (omitting `required` used to let ML run with nine of ten)
        if type(manifest) is not dict or not manifest or set(manifest) - {"FW", "ML"} or any(type(m) is not dict or set(m) != {"required", "optional"} or any(type(m[k]) not in (list, tuple) or any(type(i) is not str or not i for i in m[k]) for k in m) or len(set(m["required"]) | set(m["optional"])) != len(m["required"]) + len(m["optional"]) or not m["required"] for m in manifest.values()): _hold("MANIFEST_MALFORMED_HELD")
        want = {side: tuple(m["required"]) + tuple(m["optional"]) for side, m in manifest.items()}
        if demand is not None and (type(demand) is not dict or {k: tuple(v) for k, v in demand.items() if type(v) in (list, tuple)} != want or set(demand) != set(want)): _hold("DEMAND_NOT_THE_EFFECTIVE_MANIFEST_HELD")
        if required is not None and (type(required) is not dict or {k: tuple(v) for k, v in required.items() if type(v) in (list, tuple)} != {k: tuple(m["required"]) for k, m in manifest.items()}): _hold("REQUIRED_NOT_THE_EFFECTIVE_MANIFEST_HELD")
        demand = want; required = {side: tuple(m["required"]) for side, m in manifest.items()}; obligations = {side: tuple(m["required"]) for side, m in manifest.items()}
        for side, m in manifest.items():
            for r_ in out:
                if r_["variable_definition_id"] in m["optional"] and r_["status"] == "HELD_FEATURE": _hold("OPTIONAL_VARIABLE_HELD_WITHOUT_APPROVED_EXCLUSION_HELD", side + ":" + r_["variable_definition_id"])      # an optional variable may be left out only by an approved exclusion (permission), never silently
    dm = {} if demand is None else demand
    if type(dm) is not dict or set(dm) - {"FW", "ML"}: _hold("DEMAND_TYPE_UNSUPPORTED_HELD")      # R113 (3): normalise ONCE, or refuse out-of-contract types: a side's demand is the string "unknown", a list or a tuple of ids; None, a generator, a str or a set is refused
    for side, v in dm.items():
        if not (v == "unknown" and type(v) is str or type(v) in (list, tuple) and all(type(i) is str and i for i in v)): _hold("DEMAND_TYPE_UNSUPPORTED_HELD", side)
    rq = {} if required is None else required
    if type(rq) is not dict or set(rq) - {"FW", "ML"} or any(type(v) not in (list, tuple) or not v or any(type(i) is not str or not i for i in v) or len(set(v)) != len(v) for v in rq.values()): _hold("REQUIRED_TYPE_UNSUPPORTED_HELD")      # an iterator would be consumed by the first check and then read as empty
    required = {side: tuple(v) for side, v in rq.items()}
    dem = {side: (None if dm.get(side, "unknown") == "unknown" else tuple(dm[side])) for side in ("FW", "ML")}      # None = UNKNOWN, () = explicitly none
    eligible = {side: (None if dem[side] is None else tuple(r["variable_definition_id"] for r in out if r["variable_definition_id"] in dem[side] and r["status"] == "ISSUED")) for side in dem}
    excl = {side: (None if dem[side] is None else tuple((r["variable_definition_id"], r["reasons"]) for r in out if r["variable_definition_id"] in dem[side] and r["status"] != "ISSUED")) for side in dem}
    ids = {r["variable_definition_id"] for r in out}
    for side, v in dem.items():
        if v is not None and (len(set(v)) != len(v) or any(type(i) is not str or i not in ids for i in v)): _hold("DEMAND_UNKNOWN_OR_DUPLICATE_VARIABLE_HELD", side)
    for side, need in (required or {}).items():      # R108: a REQUIRED variable that is not issued holds the package for that side (not a silent smaller request)
        if side not in ("FW", "ML") or dem.get(side) is None or any(i not in dem[side] for i in need): _hold("REQUIRED_NOT_IN_THE_DECLARED_DEMAND_HELD", side)
        if any(r["status"] != "ISSUED" for r in out if r["variable_definition_id"] in need): _hold("REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD", side)
    pkg = {"version": VERSION, "cutoff": cutoff, "snapshots": snaps, "features": out, "coverage_scope": scope, "demand": dem, "requested": {k: (None if v is None else tuple(v)) for k, v in dem.items()}, "available": tuple(r["variable_definition_id"] for r in out if r["status"] == "ISSUED"), "issued": tuple(r["variable_definition_id"] for r in out if r["status"] == "ISSUED"), "received": None, "used": None, "eligible_for_request": eligible, "excluded": excl, "qualified": False}
    if profile is not None: pkg["profile"] = profile
    if obligations is not None: pkg["obligations"] = obligations; pkg["manifest_digest"] = _h("MANIFEST", tuple(sorted((k, tuple(m["required"]), tuple(m["optional"])) for k, m in manifest.items())))
    if cov: pkg["coverage_digests"] = dict(cov); pkg["coverage_basis"] = dict(basis)      # R115: only a package built under a coverage window carries (and is identified by) the window content
    pkg["digest"] = _h(*(((pkg["profile"],) if profile is not None else ()) + (pkg["version"],)), {k: v["snapshot_id"] for k, v in snaps.items()}, [(r["variable_definition_id"], r["status"], r["value_id"]) for r in out] + ([("COVERAGE", tuple(sorted(cov.items())))] if cov else []) + ([("MANIFEST", pkg["manifest_digest"])] if obligations is not None else [])); pkg["downstream_ref"] = "PKG:" + pkg["digest"][:16]
    return pkg
def build_by_side(streams, features, cutoff, *, manifest, **kw):
    """R124 (S1-4): ONE package per side, built from that side's own manifest and ONLY its own variables (no data of the other side is present), so a hold for one side never stops the other. -> {side: {"package": pkg | None, "held": code | None}}. A failure of something SHARED (a stream, the cutoff, the manifest itself) holds every side with the same code; a failure of a side's own variable holds only that side."""
    if type(manifest) is not dict or not manifest or set(manifest) - {"FW", "ML"}: _hold("MANIFEST_MALFORMED_HELD")
    feats = tuple(features); out = {}      # R125: a side whose own entry is malformed holds with its own reason; the other side is still built from its own manifest (no silent partial: both sides are always present in the result)
    for side, m in manifest.items():
        try:
            if type(m) is not dict or set(m) != {"required", "optional"} or any(type(m[k]) not in (list, tuple) or any(type(i) is not str or not i for i in m[k]) for k in m): _hold("MANIFEST_MALFORMED_HELD")      # R125: a None / non-list obligation is a typed per-side hold (it was a TypeError that escaped and stopped the other side too)
            mine = set(m["required"]) | set(m["optional"]); fs = [f for f in feats if f.fid in mine]
            out[side] = {"package": build(streams, fs, cutoff, manifest={side: m}, **kw), "held": None}
        except Refusal as e: out[side] = {"package": None, "held": e.code}
    return out
def _coverage_complete(s, cutoff):
    """independent coverage: every expected close up to the cutoff has a bar in the RAW stream at all (available or not yet): the raw source is complete although some closes are not yet eligible"""
    have = set(b[0] for b in s.bars); return all(c in have for c in s.calendar if c <= cutoff)

class ConsumerLedger:
    """R108/R109: SEPARATE immutable consumer evidence. The package says what could be requested; only explicit dispatch / acknowledgement / receipt / use evidence supplied by the consumer path moves a variable to those states. NEVER inferred from the demand or from an equal snapshot reference. Unknown evidence is None, not empty. R109: the ledger OWNS a frozen deep copy of the package (a later mutation of the caller's dict cannot change what was issued); a request outside the side's declared demand needs an explicit authorised-extra binding; evidence is write-once (an exact repeat is idempotent, a conflict or an empty overwrite is held with no mutation), unique by variable, ordered, and in `strict` mode bound to the exact dispatch / version / recipient / cutoff with a unique receipt reference; `export` / `replay` reopen the same ledger."""
    ORDER = ("dispatched", "acknowledged", "received", "used")
    def __init__(self, pkg, *, strict=False, receipt_verify=None, verifier_id=None, delivery_verify=None, delivery_verifier_id=None, delivery_verifier_version=None, delivery_verifier_authority=None):
        import copy
        if receipt_verify is not None and not callable(receipt_verify): _hold("CONSUMER_RECEIPT_VERIFIER_MALFORMED_HELD")
        if (receipt_verify is None) != (verifier_id is None) or (verifier_id is not None and (type(verifier_id) is not str or not verifier_id)): _hold("CONSUMER_RECEIPT_VERIFIER_ID_REQUIRED_HELD")      # R111: a verifier is bound by an explicit id (policy identity), never anonymous
        if delivery_verify is not None and not callable(delivery_verify): _hold("CONSUMER_DELIVERY_VERIFIER_MALFORMED_HELD")
        if (delivery_verify is None) != (delivery_verifier_id is None) or (delivery_verify is None) != (delivery_verifier_version is None) or any(x is not None and not _plain_id(x) for x in (delivery_verifier_id, delivery_verifier_version)): _hold("CONSUMER_DELIVERY_VERIFIER_ID_AND_VERSION_REQUIRED_HELD")      # R115 (item 4): a delivery verifier is a NAMED, VERSIONED policy identity; an anonymous one would read as INDEPENDENTLY_VERIFIED:None
        if delivery_verify is not None and not strict: _hold("CONSUMER_DELIVERY_VERIFIER_REQUIRES_STRICT_HELD")
        if delivery_verify is not None and not callable(delivery_verifier_authority): _hold("CONSUMER_DELIVERY_VERIFIER_AUTHORITY_REQUIRED_HELD")      # R116 (item 12): a delivery verifier is 'verified' only under an INDEPENDENT approval of its exact id / version / code, required at the ORIGINAL use, not only at replay
        self._dva = delivery_verifier_authority; self._dvfp = None if delivery_verify is None else _dv_identity(delivery_verify)
        self.pkg = copy.deepcopy(pkg); self.strict = bool(strict); self._dvid = delivery_verifier_id; self._dvver = delivery_verifier_version; self._dids = {}; self._req = {}; self._ev = {}; self._rcpt = set(); self._log = []; self._ver = set(); self._ver1 = set(); self._nosnap = set(); self._dv = delivery_verify; self._rv = receipt_verify; self._vid = verifier_id; self._authorise_dv()      # R110: an INDEPENDENT receipt verifier port (strict edge; the ledger never judges a receipt itself)
    _SNAP_KEYS = frozenset(("ref", "stage", "request_id", "delivery_digest"))
    def _authorise_dv_unchanged(self):
        if _dv_identity(self._dv) != self._dvfp: _hold("CONSUMER_DELIVERY_VERIFIER_CHANGED_DURING_THE_CALLBACK_HELD")
    def _authorise_dv(self):
        if self._dv is None: return
        if _dv_identity(self._dv) != self._dvfp: _hold("CONSUMER_DELIVERY_VERIFIER_CHANGED_AFTER_CONSTRUCTION_HELD")      # the captured code / closure values are what was approved at construction
        a = self._dva(self._dvid)
        if type(a) is not dict or a.get("status") != "APPROVED" or a.get("verifier") != self._dvid or a.get("version") != self._dvver or a.get("fp") != self._dvfp: _hold("CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD", str(a.get("status") if type(a) is dict else None))
        sn = a.get("approved_receipts")      # R119 (item 7): the OPTIONAL independent approved snapshot of receipt refs, copied to an immutable tuple of exact strings
        if sn is None: return None
        if type(sn) not in (list, tuple) or any(not (type(x) is str and x) and not (type(x) is dict and set(x) == self._SNAP_KEYS and all(type(v) is str and v for v in x.values())) for x in sn): _hold("CONSUMER_DELIVERY_APPROVED_SNAPSHOT_MALFORMED_HELD")
        return tuple(x if type(x) is str else tuple(sorted(x.items())) for x in sn)      # R120 (item 7): immutable; a BARE ref string is insufficient for an independent credit, only an entry bound to ref + stage + request + the delivery digest is
    def request(self, side, request_id, ids, *, effective_version, schedule, dispatch_id=None, authorised_extra=None):
        if side not in ("FW", "ML") or type(request_id) is not str or not request_id or request_id in self._req: _hold("CONSUMER_REQUEST_IDENTITY_HELD", str(request_id))
        if type(ids) not in (list, tuple) or any(type(i) is not str for i in ids): _hold("CONSUMER_REQUEST_VARIABLE_UNKNOWN_HELD", request_id)
        if dispatch_id is not None and not _plain_id(dispatch_id): _hold("CONSUMER_REQUEST_DISPATCH_ID_MALFORMED_HELD", request_id)      # R115 (item 4): the ledger OWNS and validates the dispatch id on the request AND on replay
        if self.strict and dispatch_id is None: _hold("CONSUMER_REQUEST_DISPATCH_ID_REQUIRED_HELD", request_id)
        if dispatch_id is not None and dispatch_id in self._dids: _hold("CONSUMER_REQUEST_DISPATCH_ID_REUSED_HELD", request_id + ":" + dispatch_id)
        ids = tuple(ids); known = {r["variable_definition_id"] for r in self.pkg["features"]}
        if len(set(ids)) != len(ids) or any(i not in known for i in ids): _hold("CONSUMER_REQUEST_VARIABLE_UNKNOWN_HELD", request_id)
        if type(effective_version) is not str or not effective_version or type(schedule) is not str or not schedule: _hold("CONSUMER_REQUEST_VERSION_OR_SCHEDULE_MISSING_HELD", request_id)
        declared = self.pkg["requested"].get(side); declared = () if declared is None else tuple(declared); extra = tuple(i for i in ids if i not in declared)
        ae = {} if authorised_extra is None else authorised_extra
        if type(ae) is not dict or any(type(k) is not str or not _plain_id(v) for k, v in ae.items()) or set(ae) - set(extra): _hold("CONSUMER_REQUEST_EXTRA_AUTHORITY_MALFORMED_HELD", request_id)
        if set(extra) - set(ae): _hold("CONSUMER_REQUEST_OUTSIDE_THE_DECLARED_DEMAND_HELD", request_id + ":" + ",".join(sorted(set(extra) - set(ae))))      # an extra variable needs its OWN separate binding; the side's declared demand never widens by a request
        ob = (self.pkg.get("obligations") or {}).get(side)
        if ob is not None and any(i not in ids for i in ob): _hold("CONSUMER_REQUEST_OMITS_REQUIRED_HELD", request_id + ":" + ",".join(i for i in ob if i not in ids))      # R124: a request is never a silent shrink of the effective manifest's obligations
        if dispatch_id is not None: self._dids[dispatch_id] = request_id
        self._req[request_id] = {"side": side, "ids": ids, "effective_version": effective_version, "schedule": schedule, "dispatch_id": dispatch_id, "extra": dict(ae)}; self._log.append(("request", side, request_id, ids, effective_version, schedule, dispatch_id, dict(ae))); return request_id
    def evidence(self, request_id, kind, ids=None, *, binding=None, receipt_ref=None, recorded_delivery=None, _replaying=False, _recorded=None):
        if request_id not in self._req or kind not in self.ORDER: _hold("CONSUMER_EVIDENCE_UNBOUND_HELD", str(request_id))
        r = self._req[request_id]
        if ids is not None and (type(ids) not in (list, tuple) or any(type(i) is not str for i in ids)): _hold("CONSUMER_EVIDENCE_MALFORMED_HELD", request_id)
        ids = tuple(r["ids"] if ids is None else ids); issued = {x["variable_definition_id"] for x in self.pkg["features"] if x["status"] == "ISSUED"}
        if len(set(ids)) != len(ids): _hold("CONSUMER_EVIDENCE_DUPLICATE_VARIABLE_HELD", request_id)
        if any(i not in r["ids"] or i not in issued for i in ids): _hold("CONSUMER_EVIDENCE_OUTSIDE_THE_ISSUED_REQUEST_HELD", request_id)
        want = {"dispatch_id": r["dispatch_id"], "effective_version": r["effective_version"], "side": r["side"], "cutoff": self.pkg["cutoff"]}
        import copy; binding = copy.deepcopy(binding)      # R110: the ledger OWNS its copy; a caller that later edits the binding dict cannot change the stored log
        if self.strict:
            if not _exact(binding, want) or r["dispatch_id"] is None: _hold("CONSUMER_EVIDENCE_BINDING_DIFFERS_HELD", request_id + ":" + kind)
            if kind != "dispatched" and (type(receipt_ref) is not str or not receipt_ref): _hold("CONSUMER_EVIDENCE_RECEIPT_REF_MISSING_HELD", request_id + ":" + kind)
        elif binding is not None and not _exact(binding, want): _hold("CONSUMER_EVIDENCE_BINDING_DIFFERS_HELD", request_id + ":" + kind)
        prev = self.ORDER[self.ORDER.index(kind) - 1] if kind != "dispatched" else None      # R118 (item 7): ORDER and conflict are decided BEFORE any verifier callback; a MISSING predecessor is out of order (it was read as the empty set, so an empty `ids` jumped the order)
        if prev is not None and ((request_id, prev) not in self._ev or not set(ids) <= set(self._ev[(request_id, prev)])): _hold("CONSUMER_EVIDENCE_OUT_OF_ORDER_HELD", request_id + ":" + kind)
        if (request_id, kind) in self._ev and not (self._ev[(request_id, kind)] == ids and self._ev.get(("ref", request_id, kind)) == receipt_ref): _hold("CONSUMER_EVIDENCE_CONFLICT_HELD", request_id + ":" + kind)
        if self.strict and self._rv is not None and kind != "dispatched" and self._rv(request_id, kind, receipt_ref, dict(want), ids) is not True: _hold("CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD", request_id + ":" + kind)
        dbind = None; snap0 = None; bound_entry = None
        if self.strict and self._dv is not None and kind != "dispatched":      # R114 (15): a verifier that sees the WHOLE delivery (package digest, value ids, schedule, dispatch, recipient, delivery id); the V1 verifier below sees only (rid, kind, ref, want, ids) and so can never prove a delivery
            dbind = self._dbind(request_id, want, ids); snap0 = self._authorise_dv()      # R116: approval re-checked before EVERY verification
            bound_entry = None if snap0 is None else self._entry(receipt_ref, kind, request_id, dbind)      # R120 (item 7): what the independent approval must have bound for THIS delivery
            if snap0 is not None and receipt_ref not in snap0 and bound_entry not in snap0: _hold("CONSUMER_EVIDENCE_RECEIPT_NOT_IN_THE_APPROVED_SNAPSHOT_HELD", request_id + ":" + kind)
            if snap0 is not None: self._predecessors_current(request_id, kind, want, snap0)      # R122 (item 9): every earlier INDEPENDENTLY credited stage is re-proved against the CURRENT approved snapshot BEFORE this stage has any effect
            if _replaying and type(recorded_delivery) is not str: _hold("CONSUMER_REPLAY_DELIVERY_BINDING_MISSING_HELD", request_id + ":" + kind)      # R116: a replayed delivery-verified entry MUST carry the recorded delivery digest; absence never skips the comparison
            if recorded_delivery is not None and recorded_delivery != _h("DBIND", dbind): _hold("CONSUMER_REPLAY_DELIVERY_BINDING_DIFFERS_HELD", request_id + ":" + kind)      # R115: the delivery binding recomputed from the package + request must be the one recorded when the verifier proved it
            ok_dv = self._dv(request_id, kind, receipt_ref, dbind, ids); self._authorise_dv_unchanged(); snap1 = self._authorise_dv()      # R118 (item 7): the identity (code AND declared settings) approved at construction must be the one that decided: an allow-set changed INSIDE the callback is a hold, never an accepted proof
            if snap1 != snap0: _hold("CONSUMER_DELIVERY_APPROVED_SNAPSHOT_CHANGED_DURING_THE_CALLBACK_HELD", request_id + ":" + kind)      # R119: the independent approver must answer the identical snapshot after the callback
            if ok_dv is not True: _hold("CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD", request_id + ":" + kind + ":DELIVERY")
        verified = self.strict and self._rv is not None and kind != "dispatched"      # R110: the receipt is verified by the SUPPLIED independent port against the exact binding and ids; a ref string alone is not evidence
        key = (request_id, kind)
        if key in self._ev:
            if self._ev[key] == ids and self._ev.get(("ref",) + key) == receipt_ref: return      # exact repeat: idempotent, nothing written
            _hold("CONSUMER_EVIDENCE_CONFLICT_HELD", request_id + ":" + kind)      # write-once: a different or EMPTY overwrite is a held conflict, no mutation
        if receipt_ref is not None:
            if receipt_ref in self._rcpt: _hold("CONSUMER_EVIDENCE_RECEIPT_REUSED_HELD", request_id + ":" + kind)
            self._rcpt.add(receipt_ref)
        ddig = None if dbind is None else _h("DBIND", dbind)
        if dbind is not None and bound_entry is not None and bound_entry in snap0: self._ver.add(key)      # R120 (item 7): an INDEPENDENT credit needs an approved immutable snapshot entry bound to this exact delivery; no snapshot (or a bare ref list) records the evidence as before but earns no independent credit and is never upgraded
        elif dbind is not None: self._nosnap.add(key)
        elif verified: self._ver1.add(key)      # R114 (15): V1 only: counted, but never as a verified DELIVERY
        self._ev[key] = ids; self._ev[("ref",) + key] = receipt_ref
        if key in self._ver and _recorded not in (None, "INDEPENDENT"): self._ver.discard(key); self._nosnap.add(key)      # R122 (item 9): a saved claim is NEVER promoted: a replay credits independently only what the export recorded as independently credited
        cls = "INDEPENDENT" if key in self._ver else ("NOSNAP" if key in self._nosnap else ("V1" if key in self._ver1 else "CLAIMED"))
        self._log.append(("evidence", request_id, kind, ids, binding, receipt_ref, ddig, cls))
    def _audit(self):
        """R117 (item 9): the log is in COMPLETE TYPED BIJECTION with the live state: every request and every evidence key appears exactly once, with exactly the live fields (typed), and nothing else. Used before export and after replay (a legitimate partial history is a bijection with a smaller state)."""
        reqs = set(); evs = set()
        for e in self._log:
            if type(e) is not tuple or not e: _hold("CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", "shape")
            if e[0] == "request":
                r = self._req.get(e[2])
                if r is None or e[2] in reqs or len(e) != 8 or not _exact(e[1:], (r["side"], e[2], tuple(r["ids"]), r["effective_version"], r["schedule"], r["dispatch_id"], dict(r["extra"]))): _hold("CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", "request:" + str(e[2:3]))
                reqs.add(e[2])
            else:
                k = (e[1], e[2]) if len(e) == 8 else None; r = self._req.get(e[1]) if k else None
                if r is None or k in evs or k not in self._ev or e[1] not in reqs: _hold("CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", "evidence:" + str(e[1:3]))
                want = {"dispatch_id": r["dispatch_id"], "effective_version": r["effective_version"], "side": r["side"], "cutoff": self.pkg["cutoff"]}
                ddig = _h("DBIND", self._dbind(e[1], want, e[3])) if self.strict and self._dv is not None and e[2] != "dispatched" else None
                if not _exact(e[3], tuple(self._ev[k])) or not _exact(e[5], self._ev.get(("ref",) + k)) or not _exact(e[6], ddig) or e[7] != ("INDEPENDENT" if k in self._ver else ("NOSNAP" if k in self._nosnap else ("V1" if k in self._ver1 else "CLAIMED"))) or (self.strict and not _exact(e[4], want)): _hold("CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", "evidence:" + str(e[1:3]))
                evs.add(k)
        if reqs != set(self._req) or evs != {k for k in self._ev if len(k) == 2}: _hold("CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", "population")
    def export(self):
        import copy; return copy.deepcopy(tuple(self._log))      # R110: an immutable-by-copy view
    def package_digest(self): return _h("PKG", self.pkg)
    def export_bound(self):
        """R110: the log BOUND to the exact package (digest), its value ids, the strict flag and the verifier presence; `replay(strict=True)` accepts ONLY this form."""
        import copy; self._authorise_dv(); self._audit()
        out = {"format": "CONSUMER_LEDGER_BOUND_V1", "package_digest": self.package_digest(), "value_ids": tuple(sorted(r["variable_definition_id"] for r in self.pkg["features"])), "cutoff": self.pkg["cutoff"], "downstream_ref": self.pkg["downstream_ref"], "strict": self.strict, "verifier": self._vid, "verifier_fp": _fp(self._rv), "delivery_verifier": self._dvid, "delivery_verifier_fp": self._dvfp, "delivery_verifier_version": self._dvver, "values": tuple(sorted((r["variable_definition_id"], r.get("value_id"), r.get("parents_digest")) for r in self.pkg["features"])), "log": copy.deepcopy(tuple(self._log)), "log_digest": _h("LOG", tuple(self._log))}
        out["seal"] = _h("SEAL", out["package_digest"], out["values"], out["log_digest"], out["verifier"], out["verifier_fp"], out["delivery_verifier"], out["delivery_verifier_fp"], out["delivery_verifier_version"], out["cutoff"], out["downstream_ref"], out["strict"]); return out      # R112: ONE seal over the package, values, log AND the verifier id: an edited export (verifier set to None, a value or the log changed) no longer matches its own seal
    @classmethod
    def replay(cls, pkg, log, *, strict=False, receipt_verify=None, verifier_id=None, verifier_authority=None, delivery_verify=None, delivery_verifier_id=None, delivery_verifier_version=None, delivery_verifier_authority=None):
        if strict:
            b = log
            if type(b) is not dict or b.get("format") != "CONSUMER_LEDGER_BOUND_V1" or b.get("strict") is not True: _hold("CONSUMER_REPLAY_UNBOUND_HELD")      # a bare / non-strict log is never replayed as strict evidence
            probe = cls(pkg, strict=True)
            if b.get("package_digest") != probe.package_digest() or not _exact(b.get("value_ids"), tuple(sorted(r["variable_definition_id"] for r in probe.pkg["features"]))) or not _exact(b.get("cutoff"), probe.pkg["cutoff"]) or not _exact(b.get("downstream_ref"), probe.pkg["downstream_ref"]): _hold("CONSUMER_REPLAY_PACKAGE_DIFFERS_HELD")      # R118 (item 7): typed (a resealed outer cutoff int -> the equal float survived `!=`)
            if type(b.get("log")) is not tuple or b.get("log_digest") != _h("LOG", b["log"]): _hold("CONSUMER_REPLAY_LOG_DIGEST_DIFFERS_HELD")
            if b.get("seal") != _h("SEAL", b.get("package_digest"), b.get("values"), b.get("log_digest"), b.get("verifier"), b.get("verifier_fp"), b.get("delivery_verifier"), b.get("delivery_verifier_fp"), b.get("delivery_verifier_version"), b.get("cutoff"), b.get("downstream_ref"), b.get("strict")): _hold("CONSUMER_REPLAY_SEAL_DIFFERS_HELD")      # R112
            if b.get("verifier") != verifier_id: _hold("CONSUMER_REPLAY_VERIFIER_DIFFERS_OR_MISSING_HELD")
            if b.get("verifier_fp") != _fp(receipt_verify): _hold("CONSUMER_REPLAY_VERIFIER_CODE_DIFFERS_HELD")      # R112: the verifier CALLABLE replayed must have the code identity recorded at export (a substitute accepting function labelled V1 is held). LIMIT (OPEN): closure values are not part of the fingerprint; an independent authority record for the verifier is still needed
            if b.get("delivery_verifier") != delivery_verifier_id or b.get("delivery_verifier_version") != delivery_verifier_version or b.get("delivery_verifier_fp") != (None if delivery_verify is None else _dv_identity(delivery_verify)): _hold("CONSUMER_REPLAY_DELIVERY_VERIFIER_DIFFERS_OR_NOT_IN_THE_EXPORT_HELD")      # R115 (item 4): the export records whether a delivery verifier proved it and WHICH (id, version, code); a replay may neither add one to an export that had none (that would upgrade V1-only evidence) nor substitute another (always-True) one
            if delivery_verifier_authority is not None or delivery_verify is not None:
                if not callable(delivery_verifier_authority): _hold("CONSUMER_REPLAY_DELIVERY_VERIFIER_AUTHORITY_REQUIRED_HELD")      # R115: a replay that re-runs a delivery verifier needs its INDEPENDENT versioned approval
                a = delivery_verifier_authority(delivery_verifier_id)
                if type(a) is not dict or a.get("status") != "APPROVED" or a.get("verifier") != delivery_verifier_id or a.get("version") != delivery_verifier_version or a.get("fp") != b.get("delivery_verifier_fp"): _hold("CONSUMER_REPLAY_DELIVERY_VERIFIER_NOT_APPROVED_HELD", str((a or {}).get("status") if type(a) is dict else None))
            if verifier_authority is not None:      # R114 (14): an INDEPENDENT approval of the verifier version/policy, never code alone; changed, missing or revoked approval is held
                if not callable(verifier_authority): _hold("CONSUMER_REPLAY_VERIFIER_AUTHORITY_MALFORMED_HELD")
                a = verifier_authority(verifier_id)
                if type(a) is not dict or a.get("status") != "APPROVED" or a.get("verifier") != verifier_id or a.get("fp") != b.get("verifier_fp"): _hold("CONSUMER_REPLAY_VERIFIER_NOT_APPROVED_HELD", str((a or {}).get("status") if type(a) is dict else None))
            if b.get("values") != tuple(sorted((r["variable_definition_id"], r.get("value_id"), r.get("parents_digest")) for r in probe.pkg["features"])): _hold("CONSUMER_REPLAY_PACKAGE_DIFFERS_HELD")
            log = b["log"]
        l = cls(pkg, strict=strict, receipt_verify=receipt_verify, verifier_id=verifier_id, delivery_verify=delivery_verify, delivery_verifier_id=delivery_verifier_id, delivery_verifier_version=delivery_verifier_version, delivery_verifier_authority=delivery_verifier_authority)
        for e in (log if not strict else b["log"]):
            if type(e) is not tuple or not e or e[0] not in ("request", "evidence"): _hold("CONSUMER_REPLAY_LOG_ENTRY_MALFORMED_HELD")      # R116: every entry has the exact shape; a shortened entry can no longer skip a comparison
            if e[0] == "request":
                if len(e) != 8: _hold("CONSUMER_REPLAY_LOG_ENTRY_MALFORMED_HELD", "request")
                l.request(e[1], e[2], e[3], effective_version=e[4], schedule=e[5], dispatch_id=e[6], authorised_extra=e[7])
            else:
                if len(e) not in ((8,) if strict else (6, 7, 8)) or (len(e) >= 7 and e[6] is not None and not (type(e[6]) is str and len(e[6]) == 64)) or (len(e) == 8 and e[7] not in ("INDEPENDENT", "NOSNAP", "V1", "CLAIMED")): _hold("CONSUMER_REPLAY_LOG_ENTRY_MALFORMED_HELD", "evidence")
                l.evidence(e[1], e[2], e[3], binding=e[4], receipt_ref=e[5], recorded_delivery=(e[6] if len(e) >= 7 else None), _replaying=bool(strict), _recorded=(e[7] if len(e) == 8 else "UNRECORDED"))
                if strict and (e[6] is None) != (delivery_verify is None or e[2] == "dispatched"): _hold("CONSUMER_REPLAY_DELIVERY_BINDING_MISSING_HELD", str(e[1]) + ":" + str(e[2]))      # R116: delivery digest present on every non-dispatch entry exactly when a delivery verifier proved the export
        l._audit()
        if strict and not _exact(tuple(l._log), tuple(b["log"])): _hold("CONSUMER_REPLAY_LOG_NOT_THE_REPLAYED_STATE_HELD")      # R117: replay re-exports exactly what was imported
        return l
    @staticmethod
    def _entry(ref, kind, request_id, dbind): return tuple(sorted({"ref": ref, "stage": kind, "request_id": request_id, "delivery_digest": _h("DBIND", dbind)}.items()))      # R120 (item 7): the immutable shape an independent approver binds
    def approved_entry(self, request_id, kind, ref, binding, ids=None):
        """What an approver binds for ONE delivery (a dict for the approval record): ref + stage + request + the digest of the package/ids/version/schedule/cutoff/dispatch/side of this exact delivery."""
        return dict(self._entry(ref, kind, request_id, self._dbind(request_id, dict(binding), ids)))
    def _dbind(self, request_id, want, ids=None):
        """R115 (item 4): what the independent delivery verifier is shown and what the export records: the package, the REQUESTED value ids with their real value ids, parents, version, units / price, intervals, cutoff (time), the dispatch / recipient / schedule (cadence), the EXACT extra grants and the verifier's own identity and version"""
        r = self._req[request_id]; rows = {x["variable_definition_id"]: x for x in self.pkg["features"]}; sid = tuple(r["ids"] if ids is None else ids)      # R122 (item 9): the ORDERED actual stage ids of THIS stage are part of the binding (a changed subset or order is another delivery)
        vals = tuple((i, rows[i].get("value_id"), rows[i].get("parents_digest"), rows[i]["version"], rows[i]["units"], rows[i]["input_interval"], rows[i]["output_interval"], rows[i]["lookback"], rows[i]["formula"], repr(rows[i].get("value")), rows[i]["cutoff"], rows[i]["raw_parent_ref"]) for i in r["ids"])
        return dict(want, delivery_id=self._delivery_id(request_id), package_digest=self.package_digest(), requested=tuple(r["ids"]), value_ids=tuple(sorted(x["variable_definition_id"] for x in self.pkg["features"])), schedule=r["schedule"], authorised_extra=tuple(sorted(r["extra"].items())), values=vals, snapshots=tuple(sorted((k, v["snapshot_id"]) for k, v in self.pkg["snapshots"].items())), delivery_verifier=self._dvid, delivery_verifier_version=self._dvver, stage_ids=sid, stage_outcome=tuple((i, rows[i]["status"]) for i in sid), stage_revisions=tuple((i, rows[i]["version"], rows[i].get("value_id")) for i in sid))
    def _bound_now(self, request_id, kind):
        r = self._req[request_id]; want = {"dispatch_id": r["dispatch_id"], "effective_version": r["effective_version"], "side": r["side"], "cutoff": self.pkg["cutoff"]}
        return self._entry(self._ev.get(("ref", request_id, kind)), kind, request_id, self._dbind(request_id, want, self._ev[(request_id, kind)]))
    def _predecessors_current(self, request_id, kind, want, snap):
        for prev in self.ORDER[:self.ORDER.index(kind)]:
            if (request_id, prev) in self._ver and self._bound_now(request_id, prev) not in snap: _hold("CONSUMER_PREDECESSOR_APPROVAL_NOT_CURRENT_HELD", request_id + ":" + prev + ":BEFORE:" + kind)
    def _current_ver(self, request_id):
        """R122 (item 9): the independently credited stages whose bound entry is STILL in the current approved snapshot; an approval that was withdrawn, changed or is unavailable is no current credit"""
        keys = {k for k in self._ver if k[0] == request_id}
        if not keys: return set()
        try: snap = self._authorise_dv()
        except Refusal: return set()
        if snap is None: return set()
        return {k for k in keys if self._bound_now(request_id, k[1]) in snap}
    def _counts(self, request_id):
        cur = self._current_ver(request_id)
        g = lambda k: self._ev.get((request_id, k)); c = {"INDEPENDENTLY_VERIFIED": 0, "V1_VERIFIED_UNBOUND_TO_THE_DELIVERY": 0, "CLAIMED_ONLY": 0, "DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT": 0}      # R116: claimed and verified are counted separately; a claim never counts as verified
        for k in self.ORDER:
            if g(k) is None: continue
            c["INDEPENDENTLY_VERIFIED" if (request_id, k) in cur else ("DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT" if (request_id, k) in self._nosnap or (request_id, k) in self._ver else ("V1_VERIFIED_UNBOUND_TO_THE_DELIVERY" if (request_id, k) in self._ver1 else "CLAIMED_ONLY"))] += 1
        return c
    def _delivery_id(self, request_id):
        r = self._req[request_id]; return _h("DELIVERY", self.pkg["digest"], request_id, r["side"], r["effective_version"], r["schedule"], r["dispatch_id"], tuple(r["ids"]), tuple(sorted(r["extra"].items())))      # R114 (15); R115: the exact extra grants too: the REQUESTED ids are part of the delivery identity (H1_LAST and MN1_MEAN12 under one package/side/rid/dispatch/version/schedule are two deliveries)
    def account_by_id(self, request_id):
        """R124: per requested id: requested / issued / dispatched / received / used and, when it is not issued, why (missing, held, late or excluded) - nothing is merged into counts. Ids the side's obligations name but the request does not carry are listed too (`requested` False)."""
        r = self._req[request_id]; rows = {x["variable_definition_id"]: x for x in self.pkg["features"]}; ob = (self.pkg.get("obligations") or {}).get(r["side"], ()); out = []
        for i in tuple(r["ids"]) + tuple(x for x in ob if x not in r["ids"]):
            x = rows.get(i); st = None if x is None else x["status"]; rs = () if x is None else tuple(x["reasons"])
            state = "UNKNOWN" if x is None else ("ISSUED" if st == "ISSUED" else ("EXCLUDED" if st == "EXCLUDED_OPTIONAL" else ("LATE" if any(z.startswith("INPUT_CLOSES_MISSING") for z in rs) else "MISSING")))
            out.append({"id": i, "requested": i in r["ids"], "required": i in ob, "state": state, "reasons": rs, **{k: (None if self._ev.get((request_id, k)) is None else i in self._ev.get((request_id, k))) for k in self.ORDER}})
        return out
    def account(self, request_id):
        r = self._req[request_id]; issued = tuple(i for i in r["ids"] if any(x["variable_definition_id"] == i and x["status"] == "ISSUED" for x in self.pkg["features"]))
        excl = tuple((x["variable_definition_id"], tuple(x["reasons"])) for x in self.pkg["features"] if x["variable_definition_id"] in r["ids"] and x["status"] != "ISSUED")
        g = lambda k: self._ev.get((request_id, k))
        return {"request_id": request_id, "side": r["side"], "requested": r["ids"], "issued": issued, "dispatched": g("dispatched"), "acknowledged": g("acknowledged"), "received": g("received"), "used": g("used"), "excluded": excl, "effective_version": r["effective_version"], "schedule": r["schedule"], "package_ref": self.pkg["downstream_ref"], "delivery_id": self._delivery_id(request_id), "counts": self._counts(request_id), "basis": {k: ("INDEPENDENTLY_VERIFIED:" + str(self._dvid) if (request_id, k) in self._ver else ("DELIVERY_VERIFIED_NO_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT:" + str(self._dvid) if (request_id, k) in self._nosnap else ("V1_VERIFIED_UNBOUND_TO_THE_DELIVERY:" + str(self._vid) if (request_id, k) in self._ver1 else "CLAIMED_ONLY"))) for k in self.ORDER if g(k) is not None}}      # R113 (3): a claimed use is never shown as a verified one; only a receipt that passed the supplied independent verifier (by id) is VERIFIED; the dispatch has no receipt and is always CLAIMED
