"""R56 s35 (TR-06, Build Plan §27 / Contract §3.1: 'failed requested build cannot silently become baseline-only/NONE'): the request's quant flag is the discriminator between NO_QUANT_FEATURE and a requested build. A non-bool falsy value (0/None/''/forged __bool__) was read as 'no quant requested' and routed to NO_QUANT_FEATURE. Synthetic only."""
import pytest
from stage_a.tracker.quant_intake_adapter import NO_QUANT_FEATURE, FAILED_REQUESTED_BUILD
from tests.trk_stage_a.fixtures import Rig, package

class Falsy:
    def __bool__(self): return False

@pytest.mark.parametrize("flag", [0, None, "", Falsy(), "no", 1, "yes", [], 0.0])
def test_non_bool_request_flag_is_a_failed_request_never_no_quant(flag):
    o = Rig().pipe.run(package(order_id="ORD-NEVER-ISSUED", quant=flag, manifest=None))
    assert o.classification == FAILED_REQUESTED_BUILD and not o.accepted_ok
    assert any("QUANT_REQUEST_FLAG_NOT_EXACT_BOOL" in str(f) for f in o.failures)

def test_exact_false_without_manifest_is_still_the_simulation_no_quant_positive():
    assert Rig().pipe.run(package(order_id="ORD-NEVER-ISSUED", quant=False, manifest=None)).classification == NO_QUANT_FEATURE
