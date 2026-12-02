"""R56 Root261 E01-H1 (isolated non-authoritative SQLite read-model PROTOTYPE only; no live Gateway outcome, no deployed Postgres, no sidecar wiring or qualification): `ReadModel.rebuild` recorded a separately read LATER journal head with rows replayed from an earlier read, so metadata could claim a basis newer than its rows and `status()` compared only the metadata. The recorded basis is now the replayed chain's own last record (covering genesis); if the journal advanced during the rebuild the attempt is refused STALE_READ_MODEL and publishes no fresh metadata. Distinct from StatusProjection's owning source guard."""
import unittest
from stage_a.errors import Refusal
from stage_a.storage.postgres_read_model import ReadModel
from stage_a.coordination import transition_record as T
from .test_foundations import mk, NS, accepted_body, pub_body

def advancing(j, extra):
    """The journal's own read_from, followed by ONE ordinary append (ordinary advancement between the replay read and the head read)."""
    real = j.read_from; st = {"done": False}
    def rf(seq):
        recs = real(seq)
        if not st["done"] and extra: st["done"] = True; extra()
        return recs
    j.read_from = rf
    return lambda: setattr(j, "read_from", real)

class Basis(unittest.TestCase):
    def test_same_basis_positive_records_the_replayed_chain_and_status_reads(self):
        s, j = mk(); a = j.append(j.head(), T.CANONICAL_ACCEPTED, accepted_body()); rm = ReadModel(); rm.rebuild(NS, j)
        self.assertEqual(rm._c.execute("SELECT seq,hash FROM meta").fetchone(), (a.seq, a.record_hash)); self.assertEqual(rm.status(NS, "1", j), "CANONICAL_ACCEPTED")
    def test_empty_journal_basis_is_genesis(self):
        s, j = mk(); rm = ReadModel(); rm.rebuild(NS, j); self.assertEqual(rm._c.execute("SELECT seq FROM meta").fetchone(), (0,)); self.assertIsNone(rm.status(NS, "1", j))
    def test_ordinary_advancement_during_rebuild_is_refused_stale_publishes_nothing_and_same_world_rebuild_restores(self):
        s, j = mk(); a = j.append(j.head(), T.CANONICAL_ACCEPTED, accepted_body()); rm = ReadModel()
        undo = advancing(j, lambda: j.append(j.head(), T.PUBLISHABLE, pub_body((1, a.record_hash))))
        with self.assertRaises(Refusal) as e: rm.rebuild(NS, j)
        undo(); self.assertEqual(e.exception.code, "STALE_READ_MODEL")
        self.assertEqual(rm._c.execute("SELECT count(*) FROM meta").fetchone(), (0,)); self.assertEqual(rm._c.execute("SELECT count(*) FROM status").fetchone(), (0,))      # no fresh metadata, no rows
        with self.assertRaises(Refusal) as e2: rm.status(NS, "1", j)
        self.assertEqual(e2.exception.code, "STALE_READ_MODEL")
        rm.rebuild(NS, j); rm.verify_against(NS, j); self.assertEqual(rm.status(NS, "1", j), "PUBLISHABLE")                                                             # same-world restoration
    def test_a_previously_coherent_model_is_left_untouched_by_a_refused_rebuild(self):
        s, j = mk(); a = j.append(j.head(), T.CANONICAL_ACCEPTED, accepted_body()); rm = ReadModel(); rm.rebuild(NS, j); before = rm._c.execute("SELECT seq,hash FROM meta").fetchone()
        j.append(j.head(), T.PUBLISHABLE, pub_body((1, a.record_hash)))
        undo = advancing(j, lambda: j.append(j.head(), T.CANONICAL_ACCEPTED, accepted_body("2", "w" * 64)))
        with self.assertRaises(Refusal): rm.rebuild(NS, j)
        undo(); self.assertEqual(rm._c.execute("SELECT seq,hash FROM meta").fetchone(), before)
        with self.assertRaises(Refusal): rm.status(NS, "1", j)                                                                                                        # still stale against the real head
if __name__ == "__main__": unittest.main()
