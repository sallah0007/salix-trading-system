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
import ast, os, pathlib, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[2]
INFRA = ("ImportError", "ModuleNotFoundError", "SyntaxError", "IndentationError", "TabError")
_TOKEN = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*)(:|$)")
def _etype(el):
    """EXACT exception class of one junit failure/error element, from STRUCTURED evidence only: the report's first `E ` line (pytest-rewritten asserts start `assert ` and are AssertionError) and/or the element's `type` attribute. Both present and different, a token followed by anything but ':' / end (`AssertionError (other)`), or neither present (a bare message is NOT evidence) => 'UNKNOWN', which the caller refuses. An ImportError whose MESSAGE says `assert false` is an ImportError."""
    first = next((l[1:].strip() for l in (el.text or "").splitlines() if l.startswith("E ")), None)
    from_e = None
    if first is not None:
        if first == "assert" or first.startswith("assert "): from_e = "AssertionError"
        else:
            m = _TOKEN.match(first); from_e = m.group(1).rsplit(".", 1)[-1] if m else "UNKNOWN"
    ty = (el.get("type") or "").strip(); from_t = ty.rsplit(".", 1)[-1] if ty else None
    if from_e is None and from_t is None: return "UNKNOWN"
    if from_e is not None and from_t is not None and from_e != from_t: return "UNKNOWN"
    return from_e if from_e is not None else from_t
def parse(xml_path, rc):
    """Structured parse of ONE junit report -> run-result dict (see `run`). Identities are the structured pair (classname, name): a missing/empty classname or name, a duplicate pair, a testcase carrying both a verdict and a skip, an unreadable report, or a failure whose class cannot be read from structured evidence is INVALID (never a kill)."""
    empty = dict(passed=0, failed=0, errors=0, skipped=0, ids=frozenset(), skipped_ids=frozenset(), types=[], rc=rc)
    try: root = ET.parse(xml_path).getroot()
    except Exception: return dict(empty, kind="INVALID", why="NO_REPORT_RC%s" % rc)
    ids, skipped_ids, types, passed, failed, errors, skipped = [], set(), [], 0, 0, 0, 0
    for tc in root.iter("testcase"):
        cn, nm = tc.get("classname"), tc.get("name")
        if not (isinstance(cn, str) and cn and isinstance(nm, str) and nm): return dict(empty, kind="INVALID", why="MALFORMED_TESTCASE_IDENTITY")
        tid = (cn, nm); ids.append(tid)
        bad = [c for c in tc if c.tag in ("failure", "error")]; sk = [c for c in tc if c.tag == "skipped"]
        if bad and sk: return dict(empty, kind="INVALID", why="MALFORMED_SKIPPED_AND_FAILED_IN_ONE_TESTCASE")
        if bad:
            if any(c.tag == "error" for c in bad): errors += 1
            else: failed += 1
            types += [_etype(c) for c in bad]
        elif sk: skipped += 1; skipped_ids.add(tid)
        else: passed += 1
    base = dict(rc=rc, passed=passed, failed=failed, errors=errors, skipped=skipped, ids=frozenset(ids), skipped_ids=frozenset(skipped_ids), types=types)
    if len(set(ids)) != len(ids): return dict(base, kind="INVALID", why="DUPLICATE_TEST_IDENTITY")
    if "UNKNOWN" in types: return dict(base, kind="INVALID", why="UNREADABLE_OR_CONTRADICTORY_FAILURE_EVIDENCE")
    if rc == 0: return dict(base, kind="CLEAN" if passed > 0 and not failed and not errors else "INVALID", why="" if passed > 0 else "NO_TEST_PASSED_ALL_SKIPPED_OR_EMPTY")
    if any(t in INFRA for t in types) or errors: return dict(base, kind="INVALID", why="INFRASTRUCTURE_" + ",".join(sorted(set(t for t in types if t in INFRA)) or ["ERROR_ELEMENT"]))
    if rc == 1 and failed > 0: return dict(base, kind="FAILED", why="")
    return dict(base, kind="INVALID", why="RC%s" % rc)
