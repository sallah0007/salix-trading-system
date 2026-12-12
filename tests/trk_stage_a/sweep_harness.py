"""R57 amendment 9 (item 5): shared EVIDENCE-QUALITY harness for the scoped mutation sweeps (supersedes the amendment-8 text-line parser).
Results come from a junit XML report, not from scraping the console. A mutant is credited only by a GENUINE detection and the credit is TYPED:
  KILLED_ASSERTION       every failure is an EXACT AssertionError (type name equal to AssertionError; an AssertionErrorGroup, a pytest-subtests wrapper or any other class is NOT an assertion)
  KILLED_MIXED           at least one exact assertion AND at least one other failure
  KILLED_EXCEPTION_ONLY  failures exist and none is an exact assertion (reported, never counted as an intended catch)
  INVALID_INFRASTRUCTURE a collection/usage error, an ImportError/ModuleNotFoundError/SyntaxError/IndentationError failure, a timeout, rc other than 0/1, or zero tests
  INVALID_UNSTABLE_TEST_SET the executed test ids are not a superset of the baseline's (a mutant that silently drops tests is not a kill)
  NOT_KILLED             clean run
The BASELINE must be clean and non-empty; after every mutant the source file is compared byte-for-byte with its original (RESTORATION) and a FINAL clean run must reproduce the baseline test set exactly.
Run ALONE: a sweep rewrites source files, so two sweeps in one working tree race. After a sweep run `git status --short stage_a` (must show only intended edits)."""
import ast, os, pathlib, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[2]
INFRA = ("ImportError", "ModuleNotFoundError", "SyntaxError", "IndentationError", "TabError")
def _etype(el):
    """exact exception class name of a junit failure/error element ('AssertionError: msg' / 'AssertionErrorGroup: ...' / 'assert x == y' -> pytest rewrites to AssertionError)."""
    m = (el.get("message") or "").strip(); t = (el.get("type") or "").strip()
    head = m.split(":", 1)[0].strip() if ":" in m else m.split("\n", 1)[0].strip()
    if head.startswith("assert ") or head == "assert": return "AssertionError"
    if t and t != "Failure": return t.rsplit(".", 1)[-1]
    return head.rsplit(".", 1)[-1] if head.isidentifier() or "." in head else "UNKNOWN"
def run(tests, timeout=420):
    """-> dict(kind, why, rc, passed, failed, errors, executed(frozenset of ids), types(list of exact exception class names of each failing test))."""
    fd, xml = tempfile.mkstemp(suffix=".xml"); os.close(fd)
    try:
        try: p = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "--junitxml=" + xml, *tests], cwd=ROOT, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        except subprocess.TimeoutExpired: return dict(kind="INVALID", why="TIMEOUT", rc=None, passed=0, failed=0, errors=0, executed=frozenset(), types=[])
        executed, types, passed, failed, errors = set(), [], 0, 0, 0
        try: root = ET.parse(xml).getroot()
        except Exception: return dict(kind="INVALID", why="NO_REPORT_RC%s" % p.returncode, rc=p.returncode, passed=0, failed=0, errors=0, executed=frozenset(), types=[])
        for tc in root.iter("testcase"):
            tid = tc.get("classname", "") + "::" + tc.get("name", "").split(" [")[0].split(" (")[0]; executed.add(tid)
            bad = [c for c in tc if c.tag in ("failure", "error")]
            if not bad: passed += 1; continue
            if any(c.tag == "error" for c in bad): errors += 1
            else: failed += 1
            types += [_etype(c) for c in bad]
        base = dict(rc=p.returncode, passed=passed, failed=failed, errors=errors, executed=frozenset(executed), types=types)
        if p.returncode == 0: return dict(base, kind="CLEAN" if passed > 0 and not failed and not errors else "INVALID", why="" if passed > 0 else "NO_TESTS_RAN")
        if any(t in INFRA for t in types) or errors: return dict(base, kind="INVALID", why="INFRASTRUCTURE_" + ",".join(sorted(set(t for t in types if t in INFRA)) or ["ERROR_ELEMENT"]))
        if p.returncode == 1 and failed > 0: return dict(base, kind="FAILED", why="")
        return dict(base, kind="INVALID", why="RC%s" % p.returncode)
    finally:
        try: os.unlink(xml)
        except OSError: pass
