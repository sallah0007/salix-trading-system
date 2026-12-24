"""R114 item 15 (package level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). The strict V1 verifier keeps accepting ONLY the original (rid, kind, ref, want, ids) and is shown as V1_VERIFIED_UNBOUND_TO_THE_DELIVERY; INDEPENDENTLY_VERIFIED needs the delivery-bound port, which sees package digest, value ids, schedule, dispatch, recipient and delivery id. OPEN (owner: Manager/Health for the real receipt authority): the production receipt authority itself."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r107_daily_package import six, cutoff_of, FEATS, code
P = "SIM_DAILY_"
def v1(rid, kind, ref, want, ids): return ref.startswith("RC-") and set(want) == {"dispatch_id", "effective_version", "side", "cutoff"}
def ledger(p, ids, *, side="FW", schedule="15m", dv=None, rv=v1, rid="r", dispatch="D1", version="v1", extra=()):
    L = D.ConsumerLedger(p, strict=True, receipt_verify=rv, verifier_id="V1", delivery_verify=dv, **({} if dv is None else dict(delivery_verifier_id="V1", delivery_verifier_version="dv-1", delivery_verifier_authority=(lambda vid, dv=dv: {"status": "APPROVED", "verifier": vid, "fp": D._dv_identity(dv), "version": "dv-1"}))))
    L.request(side, rid, list(ids), effective_version=version, schedule=schedule, dispatch_id=dispatch, **({"authorised_extra": {i: "A" for i in extra}} if extra else {}))
    want = {"dispatch_id": dispatch, "effective_version": version, "side": side, "cutoff": p["cutoff"]}
    for i, k in enumerate(L.ORDER): L.evidence(rid, k, list(ids), binding=dict(want), receipt_ref="RC-%d" % i)
    return L
CALLS = []; GOOD = set(); ISSUED = {}
def dv4(rid, kind, ref, bind, ids): CALLS.append((kind, bind["delivery_id"], bind["package_digest"], bind["schedule"], bind["requested"], bind["value_ids"])); return ref in GOOD
def dv5(rid, kind, ref, bind, ids):
    if ref not in ISSUED: ISSUED[ref] = (bind["delivery_id"], bind["schedule"]); return True
    return ISSUED[ref] == (bind["delivery_id"], bind["schedule"])
dv4.settings = lambda: {'p': 4}; dv5.settings = lambda: {'p': 5}
class Identity(unittest.TestCase):
    def test_1_the_requested_ids_are_part_of_the_delivery_identity(self):
        p = pk(); a = ledger(p, ["H1_LAST"]).account("r"); b = ledger(p, ["H1_LAST", "MN1_MEAN12"], extra=["MN1_MEAN12"]).account("r"); c = ledger(p, ["H1_LAST"]).account("r")
        self.assertNotEqual(a["delivery_id"], b["delivery_id"]); self.assertEqual(a["delivery_id"], c["delivery_id"], "stable for the same delivery")
        s = six(); p2 = D.build(s, FEATS, cutoff_of(s), demand={"FW": ["H1_LAST"], "ML": ["MN1_MEAN12"]})
        x = ledger(p2, ["H1_LAST"]).account("r"); y = ledger(p2, ["MN1_MEAN12"], side="ML").account("r"); self.assertNotEqual(x["delivery_id"], y["delivery_id"])
class Verifier(unittest.TestCase):
    def test_2_a_v1_verifier_is_never_shown_as_a_verified_delivery(self):
        a = ledger(pk(), ["H1_LAST"]).account("r"); self.assertEqual({v for k, v in a["basis"].items() if k != "dispatched"}, {"V1_VERIFIED_UNBOUND_TO_THE_DELIVERY:V1"}); self.assertNotIn("INDEPENDENTLY_VERIFIED:V1", a["basis"].values())
    def test_3_the_same_refs_and_v1_args_across_changed_packages_and_schedules_are_not_proof_of_either(self):
        base = pk(); seen = []
        for sched in ("15m", "60m", "120m"):
            for cut in (0, 1):
                s = six(); p = D.build(s, FEATS, cutoff_of(s) + cut, demand={"FW": ["H1_LAST"]}); a = ledger(p, ["H1_LAST"], schedule=sched).account("r"); seen.append(set(a["basis"].values()) - {"CLAIMED_ONLY"})
        self.assertEqual(seen, [{"V1_VERIFIED_UNBOUND_TO_THE_DELIVERY:V1"}] * 6, "identical refs verify under V1 for 6 different package/schedule pairs; none is shown as an independently verified delivery")
    def test_4_the_delivery_bound_port_sees_the_whole_delivery_and_refuses_a_foreign_one(self):
        p = pk(); calls = CALLS; calls.clear(); good = GOOD; good.clear(); good.update({"RC-1", "RC-2", "RC-3"}); dv = dv4      # R116: the verifier keeps its state at module scope, never in a mutating closure (a closure that changes after approval is a changed verifier)
        L = ledger(p, ["H1_LAST"], dv=dv); a = L.account("r")
        self.assertEqual({v for k, v in a["basis"].items() if k != "dispatched"}, {"DELIVERY_VERIFIED_NO_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT:V1"}); self.assertEqual({c[1] for c in calls}, {a["delivery_id"]}); self.assertEqual({c[3] for c in calls}, {"15m"}); self.assertEqual(len(calls), 3)
        good.clear()
        with self.assertRaises(Exception) as cm: ledger(p, ["H1_LAST"], dv=dv)
        self.assertEqual(cm.exception.code, P + "CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD")
    def test_5_a_receipt_issued_for_one_delivery_is_refused_for_another_by_the_bound_port(self):
        p = pk(); ISSUED.clear(); dv = dv5
        ledger(p, ["H1_LAST"], schedule="15m", dv=dv)
        self.assertEqual(code(ledger, p, ["H1_LAST"], schedule="60m", dv=dv), P + "CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD", "the same refs against a changed schedule: refused")
    def test_6_the_v1_argument_shape_is_unchanged(self):
        seen = []
        def rv(rid, kind, ref, want, ids): seen.append((rid, kind, ref, tuple(sorted(want)), ids)); return True
        ledger(pk(), ["H1_LAST"], rv=rv); self.assertTrue(seen and all(len(x) == 5 and x[3] == ("cutoff", "dispatch_id", "effective_version", "side") and list(x[4]) == ["H1_LAST"] for x in seen), seen)
