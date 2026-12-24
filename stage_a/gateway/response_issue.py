"""R56: Gateway-owned ISSUED ResponsePackage + FW/ML readback (Registry s12-13, CURRENT; Coder read of the connector text export; cited by section, no copy).
Producer: `ResponseIssuer.issue(request_id, sub_ids)` builds the package FROM the real Gateway's stored outcomes for the issued request manifest's features (`ManifestRegistry`), checks it with `check_response`, stores it ONCE and pins the exact outcome objects.
Readback: `readback(request_id, consumer_id, package, context, outcome=None)` is called by the real FW desk / ML consumer route BEFORE their effects: issued-ness, consumer, build/run/attempt/policy correlation, identical package, re-check, pinned outcome identity and delivered hash, presented outcome membership.
SUPPLIED ports only: `hasher`, `content_of`, `successor_of` (no wire/hash layout), `reason_of` is the outcome's own reason string; the FORMULA identity of a delivered feature comes ONLY from the SUPPLIED `formula_identity_of(entry)` relationship port keyed to the actual delivered feature/version (the owning formula / accepted-manifest identity readback); it is NEVER derived from `delivered_feature_hash` (a hash of the FULL delivered entry) and never silently from quant_manifest_hash. A missing/None/blank answer refuses HELD. The delivered hash is kept as its OWN correlation in the issuer record, not as the formula identity.
Restart level: in-memory in one process. A fresh issuer holds NOTHING (it never re-derives an issued package); not durable cold recovery. A pass is never a gate clearance. Registry p320 (raw/semantic requirements) and p321 (full response fields) are NOT mapped: the package carries only the fields of `ResponsePackage`."""
from ..errors import Refusal
from . import consumer_request as CR
from . import contracts as G
from .exact_content import exact_equal
import copy as _copy, contextlib as _contextlib, threading as _threading, weakref as _weakref
import dataclasses, json
from . import request_basis as RBM
GOVERNED_EXACT, REPLAY_ONLY, LEGACY = "GOVERNED_EXACT_REF", "GOVERNED_REPLAY_ONLY_ID_KEYED", "LEGACY_UNGOVERNED"      # package policy status (see `ResponseIssuer.policy_status`)
FULL_PORTS = ("snapshot_of", "lineage_of", "tie_break_of", "event_context_of", "policy_hash_of", "watermark_ref_of", "watermarks_current")
def _t(x): return tuple(_t(i) for i in x) if isinstance(x, (list, tuple)) else x
def _enc(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode("utf-8")
def _dec(b, code):
    try: o = json.loads(b.decode("utf-8"))
    except Exception: raise Refusal(code, code="DURABLE_ISSUE_RECORD_CORRUPT")
    if not isinstance(o, dict): raise Refusal(code, code="DURABLE_ISSUE_RECORD_CORRUPT")
    return o
def _record_map(rows):
    """Decode a list of feature keys without losing duplicates or type distinctions."""
    if type(rows) is not list:
        raise ValueError("expected feature rows")
    result = {}
    for row in rows:
        if type(row) is not list or len(row) != 3:
            raise ValueError("invalid feature row")
        feature, version, value = row
        if type(feature) is not str or not feature or type(version) is not int or type(value) is not str or not value:
            raise ValueError("invalid feature row")
        key = (feature, version)
        if key in result:
            raise ValueError("duplicate feature key")
        result[key] = value
    return result


def _exact_subs(keys, sub_ids):
    """R59: the sub-request map names the manifest's features by their EXACT key types and maps them to exact str ids: (feature, True) / (feature, 1.0) is not (feature, 1) (Python's `==` and hash accept both, the persisted record and the readback do not)."""
    if type(sub_ids) is not dict or len(sub_ids) != len(keys): return False
    for k, v in sub_ids.items():
        if type(k) is not tuple or len(k) != 2 or type(k[0]) is not str or type(k[1]) not in (int, str) or type(v) is not str: return False
        if not any(exact_equal(k, mk) for mk in keys): return False
    return True
def _hex(h): return h.hex() if isinstance(h, (bytes, bytearray)) else None
def _ref_enc(r): return None if r is None else {"type": r.ref_type, "id": r.target_id.hex(), "version": r.target_version.hex(), "hash": None if r.target_hash is None else r.target_hash.hex()}
def selected_policy(outcomes, package_policy):
    """P6 / Registry s12 (the response identifies the resolver policy ACTUALLY used): the exact governed policy reference the stored sub-outcomes carry.
    None = every outcome is LEGACY/ungoverned (no reference stored): the package keeps the issuer's configured policy string, explicitly the legacy synthetic route. Otherwise ALL outcomes must carry the SAME exact reference (a mix of governed and ungoverned, or two different references, refuses),
    it must be the adopted resolver policy, and the package's policy string must be the ID of that reference (a conflicting configuration refuses). Returns the Ref. A governed package is never produced or kept from anything else."""
    from . import resolver_policy as RP
    from ..schema.encoding import Ref
    refs = [getattr(o, "resolver_policy_ref", None) for o in outcomes]
    gov = [r for r in refs if r is not None]
    if not gov: return None
    if len(gov) != len(refs): raise Refusal("outcomes", code="RESPONSE_ISSUE_MIXED_GOVERNED_AND_UNGOVERNED_PROVENANCE")
    first = gov[0]
    if any(r != first for r in gov): raise Refusal("outcomes", code="RESPONSE_ISSUE_OUTCOME_POLICY_REFS_DISAGREE")
    if type(first) is not Ref or first.ref_type != RP.RESOLVER_POLICY_REF_TYPE or first.target_id != RP.RESOLVER_POLICY_ID.encode() or first.target_version != RP.RESOLVER_POLICY_VERSION.encode(): raise Refusal("policy ref", code="RESPONSE_ISSUE_SELECTED_POLICY_NOT_THE_ADOPTED_ONE")
    if package_policy != first.target_id.decode(): raise Refusal(str(package_policy), code="RESPONSE_ISSUE_CONFIGURED_POLICY_CONFLICTS_WITH_SELECTED")
    return first
@dataclasses.dataclass(frozen=True)
class CommittedRetrieval:
    """TECHNICAL retrieval of a package exactly as committed. It is deliberately NOT a `ResponsePackage` (a consumer that expects one fails closed on it) and carries `verified=False`: nothing was re-derived, no source, registry watermark or Gateway outcome was consulted."""
    request_id: str
    package: object
    record_format: str
    evidence: str = "TECHNICAL_RETRIEVAL_ONLY_NOT_VERIFIED"
    verified: bool = False
class _Guarded:
    """The supplied full source seen through the repository's `*_PORT_RAISED_HELD` convention: a provider exception is a TECHNICAL hold (`RESPONSE_ISSUE_FULL_SOURCE_PORT_RAISED_HELD`), never a package, never a Health or policy fact. A Refusal the source raises itself passes through; attributes that are not ports are passed through unchanged."""
    def __init__(self, src): object.__setattr__(self, "_src", src)
    def __getattr__(self, name):
        v = getattr(self._src, name)
        if not callable(v) or name.startswith("_"): return v
        def call(*a, **k):
            try: return v(*a, **k)
            except Refusal: raise
            except Exception as e: raise Refusal(type(e).__name__ + ":" + name, code="RESPONSE_ISSUE_FULL_SOURCE_PORT_RAISED_HELD") from e
        call.__name__ = getattr(v, "__name__", name); return call
MIXED = "MIXED_DECLARED"
@dataclasses.dataclass(frozen=True)
class MixedViewDeclaration:
    """G4 (Change Register 8 Dec 2026; Contract V0.38 Axis H): the EXPLICIT declaration a caller must supply to issue a view whose dependencies were resolved under DIFFERENT data-vintage modes: the allow-policy it relies on (verified current for the consumer at issuance) and the per-feature vintage lineage (feature id, version, mode, source/vintage basis ref or None). It authorizes nothing by itself."""
    policy_ref: object
    lineage: tuple
    declared_mode: str = MIXED
def _ref_dec(d):
    from ..schema.encoding import Ref
    if d is None: return None
    if not (isinstance(d, dict) and set(d) == {"type", "id", "version", "hash"} and isinstance(d["type"], str) and all(isinstance(d[k], str) for k in ("id", "version")) and (d["hash"] is None or isinstance(d["hash"], str))): raise ValueError("ref")
    return Ref(d["type"], bytes.fromhex(d["id"]), bytes.fromhex(d["version"]), None if d["hash"] is None else bytes.fromhex(d["hash"]))
def _manifest_enc(m):
    """The manifest as persisted: EXACTLY `dataclasses.asdict` (so every earlier record keeps its bytes) except that a structured `VintageRequirement` keeps its exact typed References (the exact-reference representation `_ref_enc`) instead of raw bytes that JSON cannot carry."""
    d = dataclasses.asdict(m)
    d["vintage_requirements"] = [dict(__structured_vintage_requirement__=True, feature_id=r.feature_id, feature_version=r.feature_version, mode=r.mode, source_vintage_ref=_ref_enc(r.source_vintage_ref), causal_policy_ref=_ref_enc(r.causal_policy_ref)) if isinstance(r, RBM.VintageRequirement) else dataclasses.asdict(r) if dataclasses.is_dataclass(r) else r for r in m.vintage_requirements]
    return d
def _manifest_dec(rec_manifest):
    """Rebuild the manifest INCLUDING its typed vintage requirements. An entry that is not exactly the structured shape is corrupt (never silently kept as a dict): the record is refused. Records written before this layout (no structured entries) are unchanged."""
    f = {k: _t(v) for k, v in rec_manifest.items() if k != "vintage_requirements"}
    vr = rec_manifest.get("vintage_requirements", [])
    if not isinstance(vr, (list, tuple)): raise ValueError("vr")
    out = []
    keys = {"feature_id", "feature_version", "mode", "source_vintage_ref", "causal_policy_ref"}
    for e in vr:
        if not (isinstance(e, dict) and (e.get("__structured_vintage_requirement__") is True or set(e) == keys)): out.append(_t(e)); continue      # only an entry the encoder TAGGED is structured; every other entry is kept as the earlier decode kept it      # an entry that does not claim the structured shape is kept as the earlier decode kept it (never refused, never invented)
        if not (isinstance(e, dict) and set(e) - {"__structured_vintage_requirement__"} == keys and isinstance(e["feature_id"], str) and type(e["feature_version"]) is int and isinstance(e["mode"], str)): raise ValueError("vr entry")
        out.append(RBM.VintageRequirement(e["feature_id"], e["feature_version"], e["mode"], _ref_dec(e["source_vintage_ref"]), _ref_dec(e["causal_policy_ref"])))
    return CR.ConsumerRequestManifest(vintage_requirements=tuple(out), **f)
def _vintage_of(o):
    """(mode, source/vintage basis ref) one resolved dependency was decided under; None when it carries no mode (a legacy refusal): such an outcome supplies no data and makes no vintage claim."""
    if isinstance(o, G.Binding): mode, sem = o.entry.data_vintage_mode, o.request_semantics
    elif isinstance(o, G.NonDeliveryResolution):
        sem = o.request_semantics; mode = sem.mode if sem is not None and sem.mode is not None else o.data_vintage_mode
    else: return None
    if type(mode) is not str or not mode: return None
    return (mode, sem.source_vintage_ref if sem is not None else None)
def _lineage_enc(vint, era=None):
    """Per-feature lineage [feature, version, mode, source/vintage basis]; when ANY delivered row carries an era marking (Contract V0.38 Backfill/Live Era Disclosure) each element gains the row's ERA as a fifth item. Unmarked packages keep the earlier four-item bytes exactly."""
    return sorted([[k[0], k[1], v[0], _ref_enc(v[1])] + ([era.get(k)] if era is not None else []) for k, v in vint.items()], key=lambda x: (str(x[0]), str(x[1])))
def _decl_enc(d):
    if d is None: return None
    if type(d) is not MixedViewDeclaration or not isinstance(d.lineage, tuple) or not all(isinstance(e, tuple) and len(e) in (4, 5) for e in d.lineage): raise Refusal("declaration", code="MIXED_VINTAGE_DECLARATION_MALFORMED")
    from ..schema.encoding import Ref
    if d.policy_ref is not None and type(d.policy_ref) is not Ref: raise Refusal("declaration", code="MIXED_VINTAGE_DECLARATION_MALFORMED")
    if any(e[3] is not None and type(e[3]) is not Ref for e in d.lineage): raise Refusal("declaration", code="MIXED_VINTAGE_DECLARATION_MALFORMED")
    return {"declared": d.declared_mode, "policy_ref": _ref_enc(d.policy_ref), "lineage": sorted([[e[0], e[1], e[2], _ref_enc(e[3])] + ([e[4]] if len(e) == 5 else []) for e in d.lineage], key=lambda x: (str(x[0]), str(x[1])))}
_LOCKS = _weakref.WeakKeyDictionary(); _LOCKS_G = _threading.Lock()
def _store_lock(dur):
    """R60: ONE re-entrant lock per durable store OBJECT, shared by every issuer built over it in this process, so the membership check and the durable write of an issue are one serialized step (deterministic winner for conflicting parents). It is NOT a cross-process or cross-store atomicity guarantee: another process writing the same backing store is the named held dependency (an atomic multi-key / conditional primitive the store interface does not provide)."""
    with _LOCKS_G:
        try:
            lk = _LOCKS.get(dur)
            if lk is None: lk = _LOCKS[dur] = _threading.RLock()
            return lk
        except TypeError: return _LOCKS_UNHASHABLE.setdefault(id(dur), _threading.RLock())
_LOCKS_UNHASHABLE = {}
_publications = _threading.local()


@_contextlib.contextmanager
def _publishing(store):
    """An RLock alone permits publication from inside the store's own listing."""
    active = getattr(_publications, "active", None)
    if active is None:
        active = _publications.active = set()
    key = id(store)
    if key in active:
        raise Refusal("issue", code="RESPONSE_ISSUE_REENTRANT_HELD")
    active.add(key)
    try:
        yield
    finally:
        active.remove(key)



OUTCOME_BIND_VERSION = 2      # R110: the issue record carries the policy VERSION; version 1 (R109) was a digest of repr()


def _canon(o):
    """R110 (11a/b): a canonical TYPED encoding of a stored outcome (type name + every field, recursive; bytes/int/bool/None/float are kept distinct) so the bind digest never depends on repr(). A type it cannot encode is refused, never stringified."""
    if o is None or isinstance(o, (bool, int, str)): return [type(o).__name__, o]
    if isinstance(o, float): return ["float", o.hex()]
    if isinstance(o, (bytes, bytearray)): return ["bytes", bytes(o).hex()]
    if isinstance(o, (tuple, list)): return [type(o).__name__, [_canon(x) for x in o]]
    if isinstance(o, dict): return ["dict", sorted([[_canon(a), _canon(b)] for a, b in o.items()], key=lambda z: json.dumps(z, sort_keys=True))]
    if dataclasses.is_dataclass(o) and not isinstance(o, type): return [type(o).__module__ + "." + type(o).__qualname__, [[f.name, _canon(getattr(o, f.name))] for f in dataclasses.fields(o)]]
    raise Refusal(type(o).__name__, code="RESPONSE_ISSUE_OUTCOME_NOT_CANONICALLY_ENCODABLE_HELD")


class ResponseIssuer:
    bind_outcomes = False      # R109 (11a/b; strict SIM edge only): the issue record also carries a digest of each FULL stored outcome (consumer-qualified request, feature/version, policy, window, fence, step, scope, reason); a recovery whose re-resolved outcome differs in ANY of them is refused, never accepted on an unchanged delivered hash. Off = records are written and read exactly as before.
    def __init__(self, *, gateway, registry, hasher, content_of, successor_of, formula_identity_of, resolver_policy, label_access_classes, missingness_behaviors, optional_degradation_permitted=False, durable=None, full_source=None, mixed_view_registry=None, era_policy=None, era_due_of=None):
        if gateway is None or not isinstance(registry, CR.ManifestRegistry) or not (callable(hasher) and callable(content_of) and callable(successor_of) and callable(formula_identity_of)) or not isinstance(resolver_policy, str) or not resolver_policy: raise Refusal("ports", code="RESPONSE_ISSUER_PORTS_NOT_SUPPLIED_HELD")
        self._g, self._r, self._h, self._c, self._s, self._rp, self._la, self._mb, self._deg = gateway, registry, hasher, content_of, successor_of, resolver_policy, label_access_classes, missingness_behaviors, optional_degradation_permitted
        if full_source is not None and not all(callable(getattr(full_source, n, None)) for n in FULL_PORTS) or full_source is not None and not (isinstance(getattr(full_source, "raw_semantic_kinds", None), frozenset) and full_source.raw_semantic_kinds): raise Refusal("full_source", code="RESPONSE_ISSUER_FULL_SOURCE_INVALID")
        self._fs = full_source                      # OPTIONAL SUPPLIED p321 source readback (snapshot/lineage/tie-break/Event-Context/policy-hash/watermark ports). Used ONLY for a request whose manifest carries raw_semantic_requirements (the requested full path); the legacy path is untouched.
        if full_source is not None: full_source = _Guarded(full_source)
        self._fs = full_source
        self._mx = mixed_view_registry      # OPTIONAL SUPPLIED registry port (G4): the owning source of each consumer's explicit mixed-vintage allow-policy. None = default DENY of every mixed view.
        self._era_policy, self._era_due_of, self._era_disc = era_policy, era_due_of, {}      # Manager 8 Dec (finding 2): SUPPLIED EraDisclosurePolicy / punctuality terms; None = the selected contract does not apply here (the earlier behaviour)
        self._mixed = {}      # request_id -> the ENCODED mixed-view declaration of an issued/recovered package (None = homogeneous)
        self._fid = formula_identity_of; self._issued = {}; self._pstat = {}; self._dur = durable      # optional SUPPLIED object store (get / put_if_absent), e.g. storage.file_object_store.FileObjectStore
    def issued_sub_request_ids(self):
        """Readback over the EXISTING durable `issue/package/*` records (no new registry/key/checksum): the set of sub request ids already ISSUED. Each record is validated BEFORE it is trusted - the SUPPLIED hasher check (stale/changed body refuses), request id == key, sub_ids a duplicate-free list of [feature, version, non-blank str] whose (feature, version) population is EXACTLY the record's own manifest features. It does NOT require the final outcomes to exist (a lost outcome is the thing being checked). Any malformed/foreign/empty-population/stale record RAISES: a malformed record is never an absence, and the result is never silently empty because of one."""
        out = set()
        for subs in self._durable_membership().values(): out.update(subs)
        return frozenset(out)
    def _durable_membership(self, recovering=None):
        """R60: {parent request id -> frozenset of its sub request ids} over EVERY durable `issue/package/*` record, each validated as in `issued_sub_request_ids` (malformed => DURABLE_ISSUE_RECORD_CORRUPT). A store that cannot be listed or read is a HOLD (`RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD`), never an empty membership."""
        if self._dur is None: raise Refusal("durable", code="RESPONSE_ISSUE_DURABLE_STORE_NOT_SUPPLIED_HELD")
        out = {}
        prefix = "issue/package/"
        try:
            listed = self._dur.list_prefix(prefix)
            if type(listed) is not list:
                raise ValueError("expected ObjectStore list")
            ks = listed.copy()
            if any(type(key) is not str or not key.startswith(prefix) or key == prefix for key in ks):
                raise ValueError("invalid issue key")
            if len(set(ks)) != len(ks):
                raise ValueError("duplicate issue key")
        except Refusal: raise
        except Exception as e: raise Refusal(type(e).__name__, code="RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD") from e
        for k in ks:
            try: g = self._dur.get(k)
            except Refusal: raise
            except Exception as e: raise Refusal(type(e).__name__, code="RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD") from e
            if g is None: raise Refusal(k, code="DURABLE_ISSUE_RECORD_CORRUPT")
            rid = k[len("issue/package/"):]; rec = _dec(g[0], k)
            try:
                check = rec.pop("check")
                if check != self._h(rec) or rec["request_id"] != rid: raise ValueError
                subs = rec["sub_ids"]; feats = {tuple(f[:2]) for f in rec["manifest"]["features"]}
                if not (isinstance(subs, list) and subs and feats): raise ValueError
                got = []
                for e in subs:
                    if not (isinstance(e, list) and len(e) == 3 and all(isinstance(x, str) and x for x in (e[0], e[2])) and (type(e[1]) is int or (isinstance(e[1], str) and e[1]))): raise ValueError
                    got.append((e[0], e[1]))
                if len(set(got)) != len(got) or set(got) != feats: raise ValueError
                out[rid] = frozenset(e[2] for e in subs)
            except Refusal: raise
            except Exception: raise Refusal(k, code="DURABLE_ISSUE_RECORD_CORRUPT")
        # A listing cannot prove the absence of an unknown record. It must
        # at least agree with every record already observed by this issuer.
        known = {pid: frozenset(st[3].values()) for pid, st in self._issued.copy().items()}
        if recovering is not None:
            pid, children = recovering
            if out.get(pid) != children:
                raise Refusal(pid, code="RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD")
        for pid, children in known.items():
            if out.get(pid) != children:
                raise Refusal(pid, code="RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD")
        return out

    def _owners(self, ids, recovering=None):
        """R60: for each id, the set of issued PARENTS that own it as their own id or as a sub-request id, from THREE sources: this issuer's cache, the registry's sub binding and (when a durable store is supplied) every durable record. Without a durable store the answer is process-local only (named limit)."""
        own = {x: set() for x in ids}
        def add(pid, subs):
            for x in ({pid} | set(subs)) & own.keys(): own[x].add(pid)
        for pid, st in self._issued.copy().items(): add(pid, st[3].values())
        with self._r._roles:
            for sid in own:
                if sid in self._r._m:
                    own[sid].add(sid)
                if sid in self._r._parent:
                    own[sid].add(self._r._parent[sid])
        if self._dur is not None:
            for pid, subs in self._durable_membership(recovering).items(): add(pid, subs)
        return own
    def _check_ownership(self, request_id, sub_ids, *, recovering=False):
        """R60: every id this parent uses (its own and each sub) must be owned by NO other parent, in the cache, the registry binding or any durable record, BEFORE a package, durable record or consumer effect."""
        children = frozenset(sub_ids)
        own = self._owners({request_id} | children, (request_id, children) if recovering else None)
        for x, ps in own.items():
            if ps - {request_id}: raise Refusal(str(x), code="CONSUMER_RESPONSE_SUB_REQUEST_IN_MORE_THAN_ONE_PARENT")
    def bound_to(self, gateway):
        """True only for the Gateway this issuer reads AND whose registered manifests are this issuer's registry: a foreign issuer (own gateway/registry, own valid package) cannot certify a route it does not own."""
        return self._g is gateway and getattr(gateway, "request_manifests", None) is self._r
    def _formula(self, entry):
        f = self._fid(entry)
        if not (isinstance(f, str) and f): raise Refusal(repr((entry.feature_id.hex(), entry.feature_version)), code="RESPONSE_ISSUE_FORMULA_IDENTITY_HELD")
        if self._fid(entry) != f: raise Refusal("formula", code="RESPONSE_ISSUE_FORMULA_IDENTITY_DRIFTS")
        return f
    def _full(self, m): return m.raw_semantic_requirements is not None
    def _need_full(self, m, request_id):
        if self._full(m) and self._fs is None: raise Refusal(request_id, code="RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD")      # requested full path only; a legacy request never needs it
    def _fields(self, m, pins_entries, rp=None, exact=None):
        """The p321 fields derived from the REAL Gateway outcomes (entries) and the SUPPLIED source ports. Every port answer is read twice (drift refuses) and must be a non-blank str."""
        fs = self._fs
        def once(f, *a):
            v = f(*a)
            if f(*a) != v: raise Refusal(f.__name__, code="RESPONSE_ISSUE_FULL_SOURCE_DRIFTS")
            return v
        def sref(v, name):
            if not (type(v) is str and v): raise Refusal(name, code="RESPONSE_ISSUE_FULL_SOURCE_HELD:" + name)
            return v
        w = self._g.watermark
        if type(w) is not int or isinstance(w, bool): raise Refusal("watermark", code="RESPONSE_ISSUE_GATEWAY_WATERMARK_NOT_AN_INTEGER")
        snaps, lin, tie = set(), [], []
        for k, e in pins_entries:
            sn = once(fs.snapshot_of, e)
            if not (type(sn) is tuple and len(sn) == 2 and all(type(x) is str and x for x in sn)): raise Refusal("snapshot_of", code="RESPONSE_ISSUE_FULL_SOURCE_HELD:snapshot_of")      # (requested timeframe NAME, snapshot/bar ref): the name<->entry relation is the source's, not ours
            snaps.add(sn)
            lin.append((k[0], k[1], sref(once(fs.lineage_of, e), "lineage_of")))
            t = once(fs.tie_break_of, e)
            if t is not None: tie.append((k[0], k[1], sref(t, "tie_break_of")))
        return dict(request_policy_hash=sref(once(fs.policy_hash_of, m.policy), "policy_hash_of"), resolver_policy_hash=(self._exact_hash(exact) if exact is not None else sref(once(fs.policy_hash_of, rp if rp is not None else self._rp), "policy_hash_of")), watermarks=(sref(once(fs.watermark_ref_of, w), "watermark_ref_of"),), lineage=tuple(sorted(lin)), tie_break=tuple(sorted(tie)), snapshots=tuple(sorted(snaps)))
    def _exact_hash(self, ref):
        """The resolver-policy hash for the EXACT selected reference (type, id, version, hash), from the SUPPLIED source's reference-keyed port `resolver_policy_hash_of_ref`. An ID-only answer cannot say which version/hash it describes, so a GOVERNED full response is HELD (refused) when this port is not supplied or does not answer for the exact reference. Nothing is derived or reformatted here (no hash algorithm, byte convention or D13 choice)."""
        f = getattr(self._fs, "resolver_policy_hash_of_ref", None)
        if not callable(f): raise Refusal(ref.ref_type, code="RESPONSE_ISSUE_FULL_GOVERNED_POLICY_HASH_HELD_NO_EXACT_REF_PORT")
        v = f(ref)
        if f(ref) != v: raise Refusal(ref.ref_type, code="RESPONSE_ISSUE_FULL_SOURCE_DRIFTS")
        if not (type(v) is str and v): raise Refusal(ref.ref_type, code="RESPONSE_ISSUE_FULL_SOURCE_HELD:resolver_policy_hash_of_ref")
        return v
    def _kw(self, m=None, exact=None):
        kw = self._kw0()
        if m is not None and self._full(m) and self._fs is not None:
            ph = self._fs.policy_hash_of
            if exact is not None:                       # GOVERNED exact-reference package: the resolver policy's hash is the exact-reference answer; the ID-only lookup is never consulted for it
                rid = exact.target_id.decode(); ph = lambda p, _b=self._fs.policy_hash_of: self._exact_hash(exact) if p == rid else _b(p)
            kw.update(require_full=True, raw_semantic_kinds=self._fs.raw_semantic_kinds, policy_hash_of=ph, watermarks_current=self._fs.watermarks_current)
        return kw
    def _event_context(self, m):
        r = self._fs.event_context_of(m)
        if self._fs.event_context_of(m) != r: raise Refusal("event_context_of", code="RESPONSE_ISSUE_FULL_SOURCE_DRIFTS")
        if not (type(r) is tuple and len(r) == 2 and type(r[0]) is tuple and type(r[1]) is str and r[1]): raise Refusal("event_context_of", code="RESPONSE_ISSUE_FULL_SOURCE_HELD:event_context_of")
        return r
    def _kw0(self): return dict(hasher=self._h, content_of=self._c, successor_of=self._s, optional_degradation_permitted=self._deg, label_access_classes=self._la, missingness_behaviors=self._mb)
    def _outcome(self, sub, consumer):
        o = self._g.outcome(sub, consumer)
        return o if o is not None else self._g.outcome(sub)
    def _check_subs(self, request_id, subs):
        par = getattr(self._r, "_parent", {})
        for sid in subs:
            if (sid != request_id and par.get(sid) != request_id) or (sid == request_id and request_id in par): raise Refusal(str(sid), code="RESPONSE_ISSUE_SUB_REQUEST_NOT_BOUND_TO_PARENT")      # R60: a self-sub is legitimate ONLY for a direct request: an id that is a bound child of another parent is never its own parent
    def _check_purpose(self, m, pins):
        """The parent manifest owns the PURPOSE: an as-known parent never carries a corrected/recomputed outcome, and an outcome that recorded a different purpose than the parent's is not this parent's."""
        from . import request_basis as RB
        for k, o in pins.items():
            sem = getattr(o, "request_semantics", None)
            if sem is not None and sem.purpose is not None and m.purpose in RB.KNOWN_PURPOSES and sem.purpose != m.purpose: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_PURPOSE_CONFLICTS_WITH_MANIFEST")
            v = _vintage_of(o)
            if m.purpose == RB.PURPOSE_AS_KNOWN and v is not None and v[0] in (RB.MODES[1], RB.MODES[2]): raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_PURPOSE_CONFLICTS_WITH_MANIFEST")
    def _era_class(self, pins, strict=False):
        """Contract V0.38 'Backfill / Live Era Disclosure' (Tracker side): the per-row era marking of the DELIVERED rows (Bindings; a refused dependency supplies no row). None = no row is marked (the historical behaviour, untouched). Otherwise EVERY delivered row must carry a known marking: a partially marked or unknown-marked package cannot be classified, so its use is HELD (`ERA_LINEAGE_MISSING_HELD`)."""
        from . import contracts as _C
        eras = {k: getattr(o, "era", None) for k, o in pins.items() if isinstance(o, G.Binding)}
        marked = {k: e for k, e in eras.items() if e is not None}
        if not marked:
            if strict and self._era_policy is not None and eras: raise Refusal("era", code="ERA_LINEAGE_MISSING_HELD")      # fresh governed work where the era contract is selected: NO row carries source-owned era evidence (history/readback is never re-judged)
            return None
        if len(marked) != len(eras) or any(e not in _C.ERAS for e in marked.values()): raise Refusal("era", code="ERA_LINEAGE_MISSING_HELD")
        return marked
    def _disclose(self, pins):
        """Contract V0.38 'Backfill / Live Era Disclosure': where the era contract is selected AND availability performance is SUPPLIED as material AND a delivered row is BACKFILL, the live-era miss rate is disclosed from the owning row store's counting; it cannot be produced from backfilled rows (a BACKFILL / EVENTUAL value is never evidence of original availability), so no LIVE row or no supplied punctuality terms = HELD, never a default rate."""
        pol = self._era_policy
        if pol is None or not pol.availability_material: return None
        era = self._era_class(pins)
        if era is None or "BACKFILL" not in era.values(): return None
        if not callable(self._era_due_of) or not callable(getattr(self._g, "live_era_report", None)): raise Refusal("terms", code="ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD")
        scopes = {(o.entry.feature_id, o.entry.feature_version, o.entry.instrument_id, o.entry.timeframe_id, o.entry.step_index, o.entry.published_projection_name) for o in pins.values() if isinstance(o, G.Binding)}      # the EXACT delivered scope of each pinned row: feature id, version, instrument, timeframe, step and projection (review/Manager 8 Dec): a second version, instrument or window cannot enter the cohort
        if not scopes: return None
        try: rep = self._g.live_era_report(lambda r: (r.feature_id, r.feature_version, r.instrument_id, r.timeframe_id, r.step_index, r.published_projection_name) in scopes, self._era_due_of)
        except Refusal: raise
        except Exception as e: raise Refusal(type(e).__name__, code="ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD") from e
        if rep["live_rows"] < 1 or rep["unmarked_rows"]: raise Refusal("live era", code="ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD")      # a rate over zero live rows, or over a population with unmarked rows, is not a disclosure
        return dict(rep, live_miss_rate=[rep["live_missed"], rep["live_rows"]])
    def _recovered_disclosure(self, rec, pins):
        """Recovery restores the FROZEN disclosure of the record and shape-checks it (independent review 8 Dec F1): a present value must be a dict whose counts are ints with live_rows >= 1, no unmarked rows and live_miss_rate == [live_missed, live_rows]; where THIS issuer's policy is material and a delivered row is BACKFILL, a record with NO disclosure is held, never read as 'no duty'."""
        d = rec.get("era_disclosure"); duty = rec.get("era_duty")
        if d is None:
            if duty is not None: raise Refusal("disclosure", code="ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD")      # the record states an affirmative contemporaneous duty and its evidence is missing: HELD
            return None      # issued without a duty: the ISSUANCE-TIME evidence governs replay; a policy configured since is a separate, fresh qualification (never read back into history)
        if duty is not True: raise Refusal("disclosure", code="DURABLE_ISSUE_RECORD_CORRUPT")
        ints = ("live_rows", "live_missed", "backfill_rows", "backfill_eventual_not_evidence", "unmarked_rows")
        ok = isinstance(d, dict) and set(d) == set(ints) | {"live_miss_rate"} and all(type(d[k]) is int and not isinstance(d[k], bool) and d[k] >= 0 for k in ints) and d["live_rows"] >= 1 and d["unmarked_rows"] == 0 and d["live_missed"] <= d["live_rows"] and type(d["live_miss_rate"]) is list and all(type(x) is int for x in d["live_miss_rate"]) and d["live_miss_rate"] == [d["live_missed"], d["live_rows"]]
        if not ok: raise Refusal("disclosure", code="DURABLE_ISSUE_RECORD_CORRUPT")
        return d
    def era_disclosure(self, request_id):
        """The live-era miss-rate disclosure produced for an issued/recovered package (None when the contract condition does not apply)."""
        return _copy.deepcopy(self._era_disc.get(request_id))      # DETACHED evidence: a caller's mutation (nested rate list included) can never reach the stored disclosure
    def _view(self, pins):
        return {k: v for k, o in pins.items() for v in [_vintage_of(o)] if v is not None}
    def _check_view(self, m, pins, decl, fresh):
        """G4 at the AGGREGATE boundary. Homogeneous view (every dependency with a mode decided under ONE mode): no declaration may claim mixing. A view whose dependencies were decided under DIFFERENT modes is issued only with an explicit declaration that names the exact per-feature lineage and (at fresh issuance) the allow-policy the registry binds to THIS consumer as CURRENT; no registry, no declaration, an unbound/revoked/wrong-role policy or lineage that does not equal the stored outcomes' own all refuse. Returns the encoded declaration (None for a homogeneous view). `fresh=False` (recovery/readback) verifies the RECORDED declaration against the pinned outcomes only: a policy revoked AFTER a legitimate issue never rewrites history."""
        from . import request_basis as RB, resolver_policy as RP
        vint = self._view(pins); modes = {v[0] for v in vint.values()}; era = self._era_class(pins, True); eras_mixed = era is not None and len(set(era.values())) > 1
        enc = _decl_enc(decl)
        if len(modes) <= 1 and not eras_mixed:
            if enc is not None: raise Refusal(str(enc["declared"]), code="CLAIMED_MODE_NOT_HOMOGENEOUS_MODE")
            return None
        if not all(x in RB.MODES for x in modes): raise Refusal("modes", code="SNAPSHOT_VINTAGE_MODE_UNKNOWN")
        if enc is None or enc["declared"] != MIXED: raise Refusal("mixed", code="MIXED_VINTAGE_NOT_DECLARED")
        want = _lineage_enc(vint, era)
        if not enc["lineage"] or len({(e[0], e[1]) for e in enc["lineage"]}) != len(enc["lineage"]) or {(e[0], e[1]) for e in enc["lineage"]} != {(e[0], e[1]) for e in want}: raise Refusal("lineage", code="MIXED_VINTAGE_LINEAGE_MISSING")
        if not exact_equal(enc["lineage"], want): raise Refusal("lineage", code="MIXED_VINTAGE_LINEAGE_MISMATCH")
        if fresh:
            if self._mx is None or decl.policy_ref is None: raise Refusal("policy", code="MIXED_VINTAGE_POLICY_UNSET")
            try: RP.lookup_mixed_allow(self._mx, decl.policy_ref, m.consumer)
            except Refusal as e: raise Refusal(e.code, code="MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER") from e
            except Exception as e: raise Refusal(type(e).__name__, code="MIXED_VINTAGE_POLICY_VERIFICATION_RAISED_HELD") from e      # a registry that could not answer is a hold, never an allow
        return enc
    def _check_recorded(self, m, pins, recorded):
        """Recovery/readback: the recorded declaration (as persisted/held) must still describe exactly the pinned outcomes' own vintage lineage; the registry is NOT consulted (history is immutable)."""
        vint = self._view(pins); modes = {v[0] for v in vint.values()}; era = self._era_class(pins); eras_mixed = era is not None and len(set(era.values())) > 1
        if len(modes) <= 1 and not eras_mixed:
            if recorded is not None: raise Refusal("homogeneous", code="CLAIMED_MODE_NOT_HOMOGENEOUS_MODE")
            return None
        if recorded is None: raise Refusal("mixed", code="MIXED_VINTAGE_NOT_DECLARED")
        if not (isinstance(recorded, dict) and recorded.get("declared") == MIXED and recorded.get("lineage") == _lineage_enc(vint, era)): raise Refusal("lineage", code="MIXED_VINTAGE_LINEAGE_MISMATCH")
        return recorded
    def _guard(self): return _store_lock(self._dur) if self._dur is not None else _contextlib.nullcontext()
    def issue(self, request_id, sub_ids, *, query_asof, mixed_declaration=None):
        with self._guard(), _publishing(self._dur if self._dur is not None else self):
            return self._issue(request_id, sub_ids, query_asof=query_asof, mixed_declaration=mixed_declaration)
    def _issue(self, request_id, sub_ids, *, query_asof, mixed_declaration=None):
        if request_id not in self._issued and self._dur is not None and self._dur.get("issue/package/" + request_id) is not None: self.recover(request_id)      # a durable record exists: never re-derive; rebuild and compare
        m = self._r._m.get(request_id)
        if m is None: raise Refusal(request_id, code="CONSUMER_REQUEST_MANIFEST_MISSING")
        self._need_full(m, request_id); keys = {e[:2] for e in m.features}
        if not isinstance(sub_ids, dict) or set(sub_ids) != keys or not _exact_subs(keys, sub_ids): raise Refusal(request_id, code="RESPONSE_ISSUE_SUB_REQUEST_MAP_NOT_THE_MANIFEST_FEATURES")
        sub_ids = dict(sub_ids)
        done = self._issued.get(request_id)
        if done is not None:
            if not exact_equal(done[1], m) or done[3] != dict(sub_ids) or not exact_equal(done[0].query_asof, query_asof) or not exact_equal(_decl_enc(mixed_declaration), self._mixed.get(request_id)): raise Refusal(request_id, code="RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY")
            self._check_ownership(request_id, done[3].values())
            return done[0]                                      # genuine retry: the identical stored package
        self._check_subs(request_id, sub_ids.values()); self._check_ownership(request_id, sub_ids.values())      # R60: no other parent (cache, registry binding or ANY durable record) owns this id or a sub id; BEFORE any outcome read, package or write
        # re-review MEDIUM-1: every sub-request is bound to THIS parent (so the manifest's purpose governed its resolution)
        feats, oms, pins, dhs, ents = [], [], {}, {}, []
        for k in sorted(keys):
            o = self._outcome(sub_ids[k], m.consumer)
            if o is None: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED")
            if isinstance(o, G.Binding):
                dh = _hex(o.delivered_feature_hash)
                if not dh: raise Refusal(repr(k), code="RESPONSE_ISSUE_DELIVERED_HASH_MISSING")
                if not exact_equal(self._r._fk(o.entry), k): raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_IS_NOT_THE_REQUESTED_FEATURE")
                feats.append((k[0], k[1], self._formula(o.entry), self._s(k[0], k[1]))); pins[k] = o; dhs[k] = dh; ents.append((k, o.entry))
            elif isinstance(o, G.NonDeliveryResolution):
                if not o.reason: raise Refusal(repr(k), code="RESPONSE_ISSUE_OMISSION_REASON_MISSING")
                if self.bind_outcomes and not (exact_equal(self._r._fk(o), k) and o.consumer_id == m.consumer): raise Refusal(repr(k), code="RESPONSE_ISSUE_OMISSION_IS_NOT_THE_REQUESTED_FEATURE_OR_CONSUMER")      # R110 (11a/b): a swapped / reused / same-reason child is refused BEFORE durable issuance (strict edge only; every other path unchanged)
                oms.append((k[0], k[1], o.reason)); pins[k] = o
            else: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_KIND_UNSUPPORTED")
        self._check_purpose(m, pins); mv = self._check_view(m, pins, mixed_declaration, True); disc = self._disclose(pins)      # G4: BEFORE the package is built, hashed, stored or issued
        sel = selected_policy([pins[k] for k in sorted(keys)], self._rp)      # BEFORE the package is built, hashed, checked or written: the governed policy comes from the stored outcomes, the configuration may only agree
        rp = sel.target_id.decode() if sel is not None else self._rp
        ex = {}
        if self._full(m):
            ex = self._fields(m, ents, rp, sel); ex["event_context"], ex["coverage_state"] = self._event_context(m)
        pkg = CR.ResponsePackage(m.policy, rp, m.instrument, tuple(sorted(m.timeframes)), query_asof, tuple(feats), tuple(oms), "x", **ex)
        import dataclasses; pkg = dataclasses.replace(pkg, package_hash=self._h(self._c(pkg)))
        CR.check_response(m, pkg, **self._kw(m, sel))                 # required unavailable / silent omission / successor reference refuse BEFORE storing
        if self._dur is not None: self._persist(request_id, m, pkg, sub_ids, dhs, sel, mv, disc, pins)
        if disc is not None: self._era_disc[request_id] = _copy.deepcopy(disc)
        self._mixed[request_id] = mv; self._issued[request_id] = (pkg, m, pins, dict(sub_ids), dhs); self._pstat[request_id] = GOVERNED_EXACT if sel is not None else LEGACY; return pkg
    def _persist(self, request_id, m, pkg, sub_ids, dhs, sel=None, mv=None, disc=None, pins=None):
        # JSON arrays lose the distinction between tuples and lists. Do not
        # commit a request that the existing decoder cannot reproduce exactly.
        try:
            encoded_manifest = _manifest_enc(m)
            restored = _manifest_dec(json.loads(_enc(encoded_manifest)))
        except Exception as exc:
            raise Refusal(request_id, code="RESPONSE_ISSUE_MANIFEST_ROUNDTRIP_HELD") from exc
        if not exact_equal(restored, m):
            raise Refusal(request_id, code="RESPONSE_ISSUE_MANIFEST_ROUNDTRIP_HELD")
        rec = {"request_id": request_id, "manifest": encoded_manifest, "package": dataclasses.asdict(pkg), "sub_ids": sorted([list(k) + [v] for k, v in sub_ids.items()]), "delivered": sorted([list(k) + [v] for k, v in dhs.items()])}
        if sel is not None: rec["governed_resolver_policy"] = dict(_ref_enc(sel), format=2)      # only a GOVERNED package carries it: a legacy package is written exactly as before
        if mv is not None: rec["mixed_view"] = mv      # only a MIXED package carries its declaration: a homogeneous package is written exactly as before
        if disc is not None: rec["era_duty"] = True; rec["era_disclosure"] = disc      # only a package issued under a material era disclosure carries it: FROZEN at issue, so a later row-store change can neither alter nor un-read an issued package; every other record is written exactly as before
        if self.bind_outcomes: rec["outcome_bind"] = sorted([[repr(k), self._h({"k": _canon(k), "o": _canon(o)})] for k, o in pins.items()]); rec["outcome_bind_version"] = OUTCOME_BIND_VERSION      # R109: only when the strict edge is on
        rec["check"] = self._h(rec)                                                                  # SUPPLIED hasher over the record body (self-check only; no layout claim)
        data = _enc(rec); key = "issue/package/" + request_id
        self._dur.put_if_absent(key, data); got = self._dur.get(key)
        if got is None or got[0] != data: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_NOT_THE_ISSUED_ONE")            # unknown outcome / foreign winner: read back and compare
    def recover(self, request_id):
        with self._guard(): return self._recover(request_id)
    def _recover(self, request_id, effects=True, partial=False):
        """Rebuild one issued record from the durable store WITHOUT any retained in-process object: manifest re-registered, package re-checked, every pinned outcome re-read from THIS route's Gateway and compared to the recorded delivered hash / omission reason / formula identity."""
        if self._dur is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        got = self._dur.get("issue/package/" + request_id)
        if got is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        rec = _dec(got[0], request_id)
        try:
            check = rec.pop("check"); body_ok = check == self._h(rec)
            if not body_ok or rec["request_id"] != request_id: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
            m = _manifest_dec(rec["manifest"]); pkg = CR.ResponsePackage(**{k: _t(v) for k, v in rec["package"].items()})
            subs = _record_map(rec["sub_ids"])
            dhs = _record_map(rec["delivered"])
            if self.bind_outcomes: self._bind_population(rec, subs, request_id)
            if set(dhs) != {f[:2] for f in pkg.features}:
                raise ValueError("delivery population")
        except Refusal: raise
        except Exception: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
        self._need_full(m, request_id); m.validate(label_access_classes=self._la, missingness_behaviors=self._mb, require_full=self._full(m), raw_semantic_kinds=self._fs.raw_semantic_kinds if self._full(m) else None)
        self._check_ownership(request_id, subs.values(), recovering=True)      # R60: a recovered record whose ids are ALSO owned by another parent (a pre-existing conflict in the durable history) is refused before any registry/issued effect
        pins = {}; unresolved = False
        for k, sub in subs.items():
            o = self._outcome(sub, m.consumer)
            if o is None:
                if partial: unresolved = True; continue      # R116: a pre-effect validation compares every outcome that CAN already be read; the rest is compared when it is re-admitted
                raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED")
            if isinstance(o, G.Binding):
                if _hex(o.delivered_feature_hash) != dhs.get(k): raise Refusal(repr(k), code="CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED")
                if self._formula(o.entry) != next((e[2] for e in pkg.features if e[:2] == k), None): raise Refusal(repr(k), code="CONSUMER_RESPONSE_FORMULA_IDENTITY_CHANGED")
            elif not (isinstance(o, G.NonDeliveryResolution) and any(e[:2] == k and e[2] == o.reason for e in pkg.omissions)): raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_CHANGED_SINCE_ISSUE")
            if not self.bind_outcomes and rec.get("outcome_bind") is not None: raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_BIND_DOWNGRADE_HELD")      # R110: a record issued WITH the bind is never read without it (policy downgrade at fresh recovery / cold start)
            if self.bind_outcomes:      # R109: the FULL re-resolved outcome must be the one the issue recorded (a changed fence / window / build / step / scope / consumer under an unchanged delivered hash is a different outcome)
                ob = rec.get("outcome_bind")
                if ob is None: raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_NOT_BOUND_AT_ISSUE_HELD")
                if rec.get("outcome_bind_version") != OUTCOME_BIND_VERSION: raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_BIND_VERSION_MISSING_OR_UNKNOWN_HELD")
                if self._h({"k": _canon(k), "o": _canon(o)}) not in [x[1] for x in ob if x[0] == repr(k)]: raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_IDENTITY_CHANGED_SINCE_ISSUE")
            pins[k] = o
        if set(subs) != {e[:2] for e in m.features}: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
        if partial and unresolved: return pkg
        self._check_purpose(m, pins); mv = self._check_recorded(m, pins, rec.get("mixed_view"))      # G4: a recovered MIXED package keeps its recorded declaration; one issued without it is not readable as authorized
        _ed = self._recovered_disclosure(rec, pins)      # STAGED with the other validations: a missing/malformed recorded disclosure is refused BEFORE the manifest is registered or anything is issued (Manager 8 Dec)
        sel = selected_policy(list(pins.values()), pkg.resolver_policy)      # the recovered outcomes must still carry exactly the policy the package named (mixed / disagreeing / conflicting refuse)
        stat = self._classify(rec.get("governed_resolver_policy"), sel)
        CR.check_response(m, pkg, **self._kw(m, sel if stat == GOVERNED_EXACT else None))      # STAGE and validate everything BEFORE any registry/issued effect: a rejected record must leave both untouched
        if not effects: return pkg
        self._r._register_roles(request_id, m, subs.values())
        if _ed is not None: self._era_disc[request_id] = _copy.deepcopy(_ed)
        self._mixed[request_id] = mv; self._issued[request_id] = (pkg, m, pins, subs, dhs); self._pstat[request_id] = stat; return pkg
    @staticmethod
    def _bind_population(rec, subs, request_id):
        """R116 (item 9): the recorded outcome-bind is EXACTLY one well-formed [repr(key), 64-hex] pair per sub-request key: no foreign key, no duplicate, no missing key (the former check only asked whether a matching hash was somewhere among the entries of that key)"""
        ob = rec.get("outcome_bind")
        if ob is None: return
        ok = type(ob) is list and all(type(x) is list and len(x) == 2 and type(x[0]) is str and type(x[1]) is str and len(x[1]) == 64 and all(c in "0123456789abcdef" for c in x[1]) for x in ob)
        if not ok or sorted(x[0] for x in ob) != sorted(repr(k) for k in subs): raise Refusal(request_id, code="CONSUMER_RESPONSE_OUTCOME_BIND_POPULATION_DIFFERS_HELD")
    def validate_stored(self, request_id):
        """R116 (item 9): the FULL recovery validation of a durable issued parent (record self-check, delivered / formula / outcome identity re-read from THIS route's Gateway, exact outcome-bind population, policy, check_response) with ZERO effects: nothing is registered, issued or written. Returns the package."""
        with self._guard(): return self._recover(request_id, effects=False, partial=True)
    def retrieve_committed(self, request_id):
        """TECHNICAL cold retrieval of the ORIGINAL committed package from the durable record, with ZERO re-evaluations: no full-source port, no watermark/currentness lookup, no Gateway outcome read, no registry write and no store write (the bytes are untouched). Kept checks: the record's own self-check (supplied hasher), request id == key, the record decodes to this issuer's manifest/package types, the package's own hash, package<->manifest identity (policy, instrument, timeframes, feature population) and sub-request population, an already-registered manifest for this id equals the record's, and a current-format marker names the policy the package names. The result is a `CommittedRetrieval` (verified=False), never a package a consumer will accept: FW/ML use and historical checks still go through `recover`/`readback` and stay HELD while their evidence is missing or changed."""
        if self._dur is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        got = self._dur.get("issue/package/" + request_id)
        if got is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        rec = _dec(got[0], request_id)
        try:
            check = rec.pop("check")
            if check != self._h(rec) or rec["request_id"] != request_id: raise ValueError
            m = _manifest_dec(rec["manifest"]); pkg = CR.ResponsePackage(**{k: _t(v) for k, v in rec["package"].items()})
            subs = _record_map(rec["sub_ids"])
            self._bind_population(rec, subs, request_id)
            if set(_record_map(rec["delivered"])) != {f[:2] for f in pkg.features}:
                raise ValueError("delivery population")
            keys = {tuple(e[:2]) for e in m.features}
            if pkg.package_hash != self._h(self._c(pkg)) or (pkg.request_policy, pkg.instrument, tuple(sorted(pkg.timeframes))) != (m.policy, m.instrument, tuple(sorted(m.timeframes))): raise ValueError
            if {tuple(e[:2]) for e in pkg.features} | {tuple(e[:2]) for e in pkg.omissions} != keys or set(subs) != keys: raise ValueError
            mk = rec.get("governed_resolver_policy")
            if mk is not None and not (isinstance(mk, dict) and mk.get("format") == 2 and mk.get("id") == pkg.resolver_policy.encode().hex()): raise ValueError
        except Refusal: raise
        except Exception: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
        reg = self._r._m.get(request_id)
        if reg is not None and not exact_equal(reg, m): raise Refusal(request_id, code="RESPONSE_ISSUE_RETRIEVED_MANIFEST_NOT_THE_REGISTERED_ONE")
        return CommittedRetrieval(request_id, pkg, "2" if mk is not None else "NO_MARKER")
    def _classify(self, marker, sel):
        """Technical REPLAY of the original committed package is separate from an AFFIRMATIVE verification claim. Current-format record (marker format 2): the marker must equal the recovered exact reference, else refuse; the full-response hash is then bound to that exact reference. A marker-less record whose outcomes are ungoverned is a LEGACY package. A marker-less (or earlier-format) record whose outcomes ARE governed and whose package already names the selected policy is indistinguishable from a package written by an earlier correction (it wrote no marker) and from one whose marker was stripped: it is REPLAYED as originally committed (bytes untouched, its ID-keyed hash checked as originally issued) and is NOT reported as verified against the exact reference (`GOVERNED_REPLAY_ONLY_ID_KEYED`); stronger verification is held for it. A marker that contradicts the recovered outcomes always refuses."""
        if marker is None: return LEGACY if sel is None else REPLAY_ONLY
        if sel is None or not isinstance(marker, dict): raise Refusal("marker", code="CONSUMER_RESPONSE_RESOLVER_POLICY_CHANGED_SINCE_ISSUE")
        body = {k: v for k, v in marker.items() if k != "format"}
        if body != _ref_enc(sel): raise Refusal("marker", code="CONSUMER_RESPONSE_RESOLVER_POLICY_CHANGED_SINCE_ISSUE")
        if marker.get("format") == 2: return GOVERNED_EXACT
        if "format" in marker: raise Refusal("marker", code="DURABLE_ISSUE_RECORD_CORRUPT")
        return REPLAY_ONLY
    def policy_status(self, request_id):
        """GOVERNED_EXACT_REF = verified against the exact selected reference (ID and, on the full path, the hash); GOVERNED_REPLAY_ONLY_ID_KEYED = replayed as originally committed, NOT affirmatively verified; LEGACY_UNGOVERNED. Refuses for a request not issued/recovered here."""
        if request_id not in self._pstat: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        return self._pstat[request_id]
    def _parent_for_sub(self, sub_id):
        """Batch 107 (Manager 8 Dec, exact parent/sub-request correlation): the issued PARENT a window (sub-request) id belongs to, from the STORED membership of an issued package; the registry's own parent binding, when it names a parent, must NOT disagree (after a true restart the registry may hold no sub binding: stored membership, checked against the Gateway's outcomes, then decides); None when this id is not a member of any issued aggregate (a single-window call). Two parents claiming one sub id is ambiguous and refuses."""
        par = getattr(self._r, "_parent", {}).get(sub_id)
        found = {pid for pid, st in tuple(self._issued.items()) if sub_id in st[3].values()}
        allp = found | ({pid for pid, subs in self._durable_membership().items() if sub_id in subs} if self._dur is not None else set())      # R60: the DURABLE records count, including parents this process never recovered
        if len(allp) > 1: raise Refusal(sub_id, code="CONSUMER_RESPONSE_SUB_REQUEST_IN_MORE_THAN_ONE_PARENT")
        if par is not None and allp and par not in allp: raise Refusal(sub_id, code="CONSUMER_RESPONSE_SUB_REQUEST_FOREIGN_PARENT")      # the registry names one parent, the issued record another: never answered
        if par is not None and par not in self._issued and self._dur is not None and self._dur.get("issue/package/" + par) is not None: self.recover(par); found = {pid for pid, st in tuple(self._issued.items()) if sub_id in st[3].values()}
        if not found: return None
        if len(found) != 1: raise Refusal(sub_id, code="CONSUMER_RESPONSE_SUB_REQUEST_IN_MORE_THAN_ONE_PARENT")
        pid = next(iter(found))
        if par is not None and par != pid: raise Refusal(sub_id, code="CONSUMER_RESPONSE_SUB_REQUEST_FOREIGN_PARENT")
        return pid
    def readback(self, request_id, consumer_id, package, context, outcome=None):
        if isinstance(request_id, str) and request_id in self._r._m and request_id in getattr(self._r, "_parent", {}): raise Refusal(request_id, code="CONSUMER_RESPONSE_REQUEST_ID_BOTH_DIRECT_AND_SUB_REQUEST")      # R60: one role per id; a direct record is never preferred over the original parent
        st = self._issued.get(request_id); sub_of = None
        if st is None and self._dur is not None and self._dur.get("issue/package/" + request_id) is not None: self.recover(request_id); st = self._issued.get(request_id)
        if st is None:
            pid = self._parent_for_sub(request_id)      # the ordinary FW desk and ML consume pass the WINDOW (sub-request) id: it resolves to its issued parent, never to another
            if pid is None:
                if self._dur is not None and isinstance(request_id, str) and request_id in self.issued_sub_request_ids(): raise Refusal(request_id, code="CONSUMER_RESPONSE_PARENT_NOT_RECOVERED_HELD")      # O-22 (Manager 8 Dec): the durable record shows this id IS a member of an issued package, but its authoritative parent is not recovered in this process: automatic use is HELD (parentage is never guessed; recover the parent, then read back)
                raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
            sub_of, st = request_id, self._issued[pid]; request_id = pid
        pkg, m, pins, subs, dhs = st
        if sub_of is None and self._owners({request_id})[request_id] - {request_id}: raise Refusal(request_id, code="CONSUMER_RESPONSE_REQUEST_ID_BOTH_DIRECT_AND_SUB_REQUEST")      # R60: a directly issued id that ANOTHER parent (cache, registry binding or durable record) owns as a sub-request is never answered as a direct record
        # Also inspect every child when the caller supplies the parent ID.
        self._check_ownership(request_id, subs.values())
        if consumer_id != m.consumer: raise Refusal(repr(consumer_id), code="CONSUMER_RESPONSE_FOREIGN_CONSUMER")
        if not (isinstance(context, dict) and set(context) == {"build", "run", "attempt", "policy"}): raise Refusal("context", code="CONSUMER_RESPONSE_CONTEXT_NOT_SUPPLIED_HELD")
        for f in ("build", "run", "attempt", "policy"):
            if not exact_equal(context[f], getattr(m, f)): raise Refusal(f, code="CONSUMER_RESPONSE_CONTEXT_MISMATCH:" + f.upper())
        if not exact_equal(package, pkg): raise Refusal(request_id, code="CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE")      # R58: exact content (an alias such as query_asof 15.0 / True is not the issued package)
        self._check_recorded(m, pins, self._mixed.get(request_id))      # G4: readback re-derives the view's vintage classification from the PINNED outcomes and compares it to the declaration recorded at issue
        sel = selected_policy(list(pins.values()), pkg.resolver_policy); xr = sel if self._pstat.get(request_id) == GOVERNED_EXACT else None
        CR.check_response(m, pkg, **self._kw(m, xr))
        if self._full(m):                                         # re-derive every p321 field from the PINNED outcomes + the CURRENT gateway watermark and compare to the issued package
            now = self._fields(m, [(k, o.entry) for k, o in pins.items() if isinstance(o, G.Binding)], pkg.resolver_policy, xr); ec = self._event_context(m)
            for f, v in now.items():
                if f != "watermarks" and getattr(pkg, f) != v: raise Refusal(f, code="CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:" + f.upper())
            if (pkg.event_context, pkg.coverage_state) != ec: raise Refusal("event_context", code="CONSUMER_RESPONSE_FULL_FIELD_CHANGED_SINCE_ISSUE:EVENT_CONTEXT")
        for k, o in pins.items():
            now = self._outcome(subs[k], m.consumer)
            if now is not o: raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_CHANGED_SINCE_ISSUE")
            if isinstance(o, G.Binding):
                if _hex(o.delivered_feature_hash) != dhs[k]: raise Refusal(repr(k), code="CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED")
                if self._formula(o.entry) != next(e[2] for e in pkg.features if e[:2] == k): raise Refusal(repr(k), code="CONSUMER_RESPONSE_FORMULA_IDENTITY_CHANGED")
        if outcome is not None and not any(outcome is o for o in pins.values()): raise Refusal(request_id, code="CONSUMER_RESPONSE_OUTCOME_NOT_IN_ISSUED_PACKAGE")
        if outcome is not None and sub_of is not None and not any(subs[k] == sub_of and pins[k] is outcome for k in pins): raise Refusal(sub_of, code="CONSUMER_RESPONSE_OUTCOME_NOT_THIS_WINDOWS")      # a window readback names THAT window's own pinned outcome, not a sibling's
        return pkg
