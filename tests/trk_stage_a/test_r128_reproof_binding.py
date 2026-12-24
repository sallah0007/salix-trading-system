"""R128 item 3 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on 1adc85a9 (TB74 repros re-run): after missing P1 + clear_all + FIVE lineage, a reproof whose envelope names EURUSD/MN1 for a Gold H1 subject, or whose watermark = now = 0 or 100000 against availability 8, was ACCEPTED (reactivate returned OK and the Core derived 113); an integer contract key raised TypeError. Why R127 missed it: its refused control changed only the digest and its accepted control used watermark = availability = now, so symbol, timeframe, availability and key shape were never varied one at a time. Repair: `_receipt_reproof` binds symbol, timeframe, the authoritative availability (watermark must equal it and the clock may not precede it), contract key shape, an optional independent clock port, and requires closure lineage; each is a typed hold BEFORE any write."""
import unittest
from .test_r127_reactivation import held, clear_all, reactivate_all, direct, FIVE
from stage_a.storage.byte_primitives import domain_hash
from stage_a.errors import Refusal
NEED = "REACTIVATION_NEEDS_INDEPENDENT_RECEIPT_REPROOF"
def mk(f, **chg):
    def rp(subj):
        o = f.w.obs._replay()["obs"][subj]; cur = bytes.fromhex(o["payload_hex"]); av = o["available_asof"]
        d = dict(envelope={"symbol": o["facts"]["instrument"], "timeframe": o["facts"]["timeframe"], "payload": cur.hex(), "watermark": av}, receipt=(("SRC-C1", "v1"), domain_hash("TRK/RAW", cur)), now=av)
        for k, v in chg.items():
            if k in ("symbol", "timeframe", "watermark"): d["envelope"][k] = v
            else: d[k] = v
        return d
    return rp
def quiet(kind="fw"):
    f, c = held(kind); clear_all(f); return f
class Binding(unittest.TestCase):
    def test_1_the_exact_subject_availability_and_clock_reactivate_and_the_wrong_one_does_not(self):
        f = quiet(); self.assertEqual(set(reactivate_all(f, FIVE, mk(f))), {"OK"})
    def test_2_another_symbol_or_timeframe_is_refused_before_any_write(self):
        for chg, want in ((dict(symbol="EURUSD"), "REACTIVATION_PROOF_SUBJECT_DIFFERS"), (dict(timeframe="MN1"), "REACTIVATION_PROOF_SUBJECT_DIFFERS"), (dict(symbol="EURUSD", timeframe="MN1"), "REACTIVATION_PROOF_SUBJECT_DIFFERS")):
            f = quiet(); n = len(f.w.obs._replay()["q"]); got = reactivate_all(f, FIVE, mk(f, **chg)); self.assertEqual(set(got), {want}, (chg, got)); self.assertEqual(direct(f), ("REFUSED", "MEMBER_BLOCKED"), chg)
    def test_3_a_watermark_and_clock_that_disagree_with_the_authoritative_availability_are_refused(self):
        for chg in (dict(watermark=0, now=0), dict(watermark=100000, now=100000), dict(watermark=8, now=7), dict(watermark=9, now=9)):
            f = quiet(); got = reactivate_all(f, FIVE, mk(f, **chg)); self.assertTrue(set(got) <= {"REACTIVATION_PROOF_AVAILABILITY_DIFFERS", NEED}, (chg, got)); self.assertNotIn("OK", got, chg); self.assertEqual(direct(f), ("REFUSED", "MEMBER_BLOCKED"), chg)
    def test_4_a_malformed_contract_key_is_a_typed_hold_not_a_type_error(self):
        for bad in (1, (1, 2), ("SRC-C1",), ("SRC-C1", "v1", "x"), (None, "v1"), "SRC-C1"):
            f = quiet(); rp = mk(f, receipt=(bad, "0" * 64)); outs = []
            for subj in list(f.w.obs._replay()["q"]):
                try: f.w.obs.reactivate(subj, FIVE, rp(subj)); outs.append("OK")
                except Refusal as e: outs.append(e.code)
                except Exception as e: outs.append("EXCEPTION:" + type(e).__name__)
            self.assertTrue(outs and set(outs) <= {"REACTIVATION_RECEIPT_MALFORMED", NEED}, (bad, outs)); self.assertNotIn("EXCEPTION", " ".join(outs))
            if not (type(bad) in (tuple, list) and len(bad) == 2 and all(type(x) is str for x in bad)): self.assertEqual(set(outs), {"REACTIVATION_RECEIPT_MALFORMED"}, (bad, outs))
    def test_5_the_proof_without_closure_lineage_is_refused_and_a_bound_independent_clock_must_agree(self):
        f = quiet(); self.assertEqual(set(reactivate_all(f, None, mk(f))), {"REACTIVATION_LINEAGE_REQUIRED_FOR_REPROOF"})
        f = quiet(); f.w.obs.bind_reproof_clock(lambda subj: 99); self.assertEqual(set(reactivate_all(f, FIVE, mk(f))), {"REACTIVATION_PROOF_CLOCK_NOT_INDEPENDENT"})
        f = quiet(); f.w.obs.bind_reproof_clock(lambda subj: f.w.obs._replay()["obs"][subj]["available_asof"]); self.assertEqual(set(reactivate_all(f, FIVE, mk(f))), {"OK"})
