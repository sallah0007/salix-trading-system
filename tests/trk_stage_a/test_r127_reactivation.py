"""R127 item 2 (reactivation; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on bf9c92c3 (both feeds): test_r108_receipts.strict2 with the P1 receipt MISSING holds the feed and quarantines the observation in the Core; then clear_reason(...) and reactivate(subject, None) OR reactivate(subject, five arbitrary refs) let the SAME Core derive 113.0 directly (the held observation was usable again). Why tests missed it: R125 checked that a hold cannot be sealed, never that clear + reactivate cannot undo it. Repair: a subject EVER quarantined for a SOURCE_RECEIPT or DECISION_CLOCK reason reactivates only on an independent re-proof checked by the Core against its CURRENT selected payload. Preserved: initial stale/clock holds, true reapproval with a valid re-proof, exact repeats."""
import unittest
from .test_r107_source import make, run, code
from .r126_clock import AV_CLOCK
from .test_r107_facts import table
from .test_r107_profile import ed
from .test_r108_receipts import receipts, CONTRACTS
from stage_a.candidate_s3a import sim_feed as F, sim_strict_profile as SP
from stage_a.storage.byte_primitives import domain_hash
from stage_a.errors import Refusal
FIVE = lambda n: {d: "ref-" + d for d in ("DEPENDENCY", "SOURCE", "CODE", "ENVIRONMENT", "CONTRACT")}
def held(kind, drop="P1"):
    rc = receipts()
    if drop: del rc[drop]
    f = make(kind); SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=rc, contracts=CONTRACTS, decision_clock=AV_CLOCK); c = code(run, f, kind); return f, c
def direct(f):
    try: d = f.w.derive(20); v, _ = f.w.evaluate(d); return ("DERIVED", v)
    except Exception as e: return ("REFUSED", getattr(e, "code", type(e).__name__))
def clear_all(f):
    for subj, v in list(f.w.obs._replay()["q"].items()):
        for r in list(v["reasons"]): f.w.obs.clear_reason(subj, r, "cert", "maker")
def reactivate_all(f, lineage, reproof=None):
    out = []
    for subj in list(f.w.obs._replay()["q"]):
        try: f.w.obs.reactivate(subj, lineage, reproof(subj) if reproof else None); out.append("OK")
        except Refusal as e: out.append(e.code)
    return out
class Reactivation(unittest.TestCase):
    def test_1_clear_and_reactivate_with_none_or_arbitrary_refs_does_not_restore_the_held_observation(self):
        for kind in ("fw", "ml"):
            for lineage in (None, FIVE):
                f, c = held(kind); self.assertIn("RECEIPT_MISSING", c); clear_all(f); got = reactivate_all(f, lineage); self.assertEqual(set(got), {"REACTIVATION_NEEDS_INDEPENDENT_RECEIPT_REPROOF"}, (kind, lineage, got))
                self.assertEqual(direct(f), ("REFUSED", "MEMBER_BLOCKED"), (kind, lineage))
    def test_2_a_reproof_for_another_payload_digest_or_contract_is_refused(self):
        f, c = held("fw"); clear_all(f)
        def rp(subj):
            cur = bytes.fromhex(f.w.obs._replay()["obs"][subj]["payload_hex"]); return dict(envelope={"symbol": "XAUUSD", "timeframe": "H1", "payload": cur.hex(), "watermark": 8}, receipt=(("SRC-C1", "v1"), "0" * 64), now=8)
        self.assertEqual(set(reactivate_all(f, FIVE, rp)), {"REACTIVATION_NEEDS_INDEPENDENT_RECEIPT_REPROOF"})
    def test_3_a_true_independent_reproof_reactivates_and_the_clean_control_is_untouched(self):
        f, c = held("fw", drop=None); self.assertIsNone(c); self.assertEqual(f.w.obs._replay()["q"], {})
        f, c = held("fw"); clear_all(f); done = []
        def rp(subj):
            cur = bytes.fromhex(f.w.obs._replay()["obs"][subj]["payload_hex"]); av = f.w.obs._replay()["obs"][subj]["available_asof"]; done.append(subj)
            return dict(envelope={"symbol": "XAUUSD", "timeframe": "H1", "payload": cur.hex(), "watermark": av}, receipt=(("SRC-C1", "v1"), domain_hash("TRK/RAW", cur)), now=av)
        got = reactivate_all(f, FIVE, rp); self.assertEqual(set(got), {"OK"}, got)
    def test_4_a_subject_never_quarantined_for_a_receipt_reason_keeps_the_old_path(self):
        f, c = held("fw", drop=None); k = next(iter(f.w.obs._replay()["obs"])); f.w.obs.quarantine(k, "OTHER_REASON"); f.w.obs.clear_reason(k, "OTHER_REASON", "cert", "maker"); f.w.obs.reactivate(k, None)
if __name__ == "__main__": unittest.main()
