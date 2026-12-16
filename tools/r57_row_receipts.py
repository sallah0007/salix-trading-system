"""Dated per-file test receipts for the closure map (R58 integrity rewrite 13 Dec 2026; R59 binding 14 Dec 2026). CODER_AUTHORED_EXECUTION: a receipt of one pytest run of the row-pointed test files; it is NOT independent execution and NOT an acceptance.
A receipt is valid only if its raw pytest JUnit report is tied to real file/test identities and is internally consistent. `load` REJECTS (raises Invalid, never repairs): a testcase without a name or classname; a classname that resolves to no file, or to a file that is not a test file (a real SOURCE module such as stage_a.gateway.contracts is not a test file); a (classname, name) listed
twice (duplicate); suite totals (tests, failures+errors, skipped) that disagree with the counted cases (inconsistent); no testsuite or no case (empty).  R59 BINDINGS: (1) COLLECTION: the raw `pytest --collect-only -q` output of the same file list is committed; every executed testcase must be a collected identity (an invented method under a real module is rejected) and every collected identity must have executed; duplicates, foreign lines and a
summary count that disagrees with the listed identities are rejected. (2) EXECUTION: the recorded `argv` must be exactly the canonical command for the receipt's file list (a changed command or file list is rejected). (3) SHA: the runtime head must be a real commit whose blobs for every tested file, and whose stage_a/tracker_component code digest, equal the receipt. (4) SURPLUS: pytest counts every PASSED subtest in the suite `tests`
attribute without emitting a testcase; that surplus is accepted ONLY if the pytest version supports subtests (9 or later, or the pytest-subtests plugin was recorded) AND at least one tested file contains a subtest source (`subTest(` or the `subtests` fixture); it stays recorded, never attributed to a file, and is NOT counted in any per-file or total passed number (LIMIT: its size cannot be proven per file from a single report).
`verify` re-derives everything from the committed raw reports and compares; `staleness` names a receipt whose tested files or code digest no longer match the working tree.
Usage:  python tools/r57_row_receipts.py build <junit.xml> <collect.txt> <runtime_head> <junit_relpath> > receipts.json     |     python tools/r57_row_receipts.py verify receipts.json <junit.xml> <collect.txt>"""
import collections, hashlib, json, pathlib, platform, re, subprocess, sys, xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[1]
class Invalid(Exception): pass
def _file_of(classname, root):
    """(test file, class path) of a JUnit classname; a classname that resolves to no file, or to a file that is not a test file, is foreign."""
    parts = classname.split(".")
    for i in range(len(parts), 0, -1):
        cand = "/".join(parts[:i]) + ".py"
        if (root / cand).is_file():
            if not (cand.startswith("tests/") and pathlib.PurePosixPath(cand).name.startswith("test_")): raise Invalid("NOT_A_TEST_FILE:" + cand)
            return cand, parts[i:]
    raise Invalid("FOREIGN_CLASSNAME:" + classname)
def parse_collected(path):
    """the committed `pytest --collect-only -q` output: one 'file::[Class::]name' identity per line plus the 'N tests collected' summary; anything else that looks like an identity but is not under tests/ is foreign."""
    ids, summary = [], None
    for ln in pathlib.Path(path).read_text().splitlines():
        ln = ln.strip()
        if not ln: continue
        m = re.match(r"^(\d+) tests? collected", ln)
        if m: summary = int(m.group(1)); continue
        if "::" in ln:
            if not (ln.startswith("tests/") and ".py::" in ln): raise Invalid("FOREIGN_COLLECT_LINE:" + ln)
            ids.append(ln)
    if summary is None: raise Invalid("COLLECT_SUMMARY_MISSING")
    if len(set(ids)) != len(ids): raise Invalid("DUPLICATE_COLLECTED")
    if summary != len(ids): raise Invalid("COLLECT_SUMMARY_DISAGREES: summary %d, listed %d" % (summary, len(ids)))
    return ids