class ContractSet(unittest.TestCase):
    """the whole contract set is validated before any write; rebinding with an extra contract or other digests registers NOTHING; identical repeats canonicalise"""
    def bind(self, f, rc, contracts, **k): return code(f.bind_source_receipts, rc, contracts, **k)
    def test_6_a_rebound_with_an_added_contract_registers_nothing_and_a_restart_has_no_multi_match(self):
        from .test_r108_receipts import receipts, CONTRACTS
        from .test_r107_source import make, code as code_
        f = make("fw"); rc = receipts(); self.assertIsNone(code_(f.bind_source_receipts, rc, CONTRACTS)); n0 = set(f.w.obs._replay()["contracts"])
        bad = dict(rc); bad["P2"] = dict(rc["P2"], raw_digest="0" * 64)
        self.assertEqual(code_(f.bind_source_receipts, bad, list(CONTRACTS) + [("SRC-C2", "v1", 10)]), "SIM_FEED_SOURCE_RECEIPTS_REBOUND_HELD"); self.assertEqual(set(f.w.obs._replay()["contracts"]), n0, "C2 was NOT registered")
        self.assertEqual(code_(f.bind_source_receipts, rc, list(CONTRACTS) + [("SRC-C2", "v1", 10)]), "SIM_FEED_SOURCE_RECEIPTS_REBOUND_HELD", "the same receipts with an added contract is a rebound too"); self.assertEqual(set(f.w.obs._replay()["contracts"]), n0)
    def test_7_malformed_contradicting_or_missing_contracts_hold_before_a_write_and_identical_repeats_collapse(self):
        from .test_r108_receipts import receipts, CONTRACTS
        from .test_r107_source import make, code as code_
        for cs, want in (([("SRC-C1", "v1", 10), ("SRC-C1", "v1", 100)], "SIM_FEED_SOURCE_CONTRACTS_CONTRADICT_HELD"), ([("SRC-C1", "v1", -1)], "SIM_FEED_SOURCE_CONTRACTS_MALFORMED_HELD"), ([("SRC-C1", 1, 10)], "SIM_FEED_SOURCE_CONTRACTS_MALFORMED_HELD")):
            f = make("fw"); self.assertEqual(code_(f.bind_source_receipts, receipts(), cs), want, cs); self.assertEqual(set(f.w.obs._replay()["contracts"]), set(), cs)
        f = make("fw"); self.assertIsNone(code_(f.bind_source_receipts, receipts(), [("SRC-C1", "v1", 10), ("SRC-C1", "v1", 10)])); self.assertEqual(len(f.w.obs._replay()["contracts"]), 1)
if __name__ == "__main__": unittest.main()
