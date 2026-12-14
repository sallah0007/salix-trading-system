"""BATCH 104 item 1 on the ORDINARY entry points (`Composition.deliver` / `deliver_ml`) with counting dependency ports: a first attempt before F whose certification is missing records the RECEIPT and touches no dependency; restoration after F
with a valid current policy but no owning-source history still holds (no dependency work, not late); with the owning-source history the window is decided as TIMELY at the ORIGINAL T, with dependency work only then and exactly once; a genuinely new request after F keeps the cutoff rule with no dependency work.
Every clock, S, lag, historical-policy answer and Health value is a labelled SYNTHETIC fixture; nothing here clears a gate."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from .test_r56_step1_batch103_composition_admission_order import Rig103, FENCE, S, LAG, DUE
from ._strict_default import strict_governed_default  # noqa: F401

class CompositionCertificationGap(unittest.TestCase):
    def go(self, rg, which, rid, n): return getattr(rg, which)(rid, n)
    def test_receipt_survives_the_gap_and_is_decided_timely_once_the_owning_source_establishes_the_basis(self):
        for which, kind in (("fw", "FW"), ("ml", "ML")):
            rg = Rig103(); gw = rg.co.gateway; ident = rg.idn(kind, "G1")
            gw.set_settlement_authority(G.SettlementPolicy(S, None)); rg.clock.t = FENCE - 1                                    # certification missing at the first attempt
            with self.assertRaises(Refusal) as x: self.go(rg, which, "g1", "G1")
            self.assertEqual(x.exception.code, "SETTLEMENT_BOUND_UNAVAILABLE"); self.assertEqual(rg.touched(), (0, 0), which)
            self.assertEqual(gw.final_store.admission_of(ident), FENCE - 1, which); self.assertIsNone(gw.final_store.admission_basis_of(ident))      # receipt recorded, no basis, nothing evaluated
            gw.set_settlement_authority(G.SettlementPolicy(S, LAG)); rg.clock.t = FENCE + 6                                      # restored AFTER F
            with self.assertRaises(Refusal) as y: self.go(rg, which, "g1", "G1")
            self.assertEqual(y.exception.code, "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD", which); self.assertEqual(rg.touched(), (0, 0), which); self.assertIsNone(rg.stored(kind, "G1"))
            asked = []; gw.set_settlement_authority(G.SettlementPolicy(3, 1, lambda t: (asked.append(t), (S, LAG, G.RULESET_REVISION))[1]))      # the owning source answers for the RECORDED receipt time
            with self.assertRaises(Refusal) as z: self.go(rg, which, "g1", "G1")
            self.assertEqual(z.exception.code, "RESOLUTION_BEFORE_SETTLEMENT", which); self.assertEqual(asked, [FENCE - 1], which); self.assertEqual(rg.touched(), (0, 0), which)
            rg.clock.t = DUE; self.go(rg, which, "g1", "G1"); self.assertEqual(rg.touched(), (1, 1), which)                     # dependency work only now, once
            st = rg.stored(kind, "G1"); self.assertIsInstance(st, G.Binding, which); self.assertEqual(st.fence, FENCE)           # TIMELY: delivered, not the cutoff refusal
            n = rg.touched(); self.go(rg, which, "g1", "G1"); self.assertEqual(rg.touched(), n, which)                           # committed retry reads nothing
    def test_a_genuinely_new_request_after_F_is_still_the_ordinary_late_refusal_with_no_dependency_work(self):
        for which, kind in (("fw", "FW"), ("ml", "ML")):
            rg = Rig103(); rg.clock.t = FENCE + 3
            with self.assertRaises(Refusal): self.go(rg, which, "n1", "N1")
            rg.clock.t = DUE + 40
            try: self.go(rg, which, "n1", "N1")
            except Refusal as e: self.assertEqual(e.code, "NON_DELIVERY", which)      # FW surfaces a stored non-delivery as a refusal; ML as an excluded row
            st = rg.stored(kind, "N1"); self.assertEqual((st.reason, st.admission.admitted_at), (G.LATE_ADMISSION_REASON, FENCE + 3), which); self.assertEqual(rg.touched(), (0, 0), which)
    def test_without_any_history_the_gap_never_turns_a_known_receipt_into_a_late_refusal_however_long_it_lasts(self):
        for which, kind in (("fw", "FW"), ("ml", "ML")):
            rg = Rig103(); gw = rg.co.gateway; gw.set_settlement_authority(G.SettlementPolicy(S, None)); rg.clock.t = FENCE - 1
            with self.assertRaises(Refusal): self.go(rg, which, "h1", "H1")
            gw.set_settlement_authority(G.SettlementPolicy(S, LAG)); rg.clock.t = DUE + 5000
            for _ in range(3):
                with self.assertRaises(Refusal) as x: self.go(rg, which, "h1", "H1")
                self.assertEqual(x.exception.code, "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD", which)
            self.assertIsNone(rg.stored(kind, "H1")); self.assertEqual(rg.touched(), (0, 0), which); self.assertEqual(gw.final_store.admission_of(rg.idn(kind, "H1")), FENCE - 1)
