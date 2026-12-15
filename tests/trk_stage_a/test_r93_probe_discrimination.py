"""R93 P3 (SIM; CODER_AUTHORED_EXECUTION; supplied synthetic controls; UNQUALIFIED; no certificate is promoted, the frozen corpus24 and the governed probe are NOT changed).
Manager finding, reproduced: the verifier-authored 48-row probe (`make_probe`) puts a zero or None in BOTH columns of `num/den` at rows 3,5,7,14,18,24,25,31,36,41,44,47 and the first of them (row 3) refuses the division under ANY operand order, so a component that reverses `div` still yields the SAME refusal (DOMAIN_FAILURE), the same record, the same hashes and a verifier PASS. That refusal receipt is KEPT below as a characterisation: it proves the original probe cannot tell an altered evaluator from the real one for this program.
R93 adds SEPARATE successful-path comparisons (the batch evaluator and the incremental materializer path, which carry independent `op_value` bindings) on num=[9,8,6], den=[3,2,3] (binary64 3,4,2) and on the 48 probe rows transformed to be positive and finite (36 rows where a/b != b/a): an alteration of ONE path disagrees with the other path, an alteration of BOTH is caught only by the literal expectation. The faults are removed and agreement is proved. The governed probe is not edited: this is a supplementary check, not a substitute and not a certificate."""
import struct, unittest
from unittest import mock
from stage_a.composer.expression import evaluator as EV
from stage_a.composer.expression.canonical_encoding import encode_manifest
from stage_a.tracker.materialization import stateful_materializer as SM
from stage_a.tracker.verification import stateful_verifier as real
from stage_a.tracker.verification.independent_traversal import make_probe
from stage_a.tracker.verification.stateful_verifier import probe_for
from stage_a.tracker.verification.verification_result import PASS
from . import test_r91_arithmetic as G, test_verifier_independence as VI
BITS = lambda v: struct.pack(">d", v).hex()
def reversed_div(orig):
    def op_value(node, t, get): return orig(dict(node, args=list(reversed(node["args"]))) if node["op"] == "div" else node, t, get)
    return op_value
def patches(which):
    out = []
    if which in ("evaluator", "both"): out.append(mock.patch.object(EV, "op_value", reversed_div(EV.op_value)))
    if which in ("materializer", "both"): out.append(mock.patch.object(SM, "op_value", reversed_div(SM.op_value)))
    return out
def under(which, fn):
    ps = patches(which)
    for p in ps: p.start()
    try: return fn()
    finally:
        for p in reversed(ps): p.stop()
def man(): return G.Inc("man").man()
def paths(M, series):
    """(batch evaluator, incremental evaluator) over the same series, as lists of bit strings or {'error': code}"""
    from stage_a.errors import Refusal
    def batch():
        try: return [None if x is None else BITS(x) for x in EV.evaluate(M, series)]
        except Refusal as e: return {"error": e.code}
    def inc():
        i = SM.IncrementalEvaluator(M); n = len(next(iter(series.values()))); out = []
        try:
            for t in range(n): v = i.push({k: s[t] for k, s in series.items()}); out.append(None if v is None else BITS(v))
        except Refusal as e: return {"error": e.code}
        return out
    return batch(), inc()
class Receipt(unittest.TestCase):
    def record(self, which):
        def go():
            M = man(); raw = encode_manifest(M); store, _, rec, declared = VI.good_world(M.data); return rec, VI.run(real, store, rec, declared, "%s/%s/%s/%s" % (M.instrument, M.timeframe, M.feature_id, M.feature_version))
        return under(which, go)
    def test_1_the_probe_has_both_columns_unusable_at_the_listed_rows_and_row_3_refuses_first(self):
        p = make_probe(["den", "num"]); bad = [t for t in range(48) if p["num"][t] in (None, 0.0) and p["den"][t] in (None, 0.0)]
        self.assertEqual(bad, [3, 5, 7, 14, 18, 24, 25, 31, 36, 41, 44, 47]); self.assertEqual(bad[0], 3); self.assertTrue(all(p["num"][t] in (None, 0.0) for t in bad))
    def test_2_the_refusal_receipt_is_identical_under_a_reversed_div_in_either_or_both_paths_and_the_verifier_passes(self):
        base, br = self.record("none"); self.assertEqual(br.status, PASS, br.reasons)
        self.assertEqual((base["probe_batch"], base["probe_incremental"]), ({"error": "DOMAIN_FAILURE"}, {"error": "DOMAIN_FAILURE"}))
        for which in ("evaluator", "materializer", "both"):
            rec, res = self.record(which)
            self.assertEqual(rec, base, which); self.assertEqual(rec["materialization_hash"], base["materialization_hash"], which); self.assertEqual(res.status, PASS, (which, res.reasons))      # the ORIGINAL probe cannot discriminate: certificate-style PASS with identical hashes
class Successful(unittest.TestCase):
    S = {"num": [9.0, 8.0, 6.0], "den": [3.0, 2.0, 3.0]}; WANT = [BITS(3.0), BITS(4.0), BITS(2.0)]
    def test_3_the_clean_paths_agree_with_the_binary64_literals_3_4_2(self):
        b, i = paths(man(), self.S); self.assertEqual((b, i), (self.WANT, self.WANT))
    def test_4_an_altered_single_path_disagrees_with_the_other_and_an_altered_pair_disagrees_with_the_literal(self):
        for which in ("evaluator", "materializer"):
            b, i = under(which, lambda: paths(man(), self.S)); self.assertNotEqual(b, i, which); self.assertEqual(i if which == "evaluator" else b, self.WANT, which)      # the unaltered path still answers 3,4,2
        b, i = under("both", lambda: paths(man(), self.S)); self.assertEqual(b, i); self.assertNotEqual(b, self.WANT)      # both reversed agree with EACH OTHER: only the literal catches it
        self.assertEqual(b, [BITS(1.0 / 3.0), BITS(2.0 / 8.0), BITS(3.0 / 6.0)])      # den/num for rows (9,3),(8,2),(6,3)
    def test_5_the_faults_removed_restore_agreement(self):
        under("both", lambda: paths(man(), self.S)); b, i = paths(man(), self.S); self.assertEqual((b, i), (self.WANT, self.WANT))
    def test_6_forty_eight_positive_rows_give_thirty_six_differences_per_altered_path_only(self):
        p = make_probe(["den", "num"]); pos = lambda x: abs(x) if x not in (None, 0.0) else 1.0; S = {k: [pos(x) for x in v] for k, v in p.items()}
        clean_b, clean_i = paths(man(), S); self.assertEqual(clean_b, clean_i); self.assertEqual(len(clean_b), 48)
        for which in ("evaluator", "materializer"):
            b, i = under(which, lambda: paths(man(), S)); altered, other = (b, i) if which == "evaluator" else (i, b)
            self.assertEqual(sum(1 for x, y in zip(altered, clean_b) if x != y), 36, which); self.assertEqual(other, clean_b, which)      # the 12 equal-operand rows (a == b) coincide; the other path is untouched
        b, i = under("both", lambda: paths(man(), S)); self.assertEqual(b, i); self.assertEqual(sum(1 for x, y in zip(b, clean_b) if x != y), 36)
if __name__ == "__main__":
    unittest.main()
