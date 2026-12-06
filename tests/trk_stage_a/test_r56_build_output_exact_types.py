"""R56 s33: build-output admission compares package fields with `!=`; a str subclass with forged __ne__/strip, or a dict subclass, made a foreign order id / outcome-access declaration look matching. Synthetic only."""
import pytest
from stage_a.errors import Refusal
from stage_a.tracker import build_output_check as B

class NeverNe(str):
    def __ne__(self, o): return False
    def __eq__(self, o): return True
    __hash__ = str.__hash__
class ForgedStrip(str):
    def strip(self, *a): return "x"
class D(dict): pass

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None

def test_forged_ne_order_or_request_id_is_a_mismatch_not_a_match():
    for key, want in (("ORDER_ID", "BUILD_OUTPUT_ORDER_ID_DIFFERS_FROM_GOVERNED_ORDER"), ("CREATION_REQUEST_ID", "BUILD_OUTPUT_CREATION_REQUEST_ID_DIFFERS")):
        bo = {"ORDER_ID": "ORD-1", "CREATION_REQUEST_ID": "CR-1"}; bo[key] = NeverNe("OTHER")
        assert code(B.check_build_output, bo, order_id="ORD-1", creation_request_id="CR-1", learned_derived=False) == want, key
def test_forged_strip_is_not_presence_and_dict_subclass_is_not_a_package():
    assert B._present("x") is True and B._present(" ") is False and B._present(ForgedStrip("")) is False
    assert code(B.check_build_output, D(ORDER_ID="ORD-1", CREATION_REQUEST_ID="CR-1"), order_id="ORD-1", creation_request_id="CR-1", learned_derived=False) == "BUILD_OUTPUT_PACKAGE_MISSING"
def test_forged_ne_outcome_access_declaration_is_a_conflict():
    d = NeverNe("PERMITTED_UNDER_DECLARED_FITTING_CONTRACT")
    assert code(B.check_conformance, {"OUTCOME_INFORMATION_ACCESS": d}, None, "FORBIDDEN") == "OUTCOME_ACCESS_DECLARATION_CONFLICT"
def test_permitted_contract_record_with_forged_values_is_malformed():
    rec = {"contract_ref": "CR", "order_id": NeverNe("OTHER"), "fit_generations": [], "declaration": "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT"}
    exp = {"order_id": "ORD-1", "fit_generations": []}
    assert code(B.check_permitted_contract, lambda: rec, exp, "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT") == "PERMITTED_FITTING_CONTRACT_MALFORMED"
