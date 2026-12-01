"""R56: ML Integration Binding s5 - an authority-bearing consumption claim's FAMILY_LEDGER_STATE_REF must be the state actually consulted. OPT-IN supplied readback on the existing ClaimLedger; no real ledger/encoding/admission is defined."""
import pytest
from stage_a.errors import Refusal
from stage_a.ml.consumption_claim import ClaimLedger, ConsumptionClaim, FamilyLedgerRef


def ref(h="h1", v="1", at=5, s="L"): return FamilyLedgerRef(s, v, h, at)
def claim(cid="C1", fl=None, auth=True): return ConsumptionClaim(cid, "B", "M", 10, auth, "E1", fl if fl is not None else ref())
def rec(led, c, rb): return led.record(c, manifest_feed_era_id="E1", family_ledger_readback=rb)
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code


def test_matching_readback_admits_and_no_port_is_legacy_shape_only():
    led = ClaimLedger(); seen = []
    assert rec(led, claim(), lambda r: seen.append(r) or ref()).claim_id == "C1" and seen == ["L"]
    led2 = ClaimLedger(); assert led2.record(claim(), manifest_feed_era_id="E1").claim_id == "C1"          # legacy: a literal ref still passes (it is NOT consultation proof)


@pytest.mark.parametrize("rb,exp", [(lambda r: ref(h="OTHER"), "FAMILY_LEDGER_STATE_DIFFERS_FROM_CLAIMED"), (lambda r: ref(v="2"), "FAMILY_LEDGER_STATE_DIFFERS_FROM_CLAIMED"),
                                    (lambda r: ref(at=6), "FAMILY_LEDGER_STATE_DIFFERS_FROM_CLAIMED"), (lambda r: None, "FAMILY_LEDGER_STATE_NOT_FOUND"),
                                    (lambda r: {"x": 1}, "FAMILY_LEDGER_READBACK_MALFORMED"), ("nope", "FAMILY_LEDGER_READBACK_PORT_INVALID")])
def test_non_matching_missing_malformed_or_invalid_port_refuses_and_records_nothing(rb, exp):
    led = ClaimLedger(); assert code(rec, led, claim(), rb) == exp and led.claims() == ()


def test_raising_port_refuses_and_non_authority_bearing_claims_do_not_consult():
    led = ClaimLedger()
    def boom(r): raise RuntimeError("x")
    assert code(rec, led, claim(), boom) == "FAMILY_LEDGER_READBACK_RAISED" and led.claims() == ()
    called = []
    rec(led, ConsumptionClaim("N", "B", "M", 10, False, "E1", None), lambda r: called.append(r))
    assert called == [] and len(led.claims()) == 1


def test_existing_guards_precede_the_port_and_immutability_still_holds():
    led = ClaimLedger(); called = []
    rb = lambda r: called.append(r) or ref()
    assert code(rec, led, claim(fl=ref(at=99)), rb) == "FAMILY_LEDGER_NOT_AVAILABLE_AT_CLAIM_TIME" and called == []
    rec(led, claim(), rb)
    assert code(rec, led, claim(fl=ref(h="h2")), lambda r: ref(h="h2")) == "CONSUMPTION_CLAIM_IMMUTABLE"
