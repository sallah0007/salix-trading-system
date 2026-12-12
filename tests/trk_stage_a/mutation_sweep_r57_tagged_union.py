"""Guard-removal sweep for the R57 tagged-union exact-type family (Coder-authored, CODER_AUTHORED_EXECUTION). Runs ONLY in a TEMP COPY of the working tree (never in place; removed on every exit path).
ORDER: (1) an unmutated BASELINE must pass (rc 0, tests ran, 0 failures/errors) - otherwise NO mutant is executed and the run FAILS; (2) each mutant replaces ONE guard (pattern must match exactly once, else PATTERN_MISSING = not executed).
CLASSIFICATION uses the pytest return code and the junit XML (structured), never the console summary line:
  SURVIVED          rc 0, same test count as baseline, no failures.
  KILLED_ASSERTION  >=1 testcase failed with an ASSERTION-class failure (message 'assert ...' / 'AssertionError...' / 'Failed: DID NOT RAISE ...') and NO collection/setup/internal error.
  KILLED_EXCEPTION  failures exist but none is assertion-class (e.g. TypeError inside a test): detected, but NOT assertion evidence.
  ERROR             any <error> element (collection/setup), rc not in (0,1), missing/unparseable junit, or a test count that differs from baseline.
  TIMEOUT           the subprocess exceeded the limit.   PATTERN_MISSING  not executed.
Population semantics: EXECUTED = testcases - skipped. The baseline needs executed > 0 (an all-skipped / no-test baseline is not a baseline); legitimate baseline skips are ALLOWED but their count is recorded, and a mutant whose testcase or skipped count differs from the
baseline is ERROR (a mutant must not silently skip previously exercised checks). Bytecode: copied caches are NOT used - the temp copy excludes __pycache__/*.pyc and every run points PYTHONPYCACHEPREFIX/-X pycache_prefix at a fresh EMPTY directory (-B only stops WRITES;
a same-size same-mtime source change would otherwise load a stale .pyc). The caller tree is never modified.
Population IDENTITY: the executed/skipped counts are not enough (a skip-swap or a collection substitution keeps the totals). Each junit testcase has the LOSSLESS identity pair (classname, name) (non-blank, unique; at most one outcome node per testcase, else the report is AMBIGUOUS); the BASELINE's collected set, skipped set and (hence) executed set must equal the
mutant's EXACTLY, else ERROR. Fail-closed identity policy: a testcase with a missing/empty name, or a duplicated identity within one report, makes the report AMBIGUOUS (ids_ok False): an ambiguous baseline is not a baseline; an ambiguous MUTANT report is ERROR even when its identities equal the baseline's (explicit guard: contradictory outcome nodes keep identities equal). A mutating assertion is
therefore evidence only for tests that executed in the baseline (same identity, same status).
Overall success (exit 0) requires: baseline passing AND every mutant KILLED_ASSERTION. Usage: python3 tests/trk_stage_a/mutation_sweep_r57_tagged_union.py"""
import subprocess, shutil, sys, os, tempfile, xml.etree.ElementTree as ET
from collections import Counter

ASSERTION, EXCEPTION = "KILLED_ASSERTION", "KILLED_EXCEPTION"

def failure_class(message):
    """-> ('assertion'|'exception', class-token) from the first line of a junit <failure> message. The class TOKEN (text before the first ':') must be EXACTLY `AssertionError` (or `Failed` with the pytest 'DID NOT RAISE' text); a rewritten
    assert shows as 'assert ...'. An exception merely NAMED with an AssertionError prefix (AssertionErrorLike, a subclass shown unqualified, ...) is an exception, not assertion evidence. Limit: an AssertionError raised by the code under test is
    indistinguishable from a test assertion in junit."""
    first = (message or "").split("\n", 1)[0].strip()
    token = first.split(":", 1)[0].strip()
    if first.startswith("assert ") or token == "AssertionError": return "assertion", ("assert" if first.startswith("assert ") else token)
    if token == "Failed" and first.startswith("Failed: DID NOT RAISE"): return "assertion", "Failed"
    return "exception", (token or "?")[:60]

