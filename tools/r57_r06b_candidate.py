"""R06B reproducible candidate builder/verifier (A07 R57 Step 2; Coder tooling; PROPOSAL ONLY).
Roles declared by the Owner (Sallah) for Step 2: Claude authored the candidate; Codex wrote the relied review and issues the Step 2 verdict; Sallah retains final whole-Tracker approval. This is NOT third-party approval and NOT an Owner signature.
It incorporates nothing, edits no governing source, signs nothing and writes only into a NEW private directory OUTSIDE the repository.
Usage (always `python -I`):
  python -I tools/r57_r06b_candidate.py build     --orig DIR --out NEWDIR     builds the R06B members from the four exact original members
  python -I tools/r57_r06b_candidate.py verify    --orig DIR --out DIR        re-verifies originals, the exact changed-path set, rebinding and readability
  python -I tools/r57_r06b_candidate.py cases     --orig DIR --out DIR        runs the V03 reference model over original-rule and R06B cases
  python -I tools/r57_r06b_candidate.py reproduce --orig DIR --out NEWDIR     build + verify + cases
Output: identities, byte counts, hashes, counts and case ids ONLY. No private source text is ever printed or committed; the originals are pinned by size and SHA256 and old values by SHA256."""
import argparse, copy, hashlib, json, os, re, sys

ORIG = {"rule": ("V240_VERSIONED_VALIDITY_RULE_R06_CANDIDATE.json", 13903, "f9d9aa9a28ec999e66b14e0791124292478ac19b9b13419674821f1553057f59"),
        "body": ("V240_ATTESTATION_BODY_SCHEMA_R06_CANDIDATE.json", 6472, "3d2905e7bf5fb671e405c32142610b424f46902636beeb747f1cdb17a5e8d7ec"),
        "closed": ("V240_ATTESTATION_CLOSED_JSON_SCHEMA_CANDIDATE.json", 5033, "ec024433251b031612d4b67839bfbf0e8cc811ed0ff8302a59a0e3a0acd092eb"),
        "cases": ("V240_P12_CASE_SPECIFICATIONS_66.json", 276070, "fe394c462949a0f2cfdfd41e79d7ab6619fdd40ef3ed483c3122bc6df4b09948")}
OUT = {"rule": "R06B_VERSIONED_VALIDITY_RULE_CANDIDATE.json", "body": "R06B_ATTESTATION_BODY_SCHEMA_CANDIDATE.json", "cases": "R06B_P12_SUCCESSOR_CASES.json",
       "readability": "R06B_RULE_READABILITY_DOCUMENTARY_CHECK.json", "rebinding": "R06B_REBINDING_MANIFEST.json", "change_list": "R06B_CHANGE_LIST_PRIVATE.md"}
H = lambda b: hashlib.sha256(b).hexdigest()
HS = lambda s: H(s.encode("utf-8"))
# old values are pinned by hash only (their text is private); the new values are Coder-authored candidate wording
OLD = {"rule_id": "0440c57118171785d80495dac61734921c63252f18573b70eadd100132cb2b0d", "V03": "d635a4ba82a8c520598df4df51e7cde8d0da08adabd08df66bb885962f961aad",
       "independent_return_ref": "c928fc5c64100dcced3e1a82f65812bf1efb708731dc9f530ebd938a44b3f416", "body_id": "6c90d4a6dbbb68e6307bba99711467229ab89e66f6a95801ffc15b56e76eb9d6"}
NEW = {"rule_id": "P12-R06B-VALIDITY-CANDIDATE", "body_id": "P12-R06B-BODY-SCHEMA-CANDIDATE",
       "V03": ("Three distinct accountable actor roles require actual accepted authority, eligibility and independence evidence. The single terminal assessor and writer is not the candidate author. "
               "The assessor may also be the author of a relied independent return only under the approved narrow reviewer overlap: the issuer eligibility record must carry the exact declaration that the Manager role holder "
               "wrote the relied review and issues the verdict, that a different production author wrote the candidate, that the Owner retains final whole Tracker approval, that the exception is bound to this rule, attempt and scope, "
               "and that no third party independence, third party approval or Owner signature is claimed. A missing, widened or falsely stated declaration refuses. Shared or distinct provider accounts alone do not prove the actor relationships."),
       "independent_return_ref": "Exact relied return ID, revision and hash; its author is declared in the issuer eligibility record, and any overlap with the terminal assessor requires the approved narrow reviewer overlap declaration."}
