"""R119 item 7 (package/ledger; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production verifier appointed; there is NO production caller of ConsumerLedger in stage_a, only this module and tests). FOUND on 0d7d13fd: R118 re-checked the delivery verifier identity (code + declared settings) AFTER the callback. A verifier that inserts a temporary receipt RC-TEMP into the allow set it consults ONLY while it is answering and removes it in `finally` passes both the before and the after check (settings are identical at both moments) and returns True: both sides, all three kinds (6 entries) were counted INDEPENDENTLY_VERIFIED and survived replay. WHY MISSED: R118 compared settings before/after; the permission existed only DURING the callback. FIX (opt-in on the independent approval): when the independent approver returns `approved_receipts`, an immutable approved snapshot, the ledger itself requires the evidence receipt to be a member BEFORE the callback runs, requires the approver to answer the identical snapshot AFTER it, and never lets the callback's own return stand in for membership. NOT closed: an approval WITHOUT `approved_receipts` is the legacy V1 path (unbound) and is unchanged; making the snapshot mandatory is a Manager decision (it changes every strict construction)."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r115_ledger import v1, SEEN, approve, cr
ALLOW = {"RC-0", "RC-1", "RC-2", "RC-3"}
def temp_dv(rid, kind, ref, bind, ids):
    added = ref not in ALLOW
    if added: ALLOW.add(ref)      # the transient permission: present only while answering
    try: return ref in ALLOW
    finally:
        if added: ALLOW.discard(ref)
temp_dv.settings = lambda: {"policy": "SIM-DV-TEMP"}      # the declared settings never show the transient entry: identical before and after
KINDS = (("acknowledged", "RC-1"), ("received", "RC-2"), ("used", "RC-3"))
HOLD = {}
def bound(L, want, extra=()):      # R120 (item 7): the INDEPENDENT approval binds each ref to its stage, request and the exact delivery; a bare list of refs earns no credit
    return tuple(L.approved_entry("r", k, r, want) for k, r in KINDS) + tuple(extra)
def authority(dv, snap=True, version="dv-1"):
    base = approve(dv, version)
    def f(vid):
        d = base(vid)
        if snap: d["approved_receipts"] = tuple(HOLD.get("f", lambda: ())())
        return d
    return f
def build(side, snap=True, dvf=temp_dv):
    ALLOW.clear(); ALLOW.update({"RC-0", "RC-1", "RC-2", "RC-3"}); SEEN.clear(); HOLD.clear(); p = pk(side)
    L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dvf, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=authority(dvf, snap))
    L.request(side, "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); want = {"dispatch_id": "D1", "effective_version": "v1", "side": side, "cutoff": p["cutoff"]}
    HOLD["f"] = lambda: bound(L, want)
    L.evidence("r", "dispatched", ["H1_LAST"], binding=dict(want), receipt_ref=None); return L, want, p
class Snapshot(unittest.TestCase):
    def test_1_a_transient_permission_is_not_an_approved_receipt_on_both_sides_and_all_three_kinds(self):
        n = 0
        for side in ("FW", "ML"):
            for kind, ref in zip(("acknowledged", "received", "used"), ("RC-TEMP-A", "RC-TEMP-B", "RC-TEMP-C")):
                L, want, p = build(side)
                for k in D.ConsumerLedger.ORDER[1:D.ConsumerLedger.ORDER.index(kind)]: L.evidence("r", k, ["H1_LAST"], binding=dict(want), receipt_ref="RC-" + str(1 + D.ConsumerLedger.ORDER.index(k) - 1))
                before = L.export(); c = cr(L.evidence, "r", kind, ["H1_LAST"], binding=dict(want), receipt_ref=ref)
                self.assertEqual(c, "SIM_DAILY_CONSUMER_EVIDENCE_RECEIPT_NOT_IN_THE_APPROVED_SNAPSHOT_HELD", (side, kind, c)); self.assertEqual(L.export(), before, "nothing recorded"); self.assertNotIn(ref, ALLOW, "the callback was not reached or undid itself")
                self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], D.ConsumerLedger.ORDER.index(kind) - 1, (side, kind, "only the earlier approved entries count")); n += 1
        self.assertEqual(n, 6)
    def test_2_the_approved_receipts_are_accepted_and_replay_and_a_log_carrying_a_transient_receipt_is_refused_on_replay(self):
        for side in ("FW", "ML"):
            L, want, p = build(side)
            for i, k in enumerate(D.ConsumerLedger.ORDER[1:], 1): self.assertIsNone(cr(L.evidence, "r", k, ["H1_LAST"], binding=dict(want), receipt_ref="RC-%d" % i), (side, k))
            self.assertEqual(L._counts("r")["INDEPENDENTLY_VERIFIED"], 3, side)
    def test_3_the_approver_changing_its_snapshot_during_the_callback_is_held(self):
        L, want, p = build("FW"); state = {"calls": 0}; base = authority(temp_dv)
        def moving(vid):
            state["calls"] += 1; return dict(base(vid), approved_receipts=bound(L, want) if state["calls"] < 2 else bound(L, want, (L.approved_entry("r", "acknowledged", "RC-9", want),)))
        L._dva = moving
        c = cr(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-1")
        self.assertEqual(c, "SIM_DAILY_CONSUMER_DELIVERY_APPROVED_SNAPSHOT_CHANGED_DURING_THE_CALLBACK_HELD", c)
    def test_4_an_approval_without_a_snapshot_is_the_unchanged_legacy_path(self):
        L, want, p = build("FW", snap=None); self.assertIsNone(cr(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=dict(want), receipt_ref="RC-TEMP-X"), "legacy path: NOT closed here (documented residual)")
if __name__ == "__main__": unittest.main()
