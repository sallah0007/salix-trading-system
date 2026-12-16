"""R101 items 34 (P7 supporting tests; S3; A07-4 evidence only; opt-in SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False; NOT a governed journal source).
FOUND on R100 (tools/evidence/r101_repro_before.txt section 34): (a) `current_use()["eligible"]` stayed True after the evidence store was cleared, the pin digest changed or a VALID forged successor was appended, while `run` held (EVIDENCE_DIFFERS_FROM_THE_ORIGINAL_PIN / JOURNAL_NOT_THE_RECORDED_PREFIX); (b) the cold-reopen Core record `SIMULATION/journal/rv/..33 SNAPSHOT_RESOLVED` was checked only by hash chain and KIND, so a record whose body was CHANGED and RE-HASHED (query_asof 28 -> 29, an availability set to None, another base seal or manifest hash, another writer; head, key and record_hash re-encoded with the real canonical encoders) was accepted warm, cold and on re-seal.
R101: `current_use` applies the same `journal_problems` and recorded-prefix / pinned-evidence checks a run applies (`journal`, `recorded` keys); `chain_transition` checks the reopen record against an INDEPENDENT expectation from the verified chain itself: its body equals, byte for byte, the body of the most recent earlier `SNAPSHOT_RESOLVED` record of the same namespace (a reopen re-resolves the SAME sealed snapshot) and its writer is the declared reopen writer. UNBOUND (named): seq, prev_hash, epoch and record_hash are bound by chain verification only; there is no governed source for the reopen contents; a first resolution with no original to compare is held. Report, read, run, seal and cold agree; an unrelated legitimate successor (the unmodified reopen) is the positive control; nothing is repaired destructively and no anchor is minted over changed evidence."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K
from tracker_component.canonical import canonical_json
from tracker_component.journal_port import record_hash
from stage_a.storage.byte_primitives import canonical_bytes
from . import test_r100_journal as J, r91_world as R
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def cold_composite(k, a, s):
    g, c = R.cold(k.f); return g, K.Composite(g, c, k.ledger, k.ver, s.get, evidence=k.evidence, pin=a)
def rewrite(g, edit):
    """change the seq-33 reopen record's body, then RE-ENCODE it exactly as the writer would (canonical body, recomputed record_hash, head and key updated, versions preserved)"""
    d = g.stores()["core"]._d; ks = sorted(x for x in d if x.startswith("SIMULATION/journal/rv/")); old = ks[-1]; rec = json.loads(d[old][0]); assert rec["kind"] == "SNAPSHOT_RESOLVED" and rec["seq"] == 33
    body = json.loads(rec["body_json"]); writer = edit(body, rec); rec["body_json"] = canonical_json(body); rec["record_hash"] = record_hash(rec["seq"], rec["prev_hash"], rec["kind"], rec["body_json"])
    ver = d[old][1]; del d[old]; d["SIMULATION/journal/rv/%020d/%s" % (rec["seq"], rec["record_hash"])] = (canonical_bytes(rec), ver)
    hv = d["SIMULATION/head/rv"]; h = json.loads(hv[0]); h["hash"] = rec["record_hash"]; d["SIMULATION/head/rv"] = (canonical_bytes(h), hv[1])
EDITS = {"query_asof_28_to_29": lambda b, r: b.__setitem__("query_asof", 29), "availability_none": lambda b, r: b["entries"][0].__setitem__(4, None), "base_seal_hash": lambda b, r: b.__setitem__("base_seal_hash", "0" * 64), "resolved_manifest_hash": lambda b, r: b.__setitem__("resolved_manifest_hash", "0" * 64), "writer_other": lambda b, r: r.__setitem__("writer", "other-writer")}
class CurrentUse(unittest.TestCase):
    def test_1_current_use_agrees_with_the_run_for_a_cleared_store_a_changed_pin_and_a_forged_successor(self):
        for how in ("clear_evidence", "pin_digest", "forged_successor"):
            k, a, s = J.done(); self.assertTrue(k.current_use()["eligible"], "control"); k.pin = copy.copy(a)
            if how == "clear_evidence": k.evidence._d.clear()
            elif how == "pin_digest": k.pin.digest = "0" * 64
            else: J.forge_valid_successor(k)
            cu = k.current_use(); self.assertFalse(cu["eligible"], how); self.assertIsNotNone(code(k.run), how)
            self.assertTrue(cu["recorded"].startswith("HELD:") or cu["journal"].startswith("HELD:"), (how, cu["recorded"], cu["journal"]))
    def test_2_the_unmodified_world_stays_eligible_with_both_new_keys_eligible(self):
        k, a, s = J.done(); cu = k.current_use(); self.assertEqual((cu["journal"], cu["recorded"], cu["eligible"]), ("ELIGIBLE", "ELIGIBLE", True))
class Reopen(unittest.TestCase):
    def test_3_positive_control_the_unmodified_cold_reopen_record_is_the_legitimate_successor_everywhere(self):
        k, a, s = J.done(); g, z = cold_composite(k, a, s); self.assertEqual(z.read(a)["status"], "COMPLETE_VERIFIED"); self.assertIsNone(code(z.run)); self.assertTrue(z.current_use()["eligible"])
    def test_4_each_rehashed_change_is_refused_warm_cold_run_seal_and_current_use_alike(self):
        for name, edit in EDITS.items():
            k, a, s = J.done(); g, z = cold_composite(k, a, s); rewrite(g, edit); r = z.read(a)
            self.assertNotEqual(r["status"], "COMPLETE_VERIFIED", name); self.assertTrue(any("reopen_snapshot" in x or "reopen_writer" in x for x in r["problems"]), (name, r["problems"]))
            self.assertIsNotNone(code(z.run), name); self.assertIsNotNone(code(z.seal), name); self.assertFalse(z.current_use()["eligible"], name)
    def test_5_the_changed_record_is_a_valid_hash_chain_link_so_only_the_semantic_check_refuses_it(self):
        from stage_a.candidate_s3a import sim_journal_verify as JV
        k, a, s = J.done(); g, z = cold_composite(k, a, s); rewrite(g, EDITS["query_asof_28_to_29"]); chain, problems = JV.verify(g.images()["core"], "rv")
        self.assertEqual(problems, [], "the forged record is a VALID link: the chain verification alone accepts it (the R100 gap)"); self.assertEqual(chain[-1][0], 33)
    def test_6_removal_control_without_the_semantic_check_the_rehashed_change_is_accepted_again(self):
        keep = K._reopen_semantics; K._reopen_semantics = lambda *a: []
        try: k, a, s = J.done(); g, z = cold_composite(k, a, s); rewrite(g, EDITS["query_asof_28_to_29"]); st = z.read(a)["status"]
        finally: K._reopen_semantics = keep
        self.assertEqual(st, "COMPLETE_VERIFIED", "this is the R100 defect: warm/cold/reseal accepted the changed record")
    def test_7_nothing_is_repaired_or_anchored_over_changed_evidence(self):
        k, a, s = J.done(); g, z = cold_composite(k, a, s); rewrite(g, EDITS["writer_other"]); before = copy.deepcopy(g.images()); ev = copy.deepcopy(k.evidence._d); code(z.run); code(z.seal)
        self.assertEqual(g.images(), before); self.assertEqual(k.evidence._d, ev)
if __name__ == "__main__": unittest.main()
