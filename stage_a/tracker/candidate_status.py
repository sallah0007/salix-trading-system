"""Typed Annex p361-370 / Parent p241-243: gate progress and candidate lifecycle live in a NON-AUTHORITATIVE candidate-status event, never in the immutable row and never as canonical feature authority.
VI.CANDIDATE_STATUS_EVENT fields (source): TARGET_ROW_KEY:REF[1], ROW_CANDIDATE_STATUS (STAGED/PENDING_VERIFICATION/VERIFIED/REJECTED/DISCARDED), GATE_STATE (NONE/WAITING/SATISFIED/FAILED), REASON_CODE:TAGGED_ENUM_OR_REF[1], RECORDED_AT:TIMESTAMP_UTC[1].
This module is ONLY the typed shape + validation + a supplied-sink emit. It assigns NO byte code, NO default reason, NO time, NO ref type, NO principal and NO INVALIDATED value: every such value is SUPPLIED. The event is evidence, not authority (`AUTHORITATIVE` is False and no acceptance/publication route reads it)."""
from dataclasses import dataclass
from typing import Union
from ..errors import Refusal
from ..schema.encoding import Ref
from ..schema.candidate_code_tables import _SETS

@dataclass(frozen=True)
class CandidateStatusEvent:
    target_row_key: Ref
    row_candidate_status: str
    gate_state: str
    reason_code: Union[str, Ref]
    recorded_at: int
    AUTHORITATIVE = False

def validate(ev):
    if type(ev) is not CandidateStatusEvent: raise Refusal("candidate status", code="CANDIDATE_STATUS_EVENT_MALFORMED")
    r = ev.target_row_key
    if type(r) is not Ref or type(r.ref_type) is not str or not r.ref_type or type(r.target_id) is not bytes or not r.target_id or not (type(r.target_hash) is bytes and len(r.target_hash) == 32): raise Refusal("target row key", code="CANDIDATE_STATUS_TARGET_ROW_KEY_MALFORMED")
    if ev.row_candidate_status not in _SETS["ROW_CANDIDATE_STATUS"]: raise Refusal(str(ev.row_candidate_status), code="CANDIDATE_STATUS_UNKNOWN_ROW_CANDIDATE_STATUS")
    if ev.gate_state not in _SETS["GATE_STATE"]: raise Refusal(str(ev.gate_state), code="CANDIDATE_STATUS_UNKNOWN_GATE_STATE")
    if not ((type(ev.reason_code) is str and ev.reason_code) or type(ev.reason_code) is Ref): raise Refusal("reason code", code="CANDIDATE_STATUS_REASON_CODE_MALFORMED")           # supplied; never defaulted
    if type(ev.recorded_at) is not int or ev.recorded_at < 0: raise Refusal("recorded_at", code="CANDIDATE_STATUS_RECORDED_AT_MALFORMED")                                      # supplied; never minted here
    return ev

class FailedInputStatusWiring:
    """OPTIONAL SUPPLIED recording of a failed-input stop: `source(row) -> (target_ref_type, reason_code, recorded_at)` (all supplied; None = HELD) and `sink(event)` (where it is written is the caller's). The event is built as REJECTED / FAILED over the row's own content hash."""
    def __init__(self, source, sink):
        if not (callable(source) and callable(sink)): raise Refusal("status wiring", code="CANDIDATE_STATUS_WIRING_INVALID")
        self._src, self._sink = source, sink
    def record(self, row, row_hash):
        try: got = self._src(row)
        except Exception: raise Refusal(row_hash, code="GATED_ROW_FAILED_STATUS_SOURCE_RAISED")
        if got is None: raise Refusal(row_hash, code="GATED_ROW_FAILED_STATUS_SOURCE_HELD")
        if not (type(got) is tuple and len(got) == 3): raise Refusal(row_hash, code="CANDIDATE_STATUS_EVENT_MALFORMED")
        h = bytes.fromhex(row_hash)
        ev = validate(CandidateStatusEvent(Ref(got[0], h, b"", h) if type(got[0]) is str and got[0] else None, "REJECTED", "FAILED", got[1], got[2]))
        try: self._sink(ev)
        except Exception: raise Refusal(row_hash, code="GATED_ROW_FAILED_STATUS_SINK_RAISED")
        return ev
