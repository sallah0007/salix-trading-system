"""R132 item 1 (SIM; CODER_AUTHORED; SYNTHETIC; `qualified` False; NOT a calendar, NOT a broker rule, NOT an appointed source): an append-only, effective-dated, versioned registry of source TIMING settings.
Every rule is CONFIGURATION supplied by Manager/Source with an evidence reference; this module invents no offset, no holiday and no session. Nothing is guessed: an unknown scope, an uncovered instant, an overlap, a gap, a skipped or repeated local time is a typed hold.
Four SEPARATE kinds of revision (one registry, never mixed): CONVERSION (wall label -> UTC), SESSION_CALENDAR (opaque, typed, source-owned day/holiday/short-day records), BAR_CLOSE (ordered UTC closes) and DELIVERY_SCHEDULE (ordered UTC delivery instants).
A revision is IMMUTABLE and hash-chained: {rev_id, kind, scope, entries [start,end) in UTC epoch seconds, evidence_ref, recorded_at (knowledge time), supersedes, reason, prev_digest, digest}. Nothing is edited: a correction or a rollback is a NEW revision that names what it supersedes; `as_known_at` replays what was known then, `None` replays the corrected record. Resolution is by the EVENT instant, never by arrival order, so a late old record uses the rule that applied to it.
The switch boundary of every entry is an independently resolvable UTC instant (never a local label), so a skipped or repeated local hour is detected from the boundary, not from the label under test."""
import datetime, hashlib, json
from ..errors import Refusal
KINDS = ("CONVERSION", "SESSION_CALENDAR", "BAR_CLOSE", "DELIVERY_SCHEDULE")
LABELS = ("BROKER_WALL", "UTC_ALREADY", "DISPLAY")
SCOPE_KEYS = ("provider", "server", "api", "dataset", "precision", "group")
def _hold(code, why=""): raise Refusal(str(why), code="SIM_TIMING_" + code)
def _int(v): return type(v) is int and not isinstance(v, bool)
def _txt(v): return type(v) is str and bool(v.strip()) and v == v.strip()
def _digest(o): return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
_FMT = "%Y-%m-%dT%H:%M:%S"
def parse_wall(s):
    """A wall label is EXACTLY 'YYYY-MM-DDTHH:MM:SS' (no zone, no space, no fraction): the raw bytes stay with the caller; this returns the naive seconds count (as if UTC) or holds."""
    if type(s) is not str or len(s) != 19: _hold("WALL_LABEL_MALFORMED_HELD", s)
    try: d = datetime.datetime.strptime(s, _FMT)
    except ValueError: _hold("WALL_LABEL_MALFORMED_HELD", s)
    if d.strftime(_FMT) != s: _hold("WALL_LABEL_MALFORMED_HELD", s)
    return int((d - datetime.datetime(1970, 1, 1)).total_seconds())
def parse_utc(s):
    if type(s) is not str or not s.endswith("Z"): _hold("UTC_LABEL_MALFORMED_HELD", s)
    return parse_wall(s[:-1])
def fmt_utc(sec): return (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=sec)).strftime(_FMT) + "Z"
def _scope(sc):
    if type(sc) is not dict or not sc or set(sc) - set(SCOPE_KEYS) or not all(_txt(v) for v in sc.values()): _hold("SCOPE_MALFORMED_HELD", sc)
    if not ({"provider", "server", "api", "dataset"} & set(sc)): _hold("SCOPE_HAS_NO_SOURCE_IDENTITY_HELD", sorted(sc))     # a rule scoped by symbol alone would apply to every source
    return dict(sc)
