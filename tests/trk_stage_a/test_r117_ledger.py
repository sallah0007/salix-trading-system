"""R117 items 8 and 9 (package/ledger level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production verifier appointed). FOUND on R116 (reproduced on 8fb50586): (a) REGRESSION: `_exact` compared `list(a) == list(b)` for mappings, so the CORRECT binding built in another key order was held at `dispatched` (R115 passed all 24 orders per side; R116 passed 1 of 24); (b) after a complete ledger, `L._log.pop()` exported and replayed with `used` None (independent 3 -> 2) while live state was unchanged; a duplicated entry exported and the replay re-export differed; a removed request, request[4] -> v2, request[5] -> 2h or used[4].cutoff+1 exported and held only on replay; (c) a delivery verifier that consults a module-global allow set was approved by CODE only: after `ALLOW.add('RC-NEW')` and a resealed `used` ref the same code fingerprint replayed INDEPENDENTLY_VERIFIED. WHY the R116 tests missed them: test 9 checked only existing entries (a subset), the helper built `want` in ONE order, and the verifier fixture had no mutable settings. FIX: typed key-SET equality (insertion order ignored); a complete typed bijection of the log with the live state before export and after replay; a verifier identity = code fingerprint + its DECLARED immutable settings digest, pinned by the approval record. LIMIT (named): settings a verifier consults but does not declare cannot be bound."""
import itertools, unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r115_ledger import v1, real_dv, SEEN, approve, reseal, replay, cr
P = "SIM_DAILY_"
KEYS = ("dispatch_id", "effective_version", "side", "cutoff")
def want_in(order, side_, p, **over):
    v = {"dispatch_id": "D1", "effective_version": "v1", "side": side_, "cutoff": p["cutoff"]}; v.update(over); return {k: v[k] for k in order}
def build(p, side, order, dv=real_dv, upto=4, auth=None):
    L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=auth or approve(dv))
    L.request(side, "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1")
    for i, k in enumerate(L.ORDER[:upto]): L.evidence("r", k, ["H1_LAST"], binding=want_in(order, side, p), receipt_ref="RC-%d" % i)
    return L
KW = lambda dv=real_dv, auth=None: dict(delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=auth or approve(dv))
VA = lambda b: (lambda v: {"status": "APPROVED", "verifier": v, "fp": b["verifier_fp"]})
class Base(unittest.TestCase):
    def setUp(self): SEEN.clear()
class Order(Base):
    def test_1_every_key_order_of_the_correct_binding_passes_on_both_sides_and_exports_identically(self):
        digs = {}
        for side in ("FW", "ML"):
            p = pk(side); ds = set()
            for order in itertools.permutations(KEYS):
                SEEN.clear(); self.assertEqual(cr(build, p, side, order), None, (side, order, "a correct binding in ANY key order is accepted, never refused")); SEEN.clear(); L = build(p, side, order); ds.add(L.export_bound()["log_digest"]); self.assertEqual(L.account("r")["counts"]["DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT"], 3, (side, order, "no approved snapshot: R120 gives no independent credit, the order test is about acceptance and the canonical digest"))
            digs[side] = ds; self.assertEqual(len(ds), 1, "the stored binding is canonical: key order never reaches the export (" + side + ")")
    def test_2_a_wrong_side_or_a_float_cutoff_is_held_in_every_order_and_the_export_is_unchanged(self):
        n = 0
        for side in ("FW", "ML"):
            p = pk(side); other = "ML" if side == "FW" else "FW"
            for order in itertools.permutations(KEYS):
                for over in ({"side": other}, {"cutoff": float(p["cutoff"])}):
                    SEEN.clear(); L = build(p, side, order, upto=1); before = L.export_bound()
                    self.assertEqual(cr(L.evidence, "r", "acknowledged", ["H1_LAST"], binding=want_in(order, side, p, **over), receipt_ref="RC-1"), P + "CONSUMER_EVIDENCE_BINDING_DIFFERS_HELD", (side, order, over)); self.assertEqual(L.export_bound(), before); n += 1
        self.assertEqual(n, 96)
    def test_3_exact_typed_sets_recursively_lists_ordered_mapping_order_ignored(self):
        self.assertTrue(D._exact({"a": 1, "b": (1, 2)}, {"b": (1, 2), "a": 1}))
        for a, b in (({"a": 1}, {"a": True}), ({"a": 1}, {"a": 1, "b": 2}), ({"a": [1, 2]}, {"a": [2, 1]}), ({"a": (1,)}, {"a": [1]}), ({"a": 1.0}, {"a": 1})): self.assertFalse(D._exact(a, b), (a, b))
