"""R81 item 9: FW-return, ML_STANDALONE and ML_FW_AUGMENTED positive/negative matrix on the ACTUAL routes, strict settlement (legacy shortcut OFF; R80 synthetic 54/60/2/1/62), SIM, CODER_AUTHORED_EXECUTION.
ROUTES: (A) FW `Composition.deliver(snapshot=)` and ML `Composition.deliver_ml` (NO snapshot parameter: asserted) on the value-derived world; (B) `MLConsumerPath.consume(snapshot=)` is the distinct ML per-row snapshot route and stays covered by `test_r53_row_snapshot.MLRowSnapshot` (pointed, not re-implemented: its harness builds a different world); (C) standalone vs augmented ancestry on `ml.closure.derive` and `ml.receiver.check_generation`/`union_closure`.
NOT DONE (limits): a combined world where ONE row feeds FW, ML-standalone and ML-augmented consumers through MLConsumerPath with the strict gateway; held authorities (consumer registry/dataset/generation adoption) remain UNADOPTED and are not exercised as approvals."""
import inspect, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.tracker import composition as CO
from stage_a.ml import closure as CL, receiver as RC
from stage_a.fw.lanes import ConsumerManifest as CM
from . import r81_world as W
from .test_r81_value_chain import _Base, bits
from .test_r53_row_route_delivery import I
from .test_r28_closure import rec, E, N

def snap(w, fence):
    r = w.adapter().resolve(instrument="XAUUSD", query_asof=fence, fence=fence, timeframe="H1", held_inputs=W.HI)
    return dict(core=w.obs, resolved_manifest_hash=r["resolved_manifest_hash"], instrument_of=lambda b: "XAUUSD" if b == I else None, timeframe_of=lambda b: "H1" if b == I else None, manifest=r["manifest"])
def reasons(r): return CL.derive(r).reasons

class Routes(_Base):
    def world(self):
        w = type(self)(); w.setUp(); w.go([("P1", 110.0, 3.0, 8, 20)]); return w
    def test_1_fw_exact_snapshot_delivers_and_ml_deliver_ml_has_no_snapshot_parameter(self):
        self.assertIn("snapshot", inspect.signature(CO.Composition.deliver).parameters); self.assertNotIn("snapshot", inspect.signature(CO.Composition.deliver_ml).parameters)       # two DIFFERENT routes: deliver_ml is not MLConsumerPath.consume(snapshot=)
        w = self.world(); o = w.consume("B", "a", 0, snapshot=snap(w, 22)); self.assertIsInstance(o["fw"], G.Binding); self.assertTrue(o["ml"].included)
        self.assertEqual(o["fw"].entry.published_projection_bits, bits(113.0)); self.assertEqual(o["ml"].bindings[0].entry.published_projection_bits, bits(113.0))
        self.assertEqual(o["fw"].entry.canonical_transition_ref, o["ml"].bindings[0].entry.canonical_transition_ref)                                          # the SAME row reached both consumers
    def test_2_swapped_and_early_snapshots_are_refused_by_the_fw_receiver_and_a_missing_snapshot_is_the_reported_optional_gap(self):
        w = self.world(); w.wm = {"H4": 9, "H1": 15}; early = snap(w, 15); w.wm = {"H4": 9, "H1": 20}
        o = w.consume("B", "e", 0, snapshot=early, which=("fw",)); self.assertIsInstance(o["fw"], Refusal); self.assertEqual((o["fw"].code, o["fw"].args[0].split(" ", 1)[-1]), ("NON_DELIVERY", "ROW_SNAPSHOT_AVAILABLE_ASOF_NOT_BEFORE_FENCE,ROW_SNAPSHOT_MANIFEST_AVAILABLE_ASOF_NOT_BEFORE_FENCE"))
        other = dict(snap(w, 22), instrument_of=lambda b: "EURUSD"); o2 = w.consume("B", "i", 0, snapshot=other, which=("fw",)); self.assertEqual(o2["fw"].code, "NON_DELIVERY")        # a snapshot naming another instrument
        none = w.consume("B", "n", 0, snapshot=None, which=("fw",)); self.assertIsInstance(none["fw"], G.Binding)                                           # REPORTED GAP: no snapshot = no per-row check
    def test_3_replay_of_an_earlier_window_is_unchanged_and_a_changed_snapshot_cannot_alter_the_stored_outcome(self):
        w = self.world(); o1 = w.consume("B", "r", 0, snapshot=snap(w, 22)); bad = dict(snap(w, 22), instrument_of=lambda b: "EURUSD")
        o2 = w.consume("B", "r", 0, snapshot=None, pending=False); self.assertEqual(o2["fw"], o1["fw"]); self.assertEqual(o2["ml"], o1["ml"])                                  # immutable replay of the issued outcomes
        o3 = w.consume("B", "r", 0, snapshot=bad, which=("fw",), pending=False); self.assertEqual(o3["fw"].code, "NON_DELIVERY")                                           # the receiver-side check still applies to the (stored) Binding; the stored outcome itself stays
        self.assertEqual(w.consume("B", "r", 0, snapshot=None, which=("fw",), pending=False)["fw"], o1["fw"])
    def test_3b_a_late_admitted_bar_with_an_EARLIER_availability_changes_a_later_reselection_REPORTED_GAP(self):
        w = self.world(); before = w.derive(20).selected.bar_identity; w.admit("PB", 5.0, 1.0, 9)                                  # admitted AFTER the decision but stamped available_asof 9
        self.assertEqual((before, w.derive(20).selected.bar_identity), ("P1", "PB"))                                                 # OBSERVED: the Core records no admission time apart from available_asof, so a backfilled bar re-selects the past; the stored row/outcome does not change (test_3) but re-derivation does: the verifier's own re-read would now differ
    def test_4_unpublished_row_windows_are_denied_to_both_consumers_with_exact_outcomes(self):
        w = type(self)(); w.setUp(); w.go([("P1", 110.0, 3.0, 8, 20), ("P1b", 5.0, 1.0, 21, 22)], publish=(0,)); o = w.consume("B", "u", 1)                    # row 1 built but never accepted/published
        self.assertIsInstance(o["fw"], Refusal); self.assertEqual(o["fw"].code, "NON_DELIVERY"); self.assertFalse(o["ml"].included)

