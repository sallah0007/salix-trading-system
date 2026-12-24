"""R57 D16 through the ACTUAL Gateway (`resolve_window` -> `_admit` / `_establish_original_basis`), not helper-only. `SettlementPolicy.certified` is the only connector: metadata is validated at WIRING (fail-closed: no policy => fresh windows hold as
SETTLEMENT_NOT_WIRED_HELD and nothing is admitted), a historical answer under a certified policy must itself be a certified record, and the STORED admission basis stays the unchanged 4-tuple (no invented byte layout).
Every value (S, lag, unit, clock, certifier) is a labelled SYNTHETIC fixture; nothing here defines a delay or qualifies a certifier."""
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.settlement_certification import SettlementCertification as C
from tests.trk_stage_a.test_r56_step1_rev1_five_decisions import W, cc, F, S, LAG, T, CONS
from tests.trk_stage_a.test_r56_step1_batch104_receipt_across_certification_gap import _gap, Hist, REV
from ._strict_default import strict_governed_default  # noqa: F401
U, CK = "FIXTURE_UNIT", "FIXTURE_CLOCK"
def cert(s=S, lag=LAG, **o): return C(s, lag, **{**dict(unit=U, clock_domain=CK, certifier_ref="fixture-certifier", evidence_ref="fixture-evidence"), **o})
_D = object()
def pol(c=_D, hist=None, **kw): return G.SettlementPolicy.certified(cert() if c is _D else c, expected_unit=kw.get("u", U), expected_clock_domain=kw.get("k", CK), historical_policy=hist)
def wired(w, policy):
    g = w.make(w.raw); g.set_settlement_authority(policy); g.final_store.recover(); return g
def fresh_w(c): return W(c, cert=False)

@pytest.mark.parametrize("c", CONS)
def test_certified_policy_decides_exactly_like_the_plain_policy_before_T_at_T_and_when_late(c):
    for first, final in ((F - 1, T), (F + 2, T + 3)):
        a = fresh_w(c); ga = wired(a, pol()); b = W(c)       # b = the existing plain-policy route
        a.at(first); b.at(first); ra, rb = cc(a.call, ga), cc(b.call)
        assert ra == rb == "RESOLUTION_BEFORE_SETTLEMENT"
        a.at(final); b.at(final); na, nb = a.call(ga), b.call()
        assert (na.reason, na.admission, na.rules_revision, na.due_point, na.resolver_observed_time) == (nb.reason, nb.admission, nb.rules_revision, nb.due_point, nb.resolver_observed_time)
        assert ga.final_store.admission_basis_of(a.w) == b.g.final_store.admission_basis_of(b.w) == (F, S, LAG, G.RULESET_REVISION)      # the STORED basis is the unchanged 4-tuple

@pytest.mark.parametrize("bad,kw,code", [
    (None, {}, "SETTLEMENT_CERTIFICATION_MISSING"), ((S, LAG), {}, "SETTLEMENT_CERTIFICATION_MISSING"),
    (cert(unit=""), {}, "SETTLEMENT_CERTIFICATION_INCOMPLETE"), (cert(clock_domain=None), {}, "SETTLEMENT_CERTIFICATION_INCOMPLETE"), (cert(certifier_ref="  "), {}, "SETTLEMENT_CERTIFICATION_INCOMPLETE"), (cert(evidence_ref=3), {}, "SETTLEMENT_CERTIFICATION_INCOMPLETE"),
    (cert(), {"u": "OTHER"}, "SETTLEMENT_CERTIFICATION_BASIS_MISMATCH"), (cert(), {"k": "OTHER"}, "SETTLEMENT_CERTIFICATION_BASIS_MISMATCH"), (cert(), {"u": ""}, "SETTLEMENT_EXPECTED_BASIS_MISSING")])
@pytest.mark.parametrize("c", CONS)
def test_malformed_or_unavailable_metadata_cannot_wire_and_the_gateway_then_holds_without_admitting(c, bad, kw, code):
    with pytest.raises(Refusal) as e: pol(bad, **kw)
    assert e.value.code == code
    w = fresh_w(c); w.at(F - 1)                                  # the Gateway never received a policy
    assert cc(w.call) == "SETTLEMENT_NOT_WIRED_HELD" and w.g.final_store.admission_of(w.w) is None and w.stored() is None      # nothing admitted, nothing decided

@pytest.mark.parametrize("c", CONS)
def test_a_certified_record_whose_delay_is_below_its_lag_wires_but_every_decision_holds_with_the_existing_code(c):
    w = fresh_w(c); g = wired(w, pol(cert(s=3, lag=5))); w.at(F - 1)
    assert cc(w.call, g) == "SETTLEMENT_DELAY_TOO_SMALL" and w.stored(g) is None      # unchanged v038 rule, reached through the Gateway; the receipt is kept (batch 104), no basis, no decision

