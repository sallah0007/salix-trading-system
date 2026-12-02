"""R56 Root233: MLConsumerPath.consume refuses a malformed ROW_ELIGIBILITY_REASON BEFORE request_binding, so a refused call leaves no dataset-manifest or B0/B1 reverse-link authority write behind. Simulated in-memory ML authority only (no real ML integration, no caller-proof beyond this path)."""
import unittest
from . import health_fixtures as HF
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.gateway import contracts as G
from stage_a.ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF
from .test_r41_separated_caller import Caller as _Caller, FB, supplied, AP, I, T, R, ver
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man, ev
from .test_r43_ml_integration import MLIntegration, NONE_, EXCL, code

class ConsumeReasonNoEffects(_Caller):
    _ml = MLIntegration._ml; joins = MLIntegration.joins
    def _world(self):
        pb, fkb, cob = self._feature("mom4", 2)
        rb = cob.accept_and_publish(pb, supplied(feature_id=FB), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc); self.assertEqual(rb.status, "PUBLISHED_SIMULATION"); self.c.declare_ancestry_complete(fkb.key(), "src")
        reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "TEST-LABELS-NOT-PRINCIPALS")
        for g in ("G1",): wf.write_manifest("w1", man(g)); wf.finalize("f1", g, 10, "cert")
        dsr = DM.DatasetRegistry({"w"}, "TEST-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg)
        for d in ("D1",): dsr.register("w", ds(d)); auth.declare_union("w", d, ())
        eb, ob = self._ml(cob, fkb, rb, "B1", FB, "BIND-B1"); self.assertIsInstance(ob, G.Binding)
        cat = {(eb.feature_id.hex(), eb.feature_version): ("d", "f", "g")}
        def go(reason, vintage="ORIGINAL_AS_OBSERVED"):
            p = CP.MLConsumerPath(gateway=cob.gateway, final_store=cob.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=T)
            j = self.joins(eb, "BIND-B1", "D1", "G1", reg.manifest_of("G1"), reg)
            return p.consume("w", ds("D1"), eb, ob, "ml-B1", row_id="row-B1", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=reason, exclusion_reason_for_missing=lambda x: EXCL, catalog_snapshot=cat, health=HF.ml_supplier(eb, "D1"), joins=j, vintage_mode=vintage)
        snap = lambda: (dict(dsr.manifest_index()), dsr.binding_index(), dsr.manifest("D1"))
        return go, snap
    def test_malformed_reasons_are_refused_with_exact_registry_snapshots_unchanged_and_restoration_works(self):
        go, snap = self._world(); before = snap(); self.assertEqual(before[1], {})
        for bad in (None, ("BOGUS",), ("ENUM", "A"), ("REF", "x"), "ENUM"):
            self.assertEqual(code(go, bad), "ROW_ELIGIBILITY_REASON_INVALID", repr(bad)); self.assertEqual(snap(), before, repr(bad))
        r = go(NONE_); self.assertTrue(r.row.included); self.assertEqual(r.row.row_eligibility_reason, NONE_); self.assertNotEqual(snap(), before)       # a legitimate reason in the SAME world writes and returns an included row
    def test_vintage_mismatch_is_refused_before_any_authority_write_and_exact_restoration_works(self):
        go, snap = self._world(); before = snap()
        self.assertEqual(code(go, NONE_, "EVENTUAL"), "VINTAGE_MODE_MIXED_OR_SUBSTITUTED"); self.assertEqual(snap(), before)
        r = go(NONE_); self.assertTrue(r.row.included); self.assertNotEqual(snap(), before)
    def test_ref_reason_must_pass_the_existing_encoder_widths_before_any_row_or_write(self):
        go, snap = self._world(); before = snap()
        bad = ("REF", Ref("R", b"target", b"v", b"x"))                  # 1-byte hash: the existing encoder refuses BAD_HASH256
        self.assertEqual(code(go, bad), "BAD_HASH256"); self.assertEqual(snap(), before)
        good = ("REF", Ref("R", b"target", b"v", b"x" * 32))             # the one-byte-of-width control: 32 raw bytes
        r = go(good); self.assertTrue(r.row.included); self.assertEqual(r.row.row_eligibility_reason, good)
    def test_ref_width_is_enforced_on_the_actual_required_non_delivery_exclusion_reason(self):
        from stage_a.gateway.v038 import FinalResolutionIdentity as FI
        from stage_a.ml import receiver as MLR
        from . import test_r36_composed_window_path as W
        from .test_boundaries import _entry, I
        c, key, F2, b1, b2, raw, gw, hs = W.WindowPath().build(); e1 = _entry(ver="1")
        nd = gw.resolve_window("ml-nd", FI("ML", "DS-B1", "XAUUSD", "WIN-1"), e1, I, I, 3, 20, hs(key, b1)); self.assertEqual(type(nd).__name__, "NonDeliveryResolution")
        build = lambda why, elig=NONE_: MLR.build_row("r-nd", R("gen"), [e1], [nd], gw, "ORIGINAL_AS_OBSERVED", elig, lambda o: why, tables=gw.t)
        self.assertEqual(code(build, ("REF", Ref("R", b"target", b"v", b"x"))), "BAD_HASH256")                      # exclusion reason, bad width
        self.assertEqual(code(build, NONE_, ("REF", Ref("R", b"target", b"v", b"x"))), "BAD_HASH256")                 # eligibility reason, bad width, same non-delivery world
        good = ("REF", Ref("R", b"target", b"v", b"x" * 32)); ex = build(good); self.assertFalse(ex.included); self.assertEqual(ex.row_exclusion_reason, good)      # exact restoration
if __name__ == "__main__": unittest.main()

class PinnedReasonBytes(unittest.TestCase):
    """Root239: the row carries exactly the checked REF bytes; a caller-owned bytearray cannot change a returned row afterwards."""
    def test_bytearray_hash_is_pinned_in_both_reasons_and_plain_controls_are_stable(self):
        from stage_a.ml import receiver as MLR
        from stage_a.schema.encoding import tagged_enum_or_ref
        from stage_a.gateway.v038 import FinalResolutionIdentity as FI
        from . import test_r36_composed_window_path as W
        from .test_boundaries import _entry, I
        c, key, F2, b1, b2, raw, gw, hs = W.WindowPath().build(); e1 = _entry(ver="1")
        nd = gw.resolve_window("ml-nd", FI("ML", "DS-B1", "XAUUSD", "WIN-1"), e1, I, I, 3, 20, hs(key, b1))
        base = gw.resolve_window("ml-b1", FI("ML", "DS-BASE", "XAUUSD", "WIN-1"), _entry(fid=F2, ver="1"), I, I, 3, 20, hs("BASE", b2))
        for kind in ("exclusion", "eligibility"):
            ba = bytearray(b"x" * 32); mk = lambda h: ("REF", Ref("R", b"target", b"v", h))
            if kind == "exclusion": row = MLR.build_row("r", R("gen"), [e1], [nd], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: mk(ba), tables=gw.t); got = lambda r: r.row_exclusion_reason
            else: row = MLR.build_row("r", R("gen"), [_entry(fid=F2, ver="1")], [base], gw, "ORIGINAL_AS_OBSERVED", mk(ba), lambda o: None, tables=gw.t); got = lambda r: r.row_eligibility_reason
            before = tagged_enum_or_ref(gw.t, got(row)); ba[:] = b"y"                                                       # caller shrinks/mutates its own buffer AFTER the row was returned
            self.assertEqual(tagged_enum_or_ref(gw.t, got(row)), before); self.assertEqual(got(row)[1].target_hash, b"x" * 32); self.assertIs(type(got(row)[1].target_hash), bytes)
            self.assertEqual(len(before), 51)
            plain = MLR.build_row("r", R("gen"), [e1], [nd], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: mk(b"x" * 32), tables=gw.t) if kind == "exclusion" else None
            if plain is not None: self.assertEqual(tagged_enum_or_ref(gw.t, plain.row_exclusion_reason), before)           # exact plain-bytes control encodes identically

    def test_moving_or_raising_hash_snapshot_refuses_and_never_becomes_an_absent_hash(self):
        from stage_a.ml import receiver as MLR
        from stage_a.schema.encoding import tagged_enum_or_ref
        from stage_a.gateway.v038 import FinalResolutionIdentity as FI
        from . import test_r36_composed_window_path as W
        from .test_boundaries import _entry, I
        class Moving(bytearray):
            n = 0
            def __bytes__(self):
                Moving.n += 1
                if Moving.n > 1: raise RuntimeError("second snapshot")
                return b"x" * 32
        c, key, F2, b1, b2, raw, gw, hs = W.WindowPath().build(); e1 = _entry(ver="1")
        nd = gw.resolve_window("ml-nd", FI("ML", "DS-B1", "XAUUSD", "WIN-1"), e1, I, I, 3, 20, hs(key, b1))
        base = gw.resolve_window("ml-b1", FI("ML", "DS-BASE", "XAUUSD", "WIN-1"), _entry(fid=F2, ver="1"), I, I, 3, 20, hs("BASE", b2))
        mk = lambda h: ("REF", Ref("R", b"target", b"v", h))
        ex = lambda why: MLR.build_row("r", R("gen"), [e1], [nd], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: why, tables=gw.t)
        el = lambda why: MLR.build_row("r", R("gen"), [_entry(fid=F2, ver="1")], [base], gw, "ORIGINAL_AS_OBSERVED", why, lambda o: None, tables=gw.t)
        for f, get in ((ex, lambda r: r.row_exclusion_reason), (el, lambda r: r.row_eligibility_reason)):
            Moving.n = 0; r = f(mk(Moving(b"x" * 32)))                                                                       # snapshotted exactly once: accepted, pinned, 51 bytes, hash present
            self.assertEqual(get(r)[1].target_hash, b"x" * 32); self.assertEqual(len(tagged_enum_or_ref(gw.t, get(r))), 51)
            Moving.n = 1; self.assertEqual(code(f, mk(Moving(b"x" * 32))), "BAD_HASH256")                                    # a present hash whose snapshot raises refuses, it never becomes None
            self.assertEqual(len(tagged_enum_or_ref(gw.t, get(f(mk(None))))), 19)                                            # a truly absent optional hash stays absent (19 bytes)
            ba = bytearray(b"x" * 32); r = f(mk(ba)); ba[:] = b"y"; self.assertEqual(len(tagged_enum_or_ref(gw.t, get(r))), 51)  # ordinary bytearray + restoration control
