"""R56: Consumer Gateway request manifest / response package GENERIC checks (Registry s12 'Consumer Gateway', CURRENT; Coder read of the connector text export; cited by section name, no copy).
Field NAMES come from the source list; every vocabulary the source does NOT give (label/outcome access classes, missingness behaviours, source constraints) is a SUPPLIED set -> an unsupplied or unknown value is a typed refusal, never a default.
NOT invented: wire format, hash layout (the package hash is recomputed through a SUPPLIED hasher port and compared; no port = HELD), a Gateway.serve integration (the real serve route does not yet carry these objects: named seam).
A pass is a candidate engineering check, never an acceptance or gate clearance."""
from dataclasses import dataclass
from copy import deepcopy
from threading import RLock
from .exact_content import exact_equal
from ..errors import Refusal
REQ_CLASSES = ("REQUIRED", "PREFERRED", "OPTIONAL", "EXPERIMENTAL")           # source-given four classes
FIELDS = ("consumer", "build", "policy", "purpose", "run", "attempt", "instrument", "timeframes", "horizon", "asof_interval", "features", "vintage_requirements", "event_context_request", "source_provider_constraints", "missingness_behavior", "cross_instrument_permission", "label_access_class", "raw_semantic_requirements")
def _s(x): return type(x) is str and bool(x)
@dataclass(frozen=True)
class ConsumerRequestManifest:
    consumer: str; build: str; policy: str; purpose: str; run: str; attempt: str; instrument: str; timeframes: tuple; horizon: str; asof_interval: tuple
    features: tuple            # ((feature_id, feature_version, requirement_class), ...)
    vintage_requirements: tuple; event_context_request: tuple; source_provider_constraints: tuple; missingness_behavior: str; cross_instrument_permission: bool; label_access_class: str
    raw_semantic_requirements: tuple = None      # Registry p320 'raw/semantic requirements': ((feature_id, feature_version, kind), ...) with `kind` from a SUPPLIED vocabulary; None = NOT CARRIED (legacy manifest: p320 raw/semantic part unmet, labelled, never a pass of `require_full`)
    def validate(self, *, label_access_classes, missingness_behaviors, require_full=False, raw_semantic_kinds=None):
        """label_access_classes / missingness_behaviors are SUPPLIED vocabularies (source gives the field, not the values)."""
        if not (isinstance(label_access_classes, frozenset) and label_access_classes and isinstance(missingness_behaviors, frozenset) and missingness_behaviors): raise Refusal("vocab", code="CONSUMER_REQUEST_VOCABULARY_NOT_SUPPLIED_HELD")
        for f in ("consumer", "build", "policy", "purpose", "run", "attempt", "instrument", "horizon", "missingness_behavior", "label_access_class"):
            if not _s(getattr(self, f)): raise Refusal(f, code="CONSUMER_REQUEST_FIELD_MISSING")
        for f in ("timeframes", "asof_interval", "features"):
            v = getattr(self, f)
            if not (isinstance(v, tuple) and v): raise Refusal(f, code="CONSUMER_REQUEST_FIELD_MISSING")
        for f in ("vintage_requirements", "event_context_request", "source_provider_constraints"):
            if not isinstance(getattr(self, f), tuple): raise Refusal(f, code="CONSUMER_REQUEST_FIELD_MISSING")
        if len(self.asof_interval) != 2 or not all(type(x) is int for x in self.asof_interval) or self.asof_interval[0] > self.asof_interval[1]: raise Refusal("asof", code="CONSUMER_REQUEST_ASOF_INTERVAL_INVALID")
        if not (all(_s(t) for t in self.timeframes) and len(set(self.timeframes)) == len(self.timeframes)): raise Refusal("timeframes", code="CONSUMER_REQUEST_TIMEFRAMES_INVALID")
        if type(self.cross_instrument_permission) is not bool: raise Refusal("xperm", code="CONSUMER_REQUEST_FIELD_MISSING")
        keys = set()
        for e in self.features:
            if not (isinstance(e, tuple) and len(e) == 3 and _s(e[0]) and type(e[1]) is int and e[2] in REQ_CLASSES): raise Refusal(repr(e), code="CONSUMER_REQUEST_FEATURE_ENTRY_INVALID")
            if e[:2] in keys: raise Refusal(repr(e), code="CONSUMER_REQUEST_FEATURE_DUPLICATE")
            keys.add(e[:2])
        if self.label_access_class not in label_access_classes: raise Refusal(self.label_access_class, code="CONSUMER_REQUEST_LABEL_ACCESS_CLASS_UNKNOWN")
        if self.missingness_behavior not in missingness_behaviors: raise Refusal(self.missingness_behavior, code="CONSUMER_REQUEST_MISSINGNESS_BEHAVIOR_UNKNOWN")
        rs = self.raw_semantic_requirements
        if rs is None:
            if require_full: raise Refusal("raw_semantic_requirements", code="CONSUMER_REQUEST_RAW_SEMANTIC_NOT_CARRIED_HELD")
        else:
            if not (isinstance(raw_semantic_kinds, frozenset) and raw_semantic_kinds): raise Refusal("kinds", code="CONSUMER_REQUEST_RAW_SEMANTIC_VOCABULARY_NOT_SUPPLIED_HELD")
            if not (isinstance(rs, tuple) and rs): raise Refusal("raw_semantic_requirements", code="CONSUMER_REQUEST_FIELD_MISSING")
            seen = set()
            for e in rs:
                if not (isinstance(e, tuple) and len(e) == 3 and _s(e[0]) and type(e[1]) is int and e[2] in raw_semantic_kinds and e[:2] in keys): raise Refusal(repr(e), code="CONSUMER_REQUEST_RAW_SEMANTIC_ENTRY_INVALID")
                if e[:2] in seen: raise Refusal(repr(e), code="CONSUMER_REQUEST_RAW_SEMANTIC_DUPLICATE")
                seen.add(e[:2])