def summarize_junit(path):
    """-> dict or None when absent/unparseable. IDENTITY is the LOSSLESS pair (classname, name) - never a joined string (a separator inside a name cannot collide with a different split). Policy for this pytest population: classname AND name must be
    non-blank, the pair must be unique within the report, and a testcase may carry AT MOST ONE outcome node (<failure>/<error>/<skipped>): repeated or contradictory outcome nodes (e.g. skipped AND failure) make the report AMBIGUOUS (ids_ok False).
    Failures/errors/skips are only counted from well-formed testcases, and assertion credit exists only for a testcase that actually EXECUTED (no <skipped>)."""
    try: root = ET.parse(path).getroot()
    except Exception: return None
    tests = fails = errs = skips = 0; a = x = 0; classes = Counter(); collected = []; skipped_ids = []; ids_ok = True
    for tc in root.iter("testcase"):
        tests += 1; cn, nm = tc.get("classname"), tc.get("name"); ident = (cn if cn is not None else "", nm if nm is not None else "")
        if not (cn or "").strip() or not (nm or "").strip(): ids_ok = False
        collected.append(ident)
        outcomes = [c for c in tc if c.tag in ("failure", "error", "skipped")]
        if len(outcomes) > 1: ids_ok = False; continue                      # repeated/contradictory outcome nodes: nothing from this testcase is evidence
        for c in outcomes:
            if c.tag == "failure":
                fails += 1; kind, cls = failure_class(c.get("message")); classes[cls] += 1
                if kind == "assertion": a += 1
                else: x += 1
            elif c.tag == "error": errs += 1; classes["<error:" + (c.get("message") or "")[:40].split("\n")[0] + ">"] += 1
            elif c.tag == "skipped": skips += 1; skipped_ids.append(ident)
    if len(set(collected)) != len(collected): ids_ok = False                          # duplicated identity: ambiguous population
    return dict(ids_ok=ids_ok, collected_ids=tuple(sorted(collected)), skipped_ids=tuple(sorted(skipped_ids)), tests=tests, executed=tests - skips, failures=fails, errors=errs, skipped=skips,
                assertion_failures=a, exception_failures=x, classes=dict(classes))

