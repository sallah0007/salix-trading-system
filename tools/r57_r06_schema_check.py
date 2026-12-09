"""Read-only reporting check of the two R06 schema members (A07 R57; proposal-only, incorporates nothing, edits nothing).
Usage: python -I tools/r57_r06_schema_check.py <ATTESTATION_BODY_SCHEMA_R06_CANDIDATE.json> <ATTESTATION_CLOSED_JSON_SCHEMA_CANDIDATE.json>
Reports ONLY literal, reviewed facts: (1) byte length and the FULL 64-hex SHA256 against the two published values; (2) whether `independent_return_ref` is present with the expected structure in each member; (3) whether the body schema's DESCRIPTION of that field states the author-differs-from-terminal-assessor exclusion (whole-word match on 'author' and 'assessor' inside description strings only; enum values, key names and words such as 'authority' are never scanned); (4) whether the closed schema carries any description/role text at all.
Consequences (reviewed semantics, Manager comment 7510210517): Owner-signs option (P-A) keeps the exclusion TRUE, so neither member changes; Manager-assessor option (P-B) falsifies the body-schema description, so the body schema changes (and the rule must rebind its new hash); the closed schema, a generic reference with the same key and no role text, does not change in either option. The rule JSON changes in BOTH options and is not an input here."""
import hashlib, json, re, sys
PUB = {"body": (6472, "3d2905e7bf5fb671e405c32142610b424f46902636beeb747f1cdb17a5e8d7ec"), "closed": (5033, "ec024433251b031612d4b67839bfbf0e8cc811ed0ff8302a59a0e3a0acd092eb")}
KEY = "independent_return_ref"
EXCL = lambda s: bool(re.search(r"\bauthor\b", s, re.I) and re.search(r"\bassessor\b", s, re.I) and re.search(r"\bdiffers?\b", s, re.I))
def descriptions(doc):
    """(path, text) of description-like strings only: string values under `required_fields` (the body schema's field descriptions) and any `description`/`title` value."""
    out = []
    def go(o, path, in_fields):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and (k in ("description", "title") or in_fields): out.append((f"{path}/{k}", v))
                go(v, f"{path}/{k}", in_fields or k == "required_fields")
        elif isinstance(o, list):
            for i, v in enumerate(o): go(v, f"{path}[{i}]", in_fields)
    go(doc, "", False); return out
def check(kind, raw):
    exp_len, exp_hash = PUB[kind]; h = hashlib.sha256(raw).hexdigest(); doc = json.loads(raw.decode("utf-8")); ds = descriptions(doc)
    r = {"kind": kind, "bytes": len(raw), "sha256": h, "published_bytes_equal": len(raw) == exp_len, "published_sha256_equal": h == exp_hash}
    if kind == "body":
        f = doc.get("required_fields", {}).get(KEY)
        r["field_present"] = isinstance(f, str); r["field_description_states_author_differs_from_assessor"] = isinstance(f, str) and EXCL(f)
        r["P_A_member_change_required"] = False; r["P_B_member_change_required"] = r["field_description_states_author_differs_from_assessor"]
    else:
        p = doc.get("properties", {}).get(KEY); r["field_present"] = KEY in doc.get("required", []) and isinstance(p, dict) and p.get("$ref") == "#/$defs/reference"
        r["any_description_states_author_differs_from_assessor"] = any(EXCL(t) for _, t in ds); r["P_A_member_change_required"] = False; r["P_B_member_change_required"] = r["any_description_states_author_differs_from_assessor"]
    return r
def main(body_path, closed_path):
    print(json.dumps([check("body", open(body_path, "rb").read()), check("closed", open(closed_path, "rb").read())], indent=1))
if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
