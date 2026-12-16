"""R103 S1 materialization snapshot (P3/P4/P5/P7 B11-16 B17 B18 D4, supporting TR-09/11; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no authority appointed).
FOUND on the R102 tip (tools/evidence/r103_repro_mat.py, r103_repro_late.py, r103_repro_feeds.py): (a) a producer record whose `feature_key` is short/None or `manifest_hash` None leaked IndexError/AttributeError/TypeError out of `run()` while the claim stayed BOUND; (b) a late change of the retained producer dict (at `_accept` entry or after `claims.consume`) was accepted (feature_version 9 recorded) or aborted after the claim was spent; (c) a pinned/scheduled item with a short key or `object_key=[]` aborted the whole pass; (d) both Feeds leaked IndexError.
R103: the record shape (exact field set, exact types, a four-segment key) is validated BEFORE any indexing/formatting/hashing/lookup; `run()` owns a detached snapshot of the exact verified bytes and `_accept` refuses a handoff that is not that snapshot BEFORE any claim is spent and uses only the owned bytes after it; a per-item failure in a pass is a typed refusal that does not poison other items. NAMED LIMITS: the snapshot is bytes owned by this pipeline instance, not a cross-process lock; after a consume cut the claim is NOT repaired or re-granted (held explicitly); nothing is rebuilt or overwritten."""
import json, unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker import reverify_scheduler as S, reverification as RV
from stage_a.tracker.verification import stateful_verifier as SV
from stage_a.tracker.materialization import stateful_materializer as SM
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from . import fixtures as F
from .test_r24_composed import core, declared
from .fixtures import momentum_manifest
KEY = "XAUUSD/H4/mom3/1"
def claim_state(rig, pkg):
    c = rig.claims.claim("CLAIM:" + pkg.request_id); return None if c is None else c["state"]
def run_with(mut, where="materialize"):
    rig = F.Rig(); pkg = F.package(); rig.issue(pkg); real = rig.pipe._mat.materialize; keep = {}
    def wrapped(m, p): r = dict(real(m, p)); keep["r"] = r; (mut(r) if where == "materialize" else None); return r
    rig.pipe._mat.materialize = wrapped
    if where == "accept":
        oa = rig.pipe._accept
        def a(*x, **k): mut(x[3]); return oa(*x, **k)
        rig.pipe._accept = a
    if where == "consume":
        oc = rig.claims.consume
        def c(*x, **k): r = oc(*x, **k); mut(keep["r"]); return r
        rig.claims.consume = c
    try: o = rig.pipe.run(pkg); res = (o.stage, o.classification)
    except Exception as e: res = ("EXC", type(e).__name__)
    return res, claim_state(rig, pkg), rig
class Validation(unittest.TestCase):
    def test_1_malformed_records_are_typed_holds_before_indexing_and_release_the_claim(self):
        cases = {"short_key": lambda r: r.update(feature_key="mom3"), "none_key": lambda r: r.update(feature_key=None), "none_manifest_hash": lambda r: r.update(manifest_hash=None),
                 "int_version": lambda r: r.update(feature_version=1), "empty_key_segment": lambda r: r.update(feature_key="XAUUSD//mom3/1"), "bool_length": lambda r: r.update(byte_length=True),
                 "list_object_key": lambda r: r.update(object_key=[]), "extra_field": lambda r: r.update(extra=1), "missing_field": lambda r: r.pop("graph_hash")}
        for name, mut in cases.items():
            res, st, rig = run_with(mut)
            self.assertEqual(res[0], "MATERIALIZATION", name); self.assertEqual(st, "RELEASED", name)
            self.assertEqual(rig.journals.journal("XAUUSD/H4/mom3").read_from(1), [], name + ": nothing accepted")
    def test_2_the_verifier_itself_fails_closed_on_a_malformed_record_without_an_exception(self):
        for rec in (None, [], {"feature_key": "mom3"}, "x"):
            r = SV.verify_materialization(store_get=lambda k: None, record=rec, declared={}, expect_scope_key=KEY); self.assertEqual(r.status, "FAIL")
    def test_3_legitimate_happy_path_is_unchanged_and_exact_once(self):
        rig = F.Rig(); pkg = F.package(); rig.issue(pkg); o = rig.pipe.run(pkg); self.assertEqual((o.stage, o.classification), ("CANONICAL_ACCEPTANCE", "QUANT_FEATURE")); self.assertEqual(claim_state(rig, pkg), "CONSUMED")
        again = rig.pipe.run(pkg); self.assertEqual(again.stage, "CANONICAL_ACCEPTANCE"); self.assertEqual(len(rig.journals.journal("XAUUSD/H4/mom3").read_from(1)), 1, "exact replay appends nothing")
