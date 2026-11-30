"""R56: Consumer Gateway request manifest / response package GENERIC checks (Registry s12 'Consumer Gateway', CURRENT; Coder read of the connector text export; cited by section name, no copy).
Field NAMES come from the source list; every vocabulary the source does NOT give (label/outcome access classes, missingness behaviours, source constraints) is a SUPPLIED set -> an unsupplied or unknown value is a typed refusal, never a default.
NOT invented: wire format, hash layout (the package hash is recomputed through a SUPPLIED hasher port and compared; no port = HELD), a Gateway.serve integration (the real serve route does not yet carry these objects: named seam).
A pass is a candidate engineering check, never an acceptance or gate clearance."""
from dataclasses import dataclass
from ..errors import Refusal
REQ_CLASSES = ("REQUIRED", "PREFERRED", "OPTIONAL", "EXPERIMENTAL")           # source-given four classes
FIELDS = ("consumer", "build", "policy", "purpose", "run", "attempt", "instrument", "timeframes", "horizon", "asof_interval", "features", "vintage_requirements", "event_context_request", "source_provider_constraints", "missingness_behavior", "cross_instrument_permission", "label_access_class")
def _s(x): return isinstance(x, str) and bool(x)
@dataclass(frozen=True)
class ConsumerRequestManifest:
    consumer: str; build: str; policy: str; purpose: str; run: str; attempt: str; instrument: str; timeframes: tuple; horizon: str; asof_interval: tuple
    features: tuple            # ((feature_id, feature_version, requirement_class), ...)
    vintage_requirements: tuple; event_context_request: tuple; source_provider_constraints: tuple; missingness_behavior: str; cross_instrument_permission: bool; label_access_class: str
    def validate(self, *, label_access_classes, missingness_behaviors):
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
@dataclass(frozen=True)
class ResponsePackage:
    request_policy: str; resolver_policy: str; instrument: str; timeframes: tuple; query_asof: int; features: tuple      # ((fid, ver, formula_hash, relationship_ref_or_None), ...)
    omissions: tuple                                                                                                  # ((fid, ver, reason_code), ...)
    package_hash: str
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
    return ResponsePackage(r.request_policy, r.resolver_policy, r.instrument, tf, r.query_asof, feats, om, r.package_hash)
