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
def _paths(mf, series, k, poison=True):
    M = Manifest.from_dict(copy.deepcopy(mf)); pre = {nm: list(v[:k]) for nm, v in series.items()}; names = list(series)
    out = {"batch": EV.evaluate(M, pre), "lazy": EV.evaluate_lazy(M, pre, k)}
    inc = IncrementalEvaluator(M); out["incremental"] = [inc.push({nm: series[nm][i] for nm in names}) for i in range(k)]
    r = RetrySafeIncremental(M); got = []; chal = []
    for i in range(k):      # the retry path: a poisoned push (a non-finite row the evaluator refuses) before the middle row (before row 0 for a one-row prefix, so recovery is ALWAYS exercised) must be refused with the SPECIFIC refusal, leave the accepted history intact, and the later good rows must still come out right
        if poison and i == k // 2:
            before = len(getattr(r, "_rows", ()))
            try: r.push({nm: float("nan") for nm in names}); outcome = "ACCEPTED_OR_SWALLOWED"      # R100 item 9: an unexpected success is a hold, never a pass
            except Refusal as e: outcome = e.code      # the ONLY acceptable outcome is the typed refusal below
            except Exception as e: outcome = "UNRELATED_" + type(e).__name__      # R100: an unrelated error is a hold, never swallowed
            chal.append((i, outcome, len(getattr(r, "_rows", ())) - before))
        got.append(r.push({nm: series[nm][i] for nm in names}))
    out["retry"] = got; out["_challenges"] = chal
    return out

def _state_ok(r, M, series, names, i):
    """R102 item 31: after a refusal the retry-safe evaluator must hold EXACTLY the independently accepted input: the frozen accepted rows (same count, same keys, same type, the SAME binary64 bits, in order), the frozen validated program and its hash. A refusal that is right but left a tampered or reordered accepted row (the `_paths` row COUNT alone cannot see it) is a hold."""
    rows = getattr(r, "_rows", None)
    if type(rows) is not list or len(rows) != i: return "ROW_COUNT"
    for j, row in enumerate(rows):
        if type(row) is not dict or list(row) != names: return "ROW_KEYS@%d" % j
        for nm in names:
            v, w = row[nm], series[nm][j]
            if (type(v) is not type(w)) or (B(v) != B(w) if isinstance(v, float) else v != w): return "ROW_VALUE@%d:%s" % (j, nm)
    fresh = RetrySafeIncremental(M)
    if getattr(r, "_m", None) is None or r._m.data != M.data or r.program_hash() != fresh.program_hash(): return "FROZEN_PROGRAM"
    return None
def _state_challenge(mf, series, k, want):
    """R102 item 31: REPEATED refusal and restart at the first, a middle, the last row and twice in a row: every refusal must be the specific code, must leave the accepted state byte-identical to the independent accepted input (`_state_ok`), a forced restart (the rebuild path) must reproduce the same state, and the output after every recovery equals the independent reference. No product output is used as an expected value."""
    M = Manifest.from_dict(copy.deepcopy(mf)); names = list(series); r = RetrySafeIncremental(M); mid = k // 2; poison = {0: 1, mid: 2, max(k - 1, 0): 1}; got = []; log = []
    for i in range(k):
        for rep in range(poison.get(i, 0)):
            try: r.push({nm: float("nan") for nm in names}); outcome = "ACCEPTED_OR_SWALLOWED"
            except Refusal as e: outcome = e.code
            except Exception as e: outcome = "UNRELATED_" + type(e).__name__
            bad = _state_ok(r, M, series, names, i); log.append((i, rep, outcome, bad))
            if outcome != "INPUT_NOT_FINITE_BINARY64" or bad: return {"status": MISMATCH, "why": "state challenge at row %d repetition %d: %s / %s" % (i, rep, outcome, bad), "log": log}
        if i == mid and hasattr(r, "_inner"):
            r._inner = None      # a restart: the next push must rebuild from the frozen accepted rows
        got.append(r.push({nm: series[nm][i] for nm in names})); bad = _state_ok(r, M, series, names, i + 1)
        if bad: return {"status": MISMATCH, "why": "state after accepting row %d: %s" % (i, bad), "log": log}
    d = next((i for i in range(k) if B(got[i]) != B(want[i])), None)
    return {"status": MISMATCH if d is not None else VERIFIED, "why": "output differs from the independent reference at row %s" % d if d is not None else "verified", "log": log}