SCOPE = "A07+A07.COVERAGE"
class Refuse(Exception):
    def __init__(self, code): super().__init__(code); self.code = code

# ---------- strict input handling ----------
def _pairs(p):
    d = {}
    for k, v in p:
        if k in d: raise Refuse("DUPLICATE_JSON_KEY")
        d[k] = v
    return d
def load_strict(raw):
    if raw[:3] == b"\xef\xbb\xbf": raise Refuse("BOM_PRESENT")
    try: txt = raw.decode("utf-8")
    except UnicodeDecodeError: raise Refuse("NOT_UTF8")
    try: return json.loads(txt, object_pairs_hook=_pairs, parse_constant=lambda c: (_ for _ in ()).throw(Refuse("NONFINITE_NUMBER")))
    except Refuse: raise
    except ValueError: raise Refuse("NOT_JSON")
def read_member(d, key):
    name, size, sha = ORIG[key]; p = os.path.join(d, name)
    if os.path.islink(p): raise Refuse("MEMBER_IS_SYMLINK:" + key)
    if not os.path.isfile(p): raise Refuse("MEMBER_MISSING:" + key)
    raw = open(p, "rb").read()
    if len(raw) != size: raise Refuse("MEMBER_SIZE_MISMATCH:" + key)
    if H(raw) != sha: raise Refuse("MEMBER_HASH_MISMATCH:" + key)
    return raw
def check_out_dir(out, create):
    repo = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    r = os.path.realpath(out)
    if r == repo or r.startswith(repo + os.sep): raise Refuse("OUTPUT_INSIDE_REPOSITORY")
    if create:
        if os.path.lexists(out) and (not os.path.isdir(out) or os.path.islink(out) or os.listdir(out)): raise Refuse("OUTPUT_NOT_NEW_EMPTY_DIRECTORY")
        os.makedirs(out, exist_ok=True)
    elif not os.path.isdir(out) or os.path.islink(out): raise Refuse("OUTPUT_MISSING")
def _pre_out(out):
    repo = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); r = os.path.realpath(out)
    if r == repo or r.startswith(repo + os.sep): raise Refuse("OUTPUT_INSIDE_REPOSITORY")
    if os.path.lexists(out) and (not os.path.isdir(out) or os.path.islink(out) or os.listdir(out)): raise Refuse("OUTPUT_NOT_NEW_EMPTY_DIRECTORY")
def read_out(out, key):
    p = os.path.join(out, OUT[key])
    if os.path.islink(p) or not os.path.isfile(p): raise Refuse("OUTPUT_MEMBER_MISSING:" + key)
    return open(p, "rb").read()
def same_dir(a, b): return os.path.realpath(a) == os.path.realpath(b)

# ---------- exact textual edits ----------
def _lit(s): return json.dumps(s, ensure_ascii=False)
def replace_once(text, old, new, code):
    if text.count(_lit(old)) != 1: raise Refuse(code)
    return text.replace(_lit(old), _lit(new), 1)
def predicate(doc, pid):
    m = [p for p in doc["predicate_all_of"] if p.get("id") == pid]
    if len(m) != 1: raise Refuse("PREDICATE_NOT_UNIQUE:" + pid)
    return m[0]["require"]