class Bijection(Base):
    def _mutations(self, L):
        log = L._log; ev = [i for i, e in enumerate(log) if e[0] == "evidence"]; used = next(i for i, e in enumerate(log) if e[0] == "evidence" and e[2] == "used")
        return (("pop_used", lambda: log.pop()), ("append_duplicate", lambda: log.append(log[-1])), ("remove_request", lambda: log.pop(0)), ("request_version", lambda: log.__setitem__(0, log[0][:4] + ("v2",) + log[0][5:])), ("request_schedule", lambda: log.__setitem__(0, log[0][:5] + ("2h",) + log[0][6:])), ("used_cutoff", lambda: log.__setitem__(used, log[used][:4] + (dict(log[used][4], cutoff=log[used][4]["cutoff"] + 1),) + log[used][5:])))
    def test_4_each_log_mutation_holds_at_EXPORT_not_only_at_replay_on_both_sides(self):
        for side in ("FW", "ML"):
            for name in ("pop_used", "append_duplicate", "remove_request", "request_version", "request_schedule", "used_cutoff"):
                SEEN.clear(); p = pk(side); L = build(p, side, KEYS); dict(self._mutations(L))[name]()
                self.assertEqual(cr(L.export_bound), P + "CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", (side, name))
    def test_5_legitimate_partial_histories_export_and_replay_exactly(self):
        for side in ("FW", "ML"):
            for upto in (0, 1, 2, 3, 4):
                SEEN.clear(); p = pk(side); L = build(p, side, KEYS, upto=upto); b = L.export_bound(); SEEN.clear(); r = replay(p, b, **KW(), verifier_authority=VA(b)); self.assertEqual(r.export_bound()["log_digest"], b["log_digest"], (side, upto))
class Policy(Base):
    def test_6_a_verifier_that_consults_a_mutable_allow_set_is_bound_by_its_declared_settings_and_a_pinned_approval(self):
        ALLOW = {"RC-0", "RC-1", "RC-2", "RC-3"}
        def dv(rid, kind, ref, bind, ids): return ref in ALLOW
        dv.settings = lambda: sorted(ALLOW)
        pin = D._dv_identity(dv); auth = lambda v: {"status": "APPROVED", "verifier": v, "fp": pin, "version": "dv-1"}
        p = pk(); L = build(p, "FW", KEYS, dv=dv, auth=auth); b = L.export_bound(); self.assertEqual(b["delivery_verifier_fp"], pin); self.assertIsNone(cr(replay, p, b, **KW(dv, auth), verifier_authority=VA(b)), "control: replay under the pinned approval")
        f = reseal(b, lambda e: e[:5] + ("RC-NEW",) + e[6:] if e[0] == "evidence" and e[2] == "used" else e)
        ALLOW.add("RC-NEW")      # the same code, a larger allow set, a resealed used ref
        try:
            self.assertEqual(cr(replay, p, f, **KW(dv, auth), verifier_authority=VA(b)), P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_DIFFERS_OR_NOT_IN_THE_EXPORT_HELD", "the changed settings change the verifier identity recorded in the export: held before any verification")
            self.assertEqual(cr(D.ConsumerLedger, p, strict=True, receipt_verify=v1, verifier_id="V1", **KW(dv, auth)), P + "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD", "and a NEW ledger cannot be built under the old approval either")
        finally: ALLOW.discard("RC-NEW")
        SEEN.clear(); self.assertIsNone(cr(replay, p, b, **KW(dv, auth), verifier_authority=VA(b)), "restoring the settings restores the pass")
        revoked = lambda v: dict(auth(v), status="REVOKED"); self.assertEqual(cr(replay, p, b, **KW(dv, revoked), verifier_authority=VA(b)), P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_NOT_APPROVED_HELD")
    def test_7_a_verifier_without_declared_settings_is_never_code_only_authority(self):
        def bare(rid, kind, ref, bind, ids): return True
        self.assertEqual(cr(D.ConsumerLedger, pk(), strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=bare, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=lambda v: {"status": "APPROVED"}), P + "CONSUMER_DELIVERY_VERIFIER_SETTINGS_NOT_DECLARED_HELD")
if __name__ == "__main__": unittest.main()