def _varied(series):
    """True when EVERY supplied series has at least two distinct finite values (a uniform or all-missing series cannot discriminate a window operator)"""
    return all(len({x for x in v if x is not None}) >= 2 for v in series.values())
def varied_input(names, n=30, j=7):
    """R101 item 27: the INTEGER-quarter input `q[t] = 400 + 2t + int(t >= j)` (close = q/4: exactly representable in binary64, uneven steps, so every window width and lag sees a different difference); each name gets its own step position so two series are never identical"""
    return {nm: [(400 + 2 * t + (1 if t >= j + i else 0)) / 4 for t in range(n)] for i, nm in enumerate(names)}
LENGTHS = (30, 64, 128, 256, 512)      # R103: the RESOURCE BOUND of the independent challenge: the input grows until the composed lag/window warmup is passed and at least MIN_DEFINED distinct-position results are defined and finite; beyond the bound the result is a typed NO_ORACLE (never a credit)
MIN_DEFINED = 3
def _varied_prefix(series, k):
    """R103: True when EVERY supplied series has at least two distinct finite values within the ACCEPTED PREFIX (rows 0..k-1); a suffix the reference rejected cannot discriminate anything and is never counted"""
    return all(len({x for x in v[:k] if x is not None}) >= 2 for v in series.values())
def _varied_challenge(mf, names):
    why = "no defined finite reference result on the varied input"; last = {"status": NO_ORACLE, "prefix": 0, "why": why}
    for n in LENGTHS:
        last = _varied_challenge_n(mf, names, n)
        if last["status"] != NO_ORACLE or last.get("stop"): return last
    last["why"] = "R103: no window/lag operator is discriminated within the resource bound of %d rows (%s)" % (LENGTHS[-1], last["why"]); return last
def _varied_challenge_n(mf, names, n):
    ser = varied_input(names, n)
    try: want, k, fail = reference_prefix(mf, ser)
    except Exception as e: return {"status": NO_ORACLE, "why": "reference: " + type(e).__name__, "stop": True}
    if k == 0: return {"status": NO_ORACLE, "prefix": k, "why": "no defined finite reference result on the varied input", "stop": True}      # a domain refusal at the first row never improves with more rows
    if sum(1 for v in want if _defined_finite(v)) < MIN_DEFINED: return {"status": NO_ORACLE, "prefix": k, "why": "fewer than %d defined finite results on the varied input of %d rows" % (MIN_DEFINED, n), "stop": k < n}
    try: got = _paths(mf, ser, k, poison=False)
    except Exception as e: return {"status": MISMATCH, "prefix": k, "why": "producer raised on the varied input: " + type(e).__name__}
    got.pop("_challenges", None); bad = {p: next((i for i in range(k) if B(got[p][i]) != B(want[i])), None) for p in PATHS if len(got[p]) == k}
    bad.update({p: -1 for p in PATHS if len(got[p]) != k})
    d = {p: i for p, i in bad.items() if i is not None}
    return {"status": MISMATCH if d else VERIFIED, "prefix": k, "why": "varied-input differences at " + str(d) if d else "verified"}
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
    st = _state_challenge(mf, series, k, want)      # R102 item 31: accepted-state verification after every refusal, repeated and restarted
    var = _varied_challenge(mf, list(series))      # R101 item 27: the SAME four producers over an UNEVEN, independently generated input; a uniform supplied series cannot tell a rolling window from "the current value"
    if var["status"] == NO_ORACLE: return {"status": NO_ORACLE, "prefix": k, "refusal_only": fail, "paths": {}, "prefix_varied": _varied_prefix(series, k), "why": "R101 item 27 / R103: the independent uneven challenge could not run (%s); a uniform or merely varied supplied series (its ACCEPTED prefix rows 0..%d only; the rejected suffix is never counted) does not stand in for it: no window or lag operator is discriminated, so no numeric credit" % (var["why"], k - 1)}
    return {"status": VERIFIED if len(res) == len(PATHS) and all(v is None for v in res.values()) and var["status"] != MISMATCH and st["status"] == VERIFIED else MISMATCH, "state": st["status"], "state_why": st["why"], "varied": var["status"], "varied_why": var["why"], "varied_prefix": var.get("prefix", 0), "prefix": k, "defined_finite": sum(1 for v in want if _defined_finite(v)), "retry_challenges": [list(c) for c in chal], "refusal_only": fail, "paths": res, "why": "bounded SIM comparison against an independent reference; not a governed general oracle"}

