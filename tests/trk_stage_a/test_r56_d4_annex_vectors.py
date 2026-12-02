"""R56 D4 (Annex V1.2 p172-p223, p251-p296, p392-p452): independent byte-level re-derivation of TRANSITION_HASH, STATUS_EVENT_HASH and DELIVERED_FEATURE_HASH.
The derivation below is written from the Annex text only: it imports NOTHING from stage_a (no encoder, no objects, no schema.independent) and uses only int.to_bytes and hashlib. It is the SAME author as the producer, so it is
author evidence of structural independence, not an independent human review. The Manager's own pending-row vector (Root227) is separate and is not reproduced here. Enum numbering is a D3 supplied table (not source-fixed): the test fixes one table and the real encoders must follow it.
Tests compare the derived BYTES (not only hashes) to the production encoders, and a bit-flip / field-swap / presence-flip must change the bytes."""
import hashlib, unittest
from stage_a.schema.encoding import CodeTables, Ref
from stage_a.schema import objects as O

ENUMS = {"TRANSITION_STATUS_EVENT": {"PUBLISHABLE": 7}, "CURRENTNESS_STATE": {"CURRENT": 3, "CATCHING_UP": 4},
         "CHAIN_STATUS": {"CURRENT": 11, "CATCHING_UP": 12, "DEGRADED_NOT_CURRENT": 13, "HALTED": 14, "SUPERSEDED": 15},
         "DATA_VINTAGE_MODE": {"ORIGINAL_AS_OBSERVED": 21, "EVENTUAL": 22}, "REASON": {"NONE": 31}}
TABLES = CodeTables(enums=ENUMS, ref_types={"R": 5, "S": 9})

# ---- independent encoders, from Annex p172-p223 ----
def U(v, n, signed=False): return v.to_bytes(n, "big", signed=signed)
def vid(s): b = s.encode("utf-8"); assert 1 <= len(b) <= 128; return U(len(b), 4) + b
def id128(b): assert len(b) == 16; return b
def h32(b): assert len(b) == 32; return b
def ts(v): return U(v, 8, True)
def ref(code, tid, tver, th): return U(code, 2) + U(len(tid), 4) + tid + U(len(tver), 4) + tver + (b"\x00" if th is None else b"\x01" + h32(th))
def opt(b): return b"\x00" if b is None else b"\x01" + b
def enum(code): return U(code, 2)
def sha(b): return hashlib.sha256(b).digest()

def d_transition(row_hash, ev_ref, epoch, point, accepted, avail, gate_ref, cur, status):
    return (h32(row_hash) + ev_ref + U(epoch, 8) + id128(point) + ts(accepted) + ts(avail) + opt(gate_ref) + enum(cur) + enum(status))
def d_status(eid, fv, inst, tf, mv, seq, typ, eff, reason, pm_ref, avail, ev_ref, epoch, corr):
    return (id128(eid) + vid(fv) + id128(inst) + id128(tf) + vid(mv) + U(seq, 8) + enum(typ) + eff + reason + opt(pm_ref) + ts(avail) + ev_ref + U(epoch, 8) + (b"\x01" if corr else b"\x00"))
def eff_step(n): return b"\x01" + U(n, 8)
def eff_interval(a, b): return b"\x02" + U(a, 8) + U(b, 8)
def reason_enum(code): return b"\x01" + enum(code)
def reason_ref(r): return b"\x02" + r
def d_delivered(fid, fv, mh, inst, tf, mv, step, et, lev, ppn, bits, pph, fit, vint, avail, chain, pol, hlth, hat, trans, omis):
    assert len(bits) == 8
    return (id128(fid) + vid(fv) + h32(mh) + id128(inst) + id128(tf) + vid(mv) + U(step, 8) + ts(et) + vid(lev) + vid(ppn) + bits + h32(pph) + opt(fit)
            + enum(vint) + ts(avail) + enum(chain) + pol + hlth + ts(hat) + trans + U(len(omis), 4) + b"".join(omis))

H = lambda n: bytes([n]) * 32
I16 = lambda n: bytes([n]) * 16
def R(n, h=None): return Ref("R", ("tid%d" % n).encode(), b"v%d" % n, h)
def Rb(n, h=None): return ref(5, ("tid%d" % n).encode(), b"v%d" % n, h)

class Transition(unittest.TestCase):
    def _case(self, gated, accepted=1000, avail=1000, cur="CURRENT"):
        gate = R(9, H(9)) if gated else None
        c = O.CanonicalTransition(H(1), R(2), 4, I16(3), accepted, avail, gate, cur, "PUBLISHABLE")
        d = d_transition(H(1), Rb(2), 4, I16(3), accepted, avail, None if not gated else Rb(9, H(9)), ENUMS["CURRENTNESS_STATE"][cur], 7)
        return c, d
    def test_bytes_and_hash_match_for_off_and_gated(self):
        for gated in (False, True):
            c, d = self._case(gated)
            self.assertEqual(O.transition_bytes(TABLES, c), d); self.assertEqual(O.transition_hash(TABLES, c), sha(d))
    def test_negative_timestamp_and_other_enum_value(self):
        c, d = self._case(False, accepted=-5, avail=-5, cur="CATCHING_UP"); self.assertEqual(O.transition_bytes(TABLES, c), d)
    def test_presence_flip_and_field_swap_change_the_bytes(self):
        _, off = self._case(False); _, on = self._case(True); self.assertNotEqual(off, on)
        a = d_transition(H(1), Rb(2), 4, I16(3), 1000, 1000, None, 3, 7); b = d_transition(H(2), Rb(2), 4, I16(3), 1000, 1000, None, 3, 7); self.assertNotEqual(a, b)
        sw = d_transition(H(1), Rb(2), 4, I16(3), 1000, 1000, None, 7, 3); self.assertNotEqual(a, sw)            # enum order matters (current vs status event)
    def test_available_asof_must_equal_accepted_at(self):
        with self.assertRaises(Exception): O.transition_bytes(TABLES, O.CanonicalTransition(H(1), R(2), 4, I16(3), 1000, 1001, None, "CURRENT", "PUBLISHABLE"))