def load(xml_path, root=ROOT, collected=None):
    root = pathlib.Path(root)
    try: top = ET.parse(xml_path).getroot()
    except ET.ParseError as e: raise Invalid("MALFORMED_XML:%s" % e)
    suites = [top] if top.tag == "testsuite" else list(top.iter("testsuite"))
    if not suites: raise Invalid("NO_TESTSUITE")
    want = {k: sum(int(s.get(k, "x") if str(s.get(k, "x")).isdigit() else _bad("SUITE_ATTR_" + k)) for s in suites) for k in ("tests", "failures", "errors", "skipped")}
    class Files(collections.defaultdict): unlisted_subtests = 0
    seen, files, n, executed = set(), Files(lambda: {"passed": 0, "skipped": 0, "failed": 0, "ids": [], "skipped_ids": []}), collections.Counter(), []
    for tc in top.iter("testcase"):
        name, cls = tc.get("name"), tc.get("classname")
        if not name or not cls: raise Invalid("TESTCASE_WITHOUT_NAME_OR_CLASSNAME")
        if (cls, name) in seen: raise Invalid("DUPLICATE_TESTCASE:%s::%s" % (cls, name))
        seen.add((cls, name)); f, cpath = _file_of(cls, root); ident = "::".join([f] + cpath + [name]); executed.append(ident)
        bad = tc.find("failure") is not None or tc.find("error") is not None
        kind = "failed" if bad else "skipped" if tc.find("skipped") is not None else "passed"
        files[f][kind] += 1; files[f]["ids"].append(ident); n[kind] += 1
        if kind == "skipped": files[f]["skipped_ids"].append(ident)
        if tc.find("failure") is not None: n["failures"] += 1
        if tc.find("error") is not None: n["errors"] += 1
    total = sum(n[k] for k in ("passed", "skipped", "failed"))
    if total == 0: raise Invalid("NO_TESTCASE")
    got = {"tests": total, "failures": n["failures"], "errors": n["errors"], "skipped": n["skipped"]}
    if {k: v for k, v in got.items() if k != "tests"} != {k: v for k, v in want.items() if k != "tests"} or got["tests"] > want["tests"]: raise Invalid("INCONSISTENT_TOTALS: counted %s, suite says %s" % (got, want))
    files.unlisted_subtests = want["tests"] - got["tests"]      # pytest counts every PASSED subtest in the suite's `tests` attribute without emitting a testcase for it: the surplus is recorded, never attributed to a file and never counted as a passed test of any file
    if collected is not None:
        cset = set(collected); eset = set(executed)
        if eset - cset: raise Invalid("EXECUTED_NOT_COLLECTED:%s" % sorted(eset - cset)[:3])      # an invented method / a testcase the collection never produced
        if cset - eset: raise Invalid("COLLECTED_NOT_EXECUTED:%s" % sorted(cset - eset)[:3])
    return files
def _bad(why): raise Invalid("MALFORMED_SUITE_ATTRIBUTE:" + why)
def _digest(items):
    h = hashlib.sha256()
    for rel, data in sorted(items, key=lambda x: x[0]): h.update(rel.encode() + b"\0" + data + b"\0")
    return h.hexdigest()
def code_digest(root=ROOT):
    root = pathlib.Path(root)
    return _digest([(p.relative_to(root).as_posix(), p.read_bytes()) for d in ("stage_a", "tracker_component") if (root / d).is_dir() for p in (root / d).rglob("*.py") if "__pycache__" not in p.parts])
def _git(root, *a):
    r = subprocess.run(["git", "-C", str(root)] + list(a), capture_output=True)
    if r.returncode: raise Invalid("GIT_FAILED:%s" % " ".join(a))
    return r.stdout
def code_digest_at(head, root=ROOT):
    names = [n for n in _git(root, "ls-tree", "-r", "--name-only", head, "--", "stage_a", "tracker_component").decode().split("\n") if n.endswith(".py")]
    return _digest([(n, _git(root, "show", "%s:%s" % (head, n))) for n in names])
def blob_id(path):
    b = pathlib.Path(path).read_bytes(); return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()      # the git blob id, computed without git
def expected_argv(files, junit_rel): return ["python", "-B", "-m", "pytest"] + sorted(files) + ["-q", "-p", "no:cacheprovider", "--junitxml=" + junit_rel]
def expected_collect_argv(files): return ["python", "-B", "-m", "pytest"] + sorted(files) + ["--collect-only", "-q", "-p", "no:cacheprovider"]
def _subtest_source(root, files):
    return any(re.search(r"subTest\(|\bsubtests\b", (pathlib.Path(root) / f).read_text(errors="replace")) for f in files)
def _subtests_supported(pytest_version, plugins=()):
    try: major = int(str(pytest_version).split(".")[0])
    except ValueError: return False
    return major >= 9 or any(str(p).startswith("pytest-subtests") for p in plugins)
