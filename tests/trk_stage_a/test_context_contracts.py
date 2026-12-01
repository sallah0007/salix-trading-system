"""News Hub V2 legality + Decision Context V4 envelope rules (pure validators; no ingestion/storage producer exists here)."""
import pytest
from stage_a.errors import Refusal
from stage_a.context import news_hub_v2 as N, decision_context as D

def test_actual_availability_is_max_and_fails_closed():
    assert N.actual_available_asof(False, None, None, 10, cutoff_kind="SNAPSHOT_FENCE") is None
    assert N.actual_available_asof(True, 5, 8, 10, cutoff_kind="SNAPSHOT_FENCE") == 8
    assert N.actual_available_asof(True, 9, 3, 10, cutoff_kind="SNAPSHOT_FENCE") == 9
    assert N.actual_available_asof(True, 5, 9, 10, cutoff_kind="SNAPSHOT_FENCE") == 9                         # strictly before the fence
    with pytest.raises(Refusal): N.actual_available_asof(True, 5, 10, 10, cutoff_kind="SNAPSHOT_FENCE")       # equality EXCLUDED (frozen Blueprint s28 NEWS-02: half-open fence)
    for a, b in ((None, 5), (5, None)):
        with pytest.raises(Refusal): N.actual_available_asof(True, a, b, 10, cutoff_kind="SNAPSHOT_FENCE")
    with pytest.raises(Refusal): N.actual_available_asof(True, 5, 11, 10, cutoff_kind="SNAPSHOT_FENCE")

def test_legality_lines():
    ok = lambda *a, **k: N.check_dimensions(*a, **k)
    assert ok("REQUIRED", "AVAILABLE", "COMPLETE", "EVENTS_PRESENT", coverage_basis="b") == "USABLE"
    assert ok("REQUIRED", "AVAILABLE", "COMPLETE", "NO_EVENT_RECORDED", coverage_basis="b") == "USABLE"
    with pytest.raises(Refusal): ok("REQUIRED", "AVAILABLE", "PARTIAL", "NO_EVENT_RECORDED", coverage_basis="b")   # needs COMPLETE
    with pytest.raises(Refusal): ok("OPTIONAL", "AVAILABLE", "PARTIAL", "NO_EVENT_RECORDED", optional_degraded_policy_ref="p")  # even with policy
    with pytest.raises(Refusal): ok("REQUIRED", "AVAILABLE", "COMPLETE", "EVENTS_PRESENT")                         # basis missing
    for pres in ("UNKNOWN", "NOT_EVALUATED"):
        with pytest.raises(Refusal): ok("REQUIRED", "AVAILABLE", "COMPLETE", pres, coverage_basis="b")
    with pytest.raises(Refusal): ok("REQUIRED", "AVAILABLE", "PARTIAL", "EVENTS_PRESENT")                          # legal object, not satisfied
    with pytest.raises(Refusal): ok("REQUIRED", "UNAVAILABLE", "UNKNOWN", "UNKNOWN")
    assert ok("NOT_REQUESTED", "NOT_EVALUATED", "NOT_EVALUATED", "NOT_EVALUATED") == "USABLE"
    for bad in ("MAYBE",):
        with pytest.raises(Refusal): ok(bad, "AVAILABLE", "COMPLETE", "EVENTS_PRESENT", coverage_basis="b")

def test_unavailable_complete_needs_prior_object_containing_window():
    base = ("REQUIRED", "UNAVAILABLE", "COMPLETE", "EVENTS_PRESENT")
    with pytest.raises(Refusal): N.check_dimensions(*base, coverage_basis="b")
    with pytest.raises(Refusal): N.check_dimensions(*base, coverage_basis="b", prior_coverage_contains_window=False, prior_coverage_issued_at=1, decision_cutoff=5)
    with pytest.raises(Refusal): N.check_dimensions(*base, coverage_basis="b", prior_coverage_contains_window=True, prior_coverage_issued_at=6, decision_cutoff=5)
    assert N.check_dimensions(*base, coverage_basis="b", prior_coverage_contains_window=True, prior_coverage_issued_at=4, decision_cutoff=5) == "USABLE"
    with pytest.raises(Refusal): N.check_dimensions(*base, coverage_basis="b", prior_coverage_contains_window=True, prior_coverage_issued_at=5, decision_cutoff=5)     # equality excluded