@pytest.mark.parametrize("c", CONS)
def test_original_stored_basis_wins_over_a_different_current_certified_policy_after_restart(c):
    w = fresh_w(c); g1 = wired(w, pol()); w.at(F - 1); assert cc(w.call, g1) == "RESOLUTION_BEFORE_SETTLEMENT"
    g2 = wired(w, pol(cert(s=3, lag=1)))                         # restarted reader certified for a SHORTER delay
    w.at(F + 5); assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT" and w.stored(g2) is None      # T is still the ORIGINAL F+S, not F+3
    nd = w.at(T).call(g2); assert nd.due_point == T and nd.admission == G.AdmissionFacts(F - 1, S, LAG)

@pytest.mark.parametrize("c", CONS)
def test_historical_recovery_accepts_only_a_certified_record_under_a_certified_policy(c):
    w = _gap(c); h = Hist((cert(), REV)); g2 = wired(w, pol(hist=h)); w.at(F + 7)
    assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT" and h.asked == [F - 1] and g2.final_store.admission_basis_of(w.w) == (F, S, LAG, REV)
    nd = w.at(T).call(g2); assert (nd.admission, nd.due_point) == (G.AdmissionFacts(F - 1, S, LAG), T) and nd.reason != G.LATE_ADMISSION_REASON      # decided as TIMELY at the original T

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("ans,expect", [
    ((S, LAG, REV), "ADMISSION_HISTORICAL_POLICY_CERTIFICATION_REQUIRED_HELD"),             # a bare tuple is never assumed certified
    ((cert(unit="OTHER"), REV), "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"), ((cert(clock_domain=""), REV), "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"),
    ((cert(s=3, lag=5), REV), "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"), ((cert(), ""), "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"),
    ((cert(), "SOME_OTHER_REVISION"), "ADMISSION_BASIS_RULES_REVISION_UNKNOWN_HELD"), (None, "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD"), ([cert(), REV], "ADMISSION_HISTORICAL_POLICY_CERTIFICATION_REQUIRED_HELD")])
def test_a_missing_bare_malformed_or_foreign_historical_answer_holds_and_keeps_the_receipt(c, ans, expect):
    w = _gap(c); g2 = wired(w, pol(hist=Hist(ans))); w.at(F + 7)
    assert cc(w.call, g2) == expect and w.stored(g2) is None and g2.final_store.admission_of(w.w) == F - 1

@pytest.mark.parametrize("c", CONS)
def test_legacy_plain_policy_keeps_accepting_a_bare_historical_tuple_and_refuses_a_certified_pair(c):
    w = _gap(c); g = w.make(w.raw); g.set_settlement_authority(G.SettlementPolicy(S, LAG, Hist((S, LAG, REV)))); g.final_store.recover(); w.at(F + 7)
    assert cc(w.call, g) == "RESOLUTION_BEFORE_SETTLEMENT" and g.final_store.admission_basis_of(w.w) == (F, S, LAG, REV)      # legacy replay unchanged
    w2 = _gap(c); g2 = w2.make(w2.raw); g2.set_settlement_authority(G.SettlementPolicy(S, LAG, Hist((cert(), REV)))); g2.final_store.recover(); w2.at(F + 7)
    assert cc(w2.call, g2) == "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"      # a certified pair is not silently read as a legacy tuple

def test_policy_equality_ignores_the_audit_labels_and_a_non_policy_is_still_refused():
    assert pol() == G.SettlementPolicy(S, LAG) and pol().expected_basis == (U, CK) and "fixture-certifier" in pol().certification_ref
    with pytest.raises(Refusal): G.SimulatedGateway.set_settlement_authority(object.__new__(G.SimulatedGateway), cert())

@pytest.mark.parametrize("c", CONS)
def test_BOUNDARY_set_settlement_authority_still_accepts_a_plain_policy_so_certification_is_opt_in_not_universal(c):
    w = fresh_w(c); g = w.make(w.raw); plain = G.SettlementPolicy(S, LAG)
    g.set_settlement_authority(plain); assert g.settlement is plain and plain.expected_basis is None and plain.certification_ref is None      # accepted exactly as in Step 1
    g.final_store.recover(); w.at(F - 1); assert cc(w.call, g) == "RESOLUTION_BEFORE_SETTLEMENT"
    with pytest.raises(Refusal): g.set_settlement_authority(cert())          # a bare record is never a policy: only an exact SettlementPolicy wires
    assert g.settlement is plain
