"""R57 caller review of the tagged-union repair (Manager checkpoint 09:50): the FW and ML READBACK paths, EXERCISED with extra-tail / short branch shapes (Coder-authored fixtures, not Manager validation).
FW: `fw.receiver.receive` -> `binding.verify_delivered` (omissions via `independent_view`). ML: `ml.receiver.build_row` -> `verify_delivered` on the Gateway-stored binding; row eligibility reason and the REQUIRED non-delivery exclusion
reason via `_tagged_reason` / `_pin_reason`. The attack shape: a claimed hash that is the VALID producer hash of the entry whose omission tuple lacks the extra tail (what the unrepaired producer emitted)."""
import dataclasses
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import binding as B
from stage_a.fw import receiver as FW
from stage_a.ml import receiver as ML
from stage_a.schema import objects as O
from stage_a.schema.encoding import Ref
from tests.trk_stage_a.test_boundaries import _bound, _entry, T, I, R
from tests.trk_stage_a.test_r24_core import NONE_

VALID_OM = (("ENUM", "REASON", "NONE"),)
EXTRA = [("ENUM", "REASON", "NONE", "X"), ("ENUM", "REASON"), ("REF", R("o"), "X"), ("REF",), ("NOPE", 1)]

def _with_om(b, om):
    good = dataclasses.replace(b.entry, omissions_exclusions_reason_codes=VALID_OM)
    h = O.delivered_hash(T, good)                                   # the VALID producer hash that an extra-tail variant used to repeat
    return dataclasses.replace(b, entry=dataclasses.replace(b.entry, omissions_exclusions_reason_codes=(om,)), delivered_feature_hash=h), h

def test_valid_omissions_control_passes_fw_and_ml():
    gw, b = _bound(); ok = dataclasses.replace(b.entry, omissions_exclusions_reason_codes=VALID_OM)
    ok = dataclasses.replace(b, entry=ok, delivered_feature_hash=O.delivered_hash(T, ok)); gw._outcomes[ok.request_id] = ok
    assert FW.receive(ok, _entry(), I, I, T) is ok
    assert ML.build_row("r", R("gen"), [_entry()], [ok], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=T).included

@pytest.mark.parametrize("om", EXTRA, ids=repr)
def test_fw_readback_refuses_malformed_omission_with_valid_hash_claimed(om):
    gw, b = _bound(); bad, h = _with_om(b, om)
    with pytest.raises(Refusal) as e: FW.receive(bad, _entry(), I, I, T)
    assert e.value.code == "OMISSION_MALFORMED"

@pytest.mark.parametrize("om", EXTRA, ids=repr)
def test_ml_readback_refuses_malformed_omission_in_gateway_stored_binding(om):
    gw, b = _bound(); bad, h = _with_om(b, om); gw._outcomes[bad.request_id] = bad
    with pytest.raises(Refusal) as e: ML.build_row("r", R("gen"), [_entry()], [bad], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=T)
    assert e.value.code == "OMISSION_MALFORMED"

@pytest.mark.parametrize("bad", [("ENUM", "REASON", "NONE", "X"), ("REF", R("o"), "X"), ("REF", R("o"), R("p")), ("ENUM", "A", "B", "C")], ids=repr)
def test_ml_row_eligibility_reason_extra_tail_refused(bad):
    gw, b = _bound()
    assert ML._tagged_reason(bad) is False
    with pytest.raises(Refusal) as e: ML.build_row("r", R("gen"), [_entry()], [b], gw, "ORIGINAL_AS_OBSERVED", bad, lambda o: NONE_, tables=T)
    assert e.value.code == "ROW_ELIGIBILITY_REASON_INVALID"

def test_ml_row_reason_valid_controls_and_pin_reason_uses_exact_encoder():
    assert ML._tagged_reason(("ENUM", "REASON", "NONE")) and ML._tagged_reason(("REF", R("o")))
    assert ML._pin_reason(("REF", R("o")), T) == ("REF", R("o"))
    assert ML._pin_reason(("ENUM", "REASON", "NONE"), T) == ("ENUM", "REASON", "NONE")        # ENUM vocabulary is deliberately NOT checked here (shape only)

def test_ml_exclusion_reason_extra_tail_refused_on_actual_window_path():
    from stage_a.gateway.v038 import FinalResolutionIdentity as FI
    from . import test_r36_composed_window_path as W
    c, key, F2, b1, b2, raw, gw, hs = W.WindowPath().build(); e1 = _entry(ver="1")
    nd = gw.resolve_window("ml-nd", FI("ML", "DS-B1", "XAUUSD", "WIN-1"), e1, I, I, 3, 20, hs(key, b1))
    for bad in (("ENUM", "REASON", "X", "Y"), ("REF", R("o"), "X")):
        with pytest.raises(Refusal) as e: ML.build_row("r-nd", R("gen"), [e1], [nd], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o, b=bad: b, tables=gw.t)
        assert e.value.code == "EXCLUSION_REASON_REQUIRED_FOR_REQUIRED_NON_DELIVERY"
