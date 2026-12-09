"""R57 step 2C (Manager disposition 22:09, #408): source-backed CANDIDATE review controls for the generation lifecycle (ML Core V1.16 generation manifest/ledger, NL-0165 and NL-0194), run through the normal candidate interfaces
(GenerationRegistry and its durable recovery). Tests of a source-backed requirement only: no new normative wording is adopted, no value is invented. NOT a gate clearance. Where the source supplies no byte composition
(manifest/component hash recomputation) nothing is simulated: hashes remain SUPPLIED labels and the test pins exactly that boundary."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.ml import generation_lifecycle as GL, durable_ml as DML
from .test_r29_generation_lifecycle import man, ev, reg, code
from .test_r56_durable_ml import MemL
from .test_r56_consumer_request import H

def durable(store): return DML.DurableGenerationRegistry(DML.EventLog(store, "ml/gen", H))
def recovered(store): return DML.DurableGenerationRegistry.recover(DML.EventLog(store, "ml/gen", H))

class RestartWithUncertifiedNewer(unittest.TestCase):          # NL-0165: "restart with only an uncertified newer generation present"
    def test_certified_older_keeps_serving_and_the_uncertified_newer_never_serves_after_cold_recovery(self):
        st = MemL(); g = durable(st)
        g.register_manifest(man("G1")); g.append_lifecycle("G1", "COMPLETE_CERTIFIED", 10, "ok", "A")
        g.register_manifest(man("G2"))                              # newer, registered but never certified: no ledger entry at all
        g.register_manifest(man("G3")); g.append_lifecycle("G3", "CANDIDATE", 12, "cand", "A")      # newer, explicitly CANDIDATE
        want = g.ledger(); r = recovered(st)
        self.assertEqual((r.eligible("G1"), r.eligible("G2"), r.eligible("G3")), (True, False, False))
        self.assertIsNotNone(r.snapshot("q1", ev(), "G1", 30))
        for m in ("G2", "G3"): self.assertEqual(code(r.snapshot, "q-" + m, ev(), m, 30), "ML_GENERATION_NOT_SERVING_ELIGIBLE", m)
        self.assertEqual(r.ledger(), want)                          # recovery reproduced the same append-only ledger (the original instance is now correctly STALE: the recovered one advanced the log)
    def test_only_uncertified_generations_present_nothing_serves_and_reconstruction_is_not_a_fallback(self):
        st = MemL(); g = durable(st); g.register_manifest(man("G2")); g.register_manifest(man("G3")); g.append_lifecycle("G3", "CANDIDATE", 12, "cand", "A")
        r = recovered(st)
        for m in ("G2", "G3"): self.assertEqual(code(r.snapshot, "q-" + m, ev(), m, 30), "ML_GENERATION_NOT_SERVING_ELIGIBLE", m)
        out = r.reconstruct_for_event(ev(), "PASS", "PASS")         # both source gates PASS, yet no eligible generation exists: MISSED, never a current/latest fallback
        self.assertEqual((out.outcome, out.manifest_id), (GL.MISSED, None))

class ManifestIdentityIsImmutable(unittest.TestCase):          # NL-0165: "registry-pointer/version mismatch", "corrupted component hash" (hashes are SUPPLIED labels: identity change is what can be observed)
    def test_same_manifest_id_with_a_changed_hash_or_changed_component_is_refused_and_the_original_still_serves(self):
        r = reg("G1"); m = man("G1"); e0 = r.epoch
        changed_hash = dataclasses.replace(m, manifest_hash="mh-OTHER")
        changed_comp = dataclasses.replace(m, components=tuple((n, h + "x") if n == "calibrator" else (n, h) for n, h in m.components))
        changed_gen = dataclasses.replace(m, generation_id="gen-OTHER")
        for bad in (changed_hash, changed_comp, changed_gen): self.assertEqual(code(r.register_manifest, bad), "ML_MANIFEST_IMMUTABLE")
        self.assertEqual((r.manifest_of("G1"), r.epoch), (m, e0)); self.assertTrue(r.eligible("G1"))
        s = r.snapshot("q1", ev(), "G1", 30); self.assertEqual((s.manifest_hash, s.calibration_id), (m.manifest_hash, dict(m.components)["calibrator"]))
    def test_byte_identical_reregistration_is_idempotent_and_the_manifest_is_a_frozen_object(self):
        r = reg("G1"); r.register_manifest(man("G1")); self.assertEqual(r.epoch, 1)
        with self.assertRaises(dataclasses.FrozenInstanceError): r.manifest_of("G1").manifest_hash = "x"

class LedgerIsAppendOnlyAndHashBound(unittest.TestCase):       # NL-0194: append-only, bound to MANIFEST_ID / MANIFEST_HASH, transition timestamp, reason, authority, monotonic epoch
    def test_entries_bind_the_registered_manifest_hash_and_carry_ts_reason_authority_and_a_strictly_increasing_epoch(self):
        r = reg("G1", "G2"); r.append_lifecycle("G2", "SUPERSEDED", 20, "newer", "AUTH-2"); r.append_lifecycle("G1", "REVOKED", 21, "bad", "AUTH-3")
        L = r.ledger(); self.assertEqual([e.epoch for e in L], list(range(1, len(L) + 1)))
        for e in L: self.assertEqual(e.manifest_hash, r.manifest_of(e.manifest_id).manifest_hash); self.assertTrue(e.reason and e.authority and type(e.ts) is int)
        self.assertEqual((L[-1].state, L[-1].reason, L[-1].authority, L[-1].ts), ("REVOKED", "bad", "AUTH-3", 21))
    def test_there_is_no_rewrite_or_delete_surface_and_a_returned_view_cannot_alter_the_ledger(self):
        r = reg("G1"); L = r.ledger()
        self.assertIsInstance(L, tuple)
        with self.assertRaises(dataclasses.FrozenInstanceError): L[0].state = "REVOKED"
        with self.assertRaises(TypeError): L[0] = None
        self.assertEqual(r.ledger(), L); self.assertTrue(r.eligible("G1"))
        self.assertFalse([n for n in dir(r) if n.lstrip("_").startswith(("delete", "remove", "rewrite", "update", "replace", "pop", "truncate"))])
    def test_refused_appends_leave_the_ledger_and_epoch_unchanged(self):
        r = reg("G1", "G2"); before = (r.ledger(), r.epoch)
        for args, c in ((("NOPE", "REVOKED", 50, "x", "A"), "ML_LIFECYCLE_FOR_UNREGISTERED_MANIFEST"), (("G1", "BOGUS", 50, "x", "A"), "ML_LIFECYCLE_ENTRY_MALFORMED"),
                        (("G1", "REVOKED", True, "x", "A"), "ML_LIFECYCLE_ENTRY_MALFORMED"), (("G1", "REVOKED", 5, "x", "A"), "ML_LIFECYCLE_TS_REGRESSED")):
            self.assertEqual(code(r.append_lifecycle, *args), c, args)
        self.assertEqual((r.ledger(), r.epoch), before)
    def test_a_revoked_generation_is_not_restored_by_a_later_certified_entry(self):
        r = reg("G1"); r.append_lifecycle("G1", "REVOKED", 30, "bad", "A"); e = r.epoch
        self.assertEqual(code(r.append_lifecycle, "G1", "COMPLETE_CERTIFIED", 31, "again", "A"), "ML_LIFECYCLE_RESTORATION_HELD"); self.assertEqual(r.epoch, e); self.assertFalse(r.eligible("G1"))
    def test_durable_replay_reproduces_the_same_ledger_and_a_missing_middle_event_refuses_the_whole_recovery(self):
        st = MemL(); g = durable(st); g.register_manifest(man("G1")); g.append_lifecycle("G1", "COMPLETE_CERTIFIED", 10, "ok", "A"); g.append_lifecycle("G1", "SUPERSEDED", 20, "n", "A")
        self.assertEqual(recovered(st).ledger(), g.ledger())
        keys = sorted(k for k in st.d if k.startswith("ml/gen")); self.assertGreaterEqual(len(keys), 3)
        del st.d[keys[len(keys) // 2]]                               # delete an event from the middle of the durable log
        with self.assertRaises(Refusal): recovered(st)

if __name__ == "__main__": unittest.main()
