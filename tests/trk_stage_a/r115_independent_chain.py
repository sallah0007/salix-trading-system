"""R115 item 10 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): an INDEPENDENT oracle for the acceptance-derived fields of an expected binding. It reads the RAW winning ROW_ACCEPTED journal record (body_json, record_hash) and recomputes the typed transition hash with the independent encoder from that body's own fields. It does NOT call `RowPublication._derive` / `authoritative_inputs` (which publish shares), so a wrong shared derivation cannot make expected and delivered agree. Source of the time: the winning record only; a second check ties it to a value the durable source actually minted."""
import json
from stage_a.errors import Refusal
from stage_a.schema import independent as X
from stage_a.schema.objects import Ref
from stage_a.tracker import row_acceptance as RA

def winning_record(journals, row, row_hash):
    j = journals.journal(RA.row_namespace(row)); head = j.head(); hits = []
    for r in j.read_from(1):
        if r.seq > head.seq: break
        b = json.loads(r.body_json)
        if r.kind == RA.KIND and b.get("row_content_hash") == row_hash: hits.append((r, b))
    return hits

def _xr(tables, r): return None if r is None else (tables.ref_types[r[0]], bytes.fromhex(r[1]), bytes.fromhex(r[2]), None if r[3] is None else bytes.fromhex(r[3]))      # the independent encoder takes (type code, id, version, hash)

def facts(journals, rows, tables, row_hash):
    """-> (accepted_time, transition_ref, record, n_records); raises if the stored hash disagrees with the independent recomputation"""
    row = rows.load(row_hash); hits = winning_record(journals, row, row_hash)
    if len(hits) != 1: raise Refusal(row_hash, code="R115_ORACLE_NOT_EXACTLY_ONE_ACCEPTED_RECORD:%d" % len(hits))
    r, b = hits[0]
    c = {"row_content_hash": bytes.fromhex(b["row_content_hash"]), "verification_evidence_ref": _xr(tables, b["verification_evidence_ref"]), "sifp_fencing_epoch": b["sifp_fencing_epoch"],
         "canonical_commit_point_id": bytes.fromhex(b["canonical_commit_point_id"]), "canonical_accepted_at": b["canonical_accepted_at"], "available_asof": b["available_asof"],
         "gate_dependency_transition_ref": _xr(tables, b["gate_dependency_transition_ref"]), "currentness_state_at_acceptance": tables.enums["CURRENTNESS_STATE"][b["currentness_state_at_acceptance"]], "status_event": tables.enums["TRANSITION_STATUS_EVENT"][b["status_event"]]}
    th = X.transition_hash(c, tables.enums)
    if th.hex() != b["transition_hash"]: raise Refusal(row_hash, code="R115_ORACLE_STORED_TRANSITION_HASH_DISAGREES")
    return b["canonical_accepted_at"], Ref("CANONICAL_TRANSITION_REF", bytes.fromhex(r.record_hash), RA.VERSION_TAG.encode(), th), r, 1
