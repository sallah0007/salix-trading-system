"""R70 separate exact-head CANDIDATE receipt (NOT part of, and not a repurposing of, the R57 row receipts). CODER_AUTHORED_EXECUTION: a Coder run of the candidate tests plus the digests of the exact files they cover.
usage: build <head_sha> <junit.xml> <collect.txt>  -> JSON on stdout;   verify <receipt.json> <junit.xml> <collect.txt> -> list of problems ([] = consistent). The verifier recomputes file digests and re-reads the junit/collect
files; it does not execute tests and is not independent evidence."""
import glob, hashlib, json, os, re, subprocess, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r57_row_receipts as R57
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def files():
    code = sorted(glob.glob(os.path.join(ROOT, "stage_a/candidate_s3a/*.py")))
    tests = sorted(glob.glob(os.path.join(ROOT, "tests/trk_stage_a/test_r70_*.py"))) + [os.path.join(ROOT, "tests/trk_stage_a/r70_fixtures.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r76_wire_declaration.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r79_binding_snapshots.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r80_joint_snapshot.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r81_typed_program_echo.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r81_joint_aba.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_joint_authority.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_structure_intent.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_sealed_binding.py")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r83_%s.py" % n) for n in ("restore", "strict_route", "pins_basis", "structure_subexpr", "recording_policy")]
    return [os.path.relpath(p, ROOT) for p in code + tests]
def sha(p):
    with open(os.path.join(ROOT, p) if not os.path.isabs(p) else p, "rb") as f: return hashlib.sha256(f.read()).hexdigest()
def counts(junit):
    r = ET.parse(junit).getroot(); s = r if r.tag == "testsuite" else r.find("testsuite")
    return {k: int(s.get(k, 0)) for k in ("tests", "failures", "errors", "skipped")}
def build(head, junit, collect):
    return {"kind": "R70_CANDIDATE_RECEIPT", "derivation_class": "CODER_AUTHORED_EXECUTION", "covers": "candidate S-3a package and its own tests ONLY; not the R57 row receipts", "head": head, "binding": "RUNTIME_BOUND: the tests were EXECUTED at `head`; every covered file is digest-pinned, so a later head whose covered files hash identically is covered-file-identical, NOT re-executed there (hosted CI covers a later final tree separately)",
            "files": {p: sha(p) for p in files()}, "junit_sha256": sha(junit), "collect_sha256": sha(collect), "junit_counts": counts(junit),
            "collected": sorted(l.strip() for l in open(collect) if "::" in l),
            "test_files": sorted({l.strip().split("::")[0] for l in open(collect) if "::" in l}), "argv": R57.expected_argv(sorted({l.strip().split("::")[0] for l in open(collect) if "::" in l}), "<junit>")}
def parse_collect(collect):
    """R83: the SUPPORTED candidate collection format is exactly one `tests/<file>.py::[Class::]name` identity per non-blank line (the output of `pytest --collect-only -q` filtered on `::`): no summary line, no other text, no foreign path, no duplicate. -> (identities, problems)"""
    ids, bad = [], []
    for ln in open(collect).read().splitlines():
        ln = ln.strip()
        if not ln: continue
        if "::" not in ln or not (ln.startswith("tests/") and ".py::" in ln): bad.append("unsupported collection line: " + ln[:80]); continue
        ids.append(ln)
    if len(set(ids)) != len(ids): bad.append("duplicate collected identity")
    return ids, bad
def _git(*a):
    try: return subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError): return None
def verify_with_limits(receipt, junit, collect, *, expected_head=None, expected_tree=None, git=True):
    """-> (problems, limits). `problems` empty = consistent. R83: the executed JUnit testcases must be EXACTLY the collected identities (the R57 loader: unique, status, totals, test-file classnames); the head must be a 40-hex non-zero commit id (and equal `expected_head` when the TRUSTED caller supplies it); when the head object exists locally every covered file's blob at that head must hash to the receipt's digest and the tree must equal `expected_tree` when supplied; when the object is missing the check is reported in `limits` (offline), never silently passed."""
    out, limits = [], []
    if receipt.get("kind") != "R70_CANDIDATE_RECEIPT": out.append("kind")
    for p, h in receipt["files"].items():
        try:
            if sha(p) != h: out.append("digest differs: " + p)
        except FileNotFoundError: out.append("missing: " + p)
    if set(receipt["files"]) != set(files()): out.append("file set differs from the current candidate file set")
    if sha(junit) != receipt["junit_sha256"]: out.append("junit digest")
    if sha(collect) != receipt["collect_sha256"]: out.append("collect digest")
    c = counts(junit)
    if c != receipt["junit_counts"]: out.append("junit counts")
    if c["failures"] or c["errors"]: out.append("failures or errors in junit")
    coll, bad = parse_collect(collect); out += bad
    if coll != receipt["collected"] and sorted(coll) != receipt["collected"]: out.append("collected list differs from the receipt")
    if len(coll) != c["tests"]: out.append("collected list differs from junit test count")
    if "test_files" in receipt:                                                    # R83 receipts record the source set and command; a collection from other files / another command is refused (older receipts have neither and are not rewritten)
        if sorted({i.split("::")[0] for i in coll}) != receipt["test_files"]: out.append("collected source set differs from the receipt's test_files")
        if receipt.get("argv") != R57.expected_argv(receipt["test_files"], "<junit>"): out.append("recorded command differs from the expected command for the source set")
    try: R57.load(junit, collected=coll)
    except R57.Invalid as e: out.append("junit/collection identity: " + str(e)[:160])
    head = receipt.get("head")
    if type(head) is not str or not re.fullmatch(r"[0-9a-f]{40}", head) or head == "0" * 40: out.append("head is not a 40-hex non-zero commit id")
    elif expected_head is not None and head != expected_head: out.append("head differs from the trusted expected head")
    elif git:
        if _git("cat-file", "-e", head + "^{commit}") is None: limits.append("OFFLINE_LIMIT: head object not present locally; covered blobs and tree at the head were not checked")
        else:
            for p, h in receipt["files"].items():
                blob = _git("show", "%s:%s" % (head, p))
                if blob is None: out.append("covered file absent at head: " + p)
                elif hashlib.sha256(blob).hexdigest() != h: out.append("covered blob at head differs: " + p)
            if expected_tree is not None and (_git("rev-parse", head + "^{tree}") or b"").decode().strip() != expected_tree: out.append("tree at head differs from the trusted expected tree")
    return out, limits
def verify(receipt, junit, collect, **kw): return verify_with_limits(receipt, junit, collect, **kw)[0]
if __name__ == "__main__":
    if sys.argv[1] == "build": print(json.dumps(build(sys.argv[2], sys.argv[3], sys.argv[4]), indent=1, sort_keys=True))
    else: print(json.dumps(verify(json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4])))
