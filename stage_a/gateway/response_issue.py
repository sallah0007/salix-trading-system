"""R56: Gateway-owned ISSUED ResponsePackage + FW/ML readback (Registry s12-13, CURRENT; Coder read of the connector text export; cited by section, no copy).
Producer: `ResponseIssuer.issue(request_id, sub_ids)` builds the package FROM the real Gateway's stored outcomes for the issued request manifest's features (`ManifestRegistry`), checks it with `check_response`, stores it ONCE and pins the exact outcome objects.
Readback: `readback(request_id, consumer_id, package, context, outcome=None)` is called by the real FW desk / ML consumer route BEFORE their effects: issued-ness, consumer, build/run/attempt/policy correlation, identical package, re-check, pinned outcome identity and delivered hash, presented outcome membership.
SUPPLIED ports only: `hasher`, `content_of`, `successor_of` (no wire/hash layout), `reason_of` is the outcome's own reason string; the FORMULA identity of a delivered feature comes ONLY from the SUPPLIED `formula_identity_of(entry)` relationship port keyed to the actual delivered feature/version (the owning formula / accepted-manifest identity readback); it is NEVER derived from `delivered_feature_hash` (a hash of the FULL delivered entry) and never silently from quant_manifest_hash. A missing/None/blank answer refuses HELD. The delivered hash is kept as its OWN correlation in the issuer record, not as the formula identity.
Restart level: in-memory in one process. A fresh issuer holds NOTHING (it never re-derives an issued package); not durable cold recovery. A pass is never a gate clearance. Registry p320 (raw/semantic requirements) and p321 (full response fields) are NOT mapped: the package carries only the fields of `ResponsePackage`."""
from ..errors import Refusal
from . import consumer_request as CR
from . import contracts as G
def _hex(h): return h.hex() if isinstance(h, (bytes, bytearray)) else None
class ResponseIssuer:
    def __init__(self, *, gateway, registry, hasher, content_of, successor_of, formula_identity_of, resolver_policy, label_access_classes, missingness_behaviors, optional_degradation_permitted=False):
        if gateway is None or not isinstance(registry, CR.ManifestRegistry) or not (callable(hasher) and callable(content_of) and callable(successor_of) and callable(formula_identity_of)) or not isinstance(resolver_policy, str) or not resolver_policy: raise Refusal("ports", code="RESPONSE_ISSUER_PORTS_NOT_SUPPLIED_HELD")
        self._g, self._r, self._h, self._c, self._s, self._rp, self._la, self._mb, self._deg = gateway, registry, hasher, content_of, successor_of, resolver_policy, label_access_classes, missingness_behaviors, optional_degradation_permitted
        self._fid = formula_identity_of; self._issued = {}
    def bound_to(self, gateway):
        """True only for the Gateway this issuer reads AND whose registered manifests are this issuer's registry: a foreign issuer (own gateway/registry, own valid package) cannot certify a route it does not own."""
        return self._g is gateway and getattr(gateway, "request_manifests", None) is self._r
    def _formula(self, entry):
        f = self._fid(entry)
        if not (isinstance(f, str) and f): raise Refusal(repr((entry.feature_id.hex(), entry.feature_version)), code="RESPONSE_ISSUE_FORMULA_IDENTITY_HELD")
        if self._fid(entry) != f: raise Refusal("formula", code="RESPONSE_ISSUE_FORMULA_IDENTITY_DRIFTS")
        return f
    def _kw(self): return dict(hasher=self._h, content_of=self._c, successor_of=self._s, optional_degradation_permitted=self._deg, label_access_classes=self._la, missingness_behaviors=self._mb)
    def _outcome(self, sub, consumer):
        o = self._g.outcome(sub, consumer)
        return o if o is not None else self._g.outcome(sub)
    def issue(self, request_id, sub_ids, *, query_asof):
        m = self._r._m.get(request_id)
        if m is None: raise Refusal(request_id, code="CONSUMER_REQUEST_MANIFEST_MISSING")
        keys = {e[:2] for e in m.features}
        if not isinstance(sub_ids, dict) or set(sub_ids) != keys: raise Refusal(request_id, code="RESPONSE_ISSUE_SUB_REQUEST_MAP_NOT_THE_MANIFEST_FEATURES")
        done = self._issued.get(request_id)
        if done is not None:
            if done[1] != m or done[3] != dict(sub_ids) or done[0].query_asof != query_asof: raise Refusal(request_id, code="RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY")
            return done[0]                                      # genuine retry: the identical stored package
        feats, oms, pins, dhs = [], [], {}, {}
        for k in sorted(keys):
            o = self._outcome(sub_ids[k], m.consumer)
            if o is None: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED")
            if isinstance(o, G.Binding):
                dh = _hex(o.delivered_feature_hash)
                if not dh: raise Refusal(repr(k), code="RESPONSE_ISSUE_DELIVERED_HASH_MISSING")
                if self._r._fk(o.entry) != k: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_IS_NOT_THE_REQUESTED_FEATURE")
                feats.append((k[0], k[1], self._formula(o.entry), self._s(k[0], k[1]))); pins[k] = o; dhs[k] = dh
            elif isinstance(o, G.NonDeliveryResolution):
                if not o.reason: raise Refusal(repr(k), code="RESPONSE_ISSUE_OMISSION_REASON_MISSING")
                oms.append((k[0], k[1], o.reason)); pins[k] = o
            else: raise Refusal(repr(k), code="RESPONSE_ISSUE_OUTCOME_KIND_UNSUPPORTED")
        pkg = CR.ResponsePackage(m.policy, self._rp, m.instrument, tuple(sorted(m.timeframes)), query_asof, tuple(feats), tuple(oms), "x")
        import dataclasses; pkg = dataclasses.replace(pkg, package_hash=self._h(self._c(pkg)))
        CR.check_response(m, pkg, **self._kw())                 # required unavailable / silent omission / successor reference refuse BEFORE storing
        self._issued[request_id] = (pkg, m, pins, dict(sub_ids), dhs); return pkg
    def readback(self, request_id, consumer_id, package, context, outcome=None):
        st = self._issued.get(request_id)
        if st is None: raise Refusal(request_id, code="CONSUMER_RESPONSE_NOT_ISSUED")
        pkg, m, pins, subs, dhs = st
        if consumer_id != m.consumer: raise Refusal(repr(consumer_id), code="CONSUMER_RESPONSE_FOREIGN_CONSUMER")
        if not (isinstance(context, dict) and set(context) == {"build", "run", "attempt", "policy"}): raise Refusal("context", code="CONSUMER_RESPONSE_CONTEXT_NOT_SUPPLIED_HELD")
        for f in ("build", "run", "attempt", "policy"):
            if context[f] != getattr(m, f): raise Refusal(f, code="CONSUMER_RESPONSE_CONTEXT_MISMATCH:" + f.upper())
        if package != pkg: raise Refusal(request_id, code="CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE")
        CR.check_response(m, pkg, **self._kw())
        for k, o in pins.items():
            now = self._outcome(subs[k], m.consumer)
            if now is not o: raise Refusal(repr(k), code="CONSUMER_RESPONSE_OUTCOME_CHANGED_SINCE_ISSUE")
            if isinstance(o, G.Binding):
                if _hex(o.delivered_feature_hash) != dhs[k]: raise Refusal(repr(k), code="CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED")
                if self._formula(o.entry) != next(e[2] for e in pkg.features if e[:2] == k): raise Refusal(repr(k), code="CONSUMER_RESPONSE_FORMULA_IDENTITY_CHANGED")
        if outcome is not None and not any(outcome is o for o in pins.values()): raise Refusal(request_id, code="CONSUMER_RESPONSE_OUTCOME_NOT_IN_ISSUED_PACKAGE")
        return pkg
