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
        self.assertEqual(chk(rs=dataclasses.replace(resp(), package_hash="0" * 64)), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH"); self.assertEqual(chk(rs=dataclasses.replace(resp(), package_hash="")), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")
        self.assertEqual(chk(rs=dataclasses.replace(resp(), query_asof=16)), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")      # content changed after hashing
        for p in ("hasher", "content_of", "successor_of"): self.assertEqual(chk(**{p: None}), "CONSUMER_RESPONSE_PORTS_NOT_SUPPLIED_HELD")
