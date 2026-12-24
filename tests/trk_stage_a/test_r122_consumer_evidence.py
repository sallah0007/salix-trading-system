"""R122 L8 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production approver appointed): the ledger credits only recipient-side evidence produced by the ACTUAL Composition.deliver / deliver_ml results through the route."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from .test_r109_ledger import pk
from . import test_r83_strict_route as S
from .r83_world import RouteWorld
from .test_r115_ledger import cr
P = "SIM_DAILY_"
import os, tempfile
from . import test_r107_daily_package as TP
_N = [0]
def legit(value, sides=("FW", "ML")):
    """a daily package whose H1_LAST is `value` (the H1 close of the last bar)"""
    s = TP.six(); t, v, a = s["H1"].bars[-1]; s["H1"].bars = s["H1"].bars[:-1] + ((t, value, a),)
    return D.build(s, TP.FEATS, TP.cutoff_of(s), manifest={x: {"required": ["H1_LAST"], "optional": []} for x in sides})
def world(side_kinds=("FW", "ML")):
    w = RouteWorld(); w.setUp(); WORLD[0] = w; r, rows = w.go_route((("P1", 110.0, 3.0, 8, 20),)); _N[0] += 1; rid = "REC-%d" % _N[0]; rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "recipient.db"), rid, wires=WIRES)
    ids = ("H1_LAST",); install(r, rec); return w, r, rows, rec, ids
def install(r, rec):
    """wrap the route's deliver port (issue, actual call, RAW observation) and give it the recipient's `leg_committed` port (R124: the stages follow the route's own commit)"""
    stored = r.ports["stored_outcome"]; rq = lambda kind: ("fw-" if kind == "FW" else "ml-") + "a"
    r.ports["deliver"] = rec.wrap_deliver(r.ports["deliver"], stored, rq); r.ports["leg_committed"] = rec.leg_committed_port(stored, rq)
def new_recipient():
    _N[0] += 1; return CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "recipient.db"), "REC-%d" % _N[0], wires=WIRES)
def ident(w):
    """the identity of the owning result the recipient ASKED for: the world's registry facts for route B (wire feature id, feature version, instrument), not read from any delivered result"""
    from . import test_r53_row_route_delivery as RR
    return {"feature_id": RR.FB.hex(), "feature_version": w.o["B"][0].feature_version, "instrument_id": RR.I.hex(), "timeframe_id": RR.I.hex()}
def freeze(rec, kind, pkg, ids=("H1_LAST",), identity=None): rec.freeze(("fw-" if kind == "FW" else "ml-") + "a", kind, ids, "v1", "15m", "D1", pkg, {"H1_LAST": "acc"}, entry_identity=identity or ident(WORLD[0]))
WORLD = [None]
MN1_WIRE = {"feature_id": "ff" * 16, "feature_version": "1", "instrument_id": "00" * 16, "timeframe_id": "ee" * 16}
WIRES = lambda v: {"H1_LAST": ident(WORLD[0]), "MN1_LAST": MN1_WIRE}.get(v)
class Evidence(unittest.TestCase):
    def test_1_paired_delivery_records_recipient_evidence_and_fw_use_is_withheld_with_the_exact_missing_source(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); pkg = legit(float(v)); freeze(rec, "FW", pkg); freeze(rec, "ML", pkg); o = r.use(d, v, 0, h, snapshot=sn, kinds=("FW", "ML"), operation="o1")
        fw = [x["stage"] for x in rec.records() if x["kind"] == "FW"]; ml = [x["stage"] for x in rec.records() if x["kind"] == "ML"]
        self.assertEqual((fw, ml), (["acknowledged", "dispatched", "received"], ["acknowledged", "dispatched", "received", "used"]))
        self.assertIn(["FW", "fw-a", CE.MISSING_FW_USE], [list(m) for m in rec.missing]); self.assertNotIn("used", fw)
class Observe(unittest.TestCase):
    def test_1b_an_object_that_is_not_the_stored_outcome_is_not_observed(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); pkg = legit(float(v)); freeze(rec, "ML", pkg); rec.freeze("ml-b", "ML", ids, "v1", "15m", "D1", pkg, {"H1_LAST": "acc"}, entry_identity=ident(WORLD[0])); o = r.use(d, v, 0, h, snapshot=sn, kinds=("FW", "ML"), operation="o2"); before = rec.records(); self.assertTrue(rec.issue("ML", "ml-b"))      # R124: an alias is observed only if it was issued
        self.assertEqual(rec.observe("ML", "ml-b", o["ML"], None), (), "no stored outcome"); self.assertEqual(rec.observe("ML", "ml-b", o["ML"], o["FW"]), (), "another consumer's stored outcome")
        self.assertEqual(rec.records(), before); self.assertEqual([m for m in rec.missing if m[1] == "ml-b"], [("ML", "ml-b", CE.MISSING_ML_ROW)] * 2)