def classify(r, baseline=None):
    if r["kind"] == "FAILED":
        if baseline is not None and not baseline["executed"] <= r["executed"]: return "INVALID_UNSTABLE_TEST_SET"
        a = sum(1 for t in r["types"] if t == "AssertionError"); n = len(r["types"])
        return "KILLED_ASSERTION" if a == n else ("KILLED_MIXED" if a else "KILLED_EXCEPTION_ONLY")
    if r["kind"] == "CLEAN":
        return "INVALID_UNSTABLE_TEST_SET" if baseline is not None and r["executed"] != baseline["executed"] else "NOT_KILLED"
    return "INVALID_INFRASTRUCTURE:" + r["why"]
def source_calls(path, qualname, call):
    """AST (not substring) count of calls named `call` (dotted, e.g. 'fs.recover') inside ONE function/method `Class.method` of `path`."""
    tree = ast.parse(pathlib.Path(path).read_text()); cls, _, fn = qualname.partition("."); n = 0
    for c in ast.walk(tree):
        if isinstance(c, ast.ClassDef) and c.name == cls:
            for f in c.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name == fn:
                    for x in ast.walk(f):
                        if isinstance(x, ast.Call) and ast.unparse(x.func) == call: n += 1
    return n
def sweep(mutants, tests, apply=None, label="sweep", timeout=420):
    """mutants: [(relative_file, old, new)] where `new` may be a callable(original_text) -> mutated_text. `apply(original_text, old, new)` may supply a compiling variant (default: replace the first occurrence). Mutated text that does not parse as Python is INVALID, not a kill."""
    base = run(tests, timeout); print("BASELINE %s" % {k: v for k, v in base.items() if k not in ("executed", "types")}, "executed=%d" % len(base["executed"]))
    if base["kind"] != "CLEAN" or not base["executed"]: print("BASELINE NOT CLEAN: sweep void"); return 2
    res = []; restored = True
    for i, (f, a, b) in enumerate(mutants):
        p = ROOT / f; o = p.read_text()
        if o.count(a) < 1: print("MUTANT %2d PATTERN_NOT_FOUND %s" % (i, a[:70].replace("\n", " "))); res.append("PATTERN_NOT_FOUND"); continue
        try:
            m = b(o) if callable(b) else (apply(o, a, b) if apply else o.replace(a, b, 1))
            try: ast.parse(m) if f.endswith(".py") else None
            except SyntaxError: c = "INVALID_INFRASTRUCTURE:MUTANT_DOES_NOT_COMPILE"
            else: p.write_text(m); c = classify(run(tests, timeout), base)
        finally:
            p.write_text(o)
            if p.read_text() != o: restored = False
        print("mutant %2d %-34s %s" % (i, c, a[:70].replace("\n", " "))); res.append(c)
    final = run(tests, timeout); stable = final["kind"] == "CLEAN" and final["executed"] == base["executed"]
    print("FINAL %s" % {k: v for k, v in final.items() if k not in ("executed", "types")}, "executed=%d" % len(final["executed"]), "SAME_TEST_SET_AS_BASELINE=%s" % (final["executed"] == base["executed"]), "RESTORED_BYTE_FOR_BYTE=%s" % restored)
    cnt = lambda k: sum(1 for r in res if r == k)
    bad = [r for r in res if not r.startswith("KILLED")]
    print("%s: %d mutants, %d KILLED_ASSERTION, %d KILLED_MIXED, %d KILLED_EXCEPTION_ONLY, %d NOT credited (survived/invalid/pattern: %d survived, %d invalid)" % (label, len(res), cnt("KILLED_ASSERTION"), cnt("KILLED_MIXED"), cnt("KILLED_EXCEPTION_ONLY"), len(bad), cnt("NOT_KILLED"), sum(1 for r in res if r.startswith("INVALID"))))
    return 2 if (not stable or not restored) else (1 if bad else 0)