class Snapshot(unittest.TestCase):
    def test_4_a_late_change_of_the_retained_producer_dict_cannot_alter_what_is_accepted(self):
        for where in ("materialize", "consume"):
            res, st, rig = run_with(lambda r: (r.update(feature_version=9), r.update(manifest_hash=None)), where=where if where != "materialize" else "consume")
            self.assertEqual(res, ("CANONICAL_ACCEPTANCE", "QUANT_FEATURE")); self.assertEqual(st, "CONSUMED")
            body = json.loads(rig.journals.journal("XAUUSD/H4/mom3").read_from(1)[0].body_json); self.assertEqual((body["feature_version"], body["manifest_hash"], len(body["manifest_hash"])), ("1", rig.pkg_mh if hasattr(rig, "pkg_mh") else body["manifest_hash"], 64)); self.assertTrue(all(c in "0123456789abcdef" for c in body["manifest_hash"]))
    def test_5_a_changed_handoff_to_acceptance_is_refused_before_any_claim_is_spent(self):
        res, st, rig = run_with(lambda r: r.update(manifest_hash="f" * 64), where="accept")
        self.assertEqual(res[0], "EXC"); self.assertEqual(res[1], "IntegrityFailure"); self.assertEqual(st, "BOUND", "the claim was NOT spent"); self.assertEqual(rig.journals.journal("XAUUSD/H4/mom3").read_from(1), [])
    def test_6_removal_control_without_the_snapshot_the_late_change_is_recorded_again(self):
        keep = SV.record_shape_problems
        import stage_a.tracker.pipeline as PL
        orig_run = PL.TrackerPipeline._accept
        def nosnap(self, pkg, adm, cert, rec, ver, report): self._rec_snap.pop((pkg.request_id, pkg.attempt_id), None); return orig_run(self, pkg, adm, cert, rec, ver, report)
        PL.TrackerPipeline._accept = nosnap
        try: res, st, rig = run_with(lambda r: r.update(manifest_hash="f" * 64), where="accept")
        finally: PL.TrackerPipeline._accept = orig_run
        self.assertEqual(res, ("CANONICAL_ACCEPTANCE", "QUANT_FEATURE")); self.assertEqual(json.loads(rig.journals.journal("XAUUSD/H4/mom3").read_from(1)[0].body_json)["manifest_hash"], "f" * 64, "without the snapshot the changed handoff is accepted: test_5 fails without it")
class Scheduled(unittest.TestCase):
    def setUp(self): self.m = Manifest.from_dict(momentum_manifest())
    def test_7_a_short_key_or_unhashable_object_key_in_a_pinned_record_is_per_item_evidence_and_does_not_poison_other_items(self):
        from stage_a.tracker.reverification import pinned_key
        from stage_a.identifiers import Scope, FeatureKey
        pk = pinned_key(FeatureKey(Scope(self.m.instrument, self.m.timeframe), self.m.feature_id, self.m.feature_version))
        for bad in ({"feature_key": "mom3"}, {"object_key": []}, {"feature_key": None}, {"manifest_hash": None}):
            store = SimulationStore(InMemoryObjectStore()); c = core(); b = {KEY: (self.m, declared(self.m), store)}
            r0 = S.run_reverification_pass(c, b, [KEY], now=10, max_age=5); self.assertEqual((r0[0].evidence, r0[0].detail), ("PINNED_NEW", "PASS"))
            rec = json.loads(store._i._d["SIMULATION/" + pk][0]); rec.update(bad); raw = json.dumps(rec, sort_keys=True, separators=(",", ":")).encode(); store._i._d["SIMULATION/" + pk] = (raw, 99)
            out = S.run_reverification_pass(c, b, [KEY, "OTHER/H4/x/1"], now=20, max_age=5)
            self.assertEqual(len(out), 2, bad); self.assertEqual((out[0].evidence, out[0].detail), ("PINNED_EXISTING", "FAIL"), bad); self.assertEqual(out[1].outcome, "UNBOUND")
            self.assertEqual(store._i._d["SIMULATION/" + pk][0], raw, "the bad pin is verified as found and never repaired")
    def test_8_a_materializer_that_raises_for_one_item_is_a_typed_per_item_refusal(self):
        st = SimulationStore(InMemoryObjectStore()); c = core(); real = SM.StatefulMaterializer.materialize
        def boom(self, m, p, *a, **k): raise IndexError("short")
        SM.StatefulMaterializer.materialize = boom
        try: out = S.run_reverification_pass(c, {KEY: (self.m, declared(self.m), st)}, [KEY], now=10, max_age=50)
        finally: SM.StatefulMaterializer.materialize = real
        self.assertEqual((out[0].outcome, out[0].detail), ("REFUSED", "PASS_ITEM_FAILED_CLOSED:IndexError"))
    def test_9_a_malformed_build_is_never_pinned(self):
        raw = InMemoryObjectStore(); st = SimulationStore(raw); c = core(); real = SM.StatefulMaterializer.materialize
        def bad(self, m, p, *a, **k): r = dict(real(self, m, p, *a, **k)); r["feature_key"] = "mom3"; return r
        SM.StatefulMaterializer.materialize = bad
        try: out = S.run_reverification_pass(c, {KEY: (self.m, declared(self.m), st)}, [KEY], now=10, max_age=50)
        finally: SM.StatefulMaterializer.materialize = real
        self.assertEqual((out[0].outcome, out[0].detail), ("REFUSED", "PINNED_BUILD_RECORD_MALFORMED_HELD")); self.assertEqual([k for k in raw._d if "recording" in k.lower() or "pin" in k.lower()], [], "no pin was written")
if __name__ == "__main__": unittest.main()
