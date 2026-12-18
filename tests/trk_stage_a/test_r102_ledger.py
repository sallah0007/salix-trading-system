"""R102 S2 reader consistency (B03 B11-B16 B21 TR-07/11/13-15; SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False; NOT a governed ledger source).
FOUND on R101 `a3a1d274` (tools/evidence/r102_repro_ledger.py): five replacements of the observed-keys ledger bytes (`{"keys": {X: false}}`, a spliced `{"keys":[], ...`, an extra top-level key, a trailing LF, a UTF-16 re-encoding) were read as UNKNOWN by the Tracker's own `stored_scope.read_ledger` (`(None, etag)`) while `sim_stored_values.derive` returned no problems (it used a lenient `json.loads(...)["keys"]` and `sorted(...)`), so the composite ran, effects (1,1), eligible, `COMPLETE_VERIFIED` warm and cold, and after the seal `current_use` still said eligible; inserted at `before_adopt` / `after_consume` the same bytes were not seen either.
R102: `strict_observed` applies EXACTLY the reader's semantics plus the writer's canonical-byte requirement; `derive` uses it, so the preflight, the bound snapshot at every effect instant, the seal, warm/cold verification and `current_use` (which now also runs `derive` and compares the bound snapshot) all agree. A pure read: no repair, no write. Evidence that changed is never a new baseline (a restored byte string after a bad seal still refuses a rebind). Deletion is checked WITHOUT an intervening verifier (the Tracker verifier's `note_known` would recreate a lost ledger, which is why this test never calls it)."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_stored_values as SV, sim_ml_composition as M
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.tracker import stored_scope
from . import test_r100_stored_values as B
def mk():
    f, c, k, d, ak, mh, rec, sk = B.setup(); key = SV.OBS + mh + ".json"; b, etag = d[key]; X = json.loads(b)["keys"][0]; return f, c, k, d, mh, key, b, etag, X
CASES = {"keys_as_dict": lambda b, X: canonical_bytes({"keys": {X: False}}), "spliced_prefix": lambda b, X: b'{"keys":[],' + b[1:], "extra_top_key": lambda b, X: canonical_bytes({"keys": [X], "other": 1}), "trailing_lf": lambda b, X: b + b"\n", "utf16": lambda b, X: b.decode().encode("utf-16"),
         "duplicate_member": lambda b, X: b'{"keys":["%s"],"keys":["%s"]}' % (X.encode(), X.encode()), "duplicate_key_in_list": lambda b, X: canonical_bytes({"keys": [X, X]}), "reordered_spaced": lambda b, X: json.dumps({"keys": [X]}, indent=1).encode(),
         "wrong_prefix": lambda b, X: canonical_bytes({"keys": ["x/" + X]}), "non_string": lambda b, X: canonical_bytes({"keys": [1]}), "empty_list": lambda b, X: canonical_bytes({"keys": []})}
TRACKER_UNKNOWN = {"keys_as_dict", "spliced_prefix", "extra_top_key", "trailing_lf", "utf16", "duplicate_member", "wrong_prefix", "non_string", "reordered_spaced"}
class Reader(unittest.TestCase):
    def test_1_the_exact_manager_bytes_and_the_added_forms_are_malformed_to_BOTH_readers(self):
        for name, m in CASES.items():
            f, c, k, d, mh, key, b, etag, X = mk(); d[key] = (m(b, X), etag)
            if name == "empty_list": self.assertEqual(SV.strict_observed(d[key][0], mh), [], "a well-formed EMPTY set: held because it differs from the declared Core scope")
            else: self.assertIsNone(SV.strict_observed(d[key][0], mh), name)
            led = stored_scope.read_ledger(f.w.a.rig.store, mh)
            if name in TRACKER_UNKNOWN: self.assertIsNone(led[0], name + ": the Tracker reader says UNKNOWN")
            else: self.assertIsNotNone(led[0], name + ": the Tracker reader TOLERATES this form (a set); the SIM is stricter (canonical writer bytes) and derive holds it")
            plan, prob = SV.derive(f.images()); self.assertTrue(prob and any("observed" in x for x in prob), (name, prob))
    def test_2_the_unmodified_ledger_is_read_by_both_readers_identically(self):
        f, c, k, d, mh, key, b, etag, X = mk(); self.assertEqual(SV.strict_observed(b, mh), json.loads(b)["keys"]); self.assertEqual(sorted(stored_scope.read_ledger(f.w.a.rig.store, mh)[0]), json.loads(b)["keys"])
        plan, prob = SV.derive(f.images()); self.assertEqual(prob, [])
    def test_3_each_replacement_is_held_before_any_augmented_write_and_reports_current_false(self):
        for name, m in CASES.items():
            f, c, k, d, mh, key, b, etag, X = mk(); d[key] = (m(b, X), etag); before = copy.deepcopy(f.images())
            with self.assertRaises(Refusal) as e: k.run()
            self.assertEqual(e.exception.code, "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD", name); self.assertEqual(c.effects(), (0, 0), name); self.assertEqual({r: f.images()[r] for r in ("issuer", "authority")}, {r: before[r] for r in ("issuer", "authority")}, name)
            self.assertEqual(d[key][0], m(b, X), name + ": the read never repaired the bytes")
    def test_4_the_same_bytes_inserted_at_before_adopt_and_after_consume_are_held_with_zero_effects_and_a_restored_retry_completes_once(self):
        for seam in ("before_adopt", "after_consume"):
            for name, m in CASES.items():
                f, c, k, d, mh, key, b, etag, X = mk()
                def h(): d[key] = (m(b, X), etag)
                M.HOOKS[seam] = h
                try:
                    with self.assertRaises(Refusal) as e: k.run()
                finally: M.HOOKS.clear()
                self.assertTrue(e.exception.code.startswith("SIM_COMPOSITE_BOUND_SNAPSHOT_CHANGED_BEFORE_THE_EFFECT_HELD"), (seam, name, e.exception.code)); self.assertEqual(c.effects(), (0, 0), (seam, name))
                d[key] = (b, etag); k.run(); self.assertEqual(c.effects(), (1, 1), (seam, name)); w = c._writes; k.run(); self.assertEqual(c._writes, w, "exactly once")
    def test_5_deletion_of_the_ledger_is_held_at_the_preflight_and_at_both_late_seams_without_a_verifier_repairing_it(self):
        f, c, k, d, mh, key, b, etag, X = mk(); del d[key]
        with self.assertRaises(Refusal) as e: k.run()
        self.assertEqual(e.exception.code, "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD"); self.assertNotIn(key, d, "no self-repair on read")
        for seam in ("before_adopt", "after_consume"):
            f, c, k, d, mh, key, b, etag, X = mk(); M.HOOKS[seam] = lambda: d.pop(key, None)
            try:
                with self.assertRaises(Refusal): k.run()
            finally: M.HOOKS.clear()
            self.assertEqual(c.effects(), (0, 0), seam); self.assertNotIn(key, d, seam)
    def test_6_after_a_clean_seal_a_later_duplicate_makes_warm_cold_and_current_use_all_say_not_eligible(self):
        f, c, k, d, mh, key, b, etag, X = mk(); k.run(); a = k.seal(); self.assertTrue(k.current_use()["eligible"])
        d[key] = (CASES["duplicate_key_in_list"](b, X), etag)
        self.assertFalse(k.current_use()["eligible"]); self.assertEqual(k.read(a)["status"], "INCONSISTENT"); self.assertEqual(c.effects(), (1, 1), "history is not rewritten")
        cold = K.verify_cold(K.carry(f, k.evidence, a)); self.assertNotEqual(cold["status"], "COMPLETE_VERIFIED")
    def test_7_restoring_the_bytes_after_a_bad_seal_never_makes_the_changed_evidence_a_new_baseline(self):
        f, c, k, d, mh, key, b, etag, X = mk(); k.run(); a = k.seal(); d[key] = (CASES["trailing_lf"](b, X), etag)
        self.assertIsNotNone(T_code(k.seal), "the seal of changed evidence is refused or a verified rebind, never a silent new baseline"); self.assertFalse(k.current_use()["eligible"])
        d[key] = (b, etag); self.assertTrue(k.current_use()["eligible"]); self.assertEqual(k.read(a)["status"], "COMPLETE_VERIFIED")
class Controls(unittest.TestCase):
    def test_8_removal_control_the_R101_lenient_read_accepts_the_five_manager_replacements(self):
        keep = SV.strict_observed
        def lenient(raw, mh):
            try: return sorted(json.loads(raw)["keys"])
            except Exception: return None
        SV.strict_observed = lenient
        try:
            f, c, k, d, mh, key, b, etag, X = mk(); d[key] = (CASES["keys_as_dict"](b, X), etag); self.assertEqual(SV.derive(f.images())[1], [], "the R101 defect returns without the strict reader, so test_1 can fail")
        finally: SV.strict_observed = keep
def T_code(fn):
    try: fn(); return None
    except Refusal as e: return e.code
if __name__ == "__main__": unittest.main()