def _entries(kind, es):
    if type(es) not in (tuple, list) or not es: _hold("ENTRIES_MALFORMED_HELD", kind)
    out = []
    for e in es:
        if type(e) is not dict or not _int(e.get("start")) or not _int(e.get("end")) or e["start"] >= e["end"]: _hold("ENTRY_MALFORMED_HELD", e)
        if kind == "CONVERSION":
            if set(e) != {"start", "end", "offset_s", "label"} or not _int(e["offset_s"]) or abs(e["offset_s"]) > 18 * 3600 or e["label"] not in LABELS or (e["label"] == "UTC_ALREADY" and e["offset_s"] != 0): _hold("CONVERSION_ENTRY_MALFORMED_HELD", e)
        elif kind in ("BAR_CLOSE", "DELIVERY_SCHEDULE"):
            c = e.get("instants")
            if set(e) != {"start", "end", "instants"} or type(c) not in (tuple, list) or not c or not all(_int(x) for x in c) or list(c) != sorted(set(c)) or c[0] < e["start"] or c[-1] >= e["end"]: _hold("SCHEDULE_ENTRY_MALFORMED_HELD", e)
        else:
            if set(e) != {"start", "end", "record"} or type(e["record"]) is not dict or not e["record"]: _hold("CALENDAR_ENTRY_MALFORMED_HELD", e)
        out.append(json.loads(json.dumps(e, sort_keys=True)))
    out.sort(key=lambda x: x["start"])
    for a, b in zip(out, out[1:]):
        if b["start"] < a["end"]: _hold("ENTRIES_OVERLAP_HELD", (a["start"], b["start"]))
    return out
