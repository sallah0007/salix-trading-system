"""R118 item 7 (package/ledger; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production verifier appointed). FOUND on 76d12096: `ConsumerLedger.evidence` read a MISSING predecessor as the empty set (`self._ev.get((rid, prev), ())`), so an EMPTY `ids` list jumped straight to acknowledged / received / used (12 cases verified), and the order / conflict decisions came AFTER the receipt and delivery verifier callbacks, so a non-empty jump (H1_LAST) was held only after the verifier had been called. WHY MISSED: R117's order controls always recorded the predecessor first and counted refusals, never the callbacks. FIX: a missing predecessor is out of order; order and conflict are decided BEFORE any callback."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r115_ledger import v1, real_dv, SEEN, approve, cr
KINDS = ("acknowledged", "received", "used")
CALLS = []      # module state (a closure value would change the verifier identity: R117 fixes verifier code at construction)
def rv(rid, kind, ref, want, ids): CALLS.append(("rv", kind)); return v1(rid, kind, ref, want, ids)
def dv(rid, kind, ref, bind, ids): CALLS.append(("dv", kind)); return real_dv(rid, kind, ref, bind, ids)
dv.settings = lambda: {'policy': 'SIM-DV-1'}
def fresh(side, calls):
    CALLS.clear(); p = pk(side)
    L = D.ConsumerLedger(p, strict=True, receipt_verify=rv, verifier_id="V1", delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(dv))
    L.request(side, "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); return L, {"dispatch_id": "D1", "effective_version": "v1", "side": side, "cutoff": p["cutoff"]}
class Order(unittest.TestCase):
    def setUp(self): SEEN.clear()
    def test_1_a_jump_over_a_missing_predecessor_is_held_before_any_callback_with_empty_or_full_ids_on_both_sides(self):
        n = 0
        for side in ("FW", "ML"):
            for kind in KINDS:
                for ids in ([], ["H1_LAST"]):
                    SEEN.clear(); calls = []; L, want = fresh(side, calls); before = L.export(); c = cr(L.evidence, "r", kind, ids, binding=dict(want), receipt_ref="RC-X")
                    self.assertEqual(c, "SIM_DAILY_CONSUMER_EVIDENCE_OUT_OF_ORDER_HELD", (side, kind, ids, c)); self.assertEqual(list(CALLS), [], (side, kind, ids, "no verifier was called")); self.assertEqual(L.export(), before); n += 1
        self.assertEqual(n, 12)
    def test_2_the_in_order_chain_and_an_exact_repeat_are_unchanged(self):
        for side in ("FW", "ML"):
            SEEN.clear(); calls = []; L, want = fresh(side, calls); L.evidence("r", "dispatched", ["H1_LAST"], binding=dict(want), receipt_ref=None)
            for i, k in enumerate(KINDS): L.evidence("r", k, ["H1_LAST"], binding=dict(want), receipt_ref="RC-%d" % i)
            n = len(L.export()); L.evidence("r", "used", ["H1_LAST"], binding=dict(want), receipt_ref="RC-2"); self.assertEqual(len(L.export()), n)
            self.assertEqual(cr(L.evidence, "r", "used", [], binding=dict(want), receipt_ref="RC-2"), "SIM_DAILY_CONSUMER_EVIDENCE_CONFLICT_HELD")
if __name__ == "__main__": unittest.main()
class Typed(unittest.TestCase):
    def setUp(self): SEEN.clear()
    def test_3_a_resealed_outer_cutoff_as_the_equal_float_is_held_and_the_exact_export_replays(self):
        from .test_r115_ledger import reseal, replay
        from .test_r117_ledger import build
        for side in ("FW", "ML"):
            p = pk(side); SEEN.clear(); L = build(p, side, ("dispatch_id", "effective_version", "side", "cutoff")); b = L.export_bound(); self.assertIs(type(b["cutoff"]), int, "the control cutoff is an int")
            SEEN.clear(); from .test_r117_ledger import KW; self.assertIsNone(cr(replay, p, b, **KW()), side)
            bad = reseal(dict(b, cutoff=float(b["cutoff"]))); SEEN.clear(); self.assertEqual(cr(replay, p, bad, **KW()), "SIM_DAILY_CONSUMER_REPLAY_PACKAGE_DIFFERS_HELD", side)
ALLOW = {"RC-0", "RC-1", "RC-2", "RC-3"}
def _dv_adds(rid, kind, ref, bind, ids):
    if ref == "RC-ADD": ALLOW.add("RC-ADD")      # the callback widens the allow set it consults, then answers from the widened set
    return ref in ALLOW
_dv_adds.settings = lambda: sorted(ALLOW)
def _dv_removes(rid, kind, ref, bind, ids):
    ok = ref in ALLOW
    if ref == "RC-1": ALLOW.discard("RC-3")      # the callback shrinks the allow set after consulting it
    return ok
_dv_removes.settings = lambda: sorted(ALLOW)
class Callback(unittest.TestCase):
    def _go(self, dvf, refs):
        ALLOW.clear(); ALLOW.update({"RC-0", "RC-1", "RC-2", "RC-3"}); SEEN.clear(); p = pk("FW")
        L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dvf, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(dvf))
        L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}; codes = []
        L.evidence("r", "dispatched", ["H1_LAST"], binding=dict(want), receipt_ref=None)
        for k, ref in zip(("acknowledged", "received", "used"), refs): codes.append(cr(L.evidence, "r", k, ["H1_LAST"], binding=dict(want), receipt_ref=ref))
        return L, codes
    def test_4_an_allow_set_changed_inside_the_callback_is_held_and_the_unchanged_control_accepts(self):
        L, codes = self._go(real_dv, ["RC-0", "RC-1", "RC-2"]); self.assertEqual(codes, [None, None, None], "control: no settings change")
        for dvf, refs, label in ((_dv_adds, ["RC-0", "RC-ADD", "RC-2"], "added"), (_dv_removes, ["RC-0", "RC-1", "RC-2"], "removed")):
            L, codes = self._go(dvf, refs); self.assertIn("SIM_DAILY_CONSUMER_DELIVERY_VERIFIER_CHANGED_DURING_THE_CALLBACK_HELD", codes, label)
            held = codes.index("SIM_DAILY_CONSUMER_DELIVERY_VERIFIER_CHANGED_DURING_THE_CALLBACK_HELD"); self.assertEqual(sum(1 for e in L.export() if e[0] == "evidence"), 1 + held, (label, "the held evidence was never written"))
