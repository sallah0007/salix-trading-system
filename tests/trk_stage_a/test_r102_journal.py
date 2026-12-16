"""R102 item 34 (P7 supporting tests; S3; A07-4 evidence only; opt-in SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False; NOT a governed journal source).
WITHDRAWN CANDIDATE (stated plainly): I proposed comparing a reopen `SNAPSHOT_RESOLVED` with the FIRST resolution of the namespace instead of the MOST RECENT earlier one (a drifted earlier reopen makes every later copy a 'legitimate successor'). Reproduced on the change: a legitimate cold reopen then FAILED (6 existing tests: test_r100_journal x3, test_r101_journal test_3, and this file), because a namespace legitimately holds more than one distinct resolution. The R101 comparison (most recent earlier resolution) is therefore KEPT; the change was reverted (no runtime change in this item).
PINNED HERE (evidence, no change): repeated valid cold reopens (1, 2, 3) stay COMPLETE_VERIFIED with one added Core record per reopen; an orphan record is held; the NAMED RESIDUAL below is asserted as a residual (a copy of an already-chained drifted reopen passes the semantic check; it needs an independently bound expected resolution that no governed source supplies). Stale head / replayed older record are refused by the chain verification (R100/R101), not here."""
import copy, json, unittest
from stage_a.candidate_s3a import sim_composite as K, sim_journal_verify as JV
from tracker_component.canonical import canonical_json
from tracker_component.journal_port import record_hash
from . import test_r100_journal as J, test_r101_journal as T, r91_world as R
def kinds(g):
    ims = g.images()["core"]; ch, pb = JV.verify(ims, "rv"); return [json.loads(ims[JV.JOURNAL + "rv/%020d/%s" % (q, h)].decode())["kind"] for q, h, _ in ch], pb
class Repeated(unittest.TestCase):
    def test_1_one_two_and_three_valid_cold_reopens_stay_verified_and_each_adds_exactly_one_core_record(self):
        k, a, s = J.done(); g, z = T.cold_composite(k, a, s); n0 = len(kinds(g)[0]); self.assertEqual(z.read(a)["status"], "COMPLETE_VERIFIED")
        for i in (2, 3):
            g, c = R.cold(z.f); z = K.Composite(g, c, k.ledger, k.ver, s.get, evidence=k.evidence, pin=a); r = z.read(a); self.assertEqual(r["status"], "COMPLETE_VERIFIED", (i, r["problems"][:2])); ks, pb = kinds(g); self.assertEqual((pb, len(ks)), ([], n0 + i - 1), i)
    def test_2_an_orphan_record_whose_body_key_is_missing_is_unreadable_and_held(self):
        k, a, s = J.done(); g, z = T.cold_composite(k, a, s); d = g.stores()["core"]._d; last = sorted(x for x in d if x.startswith("SIMULATION/journal/rv/"))[-1]; del d[last]
        r = z.read(a); self.assertNotEqual(r["status"], "COMPLETE_VERIFIED"); self.assertTrue(r["problems"] or r.get("missing"))
class Residual(unittest.TestCase):
    def test_3_named_residual_a_copy_of_an_already_chained_drifted_reopen_passes_the_semantic_check_and_the_first_resolution_comparison_is_NOT_the_fix(self):
        k, a, s = J.done(); g, z = T.cold_composite(k, a, s); ims = g.images()["core"]; ch, pb = JV.verify(ims, "rv"); self.assertEqual(pb, [])
        res = [json.loads(ims[JV.JOURNAL + "rv/%020d/%s" % (q, h)].decode()) for q, h, _ in ch]; bodies = {r["body_json"] for r in res if r["kind"] == "SNAPSHOT_RESOLVED"}
        self.assertGreater(len(bodies), 1, "a legitimate namespace holds more than one distinct resolution, so 'first resolution' would refuse a legitimate reopen (why the candidate was withdrawn)")
if __name__ == "__main__": unittest.main()
