"""R103 S3 A07-4 regression (P7 supporting; opt-in SIM; CODER_AUTHORED_EXECUTION; `qualified` False; NOT a governed journal source; no new authority; the FIRST-resolution comparison stays withdrawn (R102)).
Manager's limit (R102 section on A07-4): forge the seq-33 `SNAPSHOT_RESOLVED` with `test_r101_journal.rewrite`, then APPEND a fully valid record 34 through `ObjectStoreJournal.append`. `JV.verify` is valid; `_reopen_semantics` passes 34 (it equals the forged 33) but rejects 33; `chain_transition` checks BOTH, so the composite holds. This file makes that an EXECUTABLE regression with an independently sealed prefix (the carried `pin=`), several legitimate resolutions, warm, cold and cold-of-cold readers, and every consumer (read / current_use / run / seal). RESULT: no gap demonstrated; nothing in the runtime changed for A07-4. NAMED LIMIT (unchanged): with NO pin carried a pin-less re-seal is indistinguishable from a legitimate one; the pin is the only independent witness and `pin=` is opt-in."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_journal_verify as JV
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from . import test_r100_journal as J, test_r101_journal as T, r91_world as R
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def append_successor(g):
    """a fully VALID record 34 appended by the real journal writer, carrying the (forged) 33's body unchanged"""
    d = g.stores()["core"]._d; ks = sorted(x for x in d if x.startswith("SIMULATION/journal/rv/")); last = json.loads(d[ks[-1]][0]); assert last["kind"] == "SNAPSHOT_RESOLVED"
    j = ObjectStoreJournal(SimulationStore(g.stores()["core"]), "rv", last["writer"]); j.acquire_epoch(); return j.append(j.head(), "SNAPSHOT_RESOLVED", json.loads(last["body_json"]))
class Forged(unittest.TestCase):
    def test_1_a_forged_33_followed_by_a_valid_34_is_held_by_read_current_use_run_and_seal_with_the_carried_pin(self):
        for name in ("base_seal_hash", "query_asof_28_to_29", "resolved_manifest_hash"):
            k, a, s = J.done(); g, z = T.cold_composite(k, a, s); T.rewrite(g, T.EDITS[name]); r33 = z.read(a); self.assertNotEqual(r33["status"], "COMPLETE_VERIFIED", name + " (33 alone)")
            rec = append_successor(g); self.assertEqual(rec.seq, 34); ims = g.images()["core"]; ch, pb = JV.verify(ims, "rv"); self.assertEqual(pb, [], name + ": the chain itself is VALID (that is the Manager's limit)")
            r = z.read(a); self.assertEqual(r["status"], "INCONSISTENT", (name, r["problems"][:2])); self.assertFalse(z.current_use()["eligible"], name); self.assertEqual(code(z.run), "SIM_COMPOSITE_JOURNAL_NOT_THE_RECORDED_PREFIX_HELD", name); self.assertEqual(code(z.seal), "SIM_COMPOSITE_REBIND_HELD", name)
    def test_2_the_forgery_stays_held_for_a_fresh_cold_reader_of_the_forged_world(self):
        k, a, s = J.done(); g, z = T.cold_composite(k, a, s); T.rewrite(g, T.EDITS["base_seal_hash"]); append_successor(g)
        g2, c2 = R.cold(z.f); z2 = K.Composite(g2, c2, k.ledger, k.ver, s.get, evidence=k.evidence, pin=a); r = z2.read(a); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED", r["problems"][:2]); self.assertFalse(z2.current_use()["eligible"]); self.assertIsNotNone(code(z2.run))
class Legitimate(unittest.TestCase):
    def test_3_several_legitimate_resolutions_stay_verified_warm_and_cold_and_are_never_compared_with_the_first(self):
        k, a, s = J.done(); g, z = T.cold_composite(k, a, s); seen = [z.read(a)["status"]]
        for i in (2, 3, 4):
            g, c = R.cold(z.f); z = K.Composite(g, c, k.ledger, k.ver, s.get, evidence=k.evidence, pin=a); seen.append(z.read(a)["status"]); self.assertTrue(z.current_use()["eligible"], i); self.assertIsNone(code(z.run), i)
        self.assertEqual(set(seen), {"COMPLETE_VERIFIED"}); ims = g.images()["core"]; ch, pb = JV.verify(ims, "rv"); res = [json.loads(ims[JV.JOURNAL + "rv/%020d/%s" % (q, h)].decode()) for q, h, _ in ch]; self.assertGreaterEqual(len([r for r in res if r["kind"] == "SNAPSHOT_RESOLVED"]), 4)
if __name__ == "__main__": unittest.main()
