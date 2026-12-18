"""R87 item 9 (SIM; CODER_AUTHORED_EXECUTION): the hash-linked ACCEPTED journal chain is validated on initial capture, growth and open.  R86 baseline (reproduced first): after append v=2 a same-record edit of body_json to the string encoding of v=9 was REAL read_from -> INTEGRITY_FAILURE yet `capture` accepted the growth and `open_replay` with a newly supplied witness hash said REPLAY_VERIFIED_ORIGINAL; and a lost-ack orphan at seq 2 followed by a new writer's seq 2 made a VALID chain (1,3) refuse at capture ('missing or forked')."""
import json, unittest
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.candidate_s3a import sim_restore as R, sim_open as O
from stage_a.errors import IntegrityFailure

NS = "N"
def world():
    raw = InMemoryObjectStore(); J = ObjectStoreJournal(SimulationStore(raw), "ns", "w1"); J.acquire_epoch(); return raw, J
def rd(raw): return lambda: {k: v[0] for k, v in raw._d.items()}
def snap(raw): return dict(rd(raw)())
def cap(raw, wid="w", prior=None, pb=None): return R.capture({"j": rd(raw)}, witness_id=wid, namespace=NS, prior=prior, prior_bytes=None if pb is None else {"j": pb})
def refused(tc, code, fn):
    with tc.assertRaises(Exception) as c: fn()
    tc.assertEqual(getattr(c.exception, "code", None), code, c.exception)
def rec_key(raw, seq): return [k for k in raw._d if "/%020d/" % seq in k][0]
def rewrite(raw, key, fn):
    d = json.loads(raw._d[key][0]); fn(d); raw._d[key] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(), raw._d[key][1])
def open_image(images, w): return O.open_replay({"j": images}, w, trusted_hash=w.witness_hash, latest_hash=w.witness_hash, expect_namespace=NS, compose=lambda s: s, readers_of=lambda x: {"j": (lambda: dict(images))}, expected_roles=("j",))
def forged_witness(images, prior=None):
    """a witness minted OUTSIDE capture (a supplied, self-authenticating hash over a bad image): the opener must not accept it"""
    st = (("j", tuple(sorted((k, R._h(v)) for k, v in images.items()))),)
    return R.SimWitness("forged", NS, (), 1, "", st, (), ())

