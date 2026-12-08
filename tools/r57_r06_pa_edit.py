"""A07-2 (R57): PROPOSED Owner-signs (P-A) edit of the R06 candidate's V03 predicate. Proposal-only: it reads the ORIGINAL R06 JSON, writes a candidate copy to a path the caller names, incorporates nothing, edits no Drive object and appoints no one.
Usage: python -I tools/r57_r06_pa_edit.py <original R06 json> [--out <candidate path>] [--cases <V240_P12_CASE_SPECIFICATIONS_66.json>]
It (1) refuses unless the input is the published original (13,903 B, SHA256 f9d9aa9a...); (2) appends ONE sentence block to the `require` string of predicate V03 at the byte level (every other byte unchanged), (3) re-parses and proves that exactly that one JSON path differs, (4) reports the new size and SHA256, (5) with --cases, checks the published case file hash and runs the four V03-relevant cases against a Coder MODEL of the documented V03 exclusions (original text and P-A text). The model is not the Drive reader and executes none of the 66 governed cases (they stay NOT RUN)."""
import hashlib, json, sys
ORIG = (13903, "f9d9aa9a28ec999e66b14e0791124292478ac19b9b13419674821f1553057f59")
CASES = "fe394c462949a0f2cfdfd41e79d7ab6619fdd40ef3ed483c3122bc6df4b09948"
ADDITION = (" The three accountable roles are those of the accepted Owner staffing direction: production author, Manager and code reviewer, and Owner. "
            "The Owner role is the single terminal assessor and writer. The record states the independence limitation: the author and reviewer relations are declared as they are, "
            "and no independence beyond that declaration is claimed.")
V03 = "V03"
class Refusal(Exception): pass
def _v03_index(doc):
    idx = [i for i, p in enumerate(doc.get("predicate_all_of", [])) if isinstance(p, dict) and p.get("id") == V03]
    if len(idx) != 1 or not isinstance(doc["predicate_all_of"][idx[0]].get("require"), str): raise Refusal("V03 predicate not found exactly once with a string `require`")
    return idx[0]
def edit(raw, published=ORIG, addition=ADDITION):
    if (len(raw), hashlib.sha256(raw).hexdigest()) != published: raise Refusal("input is not the published original R06 bytes")
    doc = json.loads(raw.decode("utf-8")); i = _v03_index(doc); old = doc["predicate_all_of"][i]["require"]
    if addition.strip() in old: raise Refusal("addition already present")
    lit = json.dumps(old, ensure_ascii=False).encode("utf-8")
    if raw.count(lit) != 1: raise Refusal("V03 require literal not found exactly once as raw bytes (byte-level edit impossible)")
    new = raw.replace(lit, lit[:-1] + json.dumps(addition, ensure_ascii=False)[1:-1].encode("utf-8") + b'"', 1)
    nd = json.loads(new.decode("utf-8")); diffs = _diff(doc, nd)
    if diffs != ["/predicate_all_of[%d]/require" % i]: raise Refusal("unexpected differing paths: %r" % diffs)
    return new, {"input_bytes": len(raw), "input_sha256": hashlib.sha256(raw).hexdigest(), "output_bytes": len(new), "output_sha256": hashlib.sha256(new).hexdigest(), "added_bytes": len(new) - len(raw), "changed_json_paths": diffs}
def _diff(a, b, p=""):
    if type(a) is not type(b): return [p or "/"]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: out.append(p + "/" + k)
            else: out += _diff(a[k], b[k], p + "/" + k)
        return out
    if isinstance(a, list):
        if len(a) != len(b): return [p or "/"]
        out = []
        for j, (x, y) in enumerate(zip(a, b)): out += _diff(x, y, "%s[%d]" % (p, j))
        return out
    return [] if a == b else [p or "/"]
# --- Coder MODEL of the documented V03 exclusions (text read directly from the R06 candidate; model != governed evaluation) ---
OWNER = "OWNER"
def v03_original(candidate_author, return_author, assessor, separation_evidence=True):
    """original V03: terminal assessor/writer is neither the candidate author nor the author of a relied independent return; accepted role-separation evidence required."""
    if not separation_evidence: return "REFUSE"
    return "REFUSE" if assessor in (candidate_author, return_author) else "PASS"
def v03_owner_signs(candidate_author, return_author, assessor, separation_evidence=True):
    """P-A: original exclusions kept AND the Owner role is the single terminal assessor/writer."""
    return "REFUSE" if assessor != OWNER else v03_original(candidate_author, return_author, assessor, separation_evidence)
R02 = {"candidate_author": "CLAUDE", "return_author": "CODEX"}
CASE_INPUTS = {"V240-P12-08": dict(assessor="CLAUDE"), "V240-P12-09": dict(assessor=OWNER, separation_evidence=False), "V240-P12-37": dict(assessor="CODEX")}
def run_cases(cases_doc, evaluator=v03_owner_signs):
    by = {c["id"]: c for c in cases_doc["cases"]}; out = {}
    out["PF-01 baseline (R02 roles, Owner assessor)"] = evaluator(R02["candidate_author"], R02["return_author"], OWNER)
    for cid, kw in CASE_INPUTS.items(): out[cid + " " + by[cid]["name"] + " expected " + by[cid]["expected_verdict"]] = evaluator(R02["candidate_author"], R02["return_author"], kw["assessor"], kw.get("separation_evidence", True))
    return out
def main(argv):
    if len(argv) < 1: sys.exit(__doc__)
    raw = open(argv[0], "rb").read(); out_path = argv[argv.index("--out") + 1] if "--out" in argv else None
    new, rep = edit(raw); rep["addition_text"] = ADDITION
    if out_path: open(out_path, "wb").write(new)
    if "--cases" in argv:
        cb = open(argv[argv.index("--cases") + 1], "rb").read(); rep["cases_sha256_equal_published"] = hashlib.sha256(cb).hexdigest() == CASES
        cd = json.loads(cb.decode("utf-8")); rep["model_original_V03_with_R02_roles"] = run_cases(cd, v03_original); rep["model_owner_signs_V03"] = run_cases(cd)
        rep["model_original_V03_codex_assessor"] = v03_original(R02["candidate_author"], R02["return_author"], "CODEX")
    print(json.dumps(rep, indent=1))
if __name__ == "__main__": main(sys.argv[1:])
