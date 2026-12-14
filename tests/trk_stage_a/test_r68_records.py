"""R68: per-part records are complete (no placeholder-only entries), the generated document equals the generator, the Manager-records inputs that can be recomputed are recomputed, and the S-3 specification keeps the clauses the Manager required."""
import hashlib, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import r63_decision_packet as P, r68_part_records as D, r68_part_records_doc as G
DOCS = ROOT / "docs/closeout"
FIELDS = G.FIELDS
BANNED = ("see section", "tbd", "to be named", "from recording", "to be determined")
BANNED_RE = re.compile(r"\bn/a\b")

def problems(rec):
    out = []
    for gid, items in rec.items():
        for i, e in enumerate(items, 1):
            if set(e) != set(FIELDS): out.append((gid, i, "fields")); continue
            for f in FIELDS:
                v = e[f]
                if type(v) is not str or not v.strip(): out.append((gid, i, f, "empty"))
                elif any(b in v.lower() for b in BANNED) or BANNED_RE.search(v.lower()): out.append((gid, i, f, "placeholder"))
            if len(e["need"]) < 12 or len(e["have"]) < 20 or len(e["why"]) < 12 or "RECORD" not in e["text"]: out.append((gid, i, "thin"))
    return out

def test_every_part_has_a_complete_record():
    assert set(D.REC) == {g["id"] for g in P.GROUPS}
    for g in P.GROUPS: assert len(D.REC[g["id"]]) == len(g["parts"]), g["id"]
    assert sum(len(v) for v in D.REC.values()) == 59
    assert problems(D.REC) == []

def test_control_a_placeholder_entry_is_detected():
    import copy
    bad = copy.deepcopy(D.REC); bad["DG-07"][0]["have"] = "see section 4"
    assert problems(bad) != []
    bad = copy.deepcopy(D.REC); bad["DG-07"][0]["text"] = "x"
    assert problems(bad) != []

def test_generated_document_equals_the_generator():
    assert (DOCS / "TRK-STAGE-A-R68-PART-RECORDS.md").read_text() == G.render()

def test_dg09_separates_designation_from_admission_and_qualification():
    e = D.REC["DG-09"][0]
    assert "FOUR SEPARATE ACTS" in e["need"] and "enables NOTHING" in e["effect"]
    assert "supplies no profile content" in e["text"] and "does not admit, activate or qualify" in e["text"]

def test_manager_records_recomputed_inputs():
    t = (DOCS / "TRK-STAGE-A-R68-MANAGER-RECORDS.md").read_text()
    cct = hashlib.sha256((ROOT / "stage_a/schema/candidate_code_tables.py").read_bytes()).hexdigest()
    rj = (ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()
    assert cct in t and hashlib.sha256(rj).hexdigest() in t
    runtime = json.loads(rj)["runtime_head"]
    assert runtime in t
    for pid in ("P-18a", "P-18b", "P-18c", "P-18d", "P-18e", "P-18f", "P-18g", "P-18h", "P-18i", "P-18j"): assert pid in t
    for h in re.findall(r"`([0-9a-f]{40})`", t): assert len(h) == 40

def test_candidate_table_digest_in_records_matches_the_file():
    cct = hashlib.sha256((ROOT / "stage_a/schema/candidate_code_tables.py").read_bytes()).hexdigest()
    assert cct in D.CCT

def test_spec_keeps_the_required_clauses():
    t = (DOCS / "TRK-STAGE-A-R68-S3-SPECIFICATION-PROPOSAL.md").read_text()
    for must in ("R-C1", "R-C2", "R-C3", "MAX_STATE_ELEMENTS", "STATE_READ", "VALUES are external governed inputs", "S-3a", "S-3b", "IMPLEMENTATION AUTHORITY = NO"): assert must in t, must
    sec = t.split("REQUIRED fields in hash order", 1)[1].split("CONDITIONAL fields", 1)[0]
    nums = [int(m) for m in re.findall(r"^\| (\d+) \| ", sec, re.M)]
    assert nums == list(range(1, 30))
    for x in range(1, 16): assert "X-%02d" % x in t
    assert "NOT adopted automatically" in t or "not adopted automatically" in t

def test_r67_material_marks_superseded_text():
    t = (DOCS / "TRK-STAGE-A-R67-DECISION-MATERIAL.md").read_text()
    assert "R68 CORRECTION" in t and t.count("SUPERSEDED by R68") == 4
