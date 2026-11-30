"""R56: Registry s12 Consumer Gateway request/response generic checks (SUPPLIED vocabularies/hasher; no wire/hash layout). Honest genuine + each source prohibition refused + mutants."""
import dataclasses, hashlib, json, unittest
from stage_a.errors import Refusal
from stage_a.gateway import consumer_request as CR
LA, MB = frozenset({"CAUSAL_ONLY"}), frozenset({"REFUSE"})
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def req(**k):
    d = dict(consumer="FW", build="b", policy="p", purpose="x", run="r", attempt="a", instrument="XAUUSD", timeframes=("H4", "D1"), horizon="h", asof_interval=(10, 20), features=(("F1", 1, "REQUIRED"), ("F2", 1, "OPTIONAL")), vintage_requirements=(), event_context_request=(), source_provider_constraints=(), missingness_behavior="REFUSE", cross_instrument_permission=False, label_access_class="CAUSAL_ONLY"); d.update(k); return CR.ConsumerRequestManifest(**d)
H = lambda c: hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()
def content(r): return {k: v for k, v in dataclasses.asdict(r).items() if k != "package_hash"}
def resp(**k):
    d = dict(request_policy="p", resolver_policy="rp", instrument="XAUUSD", timeframes=("D1", "H4"), query_asof=15, features=(("F1", 1, "fh", None), ("F2", 1, "fh2", None)), omissions=(), package_hash="")
    d.update(k); r = CR.ResponsePackage(**d); return dataclasses.replace(r, package_hash=H(content(r))) if "package_hash" not in k else r
def chk(rq=None, rs=None, **k):
    kw = dict(hasher=H, content_of=content, successor_of=lambda f, v: None, label_access_classes=LA, missingness_behaviors=MB); kw.update(k); return code(CR.check_response, rq or req(), rs or resp(), **kw)
