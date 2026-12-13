"""Dated per-file test receipts for the closure map (R58 integrity rewrite, 13 Dec 2026). CODER_AUTHORED_EXECUTION: a receipt of one pytest run of the row-pointed test files; it is NOT independent execution, an acceptance or a gate change.
A receipt is valid only if its raw pytest JUnit report is tied to real file/test identities and internally consistent. `load` REJECTS (raises Invalid, never repairs): a testcase without a name or classname; a classname that maps to no tracked-style test file (foreign); the same (classname, name)
twice (duplicate); suite totals (tests, failures+errors, skipped) that disagree with the counted cases (inconsistent); no testsuite or no case (empty). Parameterized tests keep their distinct names; subtests are not separate cases in pytest's report and are not counted twice.
`build` records, per file: passed / skipped / failed counts, skipped ids, the sha256 of the sorted test identities, and the git blob id of the file as run; plus the run command, python/pytest/platform, the sha256 of the raw report, the tested runtime head and the digest of all stage_a / tracker_component code.
`verify` re-derives everything from the committed raw report and compares (reproducible by anyone); `staleness` names a receipt whose tested files or code digest no longer match the working tree.
Usage:  python tools/r57_row_receipts.py build <junit.xml> <runtime_head> "<command>" > receipts.json     |     python tools/r57_row_receipts.py verify receipts.json <junit.xml>"""
import collections, hashlib, json, pathlib, platform, subprocess, sys, xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[1]
class Invalid(Exception): pass
def _file_of(classname, root):
    parts = classname.split(".")
    for i in range(len(parts), 0, -1):
        cand = "/".join(parts[:i]) + ".py"
        if (root / cand).is_file(): return cand
    raise Invalid("FOREIGN_CLASSNAME:" + classname)
def load(xml_path, root=ROOT):
    root = pathlib.Path(root)
    try: top = ET.parse(xml_path).getroot()
    except ET.ParseError as e: raise Invalid("MALFORMED_XML:%s" % e)
    suites = [top] if top.tag == "testsuite" else list(top.iter("testsuite"))
    if not suites: raise Invalid("NO_TESTSUITE")
    want = {k: sum(int(s.get(k, "x") if str(s.get(k, "x")).isdigit() else _bad("SUITE_ATTR_" + k)) for s in suites) for k in ("tests", "failures", "errors", "skipped")}
    class Files(collections.defaultdict): unlisted_subtests = 0
    seen, files, n = set(), Files(lambda: {"passed": 0, "skipped": 0, "failed": 0, "ids": [], "skipped_ids": []}), collections.Counter()
    for tc in top.iter("testcase"):
        name, cls = tc.get("name"), tc.get("classname")
        if not name or not cls: raise Invalid("TESTCASE_WITHOUT_NAME_OR_CLASSNAME")
        if (cls, name) in seen: raise Invalid("DUPLICATE_TESTCASE:%s::%s" % (cls, name))
        seen.add((cls, name)); f = _file_of(cls, root); ident = "%s::%s" % (cls, name)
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
    files.unlisted_subtests = want["tests"] - got["tests"]      # pytest-subtests counts every PASSED subtest in the suite's `tests` attribute without emitting a testcase for it: the surplus is recorded (not attributed to a file); fewer total than counted cases is always rejected
    return files
def _bad(why): raise Invalid("MALFORMED_SUITE_ATTRIBUTE:" + why)
def code_digest(root=ROOT):
    h = hashlib.sha256()
    for d in ("stage_a", "tracker_component"):
        for p in sorted((root / d).rglob("*.py")):
            if "__pycache__" in p.parts: continue
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()
def blob_id(path):
    b = pathlib.Path(path).read_bytes(); return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()      # the git blob id, computed without git
def build(xml_path, head, command, root=ROOT, date="2026-12-13"):
    root = pathlib.Path(root); files = load(xml_path, root); raw = pathlib.Path(xml_path).read_bytes()
    try: import pytest; pv = pytest.__version__
    except Exception: pv = "unknown"
    out = {}
    for f, v in sorted(files.items()):
        ids = sorted(v["ids"]); out[f] = {"passed": v["passed"], "skipped": v["skipped"], "failed": v["failed"], "skipped_ids": sorted(v["skipped_ids"]), "ids_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(), "blob": blob_id(root / f)}
    return {"runtime_head": head, "date": date, "command": command, "python": platform.python_version(), "pytest": pv, "platform": platform.platform(), "junit_sha256": hashlib.sha256(raw).hexdigest(),
            "code_digest": code_digest(root), "totals": {k: sum(v[k] for v in out.values()) for k in ("passed", "skipped", "failed")}, "unlisted_passed_subtests": files.unlisted_subtests, "files": out}
def verify(rc, xml_path, root=ROOT):
    """re-derive from the raw report; returns the list of discrepancies ([] = the receipt is exactly what the raw report says)."""
    root = pathlib.Path(root); bad = []
    raw = pathlib.Path(xml_path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != rc.get("junit_sha256"): bad.append("JUNIT_SHA256_DIFFERS")
    try: files = load(xml_path, root)
    except Invalid as e: return bad + ["RAW_REPORT_INVALID:%s" % e]
    if set(files) != set(rc["files"]): bad.append("FILE_SET_DIFFERS:%s" % sorted(set(files) ^ set(rc["files"])))
    for f, v in files.items():
        r = rc["files"].get(f)
        if r is None: continue
        ids = sorted(v["ids"])
        if (r["passed"], r["skipped"], r["failed"]) != (v["passed"], v["skipped"], v["failed"]): bad.append("COUNTS_DIFFER:" + f)
        if r["ids_sha256"] != hashlib.sha256("\n".join(ids).encode()).hexdigest(): bad.append("IDENTITIES_DIFFER:" + f)
        if r["skipped_ids"] != sorted(v["skipped_ids"]): bad.append("SKIPS_DIFFER:" + f)
    if rc.get("totals") != {k: sum(v[k] for v in rc["files"].values()) for k in ("passed", "skipped", "failed")}: bad.append("TOTALS_DIFFER")
    if rc.get("unlisted_passed_subtests") != files.unlisted_subtests: bad.append("SUBTEST_SURPLUS_DIFFERS")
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
    if sys.argv[1] == "build": json.dump(build(sys.argv[2], sys.argv[3], sys.argv[4]), sys.stdout, indent=1, sort_keys=True); print()
    elif sys.argv[1] == "verify":
        bad = verify(json.load(open(sys.argv[2])), sys.argv[3]); print(json.dumps(bad)); sys.exit(1 if bad else 0)
