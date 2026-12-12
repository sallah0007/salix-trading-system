"""R57 amendment 8 (item 5): shared EVIDENCE-QUALITY harness for the scoped mutation sweeps.
A mutant is credited as KILLED only by a GENUINE test detection: the run completed, collected a non-empty set of tests and at least one test FAILED. Failures are classified by the first failure line:
KILLED_ASSERTION (an assertion/subtest failure or an explicit expected-refusal mismatch) vs KILLED_EXCEPTION_ONLY (every failure is an unexpected exception: reported, never silently counted as an intended catch).
A timeout, a collection/import error (rc 2), a usage error, a zero-test run or a crashed interpreter is INVALID and counts as NOT killed. The BASELINE and the FINAL (after every mutant was restored) must each be clean (rc 0, at least one passed, nothing failed/errored); otherwise the sweep exits non-zero.
Run ALONE: a sweep rewrites source files, so two sweeps in one working tree race. After a sweep run `git status --short stage_a` (must be empty)."""
import os, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
def _count(text, word):
    m = re.search(r"(\d+) %s" % word, text.splitlines()[-1] if text.strip() else ""); return int(m.group(1)) if m else 0
def run(tests, timeout=420):
    """-> dict(kind, rc, passed, failed, errors, assertions, exceptions). kind: CLEAN | FAILED | INVALID."""
    try: p = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-rfE", "--tb=short", "-p", "no:cacheprovider", *tests], cwd=ROOT, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    except subprocess.TimeoutExpired: return dict(kind="INVALID", why="TIMEOUT", rc=None, passed=0, failed=0, errors=0, assertions=0, exceptions=0)
    out = p.stdout + p.stderr; last = [l for l in out.splitlines() if l.strip()][-1] if out.strip() else ""
    passed, failed, errors = _count(last, "passed"), _count(last, "failed"), _count(last, "error")
    lines = [l for l in out.splitlines() if l.startswith(("FAILED ", "SUBFAILED"))]; asserts = sum(1 for l in out.splitlines() if re.match(r"^E\s+(AssertionError|assert )", l)); exc = max(0, len(lines) - asserts) if asserts == 0 else 0
    if not asserts: exc = len(lines)
    base = dict(rc=p.returncode, passed=passed, failed=failed, errors=errors, assertions=asserts, exceptions=exc)
    if p.returncode == 0: return dict(base, kind="CLEAN" if passed > 0 and not failed and not errors else "INVALID", why="" if passed > 0 else "NO_TESTS_RAN")
    if p.returncode == 1 and failed > 0 and not errors and passed + failed > 0: return dict(base, kind="FAILED", why="")
    return dict(base, kind="INVALID", why="RC%s_ERRORS%d_COLLECTION_OR_USAGE" % (p.returncode, errors))
def classify(r):
    if r["kind"] == "FAILED": return "KILLED_ASSERTION" if r["assertions"] > 0 else "KILLED_EXCEPTION_ONLY"
    return "NOT_KILLED" if r["kind"] == "CLEAN" else "INVALID_" + r["why"]
def sweep(mutants, tests, apply=None, label="sweep", timeout=420):
    """mutants: [(relative_file, old, new)] where `new` may be a callable(original_text) -> mutated_text (for the n-th occurrence or a compiling variant). `apply(original_text, old, new)` may supply a compiling variant (default: replace the first occurrence). Returns the process exit code."""
    base = run(tests, timeout); print("BASELINE %s" % base)
    if base["kind"] != "CLEAN": print("BASELINE NOT CLEAN: sweep void"); return 2
    res = []
    for i, (f, a, b) in enumerate(mutants):
        p = ROOT / f; o = p.read_text()
        if o.count(a) < 1: print("MUTANT %2d PATTERN_NOT_FOUND %s" % (i, a[:70].replace("\n", " "))); res.append("PATTERN_NOT_FOUND"); continue
        try:
            p.write_text(b(o) if callable(b) else (apply(o, a, b) if apply else o.replace(a, b, 1))); c = classify(run(tests, timeout))
        finally: p.write_text(o)
        print("mutant %2d %-24s %s" % (i, c, a[:70].replace("\n", " "))); res.append(c)
    final = run(tests, timeout); print("FINAL %s" % final)
    ok_kill = [r for r in res if r == "KILLED_ASSERTION"]; exc = [r for r in res if r == "KILLED_EXCEPTION_ONLY"]; bad = [r for r in res if not r.startswith("KILLED")]
    print("%s: %d mutants, %d killed by assertion, %d killed by exception only, %d NOT credited (survived/invalid/pattern)" % (label, len(res), len(ok_kill), len(exc), len(bad)))
    return 2 if final["kind"] != "CLEAN" else (1 if bad else 0)