@dataclass(frozen=True)
class ResponsePackage:
    request_policy: str; resolver_policy: str; instrument: str; timeframes: tuple; query_asof: int; features: tuple      # ((fid, ver, formula_hash, relationship_ref_or_None), ...)
    omissions: tuple                                                                                                  # ((fid, ver, reason_code), ...)
    package_hash: str
    # Registry p321 full response fields. None = NOT CARRIED (legacy package; `require_full` refuses HELD). All shapes are structural (no wire/hash layout, no vocabulary invented).
    request_policy_hash: str = None; resolver_policy_hash: str = None; watermarks: tuple = None          # current watermarks
    snapshots: tuple = None                                                                               # ((timeframe, snapshot_or_bar_ref), ...)
    lineage: tuple = None                                                                                 # ((feature_id, feature_version, dependency_vintage_lineage_ref), ...)
    event_context: tuple = None; coverage_state: str = None                                               # exact Event/Context record refs + coverage state
    tie_break: tuple = None                                                                               # ((feature_id, feature_version, candidate_tie_break_provenance_ref), ...)
def _tup(x, code):
    if not isinstance(x, (tuple, list)): raise Refusal(code, code="CONSUMER_RESPONSE_SHAPE_INVALID")
    return tuple(tuple(e) if isinstance(e, (tuple, list)) else e for e in x)
def _pin(r):
    if not isinstance(r, ResponsePackage): raise Refusal("type", code="CONSUMER_RESPONSE_SHAPE_INVALID")
    if not (_s(r.request_policy) and _s(r.instrument) and type(r.query_asof) is int and _s(r.package_hash)): raise Refusal("scalars", code="CONSUMER_RESPONSE_SHAPE_INVALID")
    tf = _tup(r.timeframes, "timeframes"); feats = _tup(r.features, "features"); om = _tup(r.omissions, "omissions")
    if not all(_s(t) for t in tf): raise Refusal("timeframes", code="CONSUMER_RESPONSE_SHAPE_INVALID")
    for e in feats:
        if not (isinstance(e, tuple) and len(e) == 4 and _s(e[0]) and type(e[1]) is int and _s(e[2]) and (e[3] is None or _s(e[3]))): raise Refusal(repr(e), code="CONSUMER_RESPONSE_FEATURE_ENTRY_INVALID")
    for o in om:
        if not (isinstance(o, tuple) and len(o) == 3 and _s(o[0]) and type(o[1]) is int and _s(o[2])): raise Refusal(repr(o), code="CONSUMER_RESPONSE_OMISSION_INVALID")
    ex = {}
    for f in ("watermarks", "snapshots", "lineage", "event_context", "tie_break"):
        v = getattr(r, f)
        if v is not None: ex[f] = _tup(v, f)
    for f in ("request_policy_hash", "resolver_policy_hash", "coverage_state"):
        v = getattr(r, f)
        if v is not None:
            if not _s(v): raise Refusal(f, code="CONSUMER_RESPONSE_SHAPE_INVALID")
            ex[f] = v
    return ResponsePackage(r.request_policy, r.resolver_policy, r.instrument, tf, r.query_asof, feats, om, r.package_hash, **ex)