def test_optional_degraded_needs_policy_and_joins_respect_issued_at():
    with pytest.raises(Refusal): N.check_dimensions("OPTIONAL", "AVAILABLE", "PARTIAL", "UNKNOWN")
    assert N.check_dimensions("OPTIONAL", "AVAILABLE", "PARTIAL", "UNKNOWN", optional_degraded_policy_ref="p") == "USABLE"
    assert N.check_dimensions("OPTIONAL", "AVAILABLE", "COMPLETE", "EVENTS_PRESENT", coverage_basis="b") == "USABLE"
    assert N.daily_record_joinable(10, 11) and not N.daily_record_joinable(10, 10) and not N.daily_record_joinable(10, 9)       # NEWS-03: issued exactly at the fence is excluded
    assert N.missing_daily_record() == "UNKNOWN"

def _env(**kw):
    o = {k: "x" for k in D.ENVELOPE_REQUIRED}; o.update(CONTEXT_DOMAIN="TRACKER_LIFECYCLE", ORIGIN="SYSTEM", CONTROL_ID="SUPPLIED-TEST-CONTROL", CONTROL_VERSION="1"); o.update(kw); return o
def test_envelope_rules():
    D.check_envelope(_env())
    for k in D.ENVELOPE_REQUIRED:
        with pytest.raises(Refusal): D.check_envelope(_env(**{k: None}))
    with pytest.raises(Refusal): D.check_envelope(_env(CONTEXT_DOMAIN="MY_DOMAIN"))
    with pytest.raises(Refusal): D.check_envelope(_env(ORIGIN="BOT"))
    with pytest.raises(Refusal): D.check_envelope(_env(NEXT_PERMITTED_ACTION="PROMOTE"))
    with pytest.raises(Refusal): D.check_envelope(_env(ORIGIN="HUMAN_GOVERNANCE"))                  # mirror fields missing
    h = {k: "x" for k in D.HUMAN_MIRROR}; D.check_envelope(_env(ORIGIN="HUMAN_GOVERNANCE", CONTROL_ID=None, CONTROL_VERSION=None, **h))
    for k in D.HUMAN_MIRROR:
        with pytest.raises(Refusal): D.check_envelope(_env(ORIGIN="HUMAN_GOVERNANCE", **dict(h, **{k: None})))