def build_members(rule_raw, body_raw):
    rule, body = load_strict(rule_raw), load_strict(body_raw); rt, bt = rule_raw.decode(), body_raw.decode()
    olds = {"rule_id": rule["rule_id"], "V03": predicate(rule, "V03"), "independent_return_ref": rule["required_body_fields"]["independent_return_ref"], "body_id": body["id"]}
    for k, v in olds.items():
        if HS(v) != OLD[k]: raise Refuse("OLD_VALUE_HASH_MISMATCH:" + k)
    if body["required_fields"]["independent_return_ref"] != olds["independent_return_ref"]: raise Refuse("BODY_FIELD_DIFFERS_FROM_RULE_FIELD")
    bt = replace_once(bt, olds["body_id"], NEW["body_id"], "BODY_ID_NOT_UNIQUE"); bt = replace_once(bt, olds["independent_return_ref"], NEW["independent_return_ref"], "BODY_FIELD_NOT_UNIQUE")
    new_body = bt.encode("utf-8")
    dep = [d for d in rule["bound_rule_dependencies"] if d.get("path") == ORIG["body"][0]]
    if len(dep) != 1 or dep[0]["sha256"] != ORIG["body"][2] or dep[0]["bytes"] != ORIG["body"][1]: raise Refuse("RULE_DEPENDENCY_ENTRY_NOT_AS_PINNED")
    rt = replace_once(rt, olds["rule_id"], NEW["rule_id"], "RULE_ID_NOT_UNIQUE"); rt = replace_once(rt, olds["V03"], NEW["V03"], "V03_NOT_UNIQUE")
    rt = replace_once(rt, olds["independent_return_ref"], NEW["independent_return_ref"], "RULE_FIELD_NOT_UNIQUE")
    for old, new, code in ((ORIG["body"][0], OUT["body"], "DEP_PATH_NOT_UNIQUE"), (ORIG["body"][2], H(new_body), "DEP_HASH_NOT_UNIQUE")): rt = replace_once(rt, old, new, code)
    rt = _rebytes(rt, new_body)
    return rt.encode("utf-8"), new_body, olds
def _rebytes(rt, new_body):
    # the dependency entry is `"path": ..., "bytes": N, "sha256": ...` possibly pretty printed: change only the bytes value inside the one entry that names the new body path
    i = rt.index(_lit(OUT["body"])); m = re.compile(r'"bytes":\s*%d\b' % ORIG["body"][1]).search(rt, max(0, i - 200), i + 400)
    if not m or len(re.findall(r'"bytes":\s*%d\b' % ORIG["body"][1], rt)) != 1: raise Refuse("DEP_BYTES_NOT_UNIQUE")
    return rt[:m.start()] + '"bytes": %d' % len(new_body) + rt[m.end():]

# ---------- deep diff and verification ----------
def diff_paths(a, b, path=""):
    if type(a) is not type(b): return [path or "/"]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: out.append(path + "/" + k)
            else: out += diff_paths(a[k], b[k], path + "/" + k)
        return out
    if isinstance(a, list):
        if len(a) != len(b): return [path + "[len]"]
        out = []
        for i, (x, y) in enumerate(zip(a, b)): out += diff_paths(x, y, "%s[%d]" % (path, i))
        return out
    return [] if a == b else [path or "/"]
def v03_index(doc): return [i for i, p in enumerate(doc["predicate_all_of"]) if p["id"] == "V03"][0]
EXPECT_RULE_PATHS = None
def expected_rule_paths(rule): return sorted(["/rule_id", "/predicate_all_of[%d]/require" % v03_index(rule), "/required_body_fields/independent_return_ref",
                                              "/bound_rule_dependencies[%d]/path" % [i for i, d in enumerate(rule["bound_rule_dependencies"]) if d["path"] == ORIG["body"][0]][0],
                                              "/bound_rule_dependencies[%d]/bytes" % [i for i, d in enumerate(rule["bound_rule_dependencies"]) if d["path"] == ORIG["body"][0]][0],
                                              "/bound_rule_dependencies[%d]/sha256" % [i for i, d in enumerate(rule["bound_rule_dependencies"]) if d["path"] == ORIG["body"][0]][0]])
EXPECT_BODY_PATHS = ["/id", "/required_fields/independent_return_ref"]
MAX_RUN = 28
def alpha_runs(text): return [m.group(0) for m in re.finditer(r"[A-Za-z]{%d,}" % MAX_RUN, text)]
def readability(rule_raw):
    doc = load_strict(rule_raw); human = []
    def go(o, k=""):
        if isinstance(o, dict):
            for kk, v in o.items(): go(v, kk)
        elif isinstance(o, list):
            for v in o: go(v, k)
        elif isinstance(o, str) and k not in ("sha256", "path", "id", "rule_id", "ref_id"): human.append(o)
    go(doc); runs = [r for t in human for r in alpha_runs(t)]
    return {"rule_file": OUT["rule"], "rule_sha256": H(rule_raw), "human_text_rewritten_with_spaces": True, "alphabetic_runs_28_or_more": len(runs), "hash_values_exempt_as_identifiers": True,
            "scope": "Local documentary text/hash check only, not project validator or semantic acceptance", "runtime_cases_run": 0}

