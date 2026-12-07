"""R56 s36 (D11, Contract V0.38 H1 PACKAGE_CLASS 'NEUTRAL_GOVERNED_PACKAGE where explicitly authorized'; contract text: no implicit exemption, a separately governed neutral class must permit it). Synthetic only."""
import pytest
from stage_a.gateway import v038 as V
from stage_a.gateway.v038 import Refusal
from tests.trk_stage_a.test_r11_both import pair

def _code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
    return None

def test_neutral_class_is_refused_while_no_governed_authorization_exists():
    fw, _ = pair()
    assert _code(V.check_h1, dict(fw, PACKAGE_CLASS="NEUTRAL_GOVERNED_PACKAGE")) == "NEUTRAL_PACKAGE_NOT_AUTHORIZED"
    assert _code(V.check_h1, dict(fw, CONSUMER_ID="OTHER", PACKAGE_CLASS="NEUTRAL_GOVERNED_PACKAGE")) == "NEUTRAL_PACKAGE_NOT_AUTHORIZED"

def test_lane_classes_and_unknown_names_unchanged():
    fw, ml = pair()
    assert _code(V.check_h1, fw) is None and _code(V.check_h1, ml) is None
    assert _code(V.check_h1, dict(fw, PACKAGE_CLASS="GARCH")) == "BAD_PACKAGE_CLASS"          # lane names are not classes (V0.38 design rule)

def test_authorization_only_by_governed_enumeration(monkeypatch):
    fw, _ = pair()
    monkeypatch.setattr(V, "AUTHORIZED_NEUTRAL_PACKAGE_CLASSES", ("NEUTRAL_GOVERNED_PACKAGE",))
    assert _code(V.check_h1, dict(fw, PACKAGE_CLASS="NEUTRAL_GOVERNED_PACKAGE")) is None   # control: the refusal is the enumeration's absence, not a blanket ban

def test_other_consumer_label_is_shape_evidence_only_not_authorization_of_a_third_consumer():
    """CHARACTERIZATION of a HELD gap in the SHAPE helper only (the ordinary issuer is gated separately: see test_r56_third_consumer_issue_gate). Not a conformance claim. H1 says CONSUMER_ID = FW | ML | 'other authorized consumer'. No governed enumeration of authorized consumers exists in any source read, so
    check_h1 validates only that the label is an exact non-empty str; the earlier `CONSUMER_ID="OTHER"` positive fixture therefore proves the lane-class shape, NOT that a third consumer is authorized. If a governed
    consumer list is supplied, this test must change to refuse unlisted labels."""
    fw, _ = pair()
    assert _code(V.check_h1, dict(fw, CONSUMER_ID="ANY-UNLISTED-LABEL")) is None
