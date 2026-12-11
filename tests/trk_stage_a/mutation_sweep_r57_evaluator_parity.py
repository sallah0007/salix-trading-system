"""R57 scoped mutation sweep (two mutants deliberately omitted as EQUIVALENT: neutering ONLY `reference_outcome_admissible` is redundant with the receipt shape check plus text equality (both guards are load-bearing together: see the widened-taxonomy mutant); and the mean quotient of a finite sum by n>=1 cannot be non-finite, so removing its finiteness check has no observable effect): the independent reference evaluator's window/deferred-failure logic (stage_a/tracker/verification/independent_traversal.py). Honest accounting through mutation_sweep_common (baseline first; assertion vs in-test-exception kills; missing patterns are NOT executed).
Also omitted as EQUIVALENT: the shape sub-checks of `_probe_result_wellformed` (extra keys, list element form, tuple-for-list), which are subsumed by exact equality against an admissible reference result (kept as receipt self-validation).
Also omitted as EQUIVALENT: each half of `comparable = wf and ref_ok` alone (an admissible-receipt shape plus text equality already implies an admissible reference category, and an admissible reference plus equality already implies a well-formed receipt); the conjunction is kept as explicit defence in depth, and removing the gating itself IS killed.
Usage: python tests/trk_stage_a/mutation_sweep_r57_evaluator_parity.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from mutation_sweep_common import sweep
F = "stage_a/tracker/verification/independent_traversal.py"
T = ["tests/trk_stage_a/test_r57_evaluator_window_failure_parity.py", "tests/trk_stage_a/test_r57_receipt_category_boundary.py", "tests/trk_stage_a/test_r46_lazy_parity.py", "tests/trk_stage_a/test_r47_select_incremental.py", "tests/trk_stage_a/test_r45_select_compare.py", "tests/trk_stage_a/test_r11_arithmetic.py", "tests/trk_stage_a/test_verifier_independence.py"]
M = [
 (F, "if x is None: out = None; break", "if x is None: continue", "window: a missing element does not decide"),
 (F, "if isinstance(x, _Fail): out = x; break", "if isinstance(x, _Fail): out = _Fail(\"DOMAIN_FAILURE\"); break", "window: failure class erased to DOMAIN_FAILURE"),
 (F, "if isinstance(nxt, _Fail): out = nxt; break", "if isinstance(nxt, _Fail): out = None; break", "window: non-finite partial sum treated as missing"),
 (F, "nxt = _guard(lambda acc=acc, x=x: _fin(acc + _z(x)))", "nxt = _guard(lambda acc=acc, x=x: acc + _z(x))", "window: partial sum not checked finite"),
 (F, "def _first_fail(xs):\n    \"\"\"The first deferred failure in ascending/argument order (the order in which the evaluators demand their inputs), else None.\"\"\"\n    return next((x for x in xs if isinstance(x, _Fail)), None)", "def _first_fail(xs):\n    \"\"\"x\"\"\"\n    return next((x for x in reversed(xs) if isinstance(x, _Fail)), None)", "argument-order failure picks the LAST failure"),
 (F, "raise RefEvalError(classes.pop())", "raise RefEvalError(\"DOMAIN_FAILURE\")", "output failure class erased to DOMAIN_FAILURE"),
 (F, "if len(classes) != 1: raise RefEvalError(\"MIXED_FAILURE_CLASSES\")", "if False: raise RefEvalError(\"MIXED_FAILURE_CLASSES\")", "mixed classes not failed closed"),
 (F, "if not lazy: raise\n            return _Fail(str(e))", "if True: raise", "failures never deferred under select"),
 (F, "elif isinstance(c, _Fail): res.append(c)", "elif isinstance(c, _Fail): res.append(None)", "select: failing condition treated as missing"),
 (F, "res.append(v if v is None or isinstance(v, _Fail) else _z(v))", "res.append(None if isinstance(v, _Fail) else (v if v is None else _z(v)))", "select: a taken failing branch is dropped"),
 ('stage_a/tracker/verification/stateful_verifier.py', 'return set(v) == {"error"} and type(v["error"]) is str and v["error"] in _ADMISSIBLE_PROBE_ERRORS', 'return set(v) == {"error"} and type(v["error"]) is str', 'receipt: category membership not checked'),
 ('stage_a/tracker/verification/stateful_verifier.py', '_ADMISSIBLE_PROBE_ERRORS = ("NON_FINITE", "DOMAIN_FAILURE")', '_ADMISSIBLE_PROBE_ERRORS = ("NON_FINITE", "DOMAIN_FAILURE", "MIXED_FAILURE_CLASSES")', 'taxonomy widened to the internal mixed diagnostic (both guards)'),
 ('stage_a/tracker/verification/stateful_verifier.py', 'chk("equivalence_" + name, comparable and isinstance(got, list) and got == ref)', 'chk("equivalence_" + name, isinstance(got, list) and got == ref)', 'finite vector equivalence ignores shape'),
 ('stage_a/tracker/verification/stateful_verifier.py', 'chk("equivalence_" + name, comparable and got == ref,', 'chk("equivalence_" + name, got == ref,', 'error-outcome equivalence not gated on comparability (L2 PASS on matching internal text)'),
]
sys.exit(sweep(M, T))
