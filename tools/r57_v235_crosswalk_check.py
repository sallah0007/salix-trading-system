"""Reproducible mechanical checks of the private V235 crosswalk candidate (339 coverage rows). Location/integrity/consistency only: no award, no adjudication, no source adoption.
Input is read-only; output is DERIVED statistics and row IDs only (never source, comparison or oracle text), so it is safe to commit and to quote.
Usage: python3 -B -I tools/r57_v235_crosswalk_check.py CROSSWALK.json [REGISTER_UNITS.csv] > report.json"""
import csv, hashlib, json, re, sys
from collections import Counter, defaultdict

_STOP = set("which their there these those would should shall about other under between after before every where while being must only same into than then also such each some more without within across against exact require required requires current preserve remains remain source sources scope claim claims".split())

def _h(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def range_digest(lines): return _h("".join(x + "\n" for x in lines))     # the stored form: each line LF-terminated (join + trailing LF)
def _words(t): return {w for w in re.findall(r"[a-z][a-z_]{3,}", t.lower()) if w not in _STOP}
def _overlap(a, b): return len(a & b) / max(1, min(len(a), len(b)))

def analyse(doc, register_units=()):
    rows = doc["manager_comparisons"]; reg = set(register_units)
    bad = defaultdict(list); fam_by_oracle = defaultdict(list); rows_by_cmp = defaultdict(list); low = []
    for r in rows:
        i = r["id"]; s = r["source"]
        if range_digest(s["exact_lines"]) != s["range_LF_sha256"]: bad["historical_range_digest"].append(i)
        for c in r["current_sources"]:
            if range_digest(c["exact_lines"]) != c["range_LF_sha256"]: bad["current_range_digest"].append(i)
        o = r["positive_negative_test"]
        if _h(o["canonical_text"]) != o["canonical_sha256"]: bad["oracle_digest"].append(i)
        if not r["target_requirement_id"].endswith("-%s-%04d" % (s["source_key"], s["line_start"])): bad["target_id_not_source_key_and_line"].append(i)
        if r["disposition"] == "INCORPORATED-AT" and not any(c["source_id"] == s["source_id"] for c in r["current_sources"]): bad["incorporated_without_same_source_current"].append(i)
        fam_by_oracle[o["canonical_sha256"]].append(r); rows_by_cmp[r["qualifier_comparison"]].append(r)
        src, orc, cmp_ = _words(" ".join(s["exact_lines"])), _words(o["canonical_text"]), _words(r["qualifier_comparison"])
        if max(_overlap(cmp_, src), _overlap(cmp_, orc)) < 0.15: low.append(i)
    mixed = sorted(sorted(x["id"] for x in g)[0] for g in fam_by_oracle.values()
                   if len(g) > 1 and (len({x["source"]["source_key"] for x in g}) > 1 or len({x["target_requirement_id"].split(".")[0] for x in g}) > 1))
    tp = Counter(r["target_requirement_id"].split(".")[0] for r in rows)
    ids = {r["id"] for r in rows}
    return {"rows": len(rows), "dispositions": dict(Counter(r["disposition"] for r in rows)), "sources": dict(Counter(r["source"]["source_key"] for r in rows)),
            "target_prefixes": dict(tp), "A17_rows": tp.get("A17", 0), "bad": {k: sorted(v) for k, v in bad.items()},
            "distinct_comparisons": len(rows_by_cmp), "distinct_oracles": len(fam_by_oracle),
            "rows_in_shared_oracle_groups": sum(len(g) for g in fam_by_oracle.values() if len(g) > 1),
            "mixed_shared_oracle_group_first_ids": mixed, "low_agreement_comparison_ids": sorted(low),
            "register_units_in_crosswalk": len(reg & ids), "register_units_missing": sorted(reg - ids), "rows_without_register_unit": len(ids - reg)}

def main(argv, out=sys.stdout):
    if len(argv) not in (1, 2): print("usage: CROSSWALK.json [REGISTER_UNITS.csv]", file=sys.stderr); return 2
    doc = json.load(open(argv[0], encoding="utf-8")); units = ()
    if len(argv) == 2: units = [r["unit_id"] for r in csv.DictReader(open(argv[1], encoding="utf-8"))]
    json.dump(analyse(doc, units), out, indent=1, sort_keys=True); out.write("\n"); return 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
