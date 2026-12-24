"""R67: the part-disposition document is exactly the generator output; every packet part has one disposition; every pointer exists; every proposal id has a heading; no disposition claims a decision."""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import r63_decision_packet as P, r67_part_data as D, r67_part_dispositions as R
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R67-PART-DISPOSITIONS.md"
MAT = ROOT / "docs/closeout/TRK-STAGE-A-R67-DECISION-MATERIAL.md"
ALLOWED = {"SUPPLIED_PARTIAL", "ABSENT_IN_SEARCHED_SOURCES", "EXTERNAL_NOT_IN_ANY_DOCUMENT", "MANAGER_ACT"}

def test_document_is_exactly_the_generator_output():
    assert DOC.read_text() == R.render()

def test_every_packet_part_has_exactly_one_disposition():
    assert set(D.DATA) == {g["id"] for g in P.GROUPS}
    for g in P.GROUPS:
        assert len(D.DATA[g["id"]]) == len(g["parts"]), g["id"]
    assert sum(len(v) for v in D.DATA.values()) == 59

def test_every_entry_is_complete_and_uses_a_closed_status():
    for gid, entries in D.DATA.items():
        for e in entries:
            assert e["st"] in ALLOWED and e["src"] and e["act"] and e["done"] and e["dep"], gid
            assert e["code"] and e["tests"], gid
            assert type(e["st"]) is str

def test_pointers_exist():
    for entries in D.DATA.values():
        for e in entries:
            for p in e["code"] + e["tests"]:
                assert (ROOT / p).exists(), p

def test_every_proposal_id_has_a_heading_in_the_material():
    text = MAT.read_text(); heads = set(re.findall(r"^### (P-\d+[a-z]?)$", text, re.M))
    used = {e["prop"] for v in D.DATA.values() for e in v}
    assert used <= heads, sorted(used - heads)

def test_no_disposition_claims_a_decision_or_acceptance():
    text = DOC.read_text().lower()
    for bad in ("is decided", "accepted by the manager", "has been adopted", "is qualified", "is operational"):
        assert bad not in text, bad

def test_control_a_missing_part_changes_the_output_and_breaks_the_count():
    full = R.render(); saved = D.DATA["DG-07"]
    try:
        D.DATA["DG-07"] = []
        changed = R.render(); count = sum(len(v) for v in D.DATA.values())
    finally:
        D.DATA["DG-07"] = saved
    assert changed != full and count == 58
