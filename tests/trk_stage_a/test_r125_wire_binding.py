"""R125 S1 (5) (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no production authority invented). TB74 reproductions on ae8b4b5f: (a) an MN1_LAST request frozen with the H1 identity `ident(w)` earned FW 2 / ML 3 from a same-price H1 route; (b) worlds that differ in version / cadence / dispatch (v1 15m D1 versus v2 60m never-sent) earned identical receipt refs and counts. Now the approved variable-to-wire mapping is independent of the recipient (a refusal at the freeze), the receipt ref binds the whole frozen request digest, and the delivery verifier compares the frozen dispatch, version, schedule and grants."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from . import test_r83_strict_route as S
from .test_r122_consumer_evidence import world, legit, freeze, ident, MN1_WIRE
from .test_r123_consumer_value import attempt
from .test_r124_consumer_binding import mn1
def credited(N, rq): return N._counts(rq)["INDEPENDENTLY_VERIFIED"]
class Mapping(unittest.TestCase):
    def test_1_mn1_frozen_with_the_h1_identity_is_refused_at_the_freeze_and_the_correct_wire_still_holds_without_a_route(self):
        for side, rq in (("FW", "fw-a"), ("ML", "ml-a")):
            w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = mn1(side)
            with self.assertRaises(Refusal) as cm: rec.freeze(rq, side, ("MN1_LAST",), "v1", "15m", "D1", pkg, {"MN1_LAST": "acc"}, entry_identity=ident(w))
            self.assertIn("ENTRY_IDENTITY_NOT_THE_APPROVED_WIRE_HELD", cm.exception.code)
            rec.freeze(rq, side, ("MN1_LAST",), "v1", "15m", "D1", pkg, {"MN1_LAST": "acc"}, entry_identity=MN1_WIRE); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x")
            N, done = attempt(pkg, rec, side, rq, ("MN1_LAST",)); self.assertEqual(credited(N, rq), 0, (side, done))
    def test_2_a_recipient_without_an_approved_mapping_cannot_freeze(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; rec._wires = None
        with self.assertRaises(Refusal) as cm: freeze(rec, "ML", legit(float(v), ("ML",)))
        self.assertIn("VARIABLE_WIRE_MAPPING_NOT_SUPPLIED_HELD", cm.exception.code)
class Request(unittest.TestCase):
    def run_world(self, version, schedule, dispatch, ledger_args):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), ("ML",))
        rec.freeze("ml-a", "ML", ids, version, schedule, dispatch, pkg, {"H1_LAST": "acc"}, entry_identity=ident(w)); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x")
        N = CE.new_ledger(pkg, *rec.ref); N.request("ML", "ml-a", list(ids), effective_version=ledger_args[0], schedule=ledger_args[1], dispatch_id=ledger_args[2])
        try: CE.sync(N, rec, "ml-a", ids)
        except Refusal: pass
        return N, rec
    def test_3_the_ledger_request_must_be_the_one_frozen_and_credit_follows_the_frozen_request(self):
        N, rec = self.run_world("v1", "15m", "D1", ("v1", "15m", "D1")); self.assertEqual(credited(N, "ml-a"), 3)
        for args in (("v2", "15m", "D1"), ("v1", "60m", "D1"), ("v1", "15m", "never-sent"), ("v1", "Stream B", "D1")):
            N, rec = self.run_world("v1", "15m", "D1", args); self.assertEqual(credited(N, "ml-a"), 0, args)
    def test_4_worlds_with_different_frozen_requests_have_different_receipt_refs(self):
        refs = []
        for ver, sch, dis in (("v1", "15m", "D1"), ("v2", "60m", "never-sent"), ("v1", "Stream B", "D1")):
            N, rec = self.run_world(ver, sch, dis, (ver, sch, dis)); refs.append(rec.read("ml-a", "used")["ref"])
        self.assertEqual(len(set(refs)), 3, refs)
if __name__ == "__main__": unittest.main()
