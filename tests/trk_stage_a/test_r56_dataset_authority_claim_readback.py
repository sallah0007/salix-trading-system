"""R56: the OWNING API DatasetAuthority.record_claim forwards an OPT-IN supplied family-ledger readback to the SAME ClaimLedger, after its own manifest/revocation/link guards (Root181). Legacy no-port unchanged."""
import dataclasses
from stage_a.errors import Refusal
from stage_a.ml import consumption_claim as CC
from .test_r36_dataset_authority import Rig, ds, code


def world():
    r = Rig(); b1 = r.issue("req1", "B1"); r.auth.request_binding("w", ds("D1"), b1, gateway=r.g, final_store=r.g.final_store, request_id="req1")
    fl = CC.FamilyLedgerRef("F1", "v1", "h", 5); c = CC.ConsumptionClaim("C1", "B1", "D1", 10, True, ds("D1").feed_era_id, fl); return r, c, fl


def test_matching_readback_is_consulted_once_with_the_claimed_state_ref_and_the_claim_is_recorded():
    r, c, fl = world(); seen = []
    assert r.auth.record_claim(c, family_ledger_readback=lambda s: seen.append(s) or fl) is c and seen == ["F1"] and r.auth._claims.claims() == (c,)


def test_foreign_missing_malformed_raising_and_invalid_port_record_nothing():
    for rb, exp in ((lambda s: CC.FamilyLedgerRef("F1", "v1", "OTHER", 5), "FAMILY_LEDGER_STATE_DIFFERS_FROM_CLAIMED"), (lambda s: None, "FAMILY_LEDGER_STATE_NOT_FOUND"),
                    (lambda s: "x", "FAMILY_LEDGER_READBACK_MALFORMED"), ("nope", "FAMILY_LEDGER_READBACK_PORT_INVALID")):
        r, c, fl = world(); assert code(r.auth.record_claim, c, family_ledger_readback=rb) == exp and r.auth._claims.claims() == ()
    r, c, fl = world()
    def boom(s): raise RuntimeError("x")
    assert code(r.auth.record_claim, c, family_ledger_readback=boom) == "FAMILY_LEDGER_READBACK_RAISED" and r.auth._claims.claims() == ()


def test_owner_guards_run_before_the_port_and_legacy_and_restoration_are_unchanged():
    r, c, fl = world(); called = []; rb = lambda s: called.append(s) or fl
    assert code(r.auth.record_claim, dataclasses.replace(c, claim_id="C4", consumer_binding_id="B9"), family_ledger_readback=rb) == "CLAIM_BINDING_NOT_LINKED_TO_THIS_DATASET"
    assert code(r.auth.record_claim, dataclasses.replace(c, claim_id="C5", manifest_id="NOPE"), family_ledger_readback=rb) == "CLAIM_DATASET_UNKNOWN"
    r.reg.revoke("w", "D1", 11, "bad", "A"); assert code(r.auth.record_claim, dataclasses.replace(c, claim_id="C6", claim_ts=12), family_ledger_readback=rb) == "CLAIM_ON_REVOKED_DATASET" and called == []
    r2, c2, fl2 = world(); st = {"ok": False}
    rb2 = lambda s: fl2 if st["ok"] else CC.FamilyLedgerRef("F1", "v1", "X", 5)
    assert code(r2.auth.record_claim, c2, family_ledger_readback=rb2) == "FAMILY_LEDGER_STATE_DIFFERS_FROM_CLAIMED" and r2.auth._claims.claims() == ()
    st["ok"] = True; assert r2.auth.record_claim(c2, family_ledger_readback=rb2) is c2                  # same rig, restored
    r3, c3, _ = world(); assert r3.auth.record_claim(c3) is c3                                       # legacy no-port still records (NOT consultation proof)
    r4, _, _ = world(); nb = CC.ConsumptionClaim("N1", "B1", "D1", 10, False, ds("D1").feed_era_id, None); c4 = []
    assert r4.auth.record_claim(nb, family_ledger_readback=lambda s: c4.append(s)) is nb and c4 == []   # non-authority-bearing: no consultation


def test_durable_claim_ledger_forwards_the_port_and_writes_nothing_durable_on_refusal_and_replay_needs_no_port():
    from stage_a.ml import durable_ml as DML
    from .test_r56_durable_ml import MemL, H
    st = MemL(); led = DML.DurableClaimLedger(DML.EventLog(st, "ml/claims", H)); fl = CC.FamilyLedgerRef("s", "1", "h", 5); c = CC.ConsumptionClaim("c1", "B1", "D1", 10, True, "ERA", fl)
    n0 = len(st.d)
    for rb, exp in ((lambda s: None, "FAMILY_LEDGER_STATE_NOT_FOUND"), (lambda s: CC.FamilyLedgerRef("s", "1", "X", 5), "FAMILY_LEDGER_STATE_DIFFERS_FROM_CLAIMED")):
        try: led.record(c, manifest_feed_era_id="ERA", family_ledger_readback=rb); assert False
        except Refusal as e: assert e.code == exp
    assert len(st.d) == n0 and led.claims() == ()                                       # refused consultation: no durable event, no record
    assert led.record(c, manifest_feed_era_id="ERA", family_ledger_readback=lambda s: fl) is c and len(st.d) > n0
    assert DML.DurableClaimLedger.recover(DML.EventLog(st, "ml/claims", H)).claims() == led.claims()   # cold replay re-validates without any port