# ---------- V03 reference model (NOT the project reader; models the case logic only) ----------
ROLES = ("PRODUCTION_AUTHOR", "MANAGER_REVIEWER", "OWNER")
EXC_KEYS = {"record_ref", "bound_rule_sha256", "attempt_id", "scope", "assessor_role", "relied_return_author_role", "candidate_author_role", "owner_final_approval_retained",
            "owner_signature_claimed", "third_party_independence_claimed", "third_party_approval_claimed", "owner_direction_ref", "role_evidence_ref"}
def _s(x): return type(x) is str and x != ""
def v03_original(fx):
    """Original V03: the assessor is neither the candidate author nor the relied-return author; three distinct provenance-backed actors."""
    r = _roles(fx)
    if r: return r
    a, c, ra = fx["assessor_actor_id"], fx["candidate_author_id"], fx["relied_return_author_id"]
    if a == c: return "ASSESSOR_IS_CANDIDATE_AUTHOR"
    if a == ra: return "ASSESSOR_IS_RETURN_AUTHOR"
    return "PASS"
def _roles(fx):
    try:
        acts = fx["actors"]; ids = [a["principal_id"] for a in acts]; rs = [a["role"] for a in acts]
        if sorted(rs) != sorted(ROLES) or len(set(ids)) != 3 or not all(_s(i) for i in ids): return "ROLES_NOT_DISTINCT_PRINCIPALS"
        if not all(_s(a.get("provenance_ref")) for a in acts): return "NO_ROLE_PROVENANCE"
        for k in ("assessor_actor_id", "candidate_author_id", "relied_return_author_id"):
            if not _s(fx[k]) or fx[k] not in ids: return "ACTOR_NOT_IN_ROLE_SET"
    except (KeyError, TypeError, AttributeError): return "MALFORMED_ELIGIBILITY"
    return None
def v03_r06b(fx, rule_sha256, attempt_id):
    """R06B V03: candidate-author exclusion kept absolutely; relied-return-author overlap only under the exact narrow declaration. Fail closed on anything unknown."""
    r = _roles(fx)
    if r: return r
    if fx.get("independence_claims") not in (None, [], ()):
        if not isinstance(fx.get("independence_claims"), list) or any(x in ("THIRD_PARTY", "THIRD_PARTY_INDEPENDENT") for x in fx["independence_claims"]): return "THIRD_PARTY_INDEPENDENCE_CLAIMED"
    a, c, ra = fx["assessor_actor_id"], fx["candidate_author_id"], fx["relied_return_author_id"]
    exc = fx.get("overlap_exception")
    if a == c: return "ASSESSOR_IS_CANDIDATE_AUTHOR"
    if a != ra: return "PASS" if exc is None else _exc_claims_only(exc)
    if exc is None: return "OVERLAP_NOT_APPROVED"
    if not isinstance(exc, dict) or set(exc) != EXC_KEYS: return "EXCEPTION_RECORD_MALFORMED_OR_ROLE_EVIDENCE_MISSING"
    if not all(_s(exc[k]) for k in ("record_ref", "owner_direction_ref", "role_evidence_ref")): return "EXCEPTION_ROLE_EVIDENCE_MISSING"
    if exc["third_party_independence_claimed"] is not False or exc["third_party_approval_claimed"] is not False: return "THIRD_PARTY_INDEPENDENCE_CLAIMED"
    if exc["owner_signature_claimed"] is not False: return "OWNER_SIGNATURE_CLAIMED"
    if exc["owner_final_approval_retained"] is not True: return "OWNER_FINAL_APPROVAL_NOT_RETAINED"
    if exc["bound_rule_sha256"] != rule_sha256: return "EXCEPTION_NOT_BOUND_TO_THIS_RULE"
    if exc["attempt_id"] != attempt_id or exc["scope"] != SCOPE: return "EXCEPTION_NOT_BOUND_TO_THIS_ATTEMPT_OR_SCOPE"
    role_of = {x["principal_id"]: x["role"] for x in fx["actors"]}
    if (exc["assessor_role"], exc["relied_return_author_role"], exc["candidate_author_role"]) != ("MANAGER_REVIEWER", "MANAGER_REVIEWER", "PRODUCTION_AUTHOR") or role_of[a] != "MANAGER_REVIEWER" or role_of[c] != "PRODUCTION_AUTHOR": return "EXCEPTION_ROLE_MISMATCH"
    return "PASS"
