"""BATCH 103 item 2 (Manager review of 3a1391d8): the certified due point T, the resolver's recorded observation and the time the provider actually reported unavailability are THREE facts.
`due_point` = T = F + S (evidence cutoff); `resolver_observed_time` = the governed reading when the resolver observed (a delayed worker records its own later reading); `outage_reported_at` = a FRESH governed reading taken when the Health source reported unavailability.
An outage at T needs the report at exactly T on the governed clock OR the provider's attributable availability evidence for T (`outage_attested_at(T) is True`); a delayed report alone, the admission-time clock, a clock that moved during the call, a missing reading or a programming exception prove nothing: hold and escalate.
EVERY clock, provider, availability record and escalation port is a labelled SYNTHETIC fixture."""
import dataclasses, pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, v038 as V
from tests.trk_stage_a.test_r56_step1_rev1_five_decisions import W, HSrc, Esc, Clock, core, cc, F, S, LAG, T, CONS, _ow
from ._strict_default import strict_governed_default  # noqa: F401

class MovingSrc(HSrc):
    """FIXTURE Health source whose unavailability report happens at `report_at` on the governed clock (the clock moves DURING the call)."""
    def __init__(s, clock, report_at=None, **kw): super().__init__(**kw); s.clock, s.report_at = clock, report_at
    def _gate(s):
        if s.report_at is not None and s.down: s.clock.t = s.report_at
        super()._gate()

def _mw(c, report_at=None, **kw):
    clk = Clock(0); src = MovingSrc(clk, report_at, down=False); w = W(c, clock=clk, src=src, health=core(ok=True), vint="ORIGINAL_AS_OBSERVED", **kw); return w, src

@pytest.mark.parametrize("c", CONS)
def test_a_report_at_exactly_T_is_observed_at_the_settlement_point_and_the_three_times_are_recorded_apart(c):
    w, src = _mw(c, report_at=T); w.at(F - 1); cc(w.call); src.down = True; w.at(T); nd = w.call()
    assert (nd.reason, nd.outage_basis, nd.due_point, nd.outage_reported_at, nd.resolver_observed_time) == (G.HEALTH_OUTAGE_REASON, "OBSERVED_AT_SETTLEMENT_POINT", T, T, T)
    assert w.auth().authoritative

@pytest.mark.parametrize("c", CONS)
def test_the_clock_moving_during_the_call_defeats_an_observed_at_T_claim_without_availability_evidence(c):
    w, src = _mw(c, report_at=T + 3); w.at(F - 1); cc(w.call); src.down = True; w.at(T)                  # the admission reading is T, but the source only REPORTED at T+3
    assert cc(w.call) == "HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD" and w.stored() is None                  # BATCH 102 would have recorded this on the pre-call admission reading (G7)
    assert [e.kind for e in w.esc.ev] == ["OUTAGE_UNPROVEN_HOLD"]

@pytest.mark.parametrize("c", CONS)
def test_a_delayed_report_is_an_outage_at_T_only_through_attributable_availability_evidence_for_T(c):
    w, src = _mw(c, report_at=T + 3); w.at(F - 1); cc(w.call); src.down = True; src.attest = True; w.at(T); nd = w.call()
    assert (nd.outage_basis, nd.due_point, nd.outage_reported_at, nd.resolver_observed_time) == ("ATTESTED_AT_SETTLEMENT_POINT", T, T + 3, T) and src.asked == [T]      # three distinct facts; the attestation was asked FOR T
    assert nd.resolver_observed_time != nd.outage_reported_at and w.auth().authoritative
    assert [e.kind for e in w.esc.ev] == ["OUTAGE_FINAL_REFUSAL"]

@pytest.mark.parametrize("c", CONS)
def test_a_delayed_worker_records_its_own_observation_and_never_T(c):
    w, src = _mw(c); w.at(F - 1); cc(w.call); src.down = True; w.at(T + 500)
    assert cc(w.call) == "HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD" and w.stored() is None                  # a late observation alone is not an outage at T
    src.attest = True; nd = w.call()
    assert (nd.outage_basis, nd.due_point, nd.resolver_observed_time, nd.outage_reported_at) == ("ATTESTED_AT_SETTLEMENT_POINT", T, T + 500, T + 500)
    assert nd.resolver_observed_time != nd.due_point                                                         # T is never substituted for the actual observation

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("att", (None, False, 1, "yes", RuntimeError("provider record unreadable")))
def test_missing_or_unusable_availability_evidence_holds_and_escalates(c, att):
    w, src = _mw(c, report_at=T + 1); w.at(F - 1); cc(w.call); src.down = True; src.attest = att; w.at(T)
    assert cc(w.call) == "HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD" and w.stored() is None and [e.kind for e in w.esc.ev] == ["OUTAGE_UNPROVEN_HOLD"]

@pytest.mark.parametrize("c", CONS)
def test_an_unreadable_report_clock_cannot_date_the_report_but_attestation_still_proves_the_outage(c):
    w, src = _mw(c); w.at(F - 1); cc(w.call); src.down = True; w.at(T); calls = {"n": 0}; real = w.g.final_store._read_time
    def flaky():
        calls["n"] += 1
        if calls["n"] >= 2: raise Refusal("clock", code="ADMISSION_CLOCK_UNAVAILABLE")      # admission reading ok; the report-time reading fails
        return real()
    w.g.final_store._read_time = flaky
    assert cc(w.call) == "HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD" and w.stored() is None                  # no attestation + no dated report = unproven
    calls["n"] = 0; src.attest = True; nd = w.call()
    assert nd.outage_basis == "ATTESTED_AT_SETTLEMENT_POINT" and nd.outage_reported_at is None and nd.due_point == T      # the report time is NOT recorded (never T, never the admission reading)

@pytest.mark.parametrize("c", CONS)
def test_recovery_and_replay_preserve_the_final_decision_and_the_escalation_key(c):
    w, src = _mw(c, report_at=T); w.at(F - 1); cc(w.call); src.down = True; w.at(T); nd = w.call(); keys = [e.key for e in w.esc.ev]
    assert len(keys) == 1
    src.down = False; w.at(T + 900); assert w.call() == nd and [e.key for e in w.esc.ev] == keys                 # the provider recovered: the FINAL decision stands and nothing is emitted again
    g2 = w.restart(); assert w.call(g2) == nd and [e.key for e in w.esc.ev] == keys and g2.final_store.evaluations == 0      # restart replay: stored, no re-evaluation
    held, hsrc = _mw(c, report_at=T + 2); held.at(F - 1); cc(held.call); hsrc.down = True; held.at(T)
    for _ in range(3): assert cc(held.call) == "HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD"
    assert len({e.key for e in held.esc.ev}) == 1 and all(e.kind == "OUTAGE_UNPROVEN_HOLD" for e in held.esc.ev)            # replayed holds re-emit the SAME stable key (at-least-once, de-duplicable)
    hsrc.down = False; hsrc.report_at = None; assert held.call() is not None and held.stored() is not None             # a recovered provider decides on evidence

@pytest.mark.parametrize("c", CONS)
def test_a_programming_exception_never_becomes_an_outage_even_with_attestation(c):
    w, src = _mw(c); w.at(F - 1); cc(w.call); src.crash = TypeError("bug"); src.attest = True; w.at(T)
    assert cc(w.call) == "HEALTH_SOURCE_PORT_RAISED_HELD" and w.stored() is None and w.esc.ev == []