# ---- R105 item 4: ORDER-SENSITIVE and SQUARE-ROOT-SENSITIVE challenges -------------------------------------------------------------------------------------
ORDER_TRIPLE = (100.0, 100.00000000000001, 100.00000000000003)      # ascending accumulation gives 300.0, reversed accumulation 300.00000000000006 (binary64): a producer that sums in another order is told apart only by an input like this
def adversarial_input(names, kind, n):
    if kind == "order": return {nm: [ORDER_TRIPLE[(i + j) % 3] for i in range(n)] for j, nm in enumerate(names)}
    return {nm: [float((i + 1 + j) * (i + 1 + j)) for i in range(n)] for j, nm in enumerate(names)}      # perfect squares: an exact square root must be returned bit for bit
def _adversarial(mf, names):
    """-> None (no discrimination failure) or a MISMATCH dict. Applied to a result that is already VERIFIED: the SAME four producer paths over order-sensitive and perfect-square inputs against the independent reference; an input the reference cannot evaluate to at least MIN_DEFINED finite results (a program with no window or no sqrt may still refuse squares) is NOT APPLICABLE, never a failure"""
    for kind in ("order", "squares"):
        for n in (64, 256):
            ser = adversarial_input(names, kind, n)
            try: want, k, fail = reference_prefix(mf, ser)
            except Exception: break
            if k == 0 or sum(1 for v in want if _defined_finite(v)) < MIN_DEFINED: continue
            try: got = _paths(mf, ser, k, poison=False)
            except Exception as e: return {"status": MISMATCH, "why": "R105 %s challenge: producer raised %s" % (kind, type(e).__name__)}
            got.pop("_challenges", None); d = {p: next((i for i in range(k) if B(got[p][i]) != B(want[i])), None) if len(got[p]) == k else -1 for p in PATHS}; d = {p: i for p, i in d.items() if i is not None}
            if d: return {"status": MISMATCH, "why": "R105 %s challenge: differences at %s" % (kind, d)}
            break
    return None
def check_required(mf, series, paths=PATHS):
    """R105: `check` (UNCHANGED: the committed R99-R103 traces name its call edges) followed, ONLY on the required-gate path, by the order-sensitive / perfect-square challenges"""
    r = check(mf, series, paths)
    if r.get("status") == VERIFIED:
        a = _adversarial(mf, list(series))
        if a: r = dict(r, status=a["status"], why=a["why"], adversarial=a["why"])
    return r
