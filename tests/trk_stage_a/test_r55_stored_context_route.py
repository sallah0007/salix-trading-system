"""R55 (Root #195 finding 1): the integrated route stored Event/Context fact -> `get_for_semantic_use` (pinned raw bytes, detached validation, exact-None success) -> `news_hub_v2.resolve_context`. No raw-get fallback.
The codec is a TEST JSON encoding (NOT the D13 byte layout) and the validator is the structural `check_*` pair (NOT a complete governed factual-semantics validator); the real codec/validator instance qualification remains HELD."""
import json, unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.context import news_hub_v2 as N
from stage_a.context.event_context_store import EventContextStore as ECS
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r13_context_resolver import ev, daily
enc = lambda f: json.dumps(f, sort_keys=True, separators=(",", ":")).encode(); dec = lambda b: json.loads(b)
ident = lambda f: f.get("DAILY_EVENT_STATE_ID") or f.get("EVENT_ID"); cols = lambda f: {}
def validator(f): (N.check_daily_record if "DAILY_EVENT_STATE_ID" in f else N.check_event_record)(f)        # success is exactly None
def code(fn, *a, **k):
    try: fn(*a, **k)
    except (Refusal, IntegrityFailure) as e: return getattr(e, "code", type(e).__name__)
K = dict(cutoff_kind="SNAPSHOT_FENCE")
class Route(unittest.TestCase):
    def mk(self, sv=validator):
        self.raw = InMemoryObjectStore(); return ECS(self.raw, encode=enc, decode=dec, identity_of=ident, columns_of=cols, semantic_validator=sv)
    def test_genuine_stored_facts_resolve_equal_to_the_direct_resolver_and_record_identities(self):
        s = self.mk(); s.put(daily()); s.put(ev("E1")); r = N.resolve_context_from_store(s, "REQUIRED", "D", ["E1"], 20, **K)
        d = N.resolve_context("REQUIRED", daily(), [ev("E1")], 20, **K); self.assertEqual({k: v for k, v in r.items() if k not in ("stored_fact_identities", "daily_context", "used_event_refs")}, d); self.assertEqual(r["stored_fact_identities"], {"daily": "D", "events": ["E1"]})
    def test_unbound_port_holds_even_when_no_fact_is_named_and_never_falls_back_to_raw_get(self):
        s = self.mk(None); s.put(daily()); s.put(ev("E1"))
        for args in (("D", ["E1"]), (None, []), ("D", [])): self.assertEqual(code(N.resolve_context_from_store, s, "REQUIRED", args[0], args[1], 20, **K), "EVENT_CONTEXT_SEMANTIC_USE_HELD_NO_VALIDATION_PORT")
        self.assertEqual(s.get("D"), daily())                                            # raw/forensic read unchanged
    def test_rejected_mutating_and_unsupported_validator_results_refuse(self):
        s = self.mk(lambda f: (_ for _ in ()).throw(Refusal("x", code="SEMANTIC_NO"))); s.put(daily()); self.assertEqual(code(N.resolve_context_from_store, s, "REQUIRED", "D", [], 20, **K), "SEMANTIC_NO")
        for ret in (True, False, 0, {}): s2 = self.mk(lambda f, r=ret: r); s2.put(daily()); self.assertEqual(code(N.resolve_context_from_store, s2, "REQUIRED", "D", [], 20, **K), "EVENT_CONTEXT_SEMANTIC_VALIDATOR_RETURN_UNSUPPORTED")
        def mut(f): f["SOURCE_SET"] = "changed"
        s3 = self.mk(mut); s3.put(daily()); self.assertEqual(code(N.resolve_context_from_store, s3, "REQUIRED", "D", [], 20, **K), "EVENT_CONTEXT_SEMANTIC_VALIDATOR_ALTERED_THE_FACT")
    def test_missing_named_fact_wrong_bound_identity_and_hidden_pending_correction_refuse(self):
        s = self.mk(); s.put(daily()); self.assertEqual(code(N.resolve_context_from_store, s, "REQUIRED", "D", ["GHOST"], 20, **K), "CONTEXT_NAMED_FACT_ABSENT"); self.assertEqual(code(N.resolve_context_from_store, s, "REQUIRED", "NOPE", [], 20, **K), "CONTEXT_NAMED_FACT_ABSENT")
        s.put(ev("E1")); k = [k for k in self.raw.list_prefix("event-context/fact/") if json.loads(self.raw.get(k)[0]).get("EVENT_ID") == "E1"][0]; b, e = self.raw.get(k); self.raw.put_if_match(k, enc(ev("E9")), e)
        self.assertEqual(code(N.resolve_context_from_store, s, "REQUIRED", "D", ["E1"], 20, **K), "INTEGRITY_FAILURE")          # stored bytes no longer match the identity they are keyed under
        for bad in (["E1", "E1"], [""], "E1"): self.assertEqual(code(N.resolve_context_from_store, self.mk(), "REQUIRED", "D", bad, 20, **K), "CONTEXT_IDENTS_INVALID")
        self.assertEqual(code(N.resolve_context_from_store, object(), "REQUIRED", "D", [], 20, **K), "CONTEXT_STORE_NOT_SUPPLIED")
    def test_late_actual_coverage_and_cutoff_rules_are_the_resolvers_own(self):
        s = self.mk(); s.put(daily()); e = ev("E1", ACTUAL_VALUE="1", ACTUAL_PUBLICLY_AVAILABLE_AT=3, ACTUAL_SALIX_RECEIVED_AT=30, ACTUAL_AVAILABLE_ASOF=30); s.put(e)
        r = N.resolve_context_from_store(s, "REQUIRED", "D", ["E1"], 20, **K); self.assertEqual((r["events"], r["withheld"]), ([], [("E1", "ACTUAL_NOT_YET_AVAILABLE")]))
        self.assertEqual(N.resolve_context_from_store(s, "REQUIRED", "D", ["E1"], 30, **K)["events"], []); self.assertEqual(len(N.resolve_context_from_store(s, "REQUIRED", "D", ["E1"], 31, **K)["events"]), 1)       # equality excluded
        self.assertEqual(code(N.resolve_context_from_store, s, "REQUIRED", "D", ["E1"], 20), "CUTOFF_KIND_UNDECLARED")
        p = self.mk(); p.put(daily(COVERAGE_STATE="PARTIAL")); self.assertEqual(code(N.resolve_context_from_store, p, "REQUIRED", "D", [], 20, **K), "REQUIRED_CONTEXT_FAIL_CLOSED")
        q = self.mk(); q.put(daily(ISSUED_AT=50)); self.assertEqual(code(N.resolve_context_from_store, q, "REQUIRED", "D", [], 20, **K), "REQUIRED_CONTEXT_FAIL_CLOSED")
    def test_not_requested_never_touches_the_store_and_a_pending_correction_stays_hidden(self):
        class Boom:
            def __getattr__(self, n): raise AssertionError("store touched")
        self.assertEqual(N.resolve_context_from_store(Boom(), "NOT_REQUESTED", None, [], 1, **K)["coverage"], "NOT_REQUESTED")        # independent-context / no-request route
        s = self.mk(); s.put(daily()); s.put(ev("E1")); s.put(ev("E2"), corrects="E1"); self.assertEqual(s.corrections_of("E1"), ["E2"]); self.assertEqual(s.get("E1"), ev("E1"))     # history/forensic reads preserved
if __name__ == "__main__": unittest.main()