NA = lambda o: ("NOT_APPLICABLE", "no governed control/policy produced this SUPPLIED test context")
def test_control_pair_conditional_applicability_from_the_retained_V3_rule():
    gov = lambda o: True; H = {k: "x" for k in D.HUMAN_MIRROR}; NOC = dict(CONTROL_ID=None, CONTROL_VERSION=None)
    D.check_envelope(_env(), gov); D.check_envelope(_env())                                                                 # own governed-system pair (with/without the supplied readback)
    for kw in (dict(CONTROL_VERSION=None), dict(CONTROL_ID=None), dict(CONTROL_ID=""), dict(CONTROL_VERSION=3)):          # partial / blank / non-string: refused on every route
        for port in (None, gov, NA):
            with pytest.raises(Refusal) as e: D.check_envelope(_env(**kw), port)
            assert e.value.code == "CONTROL_PAIR_PARTIAL_OR_MALFORMED", (kw, port)
    with pytest.raises(Refusal) as e: D.check_envelope(_env(**NOC), gov)
    assert e.value.code == "CONTROL_PAIR_REQUIRED_FOR_GOVERNED_SYSTEM_CONTEXT"                                              # source: governed control produced it -> BOTH required
    with pytest.raises(Refusal) as e: D.check_envelope(_env(**NOC))
    assert e.value.code == "CONTROL_APPLICABILITY_NOT_STATED_HELD"                                                          # applicability not stated: HELD, never defaulted
    D.check_envelope(_env(**NOC), NA)                                                                                       # genuine reasoned NOT_APPLICABLE: pair absent
    with pytest.raises(Refusal) as e: D.check_envelope(_env(), NA)
    assert e.value.code == "CONTROL_PAIR_PRESENT_FOR_NOT_APPLICABLE_CONTEXT"                                                # contradictory branch
    for bad, code in ((lambda o: False, "CONTROL_APPLICABILITY_RESULT_MALFORMED_HELD"), (lambda o: None, "CONTROL_APPLICABILITY_RESULT_MALFORMED_HELD"), (lambda o: ("NOT_APPLICABLE", ""), "CONTROL_APPLICABILITY_RESULT_MALFORMED_HELD"), (lambda o: ("NOT_APPLICABLE",), "CONTROL_APPLICABILITY_RESULT_MALFORMED_HELD"),
                      (lambda o: 1, "CONTROL_APPLICABILITY_RESULT_MALFORMED_HELD"), (lambda o: (_ for _ in ()).throw(RuntimeError()), "CONTROL_APPLICABILITY_PORT_RAISED"), (3, "CONTROL_APPLICABILITY_PORT_INVALID")):
        with pytest.raises(Refusal) as e: D.check_envelope(_env(), bad)
        assert e.value.code == code
    D.check_envelope(_env(ORIGIN="HUMAN_GOVERNANCE", **H, **NOC))                                                           # human mirror: no pair, no applicability needed (not invented)
    with pytest.raises(Refusal) as e: D.check_envelope(_env(ORIGIN="HUMAN_GOVERNANCE", **H, **NOC), gov)
    assert e.value.code == "CONTROL_APPLICABILITY_NOT_FOR_HUMAN_CONTEXT"
    with pytest.raises(Refusal) as e: D.check_envelope(_env(ORIGIN="HUMAN_GOVERNANCE", **H, CONTROL_ID="only", CONTROL_VERSION=None))
    assert e.value.code == "CONTROL_PAIR_PARTIAL_OR_MALFORMED"
    D.check_envelope(_env(**NOC), NA)                                                                                       # exact restoration of the genuine N/A form
    # a callback may not invalidate the accepted input while returning success: it receives a DETACHED copy (caller envelope unchanged), called ONCE
    o = _env(); calls = []
    def mutate(q): calls.append(1); q.pop("CONTROL_VERSION"); q.pop("NARRATIVE"); return True
    D.check_envelope(o, mutate); assert calls == [1] and o == _env() and o["CONTROL_VERSION"] == "1"
    o2 = _env()
    def mutate_real(q): o2.pop("CONTROL_VERSION"); return True                                                              # reaches the caller's real object by closure: refused, never a success with a now-partial envelope
    with pytest.raises(Refusal) as e: D.check_envelope(o2, mutate_real)
    assert e.value.code == "CONTROL_APPLICABILITY_ENVELOPE_CHANGED_DURING_CHECK"
    D.check_envelope(_env(), lambda q: True)                                                                                # exact fresh restoration

def test_event_domain_mapping_and_status_event_rules():
    assert D.domain_for_event("holdout_unseal") == "CONSUMER_STAGE_GOVERNANCE"
    assert D.domain_for_event("construction_order") == "TRACKER_CONSTRUCTION"
    with pytest.raises(Refusal): D.domain_for_event("something_else")
    e = {k: 1 for k in D.STATUS_EVENT_REQUIRED}
    D.check_status_event(e, True)
    with pytest.raises(Refusal): D.check_status_event(e, False)                                       # status without context
    for k in D.STATUS_EVENT_REQUIRED:
        with pytest.raises(Refusal): D.check_status_event(dict(e, **{k: None}), True)
    ev = dict(CREATED_AT=5, AVAILABLE_ASOF=7, EFFECTIVE_AT=1)
    assert not D.as_of_visible(ev, 6) and D.as_of_visible(ev, 7) and not D.as_of_visible(dict(ev, CREATED_AT=9, AVAILABLE_ASOF=1), 5)

def test_fail_closed_safety_rule():
    r = D.fail_closed_transition("TRACKER", True, False)
    assert r["apply"] and r["review"] == "CONTEXT_DOMAIN_RESOLUTION_FAILURE" and not r["restoration_allowed"]
    assert D.fail_closed_transition("TRACKER", True, True)["restoration_allowed"]
    with pytest.raises(Refusal): D.fail_closed_transition("TRACKER", False, False)                    # non-risk-reducing is refused
    assert D.fail_closed_transition("ML", False, True)["apply"]