def run(tests, timeout=420):
    """-> dict(kind, why, rc, passed, failed, errors, skipped, ids (set of (classname, name)), skipped_ids, types). kind: CLEAN | FAILED | INVALID."""
    fd, xml = tempfile.mkstemp(suffix=".xml"); os.close(fd)
    try:
        try: p = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "--junitxml=" + xml, *tests], cwd=ROOT, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        except subprocess.TimeoutExpired: return dict(passed=0, failed=0, errors=0, skipped=0, ids=frozenset(), skipped_ids=frozenset(), types=[], rc=None, kind="INVALID", why="TIMEOUT")
        return parse(xml, p.returncode)
    finally:
        try: os.unlink(xml)
        except OSError: pass
def _stable(r, baseline):
    """The mutant run executed EXACTLY the baseline's tests with the SAME skip set: a mutant that drops, renames, adds or newly skips a test is not a kill."""
    return baseline is None or (r["ids"] == baseline["ids"] and r["skipped_ids"] == baseline["skipped_ids"])
def classify(r, baseline=None):
    if r["kind"] == "FAILED":
        if not _stable(r, baseline): return "INVALID_UNSTABLE_TEST_SET"
        a = sum(1 for t in r["types"] if t == "AssertionError"); n = len(r["types"])
        return "KILLED_ASSERTION" if a == n else ("KILLED_MIXED" if a else "KILLED_EXCEPTION_ONLY")
    if r["kind"] == "CLEAN": return "INVALID_UNSTABLE_TEST_SET" if not _stable(r, baseline) else "NOT_KILLED"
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
    """mutants: [(relative_file, old, new)] where `new` may be a callable(original_text) -> mutated_text. `apply(original_text, old, new)` may supply a compiling variant (default: replace the first occurrence). Mutated text that does not parse as Python is INVALID, not a kill. Files are read and restored as BYTES (CRLF and every other byte survive) and compared after every mutant."""
    show = lambda r: {k: v for k, v in r.items() if k not in ("ids", "skipped_ids", "types")}
    base = run(tests, timeout); print("BASELINE %s" % show(base), "ids=%d skipped=%d" % (len(base["ids"]), len(base["skipped_ids"])))
    if base["kind"] != "CLEAN" or not base["ids"]: print("BASELINE NOT CLEAN: sweep void"); return 2
    res = []; restored = True
    for i, (f, a, b) in enumerate(mutants):
        p = ROOT / f; ob = p.read_bytes(); o = ob.decode("utf-8")
        if o.count(a) < 1: print("MUTANT %2d PATTERN_NOT_FOUND %s" % (i, a[:70].replace("\n", " "))); res.append("PATTERN_NOT_FOUND"); continue
        try:
            m = b(o) if callable(b) else (apply(o, a, b) if apply else o.replace(a, b, 1))
            try: ast.parse(m) if f.endswith(".py") else None
            except SyntaxError: c = "INVALID_INFRASTRUCTURE:MUTANT_DOES_NOT_COMPILE"
            else: p.write_bytes(m.encode("utf-8")); c = classify(run(tests, timeout), base)
        finally:
            p.write_bytes(ob)
            if p.read_bytes() != ob: restored = False
        print("mutant %2d %-34s %s" % (i, c, a[:70].replace("\n", " "))); res.append(c)
    final = run(tests, timeout); stable = final["kind"] == "CLEAN" and _stable(final, base)
    print("FINAL %s" % show(final), "SAME_TEST_SET_AS_BASELINE=%s" % _stable(final, base), "RESTORED_BYTE_FOR_BYTE=%s" % restored)
    cnt = lambda k: sum(1 for r in res if r == k)
    bad = [r for r in res if not r.startswith("KILLED")]
    print("%s: %d mutants, %d KILLED_ASSERTION, %d KILLED_MIXED, %d KILLED_EXCEPTION_ONLY, %d NOT credited (survived/invalid/pattern: %d survived, %d invalid)" % (label, len(res), cnt("KILLED_ASSERTION"), cnt("KILLED_MIXED"), cnt("KILLED_EXCEPTION_ONLY"), len(bad), cnt("NOT_KILLED"), sum(1 for r in res if r.startswith("INVALID"))))
    return 2 if (not stable or not restored) else (1 if bad else 0)
