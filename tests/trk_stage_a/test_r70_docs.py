"""R70 document drift/consistency checks (strings, counts, generated-document equality). NOT a proof of semantic completeness or of the candidate's correctness (that is the codec/adapter tests, CODER_AUTHORED)."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import r70_candidate_doc as G
from stage_a.candidate_s3a import profile as P
def read(rel): return (ROOT / rel).read_text()
def test_generated_candidate_document_equals_the_generator():
    assert read("docs/closeout/TRK-STAGE-A-R70-CANDIDATE-BUILD.md") == G.render()
def test_every_decision_and_status_label_is_present_and_documents_point_at_the_candidate():
    d = read("docs/closeout/TRK-STAGE-A-R70-CANDIDATE-BUILD.md")
    for i in range(1, 28): assert "D-S3A-%02d" % i in d
    for lab in ("BUILT_CANDIDATE", "SYNTHETICALLY_INTEGRATED", "GOVERNED_NOT_ADOPTED", "OPERATIONALLY_UNQUALIFIED"): assert lab in d
    assert P.profile_digest() in d and P.PROFILE_ID in d
    for rel in ("docs/closeout/TRK-STAGE-A-R69-S3A-BYTE-TABLE.md", "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md", "docs/closeout/TRK-STAGE-A-APPROVAL-AND-CURRENTNESS.md"):
        assert "R70" in read(rel) and "TRK-STAGE-A-R70-CANDIDATE-BUILD.md" in read(rel) or rel.endswith("CURRENTNESS.md") and "7.25" in read(rel), rel
def test_r69_corrections_are_recorded_in_place_and_zero_is_not_called_forbidden():
    t = read("docs/closeout/TRK-STAGE-A-R69-S3A-BYTE-TABLE.md")
    assert "R70 CORRECTIONS" in t and "explicit zero is a bound" in t and "not implementable under the current Annex" in t
    assert "Absent, zero or defaulted means certification is REFUSED" not in t
def test_unmapped_reference_fields_are_exactly_the_labelled_opaque_fields_in_the_specs():
    from stage_a.candidate_s3a import specs as S
    unmapped = {k for k, v in P.FIELD_REF_MAP.items() if v[0] == "UNMAPPED"}
    opaque_fields = set()
    for o in (S.H1, S.H2, S.EVENT, S.DAILY):
        for fn, fs in o.fields:
            sp = fs[1] if fs[0] == "opt" else fs
            if sp[0] == "opq": opaque_fields.add((o.kind, fn))
            if sp[0] == "lst" and sp[1][0] == "opq": opaque_fields.add((o.kind, fn))
    names = {n.split(".", 1)[1].replace("[]", "").split(".")[0] for n in unmapped}
    assert {fn for _, fn in opaque_fields} <= names | {"EVENT_RECORD_REFS", "REVISION_CORRECTION_LINEAGE"} and names - {"RESOLUTION_VISIBILITY_WATERMARK"} <= {fn for _, fn in opaque_fields}

def test_r71_dispositions_profile_v2_and_historical_status_are_stated():
    d = read("docs/closeout/TRK-STAGE-A-R70-CANDIDATE-BUILD.md")
    for k in ("R70-M1", "R70-M2", "R70-M3", "R70-M4", "SALIX_R71_CANDIDATE_S3A_PROFILE_V2", "RUNTIME-BOUND", "CAND_ENVELOPE_PROFILE_MISMATCH", "Remaining engineering list"): assert k in d, k
    assert "7.26" in read("docs/closeout/TRK-STAGE-A-APPROVAL-AND-CURRENTNESS.md") and "R71" in read("docs/closeout/TRK-STAGE-A-R69-S3A-BYTE-TABLE.md")

def test_r72_handoff_disposition_and_precise_v1_scope_are_stated():
    d = read("docs/closeout/TRK-STAGE-A-R70-CANDIDATE-BUILD.md")
    for k in ("R71-M1 producer handoff (R72)", "V1 versus V2 (precise scope)", "NO profile header", "UNCHANGED (no format change)", "R72-01"): assert k in d, k
    assert "7.27" in read("docs/closeout/TRK-STAGE-A-APPROVAL-AND-CURRENTNESS.md")
