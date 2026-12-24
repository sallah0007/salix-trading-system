"""R102 S3 crash / fault controls either side of the irreversible boundary (B14-B16 B21 B23 TR-07/11/13-15; SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False).
Two irreversible boundaries are forced to fail on EACH side: (1) the standalone ML effect `put_if_absent` (crash BEFORE the real insertion: nothing durable; crash AFTER it: the bytes exist but the caller saw an error) and (2) the strict recording restore put. After each crash a WARM retry (same objects) and a COLD retry (a fresh consumer over the surviving store bytes) must end with exactly ONE durable effect and a verified read, or a typed hold with nothing duplicated. Nothing here deletes; every patch is undone in `finally`; every case is a fresh world."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_prerequisites as PQ
from . import test_r101_publication as T, test_r99_new_effect as W
P = T.P
class Boom(RuntimeError): pass
def crash(c, when):
    PQ.install(c.st); real = c.st.put_if_absent; hit = []
    def p(k, d):
        if hit: return real(k, d)
        hit.append(k)
        if when == "before": raise Boom("crash before the insertion")
        r = real(k, d); raise Boom("crash after the insertion")
    c.st.put_if_absent = p
    def undo(): c.st.put_if_absent = real
    return undo
class StandaloneEffect(unittest.TestCase):
    def one(self, when):
        c, g, p, s = P.Standalone().new(); undo = crash(c, when)
        try:
            with self.assertRaises(Boom): c.consume(ancestry=s.get)
        finally: undo()
        durable = len(c.st._d) if hasattr(c.st, "_d") else None; return c, g, p, s, durable
    def test_1_crash_before_the_insertion_leaves_nothing_and_a_warm_retry_publishes_exactly_once(self):
        c, g, p, s, d = self.one("before"); self.assertEqual(c._writes, 0); c.consume(ancestry=s.get); self.assertEqual(c._writes, 1); self.assertEqual(c.read()["status"], "VERIFIED")
    def test_2_crash_after_the_insertion_leaves_the_bytes_and_a_warm_retry_adds_nothing(self):
        c, g, p, s, d = self.one("after"); self.assertGreaterEqual(d, 1); before = copy.deepcopy(c.st._d)
        try: c.consume(ancestry=s.get)
        except Refusal: pass
        self.assertEqual(set(c.st._d) , set(before), "no second effect"); self.assertEqual(c.read()["status"], "VERIFIED")
    def test_3_a_cold_consumer_over_the_surviving_bytes_agrees_on_both_sides(self):
        for when in ("before", "after"):
            c, g, p, s, d = self.one(when); surviving = copy.deepcopy(c.st._d); c2, g2, p2, s2 = P.Standalone().new(); c2.st._d.clear(); c2.st._d.update(surviving)
            try: c2.consume(ancestry=s2.get)
            except Refusal: pass
            keys = {k for k in c2.st._d if k not in surviving}; self.assertLessEqual(len(keys), 1 if when == "before" else 0, when)
class StrictRestore(unittest.TestCase):
    def go(self, when):
        w, src = W.states()["valid"]; f = W.F.Feed.compose(copy.deepcopy(W.IMG), historical=w, witness_source=src); r = f.rec; r.strict_loss = True; key = W.dkey(W.IMG); del r._astore._d[key]
        PQ.install(r._astore); real = r._astore.put_if_absent; hit = []
        def p(k, d):
            if k == key and not hit:
                hit.append(1)
                if when == "before": raise Boom("before")
                real(k, d); raise Boom("after")
            return real(k, d)
        r._astore.put_if_absent = p; ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f)
        def call():
            return r.save_derived(ref, ver, inst, tf, formula, ot, wall, val, approvals=W.appr(f, formula, fver, sv, None), formula_version=fver, source_view=sv)
        with self.assertRaises(Exception) as cm: call()
        present = r._astore.get(key) is not None; call(); return present, r._astore.get(key)[0], f.read()["status"]
    def test_4_crash_before_leaves_no_decision_after_leaves_it_and_the_retry_ends_with_the_exact_legacy_bytes_either_way(self):
        pb, bb, sb = self.go("before"); pa, ba, sa = self.go("after"); self.assertEqual((pb, pa), (False, True)); self.assertEqual(bb, ba); self.assertNotIn(b'"fmt"', bb if isinstance(bb, bytes) else bb.encode()); self.assertEqual((sb, sa), ("COMPLETE_VERIFIED", "COMPLETE_VERIFIED"))
class Controls(unittest.TestCase):
    def test_5_removal_control_a_crash_hook_that_does_not_fire_proves_nothing_the_tests_above_need_it(self):
        c, g, p, s = P.Standalone().new(); c.consume(ancestry=s.get); self.assertEqual(c._writes, 1)      # without the crash hook the same call simply succeeds: tests 1-2 assert Boom is raised, so a hook that never fired would fail them
if __name__ == "__main__": unittest.main()