def population_digest(summ):
    """Unambiguous digest of the population: sha256 over the canonical JSON of sorted [classname, name, 'RUN'|'SKIP'] triples (JSON quoting makes any separator character harmless)."""
    import hashlib, json
    sk = set(summ.get("skipped_ids") or ())
    return hashlib.sha256(json.dumps(sorted([cn, nm, "SKIP" if (cn, nm) in sk else "RUN"] for cn, nm in (summ.get("collected_ids") or ())), separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()

def run_pytest(cwd, files, timeout, junit):
    """-> (returncode|None, timed_out, stdout_tail). Every run gets a fresh EMPTY bytecode cache prefix (read AND write are redirected there), so no copied or stale .pyc can supply code."""
    cache = tempfile.mkdtemp(prefix="r57_pyc_empty_")
    try:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=cache)
        r = subprocess.run([sys.executable, "-B", "-X", "pycache_prefix=" + cache, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-W", "ignore", "--junitxml=" + junit, *files], cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, False, (r.stdout or "")[-400:]
    except subprocess.TimeoutExpired: return None, True, ""
    finally: shutil.rmtree(cache, ignore_errors=True)

def classify(rc, timed_out, summ, baseline):
    """baseline: the baseline junit summary (tests/skipped population). A mutant run whose testcase OR skipped count differs from it is ERROR."""
    if timed_out: return "TIMEOUT"
    if summ is None or rc not in (0, 1): return "ERROR"
    if summ["errors"] or summ["tests"] != baseline["tests"] or summ["skipped"] != baseline["skipped"]: return "ERROR"
    if not summ["ids_ok"] or summ["collected_ids"] != baseline["collected_ids"] or summ["skipped_ids"] != baseline["skipped_ids"]: return "ERROR"      # same collected AND same skipped/executed testcase identities
    if rc == 0: return "SURVIVED" if summ["failures"] == 0 else "ERROR"
    if summ["failures"] == 0: return "ERROR"                       # rc 1 without a recorded failure is not a kill
    return ASSERTION if summ["assertion_failures"] >= 1 else EXCEPTION

def copy_tree(root, tmp, dirs=("stage_a", "tests", "tracker_component", "tracker_identity", "population", "tools")):
    """Copy the sources WITHOUT any bytecode cache (the caller tree's caches are neither read nor changed)."""
    for d in dirs:
        if os.path.isdir(os.path.join(root, d)): shutil.copytree(os.path.join(root, d), os.path.join(tmp, d), ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))

def run_sweep(work, files, mutants, timeout=600):
    """work: an ALREADY-COPIED tree (mutated in place there, restored in finally). -> (baseline_ok, baseline_summary, results[list of dict])."""
    jb = os.path.join(work, "_baseline.xml"); rc, to, tail = run_pytest(work, files, timeout, jb); bs = summarize_junit(jb)
    ok = (not to) and rc == 0 and bs is not None and bs["executed"] > 0 and bs["ids_ok"] and bs["failures"] == 0 and bs["errors"] == 0
    base = dict(rc=rc, timed_out=to, summary=bs, ok=ok)
    results = []
    if not ok:
        return False, base, [dict(name=n, status="NOT_EXECUTED_BASELINE_NOT_PASSING") for n, *_ in mutants]
    for i, (name, f, old, new) in enumerate(mutants):
        p = os.path.join(work, f); src = open(p).read()
        if src.count(old) != 1: results.append(dict(name=name, status="PATTERN_MISSING", matches=src.count(old))); continue
        open(p, "w").write(src.replace(old, new)); jm = os.path.join(work, "_m%d.xml" % i)
        try: rc, to, tail = run_pytest(work, files, timeout, jm); summ = summarize_junit(jm)
        finally: open(p, "w").write(src)
        results.append(dict(name=name, status=classify(rc, to, summ, bs), rc=rc, summary=summ))
    return True, base, results

def overall_ok(baseline_ok, results): return bool(baseline_ok) and bool(results) and all(r["status"] == ASSERTION for r in results)

FILES=["tests/trk_stage_a/test_r57_tagged_union_exact_type_family.py","tests/trk_stage_a/test_r57_tagged_union_arity_parity.py","tests/trk_stage_a/test_r57_tagged_union_readback_callers.py","tests/trk_stage_a/test_schema_annex.py","tests/trk_stage_a/test_r27_binding.py"]
M=[
("independent._tagged exact tuple/str tag","stage_a/schema/independent.py",'if type(v) is not tuple or not v or type(v[0]) is not str: raise ValueError("tag")','if not v: raise ValueError("tag")'),
("independent._tagged ENUM set exact str","stage_a/schema/independent.py",'and type(v[1]) is str: return b"\\x01"',': return b"\\x01"'),
("independent.status effective exact tuple/str tag","stage_a/schema/independent.py",'if type(e) is not tuple or not e or type(e[0]) is not str: raise ValueError("effective")','if not e: raise ValueError("effective")'),
("independent.status effective arity","stage_a/schema/independent.py",'if e[0] == "STEP" and len(e) == 2:','if e[0] == "STEP":'),
("binding view exact tuple/str tag","stage_a/gateway/binding.py",'if type(v) is not tuple or not v or type(v[0]) is not str: raise Refusal("omission tag", code="OMISSION_MALFORMED")','if not (isinstance(v, tuple) and v): raise Refusal("omission tag", code="OMISSION_MALFORMED")'),
("binding view enum payload exact str","stage_a/gateway/binding.py",'if tag == "ENUM" and len(v) == 3 and (type(v[1]) is not str or type(v[2]) is not str): raise Refusal("omission enum payload", code="OMISSION_MALFORMED")','pass'),
("binding view omissions exact-tuple container","stage_a/gateway/binding.py",'if type(d["omissions_exclusions_reason_codes"]) is not tuple: raise Refusal("omissions container", code="OMISSION_MALFORMED")','if False: raise Refusal("omissions container", code="OMISSION_MALFORMED")'),
("producer delivered_bytes omissions exact-tuple container","stage_a/schema/objects.py",'if type(d.omissions_exclusions_reason_codes) is not tuple:','if False:'),
("producer tagged exact tuple","stage_a/schema/encoding.py",'if type(v) is not tuple or not v: raise Refusal("tagged union must be a non-empty tuple", code="BAD_TAGGED_UNION")','if not v: raise Refusal("tagged union must be a non-empty tuple", code="BAD_TAGGED_UNION")'),
("producer tagged ENUM exact-str payload","stage_a/schema/encoding.py",'if type(v[1]) is not str or type(v[2]) is not str: raise Refusal("ENUM set/symbol must be exact str", code="BAD_TAGGED_UNION")','pass'),
("producer tagged exact-str tag ENUM","stage_a/schema/encoding.py",'if type(tag) is str and tag == "ENUM" and len(v) == 3:','if tag == "ENUM" and len(v) == 3:'),
("producer tagged ENUM arity","stage_a/schema/encoding.py",'and tag == "ENUM" and len(v) == 3:','and tag == "ENUM":'),
("producer tagged REF arity","stage_a/schema/encoding.py",'tag == "REF" and len(v) == 2:','tag == "REF":'),
("producer _effective exact tuple","stage_a/schema/objects.py",'if type(e) is not tuple or not e: raise Refusal("effective_from must be a non-empty tuple", code="BAD_TAGGED_UNION")','if not e: raise Refusal("effective_from must be a non-empty tuple", code="BAD_TAGGED_UNION")'),
("producer _effective exact-str tag STEP","stage_a/schema/objects.py",'if type(tag) is str and tag == "STEP" and len(e) == 2:','if tag == "STEP" and len(e) == 2:'),
("producer _effective INTERVAL arity","stage_a/schema/objects.py",'tag == "INTERVAL" and len(e) == 3:','tag == "INTERVAL":'),
]

def main():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    tmp = tempfile.mkdtemp(prefix="r57_tag_sweep_"); code = 1
    try:
        copy_tree(root, tmp)
        bok, base, res = run_sweep(tmp, FILES, M)
        bs = base["summary"] or {}; print("BASELINE_FIRST ok=%s rc=%s tests=%s executed=%s skipped=%s failures=%s errors=%s" % (base["ok"], base["rc"], bs.get("tests"), bs.get("executed"), bs.get("skipped"), bs.get("failures"), bs.get("errors")) + " ids_ok=%s population_sha256=%s" % (bs.get("ids_ok"), population_digest(bs) if bs else None))
        for r in res:
            sm = r.get("summary") or {}
            print("%-18s | %-52s | rc=%s | tests=%s executed=%s skipped=%s assertion=%s exception=%s errors=%s | %s" % (r["status"], r["name"], r.get("rc"), sm.get("tests"), sm.get("executed"), sm.get("skipped"), sm.get("assertion_failures"), sm.get("exception_failures"), sm.get("errors"), sm.get("classes") if sm else {k: v for k, v in r.items() if k not in ("name", "status")}))
        print("EXECUTED %d / KILLED_ASSERTION %d" % (sum(1 for r in res if r["status"] not in ("PATTERN_MISSING", "NOT_EXECUTED_BASELINE_NOT_PASSING")), sum(1 for r in res if r["status"] == ASSERTION)))
        code = 0 if overall_ok(bok, res) else 1
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return code

if __name__ == "__main__": sys.exit(main())
