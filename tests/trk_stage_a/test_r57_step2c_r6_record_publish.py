"""R57 step 2C (Manager disposition 22:09, #408): R6 record/publish candidate controls (R6Plan NL-0358/0359/0360 as dispositioned: CANDIDATE REVIEW TESTS, no gate cleared). Exercises the NORMAL candidate interfaces
(News Hub V2 record checks, stored-context resolver route, Gateway H2 delivery) per field/identity rather than through the shared bypass-oracle rows. ABSENT, pinned as such and NOT invented: a run/build binding field on the
delivered context (no source-defined Tracker field name is implemented; its producer is the FW/Builder run-build binding record, a cross-component dependency), the package identity/hash for context (HELD in the Gateway module)."""
import unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.context import news_hub_v2 as N
from stage_a.gateway import context_delivery as CD
from .test_r55_gateway_context_delivery import Route as _R, CTX, code as gcode
from .test_r13_context_resolver import ev, daily
from .test_r11_both import lane

def code(f, *a, **k):
    try: f(*a, **k)
    except (Refusal, IntegrityFailure) as e: return getattr(e, "code", type(e).__name__)

class RecordFields(unittest.TestCase):
    def test_every_single_required_event_and_daily_field_individually_is_enforced(self):
        for group in N.EVENT_REQUIRED:
            for name in group:
                r = ev(); r.pop(name, None)
                if all(n not in r for n in group): self.assertEqual(code(N.check_event_record, r), "EVENT_RECORD_FIELD_MISSING", name)
        for name in N.DAILY_REQUIRED:
            r = daily(); r.pop(name, None)
            self.assertEqual(code(N.check_daily_record, r), "DAILY_RECORD_FIELD_MISSING", name)
            r = daily(); r[name] = None; self.assertEqual(code(N.check_daily_record, r), "DAILY_RECORD_FIELD_MISSING", name)      # an explicit None is absence, never a value
    def test_a_record_not_a_dict_or_empty_is_refused_not_defaulted(self):
        for bad in (None, [], "E1", {}): self.assertIsNotNone(code(N.check_event_record, bad), bad)

class PublishRoute(unittest.TestCase):
    store = _R.store; bind = _R.bind      # fixtures borrowed; the borrowed class itself is removed below so its own tests are not collected twice
    def test_delivered_refs_are_exactly_the_usable_stored_events_and_a_withheld_event_is_never_a_ref(self):
        late = ev("E2", ACTUAL_VALUE="1", ACTUAL_PUBLICLY_AVAILABLE_AT=3, ACTUAL_SALIX_RECEIVED_AT=30, ACTUAL_AVAILABLE_ASOF=30)
        s = self.store(evs=("E1",)); s.put(late)
        o = self.bind(s, event_idents=["E1", "E2"])
        self.assertEqual(o["h2"]["EVENT_RECORD_REFS"], ["E1"]); self.assertEqual([w[0] for w in o["withheld"]], ["E2"])
    def test_h2_carries_only_source_named_fields_and_no_run_or_build_binding_is_invented(self):
        o = self.bind(self.store(), h1=lane("FW", **CTX))
        ks = set(o["h2"]); self.assertEqual(ks & {"RUN_ID", "BUILD_ID", "RUN_BUILD_BINDING", "BUILD_RUN_ID", "FW_RUN_ID"}, set())   # ABSENT: pinned, not simulated; adding one needs the source-named field and its producer (FW/Builder)
        self.assertTrue({"CONSUMER_BINDING_ID", "AVAILABLE_ASOF", "EVENT_RECORD_REFS", "COVERAGE_STATE", "COVERAGE_BASIS"} <= ks)
        self.assertEqual(o["h2"]["CONSUMER_BINDING_ID"], lane("FW", **CTX)["CONSUMER_BINDING_ID"])
    def test_a_consumer_cannot_obtain_context_without_a_bound_resolver_or_with_a_forged_ref(self):
        self.assertEqual(gcode(CD.bind_event_context, None, lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=["E1"], window_start=1, window_end=9), "H2_CONTEXT_RESOLVER_PORT_UNBOUND_HELD")
        s = self.store(); forged = lambda *a: {"verdict": "USABLE", "daily_context": {"CONTEXT_REQUIREMENT_CLASS": "REQUIRED"}, "used_event_refs": ["E1"], "withheld": []}
        self.assertEqual(gcode(CD.bind_event_context, forged, lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=["E1"], window_start=1, window_end=9), "H2_CONTEXT_RESOLVER_RESULT_INVALID")   # an incomplete resolver result cannot produce H2
del _R
if __name__ == "__main__": unittest.main()
