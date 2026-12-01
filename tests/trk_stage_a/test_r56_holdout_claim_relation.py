"""R56 BATCH 48 (MLCore p276-p281; Root219): the OPT-IN SUPPLIED holdout/generation/use relation on the EXISTING claim boundary (DatasetAuthority.record_claim -> ClaimLedger.record, and the durable override). Candidate/unadmitted; a ledger-local empty blocker list is NOT proof the holdout is untouched in the world or independent of cross-program exposure (p281); real holdout identity, the generation key and wiring of real instances stay HELD."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.ml import consumption_claim as CC, durable_ml as DML
from stage_a.ml.holdout_ledger import HoldoutLedger
from .test_r36_dataset_authority import Rig, ds, code
from .test_r56_claims_expected_head import log
from .test_r56_durable_ml import MemL

def world():
    r = Rig(); b1 = r.issue("req1", "B1"); r.auth.request_binding("w", ds("D1"), b1, gateway=r.g, final_store=r.g.final_store, request_id="req1")
    fl = CC.FamilyLedgerRef("F1", "v1", "h", 5); c = CC.ConsumptionClaim("C1", "B1", "D1", 10, True, ds("D1").feed_era_id, fl); return r, c, fl
def rel(L, rec, calls=None):
    def rb(cid, mid):
        if calls is not None: calls.append((cid, mid))
        return rec(cid, mid) if callable(rec) else rec
    return {"readback": rb, "blockers": L.confirmatory_blockers}
GOOD = lambda cid, mid: {"CLAIM_ID": cid, "MANIFEST_ID": mid, "HOLDOUT_ID": "H1", "GENERATION_ID": "G2"}

class Relation(unittest.TestCase):
    def test_owner_boundary_refuses_every_bad_relation_before_any_claim_and_the_same_claim_is_restored_and_controls_pass(self):
        r, c, fl = world(); L = HoldoutLedger(); L.register("H1"); calls = []
        raising = lambda cid, mid: (_ for _ in ()).throw(RuntimeError("x"))
        cases = [(rel(L, None), "HOLDOUT_RELATION_HELD:NO_RECORD"), (rel(L, "x"), "HOLDOUT_RELATION_MALFORMED"), ({"readback": raising, "blockers": L.confirmatory_blockers}, "HOLDOUT_RELATION_READBACK_RAISED"),
                 (rel(L, lambda cid, mid: dict(GOOD(cid, mid), CLAIM_ID="C9")), "HOLDOUT_RELATION_FOREIGN_CLAIM"), (rel(L, lambda cid, mid: dict(GOOD(cid, mid), MANIFEST_ID="D9")), "HOLDOUT_RELATION_FOREIGN_CLAIM"),
                 (rel(L, lambda cid, mid: dict(GOOD(cid, mid), HOLDOUT_ID="")), "HOLDOUT_RELATION_HELD:HOLDOUT_OR_GENERATION_MISSING"), (rel(L, lambda cid, mid: dict(GOOD(cid, mid), GENERATION_ID=None)), "HOLDOUT_RELATION_HELD:HOLDOUT_OR_GENERATION_MISSING"),
                 ({"readback": GOOD}, "HOLDOUT_RELATION_PORT_INVALID"), ("nope", "HOLDOUT_RELATION_PORT_INVALID"),
                 ({"readback": lambda cid, mid: GOOD(cid, mid), "blockers": lambda h, g: "x"}, "HOLDOUT_RELATION_BLOCKERS_MALFORMED"), ({"readback": lambda cid, mid: GOOD(cid, mid), "blockers": lambda h, g: [""]}, "HOLDOUT_RELATION_BLOCKERS_MALFORMED"),
                 ({"readback": lambda cid, mid: GOOD(cid, mid), "blockers": lambda h, g: 1 / 0}, "HOLDOUT_RELATION_BLOCKERS_RAISED"),
                 (rel(L, lambda cid, mid: dict(GOOD(cid, mid), HOLDOUT_ID="UNREGISTERED")), "HOLDOUT_CONFIRMATORY_BLOCKED:HOLDOUT_UNKNOWN")]
        for port, exp in cases:
            self.assertEqual(code(r.auth.record_claim, c, holdout_relation=port), exp); self.assertEqual(r.auth._claims.claims(), ())
        sw = {"readback": None}; sw["blockers"] = L.confirmatory_blockers; sw["readback"] = lambda cid, mid: (sw.__setitem__("readback", lambda a, b: None), GOOD(cid, mid))[1]
        self.assertEqual(code(r.auth.record_claim, c, holdout_relation=sw), "HOLDOUT_RELATION_PORT_CHANGED_BY_READBACK"); self.assertEqual(r.auth._claims.claims(), ())     # a swapped port is refused (the pinned originals are used)
        # exposed-but-not-redesigned is NOT forbidden (original evaluation); redesign influence and consumption are
        L.record_exposure("H1", "SHAP_REVIEW", "ev1"); p = rel(L, GOOD, calls)
        L.record_redesign_influence("H1", "G2", "ev2"); self.assertEqual(code(r.auth.record_claim, c, holdout_relation=p), "HOLDOUT_CONFIRMATORY_BLOCKED:GENERATION_EXPLORATORY_FOR_THIS_HOLDOUT"); self.assertEqual(r.auth._claims.claims(), ())
        # SAME world, same affected claim: a fresh untouched holdout (p280 fresh confirmatory) restores
        L.register("H2"); self.assertIs(r.auth.record_claim(c, holdout_relation=rel(L, lambda cid, mid: dict(GOOD(cid, mid), HOLDOUT_ID="H2"))), c); self.assertEqual(r.auth._claims.claims(), (c,))
        self.assertEqual(calls[0], ("C1", "D1"))
        # controls: legacy no-port records; unrelated non-authority-bearing claim is not consulted
        r2, c2, _ = world(); self.assertIs(r2.auth.record_claim(c2), c2)
        r3, _, _ = world(); nb = CC.ConsumptionClaim("N1", "B1", "D1", 10, False, ds("D1").feed_era_id, None); seen = []
        self.assertIs(r3.auth.record_claim(nb, holdout_relation=rel(L, GOOD, seen)), nb); self.assertEqual(seen, [])
        # consumed holdout blocks; an exposed (never redesigned) original-evaluation use passes
        r4, c4, _ = world(); M = HoldoutLedger(); M.register("H1"); M.record_exposure("H1", "k", "e"); self.assertIs(r4.auth.record_claim(c4, holdout_relation=rel(M, GOOD)), c4)
        r5, c5, _ = world(); M.consume("H1", "r"); self.assertEqual(code(r5.auth.record_claim, c5, holdout_relation=rel(M, GOOD)), "HOLDOUT_CONFIRMATORY_BLOCKED:HOLDOUT_CONSUMED"); self.assertEqual(r5.auth._claims.claims(), ())

    def test_the_durable_override_forwards_the_kwarg_and_writes_nothing_on_refusal(self):
        st = MemL(); led = DML.DurableClaimLedger(log(st)); L = HoldoutLedger(); L.register("H1")
        fl = CC.FamilyLedgerRef("F1", "v1", "h", 5); c = CC.ConsumptionClaim("C1", "B1", "D1", 10, True, "ERA", fl); n0 = dict(st.d)
        self.assertEqual(code(led.record, c, manifest_feed_era_id="ERA", holdout_relation=rel(L, None)), "HOLDOUT_RELATION_HELD:NO_RECORD"); self.assertEqual(st.d, n0); self.assertEqual(led.claims(), ())
        self.assertIs(led.record(c, manifest_feed_era_id="ERA", holdout_relation=rel(L, GOOD)), c); self.assertNotEqual(st.d, n0); self.assertEqual(led.claims(), (c,))
if __name__ == "__main__": unittest.main()
