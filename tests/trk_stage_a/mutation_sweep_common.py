"""Shared mutation-sweep runner (R57). Honest accounting: a BASELINE run of the named tests must pass first; each mutant is classified KILLED (pytest reports failures), SURVIVED (all pass), PATTERN_MISSING / PATTERN_AMBIGUOUS (the
injection text is absent or not unique in the current source: NOT executed), or ERROR (the mutated source broke collection/import: NOT counted as a kill). Only executed mutants form the denominator; the exit status is 0 only when the baseline
passed, every mutant executed and none survived."""
import os, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]


def _run(tests):
    """-> ("PASS"|"ERROR"|"KILLED_ASSERTION"|"KILLED_EXCEPTION", detail). From the junit report: a <failure> whose message starts with AssertionError is an ASSERTION kill; a <failure> raised as any other exception inside a test is an in-test EXCEPTION kill (a weaker kill: the mutant crashed the
    test rather than being observed wrong); an <error> element (collection/import/setup/teardown) or an unparsable report is ERROR and is never counted as a kill."""
    import tempfile, xml.etree.ElementTree as ET
    with tempfile.TemporaryDirectory() as d:
        x = os.path.join(d, "r.xml")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", "--junitxml=" + x] + list(tests), cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        if r.returncode == 0: return "PASS", ""
        try: root = ET.parse(x).getroot()
        except Exception: return "ERROR", "no junit report"
        errs = list(root.iter("error")); fails = list(root.iter("failure"))
        if errs or not fails: return "ERROR", (errs[0].get("message") if errs else "nonzero exit without a failure element")[:80]
        m = fails[0].get("message") or ""
        return ("KILLED_ASSERTION" if m.startswith("AssertionError") or m.startswith("assert ") else "KILLED_EXCEPTION"), m[:80]


def sweep(mutants, tests):
    """mutants: list of (relative_file, old, new, name)."""
    base = _run(tests)[0]
    print("baseline:", base)
    if base != "PASS": print("BASELINE_FAILED: no mutant executed, no kill/survivor claim is made"); return 3
    killed, survived, missing, errored, kinds = [], [], [], [], {}
    for i, (f, a, b, name) in enumerate(mutants, 1):
        path = ROOT / f; src = path.read_text(); n = src.count(a)
        if n != 1:
            missing.append(name); print("mutant %2d %-18s %s" % (i, "PATTERN_MISSING" if n == 0 else "PATTERN_AMBIGUOUS", name)); continue
        try:
            path.write_text(src.replace(a, b, 1)); res, why = _run(tests)
        finally:
            path.write_text(src)
        if res.startswith("KILLED"): killed.append(name); kinds[res] = kinds.get(res, 0) + 1
        elif res == "PASS": survived.append(name)
        else: errored.append(name)
        print("mutant %2d %-18s %s%s" % (i, "SURVIVED" if res == "PASS" else res, name, ("  [" + why + "]") if why else ""))
    print("denominator=%d executed=%d killed=%d (assertion=%d, in-test exception=%d) survived=%d not_executed(missing/ambiguous)=%d error=%d" % (len(mutants), len(killed) + len(survived), len(killed), kinds.get("KILLED_ASSERTION", 0), kinds.get("KILLED_EXCEPTION", 0), len(survived), len(missing), len(errored)))
    for lbl, xs in (("SURVIVED", survived), ("NOT_EXECUTED", missing), ("ERROR", errored)):
        if xs: print(lbl + ":", xs)
    return 0 if (not survived and not missing and not errored) else 1
