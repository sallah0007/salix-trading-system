"""R124 S1-2/S1-3 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no production approver). TB74 reproductions on 7d5bff39:
(2) a recipient request frozen for ONE MN1_LAST (latest MN1 close 113) was credited 2 FW / 3 ML by the delivery of the actual H1 result whose value is also 113, and an alias 'never-sent' frozen before or after the delivery was credited by `observe`: the price was the only link. The frozen request now also names the owning result it expects (feature, version, instrument, timeframe), the request must have been ISSUED (recorded before the dispatch), and the owning result must carry that identity.
(3) with `T.swap(r, row_id='OTHER-ROW')` the strict route held SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD but ML still had three verified stages including `used`; with the receipt port forced False (SIM_LEG_DURABLE_RECEIPT_MISSING_HELD) FW kept 2 and ML 3, because `observe` wrote the stages inside the delivery, before the route's own decision. Observations are now RAW and provisional; each stage is derived by `commit` only after the route committed that leg."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from . import test_r107_daily_package as TP
from . import test_r83_strict_route as S
from . import test_r122_consumer_evidence as CEV
from .test_r123_consumer_value import attempt
from .test_r122_consumer_evidence import world, legit, freeze, ident
RQ = {"FW": "fw-a", "ML": "ml-a"}
def mn1(side, close=113.0):
    s = TP.six(); t, v, a = s["MN1"].bars[-1]; s["MN1"].bars = s["MN1"].bars[:-1] + ((t, close, a),)
    return D.build(s, [D.Feature("MN1_LAST", "1", "MN1", 1, "last")], TP.cutoff_of(s), manifest={side: {"required": ["MN1_LAST"], "optional": []}})
from .test_r122_consumer_evidence import MN1_WIRE as MN1_ID
def credited(N, rq): return N._counts(rq)["INDEPENDENTLY_VERIFIED"]
class Identity(unittest.TestCase):
    def test_1_a_frozen_mn1_request_is_not_credited_by_the_delivery_of_the_h1_result_with_the_same_price(self):
        for side, rq in RQ.items():
            w, r, rows, rec, ids = world(); d, v, h = rows[0]; self.assertEqual(float(v), 113.0); pkg = mn1(side)
            rec.freeze(rq, side, ("MN1_LAST",), "v1", "15m", "D1", pkg, {"MN1_LAST": "acc"}, entry_identity=MN1_ID); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x")
            N, done = attempt(pkg, rec, side, rq, ("MN1_LAST",)); self.assertEqual((credited(N, rq), rec.records()), (0, ()), (side, done)); self.assertIn(CE.MISSING_IDENTITY + ":MN1_LAST", [m[2] for m in rec.missing])
    def test_2_the_same_request_with_the_h1_identity_it_really_got_is_credited_so_the_control_can_fail(self):
        for side, rq, want in (("FW", "fw-a", 2), ("ML", "ml-a", 3)):
            w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), (side,)); freeze(rec, side, pkg); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x")
            N, done = attempt(pkg, rec, side, rq, ids); self.assertEqual(credited(N, rq), want, (side, done))
    def test_3_every_identity_field_changed_alone_removes_the_credit(self):
        for k in CE.ENTRY_IDENTITY_KEYS:
            w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), ("ML",)); bad = dict(ident(w)); bad[k] = bad[k] + "0"
            with self.assertRaises(Refusal) as cm: rec.freeze("ml-a", "ML", ids, "v1", "15m", "D1", pkg, {"H1_LAST": "acc"}, entry_identity=bad)
            self.assertIn("ENTRY_IDENTITY_NOT_THE_APPROVED_WIRE_HELD", cm.exception.code); rec._wires = lambda v: bad      # R125: the mapping itself is wrong (a lying registry): the use-time identity compare must still remove the credit
            rec.freeze("ml-a", "ML", ids, "v1", "15m", "D1", pkg, {"H1_LAST": "acc"}, entry_identity=bad); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x")
            N, done = attempt(pkg, rec, "ML", "ml-a", ids); self.assertEqual(credited(N, "ml-a"), 0, k)
    def test_4_a_request_frozen_without_the_owning_result_identity_is_held(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]
        with self.assertRaises(Refusal) as cm: rec.freeze("ml-a", "ML", ids, "v1", "15m", "D1", legit(float(v), ("ML",)), {"H1_LAST": "acc"})
        self.assertEqual(cm.exception.code, "SIM_CONSUMER_EVIDENCE_FROZEN_REQUEST_ENTRY_IDENTITY_MISSING_HELD")
class Alias(unittest.TestCase):
    def test_5_an_alias_that_was_never_dispatched_is_not_credited_whether_frozen_before_or_after_the_delivery(self):
        for side, rq, want in (("FW", "fw-a", 2), ("ML", "ml-a", 3)):
            for when in ("before", "after"):
                w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), (side,)); freeze(rec, side, pkg)
                if when == "before": rec.freeze("never-sent", side, ids, "v1", "15m", "D1", pkg, {"H1_LAST": "acc"}, entry_identity=ident(w))
                o = r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x")
                if when == "after": rec.freeze("never-sent", side, ids, "v1", "15m", "D1", pkg, {"H1_LAST": "acc"}, entry_identity=ident(w))
                self.assertEqual(rec.observe(side, "never-sent", o[side], r.ports["stored_outcome"](side)), ()); self.assertEqual(rec.commit(side, "never-sent", r.ports["stored_outcome"](side)), ())
                N, done = attempt(pkg, rec, side, "never-sent", ids)
                self.assertEqual(credited(N, "never-sent"), 0, (side, when)); self.assertIn(CE.MISSING_ISSUED, [m[2] for m in rec.missing]); N2, d2 = attempt(pkg, rec, side, RQ[side], ids); self.assertEqual(credited(N2, RQ[side]), want, (side, when, "the genuine request is unaffected"))
def armed_world(order="after"):
    """the R106 receiver world (`armed(require_expected_delivery=True)`) with the recipient wrapper installed before or after `T.swap`"""
    from .test_r106_receiver import armed, swap
    w, r, (d, v, h) = armed(require_expected_delivery=True); CEV.WORLD[0] = w; rec = CEV.new_recipient()
    if order == "before": CEV.install(r, rec); swap(r, row_id="OTHER-ROW")
    else: swap(r, row_id="OTHER-ROW"); CEV.install(r, rec)
    return w, r, (d, v, h), rec
class Commit(unittest.TestCase):
    def test_6_a_refused_strict_route_leaves_raw_observations_but_no_stage_and_no_credit(self):
        for order in ("before", "after"):
            w, r, (d, v, h), rec = armed_world(order); ids = ("H1_LAST",); pkg = legit(float(v)); freeze(rec, "FW", pkg); freeze(rec, "ML", pkg)
            with self.assertRaises(Refusal) as cm: r.use(d, v, 0, h, snapshot=S.snap(w), kinds=("FW", "ML"), operation="x")
            self.assertTrue(cm.exception.code.startswith("SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD"), (order, cm.exception.code))
            self.assertEqual([x["kind"] for x in rec.records() if x["kind"] == "ML"], [], order)      # the ML stages (incl. used) never exist after the route refused its row
            self.assertTrue(rec.raw_of("ml-a"), "the raw observation of what was actually returned is preserved")
            N, done = attempt(pkg, rec, "ML", "ml-a", ids); self.assertEqual(credited(N, "ml-a"), 0, order)
    def test_7_a_missing_durable_receipt_gives_no_credit_and_a_later_commit_gives_it(self):
        for side, want in (("FW", 2), ("ML", 3)):
            w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), (side,)); freeze(rec, side, pkg); real = r.ports["receipt"]; r.ports["receipt"] = lambda *a: False
            with self.assertRaises(Refusal) as cm: r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x")
            self.assertEqual(cm.exception.code, "SIM_LEG_DURABLE_RECEIPT_MISSING_HELD"); self.assertEqual(rec.records(), ()); N, done = attempt(pkg, rec, side, RQ[side], ids); self.assertEqual(credited(N, RQ[side]), 0)
            r.ports["receipt"] = real; r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x"); N, done = attempt(pkg, rec, side, RQ[side], ids); self.assertEqual(credited(N, RQ[side]), want, "the retry commits the leg and only then the stages exist")
    def test_8_an_independent_sibling_committed_before_the_other_side_failed_keeps_its_stages(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v)); freeze(rec, "FW", pkg); freeze(rec, "ML", pkg); real = r.ports["receipt"]; r.ports["receipt"] = lambda k, *a: real(k, *a) if k == "FW" else False
        with self.assertRaises(Refusal): r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("FW", "ML"), operation="x")
        self.assertEqual({x["kind"] for x in rec.records()}, {"FW"}); N, done = attempt(pkg, rec, "FW", "fw-a", ids); self.assertEqual(credited(N, "fw-a"), 2)
        N, done = attempt(pkg, rec, "ML", "ml-a", ids); self.assertEqual(credited(N, "ml-a"), 0)
    def test_9_a_replay_of_a_committed_operation_is_idempotent_and_a_stage_is_chained_to_its_predecessor(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), ("ML",)); freeze(rec, "ML", pkg)
        r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x"); first = rec.records(); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x"); self.assertEqual(rec.records(), first)
        st = {x["stage"]: x for x in first}; self.assertEqual([x["stage"] for x in sorted(first, key=lambda z: ["dispatched", "acknowledged", "received", "used"].index(z["stage"]))], ["dispatched", "acknowledged", "received", "used"])
        self.assertEqual(len({x["pred"] for x in first}), 4, "each stage names a different predecessor")
if __name__ == "__main__": unittest.main()
