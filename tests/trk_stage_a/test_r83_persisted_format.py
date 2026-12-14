"""R83 item 7: malformed PERSISTED data is a scoped IntegrityFailure with the cause kept (no broad catches), the live maps and holds are retained on a failed recovery, valid/interrupted-binding recovery is unchanged. Exercised on the ten real outcome records of the R82 world plus synthesized done/admbasis records, and the Core journal's record fields (string/null/bool epoch)."""
import copy, json
from stage_a.errors import IntegrityFailure
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.core.tracker_core import TrackerCore
from stage_a.gateway import durable_final_store as D
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from . import r81_world as W, test_r82_full_reopen as F

def store(d): s = InMemoryObjectStore(); s._d = copy.deepcopy(d); return s
def flip(i, k): d, e = i[k]; i[k] = (d[:-2] + (b"zz" if d[-2:] != b"zz" else b"yy"), e)

class Format(F.Full):
    def img(self):
        w = self.build(); return w, copy.deepcopy(self.img_out[1])
    def test_1_every_outcome_record_with_corrupted_bytes_is_a_typed_integrity_failure_and_the_live_maps_are_retained(self):
        w, img = self.img(); keys = sorted(img); self.assertEqual(len(keys), 10); kinds = set()
        for k in keys:
            kinds.add(k.split("final-resolution/")[1].split("/")[0]); bad = copy.deepcopy(img); flip(bad, k)
            fs = D.DurableFinalResolutionStore(store(bad))
            with self.assertRaises(IntegrityFailure, msg=k) as r: fs.recover()
            self.assertIsNotNone(r.exception.__cause__, k); self.assertEqual(len(fs._by_identity), 0)                          # nothing partially activated
        self.assertTrue({"id", "pin", "adm", "req", "unk"} <= kinds, kinds)
        good = D.DurableFinalResolutionStore(store(img)); self.assertEqual(good.recover(), 2)                                   # positive control: the unmodified image recovers both decisions
    def test_2_retained_maps_and_holds_survive_a_failed_recovery_and_a_repaired_image_recovers(self):
        w, img = self.img(); live = D.DurableFinalResolutionStore(store(img)); self.assertEqual(live.recover(), 2); before = (dict(live._by_identity), dict(live._req_ids))
        bad = copy.deepcopy(img); flip(bad, sorted(k for k in bad if "/adm/" in k)[0]); live._o = store(bad)
        with self.assertRaises(IntegrityFailure): live.recover()
        self.assertEqual((dict(live._by_identity), dict(live._req_ids)), before)                                               # TRANSACTIONAL: the failed recovery changed nothing
        live._o = store(img); self.assertEqual(live.recover(), 2)                                                              # repaired/restored image recovers again
    def test_3_done_and_admbasis_records_are_validated_too_and_shapes_with_wrong_types_are_refused(self):
        w, img = self.img()
        fs0 = D.DurableFinalResolutionStore(store(img)); fs0.recover(); ids = list(fs0._by_identity); enc = D.encode
        for kind, key, body in (("done", D._done_key(ids[0], "a1"), {"identity": enc(ids[0]), "attempt_id": "a1", "reading": 5}), ("admbasis", D._bas_key(ids[0]), {"identity": enc(ids[0]), "basis": [1, 2]})):
            ok = copy.deepcopy(img); ok[key] = (D._dump(body), "e")
            bad = copy.deepcopy(img); bad[key] = (D._dump(body)[:-2] + b"zz", "e")
            fs = D.DurableFinalResolutionStore(store(bad))
            with self.assertRaises(IntegrityFailure, msg=kind): fs.recover()
            for wrong in ({"identity": enc(ids[0]), "attempt_id": 7, "reading": 5}, {"identity": enc(ids[0]), "attempt_id": "a1", "reading": True}, {"identity": enc(ids[0])}, [1]):
                b2 = copy.deepcopy(img); b2[key] = (D._dump(wrong), "e")
                with self.assertRaises(IntegrityFailure, msg=(kind, wrong)): D.DurableFinalResolutionStore(store(b2)).recover()
    def test_4_core_journal_record_fields_with_string_null_or_bool_epoch_are_typed_integrity_failures(self):
        w = self.build(); ns = w.c._j._ns; ck = sorted(k for k in self.img_out[2] if "/journal/%s/" % ns in k)[-1]
        for bad_epoch in ('"1"', "null", "true", "[1]"):
            img = copy.deepcopy(self.img_out[2]); d, e = img[ck]; doc = json.loads(d.decode("ascii")); txt = d.decode("ascii").replace('"epoch":%d' % doc["epoch"], '"epoch":%s' % bad_epoch)
            self.assertNotEqual(txt, d.decode("ascii")); img[ck] = (txt.encode("ascii"), e)
            j = ObjectStoreJournal(SimulationStore(store(img)), ns, "reopen")
            with self.assertRaises(IntegrityFailure, msg=bad_epoch) as r: TrackerCore(j, simulation=True, timeframes=W.REG()).observations_for("XAUUSD")
            self.assertIsNotNone(r.exception.__cause__)
        good = ObjectStoreJournal(SimulationStore(store(self.img_out[2])), ns, "reopen"); self.assertTrue(TrackerCore(good, simulation=True, timeframes=W.REG()).observations_for("XAUUSD"))     # positive control

for _n in [n for n in dir(F.Full) if n.startswith("test_") and n not in dir(Format) or n in ("test_1_one_row_three_routes_on_the_original_world_with_exact_outcome_identities_and_ancestry", "test_2_full_reopen_from_copied_stores_saved_decisions_replay_identically_and_new_decisions_are_the_same_row_but_new_identities", "test_3_cuts_at_commits_rows_published_and_outcomes_each_reopen_to_exactly_what_was_committed", "test_4_missing_and_corrupt_headers_and_bodies_are_detected_or_reported_exactly_and_an_old_prefix_needs_an_independent_witness")]: setattr(Format, _n, None)
