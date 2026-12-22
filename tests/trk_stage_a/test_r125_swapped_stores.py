"""R125 S1 (3) (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on ae8b4b5f: two solo V6 worlds that differ ONLY in `row_id` ('row-a' / 'row-b', via `MlFeed.new_connected(F.STEPS, config=...)`), recipient alone and with both hooks, same rid `SAME`, produced IDENTICAL exported ledgers, and swapping the two intact store files at one path (A store read against the B ledger, B against A) credited 3 each. Now the recipient's outcome binds the owning request digest (row id + ancestry), key and authority epoch, so the ledgers differ and each swapped cold replay is refused."""
import os, shutil, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_consumer_evidence as CE, sim_ml_feed as MF, sim_feed as F
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import legit
from .test_r123_consumer_value import attempt
from .test_r95_mlfeed import anc
VAL = 1106.0
def one(path, row, both):
    f = MF.MlFeed.new_connected(F.STEPS, config={"row_id": row}); CEV.WORLD[0] = f.w
    rec = CE.RecipientEvidence(path, "SAME", wires=CEV.WIRES); f.recipient = rec
    if both: f.w.recipient = rec
    rec.freeze("ml-a", "ML", ("H1_LAST",), "v1", "15m", "D1", legit(VAL, ("ML",)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w)); f.run(ancestry=anc())
    N, done = attempt(legit(VAL, ("ML",)), rec, "ML", "ml-a", ("H1_LAST",)); return N._counts("ml-a")["INDEPENDENTLY_VERIFIED"], N.export_bound()
class Swap(unittest.TestCase):
    def test_1_each_world_is_credited_alone_but_the_ledgers_differ_and_a_swapped_store_is_refused(self):
        for both in (False, True):
            d = tempfile.mkdtemp(); path = os.path.join(d, "same.db")
            na, ea = one(path, "row-a", both); shutil.copy(path, d + "/A.db"); os.remove(path); nb, eb = one(path, "row-b", both); shutil.copy(path, d + "/B.db")
            self.assertEqual((na, nb), (3, 3), both); self.assertNotEqual(ea, eb, "the exported ledgers bind the row")
            for store, ledger in (("B.db", ea), ("A.db", eb)):
                shutil.copy(d + "/" + store, path)
                with self.assertRaises(Refusal) as cm: CE.cold_replay(legit(VAL, ("ML",)), ledger, path, "SAME")
                self.assertIn("NOT_VERIFIED", cm.exception.code, (both, store))
            shutil.copy(d + "/A.db", path); self.assertEqual(CE.cold_replay(legit(VAL, ("ML",)), ea, path, "SAME")._counts("ml-a")["INDEPENDENTLY_VERIFIED"], 3, "the matching store replays")
if __name__ == "__main__": unittest.main()
