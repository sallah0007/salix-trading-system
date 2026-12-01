"""R56: Master Health V3 s6 - recovery class is fixed by REASON_CODE/VERSION through a SUPPLIED versioned registry; caller cannot choose it. Registry values are test fixtures, not governed values."""
import pytest
from stage_a.errors import Refusal
from stage_a.health import envelope as H

REG = {("R_AVAIL", "1"): "TRANSIENT_AUTO_RECOVERABLE", ("R_GAP", "1"): "EVIDENCE_REVALIDATION_REQUIRED", ("R_INTEG", "1"): "AUTHORISED_RESTORATION_REQUIRED", ("R_BAD", "1"): "NOT_A_CLASS"}
reg = lambda c, v: REG.get((c, v))
E = lambda c, v="1": {"REASON_CODE": c, "REASON_CODE_VERSION": v}


def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code


def test_class_is_resolved_from_code_and_version_and_drives_clearing():
    assert H.recovery_class_for(E("R_INTEG"), reg) == "AUTHORISED_RESTORATION_REQUIRED"
    assert H.may_clear_for_envelope(E("R_INTEG"), reg, "FRESH_QUALIFYING_EVIDENCE") is False and H.may_clear_for_envelope(E("R_INTEG"), reg, "REVALIDATION_PROOF") is False   # heartbeat/fresh evidence never clears integrity
    assert H.may_clear_for_envelope(E("R_GAP"), reg, "FRESH_QUALIFYING_EVIDENCE") is False and H.may_clear_for_envelope(E("R_GAP"), reg, "REVALIDATION_PROOF") is True
    assert H.may_clear_for_envelope(E("R_AVAIL"), reg, "FRESH_QUALIFYING_EVIDENCE") is True


def test_version_is_part_of_the_key_and_unknown_unregistered_or_bad_class_fail_closed():
    assert code(H.recovery_class_for, E("R_AVAIL", "2"), reg) == "HEALTH_REASON_CODE_UNREGISTERED"      # same code, other version: not silently the old class
    assert code(H.recovery_class_for, E("NOPE"), reg) == "HEALTH_REASON_CODE_UNREGISTERED"
    assert code(H.recovery_class_for, E("R_BAD"), reg) == "UNKNOWN_RECOVERY_CLASS"
    assert code(H.recovery_class_for, E("R_AVAIL"), lambda c, v: "transient_auto_recoverable") == "UNKNOWN_RECOVERY_CLASS"


def test_malformed_inputs_and_ports_fail_closed():
    assert code(H.recovery_class_for, {}, reg) == "HEALTH_REASON_CODE_MALFORMED"
    assert code(H.recovery_class_for, E("R_AVAIL", ""), reg) == "HEALTH_REASON_CODE_MALFORMED"
    assert code(H.recovery_class_for, E(5), reg) == "HEALTH_REASON_CODE_MALFORMED"
    assert code(H.recovery_class_for, E("R_AVAIL"), None) == "HEALTH_REASON_REGISTRY_PORT_MISSING"
    def boom(c, v): raise RuntimeError("x")
    assert code(H.recovery_class_for, E("R_AVAIL"), boom) == "HEALTH_REASON_REGISTRY_RAISED"
