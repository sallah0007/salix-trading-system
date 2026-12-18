"""R112 (Trading Bot 74 / R111 gap: edited export verifier=None replayed as USED; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the bound export carries ONE seal over package, values, log AND verifier id; a substitute verifier that accepts a known-bad probe is held. LIMIT (OPEN): the verifier's IDENTITY still needs an independent authority record; the code fingerprint ignores closure values."""
import copy, unittest
from .test_r110_ledger_schedule import full, pk, D
from stage_a.errors import Refusal
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
P = "SIM_NATIVE_"
class Seal(unittest.TestCase):
    def test_1_an_edited_export_with_the_verifier_removed_is_held_not_used(self):
        p = pk(); L, _ = full(p, lambda *a: True); b = L.export_bound(); self.assertEqual(D.ConsumerLedger.replay(p, b, strict=True, receipt_verify=lambda *a: True, verifier_id="V1").account("r")["used"], ("H1_LAST",))
        self.assertIsNotNone(code(D.ConsumerLedger.replay, p, dict(b, verifier=None), strict=True), "edited export, no callback")
        self.assertIn("SEAL_DIFFERS", code(D.ConsumerLedger.replay, p, dict(b, verifier=None), strict=True) or "")
        for edit in ({"verifier": "V2"}, {"cutoff": b["cutoff"] + 1}, {"strict": False}): self.assertIsNotNone(code(D.ConsumerLedger.replay, p, dict(b, **edit), strict=True, receipt_verify=lambda *a: True, verifier_id="V1"), edit)
    def test_2_a_substitute_verifier_that_accepts_everything_is_held_by_the_forged_probe(self):
        p = pk(); real = lambda rid, kind, ref, want, ids: ref.startswith("RC-")
        L, _ = full(p, real); b = L.export_bound(); self.assertEqual(D.ConsumerLedger.replay(p, b, strict=True, receipt_verify=real, verifier_id="V1").account("r")["used"], ("H1_LAST",))
        self.assertIn("VERIFIER_CODE_DIFFERS", code(D.ConsumerLedger.replay, p, b, strict=True, receipt_verify=lambda *a: True, verifier_id="V1") or "")
    def test_3_an_originally_unverified_strict_export_still_replays_unchanged_and_is_labelled_unverified(self):
        p = pk(); L, _ = full(p); b = L.export_bound(); self.assertIsNone(b["verifier"]); self.assertEqual(D.ConsumerLedger.replay(p, b, strict=True).account("r"), L.account("r"))
if __name__ == "__main__": unittest.main()
