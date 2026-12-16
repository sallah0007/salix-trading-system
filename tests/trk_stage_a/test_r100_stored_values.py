"""R100 items 11-12 (S2/S3; B03 B14 B21 TR-07/11/13/14/15; SIM; CODER_AUTHORED_EXECUTION).
FOUND on R99 (tools/evidence/r100_repro_before.txt 11a-11e, 12a-12b): deleting `ak, sk, obs, art` TOGETHER for one subject (plan size 2->1), `graph_hash='0'*64`, `probe_batch=[]` or `feature_version='9'` (in ak and sk) all ran with effects (1,1), sealed, and read COMPLETE_VERIFIED warm and cold, current eligible: `derive` trusted the accepted-materialization record that lives in the SAME role as the stored values. A hook popping `sk` at before_consume/after_consume was caught only at seal, after the effects. A series changed with its hash left stale completed warm and cold with the same supplied source; `source=()` raised ValueError.
R100: (1) the accepted set is bound to THREE independent roles (the per-feature Tracker issuance journal CANONICAL_ACCEPTED, the Core journal subjects, the claims journal CLAIM_CONSUMED), each subject must be present; (2) every accepted record is verified by the Tracker's own independent `verify_materialization` (recomputed manifest/graph/program/materialization hashes, canonical artifact, structure and the probe batch/incremental against the reference) with the issued hashes as the declared facts; (3) the exact validated snapshot digest is re-derived and compared inside the consumer's effect guard before the prepared put and before the commit put, so a loss is held BEFORE a commit is exposed; (4) a supplied source is validated (hash recomputed, shape, finiteness) and a malformed one is a typed hold."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_stored_values as SV, sim_ml_composition as M
from . import test_r98_integrated as I
def setup():
    f, c, L, v, s, e = I.mk(); k = K.Composite(f, c, L, v, s.get); d = f.stores()["rows"]._d
    ak = next(j for j in d if j.startswith(SV.ACC)); mh = ak[len(SV.ACC):]; rec = json.loads(d[ak][0]); sk = next(j for j in d if j.startswith(SV.SV + mh))
    return f, c, k, d, ak, mh, rec, sk
def enc(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
def edit(d, key, **kw): o = json.loads(d[key][0]); o.update(kw); d[key] = (enc(o), d[key][1])
def attempt(mut):
    f, c, k, d, ak, mh, rec, sk = setup(); mut(f, c, k, d, ak, mh, rec, sk); b = copy.deepcopy(f.images())
    try: k.run(); a = k.seal(); return "SEALED", f, k, b, a
    except Refusal as e: return e.code, f, k, b, None
def no_augmented_write(f, b): a = f.images(); return all(a[r] == b[r] for r in ("issuer", "authority"))
def delall(f, c, k, d, ak, mh, rec, sk):
    for j in (ak, sk, SV.OBS + mh + ".json", SV.ART + rec["manifest_hash"]): d.pop(j, None)
class Plan(unittest.TestCase):
    def test_1_the_brief_mutations_are_each_held_before_any_augmented_write(self):
        cases = {"delete_all_four": delall, "graph_hash": lambda f, c, k, d, ak, mh, rec, sk: edit(d, ak, graph_hash="0" * 64), "probe_batch": lambda f, c, k, d, ak, mh, rec, sk: edit(d, ak, probe_batch=[]),
                 "feature_version_both": lambda f, c, k, d, ak, mh, rec, sk: (edit(d, ak, feature_version="9"), edit(d, sk, feature_version="9"))}
        for name, m in cases.items():
            code, f, k, b, a = attempt(m); self.assertEqual(code, "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD", name); self.assertTrue(no_augmented_write(f, b), name)
    def test_2_each_role_alone_and_both_roles_and_the_paired_coordinated_alteration(self):
        for field, val in (("graph_hash", "0" * 64), ("manifest_hash", "1" * 64), ("program_hash", "2" * 64), ("materialization_hash", "3" * 64), ("feature_key", "XAUUSD/H4/zzz/1"), ("byte_length", 1), ("probe_incremental", [])):
            code, f, k, b, a = attempt(lambda f, c, k, d, ak, mh, rec, sk, fld=field, v=val: edit(d, ak, **{fld: v})); self.assertEqual(code, "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD", field)
        def paired(f, c, k, d, ak, mh, rec, sk, rehash):      # the accepted record AND the issuance journal body both say graph_hash 0*64
            edit(d, ak, graph_hash="0" * 64); jk = max((x for x in d if x.startswith("SIMULATION/journal/XAUUSD/H4/mom3/")), key=lambda x: x.split("/")[-2]); j = json.loads(d[jk][0]); bd = json.loads(j["body_json"]); bd["graph_hash"] = "0" * 64; j["body_json"] = json.dumps(bd, sort_keys=True, separators=(",", ":"))
            if not rehash: d[jk] = (enc(j), d[jk][1]); return
            from tracker_component.journal_port import record_hash; from tracker_component.canonical import canonical_json; from stage_a.storage.byte_primitives import canonical_bytes
            j["body_json"] = canonical_json(bd); j["record_hash"] = record_hash(j["seq"], j["prev_hash"], j["kind"], j["body_json"]); d.pop(jk); nk = "SIMULATION/journal/XAUUSD/H4/mom3/%020d/%s" % (j["seq"], j["record_hash"]); d[nk] = (canonical_bytes(j), "e"); hk = "SIMULATION/head/XAUUSD/H4/mom3"; h = json.loads(d[hk][0]); h["hash"] = j["record_hash"]; d[hk] = (canonical_bytes(h), d[hk][1])
        code, f, k, b, a = attempt(lambda *x: paired(*x, False)); self.assertEqual(code, "SIM_COMPOSITE_JOURNAL_NOT_VERIFIED_HELD", "an edited journal record whose hash is stale is held at the journal"); self.assertTrue(no_augmented_write(f, b))
        code, f, k, b, a = attempt(lambda *x: paired(*x, True)); self.assertEqual(code, "SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD", "a journal record forged WITH a recomputed hash and head, agreeing with the edited accepted record, is still refused by the Tracker's own independent recomputation"); self.assertTrue(no_augmented_write(f, b))
    def test_3_a_whole_subject_that_vanishes_from_one_role_is_still_bounded_by_the_other_independent_roles(self):
        for victim in ("journal", "core", "claims"):
            f, c, k, d, ak, mh, rec, sk = setup(); delall(f, c, k, d, ak, mh, rec, sk); b = copy.deepcopy(f.images())
            if victim == "journal":
                for x in [x for x in d if "journal/XAUUSD/H4/mom3/" in x or x == "SIMULATION/head/XAUUSD/H4/mom3"]: d.pop(x)
            elif victim == "claims":
                for x in [x for x in d if "/journal/claims/" in x and "mom3" in json.loads(d[x][0]).get("body_json", "")]: d.pop(x)
            else:
                cd = f.stores()["core"]._d
                for x in [x for x in cd if "/journal/rv/" in x and "mom3" in x or ("/journal/rv/" in x and "mom3" in json.dumps(json.loads(cd[x][0]) if cd[x][0][:1] == b"{" else {}))]: cd.pop(x)
            probs = SV.derive(f.images(), None)[1]; self.assertIn("subject_lost:XAUUSD/H4/mom3/1", probs, (victim, probs))      # the bound survives the loss of one independent role
            with self.assertRaises(Refusal) as cm: k.run()
            self.assertTrue("STORED_VALUES_NOT_VERIFIED" in cm.exception.code or "JOURNAL_NOT_VERIFIED" in cm.exception.code, (victim, cm.exception.code))      # R100 item 15 also verifies the journals first: a vanished journal record is held there before the stored values
    def test_4_malformed_artifact_and_observed_and_stored_bytes_are_typed_holds_never_a_raise(self):
        for how in ("art", "obs", "sv"):
            f, c, k, d, ak, mh, rec, sk = setup(); key = {"art": SV.ART + rec["manifest_hash"], "obs": SV.OBS + mh + ".json", "sv": sk}[how]; d[key] = (b"{", d[key][1])
            with self.assertRaises(Refusal) as cm: k.run()
            self.assertIn("STORED_VALUES_NOT_VERIFIED", cm.exception.code, how)
class Bound(unittest.TestCase):
    def test_5_a_stored_value_lost_at_before_consume_or_after_consume_holds_before_a_commit_is_exposed(self):
        for hook in ("before_consume", "after_consume"):
            f, c, k, d, ak, mh, rec, sk = setup(); M.HOOKS[hook] = lambda *a, _h=hook, **kw: (d.pop(sk, None), M.HOOKS.pop(_h, None))
            try:
                with self.assertRaises(Refusal) as cm: k.run()
            finally: M.HOOKS.pop(hook, None)
            self.assertIn("BOUND_SNAPSHOT_CHANGED_BEFORE_THE_EFFECT_HELD", cm.exception.code, hook)
            iss = f.images()["issuer"]; self.assertFalse([x for x in iss if x.endswith("/commit")], "no commit is exposed: " + hook)
    def test_6_a_substituted_valid_looking_stored_value_between_validation_and_the_write_is_held_too(self):
        f, c, k, d, ak, mh, rec, sk = setup()
        def swap(*a, **kw): M.HOOKS.pop("before_adopt", None); o = json.loads(d[sk][0]); o["values"] = list(reversed(o["values"])); d[sk] = (enc(o), d[sk][1])
        M.HOOKS["before_adopt"] = swap
        try:
            with self.assertRaises(Refusal) as cm: k.run()
        finally: M.HOOKS.pop("before_adopt", None)
        self.assertIn("BOUND_SNAPSHOT_CHANGED_BEFORE_THE_EFFECT_HELD", cm.exception.code)
    def test_7_removal_control_without_the_binding_the_loss_is_found_only_after_the_effects(self):
        keep = K.Composite._binding_check; K.Composite._binding_check = lambda self: None
        f, c, k, d, ak, mh, rec, sk = setup(); M.HOOKS["after_consume"] = lambda *a, **kw: (d.pop(sk, None), M.HOOKS.pop("after_consume", None))
        try:
            with self.assertRaises(Refusal) as cm: k.run()
        finally: M.HOOKS.pop("after_consume", None); K.Composite._binding_check = keep
        self.assertIn("NUMERIC_NOT_VERIFIED", cm.exception.code); self.assertTrue([x for x in f.images()["issuer"] if x.endswith("/commit")], "the effects (and the commit) had already happened")
class Source(unittest.TestCase):
    def test_8_a_stale_hash_a_malformed_source_and_the_empty_source_are_typed_holds(self):
        series, h = SV.default_source(); series["close"][1] += 0.25
        for src in ((series, h), (), None.__class__ and (), ({}, "x"), ({"close": [float("nan")]}, "x"), ({"close": [1.0], "open": [1.0, 2.0]}, "x")):
            f, c, L, v, s, e = I.mk(); k = K.Composite(f, c, L, v, s.get, source=src)
            with self.assertRaises(Refusal) as cm: k.run()
            self.assertIn("STORED_VALUES_NOT_VERIFIED", cm.exception.code, repr(src)[:40])
    def test_9_a_legitimate_distinct_series_with_its_own_hash_is_distinct_and_cold_without_it_is_inconsistent(self):
        f, c, L, v, s, e = I.mk(); series, h = SV.default_source(); series["close"][1] += 0.25; h2 = SV.H(series["close"]); plan, p = SV.derive(f.images(), (series, h2)); plan0, _ = SV.derive(f.images(), None)
        self.assertNotEqual(SV.digest(plan), SV.digest(plan0), "distinct series are kept distinct")
        d = f.stores()["rows"]._d
        for mh, pl in plan.items():
            for key, b in pl["stored"].items(): d[key] = (b, d[key][1])
        k = K.Composite(f, c, L, v, s.get, source=(series, h2)); k.run(); a = k.seal(); self.assertEqual(k.read(a)["status"], "COMPLETE_VERIFIED")
        self.assertEqual(K.verify_cold(K.carry(k.f, k.evidence, a), source=(series, h2))["status"], "COMPLETE_VERIFIED"); self.assertNotEqual(K.verify_cold(K.carry(k.f, k.evidence, a))["status"], "COMPLETE_VERIFIED")
if __name__ == "__main__": unittest.main()