def check_response(req, resp, *, hasher, content_of, successor_of, optional_degradation_permitted=False, label_access_classes, missingness_behaviors):
    """No silent timeframe/instrument/feature substitution; required unavailable => refuse; optional/preferred/experimental may be omitted only WITH an omission record (and degradation permitted by the manifest port); a feature that is a governed
    successor/replacement carries its FEATURE_VERSION_RELATIONSHIP reference; the package hash is recomputed through the SUPPLIED hasher over SUPPLIED content_of(resp). Returns normally only if every check holds."""
    req.validate(label_access_classes=label_access_classes, missingness_behaviors=missingness_behaviors)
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
    import copy
    c1 = copy.deepcopy(content_of(resp)); c2 = copy.deepcopy(content_of(resp))
    if c1 != c2: raise Refusal("content", code="CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
    h1 = hasher(copy.deepcopy(c1)); h2 = hasher(copy.deepcopy(c1))
    if h1 != h2: raise Refusal("hash", code="CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
    if not _s(resp.package_hash) or h1 != resp.package_hash: raise Refusal("hash", code="CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")
    return resp
class ManifestRegistry:
    """R56: issued-request correlation for the REAL Gateway resolve routes (`SimulatedGateway.request_manifests`, optional). A request_id is bound ONCE to one validated manifest; `check` is called by `resolve` / `resolve_window`
    BEFORE any outcome lookup or evaluation, so a foreign consumer, an unrequested feature/instrument/timeframe, or (with require=True) an unregistered request is refused with no effect.
    SUPPLIED ports: vocabularies, `feature_key_of(entry)->(id, version:int)`, `instrument_of(bytes)->str`, `timeframe_of(bytes)->str` (the byte encodings are not defined by any source read here, so no decoding is invented).
    Requirement-class mapping: manifest REQUIRED <-> gateway REQUIRED, manifest OPTIONAL <-> gateway OPTIONAL; PREFERRED / EXPERIMENTAL have NO defined gateway class in the sources read => refused HELD (never guessed). State is in-memory in this process:
    a new registry (restart) holds nothing; with require=True an unregistered request then refuses (fail closed) until the manifest is registered again; with require=False it is the legacy unmanifested path (named, not a pass)."""
    def __init__(self, *, label_access_classes, missingness_behaviors, feature_key_of, instrument_of, timeframe_of, require=False):
        if not (callable(feature_key_of) and callable(instrument_of) and callable(timeframe_of)) or type(require) is not bool: raise Refusal("ports", code="CONSUMER_REQUEST_REGISTRY_PORTS_NOT_SUPPLIED_HELD")
        self._la, self._mb, self._fk, self._ic, self._tc, self._req, self._m, self._parent = label_access_classes, missingness_behaviors, feature_key_of, instrument_of, timeframe_of, require, {}, {}
    def register(self, request_id, manifest):
        if not _s(request_id) or not isinstance(manifest, ConsumerRequestManifest): raise Refusal("register", code="CONSUMER_REQUEST_REGISTRATION_MALFORMED")
        manifest.validate(label_access_classes=self._la, missingness_behaviors=self._mb)
        old = self._m.get(request_id)
        if old is not None and old != manifest: raise Refusal(request_id, code="CONSUMER_REQUEST_ID_REBOUND_TO_DIFFERENT_MANIFEST")
        self._m[request_id] = manifest
    def bind_sub(self, sub_id, request_id):
        """One consumer request resolves several features through several Gateway request ids (one stored outcome per id): a sub id is bound ONCE to the issued parent request and is then checked against the parent's manifest."""
        if not (_s(sub_id) and request_id in self._m) or sub_id in self._m: raise Refusal(repr(sub_id), code="CONSUMER_REQUEST_SUB_BINDING_INVALID")
        if self._parent.get(sub_id, request_id) != request_id: raise Refusal(sub_id, code="CONSUMER_REQUEST_SUB_REBOUND_TO_OTHER_PARENT")
        self._parent[sub_id] = request_id
    def check(self, request_id, consumer_id, entry, instrument_id, timeframe_id, target_instrument=None):
        m = self._m.get(self._parent.get(request_id, request_id))
        if m is None:
            if self._req: raise Refusal(request_id, code="CONSUMER_REQUEST_MANIFEST_MISSING")
            return None
        if consumer_id != m.consumer: raise Refusal(repr(consumer_id), code="CONSUMER_REQUEST_FOREIGN_CONSUMER")
        key = self._fk(entry)
        if not (isinstance(key, tuple) and len(key) == 2): raise Refusal("key", code="CONSUMER_REQUEST_FEATURE_KEY_INVALID")
        cls = {e[:2]: e[2] for e in m.features}.get(key)
        if cls is None: raise Refusal(repr(key), code="CONSUMER_REQUEST_FEATURE_NOT_IN_MANIFEST")
        if cls not in ("REQUIRED", "OPTIONAL"): raise Refusal(cls, code="CONSUMER_REQUEST_CLASS_MAPPING_UNDEFINED_HELD")
        if entry.requirement_class != cls: raise Refusal(cls, code="CONSUMER_REQUEST_REQUIREMENT_CLASS_MISMATCH")
        if self._ic(instrument_id) != m.instrument: raise Refusal("instrument", code="CONSUMER_REQUEST_INSTRUMENT_NOT_IN_MANIFEST")
        if self._tc(timeframe_id) not in m.timeframes: raise Refusal("timeframe", code="CONSUMER_REQUEST_TIMEFRAME_NOT_IN_MANIFEST")
        if target_instrument is not None and not m.cross_instrument_permission: raise Refusal("xinstr", code="CONSUMER_REQUEST_CROSS_INSTRUMENT_NOT_PERMITTED")
        return m
