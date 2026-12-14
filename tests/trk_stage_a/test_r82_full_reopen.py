"""R82 item 16 (SIM; CODER_AUTHORED_EXECUTION; independent arithmetic oracle): ONE committed row (x=110.0, y=3.0 -> 113.0) feeds (1) FW return (`Composition.deliver`), (2) ML standalone (`Composition.deliver_ml` and `MLConsumerPath.consume` on the Gateway window) and (3) the ML FW-augmented ancestry judgement, on the strict R80 settlement route (54/60/2/1/62, legacy shortcut OFF); then the FULL Composition + Gateway are REOPENED from COPIED object stores (`r82_reopen.reopen`: no setUp, no re-admission, no retained service, only explicit external fixtures reinjected) and all paths are repeated. Saved decisions (replay, pending=False) and NEW decisions are compared separately.
ORACLE: the expected projection bits are the literal IEEE-754 packing of 110.0+3.0 computed in this file, never by the materializer. LIMITS (stated): the consumer registries (generation/dataset/joins) and the health binding/entry are EXTERNAL FIXTURES reinjected, not persisted objects; `DurableFinalResolutionStore.recover` raises an UNTYPED JSONDecodeError for a corrupt outcome record (the narrow normalization commissioned covers the journal read only; reported, not widened)."""
import copy, hashlib, json, struct
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.gateway import contracts as G
from stage_a.ml import consumer_path as CP, closure as CL
from . import r81_world as W, r82_reopen as RO, health_fixtures as HF
from .test_r81_value_chain import _Base
from . import test_r53_ml_view_in_consumer_path as MV
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man, ev
from . import test_r43_ml_integration as MI
from .test_r28_closure import rec, E, N
import dataclasses as dc

ORACLE = struct.pack(">d", 110.0 + 3.0)            # independent arithmetic: the expected published projection bits
def dig(d): return hashlib.sha256(json.dumps(sorted((k, v[0].hex() if isinstance(v, tuple) else repr(v)) for k, v in d.items())).encode()).hexdigest()

