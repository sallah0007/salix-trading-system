"""A07-2 (R57): PROPOSED Owner-signs (P-A) edit of the R06 candidate's V03 predicate. Proposal-only: it reads the ORIGINAL R06 JSON, writes a candidate copy to a path the caller names, incorporates nothing, edits no Drive object and appoints no one.
Usage: python -I tools/r57_r06_pa_edit.py <original R06 json> [--out <NEW candidate path>] [--cases <V240_P12_CASE_SPECIFICATIONS_66.json>]
Exit 0 only on full success; any refused input prints "REFUSED: <reason>" to stderr, exits 2 and changes NO file. ALL inputs are validated before anything is written or any case claim is computed; --out must not exist (no overwrite, no symlink/hard-link alias of any input, created exclusively).
It (1) refuses unless the input is the published original (13,903 B, SHA256 f9d9aa9a...); (2) appends ONE sentence block to the `require` string of predicate V03 at the byte level (every other byte unchanged), (3) re-parses and proves that exactly that one JSON path differs, (4) reports the new size and SHA256, (5) with --cases, checks the published case file hash and runs the four V03-relevant cases against a Coder MODEL of the documented V03 exclusions (original text and P-A text). The model is not the Drive reader and executes none of the 66 governed cases (they stay NOT RUN)."""
import hashlib, json, os, sys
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
# --- Coder MODEL of the documented V03 exclusions. MODEL SCOPE = predicate V03 ONLY (text read directly from the R06 candidate); it is not the Drive reader and runs none of the 66 governed cases.
# Cases -10 (V03/V07) and -66 (V03/V10/V13) also depend on other predicates and are NOT modelled; only -08, -09, -37 are.
OWNER = "OWNER"
def _ident(x): return type(x) is str and bool(x.strip())
def _v03_inputs_ok(candidate_author, return_author, assessor, separation_evidence):
    """V03 = three DISTINCT accountable actors with actual evidence: missing/blank/non-identity data, any overlap between any two actors, or missing/non-boolean proof is a REFUSE."""
    if not (_ident(candidate_author) and _ident(return_author) and _ident(assessor)): return False
    if len({candidate_author, return_author, assessor}) != 3: return False
    return separation_evidence is True
def v03_original(candidate_author, return_author, assessor, separation_evidence=None):      # NO default proof: omitting it is the no-proof path and refuses
    return "PASS" if _v03_inputs_ok(candidate_author, return_author, assessor, separation_evidence) else "REFUSE"
def v03_owner_signs(candidate_author, return_author, assessor, separation_evidence=None):
    """P-A: original V03 AND the Owner role is the single terminal assessor/writer."""
    return "PASS" if (assessor == OWNER and _v03_inputs_ok(candidate_author, return_author, assessor, separation_evidence)) else "REFUSE"
R02 = {"candidate_author": "CLAUDE", "return_author": "CODEX"}
MODELLED = ("V240-P12-08", "V240-P12-09", "V240-P12-37")
def case_inputs(case):
    """Derive the model inputs from the ACTUAL case's mutation_parameters (not hard-coded). Unknown mutation shape => Refusal."""
    mp = case.get("mutation_parameters") or {}; path, op = mp.get("logical_path"), str(mp.get("operation_or_sequence"))
    if path == "/eligibility/assessor_actor_id" and op == "set candidate-author-id": return dict(assessor=R02["candidate_author"])
    if path == "/eligibility/assessor_actor_id" and op == "set relied-return-author-id": return dict(assessor=R02["return_author"])
    if path == "/eligibility/independence_evidence" and op == "delete accepted separation evidence": return dict(assessor=OWNER, separation_evidence=None)
    raise Refusal("case %s has a mutation shape the V03 model does not understand" % case.get("id"))
def run_cases(cases_doc, evaluator=v03_owner_signs):
    by = {c["id"]: c for c in cases_doc["cases"]}
    for cid in MODELLED:
        if cid not in by or by[cid].get("expected_verdict") != "REFUSE": raise Refusal("case %s missing or its expected verdict is not REFUSE" % cid)
    out = {"PF-01 baseline (R02 roles, Owner assessor)": evaluator(R02["candidate_author"], R02["return_author"], OWNER, True)}
    for cid in MODELLED:
        kw = case_inputs(by[cid]); kw.setdefault("separation_evidence", True)
        out[cid + " " + by[cid]["name"] + " expected " + by[cid]["expected_verdict"]] = evaluator(R02["candidate_author"], R02["return_author"], kw["assessor"], kw["separation_evidence"])
    return out
