"""R56 Stage 2: Gateway resolve refuses malformed Health snapshots and fences with a typed non-delivery (pre-fix: truthy-string `acceptable` produced a Binding; None/list ref raised AttributeError; float fence 10.0 produced a Binding)."""
import unittest
from stage_a.gateway import contracts as G
from stage_a.gateway.contracts import HealthSnapshot
from tests.trk_stage_a import test_boundaries as B

C = B.C

def _res(h, fence=10, rid="r"):
    st = C.ChainStatusAuthority(); st.append(C.StatusFact((B.I, "f1", B.I, B.I, "m1"), 1, C.CURRENT, 1, False))
    g = G.SimulatedGateway(B.T, st, allow_uncommitted_status=True, watermark=100, allow_shape_only_health=True); g.publish(B._row())
    return g.resolve(rid, B._entry(), B.I, B.I, 3, fence, h, True)

class GatewayHealthFenceTypes(unittest.TestCase):
    def test_good_snapshot_still_binds(self):
        self.assertIsInstance(_res(B._health()), G.Binding)
    def test_malformed_health_is_typed_refusal(self):
        ok = B._health()
        for name, h in (("acceptable_str", HealthSnapshot(ok.resolution_ref, ok.resolved_at, "no")),
                        ("acceptable_int", HealthSnapshot(ok.resolution_ref, ok.resolved_at, 1)),
                        ("resolved_bool", HealthSnapshot(ok.resolution_ref, True, True)),
                        ("resolved_nan", HealthSnapshot(ok.resolution_ref, float("nan"), True)),
                        ("resolved_i64_over", HealthSnapshot(ok.resolution_ref, 2**63, True)),
                        ("resolved_float", HealthSnapshot(ok.resolution_ref, 4.0, True)),
                        ("ref_list", HealthSnapshot([1], ok.resolved_at, True)),
                        ("ref_none", HealthSnapshot(None, ok.resolved_at, True)),
                        ("none", None), ("dict", {"acceptable": True})):
            with self.subTest(name):
                r = _res(h, rid="r-" + name)
                self.assertIsInstance(r, G.NonDeliveryResolution); self.assertEqual(r.reason, "HEALTH_SNAPSHOT_MALFORMED")
    def test_malformed_fence_is_typed_refusal(self):
        for name, f in (("bool", True), ("float", 10.0), ("nan", float("nan")), ("str", "10")):
            with self.subTest(name):
                r = _res(B._health(), fence=f, rid="f-" + name)
                self.assertIsInstance(r, G.NonDeliveryResolution); self.assertEqual(r.reason, "FENCE_MALFORMED")
    def test_valid_signed_timestamp_binds(self):
        # Root225: Annex V1.2 defines a signed INT64 TIMESTAMP_UTC; a negative in-range stamp (before the fence) is a valid timestamp, not malformed.
        ok = B._health(); self.assertIsInstance(_res(HealthSnapshot(ok.resolution_ref, -5, True), rid="neg"), G.Binding)
        self.assertIsInstance(_res(HealthSnapshot(ok.resolution_ref, 4, True), rid="pos"), G.Binding)
    def test_unacceptable_bool_still_reports_unacceptable(self):
        ok = B._health(); r = _res(HealthSnapshot(ok.resolution_ref, ok.resolved_at, False))
        self.assertEqual(r.reason, "HEALTH_UNACCEPTABLE")

if __name__ == "__main__": unittest.main()