class PositiveGate:
    """R104 (SIM; opt-in; imports no test): the independent POSITIVE-COMPARISON gate for the Tracker maintenance paths (accepted, pinned, scheduled and renewal: `reverification.reverify_*` / `reverify_scheduler` `positive=`).
    WHY. A verifier PASS over a record whose recomputation only MATCHES REFUSALS (a program that never produces a defined finite value over the series), or that has no usable output or no supplied series, was recorded as Health while the numeric check of this module said NO_POSITIVE_ORACLE_HELD: Health and numeric disagreed (R103 `r104_repro_before.txt`).
    `gate(subject, manifest_hash, store, manifest)` -> None (the positive comparison is ESTABLISHED: `check` returned VERIFIED over the supplied series) or a problem string. `series_for(subject)` is SUPPLIED from outside (a SIM stand-in for the raw rows; no governed oracle is appointed); `exempt` is an explicit, caller-supplied set of subjects for which no positive comparison is required (a LEGITIMATE exemption: it is labelled `EXEMPT_NO_POSITIVE_COMPARISON_REQUIRED` in `exempted` and never turns a problem into a pass for any other subject)."""
    ART = "SIMULATION/artifact/"
    def __init__(self, series_for, exempt=frozenset()):
        if not callable(series_for) or not isinstance(exempt, (set, frozenset)): raise Refusal("gate", code="SIM_POSITIVE_GATE_MALFORMED_HELD")
        self._sf = series_for; self._ex = frozenset(exempt); self.exempted = []; self.calls = []
    def __call__(self, subject, manifest_hash, store, manifest=None):
        self.calls.append(subject)
        if subject in self._ex: self.exempted.append(subject); return None
        mf = None
        if manifest is not None: mf = getattr(manifest, "data", None)
        if mf is None and store is not None and isinstance(manifest_hash, str):
            import json as _j
            from ..storage.keys import artifact_key
            for k in (artifact_key(manifest_hash), self.ART + manifest_hash):      # the wrapped SimulationStore adds its own prefix; a raw store holds the prefixed key
                try: got = store.get(k); mf = _j.loads(got[0]) if got is not None else None
                except Exception: mf = None
                if type(mf) is dict: break
        if type(mf) is not dict: return "POSITIVE_MANIFEST_UNAVAILABLE"
        series = self._sf(subject)
        if type(series) is not dict or not series: return "POSITIVE_SERIES_UNSUPPLIED"
        r = check(mf, series)
        return None if r["status"] == VERIFIED else str(r["status"])

