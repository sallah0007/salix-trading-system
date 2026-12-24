"""R106 S2 P6 (B21 B23 TR-07,10,12-15; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the full governed request is enforced by the Gateway before delivery, on the REAL connected feed.
FOUND on R105 `c9bd5764` (Manager manifest73): with `ManifestRegistry(require=True)` and a registered manifest, changing ONLY the target interval (200,220) against fence 60, the run (other-run), the provider constraints ('OTHER',) or `raw_semantic_requirements=None` still completed 12/12 with the same receipts; only `check_response` looked at as-of.
R106 (opt-in, constructor ports; defaults unchanged): `check(..., fence=)` refuses a fence outside the declared interval; `run_of` / `provider_of` SUPPLIED ports compare run and provider; `require_context=True` HOLDS what cannot be verified; `require_full=True` refuses a manifest without raw/semantic requirements. `resolve_window` passes its own fence. The feed reaches the registry through the opt-in `fx_r53_row_route_delivery.REQUEST_REGISTRY` hook; the fence check is the opt-in `enforce_fence=True` (restored in `finally`).
LABEL: the Gateway here is SimulatedGateway (a SIM fixture of the governed exchange, not a missing exchange and not an appointed one); run and provider ports are SIM fixtures; no stub is credited as a provider."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F
from stage_a.candidate_s3a.sim_fixtures import fx_r53_row_route_delivery as A
from stage_a.gateway import consumer_request as CR
from . import r91_world as RW
FID = b'`abcdefghijklmno'
def fk(e): return (e.feature_id.hex(), int(e.feature_version))
def manifest(consumer, **kw):
    d = dict(consumer=consumer, build="build", policy="policy", purpose="AS_KNOWN_REPLAY", run="run", attempt="try", instrument="XAUUSD", timeframes=("H1",), horizon="h", asof_interval=(0, 65), features=((FID.hex(), 1, "REQUIRED"),), vintage_requirements=(), event_context_request=(), source_provider_constraints=(), missingness_behavior="STOP", cross_instrument_permission=False, label_access_class="NONE", raw_semantic_requirements=((FID.hex(), 1, "RAW"),)); d.update(kw)
    return CR.ConsumerRequestManifest(**d)
def registry(manifests, **ports):
    r = CR.ManifestRegistry(label_access_classes=frozenset({"NONE"}), missingness_behaviors=frozenset({"STOP"}), feature_key_of=fk, instrument_of=lambda b: "XAUUSD", timeframe_of=lambda b: "H1", require=True, raw_semantic_kinds=frozenset({"RAW"}), **dict({"enforce_fence": True}, **ports))
    for rid, m in manifests.items(): r.register(rid, m)
    return r
def run_feed(reg):
    keep = A.REQUEST_REGISTRY; A.REQUEST_REGISTRY = lambda: reg
    try:
        f = F.Feed.new_connected(F.STEPS, {'fw_ml': 'ML_FW_AUGMENTED', 'learned': list(RW.LEARNED)}); f.run(); return f
    finally: A.REQUEST_REGISTRY = keep
def outcome(reg):
    try: run_feed(reg); return "COMPLETED"
    except Refusal as e: return e.code
def base(**kw): return {"fw-a": manifest("FW", **kw), "ml-a": manifest("ML", **kw)}
class Request(unittest.TestCase):
    def test_1_the_exact_registered_request_still_completes_on_the_real_connected_feed(self):
        self.assertEqual(outcome(registry(base(), run_of=lambda r: "run", provider_of=lambda r: "SIM_FIXTURE", require_full=True, require_context=True)), "COMPLETED")
    def test_2_manager_repro_each_single_field_change_is_now_refused_before_delivery(self):
        ports = dict(run_of=lambda r: "run", provider_of=lambda r: "SIM_FIXTURE", require_full=True, require_context=True)
        self.assertEqual(outcome(registry(base(asof_interval=(200, 220)), **ports)), "CONSUMER_REQUEST_FENCE_OUTSIDE_THE_DECLARED_ASOF_INTERVAL", "R105: completed")
        self.assertEqual(outcome(registry(base(run="other-run"), **ports)), "CONSUMER_REQUEST_RUN_NOT_THE_DECLARED_RUN")
        self.assertEqual(outcome(registry(base(source_provider_constraints=("OTHER",)), **ports)), "CONSUMER_REQUEST_PROVIDER_NOT_PERMITTED_BY_THE_MANIFEST")
        with self.assertRaises(Refusal) as c: registry(base(raw_semantic_requirements=None), **ports)
        self.assertEqual(c.exception.code, "CONSUMER_REQUEST_RAW_SEMANTIC_NOT_CARRIED_HELD")
    def test_3_what_cannot_be_verified_holds_when_context_is_required(self):
        self.assertEqual(outcome(registry(base(), require_context=True)), "CONSUMER_REQUEST_RUN_UNVERIFIABLE_HELD")
        self.assertEqual(outcome(registry(base(source_provider_constraints=("SIM_FIXTURE",)), run_of=lambda r: "run", require_context=True)), "CONSUMER_REQUEST_PROVIDER_CONSTRAINT_UNVERIFIABLE_HELD")
        self.assertEqual(outcome(registry(base())), "COMPLETED", "default (opt-in off) is the unchanged legacy behaviour, named not a pass")
    def test_4_missing_foreign_class_instrument_timeframe_refusals_preserved(self):
        self.assertEqual(outcome(registry({"fw-a": manifest("FW")})), "CONSUMER_REQUEST_MANIFEST_MISSING", "ml-a unregistered under strict")
        self.assertEqual(outcome(registry({"fw-a": manifest("ML"), "ml-a": manifest("ML")})), "CONSUMER_REQUEST_FOREIGN_CONSUMER")
        self.assertEqual(outcome(registry(base(instrument="EURUSD"))), "CONSUMER_REQUEST_INSTRUMENT_NOT_IN_MANIFEST")
        self.assertEqual(outcome(registry(base(timeframes=("H4",)))), "CONSUMER_REQUEST_TIMEFRAME_NOT_IN_MANIFEST")
    def test_5_a_valid_independent_fw_bind_survives_an_ml_refusal(self):
        reg = registry({"fw-a": manifest("FW"), "ml-a": manifest("ML", asof_interval=(200, 220))}, run_of=lambda r: "run")
        self.assertEqual(outcome(reg), "CONSUMER_REQUEST_FENCE_OUTSIDE_THE_DECLARED_ASOF_INTERVAL")
        self.assertIsNotNone(reg.check("fw-a", "FW", type("E", (), {"feature_id": FID, "feature_version": "1", "requirement_class": "REQUIRED"})(), b"i", b"t", None, 60), "the FW request still verifies on its own")
    def test_6_fence_and_query_asof_are_separate_facts(self):
        reg = registry(base())
        e = type("E", (), {"feature_id": FID, "feature_version": "1", "requirement_class": "REQUIRED"})()
        self.assertIsNotNone(reg.check("fw-a", "FW", e, b"i", b"t", None, 65)); self.assertIsNotNone(reg.check("fw-a", "FW", e, b"i", b"t", None, 0))
        for bad in (66, -1, "60", True):
            with self.assertRaises(Refusal) as c: reg.check("fw-a", "FW", e, b"i", b"t", None, bad)
            self.assertEqual(c.exception.code, "CONSUMER_REQUEST_FENCE_OUTSIDE_THE_DECLARED_ASOF_INTERVAL", bad)
if __name__ == "__main__": unittest.main()