class Chain(unittest.TestCase):
    def test_1_corrupt_growth_is_refused_at_capture_and_the_real_reader_agrees(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); w0 = cap(raw); pb = snap(raw); J.append(J.head(), "X", {"v": 2})
        rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("body_json", json.dumps({"v": 9}, separators=(",", ":"))))
        with self.assertRaises(IntegrityFailure): J.read_from(1)
        refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: cap(raw, "w1", w0, pb))
    def test_2_open_with_a_newly_supplied_witness_over_a_corrupt_chain_is_refused(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); J.append(J.head(), "X", {"v": 2})
        good = snap(raw); self.assertEqual(open_image(good, forged_witness(good)).mode, R.REPLAY)             # control: the same forged-witness route opens a VALID chain, so the refusal below is the chain check
        rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("body_json", json.dumps({"v": 9}, separators=(",", ":")))); bad = snap(raw)
        refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: open_image(bad, forged_witness(bad)))
    def test_3_initial_capture_of_a_corrupt_chain_is_refused(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); rewrite(raw, rec_key(raw, 1), lambda d: d.__setitem__("kind", "Y"))
        refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: cap(raw))
    def test_4_same_length_edits_are_caught_in_record_head_epoch_and_prev(self):
        for label, edit in (("body", lambda raw: rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("body_json", d["body_json"].replace("2", "3")))),
                            ("kind", lambda raw: rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("kind", "Z"))),
                            ("prev", lambda raw: rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("prev_hash", "0" * 64))),
                            ("epoch", lambda raw: rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("epoch", 99))),
                            ("writer-type", lambda raw: rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("writer", 5))),
                            ("extra field", lambda raw: rewrite(raw, rec_key(raw, 2), lambda d: d.__setitem__("note", "x")))):
            raw, J = world(); J.append(J.head(), "X", {"v": 1}); w0 = cap(raw); pb = snap(raw); J.append(J.head(), "X", {"v": 2}); edit(raw)
            refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: cap(raw, "w1", w0, pb))
    def test_5_head_hash_edit_of_the_same_length_is_caught(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); hk = [k for k in raw._d if "/head/" in k][0]
        d = json.loads(raw._d[hk][0]); d["hash"] = ("1" if d["hash"][0] != "1" else "2") + d["hash"][1:]; raw._d[hk] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(), 1)
        refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: cap(raw))
    def test_6_forged_self_consistent_chain_does_not_contain_the_prior_trusted_head(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); w0 = cap(raw); pb = snap(raw)
        raw2, J2 = world(); J2.append(J2.head(), "X", {"v": 100}); J2.append(J2.head(), "X", {"v": 2})                     # another, internally VALID history of the same namespace
        refused(self, "CAND_RESTORE_CONTINUITY_BROKEN_HELD", lambda: cap(raw2, "w1", w0, pb))
    def test_7_rollback_and_crossed_stores_are_refused(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); J.append(J.head(), "X", {"v": 2}); w0 = cap(raw); pb = snap(raw)
        old = {k: v for k, v in pb.items() if "/00000000000000000002/" not in k}; hk = [k for k in old if "/head/" in k][0]
        old[hk] = [v[0] for k, v in raw._d.items() if k == hk][0]
        refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: R.capture({"j": lambda: old}, witness_id="x", namespace=NS))     # head names a record the image does not hold
        recs = {k: v for k, v in pb.items() if "/head/" not in k}; heads = {k: v for k, v in pb.items() if "/head/" in k}
        refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: R.capture({"heads": lambda: heads, "recs": lambda: recs}, witness_id="x", namespace=NS))      # records in ANOTHER store are not reachable from this head
    def test_8_unreachable_orphan_is_evidence_not_corruption_and_is_never_deleted(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); w0 = cap(raw); pb = snap(raw)
        raw.lose_ack_on_next_write = True
        with self.assertRaises(Exception): J.append(J.head(), "X", {"v": 2})
        J2 = ObjectStoreJournal(SimulationStore(raw), "ns", "w2"); J2.acquire_epoch(); J2.append(J2.head(), "X", {"v": 3})
        self.assertEqual([json.loads(r.body_json)["v"] for r in J2.read_from(1)], [1, 3])
        w1 = cap(raw, "w1", w0, pb); img = snap(raw); hk = [k for k in img if "/head/" in k][0]
        why, chain, orphans = R.chain_walk(img, hk); self.assertIsNone(why); self.assertEqual(sorted(chain), [1, 2]); self.assertEqual(len(orphans), 1); self.assertIn("/%020d/" % 2, orphans[0])
        self.assertEqual(open_image(img, w1).mode, R.REPLAY)
        gone = {k: v for k, v in img.items() if k != orphans[0]}
        refused(self, "CAND_RESTORE_CONTINUITY_BROKEN_HELD", lambda: R.capture({"j": lambda: gone}, witness_id="w2", namespace=NS, prior=w1, prior_bytes={"j": img}))     # deleting the orphan is a vanished record
        retry_raw, RJ = world(); RJ.append(RJ.head(), "X", {"v": 1}); wr0 = cap(retry_raw); pr = snap(retry_raw)
        retry_raw.lose_ack_on_next_write = True
        with self.assertRaises(Exception): RJ.append(RJ.head(), "X", {"v": 2})
        RJ.append(RJ.head(), "X", {"v": 2}); cap(retry_raw, "r1", wr0, pr)                                                   # the exact retry passes
    def test_9_a_reachable_record_is_never_reported_as_an_orphan(self):
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); J.append(J.head(), "X", {"v": 2}); img = snap(raw); hk = [k for k in img if "/head/" in k][0]
        why, chain, orphans = R.chain_walk(img, hk); self.assertEqual((why, sorted(chain), orphans), (None, [1, 2], []))
    def test_10_a_recomputed_hash_over_a_non_canonical_body_is_still_refused(self):
        from tracker_component.journal_port import record_hash
        raw, J = world(); J.append(J.head(), "X", {"v": 1}); k = rec_key(raw, 1); hk = [x for x in raw._d if "/head/" in x][0]
        d = json.loads(raw._d[k][0]); d["body_json"] = '{"v": 1}'; d["record_hash"] = record_hash(1, d["prev_hash"], d["kind"], d["body_json"])      # self-consistent hash, NOT the canonical encoding
        h = json.loads(raw._d[hk][0]); h["hash"] = d["record_hash"]; nk = k.rsplit("/", 1)[0] + "/" + d["record_hash"]
        del raw._d[k]; raw._d[nk] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(), 1); raw._d[hk] = (json.dumps(h, sort_keys=True, separators=(",", ":")).encode(), 1)
        refused(self, "CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", lambda: cap(raw))

if __name__ == "__main__": unittest.main()
