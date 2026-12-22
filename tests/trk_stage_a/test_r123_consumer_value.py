"""R123 S2 (L8; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no production approver appointed). TB74 reproduction on R122 (3.12 and 3.13): the SAME recipient records were credited for packages whose H1_LAST differed (102 and 109: shifts 0,7,0); the authority regenerated what it expected from the CHALLENGED package. Now: the request is frozen before delivery with the package digest and the value, the owning result must CARRY that value, and a different package is refused even if internally consistent; the verifiers hold plain data and a fresh process replays them."""
import json, os, pickle, sqlite3, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from . import test_r107_daily_package as TP
from . import test_r83_strict_route as S
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import world, legit, freeze
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def attempt(pkg, rec, side, rq, ids):
    N = CE.new_ledger(pkg, *rec.ref); N.request(side, rq, list(ids), effective_version="v1", schedule="15m", dispatch_id="D1")
    try: done = CE.sync(N, rec, rq, ids)
    except Refusal as e: done = e.code
    return N, done
class Values(unittest.TestCase):
    def test_1_shifted_packages_are_not_credited_by_the_same_records_for_both_sides(self):
        for side in ("FW", "ML"):
            w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side(side); base = float([x["value"] for x in pkg["features"] if x["variable_definition_id"] == "H1_LAST"][0]); want = 2 if side == "FW" else 3
            for shift in (0, 7, 0):
                p = legit(base + shift, (side,)); N, done = attempt(p, rec, side, rq, ids); got = N._counts(rq)["INDEPENDENTLY_VERIFIED"]
                self.assertEqual(got, want if shift == 0 else 0, (side, shift, done)); R = CE.cold_replay(p, N.export_bound(), *rec.ref) if shift == 0 else None
                if R is not None: self.assertEqual(R._counts(rq)["INDEPENDENTLY_VERIFIED"], want)
    def test_2_the_102_the_manager_assumed_is_not_true_when_the_owning_result_carries_another_value(self):
        w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side("ML"); N, done = attempt(legit(102.0, ("ML",)), rec, "ML", rq, ids); self.assertEqual(N._counts(rq)["INDEPENDENTLY_VERIFIED"], 0, done)
    def test_3_an_altered_but_internally_consistent_package_is_refused(self):
        w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side("ML"); base = float([x["value"] for x in pkg["features"] if x["variable_definition_id"] == "H1_LAST"][0])
        s = TP.six(); t, v, a = s["H1"].bars[-1]; s["H1"].bars = s["H1"].bars[:-1] + ((t, base, a),); s["MN1"].bars = tuple((t_, v_ + 1.0, a_) for t_, v_, a_ in s["MN1"].bars)      # H1_LAST is IDENTICAL; another stream differs, so the package digest and snapshots differ
        p = D.build(s, TP.FEATS, TP.cutoff_of(s), manifest={"ML": {"required": ["H1_LAST"], "optional": []}}); self.assertEqual([x["value"] for x in p["features"] if x["variable_definition_id"] == "H1_LAST"][0], base); N, done = attempt(p, rec, "ML", rq, ids)
        self.assertEqual(N._counts(rq)["INDEPENDENTLY_VERIFIED"], 0, done)
