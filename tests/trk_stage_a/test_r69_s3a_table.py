"""R69 drift/consistency checks for docs/closeout/TRK-STAGE-A-R69-S3A-BYTE-TABLE.md.
These compare the document's field names with the repository's own field lists and check cross-references. They do NOT prove semantic completeness of the byte table."""
import re, pathlib
from stage_a.gateway import v038 as V
from stage_a.context import news_hub_v2 as N
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = (ROOT / "docs/closeout/TRK-STAGE-A-R69-S3A-BYTE-TABLE.md").read_text()
def section(text, start, end):
    i = text.index(start); j = text.index(end, i + 1); return text[i:j]
def names_missing(text, names): return [n for n in names if n not in text]
H1 = section(DOC, "### 3.4 H1", "### 3.5 H2")
H2 = section(DOC, "### 3.5 H2", "### 3.6 EVENT_RECORD")
DAILY = section(DOC, "### 3.7 DAILY", "### 3.8 COVERAGE_BASIS")
EVENT = section(DOC, "### 3.6 EVENT_RECORD", "### 3.7 DAILY")
def test_h1_table_names_every_repository_h1_field():
    need = list(V.H1_REQUIRED) + list(V.H1_CONTEXT_GROUP) + ["RESOLUTION_VISIBILITY_WATERMARK", "ML_MANIFEST_CLASS", "GENERATION_AUTHORITY_CLASS", "COVERAGE_BASIS",
            "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "REVOCATION_WATERMARK_REF", "REVOCATION_WATERMARK_OBSERVED_AT", "OPTIONAL_DEGRADED_POLICY_REF", "MANIFEST_OR_DATASET_BINDING_ID"]
    assert not names_missing(H1, need), names_missing(H1, need)
def test_h2_table_names_every_repository_h2_field_and_the_held_items():
    need = list(V.H2_REQUIRED) + ["APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF", "CONTEXT_PACKAGE_ID", "CONTEXT_PACKAGE_HASH", "CONTEXT_OMISSIONS_REASON_CODES"]
    assert not names_missing(H2, need), names_missing(H2, need)
    assert len(V.H2_HELD_SLASH_ITEMS) == 2 and "R-H2-1" in H2 and "R-H2-2" in H2
def test_daily_and_event_tables_name_repository_required_fields_and_put_hash_last():
    assert not names_missing(DAILY, list(N.DAILY_REQUIRED)), names_missing(DAILY, list(N.DAILY_REQUIRED))
    rows = [m for m in re.findall(r"^\| (\d+) \| (\w+) \|", DAILY, re.M)]
    assert rows[-1][1] == "RECORD_HASH" and int(rows[-1][0]) == len(rows)
    ev = [m for m in re.findall(r"^\| (\d+) \| (\w+) \|", EVENT, re.M)]
    assert ev[-1][1] == "EVENT_RECORD_HASH" and ev[0][0] == "30"
    for n in ("PREVIOUS_AVAILABLE_ASOF", "ACTUAL_RELEASE_AT", "ACTUAL_AVAILABLE_ASOF", "IMPACT_RATING"): assert n in EVENT
    for k in N.ACTUAL_TS_FIELDS: assert k in EVENT
def test_all_seven_ceilings_and_decisions_and_layers_present():
    for c in ("MAX_OPCODE_COUNT_PER_PROGRAM", "MAX_BRANCH_COUNT", "MAX_VECTOR_LENGTH", "MAX_MATRIX_ROWS", "MAX_MATRIX_COLS", "MAX_STATE_ELEMENTS", "MAX_REDUCTION_LENGTH"): assert c in DOC, c
    for i in range(1, 28): assert "D-S3A-%02d" % i in DOC, i
    assert "V-E5" in EVENT and "L2" in EVENT and "SUPERSEDES_REF" in EVENT
def test_other_documents_point_at_the_same_scope():
    for rel in ("docs/closeout/TRK-STAGE-A-R68-S3-SPECIFICATION-PROPOSAL.md", "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md", "docs/closeout/TRK-STAGE-A-R68-PART-RECORDS.md", "docs/closeout/TRK-STAGE-A-APPROVAL-AND-CURRENTNESS.md"):
        t = (ROOT / rel).read_text(); assert "R69" in t and ("R69-S3A-V1" in t or "S-3a byte table" in t), rel
    assert "R69-S3A-V1" in DOC
def test_control_missing_field_is_detected():
    broken = H2.replace("CONTEXT_PACKAGE_HASH", "XX")
    assert names_missing(broken, ["CONTEXT_PACKAGE_HASH"]) == ["CONTEXT_PACKAGE_HASH"]