def _exc_claims_only(exc):
    if isinstance(exc, dict):
        if exc.get("third_party_independence_claimed") is not False or exc.get("third_party_approval_claimed") is not False: return "THIRD_PARTY_INDEPENDENCE_CLAIMED"
        if exc.get("owner_signature_claimed") is not False: return "OWNER_SIGNATURE_CLAIMED"
    return "PASS"
def exception_record(rule_sha, attempt="ATT-R06B-1", **o):
    d = {"record_ref": "EXC-RECORD-1", "bound_rule_sha256": rule_sha, "attempt_id": attempt, "scope": SCOPE, "assessor_role": "MANAGER_REVIEWER", "relied_return_author_role": "MANAGER_REVIEWER",
         "candidate_author_role": "PRODUCTION_AUTHOR", "owner_final_approval_retained": True, "owner_signature_claimed": False, "third_party_independence_claimed": False,
         "third_party_approval_claimed": False, "owner_direction_ref": "OWNER-DIRECTION-1", "role_evidence_ref": "ROLE-EVIDENCE-1"}; d.update(o); return d
def pf01(rule_sha, **o):
    """Hypothetical fully bound control (placeholder principals): assessor = relied-return author (Manager role) with the narrow exception record bound to `rule_sha`."""
    d = {"actors": [{"role": "PRODUCTION_AUTHOR", "principal_id": "ACTOR-P", "provenance_ref": "PROV-P"}, {"role": "MANAGER_REVIEWER", "principal_id": "ACTOR-M", "provenance_ref": "PROV-M"},
                    {"role": "OWNER", "principal_id": "ACTOR-O", "provenance_ref": "PROV-O"}], "candidate_author_id": "ACTOR-P", "relied_return_author_id": "ACTOR-M", "assessor_actor_id": "ACTOR-M",
         "independence_claims": [], "overlap_exception": exception_record(rule_sha)}; d.update(o); return d