class Full(_Base):
    def build(self):
        w = type(self)(); w.setUp(); w.build_chain("B", [("P1", 110.0, 3.0, 8, 20)]); w.rowhash = w.chain["B"][0][1].row_hash; self.img_rows = RO.images(w)
        w.publish("B", 0); w.res = w.o["B"][1].recover_publication(w.o["B"][0]); self.img_pub = RO.images(w); w.wire("B"); w.out = w.consume("B", "a", 0); self.img_out = RO.images(w); return w
    def mlpath(self, n, tag):
        fk, co, r0, b, e = n.o["B"]; e = dc.replace(e, expected_projection=n.chain["B"][0][0].published_projection_name)
        reg, wf, dsr, auth = MV.ViewInPath.ml_registries(n); wf.write_manifest("w1", man("G1")); wf.finalize("f1", "G1", 10, "cert"); dsr.register("w", ds("D1")); auth.declare_union("w", "D1", ())
        health = n.c.gateway_health(fk.key(), fk.feature_version, W.NOW, W.R("hl-" + tag), W.NOW - 1, binding=b, require_ancestry=True); fi = W.FI("ML", "BIND-" + tag, "XAUUSD", tag)
        n.clock.t = W.FIRST
        try: co.gateway.resolve_window("ml-" + tag, fi, e, W.I, W.I, 0, W.FENCE, health); pending = None
        except Refusal as x: pending = x.code
        n.clock.t = W.OBS; o = co.gateway.resolve_window("ml-" + tag, fi, e, W.I, W.I, 0, W.FENCE, health); j = MI.MLIntegration.joins(n, e, "BIND-" + tag, "D1", "G1", reg.manifest_of("G1"), reg)
        r = CP.MLConsumerPath(gateway=co.gateway, final_store=co.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=W.GTAB).consume("w", ds("D1"), e, o, "ml-" + tag, joins=j, catalog_snapshot={(e.feature_id.hex(), e.feature_version): ("d", "f", "g")}, row_id="row-" + tag, generation_ref=W.R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=W.NONE_, exclusion_reason_for_missing=lambda x: ("ENUM", "REASON", "R82"), health=HF.ml_supplier(e, "D1"))
        return pending, o, r
    def ids(self, o):
        fw, ml = o["fw"], o["ml"]; b = ml.bindings[0]
        return (fw.delivered_feature_hash, fw.entry.published_projection_bits, fw.entry.canonical_transition_ref, b.entry.published_projection_bits, b.entry.canonical_transition_ref)

    def test_1_one_row_three_routes_on_the_original_world_with_exact_outcome_identities_and_ancestry(self):
        w = self.build(); ids = self.ids(w.out); self.assertEqual((ids[1], ids[3]), (ORACLE, ORACLE))                    # FW return and ML (deliver_ml) carry the oracle bits of the SAME row
        self.assertEqual(ids[2], ids[4])                                                                                   # the same canonical transition for both consumers
        pending, o, r = self.mlpath(w, "q"); self.assertEqual((pending, r.blockers, r.usable_for_simulation, r.qualified), ("RESOLUTION_BEFORE_SETTLEMENT", (), True, False))        # MLConsumerPath on the Gateway window of the same row
        self.assertEqual(o.entry.published_projection_bits, ORACLE)
        hx = lambda v: v.hex() if isinstance(v, bytes) else v; fwid = "fw:" + hx(ids[0]); row = "row:" + hx(w.rowhash)
        standalone = rec(nodes=("S", row), edges=(E(row, "S"),)); self.assertEqual(CL.derive(standalone).verdict, "PASS")            # ML standalone: ancestry is the row alone, derived from the node/edge set
        direct = rec(nodes=("S", row, fwid), edges=(E(row, "S"), E(fwid, "S", "FW_PREDICTIVE_EDGE")), ml_fw_augmented_ancestry_present=True, fw_taint_present=True, fw_taint_source_ids=(fwid,), admission_input_verdict="FAIL_CLOSED")
        trans = rec(nodes=("S", row, "A", fwid), edges=(E(row, "S"), E("A", "S"), E(fwid, "A", "FW_PREDICTIVE_EDGE")), ml_fw_augmented_ancestry_present=True, fw_taint_present=True, fw_taint_source_ids=(fwid,), admission_input_verdict="FAIL_CLOSED")
        for r_ in (direct, trans): self.assertEqual(CL.derive(r_).verdict, "FAIL_CLOSED"); self.assertIn("ML_FW_AUGMENTED_ANCESTRY_DECLARED", CL.derive(r_).reasons)           # augmented (direct or via one intermediate) is NOT a clean standalone claim
        undeclared = rec(nodes=("S", row, fwid), edges=(E(row, "S"), E(fwid, "S", "FW_PREDICTIVE_EDGE"))); self.assertIn("FW_PREDICTIVE_ANCESTRY_UNDECLARED_AS_AUGMENTED", CL.derive(undeclared).reasons)   # route isolation: an undeclared FW edge is a contradiction, not a standalone PASS
        self.assertEqual(CL.derive(standalone).verdict, "PASS")                                                            # the FW outcome id never entered the standalone closure

    def test_2_full_reopen_from_copied_stores_saved_decisions_replay_identically_and_new_decisions_are_the_same_row_but_new_identities(self):
        w = self.build(); ids = self.ids(w.out); orig = (dig(w.a.rig.store._i._d), dig(w.a.raws["B"]._d), dig(w.c._j._s._i._d))
        n = RO.reopen(w, self.img_out, type(self)); self.assertFalse(hasattr(n, "obs") or hasattr(n, "acc"))                  # no setUp, no retained admission/acceptor object on the new side
        self.assertEqual(n.o["B"][2].status, "RECOVERED_PUBLISHED_SIMULATION")
        old = n.consume("B", "a", 0, pending=False); self.assertEqual(self.ids(old), ids)                                  # SAVED decisions: byte-identical identities, no recompute needed
        new = n.consume("B", "z", 0); nid = self.ids(new); self.assertEqual((nid[1], nid[3]), (ORACLE, ORACLE)); self.assertEqual((nid[2], nid[4]), (ids[2], ids[4]))   # NEW decisions: oracle bits, same canonical transition (same row) ...
        self.assertNotEqual(nid[0], ids[0])                                                                                 # ... but a NEW delivered identity (a different window)
        pending, o, r = self.mlpath(n, "q"); self.assertEqual((pending, r.blockers, r.usable_for_simulation), ("RESOLUTION_BEFORE_SETTLEMENT", (), True)); self.assertEqual(o.entry.published_projection_bits, ORACLE)      # MLConsumerPath on the REOPENED gateway
        self.assertEqual((dig(w.a.rig.store._i._d), dig(w.a.raws["B"]._d), dig(w.c._j._s._i._d)), orig)                   # the originals were not touched by the reopen
        self.assertNotEqual(dig(n.a.raws["B"]._d), orig[1])                                                                 # the copy gained the NEW decisions only

    def test_3_cuts_at_commits_rows_published_and_outcomes_each_reopen_to_exactly_what_was_committed(self):
        w = self.build(); ids = self.ids(w.out)
        for name, img, saved in (("rows", self.img_rows, 0), ("pub", self.img_pub, 0), ("out", self.img_out, 2)):
            n = RO.reopen(w, img, type(self)); self.assertEqual(len(n.a.raws["B"]._d) >= saved, True, name)
            n.wire("B"); self.assertEqual(n.o["B"][1].gateway.final_store.recover(), saved, name)                            # the number of recovered saved decisions equals what was committed at the cut
        n = RO.reopen(w, self.img_pub, type(self)); new = n.consume("B", "z", 0); self.assertEqual(self.ids(new)[1], ORACLE)  # published but undecided: a NEW decision is made, not a replay
        n = RO.reopen(w, self.img_rows, type(self)); new = n.consume("B", "z", 0); self.assertEqual({k: (type(v).__name__, getattr(v, "code", None)) for k, v in new.items()}, self.ROWS_ONLY)      # rows committed but not published: the observed refusal is pinned (not delivered)
        self.assertFalse(new["ml"].included); self.assertEqual(n.o["B"][1].gateway.final_store.recover(), 2)          # the two NEW decisions (denials) were durably recorded on the copy
    ROWS_ONLY = {'fw': ('Refusal', 'NON_DELIVERY'), 'ml': ('MLRow', None)}          # OBSERVED: FW refused; the ML window returns a row that EXCLUDES (asserted below)

    def test_4_missing_and_corrupt_headers_and_bodies_are_detected_or_reported_exactly_and_an_old_prefix_needs_an_independent_witness(self):
        w = self.build(); ns = w.c._j._ns; ck = sorted(k for k in self.img_out[2] if "/journal/%s/" % ns in k); typed = lambda e: (type(e).__name__, getattr(e, "code", None))
        def reopen_with(mut):
            img = copy.deepcopy(self.img_out); mut(img)
            try: return RO.reopen(w, img, type(self)), None
            except Exception as e: return None, e
        def corrupt(i, which, k, tail=b"zz"): d, e = i[which][k]; i[which][k] = (d[:-2] + tail, e)
        n, e = reopen_with(lambda i: i[2].pop("SIMULATION/head/rv")); self.assertIsNone(e)                                  # a MISSING Core head is NOT detected on reopen ...
        self.assertEqual(self.ids(n.consume("B", "a", 0, pending=False)), self.ids(w.out))                                  # ... and the SAVED decisions still replay (stored outcomes are not re-checked against the lost Core): REPORTED
        new = n.consume("B", "y", 0); self.assertEqual(type(new["fw"]).__name__, "Refusal"); self.assertEqual(new["fw"].code, "NON_DELIVERY")                  # but a NEW FW decision fails closed (no health/ancestry in the empty Core)
        n, e = reopen_with(lambda i: i[2].__setitem__("SIMULATION/head/rv", (b"{bad", i[2]["SIMULATION/head/rv"][1]))); self.assertIsInstance(e, IntegrityFailure); self.assertIn("malformed HEAD doc", str(e))
        n, e = reopen_with(lambda i: corrupt(i, 2, ck[-1])); self.assertIsInstance(e, IntegrityFailure); self.assertIn("malformed persisted record", str(e)); self.assertIsNotNone(e.__cause__)             # R82 normalization: typed, cause kept
        n, e = reopen_with(lambda i: i[2].pop(ck[1])); self.assertIsInstance(e, IntegrityFailure); self.assertIn("HEAD references missing record", str(e))
        n, e = reopen_with(lambda i: i[0].pop("SIMULATION/head/XAUUSD/H4/base7")); self.assertEqual(e.code, "COMPOSITION_RECOVERY_NO_ACCEPTED_RECORD:NO_ACCEPTED_RECORD")                              # missing feature head: typed refusal
        n, e = reopen_with(lambda i: i[0].__setitem__("SIMULATION/head/XAUUSD/H4/base7", (b"{bad", i[0]["SIMULATION/head/XAUUSD/H4/base7"][1]))); self.assertIsInstance(e, IntegrityFailure)
        fk0 = sorted(self.img_out[1])[0]; n, e = reopen_with(lambda i: corrupt(i, 1, fk0)); self.assertIsInstance(e, IntegrityFailure); self.assertIsNotNone(e.__cause__)        # R83: the R82 REPORTED GAP is closed: the outcome record body is now a TYPED IntegrityFailure with the cause kept
        n, e = reopen_with(lambda i: i[1].pop(sorted(k for k in i[1] if "final-resolution/id/" in k)[0])); self.assertIsInstance(e, IntegrityFailure)                                              # one decision's identity record removed: typed
        # old prefix: a CONSISTENT earlier image reopens cleanly; only an independent witness (the original's size / head) shows it is old
        n = RO.reopen(w, self.img_pub, type(self)); self.assertEqual(n.o["B"][1].gateway.final_store.recover(), 0)           # clean, no error, zero decisions: indistinguishable from "nothing was decided yet"
        witness = len(w.a.raws["B"]._d); self.assertGreater(witness, len(n.a.raws["B"]._d)); self.assertEqual(witness - len(n.a.raws["B"]._d), 10)   # WITH the independent witness the missing tail is visible (10 outcome records)
        self.assertEqual(typed(Refusal("x", code="C")), ("Refusal", "C"))

for _n in [n for n in dir(Full) if n.startswith("test_") and not n.startswith(("test_1_one_row", "test_2_full", "test_3_cuts", "test_4_missing"))]: setattr(Full, _n, None)
