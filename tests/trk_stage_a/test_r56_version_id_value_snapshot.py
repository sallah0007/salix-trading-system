"""R56 Root151: VERSION_ID bytes must come from the ACTUAL string value, never from a caller-overridable `encode`.
Annex 1.2 VERSION_ID = UINT32BE byte length + UTF-8 bytes, 1..128. Producer (E.version_id) and the structurally independent
verifier (independent.status_event_hash via _vid) are each checked on public APIs; no new grammar, code table or byte format."""
import pytest
from stage_a.errors import Refusal
from stage_a.schema import encoding as E, independent as I
from stage_a.schema.candidate_code_tables import candidate_tables


class Redirected(str):
    def encode(self, *a, **k): return b"FOREIGN"


class Lying(str):                       # also lies about identity-adjacent surfaces
    def encode(self, *a, **k): return b"FOREIGN"
    def __len__(self): return 99
    def __str__(self): return "FOREIGN"
    def __eq__(self, o): return False
    __hash__ = str.__hash__


def _expect(s): b = s.encode("utf-8") if type(s) is str else str.encode(s, "utf-8"); return len(b).to_bytes(4, "big") + b


def test_producer_uses_actual_value_for_hostile_subclasses_and_plain_agrees():
    own = E.version_id("original")
    assert own == bytes.fromhex("000000086f726967696e616c")
    for cls in (Redirected, Lying):
        assert E.version_id(cls("original")) == own
        assert E.version_id(cls("original")) != E.version_id("FOREIGN")
    assert E.version_id("FOREIGN") == bytes.fromhex("00000007464f524549474e")        # the foreign string is still its own bytes
    assert E.version_id("é") == b"\x00\x00\x00\x02\xc3\xa9" and E.version_id(Redirected("é")) == E.version_id("é")


def test_producer_length_boundaries_are_byte_lengths_and_refuse_outside():
    assert E.version_id("a" * 128)[:4] == b"\x00\x00\x00\x80"
    assert E.version_id("é" * 64)[:4] == b"\x00\x00\x00\x80"                          # 128 BYTES, 64 characters
    for bad in ("", "a" * 129, "é" * 65, Redirected("a" * 129)):
        with pytest.raises(Refusal) as e: E.version_id(bad)
        assert e.value.code == "VERSION_ID_LENGTH"
    for bad in (b"x", 1, None, "\ud800"):
        with pytest.raises(Refusal) as e: E.version_id(bad)
        assert e.value.code == "BAD_VERSION_ID"


def _status(ver):
    enums = candidate_tables().enums
    s = {"status_event_id": b"\x01" * 16, "feature_version": ver, "instrument_id": b"\x02" * 16, "timeframe_id": b"\x03" * 16,
         "materialization_version": "m1", "mv_status_sequence": 1, "status_event_type": enums["CHAIN_STATUS"]["CURRENT"],
         "effective_from": ("STEP", 1), "reason_code": ("ENUM", "RESULT", enums["RESULT"]["PASS"]), "predecessor_or_successor_mv_ref": None,
         "available_asof": 5, "evidence_ref": (1, b"e", b"", None), "sifp_fencing_epoch": 1, "correction_marked": False}
    return s, enums


def test_independent_verifier_uses_actual_value_and_refuses_unsupported_types():
    base = I.status_event_hash(*_status("original"))
    assert I.status_event_hash(*_status(Redirected("original"))) == base
    assert I.status_event_hash(*_status(Lying("original"))) == base
    assert I.status_event_hash(*_status("FOREIGN")) != base
    assert I.status_event_hash(*_status("é")) == I.status_event_hash(*_status(Redirected("é")))
    for bad in ("", "a" * 129, "é" * 65, "\ud800", b"original", 7, None):
        with pytest.raises(ValueError): I.status_event_hash(*_status(bad))


def test_producer_and_independent_vid_agree_byte_for_byte_on_the_same_inputs():
    for v in ("original", "é", "a" * 128, "é" * 64, Redirected("original")):
        assert I._vid(v) == E.version_id(v)
