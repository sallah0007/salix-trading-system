"""R118 item 3 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 76d12096: editing the stored prepared record's `identity.event[0]` 60 -> 60.0 left the FW+ML record VERIFIED (and the exact retry accepted it), because `rec["identity"] != want_body` is a Python comparison (60 == 60.0); the standalone ML record had the same `==`. WHY MISSED: R92's tamper cases changed values (61, other ids) and one float time inside `decision` only; no test turned EVERY integer leaf of the three stored records into the float of the same value. FIX: typed comparison (`_tsame` / canonical bytes) for identity and desk."""
import copy, json, unittest
from . import test_r92_persistence_map as T
from stage_a.candidate_s3a import sim_ml_composition as M

def leaves(o, path=()):
    if type(o) is dict:
        for k in sorted(o): yield from leaves(o[k], path + (k,))
    elif type(o) is list:
        for i, x in enumerate(o): yield from leaves(x, path + (i,))
    elif type(o) is int: yield path
def setp(o, path, f):
    for p in path[:-1]: o = o[p]
    o[path[-1]] = f(o[path[-1]])
class Typed(unittest.TestCase):
    def test_1_every_integer_leaf_of_desk_prepared_commit_turned_into_the_equal_float_is_never_verified_and_never_completed(self):
        f, c = T.warm(); n = 0; t = T.Tamper()
        for part in ("desk", "prepared", "commit"):
            g, _ = T.cold(f); st = g.issuer_store; pk = [k for k in st._d if k.endswith("/prepared")][0]; tgt = {"desk": M.PFX + "desk", "prepared": pk, "commit": pk.replace("/prepared", "/commit")}[part]
            for p in list(leaves(json.loads(st._d[tgt][0]))):
                def fn(d, p=p): d = copy.deepcopy(d); setp(d, p, float); return d
                g2, c2 = t.mutate(f, part, fn); rd = c2.read(); self.assertNotEqual(rd["status"], "VERIFIED", (part, p)); b = T.snap(g2); self.assertTrue(T.code(T.go, c2), (part, p)); self.assertEqual(T.changed(b, T.snap(g2)), {}, (part, p)); n += 1
        self.assertGreaterEqual(n, 9)
    def test_2_the_untouched_record_is_verified_and_the_exact_event_value_61_is_a_difference(self):
        f, c = T.warm(); g, c0 = T.cold(f); self.assertEqual(c0.read()["status"], "VERIFIED")
        g2, c2 = T.Tamper().mutate(f, "prepared", lambda d: dict(d, identity=dict(d["identity"], event=[61] + d["identity"]["event"][1:]))); self.assertNotEqual(c2.read()["status"], "VERIFIED")
if __name__ == "__main__": unittest.main()
class Standalone(unittest.TestCase):
    def test_3_the_standalone_ml_record_with_event_time_60_0_is_never_verified_and_an_exact_retry_does_not_replay_it(self):
        from stage_a.candidate_s3a import sim_ml_standalone as S
        from . import test_r93_standalone as ST
        s = S.SimMlStandalone.new(); s.consume(ancestry=ST.anc()); self.assertEqual(s.read()["status"], "VERIFIED"); k = ST.keys(s)[0]; rec = json.loads(s.st._d[k][0])
        rec["identity"]["event"][0] = float(rec["identity"]["event"][0]); s.st._d[k] = (S._dump(rec), s.st._d[k][1]); self.assertNotEqual(s.read()["status"], "VERIFIED")
        self.assertTrue(ST.code(s.consume, ancestry=ST.anc()))