class RequiredGate:
    """R105/R106 item 4 (SIM; imports no test): the REQUIRED positive-L2 gate, bound to a backend with `reverification.require_positive`. KIND = SIM_REQUIRED_GATE_V1 (a bare callable is not accepted as a required gate). Evidence must be ADMITTED first (`admit(subject, manifest, series, label)`) and is bound to (subject, manifest digest, feature version, series digest). R106: admission and exemption are accepted only through an INDEPENDENT `resolver` port supplied at construction: `resolver.provenance(subject, series_digest, label) -> True` (a source that really issued that series for that subject) and `resolver.exemption(subject, reference) -> True` (an adjudication that really names that subject); both are RE-RESOLVED at every use (revocable), and without a resolver nothing can be admitted or exempted (arbitrary text is not evidence). Optional `resolver.known_answers(subject) -> {"series":..., "expected":[...]}` gives labelled independent expected outputs compared bit for bit with the PRODUCER (the only thing that can tell a producer and a reference that are wrong TOGETHER); `require_known_answers=True` holds when none exists. LABEL: SIM_INDEPENDENT_INPUTS_NOT_AN_APPOINTED_ORACLE."""
    LABEL = "SIM_INDEPENDENT_INPUTS_NOT_AN_APPOINTED_ORACLE"
    KIND = "SIM_REQUIRED_GATE_V1"
    def __init__(self, series_for, resolver=None, require_known_answers=False):
        if not callable(series_for) or type(require_known_answers) is not bool: raise Refusal("gate", code="SIM_POSITIVE_GATE_MALFORMED_HELD")
        self._sf = series_for; self._res = resolver; self._rka = require_known_answers; self._adm = {}; self._ex = {}; self.exempted = []; self.calls = []; self.evaluations = 0
    @staticmethod
    def _dg(obj):
        import hashlib, json as _j
        return hashlib.sha256(_j.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=True).encode()).hexdigest()
    def _resolve(self, name, *a):
        f = getattr(self._res, name, None)
        try: return f is not None and f(*a) is True
        except Exception: return False
    def admit(self, subject, manifest, series, label):
        if type(subject) is not str or not subject or type(label) is not str or not label or type(series) is not dict or not series: raise Refusal("admission", code="SIM_POSITIVE_ADMISSION_MALFORMED_HELD")
        mf = getattr(manifest, "data", manifest)
        if type(mf) is not dict: raise Refusal("admission", code="SIM_POSITIVE_ADMISSION_MALFORMED_HELD")
        if not self._resolve("provenance", subject, self._dg(series), label): raise Refusal("admission", code="SIM_POSITIVE_ADMISSION_UNRESOLVED_HELD")
        self._adm[subject] = (self._dg(mf), mf.get("feature_version"), self._dg(series), label)
    def adjudicate_exemption(self, subject, reference):
        if type(subject) is not str or not subject or type(reference) is not str or not reference: raise Refusal("exemption", code="SIM_POSITIVE_EXEMPTION_UNADJUDICATED_HELD")
        if not self._resolve("exemption", subject, reference): raise Refusal("exemption", code="SIM_POSITIVE_EXEMPTION_UNADJUDICATED_HELD")
        self._ex[subject] = reference
    def __call__(self, subject, manifest_hash, store, manifest=None):
        self.calls.append(subject)
        if subject in self._ex:
            if not self._resolve("exemption", subject, self._ex[subject]): return "POSITIVE_EXEMPTION_NOT_CURRENT"      # revoked or never resolved
            self.exempted.append((subject, self._ex[subject])); return None
        adm = self._adm.get(subject)
        if adm is None: return "POSITIVE_SUBJECT_NOT_ADMITTED"
        mf = getattr(manifest, "data", None) if manifest is not None else None
        if mf is None and store is not None and isinstance(manifest_hash, str):
            import json as _j
            from ..storage.keys import artifact_key
            for k in (artifact_key(manifest_hash), PositiveGate.ART + manifest_hash):
                try: got = store.get(k); mf = _j.loads(got[0]) if got is not None else None
                except Exception: mf = None
                if type(mf) is dict: break
        if type(mf) is not dict: return "POSITIVE_MANIFEST_UNAVAILABLE"
        if self._dg(mf) != adm[0] or mf.get("feature_version") != adm[1]: return "POSITIVE_MANIFEST_NOT_THE_ADMITTED_ONE"
        try: series = self._sf(subject)
        except Exception: return "POSITIVE_SERIES_UNREADABLE"
        if type(series) is not dict or not series: return "POSITIVE_SERIES_UNSUPPLIED"
        if self._dg(series) != adm[2]: return "POSITIVE_SERIES_NOT_THE_ADMITTED_RAW_SERIES"
        if not self._resolve("provenance", subject, adm[2], adm[3]): return "POSITIVE_PROVENANCE_NOT_CURRENT"      # revocable: re-resolved at every use
        self.evaluations += 1
        r = check_required(mf, series)
        if r["status"] != VERIFIED: return str(r["status"])
        ka = getattr(self._res, "known_answers", None); ka = ka(subject) if callable(ka) else None
        if ka is None: return "POSITIVE_KNOWN_ANSWER_MISSING" if self._rka else None
        try:
            got = EV.evaluate(Manifest.from_dict(copy.deepcopy(mf)), {nm: list(v) for nm, v in ka["series"].items()}); exp = ka["expected"]
            if len(got) != len(exp) or any(B(g) != B(e) for g, e in zip(got, exp)): return "POSITIVE_KNOWN_ANSWER_MISMATCH"
        except Exception: return "POSITIVE_KNOWN_ANSWER_UNEVALUABLE"
        return None