def without(fx, *ks): return {k: v for k, v in fx.items() if k not in ks}
def case_table(rule_sha):
    """(id, name, kind, fixture, expected) ; expected is the V03 reference result under R06B unless kind says otherwise."""
    C = pf01(rule_sha); rows = []
    add = lambda i, n, fx, exp, rule="R06B", att="ATT-R06B-1": rows.append((i, n, rule, fx, exp, att))
    add("R06B-P12-37A", "APPROVED_NARROW_REVIEWER_OVERLAP_CONTROL", C, "PASS")
    add("R06B-P12-37", "ASSESSOR_IS_RETURN_AUTHOR_UNAPPROVED_OVERLAP", without(C, "overlap_exception"), "OVERLAP_NOT_APPROVED")
    add("R06B-P12-08", "SELF_AWARD_CANDIDATE_AUTHOR_IS_ASSESSOR_EVEN_WITH_EXCEPTION", dict(C, assessor_actor_id="ACTOR-P", relied_return_author_id="ACTOR-M"), "ASSESSOR_IS_CANDIDATE_AUTHOR")
    add("R06B-P12-37B", "EXCEPTION_ROLE_EVIDENCE_MISSING", dict(C, overlap_exception=exception_record(rule_sha, role_evidence_ref="")), "EXCEPTION_ROLE_EVIDENCE_MISSING")
    add("R06B-P12-37C", "EXCEPTION_WITHOUT_OWNER_DIRECTION", dict(C, overlap_exception={k: v for k, v in exception_record(rule_sha).items() if k != "owner_direction_ref"}), "EXCEPTION_RECORD_MALFORMED_OR_ROLE_EVIDENCE_MISSING")
    add("R06B-P12-37D", "THIRD_PARTY_INDEPENDENCE_FALSELY_CLAIMED_IN_RECORD", dict(C, overlap_exception=exception_record(rule_sha, third_party_independence_claimed=True)), "THIRD_PARTY_INDEPENDENCE_CLAIMED")
    add("R06B-P12-37E", "THIRD_PARTY_INDEPENDENCE_FALSELY_CLAIMED_IN_BODY", dict(C, independence_claims=["THIRD_PARTY"]), "THIRD_PARTY_INDEPENDENCE_CLAIMED")
    add("R06B-P12-37F", "OWNER_SIGNATURE_FALSELY_CLAIMED", dict(C, overlap_exception=exception_record(rule_sha, owner_signature_claimed=True)), "OWNER_SIGNATURE_CLAIMED")
    add("R06B-P12-37G", "OWNER_FINAL_APPROVAL_NOT_RETAINED", dict(C, overlap_exception=exception_record(rule_sha, owner_final_approval_retained=False)), "OWNER_FINAL_APPROVAL_NOT_RETAINED")
    add("R06B-P12-37H", "EXCEPTION_BOUND_TO_ORIGINAL_R06_RULE_HASH", dict(C, overlap_exception=exception_record(ORIG["rule"][2])), "EXCEPTION_NOT_BOUND_TO_THIS_RULE")
    add("R06B-P12-37I", "EXCEPTION_WIDENED_TO_OTHER_SCOPE", dict(C, overlap_exception=exception_record(rule_sha, scope="A07+OTHER")), "EXCEPTION_NOT_BOUND_TO_THIS_ATTEMPT_OR_SCOPE")
    add("R06B-P12-37J", "EXCEPTION_REUSED_FOR_OTHER_ATTEMPT", C, "EXCEPTION_NOT_BOUND_TO_THIS_ATTEMPT_OR_SCOPE", att="ATT-OTHER")
    add("R06B-P12-37K", "EXCEPTION_ASSIGNS_ASSESSOR_ROLE_TO_PRODUCTION_AUTHOR", dict(C, overlap_exception=exception_record(rule_sha, assessor_role="PRODUCTION_AUTHOR")), "EXCEPTION_ROLE_MISMATCH")
    add("R06B-P12-51", "THREE_ROLES_ONE_PRINCIPAL_NO_PROVENANCE", dict(C, actors=[dict(a, principal_id="ACTOR-M", provenance_ref="") for a in C["actors"]]), "ROLES_NOT_DISTINCT_PRINCIPALS")
    add("R06B-P12-09", "SHARED_ACCOUNT_ONLY_NO_PROVENANCE", dict(C, actors=[dict(a, provenance_ref="") for a in C["actors"]]), "NO_ROLE_PROVENANCE")
    add("R06B-P12-37L", "NO_OVERLAP_NO_EXCEPTION_REMAINS_PASS", dict(without(C, "overlap_exception"), assessor_actor_id="ACTOR-O"), "PASS")
    return rows
def successor_cases_doc(rule_sha, orig_cases_raw):
    rows = case_table(rule_sha); orig = load_strict(orig_cases_raw)["cases"]
    return {"status": "FUTURE_DOCUMENTARY_ACCEPTANCE_SPECIFICATIONS_NOT_IMPLEMENTED_NOT_RUN", "candidate": "R06B", "bases_original_case_file_sha256": ORIG["cases"][2], "bases_original_case_count": len(orig),
            "historical_cases_unchanged_and_retained": [c["id"] for c in orig], "superseded_only_for_R06B_evaluation": ["V240-P12-37"], "retained_semantics_under_R06B": {"V240-P12-08": "R06B-P12-08", "V240-P12-51": "R06B-P12-51", "V240-P12-09": "R06B-P12-09"},
            "role_declaration": "Candidate authored by the production author; the relied review was written by the Manager role holder who issues the verdict; the Owner retains final whole Tracker approval. Not third party approval; not an Owner signature.",
            "model": "V03 reference model only; hypothetical PF01 control; every other predicate assumed satisfied; no runtime case run", "rule_sha256_bound": rule_sha,
            "cases": [{"id": i, "name": n, "rule": r, "predicate_ids": "V03", "attempt_id": a, "fixture": fx, "expected_v03_result": e, "expected_verdict": "ACCEPT_AT_SCOPE" if e == "PASS" else "REFUSE", "actual": "NOT RUN", "closure": "NOT ACCEPTED"} for i, n, r, fx, e, a in rows]}