class Registry:
    """Append-only. `append` is the ONLY writer; every returned revision is a deep copy."""
    def __init__(self): self._r = []; self._ix = {}
    def revisions(self): return json.loads(json.dumps(self._r))
    def head_digest(self): return self._r[-1]["digest"] if self._r else "0" * 64
    def _build(self, kind, scope, entries, evidence_ref, recorded_at, supersedes, reason):
        if kind not in KINDS: _hold("KIND_UNKNOWN_HELD", kind)
        if not _txt(evidence_ref): _hold("EVIDENCE_REFERENCE_MISSING_HELD", kind)
        if not _int(recorded_at) or (self._r and recorded_at < self._r[-1]["recorded_at"]): _hold("RECORDED_TIME_NOT_MONOTONE_HELD", recorded_at)
        if supersedes is not None and supersedes not in self._ix: _hold("SUPERSEDES_UNKNOWN_HELD", supersedes)
        if supersedes is not None and (self._r[self._ix[supersedes]]["kind"] != kind or self._r[self._ix[supersedes]]["scope"] != _scope(scope)): _hold("SUPERSEDES_OTHER_SCOPE_OR_KIND_HELD", supersedes)
        if supersedes is None and any(r["kind"] == kind and r["scope"] == scope for r in self._r): _hold("SCOPE_ALREADY_HAS_A_RULE_USE_SUPERSEDES_HELD", scope)
        if supersedes is not None and not _txt(reason): _hold("CORRECTION_REASON_MISSING_HELD", supersedes)
        if supersedes is not None and any(r["supersedes"] == supersedes for r in self._r): _hold("SUPERSEDES_ALREADY_SUPERSEDED_HELD", supersedes)
        body = {"kind": kind, "scope": _scope(scope), "entries": _entries(kind, entries), "evidence_ref": evidence_ref, "recorded_at": recorded_at, "supersedes": supersedes, "reason": reason, "prev_digest": self.head_digest()}
        body["rev_id"] = "TR-%04d-%s" % (len(self._r) + 1, _digest(body)[:12]); body["digest"] = _digest(body); return body
    def preview(self, kind, scope, entries, evidence_ref, recorded_at, supersedes=None, reason=None):
        """What `append` WOULD record, and the exact UTC ranges whose resolved rule differs from the one in force now. Writes nothing."""
        b = self._build(kind, scope, entries, evidence_ref, recorded_at, supersedes, reason)
        old = self._r[self._ix[supersedes]]["entries"] if supersedes is not None else []
        return {"revision": b, "diff": diff_entries(old, b["entries"])}
    def append(self, kind, scope, entries, evidence_ref, recorded_at, supersedes=None, reason=None):
        b = self._build(kind, scope, entries, evidence_ref, recorded_at, supersedes, reason)
        self._ix[b["rev_id"]] = len(self._r); self._r.append(b); return json.loads(json.dumps(b))
    def rollback(self, rev_id, evidence_ref, recorded_at, reason):
        """Rollback is a NEW revision that restores the entries of the revision it names (which must be the one before the current head of that scope); nothing is deleted."""
        if rev_id not in self._ix: _hold("SUPERSEDES_UNKNOWN_HELD", rev_id)
        t = self._r[self._ix[rev_id]]; cur = self._head_of(t["kind"], t["scope"])
        if cur is None or cur["rev_id"] == rev_id: _hold("ROLLBACK_TARGET_IS_THE_CURRENT_REVISION_HELD", rev_id)
        return self.append(t["kind"], t["scope"], t["entries"], evidence_ref, recorded_at, supersedes=cur["rev_id"], reason=reason)
    def _head_of(self, kind, scope, as_known_at=None):
        h = [r for r in self._r if r["kind"] == kind and r["scope"] == scope and (as_known_at is None or r["recorded_at"] <= as_known_at)]
        return h[-1] if h else None
    def verify_chain(self):
        prev = "0" * 64
        for r in self._r:
            b = {k: v for k, v in r.items() if k not in ("rev_id", "digest")}
            if r["prev_digest"] != prev or r["rev_id"] != "TR-%04d-%s" % (self._r.index(r) + 1, _digest(b)[:12]) or r["digest"] != _digest({**b, "rev_id": r["rev_id"]}): _hold("CHAIN_BROKEN_HELD", r["rev_id"])
            prev = r["digest"]
        return prev
    def resolve(self, kind, scope, instant, as_known_at=None):
        """The ONE entry in force at the UTC `instant` for the source scope, as known at `as_known_at` (None: the corrected record). Exact-scope match on every supplied dimension; when several scopes match the query the MOST SPECIFIC wins only if it is strictly more specific than every other, else a hold. Returns (revision, entry_index)."""
        if not _int(instant): _hold("INSTANT_MALFORMED_HELD", instant)
        q = _scope(scope); c = []
        for r in self._r:
            if r["kind"] != kind or any(q.get(k) != v for k, v in r["scope"].items()): continue
            h = self._head_of(kind, r["scope"], as_known_at)
            if h is not None and h["rev_id"] == r["rev_id"]: c.append(r)
        if not c: _hold("SCOPE_UNKNOWN_HELD", q)
        n = max(len(r["scope"]) for r in c); top = [r for r in c if len(r["scope"]) == n]
        if len(top) != 1: _hold("SCOPE_AMBIGUOUS_HELD", [r["rev_id"] for r in top])
        r = top[0]; hit = [i for i, e in enumerate(r["entries"]) if e["start"] <= instant < e["end"]]
        if not hit: _hold("INSTANT_NOT_COVERED_HELD", (r["rev_id"], instant))
        return json.loads(json.dumps(r)), hit[0]
    def wall_to_utc(self, scope, wall, utc_claimed=None, as_known_at=None, kind="CONVERSION"):
        """Wall label -> UTC from the rule alone. The label is tried against EVERY entry: an entry accepts it only when the UTC it implies lies inside that entry's own [start,end). Zero accepting entries = a SKIPPED local time, two = a REPEATED local time: both are holds unless the independently claimed UTC instant selects exactly one of the accepted candidates."""
        if kind != "CONVERSION": _hold("WALL_CONVERSION_IS_CONVERSION_ONLY_HELD", kind)
        w = parse_wall(wall); q = _scope(scope)
        if not any(r["kind"] == kind and not any(q.get(k) != v for k, v in r["scope"].items()) for r in self._r): _hold("SCOPE_UNKNOWN_HELD", q)
        seen = {}
        for e in self._r:
            if e["kind"] != kind or any(q.get(k) != v for k, v in e["scope"].items()): continue
            for ent in e["entries"]:
                u = w - ent["offset_s"]
                if ent["start"] <= u < ent["end"] and ent["label"] == "DISPLAY": _hold("DISPLAY_ZONE_IS_NOT_A_SOURCE_TIME_HELD", wall)
                if ent["start"] <= u < ent["end"] and ent["label"] in ("BROKER_WALL", "UTC_ALREADY"): seen.setdefault(u, None)
        cands = []
        # candidates are resolved through `resolve`, so the scope, the knowledge time and the head rule all apply
        for u in sorted(seen):
            try: rev, ix = self.resolve(kind, q, u, as_known_at)
            except Refusal as x:
                if x.code == "SIM_TIMING_INSTANT_NOT_COVERED_HELD": continue      # that entry's own edge: not a candidate; unknown/ambiguous scope is NOT swallowed
                raise
            ent = rev["entries"][ix]
            if ent["label"] in ("BROKER_WALL", "UTC_ALREADY") and w - ent["offset_s"] == u: cands.append((u, rev["rev_id"], ix))
        if utc_claimed is not None:
            cu = parse_utc(utc_claimed) if type(utc_claimed) is str else utc_claimed
            if not _int(cu): _hold("UTC_LABEL_MALFORMED_HELD", utc_claimed)
            self.resolve(kind, q, cu, as_known_at)         # an uncovered claimed instant is itself a hold
            cands2 = [c for c in cands if c[0] == cu]
            if not cands2: _hold("CLAIMED_UTC_DIFFERS_FROM_THE_RULE_HELD", (wall, utc_claimed, [fmt_utc(c[0]) for c in cands]))
            return cands2[0] + (fmt_utc(cands2[0][0]),)
        if not cands: _hold("LOCAL_TIME_SKIPPED_OR_NO_RULE_HELD", wall)
        if len(cands) > 1: _hold("LOCAL_TIME_REPEATED_AMBIGUOUS_HELD", (wall, [fmt_utc(c[0]) for c in cands]))
        return cands[0] + (fmt_utc(cands[0][0]),)
    def provenance(self, scope, wall, utc_claimed, as_known_at=None):
        u, rid, ix, s = self.wall_to_utc(scope, wall, utc_claimed, as_known_at)
        r = self._r[self._ix[rid]]; return {"rev_id": rid, "entry": ix, "digest": r["digest"], "evidence_ref": r["evidence_ref"], "utc": s, "wall": wall, "recorded_at": r["recorded_at"], "as_known_at": as_known_at}
