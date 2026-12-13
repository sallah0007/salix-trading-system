"""R58 TR-13 / B21 scoped mutation sweep for the exact-content seams (run ALONE, serially, in an isolated clean copy; it mutates source files in place and restores them byte for byte). SIMULATION; synthetic fixtures; no provider, no governed byte codec (D13 HELD).
Each mutant restores ONE seam to its previous loose behaviour (Python `==`, or no snapshot, or a swallowed conflict); the R58 tests must kill it by an exact assertion."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r58_exact_content_pins.py", "tests/trk_stage_a/test_r58_exact_content_adjacent_readbacks.py"]
C, V, H, D, R = "stage_a/gateway/contracts.py", "stage_a/gateway/v038.py", "stage_a/gateway/h1_record.py", "stage_a/fw/outcome_desk.py", "stage_a/gateway/binding_registry.py"
X = "stage_a/gateway/exact_content.py"; RI = "stage_a/gateway/response_issue.py"
def _both(old, new):
    """R59: the explicit finite-float / str-key / exact-type rules of `_snap` are ALSO enforced by the round-trip stage of `snapshot` (NaN cannot be dumped, a non-str key does not come back, a subclass does not compare exact), so removing ONE layer alone is an equivalent mutant. This mutant removes the round-trip stage too (the span from `snapshot` to the rule), so the rule's own tests must kill it."""
    src = (ROOT / X).read_text(); a = src.index("    s = _snap(x)\n"); d = src.index("def _snap("); k = src.index(old)
    return (X, src[a:k + len(old)], "    return _snap(x)\n" + src[d:k] + new)
M = [
    (C, 'try: return () if same(pin[-1], exp) else ("CONTEXT_NOT_THE_RESOLVED_ONES",)', 'try: return () if pin[-1] == exp else ("CONTEXT_NOT_THE_RESOLVED_ONES",)'),
    (C, 'if prior is not None and V._ne(prior, gov): raise', 'if prior is not None and prior != gov: raise'),
    (C, 'if V._ne(h2["AVAILABLE_ASOF"], fence): raise', 'if h2["AVAILABLE_ASOF"] != fence: raise'),
    (C, '        if consumer_h1 is not None: consumer_h1 = self._snap_h1(request_id, consumer_h1)', '        if False: consumer_h1 = self._snap_h1(request_id, consumer_h1)'),
    (C, '        try: return snapshot(h1)\n        except Refusal: raise Refusal(request_id, code="CONTEXT_H1_CONTENT_NOT_PINNABLE")', '        return h1'),
    (C, '        try: return {k: snapshot(h2[k]) for k in H2_PINNED_KEYS if k in h2}\n        except Refusal: raise Refusal(request_id, code="CONTEXT_H2_CONTENT_NOT_PINNABLE")', '        return {k: h2[k] for k in H2_PINNED_KEYS if k in h2}'),
    (C, '            if e.code == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER": raise', '            pass'),
    (V, 'if old is not None and not _same_content(old, pin): raise Refusal(identity, code="RESOLUTION_IDENTITY_PARAMETERS_DIFFER")', 'if old is not None and old != pin: raise Refusal(identity, code="RESOLUTION_IDENTITY_PARAMETERS_DIFFER")'),
    (V, 'if _ne(h2["AVAILABLE_ASOF"], h1.get("ELIGIBILITY_AS_OF_T"))', 'if h2["AVAILABLE_ASOF"] != h1.get("ELIGIBILITY_AS_OF_T")'),
    (V, '    try: return not _same_content(a, b)\n    except Refusal: return True', '    return a != b'),
    (H, 'def __eq__(self, o): return isinstance(o, TypedH1) and self._c == o._c', 'def __eq__(self, o): return isinstance(o, TypedH1) and self.thaw() == o.thaw()'),
    (H, 'def __hash__(self): return hash(self._c)', 'def __hash__(self): return 0'),
    (H, '        try: d = snapshot(fields)', '        try: d = fields'),
    (D, 'not _same_content(pin[-1]["H1"], h1.thaw())', 'pin[-1]["H1"] != h1.thaw()'),
    (R, 'json.dumps(snapshot(d), sort_keys=True', 'json.dumps(d, sort_keys=True'),
    _both('    if t is float:\n        if x != x or x in (float("inf"), float("-inf")): raise Refusal("/".join(map(str, _path)), code="CONTENT_VALUE_UNSUPPORTED")\n        return x', '    if t is float: return x'),
    _both("            if type(k) is not str: raise Refusal", "            if False: raise Refusal"),
    _both('if x is None or t is str or t is bool or t is int: return x', 'if x is None or isinstance(x, (str, bool, int)): return x'),
    (X, 'return json.dumps(snapshot(x), sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)', 'return json.dumps(snapshot(x), sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).replace("true", "1").replace("false", "0")'),
    (RI, 'if not exact_equal(package, pkg): raise', 'if package != pkg: raise'),
    (RI, 'if not exact_equal(context[f], getattr(m, f)): raise', 'if context[f] != getattr(m, f): raise'),
    (D, 'if not exact_equal(old[0], pkg): raise', 'if old[0] != pkg: raise'),
    (X, '    if ta is float: return repr(a) == repr(b)', '    if ta is float: return a == b'),
    (X, '    if ta is not type(b): return False', '    pass'),
]
def main(): return SH.sweep(M, T, label="r58-exact-content")
if __name__ == "__main__": sys.exit(main())