class StatusEvent(unittest.TestCase):
    def _ev(self, eff, reason, pm, corr):
        return O.StatusEvent(I16(1), "fv", I16(2), I16(3), "mv", 6, "HALTED", eff, reason, pm, 77, R(4), 8, corr)
    def _der(self, eff_b, reason_b, pm_b, corr):
        return d_status(I16(1), "fv", I16(2), I16(3), "mv", 6, 14, eff_b, reason_b, pm_b, 77, Rb(4), 8, corr)
    def test_step_interval_enum_ref_and_optional_presence(self):
        for eff, effb in ((("STEP", 12), eff_step(12)), (("INTERVAL", 3, 9), eff_interval(3, 9))):
            for reason, reasonb in ((("ENUM", "REASON", "NONE"), reason_enum(31)), (("REF", R(5)), reason_ref(Rb(5)))):
                for pm, pmb in ((None, None), (R(6, H(6)), Rb(6, H(6)))):
                    for corr in (False, True):
                        with self.subTest((eff[0], reason[0], pm is None, corr)):
                            e = self._ev(eff, reason, pm, corr); d = self._der(effb, reasonb, pmb, corr)
                            self.assertEqual(O.status_event_bytes(TABLES, e), d); self.assertEqual(O.status_event_hash(TABLES, e), sha(d))
    def test_discriminator_and_bool_polarity_matter(self):
        self.assertNotEqual(self._der(eff_step(3), reason_enum(31), None, False), self._der(eff_interval(3, 4), reason_enum(31), None, False))
        self.assertNotEqual(self._der(eff_step(3), reason_enum(31), None, False), self._der(eff_step(3), reason_enum(31), None, True))
    def test_interval_end_must_exceed_start_is_a_producer_refusal_not_stated_in_the_annex_text_read(self):
        # OBSERVATION, not a pass: the Annex text read (p438-p441) states START_STEP and END_STEP_EXCLUSIVE but no non-empty-interval rule; the producer refuses end<=start (BAD_INTERVAL). Recorded as an unsourced refusal candidate for the Manager.
        with self.assertRaises(Exception): O.status_event_bytes(TABLES, self._ev(("INTERVAL", 5, 5), ("ENUM", "REASON", "NONE"), None, False))

class Delivered(unittest.TestCase):
    def test_bytes_match_with_and_without_fit_and_with_mixed_omissions(self):
        for fit in (None, R(7, H(7))):
            for omis, omisb in (((), []), ((("ENUM", "REASON", "NONE"), ("REF", R(8))), [reason_enum(31), reason_ref(Rb(8))]), ((("REF", R(8)), ("ENUM", "REASON", "NONE")), [reason_ref(Rb(8)), reason_enum(31)])):      # the reversed pair is not byte-sorted: declared order must be kept
                with self.subTest((fit is None, len(omis))):
                    d = O.DeliveredFeatureEntry(I16(1), "fv", H(2), I16(3), I16(4), "mv", 5, 123, "enc", "proj", b"\0" * 7 + b"\1", H(5), fit, "EVENTUAL", 200, "CURRENT",
                                                R(10), R(11), 190, R(12, H(12)), omis)
                    der = d_delivered(I16(1), "fv", H(2), I16(3), I16(4), "mv", 5, 123, "enc", "proj", b"\0" * 7 + b"\1", H(5), None if fit is None else Rb(7, H(7)), 22, 200, 11, Rb(10), Rb(11), 190, Rb(12, H(12)), omisb)
                    self.assertEqual(O.delivered_bytes(TABLES, d), der); self.assertEqual(O.delivered_hash(TABLES, d), sha(der))
    def test_omission_order_is_declared_order(self):
        a = d_delivered(I16(1), "fv", H(2), I16(3), I16(4), "mv", 5, 123, "enc", "proj", b"\0" * 8, H(5), None, 22, 200, 11, Rb(10), Rb(11), 190, Rb(12), [reason_enum(31), reason_ref(Rb(8))])
        b = d_delivered(I16(1), "fv", H(2), I16(3), I16(4), "mv", 5, 123, "enc", "proj", b"\0" * 8, H(5), None, 22, 200, 11, Rb(10), Rb(11), 190, Rb(12), [reason_ref(Rb(8)), reason_enum(31)])
        self.assertNotEqual(a, b)

if __name__ == "__main__": unittest.main()