class Req(unittest.TestCase):
    def test_genuine_and_every_field_is_required(self):
        self.assertIsNone(chk()); self.assertEqual(set(CR.FIELDS), {f.name for f in dataclasses.fields(CR.ConsumerRequestManifest)})
        for f in ("consumer", "build", "policy", "purpose", "run", "attempt", "instrument", "horizon", "missingness_behavior", "label_access_class"): self.assertEqual(code(req(**{f: ""}).validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_FIELD_MISSING", f)
        for f in ("timeframes", "asof_interval", "features"): self.assertEqual(code(req(**{f: ()}).validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_FIELD_MISSING", f)
        for f in ("vintage_requirements", "event_context_request", "source_provider_constraints"): self.assertEqual(code(req(**{f: None}).validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_FIELD_MISSING", f)
        self.assertEqual(code(req(cross_instrument_permission=None).validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_FIELD_MISSING")
    def test_vocabularies_are_supplied_not_defaulted(self):
        self.assertEqual(code(req().validate, label_access_classes=frozenset(), missingness_behaviors=MB), "CONSUMER_REQUEST_VOCABULARY_NOT_SUPPLIED_HELD"); self.assertEqual(code(req().validate, label_access_classes=None, missingness_behaviors=MB), "CONSUMER_REQUEST_VOCABULARY_NOT_SUPPLIED_HELD")
        self.assertEqual(code(req(label_access_class="OUTCOME").validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_LABEL_ACCESS_CLASS_UNKNOWN"); self.assertEqual(code(req(missingness_behavior="X").validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_MISSINGNESS_BEHAVIOR_UNKNOWN")
        for bad in (dict(features=(("F1", 1, "MUST"),)), dict(features=(("F1", 1, "REQUIRED"), ("F1", 1, "OPTIONAL"))), dict(features=(("F1", "1", "REQUIRED"),))): self.assertIn(code(req(**bad).validate, label_access_classes=LA, missingness_behaviors=MB), ("CONSUMER_REQUEST_FEATURE_ENTRY_INVALID", "CONSUMER_REQUEST_FEATURE_DUPLICATE"))
        for bad in (dict(asof_interval=(20, 10)), dict(asof_interval=(1, 2, 3)), dict(asof_interval=("a", "b"))): self.assertEqual(code(req(**bad).validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_ASOF_INTERVAL_INVALID")
        self.assertEqual(code(req(timeframes=("H4", "H4")).validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_TIMEFRAMES_INVALID")
    def test_no_silent_substitution_and_required_fail_closed(self):
        self.assertEqual(chk(rs=resp(instrument="EURUSD")), "CONSUMER_RESPONSE_INSTRUMENT_SUBSTITUTED"); self.assertEqual(chk(rs=resp(timeframes=("H4", "H1"))), "CONSUMER_RESPONSE_TIMEFRAME_SUBSTITUTED"); self.assertEqual(chk(rs=resp(timeframes=("H4",))), "CONSUMER_RESPONSE_TIMEFRAME_SUBSTITUTED")
        self.assertEqual(chk(rs=resp(query_asof=21)), "CONSUMER_RESPONSE_ASOF_OUTSIDE_REQUEST"); self.assertEqual(chk(rs=resp(request_policy="q")), "CONSUMER_RESPONSE_REQUEST_POLICY_MISMATCH"); self.assertEqual(chk(rs=resp(resolver_policy="")), "CONSUMER_RESPONSE_RESOLVER_POLICY_MISSING")
        self.assertEqual(chk(rs=resp(features=(("F1", 2, "fh", None), ("F2", 1, "fh2", None)))), "CONSUMER_RESPONSE_FEATURE_NOT_REQUESTED")            # silently substituted version
        self.assertEqual(chk(rs=resp(features=(("F1", 1, "a", None), ("F1", 1, "a", None)))), "CONSUMER_RESPONSE_FEATURE_DUPLICATE")
        self.assertEqual(chk(rs=resp(features=(("F2", 1, "fh2", None),))), "CONSUMER_RESPONSE_REQUIRED_FEATURE_UNAVAILABLE"); self.assertEqual(chk(rs=resp(features=(("F2", 1, "fh2", None),), omissions=(("F1", 1, "MISSING"),))), "CONSUMER_RESPONSE_REQUIRED_FEATURE_UNAVAILABLE")
    def test_optional_omission_needs_a_record_and_manifest_permission(self):
        one = dict(features=(("F1", 1, "fh", None),))
        self.assertEqual(chk(rs=resp(**one)), "CONSUMER_RESPONSE_SILENT_FEATURE_OMISSION"); self.assertEqual(chk(rs=resp(omissions=(("F2", 1, "STALE"),), **one)), "CONSUMER_RESPONSE_DEGRADATION_NOT_PERMITTED_BY_MANIFEST")
        self.assertIsNone(chk(rs=resp(omissions=(("F2", 1, "STALE"),), **one), optional_degradation_permitted=True))
        self.assertEqual(chk(rs=resp(omissions=(("F9", 1, "X"),), **one), optional_degradation_permitted=True), "CONSUMER_RESPONSE_OMISSION_NOT_A_MISSING_REQUESTED_FEATURE"); self.assertEqual(chk(rs=resp(omissions=(("F1", 1, "X"),)), optional_degradation_permitted=True), "CONSUMER_RESPONSE_OMISSION_NOT_A_MISSING_REQUESTED_FEATURE")
    def test_successor_relationship_reference_and_hash_and_ports(self):
        succ = lambda f, v: "REL-1" if (f, v) == ("F2", 1) else None
        self.assertEqual(chk(successor_of=succ), "CONSUMER_RESPONSE_SUCCESSOR_RELATIONSHIP_REFERENCE_MISSING"); self.assertEqual(chk(rs=resp(features=(("F1", 1, "fh", None), ("F2", 1, "fh2", "REL-X"))), successor_of=succ), "CONSUMER_RESPONSE_SUCCESSOR_RELATIONSHIP_REFERENCE_MISSING")
        self.assertIsNone(chk(rs=resp(features=(("F1", 1, "fh", None), ("F2", 1, "fh2", "REL-1"))), successor_of=succ))
        self.assertEqual(chk(rs=dataclasses.replace(resp(), package_hash="0" * 64)), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH"); self.assertEqual(chk(rs=dataclasses.replace(resp(), package_hash="")), "CONSUMER_RESPONSE_SHAPE_INVALID")
        self.assertEqual(chk(rs=dataclasses.replace(resp(), query_asof=16)), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")      # content changed after hashing
        for p in ("hasher", "content_of", "successor_of"): self.assertEqual(chk(**{p: None}), "CONSUMER_RESPONSE_PORTS_NOT_SUPPLIED_HELD")
    def test_mutable_or_malformed_response_is_pinned_before_ports_and_typed(self):
        base = resp(); fh = lambda: H(content(base))
        # (1) callback mutates the supplied mutable list to smuggle an unrequested feature; the pinned body is what is checked AND hashed
        lst = CR.ResponsePackage("p", "rp", "XAUUSD", ("D1", "H4"), 15, [("F1", 1, "fh", None), ("F2", 1, "fh2", None)], (), "")
        evil = dataclasses.replace(lst, package_hash=H(content(dataclasses.replace(lst, features=(("FOREIGN", 1, "fh", None), ("F2", 1, "fh2", None))))))
        def content_of(r):
            try: r.features[0] = ("FOREIGN", 1, "fh", None)
            except TypeError: pass
            return content(r)
        self.assertEqual(chk(rs=evil, content_of=content_of), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")
        ok = dataclasses.replace(lst, package_hash=H(content(resp())))      # a mutable-list response with an honest hash is accepted only as detached tuples
        self.assertIsNotNone(CR.check_response(req(), ok, hasher=H, content_of=content, successor_of=lambda f, v: None, label_access_classes=LA, missingness_behaviors=MB))
        # (2) typed shape: bool as version, missing/empty formula hash, wrong containers
        for bad in (dict(features=(("F1", True, "", None), ("F2", 1, None, None))), dict(features=(("F1", 1, "", None), ("F2", 1, "x", None))), dict(features=(("F1", 1, "fh", 5), ("F2", 1, "x", None))), dict(features="ab"), dict(timeframes="H4"), dict(omissions=(("F2", True, "R"),)), dict(query_asof=True)):
            self.assertIn(chk(rs=resp(package_hash=H({}), **bad)), ("CONSUMER_RESPONSE_FEATURE_ENTRY_INVALID", "CONSUMER_RESPONSE_SHAPE_INVALID", "CONSUMER_RESPONSE_OMISSION_INVALID"), bad)
        self.assertEqual(code(CR.check_response, req(), None, hasher=H, content_of=content, successor_of=lambda f, v: None, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_RESPONSE_SHAPE_INVALID")
        calls = []; chk(rs=resp(features=(("F1", True, "", None),), package_hash=H({})), successor_of=lambda f, v: calls.append(1)); self.assertEqual(calls, [])        # malformed shape refuses BEFORE callbacks
    def test_port_drift_is_refused_and_unchanged_cached_objects_pass(self):
        import itertools; n = itertools.count()
        self.assertEqual(chk(successor_of=lambda f, v: "R%d" % next(n)), "CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
        self.assertEqual(chk(content_of=lambda r: {**content(r), "n": next(n)}), "CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
        self.assertEqual(chk(hasher=lambda c: "h%d" % next(n)), "CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
        cached = content(resp()); self.assertIsNone(chk(content_of=lambda r: cached)); r0 = resp(); self.assertIsNone(chk(rs=r0)); self.assertIsNone(chk(rs=r0))
class Wired(unittest.TestCase):
    """The REAL SimulatedGateway.resolve route with an issued-request ManifestRegistry (correlation before any effect). Codecs are SUPPLIED test mappings; byte encodings are not a source claim."""
    def _gw(self, require=False):
        from . import test_boundaries as TB
        st = TB.C.ChainStatusAuthority(); gw = TB.G.SimulatedGateway(TB.T, st, allow_uncommitted_status=True, watermark=100, allow_shape_only_health=True); mv = (TB.I, "f1", TB.I, TB.I, "m1")
        st.append(TB.C.StatusFact(mv, 1, TB.C.CURRENT, 1, False)); gw.publish(TB._row(instr=TB.I))
        gw.request_manifests = CR.ManifestRegistry(label_access_classes=LA, missingness_behaviors=MB, feature_key_of=lambda e: (e.feature_id.hex(), int(e.feature_version[1:])), instrument_of=lambda b: {TB.I: "XAUUSD", TB.J: "EURUSD"}.get(b, "?"), timeframe_of=lambda b: {TB.I: "H4"}.get(b, "?"), require=require)
        return TB, gw
    def _m(self, TB, **k): return req(features=((TB.I.hex(), 1, "REQUIRED"),), timeframes=("H4",), **k)
    def test_genuine_foreign_missing_retry_restart(self):
        TB, gw = self._gw(); m = self._m(TB); gw.request_manifests.register("q1", m); reg = gw.request_manifests
        ok = gw.resolve("q1", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"); self.assertIsInstance(ok, TB.G.Binding); self.assertIs(gw.resolve("q1", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), ok)   # retry: stored outcome
        for cid in (None, "ML"): self.assertEqual(code(gw.resolve, "q1", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id=cid), "CONSUMER_REQUEST_FOREIGN_CONSUMER")             # even a stored retry is not served to a foreign consumer
        reg.register("q2", m); self.assertEqual(code(gw.resolve, "q2", TB._entry(), TB.J, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), "CONSUMER_REQUEST_INSTRUMENT_NOT_IN_MANIFEST")
        self.assertEqual(code(gw.resolve, "q2", TB._entry(), TB.I, TB.J, 3, 50, TB._health(), True, consumer_id="FW"), "CONSUMER_REQUEST_TIMEFRAME_NOT_IN_MANIFEST")
        self.assertEqual(code(gw.resolve, "q2", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW", target_instrument=TB.J), "CONSUMER_REQUEST_CROSS_INSTRUMENT_NOT_PERMITTED")
        reg.register("q3", self._m(TB).__class__(**{**dataclasses.asdict(m), "features": ((TB.J.hex(), 1, "REQUIRED"),)})); self.assertEqual(code(gw.resolve, "q3", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), "CONSUMER_REQUEST_FEATURE_NOT_IN_MANIFEST")
        reg.register("q4", self._m(TB).__class__(**{**dataclasses.asdict(m), "features": ((TB.I.hex(), 1, "PREFERRED"),)})); self.assertEqual(code(gw.resolve, "q4", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), "CONSUMER_REQUEST_CLASS_MAPPING_UNDEFINED_HELD")
        reg.register("q5", self._m(TB).__class__(**{**dataclasses.asdict(m), "features": ((TB.I.hex(), 1, "OPTIONAL"),)})); self.assertEqual(code(gw.resolve, "q5", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), "CONSUMER_REQUEST_REQUIREMENT_CLASS_MISMATCH")
        self.assertEqual(code(reg.register, "q1", dataclasses.replace(m, run="other")), "CONSUMER_REQUEST_ID_REBOUND_TO_DIFFERENT_MANIFEST"); self.assertIsNone(reg.register("q1", m))
        self.assertIsNone(gw._outcomes.get("q2")); self.assertEqual(sorted(gw._outcomes), ["q1"])                                           # refusals left no outcome
        # unmanifested request on a non-requiring registry is the legacy path (named, unchanged); a requiring registry fails closed, also after a 'restart' (new gateway + registry in this process)
        self.assertIsInstance(gw.resolve("legacy", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), TB.G.Binding)
        TB, gw2 = self._gw(require=True); self.assertEqual(code(gw2.resolve, "q1", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), "CONSUMER_REQUEST_MANIFEST_MISSING")
        gw2.request_manifests.register("q1", self._m(TB)); self.assertIsInstance(gw2.resolve("q1", TB._entry(), TB.I, TB.I, 3, 50, TB._health(), True, consumer_id="FW"), TB.G.Binding)
    def test_ports_and_registration_malformed(self):
        for bad in (dict(feature_key_of=None), dict(instrument_of=None), dict(timeframe_of=None), dict(require=1)):
            kw = dict(label_access_classes=LA, missingness_behaviors=MB, feature_key_of=lambda e: e, instrument_of=lambda b: b, timeframe_of=lambda b: b); kw.update(bad); self.assertEqual(code(CR.ManifestRegistry, **kw), "CONSUMER_REQUEST_REGISTRY_PORTS_NOT_SUPPLIED_HELD")
        r = CR.ManifestRegistry(label_access_classes=LA, missingness_behaviors=MB, feature_key_of=lambda e: e, instrument_of=lambda b: b, timeframe_of=lambda b: b)
        self.assertEqual(code(r.register, "", req()), "CONSUMER_REQUEST_REGISTRATION_MALFORMED"); self.assertEqual(code(r.register, "q", None), "CONSUMER_REQUEST_REGISTRATION_MALFORMED"); self.assertEqual(code(r.register, "q", req(label_access_class="Z")), "CONSUMER_REQUEST_LABEL_ACCESS_CLASS_UNKNOWN")
    def test_window_route_is_correlated_too_and_a_foreign_consumer_identity_is_refused_before_the_final_store_is_touched(self):
        from .test_r35_window_resolution import gw as wgw, W1
        from .test_boundaries import _entry, _health, I, J
        g = wgw(); g.request_manifests = CR.ManifestRegistry(label_access_classes=LA, missingness_behaviors=MB, feature_key_of=lambda e: (e.feature_id.hex(), int(e.feature_version[1:])), instrument_of=lambda b: {I: "XAUUSD", J: "EURUSD"}.get(b, "?"), timeframe_of=lambda b: {I: "H4"}.get(b, "?"))
        g.request_manifests.register("w1", req(features=((I.hex(), 1, "REQUIRED"),), timeframes=("H4",)))
        self.assertEqual(code(g.resolve_window, "w1", dataclasses.replace(W1, consumer_id="ML") if dataclasses.is_dataclass(W1) else W1, _entry(), I, I, 3, 10, _health()), "CONSUMER_REQUEST_FOREIGN_CONSUMER"); self.assertEqual(g.final_store.evaluations, 0)
        self.assertEqual(code(g.resolve_window, "w1", W1, _entry(), J, I, 3, 10, _health()), "CONSUMER_REQUEST_INSTRUMENT_NOT_IN_MANIFEST"); self.assertEqual(g.final_store.evaluations, 0)
        self.assertEqual(type(g.resolve_window("w1", W1, _entry(), I, I, 3, 10, _health())).__name__, "Binding")