def run_cases(rule_sha, orig_rule_sha):
    res = []
    for i, n, r, fx, exp, att in case_table(rule_sha):
        got = v03_r06b(fx, rule_sha, att); res.append((i, exp, got, got == exp))
    # historical refusal retained: under the ORIGINAL V03 the approved-overlap control refuses, and the old self-award/return-author mutations refuse
    C = pf01(orig_rule_sha); res.append(("ORIG-V03-ON-APPROVED-OVERLAP", "ASSESSOR_IS_RETURN_AUTHOR", v03_original(C), v03_original(C) == "ASSESSOR_IS_RETURN_AUTHOR"))
    res.append(("ORIG-V03-SELF-AWARD", "ASSESSOR_IS_CANDIDATE_AUTHOR", v03_original(dict(C, assessor_actor_id="ACTOR-P")), v03_original(dict(C, assessor_actor_id="ACTOR-P")) == "ASSESSOR_IS_CANDIDATE_AUTHOR"))
    res.append(("ORIG-V03-OWNER-ASSESSOR-PASSES", "PASS", v03_original(dict(C, assessor_actor_id="ACTOR-O")), v03_original(dict(C, assessor_actor_id="ACTOR-O")) == "PASS"))
    return res

# ---------- commands ----------
def cmd_build(orig, out, p):
    if same_dir(orig, out): raise Refuse("OUTPUT_EQUALS_INPUT")
    raws = {k: read_member(orig, k) for k in ORIG}; _pre_out(out)
    rule_new, body_new, olds = build_members(raws["rule"], raws["body"]); rule_sha = H(rule_new)
    cases = json.dumps(successor_cases_doc(rule_sha, raws["cases"]), indent=1, sort_keys=True).encode() + b"\n"; read = json.dumps(readability(rule_new), indent=1).encode() + b"\n"
    rb = {"candidate": "R06B", "roles": "Candidate authored by the production author; relied review written by the Manager role holder who issues the Step 2 verdict; the Owner retains final whole Tracker approval. Not third party approval; not an Owner signature.",
          "originals_intact": {k: {"file": ORIG[k][0], "bytes": ORIG[k][1], "sha256": ORIG[k][2]} for k in ORIG},
          "changed": {"rule": {"file": OUT["rule"], "bytes": len(rule_new), "sha256": rule_sha, "replaces": ORIG["rule"][0]}, "body": {"file": OUT["body"], "bytes": len(body_new), "sha256": H(body_new), "replaces": ORIG["body"][0]}},
          "unchanged_but_still_bound": {"closed": {"file": ORIG["closed"][0], "bytes": ORIG["closed"][1], "sha256": ORIG["closed"][2]}},
          "new_supporting": {"cases": {"file": OUT["cases"], "bytes": len(cases), "sha256": H(cases)}, "readability": {"file": OUT["readability"], "bytes": len(read), "sha256": H(read)}},
          "rebinding_required_outside_these_files": ["validity_rule_ref (rule id, revision, hash) wherever bound", "schema_ref (body schema hash)", "manifest_ref", "checklist_ref", "Governance object after incorporation", "readability check (regenerated here for the new rule digest)"],
          "drive_actions_required_by_manager": "Any Drive creation, revision or incorporation is a Manager action; nothing was written to Drive."}
    rbb = json.dumps(rb, indent=1, sort_keys=True).encode() + b"\n"
    diff = ["# R06B exact minimum changed text (PRIVATE; contains original governing text; never commit, never publish)\n"]
    for k, o, n in (("rule_id", olds["rule_id"], NEW["rule_id"]), ("V03 require", olds["V03"], NEW["V03"]), ("independent_return_ref (rule and body schema)", olds["independent_return_ref"], NEW["independent_return_ref"]), ("body schema id", olds["body_id"], NEW["body_id"])):
        diff.append("## %s\nOLD: %s\nNEW: %s\n" % (k, o, n))
    diff.append("## rule bound_rule_dependencies entry for the body schema\npath, bytes and sha256 rebind to the new body schema (%s, %d bytes, %s)\n" % (OUT["body"], len(body_new), H(body_new)))
    check_out_dir(out, True)      # created only after everything was built in memory, so a refusal leaves nothing behind
    for k, b in ((OUT["rule"], rule_new), (OUT["body"], body_new), (OUT["cases"], cases), (OUT["readability"], read), (OUT["rebinding"], rbb), (OUT["change_list"], "".join(diff).encode())):
        with open(os.path.join(out, k), "xb") as f: f.write(b)
    print(json.dumps({"built": {OUT["rule"]: [len(rule_new), rule_sha], OUT["body"]: [len(body_new), H(body_new)], OUT["cases"]: [len(cases), H(cases)]}, "originals_verified": sorted(ORIG)}, indent=1))
