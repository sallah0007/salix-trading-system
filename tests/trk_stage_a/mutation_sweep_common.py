"""Shared mutation-sweep runner (R57). Honest accounting: a BASELINE run of the named tests must pass first; each mutant is classified KILLED (pytest reports failures), SURVIVED (all pass), PATTERN_MISSING / PATTERN_AMBIGUOUS (the
injection text is absent or not unique in the current source: NOT executed), or ERROR (the mutated source broke collection/import: NOT counted as a kill). Only executed mutants form the denominator; the exit status is 0 only when the baseline
passed, every mutant executed and none survived."""
import os, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]


def _run(tests):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x"] + list(tests), cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    out = r.stdout + r.stderr
    if r.returncode == 0: return "PASS"
    return "FAIL" if re.search(r"\d+ failed", out) and not re.search(r"\d+ error", out) else "ERROR"


def sweep(mutants, tests):
    """mutants: list of (relative_file, old, new, name)."""
    base = _run(tests)
    print("baseline:", base)
    if base != "PASS": print("BASELINE_FAILED: no mutant executed, no kill/survivor claim is made"); return 3
    killed, survived, missing, errored = [], [], [], []
    for i, (f, a, b, name) in enumerate(mutants, 1):
        path = ROOT / f; src = path.read_text(); n = src.count(a)
        if n != 1:
            missing.append(name); print("mutant %2d %-16s %s" % (i, "PATTERN_MISSING" if n == 0 else "PATTERN_AMBIGUOUS", name)); continue
        try:
            path.write_text(src.replace(a, b, 1)); res = _run(tests)
        finally:
            path.write_text(src)
        if res == "FAIL": killed.append(name)
        elif res == "PASS": survived.append(name)
        else: errored.append(name)
        print("mutant %2d %-16s %s" % (i, {"FAIL": "KILLED", "PASS": "SURVIVED", "ERROR": "ERROR"}[res], name))
    print("denominator=%d executed=%d killed=%d survived=%d not_executed(missing/ambiguous)=%d error=%d" % (len(mutants), len(killed) + len(survived), len(killed), len(survived), len(missing), len(errored)))
    for lbl, xs in (("SURVIVED", survived), ("NOT_EXECUTED", missing), ("ERROR", errored)):
        if xs: print(lbl + ":", xs)
    return 0 if (not survived and not missing and not errored) else 1
