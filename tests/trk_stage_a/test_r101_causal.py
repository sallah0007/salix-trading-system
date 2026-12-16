"""R101 item 26 (S2; B04 B06 B07 B08 B09 B10 B20 D3 D6 D8 D9 TR-01/04/05/06; opt-in SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False; NOT a Tracker readiness claim).
WHAT IS DEMONSTRATED through the REAL chain (admitted raw observations -> `ObservationSnapshotAdapter` -> `TrackerCore.resolve_sealed_snapshot` -> derived save -> Gateway -> FW/ML consume -> both receipts): the SUPPORTED same-timeframe causal links, one at a time, each restored.
 - P4 (the H4 observation supplied by the configuration) x=1 -> 2 -> ABSENT (optional) -> 1: the FW outcome identities, the recorded source view and the ML commit CHANGE and are restored exactly; the saved H1 value (993.0 = 990 + 3, bits 408f080000000000), the independently re-derived stored-value digest (prefix c1b3e134d29bfc72) and the ML readback digest (prefix 06045dd581d5aab6) are INVARIANT (they are bound to the H4 `close` fixture source, which no admitted H1/H4 observation feeds: NOT invented here).
 - P2 990 -> 991 -> 990: the saved value 993 -> 994 -> 993 (bits 408f08 / 408f10) with identities and commit restored.
 - A REQUIRED H4 that is missing is a typed hold (SIM_REQUIRED_TIMEFRAME_VIEW_MISSING_HELD); out-of-order steps, an equal or non-increasing fence, availability at or after the fence, and a single-step shape are typed holds; an original time before the inputs were available is a typed hold; a CORRECTED-vintage extra bar that the snapshot cannot resolve is a typed hold (SIM_SNAPSHOT_NOT_RESOLVED_HELD), an ORIGINAL_AS_OBSERVED extra bar changes identities and commit but not the saved value.
NOT CONNECTED (stated): no code path maps the admitted H1 or H4 observations into the H4 stored-value `close` series; no H4 close is inferred from H1; the precise unresolved H1 -> H4 session / DST mapping stays HELD (Registry §§4-5, Manager). The tests below demonstrate invariance, they do not claim a mapping."""
import hashlib, json, sys, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_stored_values as SV
from .r91_world import world
from .test_r92_provider import ledger_for
from .test_r98_ancestry import expected
from .test_r100_causal import blob, steps
FIXED = {"bits": "408f080000000000", "sv": "c1b3e134d29bfc72", "rb": "06045dd581d5aab6"}
def run(**cfg):
    f, c = world(True, **cfg); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p); k = K.Composite(f, c, L, ver, src.get); k.run(); a = k.seal(); im = f.images()
    d = [json.loads(blob(v)) for v in im["derived"].values()]; sv = SV.digest(SV.derive(im, None)[0])
    ids = tuple(hashlib.sha256(blob(v)).hexdigest()[:8] for x, v in sorted(im["outcomes"].items()) if "/id/" in x)
    pre = json.loads(blob(im["issuer"][next(x for x in im["issuer"] if x.endswith("/prepared"))])); com = json.loads(blob(im["issuer"][next(x for x in im["issuer"] if x.endswith("/commit"))]))
    return {"bits": d[0]["bits"], "view": d[0]["content"][7], "ids": ids, "commit": com["prepared_sha"][:12], "rb": pre["request"]["readback_digest"][:16], "sv": sv[:16], "status": k.read(a)["status"]}
def code(**cfg):
    try: run(**cfg); return None
    except Refusal as e: return e.code
P4 = lambda x: dict(p4=[x, 1., 5, "H4"])
class P4Link(unittest.TestCase):
    def test_1_p4_changes_identities_commit_and_view_and_nothing_else_and_restoring_restores_each(self):
        a, b, n, a2 = run(**P4(1.)), run(**P4(2.)), run(p4=None), run(**P4(1.))
        for r in (a, b, n, a2): self.assertEqual((r["status"], r["bits"], r["sv"], r["rb"]), ("COMPLETE_VERIFIED", FIXED["bits"], FIXED["sv"], FIXED["rb"]), "invariant legs")
        for leg in ("ids", "commit", "view"): self.assertEqual(len({a[leg], b[leg], n[leg]}), 3, leg + ": 1, 2 and absent all differ"); self.assertEqual(a[leg], a2[leg], "restored " + leg)
    def test_2_a_required_h4_that_is_absent_is_a_typed_hold_not_a_silent_optional(self):
        self.assertEqual(code(p4=None, required=["H4"]), "SIM_REQUIRED_TIMEFRAME_VIEW_MISSING_HELD"); self.assertIsNone(code(p4=None), "optional absent runs")
