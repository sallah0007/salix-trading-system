"""R98 item 8 (OPT-IN SIMULATION; imports no test; no protocol, certificate, cert_hash or production gate change; CODER_AUTHORED; NOT a Tracker readiness claim; D4 and Parent independent assurance stay the Manager's).
WHY. The verifier's edge probe contains negatives; for a program like plain `sqrt(close)` the FIRST domain failure (probe index 4) is an admissible, identically recorded refusal and it HIDES any earlier successful-value error (R98 reproduction: a one-ULP sqrt error in the producer, in the verifier, or in both is accepted). The refusal evidence is KEPT as refusal-only evidence.
WHAT THIS ADDS. A SEPARATE check of the SUCCESSFUL VALUES of the SAME program over the longest successful PREFIX of a supplied series, on every producer path (batch, lazy, incremental, retry-safe incremental), against the verifier's independent reference (`independent_traversal.reference_evaluate`, which uses the integer-only `independent_sqrt`), byte for byte (so +0/-0 and one ULP differ).
It is FAIL-CLOSED: no successful prefix, an opcode the reference does not know, or any path mismatch is a HOLD, never a pass. LIMIT (named): the reference is an independent RE-IMPLEMENTATION, not a governed general positive oracle; `GOVERNED_GENERAL_POSITIVE_ORACLE` is False and the status says BOUNDED_SIM."""
import copy, math, struct
from ..composer.expression import evaluator as EV
from ..composer.expression.manifest import Manifest
from ..tracker.materialization.stateful_materializer import IncrementalEvaluator
from ..tracker.verification import independent_traversal as IT
from ..tracker.verification.independent_encoding import enc_bytes, parse
from ..errors import Refusal
from .sim_incremental import RetrySafeIncremental

GOVERNED_GENERAL_POSITIVE_ORACLE = False
VERIFIED = "NUMERIC_VERIFIED_SIM_BOUNDED"; MISMATCH = "NUMERIC_MISMATCH_HELD"; NO_ORACLE = "NO_POSITIVE_ORACLE_HELD"
# R99 item 9: no numeric credit without (a) at least ONE defined FINITE reference result and (b) the COMPLETE, DISTINCT four producer paths. A prefix of only missing (None) values proves no arithmetic; an empty or partial paths argument compares nothing.
def _defined_finite(v): return isinstance(v, float) and math.isfinite(v)
PATHS = ("batch", "lazy", "incremental", "retry")
B = lambda x: None if x is None else struct.pack(">d", x)

def reference_prefix(mf, series):
    """-> (expected values over the longest successful prefix, number of successful rows, first failure (index, class) or None). Pure; evaluates the SAME manifest with the independent reference."""
    M = Manifest.from_dict(copy.deepcopy(mf)); p = parse(enc_bytes(M.data)); names = list(series); n = len(series[names[0]]); good = []; fail = None
    if any(len(series[k]) != n for k in names): raise ValueError("series lengths differ")
    for k in range(1, n + 1):
        try: good = IT.reference_evaluate(p, {nm: list(series[nm][:k]) for nm in names})
        except IT.RefEvalError as e: fail = (k - 1, str(e)); break
    return good, len(good), fail
def _paths(mf, series, k):
    M = Manifest.from_dict(copy.deepcopy(mf)); pre = {nm: list(v[:k]) for nm, v in series.items()}; names = list(series)
    out = {"batch": EV.evaluate(M, pre), "lazy": EV.evaluate_lazy(M, pre, k)}
    inc = IncrementalEvaluator(M); out["incremental"] = [inc.push({nm: series[nm][i] for nm in names}) for i in range(k)]
    r = RetrySafeIncremental(M); got = []; chal = []
    for i in range(k):      # the retry path: a poisoned push (a non-finite row the evaluator refuses) before the middle row (before row 0 for a one-row prefix, so recovery is ALWAYS exercised) must be refused with the SPECIFIC refusal, leave the accepted history intact, and the later good rows must still come out right
        if i == k // 2:
            before = len(getattr(r, "_rows", ()))
            try: r.push({nm: float("nan") for nm in names}); outcome = "ACCEPTED_OR_SWALLOWED"      # R100 item 9: an unexpected success is a hold, never a pass
            except Refusal as e: outcome = e.code      # the ONLY acceptable outcome is the typed refusal below
            except Exception as e: outcome = "UNRELATED_" + type(e).__name__      # R100: an unrelated error is a hold, never swallowed
            chal.append((i, outcome, len(getattr(r, "_rows", ())) - before))
        got.append(r.push({nm: series[nm][i] for nm in names}))
    out["retry"] = got; out["_challenges"] = chal
    return out

def check(mf, series, paths=PATHS):
    """-> {"status", "prefix", "refusal_only", "paths": {path: None | (index, got, expected)}}. Fail-closed."""
    if tuple(sorted(paths)) != tuple(sorted(PATHS)) or len(set(paths)) != len(PATHS): return {"status": NO_ORACLE, "prefix": 0, "refusal_only": None, "paths": {}, "why": "R99: the complete set of four DISTINCT producer paths (batch, lazy, incremental, retry) is required, got %r" % (tuple(paths),)}
    try: want, k, fail = reference_prefix(mf, series)
    except Exception as e: return {"status": NO_ORACLE, "prefix": 0, "refusal_only": None, "paths": {}, "why": "reference: " + type(e).__name__}
    if k == 0: return {"status": NO_ORACLE, "prefix": 0, "refusal_only": fail, "paths": {}, "why": "no successful prefix to compare"}
    if not any(_defined_finite(v) for v in want): return {"status": NO_ORACLE, "prefix": k, "refusal_only": fail, "paths": {}, "defined_finite": 0, "why": "R99: the successful prefix holds no defined finite result (missing values propagate, nothing is computed); no numeric credit"}
    res = {}
    try: got = _paths(mf, series, k)
    except Exception as e: return {"status": MISMATCH, "prefix": k, "refusal_only": fail, "paths": {}, "why": "producer raised on the successful prefix: " + type(e).__name__}
    chal = got.pop("_challenges"); want_ref = "INPUT_NOT_FINITE_BINARY64"
    for p in paths:
        g = got[p]; bad = next((i for i in range(k) if B(g[i]) != B(want[i])), None) if len(g) == k else -1
        res[p] = None if bad is None else (bad, None if bad < 0 else g[bad], None if bad < 0 else want[bad])
    if not chal or any(o != want_ref or d != 0 for (_, o, d) in chal): res["retry"] = (-2, [c[1:] for c in chal], want_ref)      # R100 item 9: the retry-safe recovery is credited ONLY when the poisoned push was actually exercised, refused with the specific code and left the accepted history unchanged
    return {"status": VERIFIED if len(res) == len(PATHS) and all(v is None for v in res.values()) else MISMATCH, "prefix": k, "defined_finite": sum(1 for v in want if _defined_finite(v)), "retry_challenges": [list(c) for c in chal], "refusal_only": fail, "paths": res, "why": "bounded SIM comparison against an independent reference; not a governed general oracle"}
