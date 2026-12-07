"""R56: Gateway-owned ISSUED ResponsePackage + FW/ML readback (Registry s12-13, CURRENT; Coder read of the connector text export; cited by section, no copy).
Producer: `ResponseIssuer.issue(request_id, sub_ids)` builds the package FROM the real Gateway's stored outcomes for the issued request manifest's features (`ManifestRegistry`), checks it with `check_response`, stores it ONCE and pins the exact outcome objects.
Readback: `readback(request_id, consumer_id, package, context, outcome=None)` is called by the real FW desk / ML consumer route BEFORE their effects: issued-ness, consumer, build/run/attempt/policy correlation, identical package, re-check, pinned outcome identity and delivered hash, presented outcome membership.
SUPPLIED ports only: `hasher`, `content_of`, `successor_of` (no wire/hash layout), `reason_of` is the outcome's own reason string; the FORMULA identity of a delivered feature comes ONLY from the SUPPLIED `formula_identity_of(entry)` relationship port keyed to the actual delivered feature/version (the owning formula / accepted-manifest identity readback); it is NEVER derived from `delivered_feature_hash` (a hash of the FULL delivered entry) and never silently from quant_manifest_hash. A missing/None/blank answer refuses HELD. The delivered hash is kept as its OWN correlation in the issuer record, not as the formula identity.
Restart level: in-memory in one process. A fresh issuer holds NOTHING (it never re-derives an issued package); not durable cold recovery. A pass is never a gate clearance. Registry p320 (raw/semantic requirements) and p321 (full response fields) are NOT mapped: the package carries only the fields of `ResponsePackage`."""
from ..errors import Refusal
from . import consumer_request as CR
from . import contracts as G
import dataclasses, json
GOVERNED_EXACT, REPLAY_ONLY, LEGACY = "GOVERNED_EXACT_REF", "GOVERNED_REPLAY_ONLY_ID_KEYED", "LEGACY_UNGOVERNED"      # package policy status (see `ResponseIssuer.policy_status`)
FULL_PORTS = ("snapshot_of", "lineage_of", "tie_break_of", "event_context_of", "policy_hash_of", "watermark_ref_of", "watermarks_current")
def _t(x): return tuple(_t(i) for i in x) if isinstance(x, (list, tuple)) else x
def _enc(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode("utf-8")
def _dec(b, code):
    try: o = json.loads(b.decode("utf-8"))
    except Exception: raise Refusal(code, code="DURABLE_ISSUE_RECORD_CORRUPT")
    if not isinstance(o, dict): raise Refusal(code, code="DURABLE_ISSUE_RECORD_CORRUPT")
    return o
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
class ResponseIssuer:
    def __init__(self, *, gateway, registry, hasher, content_of, successor_of, formula_identity_of, resolver_policy, label_access_classes, missingness_behaviors, optional_degradation_permitted=False, durable=None, full_source=None):
        if gateway is None or not isinstance(registry, CR.ManifestRegistry) or not (callable(hasher) and callable(content_of) and callable(successor_of) and callable(formula_identity_of)) or not isinstance(resolver_policy, str) or not resolver_policy: raise Refusal("ports", code="RESPONSE_ISSUER_PORTS_NOT_SUPPLIED_HELD")
        self._g, self._r, self._h, self._c, self._s, self._rp, self._la, self._mb, self._deg = gateway, registry, hasher, content_of, successor_of, resolver_policy, label_access_classes, missingness_behaviors, optional_degradation_permitted
        if full_source is not None and not all(callable(getattr(full_source, n, None)) for n in FULL_PORTS) or full_source is not None and not (isinstance(getattr(full_source, "raw_semantic_kinds", None), frozenset) and full_source.raw_semantic_kinds): raise Refusal("full_source", code="RESPONSE_ISSUER_FULL_SOURCE_INVALID")
        self._fs = full_source                      # OPTIONAL SUPPLIED p321 source readback (snapshot/lineage/tie-break/Event-Context/policy-hash/watermark ports). Used ONLY for a request whose manifest carries raw_semantic_requirements (the requested full path); the legacy path is untouched.
        if full_source is not None: full_source = _Guarded(full_source)
        self._fs = full_source
        self._fid = formula_identity_of; self._issued = {}; self._pstat = {}; self._dur = durable      # optional SUPPLIED object store (get / put_if_absent), e.g. storage.file_object_store.FileObjectStore
    def issued_sub_request_ids(self):
        """Readback over the EXISTING durable `issue/package/*` records (no new registry/key/checksum): the set of sub request ids already ISSUED. Each record is validated BEFORE it is trusted - the SUPPLIED hasher check (stale/changed body refuses), request id == key, sub_ids a duplicate-free list of [feature, version, non-blank str] whose (feature, version) population is EXACTLY the record's own manifest features. It does NOT require the final outcomes to exist (a lost outcome is the thing being checked). Any malformed/foreign/empty-population/stale record RAISES: a malformed record is never an absence, and the result is never silently empty because of one."""
        if self._dur is None: raise Refusal("durable", code="RESPONSE_ISSUE_DURABLE_STORE_NOT_SUPPLIED_HELD")
        out = set()
        for k in self._dur.list_prefix("issue/package/"):
            g = self._dur.get(k)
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
                out.update(e[2] for e in subs)
            except Refusal: raise
            except Exception: raise Refusal(k, code="DURABLE_ISSUE_RECORD_CORRUPT")
        return frozenset(out)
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
    def issue(self, request_id, sub_ids, *, query_asof):
        if request_id not in self._issued and self._dur is not None and self._dur.get("issue/package/" + request_id) is not None: self.recover(request_id)      # a durable record exists: never re-derive; rebuild and compare
        m = self._r._m.get(request_id)
        if m is None: raise Refusal(request_id, code="CONSUMER_REQUEST_MANIFEST_MISSING")
        self._need_full(m, request_id); keys = {e[:2] for e in m.features}
        if not isinstance(sub_ids, dict) or set(sub_ids) != keys: raise Refusal(request_id, code="RESPONSE_ISSUE_SUB_REQUEST_MAP_NOT_THE_MANIFEST_FEATURES")
        done = self._issued.get(request_id)
        if done is not None:
            if done[1] != m or done[3] != dict(sub_ids) or done[0].query_asof != query_asof: raise Refusal(request_id, code="RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY")
            return done[0]                                      # genuine retry: the identical stored package
        feats, oms, pins, dhs, ents = [], [], {}, {}, []
        for k in sorted(keys):
            o = self._outcome(sub_ids[k], m.consumer)
            if o is None: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED")
            if isinstance(o, G.Binding):
                dh = _hex(o.delivered_feature_hash)
                if not dh: raise Refusal(repr(k), code="RESPONSE_ISSUE_DELIVERED_HASH_MISSING")
                if self._r._fk(o.entry) != k: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_IS_NOT_THE_REQUESTED_FEATURE")
                feats.append((k[0], k[1], self._formula(o.entry), self._s(k[0], k[1]))); pins[k] = o; dhs[k] = dh; ents.append((k, o.entry))
            elif isinstance(o, G.NonDeliveryResolution):
                if not o.reason: raise Refusal(repr(k), code="RESPONSE_ISSUE_OMISSION_REASON_MISSING")
                oms.append((k[0], k[1], o.reason)); pins[k] = o
            else: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_KIND_UNSUPPORTED")
        sel = selected_policy([pins[k] for k in sorted(keys)], self._rp)      # BEFORE the package is built, hashed, checked or written: the governed policy comes from the stored outcomes, the configuration may only agree
        rp = sel.target_id.decode() if sel is not None else self._rp
        ex = {}
        if self._full(m):
            ex = self._fields(m, ents, rp, sel); ex["event_context"], ex["coverage_state"] = self._event_context(m)
        pkg = CR.ResponsePackage(m.policy, rp, m.instrument, tuple(sorted(m.timeframes)), query_asof, tuple(feats), tuple(oms), "x", **ex)
        import dataclasses; pkg = dataclasses.replace(pkg, package_hash=self._h(self._c(pkg)))
        CR.check_response(m, pkg, **self._kw(m, sel))                 # required unavailable / silent omission / successor reference refuse BEFORE storing
        if self._dur is not None: self._persist(request_id, m, pkg, sub_ids, dhs, sel)
        self._issued[request_id] = (pkg, m, pins, dict(sub_ids), dhs); self._pstat[request_id] = GOVERNED_EXACT if sel is not None else LEGACY; return pkg
    def _persist(self, request_id, m, pkg, sub_ids, dhs, sel=None):
        rec = {"request_id": request_id, "manifest": dataclasses.asdict(m), "package": dataclasses.asdict(pkg), "sub_ids": sorted([list(k) + [v] for k, v in sub_ids.items()]), "delivered": sorted([list(k) + [v] for k, v in dhs.items()])}
        if sel is not None: rec["governed_resolver_policy"] = dict(_ref_enc(sel), format=2)      # only a GOVERNED package carries it: a legacy package is written exactly as before
        rec["check"] = self._h(rec)                                                                  # SUPPLIED hasher over the record body (self-check only; no layout claim)
        data = _enc(rec); key = "issue/package/" + request_id
        self._dur.put_if_absent(key, data); got = self._dur.get(key)
        if got is None or got[0] != data: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_NOT_THE_ISSUED_ONE")            # unknown outcome / foreign winner: read back and compare
    def recover(self, request_id):
        """Rebuild one issued record from the durable store WITHOUT any retained in-process object: manifest re-registered, package re-checked, every pinned outcome re-read from THIS route's Gateway and compared to the recorded delivered hash / omission reason / formula identity."""
        if self._dur is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        got = self._dur.get("issue/package/" + request_id)
        if got is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        rec = _dec(got[0], request_id)
        try:
            check = rec.pop("check"); body_ok = check == self._h(rec)
            if not body_ok or rec["request_id"] != request_id: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
            m = CR.ConsumerRequestManifest(**{k: _t(v) for k, v in rec["manifest"].items()}); pkg = CR.ResponsePackage(**{k: _t(v) for k, v in rec["package"].items()})
            subs = {(a, b): c for a, b, c in rec["sub_ids"]}; dhs = {(a, b): c for a, b, c in rec["delivered"]}
        except Refusal: raise
        except Exception: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
        self._need_full(m, request_id); m.validate(label_access_classes=self._la, missingness_behaviors=self._mb, require_full=self._full(m), raw_semantic_kinds=self._fs.raw_semantic_kinds if self._full(m) else None)
        pins = {}
        for k, sub in subs.items():
            o = self._outcome(sub, m.consumer)
            if o is None: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED")
            if isinstance(o, G.Binding):
                if _hex(o.delivered_feature_hash) != dhs.get(k): raise Refusal(repr(k), code="CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED")
                if self._formula(o.entry) != next((e[2] for e in pkg.features if e[:2] == k), None): raise Refusal(repr(k), code="CONSUMER_RESPONSE_FORMULA_IDENTITY_CHANGED")
            elif not (isinstance(o, G.NonDeliveryResolution) and any(e[:2] == k and e[2] == o.reason for e in pkg.omissions)): raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_CHANGED_SINCE_ISSUE")
            pins[k] = o
        if set(subs) != {e[:2] for e in m.features}: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
        sel = selected_policy(list(pins.values()), pkg.resolver_policy)      # the recovered outcomes must still carry exactly the policy the package named (mixed / disagreeing / conflicting refuse)
        stat = self._classify(rec.get("governed_resolver_policy"), sel)
        CR.check_response(m, pkg, **self._kw(m, sel if stat == GOVERNED_EXACT else None))      # STAGE and validate everything BEFORE any registry/issued effect: a rejected record must leave both untouched
        self._r.register(request_id, m)                                                  # last step: refuses on a conflicting ALREADY registered manifest (never overwritten)
        self._issued[request_id] = (pkg, m, pins, subs, dhs); self._pstat[request_id] = stat; return pkg
    def retrieve_committed(self, request_id):
        """TECHNICAL cold retrieval of the ORIGINAL committed package from the durable record, with ZERO re-evaluations: no full-source port, no watermark/currentness lookup, no Gateway outcome read, no registry write and no store write (the bytes are untouched). Kept checks: the record's own self-check (supplied hasher), request id == key, the record decodes to this issuer's manifest/package types, the package's own hash, package<->manifest identity (policy, instrument, timeframes, feature population) and sub-request population, an already-registered manifest for this id equals the record's, and a current-format marker names the policy the package names. The result is a `CommittedRetrieval` (verified=False), never a package a consumer will accept: FW/ML use and historical checks still go through `recover`/`readback` and stay HELD while their evidence is missing or changed."""
        if self._dur is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        got = self._dur.get("issue/package/" + request_id)
        if got is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        rec = _dec(got[0], request_id)
        try:
            check = rec.pop("check")
            if check != self._h(rec) or rec["request_id"] != request_id: raise ValueError
            m = CR.ConsumerRequestManifest(**{k: _t(v) for k, v in rec["manifest"].items()}); pkg = CR.ResponsePackage(**{k: _t(v) for k, v in rec["package"].items()})
            subs = {(a, b): c for a, b, c in rec["sub_ids"]}; keys = {tuple(e[:2]) for e in m.features}
            if pkg.package_hash != self._h(self._c(pkg)) or (pkg.request_policy, pkg.instrument, tuple(sorted(pkg.timeframes))) != (m.policy, m.instrument, tuple(sorted(m.timeframes))): raise ValueError
            if {tuple(e[:2]) for e in pkg.features} | {tuple(e[:2]) for e in pkg.omissions} != keys or set(subs) != keys: raise ValueError
            mk = rec.get("governed_resolver_policy")
            if mk is not None and not (isinstance(mk, dict) and mk.get("format") == 2 and mk.get("id") == pkg.resolver_policy.encode().hex()): raise ValueError
        except Refusal: raise
        except Exception: raise Refusal(request_id, code="DURABLE_ISSUE_RECORD_CORRUPT")
        reg = self._r._m.get(request_id)
        if reg is not None and reg != m: raise Refusal(request_id, code="RESPONSE_ISSUE_RETRIEVED_MANIFEST_NOT_THE_REGISTERED_ONE")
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
    def readback(self, request_id, consumer_id, package, context, outcome=None):
        st = self._issued.get(request_id)
        if st is None and self._dur is not None and self._dur.get("issue/package/" + request_id) is not None: self.recover(request_id); st = self._issued.get(request_id)
        if st is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        pkg, m, pins, subs, dhs = st
        if consumer_id != m.consumer: raise Refusal(repr(consumer_id), code="CONSUMER_RESPONSE_FOREIGN_CONSUMER")
        if not (isinstance(context, dict) and set(context) == {"build", "run", "attempt", "policy"}): raise Refusal("context", code="CONSUMER_RESPONSE_CONTEXT_NOT_SUPPLIED_HELD")
        for f in ("build", "run", "attempt", "policy"):
            if context[f] != getattr(m, f): raise Refusal(f, code="CONSUMER_RESPONSE_CONTEXT_MISMATCH:" + f.upper())
        if package != pkg: raise Refusal(request_id, code="CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE")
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
        return pkg