JUNIT_SCHEMA = "pytest-junit-xml-v1"      # R101 item 35: the explicit schema the raw suite must conform to: root `testsuites` or `testsuite`; every `testsuite` ELEMENT (any depth) carries ONE shared ISO-8601 `timestamp` with its UTC offset
HISTORICAL_RECEIPT_DATES = {"49108ece589dc5f29f9e68bb8548e228873fbb9af47beebb32e7d1c0b50e78aa": "2026-12-14", "a500bee2854a690a5605ea4138da8f0922a292877c86bbfb58ea7159f69f1280": "2026-12-16"}      # R102 item 35 (S3): the ORIGINAL historical (raw-suite sha256 -> receipt date) tuples of R99 and R100, preserved; only these may omit `junit_schema` (R100) or the timestamp (R99), and ONLY with their original date: an altered receipt over old raw XML is not a historical receipt
HISTORICAL_NO_TIMESTAMP_JUNIT_SHA256 = {"49108ece589dc5f29f9e68bb8548e228873fbb9af47beebb32e7d1c0b50e78aa": "R99 row receipt (tools/evidence/r99_row_receipt_historical.*): dated by the old build() default 2026-12-14, preserved byte for byte, its date discrepancy NAMED by date_findings and never rewritten"}      # R101 item 35: the ONLY receipts allowed to carry no `junit_timestamp`, pinned by the sha256 of their ORIGINAL raw report (a receipt that merely drops the field, or a fixture that has none, is not one of them)
def junit_suites(xml_path):
    """R101 item 35: -> the list of the ACTUAL `testsuite` elements' timestamps of the raw report, read with a real XML parser (comments, CDATA and text are never elements, so `<!-- <testsuite timestamp=...> -->` is invisible; R100 used a regex over the first 20000 bytes and a comment before the first `<testsuite` spoofed the timestamp and the date check). Raises Invalid: JUNIT_XML_MALFORMED, JUNIT_SCHEMA_UNKNOWN_ROOT, JUNIT_TIMESTAMP_ABSENT (no suite element, or none carries one), JUNIT_TIMESTAMP_CONFLICT (a suite without it next to one with it, or two different ones)."""
    import xml.etree.ElementTree as ET
    try: root = ET.parse(str(xml_path)).getroot()
    except (ET.ParseError, OSError) as e: raise Invalid("JUNIT_XML_MALFORMED:" + type(e).__name__)
    if root.tag not in ("testsuites", "testsuite"): raise Invalid("JUNIT_SCHEMA_UNKNOWN_ROOT:" + str(root.tag)[:30])
    suites = [e for e in root.iter() if e.tag == "testsuite"]
    if not suites: raise Invalid("JUNIT_TIMESTAMP_ABSENT")
    ts = [e.get("timestamp") for e in suites]
    if all(t is None for t in ts): raise Invalid("JUNIT_TIMESTAMP_ABSENT")
    if any(t is None for t in ts) or len(set(ts)) != 1: raise Invalid("JUNIT_TIMESTAMP_CONFLICT")
    return ts
def junit_timestamp(xml_path):
    """R100 item 16 / R101 item 35: the raw suite's own execution timestamp (the `timestamp` attribute of the ACTUAL `testsuite` element(s), one shared value; ISO-8601 with its UTC offset). -> (timestamp string, local date `YYYY-MM-DD` as written, UTC date). Raises Invalid when absent, conflicting or malformed: never invented."""
    import datetime
    ts = junit_suites(xml_path)[0]
    try: dt = datetime.datetime.fromisoformat(ts)
    except ValueError: raise Invalid("JUNIT_TIMESTAMP_MALFORMED:" + ts[:40])
    if dt.tzinfo is None: raise Invalid("JUNIT_TIMESTAMP_WITHOUT_OFFSET:" + ts[:40])
    return ts, ts[:10], dt.astimezone(datetime.timezone.utc).date().isoformat()
def date_findings(rc, xml_path):
    """R100 item 16: [] when the receipt's `date` is the raw suite's execution date (local date as written or its UTC date); otherwise the named discrepancy. A HISTORICAL receipt (no `junit_timestamp` field: dated by the old `build()` default) is reported `DATE_NOT_BOUND_TO_THE_RAW_SUITE` and, when the dates differ, `DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP:<recorded>!=<raw>`; it still verifies (verify() is unchanged for it) and is never rewritten."""
    out = []
    try: ts, local, utc = junit_timestamp(xml_path)
    except Invalid as e: return ["DATE_UNVERIFIABLE:%s" % e]
    if "junit_timestamp" not in rc: out.append("DATE_NOT_BOUND_TO_THE_RAW_SUITE")
    elif rc["junit_timestamp"] != ts: out.append("JUNIT_TIMESTAMP_DIFFERS_FROM_THE_RAW_SUITE")
    if rc.get("date") not in (local, utc): out.append("DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP:%s!=%s" % (rc.get("date"), local))
    return out
