"""R56 Registry p320/p321 full request/response duties (optional fields; legacy unchanged; require_full HELD/refuse before effects). Structural only: no wire/hash layout or vocabulary invented."""
import dataclasses, unittest
from stage_a.gateway import consumer_request as CR
from tests.trk_stage_a.test_r56_consumer_request import req, resp, chk, code, H, content, LA, MB
KINDS = frozenset({"RAW", "SEMANTIC"})
PH = {"p": "h-p", "rp": "h-rp"}
def full(**k):
    d = dict(request_policy_hash="h-p", resolver_policy_hash="h-rp", watermarks=("w1",), snapshots=(("H4", "s1"), ("D1", "s2")),
             lineage=(("F1", 1, "L1"), ("F2", 1, "L2")), event_context=(), coverage_state="NONE_REQUESTED", tie_break=(("F1", 1, "T1"),))
    d.update(k); return resp(**d)
RQ = lambda **k: req(raw_semantic_requirements=(("F1", 1, "RAW"), ("F2", 1, "SEMANTIC")), **k)
def fchk(rq=None, rs=None, **k):
    kw = dict(require_full=True, raw_semantic_kinds=KINDS, policy_hash_of=PH.get, watermarks_current=lambda w: w == "w1"); kw.update(k)
    return chk(rq or RQ(), rs or full(), **kw)
class Full(unittest.TestCase):
    def test_genuine_and_legacy_unchanged(self):
        self.assertIsNone(fchk()); self.assertIsNone(chk())                       # legacy path (no require_full) still passes legacy bodies
        self.assertEqual(chk(rs=resp(), require_full=True, raw_semantic_kinds=KINDS), "CONSUMER_REQUEST_RAW_SEMANTIC_NOT_CARRIED_HELD")
        self.assertEqual(fchk(rq=req()), "CONSUMER_REQUEST_RAW_SEMANTIC_NOT_CARRIED_HELD")
    def test_missing_p321_field_each_held(self):
        for f in ("request_policy_hash", "resolver_policy_hash", "watermarks", "snapshots", "lineage", "event_context", "coverage_state", "tie_break"):
            self.assertEqual(fchk(rs=full(**{f: None})), "CONSUMER_RESPONSE_P321_FIELD_NOT_CARRIED_HELD", f)
    def test_ports_must_be_supplied_and_failing_is_refused(self):
        self.assertEqual(fchk(policy_hash_of=None), "CONSUMER_RESPONSE_POLICY_HASH_PORT_NOT_SUPPLIED_HELD"); self.assertEqual(fchk(watermarks_current=None), "CONSUMER_RESPONSE_WATERMARK_CURRENTNESS_PORT_NOT_SUPPLIED_HELD")
        self.assertEqual(fchk(policy_hash_of=lambda p: None), "CONSUMER_RESPONSE_REQUEST_POLICY_HASH_UNRESOLVED_HELD")
        self.assertEqual(fchk(rs=full(request_policy_hash="x")), "CONSUMER_RESPONSE_REQUEST_POLICY_HASH_MISMATCH"); self.assertEqual(fchk(rs=full(resolver_policy_hash="x")), "CONSUMER_RESPONSE_RESOLVER_POLICY_HASH_MISMATCH")
        self.assertEqual(fchk(watermarks_current=lambda w: False), "CONSUMER_RESPONSE_WATERMARK_NOT_CURRENT"); self.assertEqual(fchk(watermarks_current=lambda w: 1), "CONSUMER_RESPONSE_WATERMARK_NOT_CURRENT")
        n = iter(range(9)); self.assertEqual(fchk(policy_hash_of=lambda p: "h%d" % next(n)), "CONSUMER_RESPONSE_PORT_RESULT_DRIFTS")
        self.assertEqual(fchk(rs=full(watermarks=())), "CONSUMER_RESPONSE_WATERMARKS_MISSING")
    def test_snapshots_lineage_tiebreak_event_context(self):
        self.assertEqual(fchk(rs=full(snapshots=(("H4", "s1"),))), "CONSUMER_RESPONSE_SNAPSHOT_MISSING_FOR_TIMEFRAME"); self.assertEqual(fchk(rs=full(snapshots=(("H4", "s1"), ("D1", "s2"), ("H1", "s3")))), "CONSUMER_RESPONSE_SNAPSHOT_FOR_UNREQUESTED_TIMEFRAME")
        self.assertEqual(fchk(rs=full(lineage=(("F1", 1, "L1"),))), "CONSUMER_RESPONSE_LINEAGE_MISSING_FOR_DELIVERED_FEATURE"); self.assertEqual(fchk(rs=full(lineage=(("F1", 1, "L1"), ("F2", 1, "L2"), ("F9", 1, "L")))), "CONSUMER_RESPONSE_LINEAGE_FOR_NON_DELIVERED_FEATURE")
        self.assertEqual(fchk(rs=full(tie_break=(("F9", 1, "T"),))), "CONSUMER_RESPONSE_TIE_BREAK_FOR_NON_DELIVERED_FEATURE"); self.assertEqual(fchk(rs=full(tie_break=(("F1", 1, "T"), ("F1", 1, "U")))), "CONSUMER_RESPONSE_TIE_BREAK_DUPLICATE")
        self.assertEqual(fchk(rs=full(event_context=("E1",))), "CONSUMER_RESPONSE_EVENT_CONTEXT_NOT_REQUESTED")
        self.assertEqual(fchk(rq=RQ(event_context_request=("EV",))), "CONSUMER_RESPONSE_EVENT_CONTEXT_REQUESTED_BUT_NOT_COVERED"); self.assertIsNone(fchk(rq=RQ(event_context_request=("EV",)), rs=full(event_context=("E1",), coverage_state="COVERED")))
    def test_raw_semantic_request_side(self):
        for bad in ((("F1", 1, "X"),), (("F9", 1, "RAW"),), (("F1", 1, "RAW"), ("F1", 1, "SEMANTIC")), (), (("F1", "1", "RAW"),)):
            self.assertIn(code(req(raw_semantic_requirements=bad).validate, label_access_classes=LA, missingness_behaviors=MB, raw_semantic_kinds=KINDS), ("CONSUMER_REQUEST_RAW_SEMANTIC_ENTRY_INVALID", "CONSUMER_REQUEST_RAW_SEMANTIC_DUPLICATE", "CONSUMER_REQUEST_FIELD_MISSING"), bad)
        self.assertEqual(code(RQ().validate, label_access_classes=LA, missingness_behaviors=MB), "CONSUMER_REQUEST_RAW_SEMANTIC_VOCABULARY_NOT_SUPPLIED_HELD")
    def test_hash_still_binds_new_fields(self):
        r = full(); self.assertEqual(fchk(rs=dataclasses.replace(r, watermarks=("w1", "w1"))), "CONSUMER_RESPONSE_PACKAGE_HASH_MISMATCH")