def _read(path, what):
    try:
        if not os.path.isfile(path): raise Refusal("%s is not a regular file: %s" % (what, path))
        return open(path, "rb").read()
    except OSError as e: raise Refusal("cannot read %s: %s" % (what, e))
def _validate(argv, published=ORIG, cases_hash=CASES):
    """Everything that can refuse, with NO write. Returns the computed plan."""
    args = list(argv)
    if not args or args[0].startswith("--"): raise Refusal("usage: <original R06 json> [--out PATH] [--cases PATH]")
    src = args.pop(0); opts = {}
    while args:
        k = args.pop(0)
        if k not in ("--out", "--cases") or not args or k in opts: raise Refusal("bad or repeated option: %s" % k)
        opts[k] = args.pop(0)
    raw = _read(src, "original"); new, rep = edit(raw, published); rep["addition_text"] = ADDITION
    cd = None
    if "--cases" in opts:
        cb = _read(opts["--cases"], "cases"); h = hashlib.sha256(cb).hexdigest()
        if h != cases_hash: raise Refusal("case table digest %s does not equal the published digest" % h)
        try: cd = json.loads(cb.decode("utf-8"))
        except ValueError as e: raise Refusal("case table is not JSON: %s" % e)
        rep["cases_sha256_equal_published"] = True
        rep["model_scope"] = "predicate V03 only; cases -08, -09, -37 modelled from their actual mutation_parameters; -10 and -66 depend on other predicates and are NOT modelled; governed cases NOT RUN"
        rep["model_original_V03"] = run_cases(cd, v03_original); rep["model_owner_signs_V03"] = run_cases(cd, v03_owner_signs)
        rep["model_original_V03_codex_assessor"] = v03_original(R02["candidate_author"], R02["return_author"], "CODEX")
        nd = json.loads(new.decode("utf-8")); i = _v03_index(nd); od = json.loads(raw.decode("utf-8"))
        rep["p_a_text_retains_original_V03_sentences"] = nd["predicate_all_of"][i]["require"].startswith(od["predicate_all_of"][i]["require"])
    out = opts.get("--out")
    if out is not None:
        if os.path.lexists(out): raise Refusal("--out already exists (no overwrite, no alias): %s" % out)
        par = os.path.dirname(os.path.abspath(out)) or "."
        if not os.path.isdir(par): raise Refusal("--out parent directory does not exist")
        for nm, pth in (("original", src), ("cases", opts.get("--cases"))):
            if pth is not None and os.path.realpath(out) == os.path.realpath(pth): raise Refusal("--out resolves to the %s input" % nm)
    return new, rep, out
def _publish(out, data):
    """Atomic, non-replacing publication: the COMPLETE validated bytes are written to a scratch file this call creates exclusively (same directory), flushed, fsynced and size-checked; only then is it hard-linked to `out` (link fails if `out` exists, so another process's output is never replaced and `out` never holds a partial file). The scratch file is removed on every path, and ONLY the scratch file this call created is ever removed."""
    par = os.path.dirname(os.path.abspath(out)) or "."; tmp = os.path.join(par, ".%s.%d.%s.tmp" % (os.path.basename(out), os.getpid(), os.urandom(6).hex())); made = False
    try:
        try: fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600); made = True
        except OSError as e: raise Refusal("cannot create scratch file: %s" % e)
        try:
            view = memoryview(data)
            while view:
                n = os.write(fd, view)
                if n <= 0: raise Refusal("short write (no progress)")
                view = view[n:]
            os.fsync(fd)
        except OSError as e: raise Refusal("write failed: %s" % e)
        finally: os.close(fd)
        if os.stat(tmp).st_size != len(data): raise Refusal("scratch file size differs from the validated bytes")
        try: os.link(tmp, out)
        except FileExistsError: raise Refusal("--out appeared before publication (not replaced): %s" % out)
        except OSError as e: raise Refusal("cannot publish without replacing: %s" % e)
    finally:
        if made:
            try: os.unlink(tmp)
            except OSError: pass
def main(argv, published=ORIG, cases_hash=CASES, stdout=None):
    stdout = stdout or sys.stdout
    try:
        new, rep, out = _validate(argv, published, cases_hash)
        if out is not None: _publish(out, new); rep["written_to"] = out
        print(json.dumps(rep, indent=1), file=stdout); return 0
    except Refusal as e:
        print("REFUSED: %s" % e, file=sys.stderr); return 2
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
