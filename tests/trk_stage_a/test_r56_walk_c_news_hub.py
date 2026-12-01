"""D14 walk gaps (context/news_hub_v2): refusals that survived the targeted AND covering test files as author mutants. TEST records only; no governed
cutoff relation, source policy or event vocabulary is defined here."""
import unittest
from stage_a.errors import Refusal
from stage_a.context import news_hub_v2 as N
from stage_a.context.event_context_store import EventContextStore
from . import test_r13_context_resolver as T13


def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None


class NewsHubGaps(unittest.TestCase):
    def test_prior_coverage_timestamp_must_be_a_real_timestamp_when_present(self):
        N.check_daily_record(T13.daily(PRIOR_COVERAGE_ISSUED_AT=3))                                    # positive control
        for bad in ("x", 1.5, True, float("nan")):
            self.assertEqual(code(N.check_daily_record, T13.daily(PRIOR_COVERAGE_ISSUED_AT=bad)), "DAILY_TIMESTAMP_MALFORMED", repr(bad))

    def test_unknown_requirement_dimension_is_refused_before_anything_else(self):
        self.assertEqual(code(N.resolve_context, "BOGUS", T13.daily(), [], 10, None, "DECISION_CUTOFF"), "BAD_CONTEXT_DIMENSION")
        self.assertEqual(code(N.resolve_context, None, None, [], 10, None, "DECISION_CUTOFF"), "BAD_CONTEXT_DIMENSION")

    def test_optional_context_without_a_joinable_daily_record_is_never_a_quiet_day(self):
        self.assertEqual(code(N.resolve_context, "OPTIONAL", None, [], 10, None, "DECISION_CUTOFF"), "OPTIONAL_DEGRADED_WITHOUT_POLICY")
        late = T13.daily(ISSUED_AT=50)                                                                  # issued after the decision cutoff: not joinable
        self.assertEqual(code(N.resolve_context, "OPTIONAL", late, [], 10, None, "DECISION_CUTOFF"), "OPTIONAL_DEGRADED_WITHOUT_POLICY")
        self.assertEqual(code(N.resolve_context, "REQUIRED", late, [], 10, None, "DECISION_CUTOFF"), "REQUIRED_CONTEXT_FAIL_CLOSED")

    def test_a_stored_fact_that_is_not_a_record_refuses_the_semantic_read(self):
        class Stub(EventContextStore):
            semantic_port_bound = True
            def __init__(self, facts): self._f = facts
            def get_for_semantic_use(self, i): return self._f.get(i)
        self.assertEqual(code(N.resolve_context_from_store, Stub({"D1": ["not", "a", "record"]}), "REQUIRED", "D1", [], 10, None, "DECISION_CUTOFF"), "CONTEXT_FACT_NOT_A_RECORD")
        self.assertEqual(code(N.resolve_context_from_store, Stub({}), "REQUIRED", "D1", [], 10, None, "DECISION_CUTOFF"), "CONTEXT_NAMED_FACT_ABSENT")
        self.assertEqual(N.resolve_context_from_store(Stub({"D1": T13.daily()}), "REQUIRED", "D1", [], 10, None, "DECISION_CUTOFF")["verdict"], "USABLE")      # same-rig positive