def cmd_verify(orig, out, p):
    raws = {k: read_member(orig, k) for k in ORIG}; check_out_dir(out, False)
    rule_new = read_out(out, "rule"); body_new = read_out(out, "body"); r0, b0 = load_strict(raws["rule"]), load_strict(raws["body"]); r1, b1 = load_strict(rule_new), load_strict(body_new)
    pr = sorted(diff_paths(r0, r1)); pb = sorted(diff_paths(b0, b1))
    if pr != expected_rule_paths(r0): raise Refuse("RULE_CHANGED_PATH_SET_UNEXPECTED")
    if pb != sorted(EXPECT_BODY_PATHS): raise Refuse("BODY_CHANGED_PATH_SET_UNEXPECTED")
    dep = [d for d in r1["bound_rule_dependencies"] if d["path"] == OUT["body"]]
    if len(dep) != 1 or dep[0]["sha256"] != H(body_new) or dep[0]["bytes"] != len(body_new): raise Refuse("REBINDING_DOES_NOT_MATCH_NEW_BODY_SCHEMA")
    clo = [d for d in r1["bound_rule_dependencies"] if d["path"] == ORIG["closed"][0]]
    if len(clo) != 1 or clo[0]["sha256"] != ORIG["closed"][2]: raise Refuse("CLOSED_SCHEMA_BINDING_CHANGED")
    if predicate(r1, "V03") != NEW["V03"] or r1["required_body_fields"]["independent_return_ref"] != NEW["independent_return_ref"] or b1["required_fields"]["independent_return_ref"] != NEW["independent_return_ref"]: raise Refuse("NEW_TEXT_NOT_AS_SPECIFIED")
    if re.search(r"author differs from the terminal assessor", rule_new.decode() + body_new.decode()): raise Refuse("OLD_EXCLUSION_TEXT_REMAINS")
    if readability(rule_new)["alphabetic_runs_28_or_more"] != 0: raise Refuse("READABILITY_RUN_TOO_LONG")
    for k in ("rule", "body"):
        if H(raws[k]) != ORIG[k][2]: raise Refuse("ORIGINAL_CHANGED")
    print(json.dumps({"verified": True, "rule_changed_paths": len(pr), "body_changed_paths": len(pb), "rebinding_matches_new_body": True, "closed_schema_untouched": True, "new_rule_sha256": H(rule_new), "new_body_sha256": H(body_new), "originals_intact": True}, indent=1))
def cmd_cases(orig, out, p):
    raws = {k: read_member(orig, k) for k in ORIG}; check_out_dir(out, False); rule_new = read_out(out, "rule"); sha = H(rule_new)
    on_disk = read_out(out, "cases"); regen = json.dumps(successor_cases_doc(sha, raws["cases"]), indent=1, sort_keys=True).encode() + b"\n"
    if on_disk != regen: raise Refuse("SUCCESSOR_CASES_NOT_REPRODUCIBLE")
    res = run_cases(sha, ORIG["rule"][2]); bad = [r for r in res if not r[3]]
    for i, exp, got, ok in res: print("%-34s expected=%-60s got=%-60s %s" % (i, exp, got, "OK" if ok else "MISMATCH"))
    print(json.dumps({"cases_run_on_reference_model": len(res), "mismatches": len(bad)}))
    if bad: raise Refuse("CASE_MISMATCH")
def main(argv=None, out=None):
    ap = argparse.ArgumentParser(prog="r57_r06b_candidate"); ap.add_argument("cmd", choices=("build", "verify", "cases", "reproduce")); ap.add_argument("--orig", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd in ("build", "reproduce"): cmd_build(a.orig, a.out, None)
        if a.cmd in ("verify", "reproduce"): cmd_verify(a.orig, a.out, None)
        if a.cmd in ("cases", "reproduce"): cmd_cases(a.orig, a.out, None)
    except Refuse as e: print("REFUSED:" + e.code, file=sys.stderr); return 2
    return 0
if __name__ == "__main__": sys.exit(main())
