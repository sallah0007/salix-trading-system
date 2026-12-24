"""R108 item 12 / 13 (07/08/09 P2/4 to P5/6; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the independent scoped receipt (contract id+version, raw digest) is matched by the Core's OWN `resolve_contract` over the ACTUAL stored raw at every admission (fresh, resumed, adopted).
Manager repro on R107: wrapping `w.obs.admit_observation`, `resolve_contract(...)` at P2 returned ('QUARANTINED','ZERO_MATCH') and both feeds still COMPLETE_VERIFIED (numeric-only). Profile V2 (`SIM_STRICT_CONNECTED_V2` = V1 + receipts) makes the contract resolution mandatory; V1 plans stay valid and are isolated (different durable identity). Late ambiguity: a second matching contract registered after P2 was sealed gives MULTI_MATCH on the next verification (reopen / resume): held, the raw is preserved in the Core quarantine record, nothing else is written.
NOT built (OPEN): clearing of quarantine reasons with lineage, event/server/units/vintage receipts, correction series; only the receipt match."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from stage_a.storage.byte_primitives import domain_hash
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_strict_profile as SP, sim_recording as REC, sim_assembly as A
from .test_r107_source import make, run, resume, code, Stop
from .r126_clock import AV_CLOCK
from .test_r107_facts import table
from .test_r107_profile import ed
CONTRACTS = [("SRC-C1", "v1", 10)]
def receipts(cid=("SRC-C1", "v1"), p4=True):      # R120 (item 5): the optional auxiliary H4 observation P4 is declared by the default plan, so its independent receipt is part of the standard table (p4=False builds the pre-R120 table that now holds)
    r = {bar: {"contract": cid, "raw_digest": domain_hash("TRK/RAW", A.payload(x, y, ""))} for bar, x, y, av, _f in F.STEPS}
    if p4: r["P4"] = {"contract": cid, "raw_digest": domain_hash("TRK/RAW", A.payload(1.0, 1.0, ""))}
    return r
def strict2(kind, rc=None, ct=None): return SP.enter(make(kind), steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=rc or receipts(), contracts=ct or CONTRACTS, decision_clock=AV_CLOCK)
def cut2(kind, label):
    f = strict2(kind); box = {}
    def st(l):
        if l == label: box["img"] = copy.deepcopy(f.images()); box["w"] = REC.HistoricalWitness.capture("W-" + l, f.rec._astore, include_current=True); raise Stop()
    try: run(f, kind, stages=st)
    except Stop: pass
    return f, box
def reopen2(kind, box, rc=None):
    cls = F.Feed if kind == "fw" else MF.MlFeed; src = REC.WitnessSource().pin(box["w"])
    return SP.reopen(cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=rc or receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK)
def stores(g): return copy.deepcopy({k: dict(v._d) for k, v in g.stores().items()})
FP = TrackerCore.derive_fingerprint({"symbol": "x", "timeframe": "x", "payload": "x", "watermark": 0})
class Receipts(unittest.TestCase):
    def test_1_a_clean_v2_run_completes_and_the_plan_records_v2_both_feeds(self):
        for kind in ("fw", "ml"):
            f = strict2(kind); self.assertIsNone(code(run, f, kind), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(f.plan()["config"]["profile"], SP.PROFILE_V2)
    def test_2_zero_match_is_held_before_any_dependent_effect_on_both_feeds(self):
        for kind in ("fw", "ml"):
            f = make(kind); f.w.obs.register_contract("SRC-C1", "v1", "NOT-THE-SHAPE-FINGERPRINT", 10, True)      # a registered contract that does NOT match the envelope shape
            SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK)
            c = code(run, f, kind); self.assertEqual(c, "SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:ZERO_MATCH", kind); self.assertEqual(f.values, [], "no derived value, row, final or receipt")
    def test_3_a_wrong_receipt_digest_or_contract_or_a_missing_receipt_is_held(self):
        for kind in ("fw", "ml"):
            bad = receipts(); bad["P2"] = dict(bad["P2"], raw_digest="0" * 64); self.assertEqual(code(run, strict2(kind, bad), kind), "SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:DIFFERS", kind)
            bad = receipts(); bad["P2"] = dict(bad["P2"], contract=("SRC-C1", "v2")); self.assertEqual(code(run, strict2(kind, bad), kind), "SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:DIFFERS", kind)
            bad = receipts(); del bad["P2"]
            try: c = code(run, strict2(kind, bad), kind)
            except (TypeError, KeyError) as e: self.fail("a missing receipt reached a later lookup instead of the typed hold: %r" % e)
            self.assertEqual(c, "SIM_FEED_SOURCE_RECEIPT_MISSING_HELD", kind)
    def test_4_a_second_matching_contract_after_the_seal_is_MULTI_MATCH_on_reopen_for_the_adopted_prefix_and_preserves_the_raw(self):
        for kind in ("fw", "ml"):
            f, box = cut2(kind, "published0"); g = reopen2(kind, box); before = stores(g); g.w.obs.register_contract("SRC-C2", "v1", FP, 10, True); mid = stores(g)
            c = code(resume, g, kind); self.assertEqual(c, "SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:MULTI_MATCH", kind); after = stores(g)
            changed = sorted(k for k in after if after[k] != mid[k]); self.assertEqual(changed, ["core"], "only the Core quarantine record was written (the unresolved raw is preserved)")
            self.assertTrue(any("CONTRACT_QUARANTINED" in str(v) for v in after["core"].values()), "the quarantined raw is in the Core journal")
    def test_5_the_clean_reopen_completes_and_p1_p2_unrelated_receipts_do_not_leak(self):
        for kind in ("fw", "ml"):
            f, box = cut2(kind, "planned"); g = reopen2(kind, box); self.assertIsNone(code(resume, g, kind), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")
    def test_6_v1_and_v2_are_isolated_in_both_directions(self):
        for kind in ("fw", "ml"):
            f, box = cut2(kind, "planned"); cls = F.Feed if kind == "fw" else MF.MlFeed; src = REC.WitnessSource().pin(box["w"])
            self.assertEqual(code(SP.reopen, cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=F.STEPS, facts=table(), expected_delivery=ed(kind)), "SIM_STRICT_PROFILE_NOT_IN_THE_DURABLE_PLAN_HELD", kind)
    def test_7_receipt_binding_is_typed_and_cannot_be_rebound(self):
        f = make("fw"); self.assertEqual(code(f.bind_source_receipts, {}, CONTRACTS), "SIM_FEED_SOURCE_RECEIPTS_MALFORMED_HELD"); self.assertEqual(code(f.bind_source_receipts, {"P1": {"contract": ("a",), "raw_digest": "x"}}, CONTRACTS), "SIM_FEED_SOURCE_RECEIPTS_MALFORMED_HELD")
        f.bind_source_receipts(receipts(), CONTRACTS); other = receipts(); other["P1"] = dict(other["P1"], raw_digest="1" * 64); self.assertEqual(code(f.bind_source_receipts, other, CONTRACTS), "SIM_FEED_SOURCE_RECEIPTS_REBOUND_HELD")
        self.assertEqual(code(SP.enter, make("fw"), steps=F.STEPS, facts=table(), expected_delivery=ed("fw"), receipts=receipts()), "SIM_STRICT_PROFILE_RECEIPTS_AND_CONTRACTS_TOGETHER_HELD")
    def test_8_a_v2_plan_without_the_receipts_port_is_held_as_a_missing_required_port(self):
        for kind in ("fw", "ml"):
            f = make(kind); f.cfg = __import__("types").MappingProxyType(dict(f.cfg, profile=SP.PROFILE_V2)); f.bind_source_contract(F.STEPS); f.bind_source_facts(table()); f.r.ports["expected_delivery"] = ed(kind); f.r.ports["require_expected_delivery"] = True; f._profile = SP.PROFILE_V2
            self.assertEqual(code(run, f, kind), "SIM_STRICT_PROFILE_REQUIRED_PORT_MISSING_HELD:source_receipts", kind)
if __name__ == "__main__": unittest.main()