class Frozen(unittest.TestCase):
    def test_4_a_request_frozen_after_the_delivery_or_never_is_not_observed(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); r.use(d, v, 0, h, snapshot=sn, kinds=("ML",), operation="late"); self.assertEqual(rec.records(), ())
        self.assertIn(["ML", "ml-a", CE.MISSING_FROZEN], [list(m) for m in rec.missing]); freeze(rec, "ML", legit(float(v), ("ML",))); self.assertEqual(rec.records(), (), "freezing AFTER the delivery does not back-fill an observation")
    def test_5_a_frozen_value_the_owning_result_does_not_carry_or_an_absent_mapping_gets_no_credit(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); rec.freeze("ml-a", "ML", ids, "v1", "15m", "D1", legit(102.0, ("ML",)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(CEV.WORLD[0])); r.use(d, v, 0, h, snapshot=sn, kinds=("ML",), operation="m1")
        self.assertEqual(rec.records(), ()); self.assertTrue(any("VALUE_DIFFERS" in m[2] for m in rec.missing))
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); rec.freeze("ml-a", "ML", ids, "v1", "15m", "D1", legit(float(v), ("ML",)), {"H1_LAST": "no-such-projection"}, entry_identity=CEV.ident(CEV.WORLD[0])); r.use(d, v, 0, h, snapshot=sn, kinds=("ML",), operation="m2")
        self.assertEqual(rec.records(), ()); self.assertTrue(any(m[2].startswith(CE.MISSING_VALUE) for m in rec.missing))
    def test_6_a_legitimate_partial_survives_one_side_credited_and_the_other_withheld(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; sn = S.snap(w, 28); good = legit(float(v)); bad = legit(float(v) + 7)
        rec.freeze("fw-a", "FW", ids, "v1", "15m", "D1", good, {"H1_LAST": "acc"}, entry_identity=CEV.ident(CEV.WORLD[0])); rec.freeze("ml-a", "ML", ids, "v1", "15m", "D1", bad, {"H1_LAST": "acc"}, entry_identity=CEV.ident(CEV.WORLD[0])); r.use(d, v, 0, h, snapshot=sn, kinds=("FW", "ML"), operation="p1")
        self.assertEqual(sorted({x["kind"] for x in rec.records()}), ["FW"]); N, done = attempt(good, rec, "FW", "fw-a", ids); self.assertEqual(N._counts("fw-a")["INDEPENDENTLY_VERIFIED"], 2)
        N2, done2 = attempt(bad, rec, "ML", "ml-a", ids); self.assertEqual(N2._counts("ml-a")["INDEPENDENTLY_VERIFIED"], 0, done2)
class Process(unittest.TestCase):
    def child(self, rec, side, rq, value, bound):
        f = os.path.join(tempfile.mkdtemp(), "b.pickle"); pickle.dump(bound, open(f, "wb"))
        p = subprocess.run([sys.executable, "-B", "-m", "tests.trk_stage_a.r123_consumer_child", rec.path, rec.rid, side, rq, repr(value), f], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, timeout=300)
        return json.loads(p.stdout.strip().splitlines()[-1])
    def test_7_a_fresh_process_replays_the_credit_from_the_durable_recipient_store_and_refuses_another_package(self):
        for side, want in (("FW", 2), ("ML", 3)):
            w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side(side); base = float([x["value"] for x in pkg["features"] if x["variable_definition_id"] == "H1_LAST"][0]); CE.sync(L, rec, rq, ids); b = L.export_bound()
            ok = self.child(rec, side, rq, base, b); self.assertEqual((ok["ok"], ok["n"], ok["registry_in_module"]), (True, want, False), side)
            bad = self.child(rec, side, rq, base + 7, b); self.assertFalse(bad["ok"], (side, bad))
    def test_8_the_reader_is_read_only_and_the_module_holds_no_process_registry(self):
        w, r, rec, L, rq, ids, pkg = CEV.Credit().run_side("ML"); rd = CE.RecipientReader(rec.path, rec.rid)
        with self.assertRaises(sqlite3.OperationalError): c = rd._c(); c.execute("DELETE FROM kv"); c.close()
        self.assertFalse(hasattr(CE, "_REG")); self.assertEqual(rd.records(), rec.records())
    def test_9_a_request_frozen_for_one_side_is_not_observed_as_the_other_side(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; rec.freeze("ml-a", "ML", ids, "v1", "15m", "D1", legit(float(v), ("ML",)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(CEV.WORLD[0]))
        self.assertEqual(rec.observe("FW", "ml-a", object(), None), ()); self.assertIn(["FW", "ml-a", CE.MISSING_FROZEN], [list(m) for m in rec.missing]); self.assertEqual(rec.records(), ())
if __name__ == "__main__": unittest.main()
