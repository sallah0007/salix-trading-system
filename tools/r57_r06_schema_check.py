"""Read-only check of the two R06 schema members against the published hashes and the V03 alternatives (A07 R57; proposal-only, incorporates nothing).
Usage: python -I tools/r57_r06_schema_check.py <ATTESTATION_BODY_SCHEMA_R06_CANDIDATE.json> <ATTESTATION_CLOSED_JSON_SCHEMA_CANDIDATE.json>
Reports: size/sha256 equal to the published values; every occurrence of the field names `independent_return_ref` / `issuer_eligibility_ref`, of role/author wording and of V03 in each member; and which alternative would force a byte change.
P-A (Owner is the terminal assessor; the author-differs requirement stays true): a member needs a byte change only if it encodes a role identity or the text of V03.
P-B (Manager-role assessor; relied-return author may equal the assessor): a member needs a byte change if it repeats the description 'author differs from the terminal assessor' or any equivalent constraint."""
import hashlib, json, re, sys
PUB = {"ATTESTATION_BODY_SCHEMA_R06_CANDIDATE.json": (6472, "3d2905e7"), "ATTESTATION_CLOSED_JSON_SCHEMA_CANDIDATE.json": (5033, "ec024433")}
FIELDS = ("independent_return_ref", "issuer_eligibility_ref")
WORDS = re.compile(r"author|assessor|differs|independen|role|three|V03", re.I)
def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from walk(v, f"{path}[{i}]")
    else: yield path, o
def main(paths):
    out = {}
    for p in paths:
        b = open(p, "rb").read(); key = next((k for k in PUB if k in p), None); h = hashlib.sha256(b).hexdigest()
        r = {"bytes": len(b), "sha256": h, "published_match": bool(key) and (len(b), h[:8]) == PUB[key]}
        doc = json.loads(b.decode("utf-8")); hits = [(pa, str(v)) for pa, v in walk(doc) if WORDS.search(pa) or WORDS.search(str(v))]
        r["field_paths"] = [pa for pa, _ in walk(doc) if any(f in pa for f in FIELDS)]
        r["wording_hits"] = hits
        r["P_A_needs_byte_change"] = any(re.search(r"V03|three|role", v + pa, re.I) for pa, v in hits)
        r["P_B_needs_byte_change"] = any(re.search(r"differs|author", v, re.I) for pa, v in hits)
        out[p] = r
    print(json.dumps(out, indent=1, ensure_ascii=False))
if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1:])