class Ancestry(unittest.TestCase):
    """standalone vs augmented: derived from the node/edge set, never from the record's own claims"""
    def test_5_standalone_clean_union_closure_passes_and_each_fw_path_fails_with_its_exact_reason(self):
        self.assertEqual(CL.derive(rec()).verdict, "PASS")
        fw_edge = rec(nodes=("S", "A", "F"), edges=(E("A", "S"), E("F", "A", "FW_PREDICTIVE_EDGE")))
        self.assertEqual(reasons(fw_edge), ("ASSERTED_PASS_CONTRADICTED_BY_DERIVATION", "FW_PREDICTIVE_ANCESTRY_UNDECLARED_AS_AUGMENTED", "FW_TAINT_REACHED", "FW_TAINT_UNDECLARED"))          # INDIRECT FW ancestry (two hops) in a standalone claim
        taint_src = rec(nodes=("S", "A", "T"), edges=(E("A", "S"), E("T", "A")), fw_taint_source_ids=("T",))
        self.assertIn("FW_TAINT_REACHED", reasons(taint_src))
    def test_6_permitted_neutral_inputs_do_not_taint_but_an_unknown_or_misclassified_edge_fails_closed(self):
        neutral = rec(nodes=("S", "A", "N"), edges=(E("A", "S"), E("N", "S", "ADMINISTRATIVE_NON_CONTENT_EDGE", False))); self.assertEqual(CL.derive(neutral).verdict, "PASS")           # administrative/neutral link: no ancestry
        self.assertIn("ADMINISTRATIVE_EDGE_CLAIMS_CONTENT", reasons(rec(nodes=("S", "N"), edges=(E("N", "S", "ADMINISTRATIVE_NON_CONTENT_EDGE", True),))))
        self.assertIn("UNKNOWN_EDGE_TYPE_ON_REQUIRED_PATH", reasons(rec(nodes=("S", "U"), edges=(E("U", "S", "UNKNOWN"),))))
        self.assertIn("CONTENT_CLASS_EDGE_MARKED_NON_CONTENT", reasons(rec(nodes=("S", "A"), edges=(E("A", "S", "FEATURE_DEPENDENCY", False),))))
    def test_7_an_explicitly_declared_augmented_dependency_is_not_standalone_and_an_undeclared_one_is_a_contradiction(self):
        aug = rec(nodes=("S", "F"), edges=(E("F", "S", "FW_PREDICTIVE_EDGE"),), ml_fw_augmented_ancestry_present=True, fw_taint_present=True, fw_taint_source_ids=("F",), admission_input_verdict="FAIL_CLOSED")
        r = reasons(aug); self.assertIn("ML_FW_AUGMENTED_ANCESTRY_DECLARED", r); self.assertNotIn("FW_PREDICTIVE_ANCESTRY_UNDECLARED_AS_AUGMENTED", r); self.assertEqual(CL.derive(aug).verdict, "FAIL_CLOSED")       # augmented is never a clean ML_STANDALONE input
        self.assertIn("FW_PREDICTIVE_ANCESTRY_UNDECLARED_AS_AUGMENTED", reasons(rec(nodes=("S", "F"), edges=(E("F", "S", "FW_PREDICTIVE_EDGE"),))))
        for bad in ({"closure_complete": False}, {"unresolved_edges": ("e",)}, {"missing_required_edges": ("m",)}, {"unknown_edge_types": ("t",)}): self.assertEqual(CL.derive(rec(**bad)).verdict, "FAIL_CLOSED", bad)       # held authority/incomplete closure is a hold, never PASS
    def test_8_linear_generation_chain_checks_standalone_requires_ml_and_exact_reasons(self):
        t = b"T"; ml = lambda i, d=None: CM(i, "ML", (), derived_from=d); g = {"m1": ml("m1"), "m2": ml("m2", "m1")}
        self.assertEqual(RC.check_generation(g["m2"], t, g, "ML_STANDALONE"), "BASELINE")
        g["f"] = CM("f", "FW", (), derived_from=None); g["m3"] = ml("m3", "f"); self.assertEqual(self.c(RC.check_generation, g["m3"], t, g, "ML_STANDALONE"), "HIDDEN_FW_ANCESTRY")
        g["m4"] = ml("m4", "m3"); self.assertEqual(self.c(RC.check_generation, g["m4"], t, g, "ML_STANDALONE"), "HIDDEN_FW_ANCESTRY")            # transitive
        self.assertEqual(self.c(RC.check_generation, ml("x", "gone"), t, g, "ML_STANDALONE"), "DERIVED_FROM_UNRESOLVED")
        self.assertEqual(self.c(RC.check_generation, g["m2"], t, g, "ML_FW_AUGMENTED"), "UNKNOWN_GENERATION_KIND")                          # the standalone checker does NOT admit an augmented kind
        self.assertEqual(self.c(RC.check_generation, CM("fw1", "FW", ()), t, g, "ML_STANDALONE"), "STANDALONE_REQUIRES_ML_MANIFEST")
    @staticmethod
    def c(f, *a):
        try: return f(*a)
        except Refusal as e: return e.code
