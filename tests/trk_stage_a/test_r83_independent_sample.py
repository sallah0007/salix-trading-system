"""R83 item 12, part 2 (SIM; CODER_AUTHORED_EXECUTION; INDEPENDENT arithmetic): the sample behind 113 / 993 and the equal-output pairs is RECONSTRUCTED here from the sealed payload bytes with a regular expression and literal Python float arithmetic: no candidate evaluator, no world decoder, no program bytes. The expected bits are the literals below. Then the FW return, ML standalone and the FW-augmented path are repeated on the actual Gateway/MLConsumerPath outcome (including after a witnessed restore), and the missing owner interface for FW->ML lineage is pinned precisely: the ONLY consumer seam (`upstream_forecast_relation`) never resolves its expected upstream id against any FW outcome, so the augmented graph built with `rec`/`CL.derive` stays ANCESTRY EVIDENCE ONLY (a fixture), never real consumption."""
import re, struct, unittest
from stage_a.ml import consumer_path as CP
from . import test_r82_full_reopen as F, test_r83_restore as RT, test_r83_strict_route as SR
from .test_r83_restore import R, RO, raw

BITS113, BITS993 = "405c400000000000", "408f080000000000"          # struct.pack(">d", 113.0) / (993.0) written as literals (IEEE-754 binary64, big-endian)
def sample(payload):
    m = re.fullmatch(rb"x=([0-9.]+);y=([0-9.]+);", payload); assert m, payload
    return float(m.group(1)) + float(m.group(2))
def pack(v): return struct.pack(">d", v).hex()

class Independent(unittest.TestCase):
    def test_1_the_sealed_payload_reproduces_113_and_993_by_literal_arithmetic_and_matches_every_consumer_bit(self):
        for x, y, lit in ((110.0, 3.0, BITS113), (100.0, 13.0, BITS113), (990.0, 3.0, BITS993)):
            w, r, (d, v, h) = SR.world(x, y); s = sample(d.selected.payload); self.assertEqual(pack(s), lit, (x, y))                                      # reconstruction from the SEALED bytes alone
            o = r.use(d, v, 0, h, snapshot=SR.snap(w))
            self.assertEqual((o["FW"].entry.published_projection_bits.hex(), o["ML"].bindings[0].entry.published_projection_bits.hex()), (lit, lit))
            pr, ar, row = r.ports["published"](h); self.assertEqual(pr.published_projection_bits.hex(), lit)                                              # the published row itself
    def test_2_equal_output_pairs_are_different_sources_and_the_literal_hex_is_shared(self):
        a, b = SR.world(110.0, 3.0), SR.world(100.0, 13.0); da, db = a[2][0], b[2][0]
        self.assertEqual((pack(sample(da.selected.payload)), pack(sample(db.selected.payload))), (BITS113, BITS113)); self.assertNotEqual(da.selected.payload, db.selected.payload); self.assertNotEqual(da.binding_hash, db.binding_hash)
        self.assertNotEqual(a[1].ports["published"](a[2][2])[0].canonical_transition_ref, b[1].ports["published"](b[2][2])[0].canonical_transition_ref)       # equal value, different row/transition: why value equality cannot identify a source

class Lineage(RT.Restore):
    """the actual outcome through the consumers on the original world and on the WITNESSED restore"""
    def test_3_fw_return_ml_standalone_and_the_fw_augmented_seam_on_the_original_and_after_a_witnessed_restore(self):
        w = self.world(); self.assertEqual(RT.bits(w.out), (BITS113, BITS113))
        cut = R.restore(self.good, self.w2, trusted_hash=self.w2.witness_hash, latest_hash=self.w2.witness_hash, expect_namespace="NS1"); R.require_replay(cut); n = RO.reopen(w, raw(cut.images), type(self))
        old = n.consume("B", "a", 0, pending=False); self.assertEqual(RT.bits(old), (BITS113, BITS113)); self.assertEqual(self.ids(old), self.ids(w.out))            # replay of the verified original: byte-identical identities
        pending, o, r = self.mlpath(n, "q"); self.assertEqual((r.blockers, r.usable_for_simulation, r.qualified), ((), True, False)); self.assertEqual(o.entry.published_projection_bits.hex(), BITS113)    # MLConsumerPath standalone, after restore
        fwid = self.ids(old)[0]; entry = n.o["B"][4]; rec_ = lambda up: dict(readback=lambda f, v, e: {"FEATURE": (f, v), "EVENT": e, "UPSTREAM_MODEL_ID": up[0], "UPSTREAM_GENERATION_ID": up[1], "CAUSAL_FOR_EVALUATED_FORECAST": True}, expected_upstream=up)
        for up in (("FW-MODEL", fwid.hex() if isinstance(fwid, bytes) else str(fwid)), ("MADE-UP-MODEL", "made-up-generation")):
            self.assertEqual(CP.MLConsumerPath._upstream_forecast_blockers(entry, {"t": 1}, rec_(up)), [], up)                                                         # BOTH are accepted: the seam compares opaque strings and never resolves the id against an FW outcome

for _n in [n for n in dir(Lineage) if n.startswith("test_") and not n.startswith("test_3_")]: setattr(Lineage, _n, None)
del _n
