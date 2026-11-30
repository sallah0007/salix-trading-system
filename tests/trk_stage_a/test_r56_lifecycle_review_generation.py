"""R56 D10 (tracker_component/lifecycle RD4b review): executed probe before repair: `record_review(expected_review_generation=False)` against zero recorded reviews was accepted (`False != 0` is False) and `True`/`1.0` matched generation 1 (Python == conflates bool/int/float), so a non-int could pass the optimistic-concurrency check. Now only an exact int matches. No decision vocabulary
is defined (the review `decision` stays opaque, as before). Clears no gate."""
import pytest
from tracker_component.claims import Refusal
from tests.trk_stage_a.test_r48_replica_lifecycle import base, admit, disp, review
def test_review_generation_must_be_an_exact_int_and_genuine_flow_is_unchanged():
    j, s = base(); admit(s); disp(s)
    for bad in (False, 0.0, "0", None, -0):
        if bad == 0 and type(bad) is int: continue                                    # -0 is the int 0 (genuine)
        with pytest.raises(Refusal, match="REVIEW_GENERATION_MISMATCH"): review(s, gen=bad)
    n = j.head().seq; assert review(s, gen=0)["review_generation"] == 1 and j.head().seq == n + 1                      # genuine int restores
    j2, s2 = base(); admit(s2); disp(s2); review(s2, gen=0); n = j2.head().seq
    for bad in (True, 1.0, "1"):
        with pytest.raises(Refusal, match="REVIEW_GENERATION_MISMATCH|REVIEW_NOT_AGAINST"): review(s2, gen=bad)
        assert j2.head().seq == n