class Credit(unittest.TestCase):
    def run_side(self, kind, snapshot_ok=True):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); pkg = legit(float(v), (kind,)); rq = ("fw-" if kind == "FW" else "ml-") + "a"; freeze(rec, kind, pkg)      # FROZEN before the delivery
        r.use(d, v, 0, h, snapshot=sn, kinds=(kind,), operation="o-" + kind)
        L = CE.new_ledger(pkg, *rec.ref); L.request(kind, rq, list(ids), effective_version="v1", schedule="15m", dispatch_id="D1"); return w, r, rec, L, rq, ids, pkg
    def test_2_ml_row_is_credited_independently_through_all_four_stages_from_recipient_evidence(self):
        w, r, rec, L, rq, ids, pkg = self.run_side("ML"); self.assertEqual(CE.sync(L, rec, rq, ids), ("dispatched", "acknowledged", "received", "used"))
        self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 3); b = L.export_bound()
    def test_3_fw_binding_is_credited_through_received_and_used_is_withheld_not_inferred(self):
        w, r, rec, L, rq, ids, pkg = self.run_side("FW"); self.assertEqual(CE.sync(L, rec, rq, ids), ("dispatched", "acknowledged", "received")); a = L.account(rq)
        self.assertIsNone(a["used"]); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 2); self.assertIn(["FW", rq, CE.MISSING_FW_USE], [list(m) for m in rec.missing])
    def test_4_a_ledger_cannot_credit_what_the_recipient_never_recorded_no_self_approval(self):
        w, r, rec, L, rq, ids, pkg = self.run_side("ML"); rec2 = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "empty.db"), "EMPTY-%d" % _N[0], wires=WIRES); L2 = CE.new_ledger(pkg, *rec2.ref); L2.request("ML", rq, list(ids), effective_version="v1", schedule="15m", dispatch_id="D1")
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "ML", "cutoff": L2.pkg["cutoff"]}; L2.evidence(rq, "dispatched", list(ids), binding=dict(want))
        c = cr(L2.evidence, rq, "acknowledged", list(ids), binding=dict(want), receipt_ref="RCPT-forged"); self.assertEqual(c, P + "CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD", c); self.assertEqual(L2._counts(rq)["INDEPENDENTLY_VERIFIED"], 0)
    def test_5_another_requests_recipient_record_or_other_ids_do_not_credit(self):
        w, r, rec, L, rq, ids, pkg = self.run_side("ML"); rec_r = rec.read(rq, "acknowledged"); L.evidence(rq, "dispatched", list(ids), binding={"dispatch_id": "D1", "effective_version": "v1", "side": "ML", "cutoff": L.pkg["cutoff"]})
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "ML", "cutoff": L.pkg["cutoff"]}
        c = cr(L.evidence, rq, "acknowledged", list(ids), binding=dict(want), receipt_ref=rec_r["ref"][:-1] + ("1" if rec_r["ref"][-1] == "0" else "0")); self.assertEqual(c, P + "CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD", c)
        self.assertEqual(CE.sync(L, rec, rq, ids), ("dispatched", "acknowledged", "received", "used"))
    def test_6_withdrawing_the_recipient_record_removes_current_credit(self):
        w, r, rec, L, rq, ids, pkg = self.run_side("ML"); CE.sync(L, rec, rq, ids); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 3)
        import sqlite3; c = sqlite3.connect(rec.path); c.execute("DELETE FROM kv WHERE key LIKE ?", (rec.rid + "/obs/%",)); c.commit(); c.close(); self.assertEqual(L._counts(rq)["INDEPENDENTLY_VERIFIED"], 0)
    def test_7_cold_replay_with_a_fresh_ledger_keeps_the_independent_credit_and_a_missing_recipient_record_withholds_it(self):
        w, r, rec, L, rq, ids, pkg = self.run_side("ML"); CE.sync(L, rec, rq, ids); b = L.export_bound(); r2 = CE.cold_replay(pkg, b, *rec.ref)
        self.assertEqual(r2._counts(rq)["INDEPENDENTLY_VERIFIED"], 3, "cold replay re-proves every stage against the separately held recipient evidence")
        import sqlite3, shutil; shutil.copyfile(rec.path, rec.path + ".saved"); c0 = sqlite3.connect(rec.path); c0.execute("DELETE FROM kv WHERE key LIKE ?", (rec.rid + "/obs/%",)); c0.commit(); c0.close(); c = cr(CE.cold_replay, pkg, b, *rec.ref); self.assertIn("SIM_DAILY_CONSUMER_", c or "")