def build(xml_path, collect_path, head, junit_rel, root=ROOT, date=None, pytest_version=None):
    root = pathlib.Path(root); collected = parse_collected(collect_path); files = load(xml_path, root, collected); raw = pathlib.Path(xml_path).read_bytes()
    try: jts, jlocal, jutc = junit_timestamp(xml_path)      # R100 item 16: the date is DERIVED from the raw suite (the R99 default `2026-12-14` was never the execution date); an explicit date must agree with it
    except Invalid as e:
        if date is None or str(e) != "JUNIT_TIMESTAMP_ABSENT": raise      # no timestamp and no explicit date: fail closed. A suite WITHOUT a timestamp (a synthetic control fixture) takes only an EXPLICIT date, and the receipt then carries no `junit_timestamp` (an unbound, historical-style receipt: `date_findings` names it)
        jts = None
    else:
        if date is None: date = jlocal
        elif date not in (jlocal, jutc): raise Invalid("DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP:%s!=%s" % (date, jlocal))
    if pytest_version is None:
        try: import pytest; pytest_version = pytest.__version__
        except Exception: pytest_version = "unknown"
    if files.unlisted_subtests and not (_subtests_supported(pytest_version) and _subtest_source(root, list(files))): raise Invalid("SURPLUS_WITHOUT_SUBTEST_SUPPORT_OR_SOURCE:%d" % files.unlisted_subtests)
    out = {}
    for f, v in sorted(files.items()):
        ids = sorted(v["ids"]); out[f] = {"passed": v["passed"], "skipped": v["skipped"], "failed": v["failed"], "skipped_ids": sorted(v["skipped_ids"]), "ids_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(), "blob": _git_blob(root, head, f)}
    argv = expected_argv(list(out), junit_rel)
    return {"runtime_head": head, "date": date, **({"junit_timestamp": jts, "junit_schema": JUNIT_SCHEMA} if jts is not None else {}), "argv": argv, "command": " ".join(argv), "collect_argv": expected_collect_argv(list(out)), "junit_path": junit_rel, "python": platform.python_version(), "pytest": pytest_version, "platform": platform.platform(), "junit_sha256": hashlib.sha256(raw).hexdigest(),
            "collect_sha256": hashlib.sha256(pathlib.Path(collect_path).read_bytes()).hexdigest(), "collected": len(collected), "code_digest": code_digest_at(head, root),
            "totals": {k: sum(v[k] for v in out.values()) for k in ("passed", "skipped", "failed")}, "unlisted_passed_subtests": files.unlisted_subtests, "unlisted_passed_subtests_status": "REPORTED_BY_SUITE_TOTAL_NOT_ATTRIBUTABLE_TO_A_FILE_AND_NOT_COUNTED_IN_TOTALS", "files": out}
def _git_blob(root, head, f): return _git(root, "rev-parse", "%s:%s" % (head, f)).decode().strip()
def verify(rc, xml_path, collect_path, root=ROOT, git=True):
    """re-derive from the raw reports; returns the list of discrepancies ([] = the receipt is exactly what the raw reports say AND is tied to its command and its tested commit)."""
    root = pathlib.Path(root); bad = []
    for k in ("runtime_head", "argv", "command", "collect_argv", "junit_path", "junit_sha256", "collect_sha256", "files", "totals", "code_digest", "pytest"):
        if k not in rc: return ["RECEIPT_FIELD_MISSING:" + k]
    if hashlib.sha256(pathlib.Path(xml_path).read_bytes()).hexdigest() != rc.get("junit_sha256"): bad.append("JUNIT_SHA256_DIFFERS")
    if "junit_timestamp" not in rc and rc.get("junit_sha256") not in HISTORICAL_NO_TIMESTAMP_JUNIT_SHA256: bad.append("JUNIT_TIMESTAMP_FIELD_MISSING_AND_NOT_A_PINNED_HISTORICAL_RECEIPT")      # R101 item 35: deleting the field (with a wrong date) no longer bypasses the check
    hist = rc.get("junit_sha256") in HISTORICAL_RECEIPT_DATES
    if hist and rc.get("date") != HISTORICAL_RECEIPT_DATES[rc["junit_sha256"]]: bad.append("HISTORICAL_RECEIPT_DATE_ALTERED")      # R102: the original tuple only
    if "junit_schema" not in rc:
        if not hist: bad.append("JUNIT_SCHEMA_MISSING_AND_NOT_A_PINNED_HISTORICAL_RECEIPT")      # R102 (found on R101: deleting `junit_schema` from the R101 row JSON still verified [])
    elif rc["junit_schema"] != JUNIT_SCHEMA: bad.append("JUNIT_SCHEMA_DIFFERS")
    if "junit_timestamp" in rc:      # R100: a receipt that binds its date is validated against the raw suite; a historical receipt without the field is not failed (see date_findings)
        try:
            ts, local, utc = junit_timestamp(xml_path)
            if rc["junit_timestamp"] != ts: bad.append("JUNIT_TIMESTAMP_DIFFERS")
            if rc.get("date") not in (local, utc): bad.append("DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP")
        except Invalid as e: bad.append("JUNIT_TIMESTAMP_INVALID:%s" % e)
    if hashlib.sha256(pathlib.Path(collect_path).read_bytes()).hexdigest() != rc.get("collect_sha256"): bad.append("COLLECT_SHA256_DIFFERS")
    try: files = load(xml_path, root, parse_collected(collect_path))
    except Invalid as e: return bad + ["RAW_REPORT_INVALID:%s" % e]
    if set(files) != set(rc["files"]): bad.append("FILE_SET_DIFFERS:%s" % sorted(set(files) ^ set(rc["files"])))
    if rc["argv"] != expected_argv(list(rc["files"]), rc["junit_path"]) or rc["command"] != " ".join(rc["argv"]): bad.append("COMMAND_DIFFERS_FROM_THE_CANONICAL_ONE")
    if rc["collect_argv"] != expected_collect_argv(list(rc["files"])): bad.append("COLLECT_COMMAND_DIFFERS_FROM_THE_CANONICAL_ONE")
    for f, v in files.items():
        r = rc["files"].get(f)
        if r is None: continue
        ids = sorted(v["ids"])
        if (r["passed"], r["skipped"], r["failed"]) != (v["passed"], v["skipped"], v["failed"]): bad.append("COUNTS_DIFFER:" + f)
        if r["ids_sha256"] != hashlib.sha256("\n".join(ids).encode()).hexdigest(): bad.append("IDENTITIES_DIFFER:" + f)
        if r["skipped_ids"] != sorted(v["skipped_ids"]): bad.append("SKIPS_DIFFER:" + f)
    if rc.get("totals") != {k: sum(v[k] for v in rc["files"].values()) for k in ("passed", "skipped", "failed")}: bad.append("TOTALS_DIFFER")
    if rc.get("unlisted_passed_subtests") != files.unlisted_subtests: bad.append("SUBTEST_SURPLUS_DIFFERS")
    if files.unlisted_subtests and not (_subtests_supported(rc["pytest"]) and _subtest_source(root, list(files))): bad.append("SURPLUS_WITHOUT_SUBTEST_SUPPORT_OR_SOURCE")
    if rc.get("collected") != len(parse_collected(collect_path)): bad.append("COLLECTED_COUNT_DIFFERS")
    if git:      # the tested SHA is tied to the tested files and to the code digest
        try:
            _git(root, "cat-file", "-e", rc["runtime_head"] + "^{commit}")
            for f, r in rc["files"].items():
                if _git_blob(root, rc["runtime_head"], f) != r["blob"]: bad.append("BLOB_AT_RUNTIME_HEAD_DIFFERS:" + f)
            if code_digest_at(rc["runtime_head"], root) != rc["code_digest"]: bad.append("CODE_DIGEST_AT_RUNTIME_HEAD_DIFFERS")
        except Invalid as e: bad.append("RUNTIME_HEAD_NOT_VERIFIABLE:%s" % e)
    return bad
def staleness(rc, root=ROOT):
    """names why a receipt no longer describes this checkout ([] = current): a tested file's blob changed, a tested file is gone, or the stage_a/tracker_component code digest differs."""
    root = pathlib.Path(root); why = []
    for f, r in rc["files"].items():
        p = root / f
        if not p.is_file(): why.append("FILE_GONE:" + f)
        elif blob_id(p) != r["blob"]: why.append("FILE_CHANGED:" + f)
    if code_digest(root) != rc.get("code_digest"): why.append("CODE_DIGEST_DIFFERS")
    return why
if __name__ == "__main__":
    if sys.argv[1] == "build": json.dump(build(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], date=(sys.argv[6] if len(sys.argv) > 6 else None)), sys.stdout, indent=1, sort_keys=True); print()
    elif sys.argv[1] == "verify":
        bad = verify(json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4]); print(json.dumps(bad)); sys.exit(1 if bad else 0)