def check_response(req, resp, *, hasher, content_of, successor_of, optional_degradation_permitted=False, label_access_classes, missingness_behaviors, require_full=False, raw_semantic_kinds=None, policy_hash_of=None, watermarks_current=None):
    """No silent timeframe/instrument/feature substitution; required unavailable => refuse; optional/preferred/experimental may be omitted only WITH an omission record (and degradation permitted by the manifest port); a feature that is a governed
    successor/replacement carries its FEATURE_VERSION_RELATIONSHIP reference; the package hash is recomputed through the SUPPLIED hasher over SUPPLIED content_of(resp). Returns normally only if every check holds."""
    req.validate(label_access_classes=label_access_classes, missingness_behaviors=missingness_behaviors, require_full=require_full, raw_semantic_kinds=raw_semantic_kinds)
    if not (callable(hasher) and callable(content_of) and callable(successor_of)): raise Refusal("ports", code="CONSUMER_RESPONSE_PORTS_NOT_SUPPLIED_HELD")
    resp = _pin(resp)                                   # typed shape check and DETACH into immutable tuples BEFORE any supplied callback: checks and the hash below use this same pinned body, so no callback can reinterpret accepted content
    if resp.request_policy != req.policy: raise Refusal(resp.request_policy, code="CONSUMER_RESPONSE_REQUEST_POLICY_MISMATCH")
    if not _s(resp.resolver_policy): raise Refusal("resolver_policy", code="CONSUMER_RESPONSE_RESOLVER_POLICY_MISSING")
    if resp.instrument != req.instrument: raise Refusal(resp.instrument, code="CONSUMER_RESPONSE_INSTRUMENT_SUBSTITUTED")
    if tuple(sorted(resp.timeframes)) != tuple(sorted(req.timeframes)): raise Refusal(repr(resp.timeframes), code="CONSUMER_RESPONSE_TIMEFRAME_SUBSTITUTED")
    if not (type(resp.query_asof) is int and req.asof_interval[0] <= resp.query_asof <= req.asof_interval[1]): raise Refusal(repr(resp.query_asof), code="CONSUMER_RESPONSE_ASOF_OUTSIDE_REQUEST")
    asked = {e[:2]: e[2] for e in req.features}; got = {}
    for e in resp.features:
        if not (isinstance(e, tuple) and len(e) == 4): raise Refusal(repr(e), code="CONSUMER_RESPONSE_FEATURE_ENTRY_INVALID")
        if e[:2] not in asked: raise Refusal(repr(e[:2]), code="CONSUMER_RESPONSE_FEATURE_NOT_REQUESTED")                      # includes a silently substituted version
        if e[:2] in got: raise Refusal(repr(e[:2]), code="CONSUMER_RESPONSE_FEATURE_DUPLICATE")
        got[e[:2]] = e
        succ = successor_of(e[0], e[1])
        if successor_of(e[0], e[1]) != succ: raise Refusal(repr(e[:2]), code="CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
        if succ is not None and not (_s(e[3]) and e[3] == succ): raise Refusal(repr(e[:2]), code="CONSUMER_RESPONSE_SUCCESSOR_RELATIONSHIP_REFERENCE_MISSING")
    omitted = {}
    for o in resp.omissions:
        if not (isinstance(o, tuple) and len(o) == 3 and _s(o[2])): raise Refusal(repr(o), code="CONSUMER_RESPONSE_OMISSION_INVALID")
        if o[:2] not in asked or o[:2] in got or o[:2] in omitted: raise Refusal(repr(o[:2]), code="CONSUMER_RESPONSE_OMISSION_NOT_A_MISSING_REQUESTED_FEATURE")
        omitted[o[:2]] = o
    for k, cls in asked.items():
        if k in got: continue
        if cls == "REQUIRED": raise Refusal(repr(k), code="CONSUMER_RESPONSE_REQUIRED_FEATURE_UNAVAILABLE")
        if k not in omitted: raise Refusal(repr(k), code="CONSUMER_RESPONSE_SILENT_FEATURE_OMISSION")
        if not optional_degradation_permitted: raise Refusal(repr(k), code="CONSUMER_RESPONSE_DEGRADATION_NOT_PERMITTED_BY_MANIFEST")
    if require_full: _check_p321(req, resp, got, policy_hash_of, watermarks_current)
    import copy
    c1 = copy.deepcopy(content_of(resp)); c2 = copy.deepcopy(content_of(resp))
    if c1 != c2: raise Refusal("content", code="CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
    h1 = hasher(copy.deepcopy(c1)); h2 = hasher(copy.deepcopy(c1))
    if h1 != h2: raise Refusal("hash", code="CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
    if not _s(resp.package_hash) or h1 != resp.package_hash: raise Refusal("hash", code="CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")
    return resp
def _check_p321(req, resp, got, policy_hash_of, watermarks_current):
    """Registry p321 'immutable response identifies ...' structural completeness over the PINNED body. HELD = a field is not carried or a currentness/identity port is not supplied; refuse = a carried field contradicts the request or the delivered features. Nothing here defines a hash/wire layout or a coverage/lineage vocabulary."""
    for f in ("request_policy_hash", "resolver_policy_hash", "watermarks", "snapshots", "lineage", "event_context", "coverage_state", "tie_break"):
        if getattr(resp, f) is None: raise Refusal(f, code="CONSUMER_RESPONSE_P321_FIELD_NOT_CARRIED_HELD")
    if not callable(policy_hash_of): raise Refusal("policy_hash_of", code="CONSUMER_RESPONSE_POLICY_HASH_PORT_NOT_SUPPLIED_HELD")
    for pid, ph, why in ((resp.request_policy, resp.request_policy_hash, "REQUEST"), (resp.resolver_policy, resp.resolver_policy_hash, "RESOLVER")):
        want = policy_hash_of(pid)
        if not _s(want): raise Refusal(pid, code="CONSUMER_RESPONSE_%s_POLICY_HASH_UNRESOLVED_HELD" % why)
        if policy_hash_of(pid) != want: raise Refusal(pid, code="CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
        if ph != want: raise Refusal(pid, code="CONSUMER_RESPONSE_%s_POLICY_HASH_MISMATCH" % why)
    if not (resp.watermarks and all(_s(w) for w in resp.watermarks)): raise Refusal("watermarks", code="CONSUMER_RESPONSE_WATERMARKS_MISSING")
    if not callable(watermarks_current): raise Refusal("watermarks_current", code="CONSUMER_RESPONSE_WATERMARK_CURRENTNESS_PORT_NOT_SUPPLIED_HELD")
    for w in resp.watermarks:
        if watermarks_current(w) is not True: raise Refusal(repr(w), code="CONSUMER_RESPONSE_WATERMARK_NOT_CURRENT")
    tfs = set(resp.timeframes); seen = set()
    for e in resp.snapshots:
        if not (isinstance(e, tuple) and len(e) == 2 and _s(e[0]) and _s(e[1])): raise Refusal(repr(e), code="CONSUMER_RESPONSE_SNAPSHOT_ENTRY_INVALID")
        if e[0] not in tfs: raise Refusal(repr(e[0]), code="CONSUMER_RESPONSE_SNAPSHOT_FOR_UNREQUESTED_TIMEFRAME")
        seen.add(e[0])
    if seen != tfs: raise Refusal(",".join(sorted(tfs - seen)), code="CONSUMER_RESPONSE_SNAPSHOT_MISSING_FOR_TIMEFRAME")
    for name, rows, code in (("lineage", resp.lineage, "LINEAGE"), ("tie_break", resp.tie_break, "TIE_BREAK")):
        keys = set()
        for e in rows:
            if not (isinstance(e, tuple) and len(e) == 3 and _s(e[0]) and type(e[1]) is int and _s(e[2])): raise Refusal(repr(e), code="CONSUMER_RESPONSE_%s_ENTRY_INVALID" % code)
            if e[:2] not in got: raise Refusal(repr(e[:2]), code="CONSUMER_RESPONSE_%s_FOR_NON_DELIVERED_FEATURE" % code)
            if e[:2] in keys: raise Refusal(repr(e[:2]), code="CONSUMER_RESPONSE_%s_DUPLICATE" % code)
            keys.add(e[:2])
        if name == "lineage" and keys != set(got): raise Refusal(repr(sorted(set(got) - keys)), code="CONSUMER_RESPONSE_LINEAGE_MISSING_FOR_DELIVERED_FEATURE")
    if not all(_s(x) for x in resp.event_context): raise Refusal("event_context", code="CONSUMER_RESPONSE_EVENT_CONTEXT_ENTRY_INVALID")
    if req.event_context_request and not (resp.event_context and resp.coverage_state): raise Refusal("event_context", code="CONSUMER_RESPONSE_EVENT_CONTEXT_REQUESTED_BUT_NOT_COVERED")
    if not req.event_context_request and resp.event_context: raise Refusal("event_context", code="CONSUMER_RESPONSE_EVENT_CONTEXT_NOT_REQUESTED")
def _detached_manifest(manifest):
    """A frozen dataclass can still contain caller-owned containers."""
    try:
        detached = deepcopy(manifest)
        if exact_equal(detached, manifest):
            return detached
    except Exception as exc:
        raise Refusal("manifest", code="CONSUMER_REQUEST_MANIFEST_SNAPSHOT_HELD") from exc
    raise Refusal("manifest", code="CONSUMER_REQUEST_MANIFEST_SNAPSHOT_HELD")


class ManifestRegistry:
    """R56: issued-request correlation for the REAL Gateway resolve routes (`SimulatedGateway.request_manifests`, optional). A request_id is bound ONCE to one validated manifest; `check` is called by `resolve` / `resolve_window`
    BEFORE any outcome lookup or evaluation, so a foreign consumer, an unrequested feature/instrument/timeframe, or (with require=True) an unregistered request is refused with no effect.
    SUPPLIED ports: vocabularies, `feature_key_of(entry)->(id, version:int)`, `instrument_of(bytes)->str`, `timeframe_of(bytes)->str` (the byte encodings are not defined by any source read here, so no decoding is invented).
    Requirement-class mapping: manifest REQUIRED <-> gateway REQUIRED, manifest OPTIONAL <-> gateway OPTIONAL; PREFERRED / EXPERIMENTAL have NO defined gateway class in the sources read => refused HELD (never guessed). State is in-memory in this process:
    a new registry (restart) holds nothing; with require=True an unregistered request then refuses (fail closed) until the manifest is registered again; with require=False it is the legacy unmanifested path (named, not a pass)."""
    def __init__(self, *, label_access_classes, missingness_behaviors, feature_key_of, instrument_of, timeframe_of, require=False, raw_semantic_kinds=None, run_of=None, provider_of=None, require_full=False, require_context=False, enforce_fence=False):
        if not (callable(feature_key_of) and callable(instrument_of) and callable(timeframe_of)) or type(require) is not bool: raise Refusal("ports", code="CONSUMER_REQUEST_REGISTRY_PORTS_NOT_SUPPLIED_HELD")
        self._la, self._mb, self._fk, self._ic, self._tc, self._req, self._m, self._parent = label_access_classes, missingness_behaviors, feature_key_of, instrument_of, timeframe_of, require, {}, {}
        if not (run_of is None or callable(run_of)) or not (provider_of is None or callable(provider_of)) or type(require_full) is not bool or type(require_context) is not bool or type(enforce_fence) is not bool: raise Refusal("ports", code="CONSUMER_REQUEST_REGISTRY_PORTS_NOT_SUPPLIED_HELD")
        self._run_of, self._prov_of, self._rf, self._rc, self._ef = run_of, provider_of, require_full, require_context, enforce_fence      # R106 OPT-IN: SUPPLIED run / provider ports (no mapping is assumed); require_context holds what cannot be verified
        self._roles = RLock()
        self._rsk = raw_semantic_kinds                               # OPTIONAL SUPPLIED p320 raw/semantic kind vocabulary (needed only to register a manifest that carries raw_semantic_requirements)
    def register(self, request_id, manifest):
        self._register_roles(request_id, manifest, ())

    def _register_roles(self, request_id, manifest, sub_ids):
        """Install one validated request and its recovered child roles together."""
        children = frozenset(sub_ids) - {request_id}
        if not _s(request_id) or not isinstance(manifest, ConsumerRequestManifest): raise Refusal("register", code="CONSUMER_REQUEST_REGISTRATION_MALFORMED")
        manifest = _detached_manifest(manifest)
        manifest.validate(label_access_classes=self._la, missingness_behaviors=self._mb, raw_semantic_kinds=self._rsk, require_full=self._rf)
        with self._roles:
            if request_id in self._parent: raise Refusal(request_id, code="CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST")
            old = self._m.get(request_id)
            if old is not None and not exact_equal(old, manifest): raise Refusal(request_id, code="CONSUMER_REQUEST_ID_REBOUND_TO_DIFFERENT_MANIFEST")
            for child in children:
                if not _s(child) or child in self._m:
                    raise Refusal(child, code="CONSUMER_REQUEST_SUB_BINDING_INVALID")
                if self._parent.get(child, request_id) != request_id:
                    raise Refusal(child, code="CONSUMER_REQUEST_SUB_REBOUND_TO_OTHER_PARENT")
            self._m[request_id] = manifest
            self._parent.update(dict.fromkeys(children, request_id))
    def bind_sub(self, sub_id, request_id):
        """One consumer request resolves several features through several Gateway request ids (one stored outcome per id): a sub id is bound ONCE to the issued parent request and is then checked against the parent's manifest."""
        with self._roles:
            if not (_s(sub_id) and request_id in self._m) or sub_id in self._m: raise Refusal(repr(sub_id), code="CONSUMER_REQUEST_SUB_BINDING_INVALID")
            if self._parent.get(sub_id, request_id) != request_id: raise Refusal(sub_id, code="CONSUMER_REQUEST_SUB_REBOUND_TO_OTHER_PARENT")
            self._parent[sub_id] = request_id
    def check(self, request_id, consumer_id, entry, instrument_id, timeframe_id, target_instrument=None, fence=None):
        with self._roles:
            m = self._m.get(self._parent.get(request_id, request_id))
        if m is None:
            if self._req: raise Refusal(request_id, code="CONSUMER_REQUEST_MANIFEST_MISSING")
            return None
        if consumer_id != m.consumer: raise Refusal(repr(consumer_id), code="CONSUMER_REQUEST_FOREIGN_CONSUMER")
        key = self._fk(entry)
        if not (type(key) is tuple and len(key) == 2 and _s(key[0]) and type(key[1]) is int): raise Refusal("key", code="CONSUMER_REQUEST_FEATURE_KEY_INVALID")
        cls = {e[:2]: e[2] for e in m.features}.get(key)
        if cls is None: raise Refusal(repr(key), code="CONSUMER_REQUEST_FEATURE_NOT_IN_MANIFEST")
        if cls not in ("REQUIRED", "OPTIONAL"): raise Refusal(cls, code="CONSUMER_REQUEST_CLASS_MAPPING_UNDEFINED_HELD")
        if entry.requirement_class != cls: raise Refusal(cls, code="CONSUMER_REQUEST_REQUIREMENT_CLASS_MISMATCH")
        if self._ic(instrument_id) != m.instrument: raise Refusal("instrument", code="CONSUMER_REQUEST_INSTRUMENT_NOT_IN_MANIFEST")
        if self._tc(timeframe_id) not in m.timeframes: raise Refusal("timeframe", code="CONSUMER_REQUEST_TIMEFRAME_NOT_IN_MANIFEST")
        if target_instrument is not None and not m.cross_instrument_permission: raise Refusal("xinstr", code="CONSUMER_REQUEST_CROSS_INSTRUMENT_NOT_PERMITTED")
        if fence is not None and self._ef:      # R106 (OPT-IN enforce_fence): the governed decision FENCE of this window must lie inside the interval the consumer declared in its request (the fence and a response's query as-of are SEPARATE facts, each established from its own input)
            if type(fence) is not int or not (m.asof_interval[0] <= fence <= m.asof_interval[1]): raise Refusal(repr(fence), code="CONSUMER_REQUEST_FENCE_OUTSIDE_THE_DECLARED_ASOF_INTERVAL")
        if self._run_of is not None:
            run = self._run_of(request_id)
            if run != m.run: raise Refusal(repr(run), code="CONSUMER_REQUEST_RUN_NOT_THE_DECLARED_RUN")
        elif self._rc: raise Refusal("run", code="CONSUMER_REQUEST_RUN_UNVERIFIABLE_HELD")
        if m.source_provider_constraints:
            if self._prov_of is not None:
                prov = self._prov_of(request_id)
                if prov not in m.source_provider_constraints: raise Refusal(repr(prov), code="CONSUMER_REQUEST_PROVIDER_NOT_PERMITTED_BY_THE_MANIFEST")
            elif self._rc: raise Refusal("provider", code="CONSUMER_REQUEST_PROVIDER_CONSTRAINT_UNVERIFIABLE_HELD")
        return _detached_manifest(m)