class P2Link(unittest.TestCase):
    def test_3_p2_990_991_990_gives_993_994_993_with_identities_and_commit_restored(self):
        a, b, a2 = run(steps=steps()), run(steps=steps(p2=991.)), run(steps=steps())
        self.assertEqual((a["bits"], b["bits"], a2["bits"]), ("408f080000000000", "408f100000000000", "408f080000000000")); self.assertEqual((a["sv"], a["rb"]), (b["sv"], b["rb"])); self.assertEqual((a["sv"], a["rb"]), (FIXED["sv"], FIXED["rb"]))
        for leg in ("ids", "commit"): self.assertNotEqual(a[leg], b[leg]); self.assertEqual(a[leg], a2[leg])
class Typed(unittest.TestCase):
    def test_4_partial_out_of_order_equal_fence_and_availability_at_the_fence_are_typed_holds(self):
        self.assertEqual(code(steps=(("P2", 990., 3., 10, 21), ("P1", 110., 3., 8, 20))), "SIM_FEED_STEPS_MALFORMED_HELD")
        self.assertEqual(code(steps=(("P1", 110., 3., 8, 20), ("P2", 990., 3., 10, 20))), "SIM_FEED_STEPS_MALFORMED_HELD")
        self.assertEqual(code(steps=(("P1", 110., 3., 20, 20), ("P2", 990., 3., 10, 21))), "SIM_FEED_STEPS_MALFORMED_HELD")
        self.assertEqual(code(steps=(("P1", 110., 3., 8, 20),)), "SIM_FEED_STEPS_SHAPE_UNSUPPORTED_HELD")
    def test_5_an_original_time_before_the_inputs_are_available_is_a_typed_hold(self): self.assertEqual(code(steps=(("P1", 110., 3., 8, 20), ("P2", 990., 3., 15, 25))), "SIM_RECORDING_ORIGINAL_BEFORE_INPUTS_AVAILABLE_HELD")
    def test_6_vintage_and_mixed_applicability_an_original_extra_changes_identities_a_corrected_extra_is_held(self):
        base = run(); o = run(extras=[(1, "P3", 5., 1., 6, "ORIGINAL_AS_OBSERVED")]); self.assertEqual((o["bits"], o["sv"], o["rb"]), (FIXED["bits"], FIXED["sv"], FIXED["rb"]))
        for leg in ("ids", "commit"): self.assertNotEqual(o[leg], base[leg], leg)
        self.assertEqual(code(extras=[(1, "P3", 5., 1., 6, "CORRECTED")]), "SIM_SNAPSHOT_NOT_RESOLVED_HELD")
    def test_7_the_real_call_chain_adapter_to_core_resolve_is_exercised_by_the_run(self):
        seen = set()
        def prof(frame, ev, arg):
            if ev == "call":
                n = getattr(frame.f_code, "co_qualname", frame.f_code.co_name)
                if n in ("ObservationSnapshotAdapter.resolve", "TrackerCore.resolve_sealed_snapshot") or n.endswith("snapshot_carrier"): seen.add(n)
        sys.setprofile(prof)
        try: run()
        finally: sys.setprofile(None)
        self.assertTrue({"ObservationSnapshotAdapter.resolve", "TrackerCore.resolve_sealed_snapshot"} <= seen, seen)
    def test_8_removal_control_a_run_that_ignores_p4_would_not_change_identities(self):
        a, b = run(**P4(1.)), run(**P4(1.)); self.assertEqual((a["ids"], a["commit"]), (b["ids"], b["commit"]), "equal inputs give equal legs: the difference in test_1 comes from P4 alone")
if __name__ == "__main__": unittest.main()
