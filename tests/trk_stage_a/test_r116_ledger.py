"""R116 item 12 (package/ledger level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production verifier appointed). FOUND on R115 (reproduced on the exact old revision 8459f76b): (a) a replay of a delivery-verified export whose `used` evidence entry was shortened to six elements (or given a None delivery digest) skipped the delivery comparison and was labelled INDEPENDENTLY_VERIFIED, and the re-export changed; (b) a delivery verifier that always returned True was 'verified' at the ORIGINAL use with no approval; (c) a binding with a float cutoff equal to the int one passed and the verifier saw the reconstructed value; (d) the sealed code fingerprint was recomputed at export, so changing a captured closure value after the evidence restamped a fresh export. WHY the R115 tests missed them: they replayed only entries produced by the ledger itself (always seven elements), used a verifier approved only at replay, compared loosely with `==`, and never mutated a closure after construction."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r115_ledger import v1, real_dv, SEEN, approve, ledger, reseal, replay, cr, ALWAYS
P = "SIM_DAILY_"
KW = lambda dv=real_dv, ver="dv-1": dict(delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version=ver, delivery_verifier_authority=approve(dv, ver))
class Base(unittest.TestCase):
    def setUp(self): SEEN.clear()
class Shape(Base):
    def test_1_a_shortened_or_none_digest_used_entry_never_skips_the_delivery_comparison(self):
        p = pk(); b = ledger(p, ["H1_LAST"], dv=real_dv).export_bound(); ok = replay(p, b, **KW(), verifier_authority=lambda v: {"status": "APPROVED", "verifier": v, "fp": b["verifier_fp"]}); self.assertEqual(set(ok.account("r")["basis"].values()) - {"CLAIMED_ONLY"}, {"DELIVERY_VERIFIED_NO_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT:DV"})
        for name, mut, want in (("six", lambda e: e[:6] if e[0] != "request" and e[2] == "used" else e, "CONSUMER_REPLAY_LOG_ENTRY_MALFORMED_HELD"), ("none", lambda e: e[:6] + (None,) + e[7:] if e[0] != "request" and e[2] == "used" else e, "CONSUMER_REPLAY_DELIVERY_BINDING_MISSING_HELD"), ("seven_short", lambda e: e[:6] + ("ab",) + e[7:] if e[0] != "request" and e[2] == "used" else e, "CONSUMER_REPLAY_LOG_ENTRY_MALFORMED_HELD"), ("dispatched_with_digest", lambda e: e[:6] + ("0" * 64,) + e[7:] if e[0] != "request" and e[2] == "dispatched" else e, "CONSUMER_REPLAY_DELIVERY_BINDING_MISSING_HELD")):
            f = reseal(b, mut)
            for ver in ("dv-1",):
                SEEN.clear(); self.assertEqual(cr(replay, p, f, **KW(real_dv, ver), verifier_authority=lambda v: {"status": "APPROVED", "verifier": v, "fp": b["verifier_fp"]}), P + want, name)
    def test_2_every_entry_has_the_exact_shape(self):
        p = pk(); b = ledger(p, ["H1_LAST"], dv=real_dv).export_bound(); va = lambda v: {"status": "APPROVED", "verifier": v, "fp": b["verifier_fp"]}
        for name, mut in (("list_entry", lambda e: list(e)), ("empty", lambda e: ()), ("unknown_tag", lambda e: ("zzz",) + e[1:]), ("request_short", lambda e: e[:7] if e[0] == "request" else e)):
            self.assertEqual(cr(replay, p, reseal(b, mut), **KW(), verifier_authority=va), P + "CONSUMER_REPLAY_LOG_ENTRY_MALFORMED_HELD", name)
CALLS = []
def counting_dv(rid, kind, ref, bind, ids): CALLS.append((kind, ref)); return ref.startswith("RC-")
counting_dv.settings = lambda: {'p': 'count'}
class Order(Base):
    def test_1b_a_replayed_entry_without_the_recorded_digest_is_held_BEFORE_the_verifier_runs(self):
        p = pk(); CALLS.clear(); b = ledger(p, ["H1_LAST"], dv=counting_dv).export_bound(); CALLS.clear()
        f = reseal(b, lambda e: e[:6] + (None,) + e[7:] if e[0] != "request" and e[2] == "acknowledged" else e)
        self.assertEqual(cr(replay, p, f, **KW(counting_dv), verifier_authority=lambda v: {"status": "APPROVED", "verifier": v, "fp": b["verifier_fp"]}), P + "CONSUMER_REPLAY_DELIVERY_BINDING_MISSING_HELD"); self.assertEqual(CALLS, [], "the delivery verifier was never asked about an entry that carries no recorded digest")
class Authority(Base):
    def test_3_a_delivery_verifier_needs_an_approval_at_the_original_use(self):
        p = pk()
        self.assertEqual(cr(D.ConsumerLedger, p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=ALWAYS, delivery_verifier_id="DV", delivery_verifier_version="dv-1"), P + "CONSUMER_DELIVERY_VERIFIER_AUTHORITY_REQUIRED_HELD")
        for name, a, want in (("revoked", lambda v: {"status": "REVOKED", "verifier": v, "fp": D._dv_identity(ALWAYS), "version": "dv-1"}, "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD"), ("other_fp", lambda v: {"status": "APPROVED", "verifier": v, "fp": "0" * 64, "version": "dv-1"}, "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD"), ("other_version", lambda v: {"status": "APPROVED", "verifier": v, "fp": D._dv_identity(ALWAYS), "version": "dv-2"}, "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD"), ("other_id", lambda v: {"status": "APPROVED", "verifier": "OTHER", "fp": D._dv_identity(ALWAYS), "version": "dv-1"}, "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD"), ("none", lambda v: None, "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD")):
            self.assertEqual(cr(D.ConsumerLedger, p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=ALWAYS, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=a), P + want, name)
    def test_4_an_approval_withdrawn_between_the_use_and_the_export_holds_the_export(self):
        p = pk(); state = {"ok": True}
        auth = lambda v: {"status": "APPROVED" if state["ok"] else "REVOKED", "verifier": v, "fp": D._dv_identity(real_dv), "version": "dv-1"}
        L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=real_dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=auth)
        L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
        L.evidence("r", "dispatched", binding=dict(want)); L.evidence("r", "acknowledged", binding=dict(want), receipt_ref="RC-1"); self.assertEqual(L.export_bound()["format"], "CONSUMER_LEDGER_BOUND_V1")
        state["ok"] = False; self.assertEqual(cr(L.export_bound), P + "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD"); self.assertEqual(cr(L.evidence, "r", "received", binding=dict(want), receipt_ref="RC-2"), P + "CONSUMER_DELIVERY_VERIFIER_NOT_APPROVED_HELD"); self.assertIsNone(L.account("r")["received"], "no evidence written by the refused call")
    def test_5_a_captured_value_changed_after_the_evidence_is_held_and_never_restamped(self):
        p = pk()
        def make(prefix):
            def dv(rid, kind, ref, bind, ids): return ref.startswith(prefix)
            dv.settings = lambda: {'p': 'make'}
            return dv
        dv = make("RC-"); L = ledger(p, ["H1_LAST"], dv=dv); self.assertEqual(L.export_bound()["delivery_verifier_fp"], D._dv_identity(dv))
        dv.__closure__[0].cell_contents = "R"
        self.assertEqual(cr(L.export_bound), P + "CONSUMER_DELIVERY_VERIFIER_CHANGED_AFTER_CONSTRUCTION_HELD", "the fingerprint recorded at construction, not recomputed at export")
        self.assertEqual(cr(L.export_bound), P + "CONSUMER_DELIVERY_VERIFIER_CHANGED_AFTER_CONSTRUCTION_HELD", "a second export of the same log is no different")
class Typed(Base):
    def test_6_a_loosely_equal_binding_is_held_and_the_verifier_sees_the_exact_one(self):
        p = pk(); seen = []
        def rv(rid, kind, ref, want, ids): seen.append(dict(want)); return ref.startswith("RC-")
        L = D.ConsumerLedger(p, strict=True, receipt_verify=rv, verifier_id="V1"); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1")
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
        L.evidence("r", "dispatched", binding=dict(want))
        for name, cut in (("float", float(p["cutoff"])), ("plus_one", p["cutoff"] + 1), ("bool_like", True if p["cutoff"] == 1 else str(p["cutoff"]))):
            self.assertEqual(cr(L.evidence, "r", "acknowledged", binding=dict(want, cutoff=cut), receipt_ref="RC-1"), P + "CONSUMER_EVIDENCE_BINDING_DIFFERS_HELD", name)
        self.assertEqual(seen, [], "the verifier was never reached by a loosely-equal binding")
        L.evidence("r", "acknowledged", binding=dict(want), receipt_ref="RC-1"); self.assertEqual(len(seen), 1); self.assertTrue(all(type(seen[0][k]) is type(want[k]) and seen[0][k] == want[k] for k in want))
    def test_7_exact_equality_distinguishes_bool_int_float_and_list_tuple(self):
        for a, b in ((1, True), (22, 22.0), ([1], (1,)), ({"a": 1}, {"a": True}), ((1, (2, 3)), (1, (2, 3.0)))): self.assertFalse(D._exact(a, b), (a, b)); self.assertFalse(D._exact(b, a), (b, a))
        for a in (1, "x", (1, (2, [3])), {"a": [1, 2], "b": None}): self.assertTrue(D._exact(a, __import__("copy").deepcopy(a)))
class Surface(Base):
    def test_8_a_list_dispatch_id_is_refused_and_a_snapshot_edit_never_reaches_the_live_log(self):
        p = pk(); L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1"); d = ["D1"]
        self.assertEqual(cr(L.request, "FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id=d), P + "CONSUMER_REQUEST_DISPATCH_ID_MALFORMED_HELD"); d[0] = "D2"; self.assertEqual(L.export(), ())
        L2 = ledger(p, ["H1_LAST"]); before = L2.export_bound(); snap = L2.export_bound(); log = [list(e) for e in snap["log"]]; log[0][6] = "D2"; snap["log"] = log; snap["values"] = ()
        self.assertEqual(L2.export_bound(), before, "the live ledger is unchanged by an edit of an exported snapshot")
    def test_9_the_export_is_held_when_the_log_differs_from_the_live_state(self):
        p = pk(); L = ledger(p, ["H1_LAST"], dv=real_dv)
        i = next(n for n, e in enumerate(L._log) if e[0] == "evidence" and e[2] == "used"); good = L._log[i]
        for name, e in (("receipt_ref", good[:5] + ("RC-X",) + good[6:]), ("ids", good[:3] + ((),) + good[4:]), ("digest", good[:6] + ("0" * 64,))):
            L._log[i] = e; self.assertEqual(cr(L.export_bound), P + "CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", name)
        L._log[i] = good; self.assertEqual(L.export_bound()["format"], "CONSUMER_LEDGER_BOUND_V1")
        j = next(n for n, e in enumerate(L._log) if e[0] == "request"); r = L._log[j]; L._log[j] = r[:6] + ("D9",) + r[7:]; self.assertEqual(cr(L.export_bound), P + "CONSUMER_EXPORT_LOG_DIFFERS_FROM_THE_LIVE_STATE_HELD", "request dispatch id"); L._log[j] = r
    def test_10_claimed_and_verified_are_counted_separately(self):
        p = pk(); a = ledger(p, ["H1_LAST"]).account("r"); self.assertEqual(a["counts"], {"INDEPENDENTLY_VERIFIED": 0, "V1_VERIFIED_UNBOUND_TO_THE_DELIVERY": 3, "CLAIMED_ONLY": 1, "DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT": 0})
        b = ledger(p, ["H1_LAST"], dv=real_dv).account("r"); self.assertEqual(b["counts"], {"INDEPENDENTLY_VERIFIED": 0, "V1_VERIFIED_UNBOUND_TO_THE_DELIVERY": 0, "CLAIMED_ONLY": 1, "DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT": 3})
        L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1"); L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); self.assertEqual(L.account("r")["counts"], {"INDEPENDENTLY_VERIFIED": 0, "V1_VERIFIED_UNBOUND_TO_THE_DELIVERY": 0, "CLAIMED_ONLY": 0, "DELIVERY_VERIFIED_WITHOUT_A_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT": 0})
if __name__ == "__main__": unittest.main()