def diff_entries(old, new):
    """UTC ranges where the entry set differs: [(start,end,'ADDED'|'REMOVED'|'CHANGED')], computed from the edges of both sets, never from list positions."""
    edges = sorted({x for e in list(old) + list(new) for x in (e["start"], e["end"])}); out = []
    def at(es, t):
        for e in es:
            if e["start"] <= t < e["end"]: return json.dumps({k: v for k, v in e.items() if k not in ("start", "end")}, sort_keys=True)
        return None
    for a, b in zip(edges, edges[1:]):
        o, n = at(old, a), at(new, a)
        if o != n: out.append((a, b, "ADDED" if o is None else "REMOVED" if n is None else "CHANGED"))
    return out
def verify_facts_timing(reg, scope, table, as_known_at=None):
    """Every planned observation's {broker_time, utc_time, broker_utc_rule} against the registry: the UTC must be what the rule gives for the wall label, and `broker_utc_rule` must name the revision that produced it. Returns {bar: provenance}; a bar that cannot be proven is a hold, never a pass."""
    out = {}
    for bar, f in sorted(table.items()):
        p = reg.provenance(scope, f["broker_time"], f["utc_time"], as_known_at)
        if f["broker_utc_rule"] != p["rev_id"]: _hold("FACT_RULE_VERSION_DIFFERS_FROM_THE_RULE_USED_HELD", (bar, f["broker_utc_rule"], p["rev_id"]))
        out[bar] = p
    return out
