"""R70 separate exact-head CANDIDATE receipt (NOT part of, and not a repurposing of, the R57 row receipts). CODER_AUTHORED_EXECUTION: a Coder run of the candidate tests plus the digests of the exact files they cover.
usage: build <head_sha> <junit.xml> <collect.txt>  -> JSON on stdout;   verify <receipt.json> <junit.xml> <collect.txt> -> list of problems ([] = consistent). The verifier recomputes file digests and re-reads the junit/collect
files; it does not execute tests and is not independent evidence."""
import glob, hashlib, json, os, sys, xml.etree.ElementTree as ET
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def files():
    code = sorted(glob.glob(os.path.join(ROOT, "stage_a/candidate_s3a/*.py")))
    tests = sorted(glob.glob(os.path.join(ROOT, "tests/trk_stage_a/test_r70_*.py"))) + [os.path.join(ROOT, "tests/trk_stage_a/r70_fixtures.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r76_wire_declaration.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r79_binding_snapshots.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r80_joint_snapshot.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r81_typed_program_echo.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r81_joint_aba.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_joint_authority.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_structure_intent.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_sealed_binding.py")]
    return [os.path.relpath(p, ROOT) for p in code + tests]
def sha(p):
    with open(os.path.join(ROOT, p) if not os.path.isabs(p) else p, "rb") as f: return hashlib.sha256(f.read()).hexdigest()
def counts(junit):
    r = ET.parse(junit).getroot(); s = r if r.tag == "testsuite" else r.find("testsuite")
    return {k: int(s.get(k, 0)) for k in ("tests", "failures", "errors", "skipped")}
def build(head, junit, collect):
    return {"kind": "R70_CANDIDATE_RECEIPT", "derivation_class": "CODER_AUTHORED_EXECUTION", "covers": "candidate S-3a package and its own tests ONLY; not the R57 row receipts", "head": head, "binding": "RUNTIME_BOUND: the tests were EXECUTED at `head`; every covered file is digest-pinned, so a later head whose covered files hash identically is covered-file-identical, NOT re-executed there (hosted CI covers a later final tree separately)",
            "files": {p: sha(p) for p in files()}, "junit_sha256": sha(junit), "collect_sha256": sha(collect), "junit_counts": counts(junit),
            "collected": sorted(l.strip() for l in open(collect) if "::" in l)}
def verify(receipt, junit, collect):
    out = []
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
    coll = sorted(l.strip() for l in open(collect) if "::" in l)
    if coll != receipt["collected"] or len(coll) != c["tests"]: out.append("collected list differs from junit test count")
    return out
if __name__ == "__main__":
    if sys.argv[1] == "build": print(json.dumps(build(sys.argv[2], sys.argv[3], sys.argv[4]), indent=1, sort_keys=True))
    else: print(json.dumps(verify(json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4])))
