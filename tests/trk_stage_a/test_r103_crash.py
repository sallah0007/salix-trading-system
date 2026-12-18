"""R103 S3 forced crashes either side of each irreversible boundary (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no gate change). Boundaries: (1) the claim CONSUME in `_accept`; (2) the strict recovery PUT of the lost decision. For each, a crash BEFORE and a crash AFTER the boundary, then an EXACT retry; the retry must converge to exactly one acceptance / one identical decision, never a second spend, never different bytes, and a FRESH cold reader of the surviving images must agree. Observed behaviour is asserted exactly; nothing is repaired destructively."""
import copy, unittest
from stage_a.errors import Refusal
from . import fixtures as F, test_r102_recording as R, test_r99_new_effect as W
NS = "XAUUSD/H4/mom3"
def crash_run(point):
    rig = F.Rig(); pkg = F.package(); rig.issue(pkg); j = rig.journals.journal(NS); real = rig.claims.consume
    def boom_before(*a, **k): raise RuntimeError("crash before consume")
    def boom_after(*a, **k): real(*a, **k); raise RuntimeError("crash after consume")
    if point != "none": rig.claims.consume = boom_before if point == "before" else boom_after
    try: first = ("OK", rig.pipe.run(pkg).stage)
    except RuntimeError as e: first = ("CRASH", str(e))
    rig.claims.consume = real; c = rig.claims.claim("CLAIM:" + pkg.request_id); mid = (c["state"], len(j.read_from(1)))
    second = rig.pipe.run(pkg).stage; third = rig.pipe.run(pkg).stage; c = rig.claims.claim("CLAIM:" + pkg.request_id)
    return first, mid, second, third, c["state"], len(j.read_from(1)), rig
class Consume(unittest.TestCase):
    def test_1_a_crash_before_or_after_the_claim_consume_then_an_exact_retry_accepts_exactly_once(self):
        for point, mid in (("none", ("CONSUMED", 1)), ("before", ("BOUND", 0)), ("after", ("CONSUMED", 0))):
            first, m, second, third, st, n, rig = crash_run(point)
            self.assertEqual(m, mid, point); self.assertEqual((second, third, st, n), ("CANONICAL_ACCEPTANCE", "CANONICAL_ACCEPTANCE", "CONSUMED", 1), point + ": one acceptance, no second spend, a further retry is an exact replay")
    def test_2_a_cold_reader_of_the_surviving_journal_after_each_crash_sees_the_same_single_acceptance(self):
        import json
        bodies = set()
        for point in ("none", "before", "after"):
            *_x, rig = crash_run(point); recs = rig.journals.journal(NS).read_from(1); self.assertEqual(len(recs), 1, point); b = json.loads(recs[0].body_json); bodies.add((b["feature_key"], b["manifest_hash"], b["materialization_hash"]))
        self.assertEqual(len(bodies), 1, "the accepted identity is the same whichever side of the boundary the crash was on")
class StrictPut(unittest.TestCase):
    def go(self, point):
        f, r, w, src, key = R.build(); R.PQ.install(r._astore); real = r._astore.put_if_absent      # the layer first: the crash wrapper sits IN FRONT of it (a wrapper behind it is refused, R103 native insertion)
        def p(k, d):
            if k != key: return real(k, d)
            if point == "before": raise RuntimeError("crash before put")
            out = real(k, d)
            if point == "after": raise RuntimeError("crash after put")
            return out
        r._astore.put_if_absent = p
        try: first = R.call(f)
        except RuntimeError as e: first = "CRASH:" + str(e)
        r._astore.put_if_absent = real; state = R.raw(r, key); second = R.call(f); third = R.call(f); return first, state, second, third, R.raw(r, key), f
    def test_3_a_crash_before_or_after_the_strict_restore_put_then_an_exact_retry_converges_to_the_same_witnessed_bytes(self):
        base = R.build(); self.assertEqual(R.call(base[0]), "OK"); want = R.raw(base[1], base[4])
        for point in ("none", "before", "after"):
            first, state, second, third, final, f = self.go(point)
            self.assertEqual(final, want, point + ": identical witnessed bytes"); self.assertEqual((second, third), ("OK", "OK"), point)
            if point == "before": self.assertIsNone(state, "nothing was written before the crash")
            if point == "after": self.assertEqual(state, want, "the lost acknowledgement left the exact bytes: the retry writes nothing more")
            self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", point)
if __name__ == "__main__": unittest.main()
