"""E03/TR-06 walk gap: a ClaimRefusal in reserve_authority must classify FAILED_REQUESTED_BUILD (not NO_QUANT_FEATURE)
and record the construction-authority dimension. Supplied claims stub; no authority is invented."""
import unittest
from tracker_component.claims import Refusal as ClaimRefusal
from stage_a.tracker import quant_intake_adapter as QA


class _Claims:
    def __init__(self, exc=None): self.exc, self.calls = exc, 0
    def reserve(self, **kw):
        self.calls += 1
        if self.exc: raise self.exc
        return {"claim": "ok"}


class _Pkg:
    request_id, order_id, lookup_outcome = "r", "o", None


class ReserveAuthority(unittest.TestCase):
    def test_claim_refusal_is_failed_requested_build_with_dimension(self):
        adm = QA.Admission(classification="PENDING", subject_key="s")
        out = QA.reserve_authority(_Claims(ClaimRefusal("ORDER_UNVERIFIED")), _Pkg, adm)
        self.assertIsNone(out)
        self.assertEqual(adm.classification, QA.FAILED_REQUESTED_BUILD)
        self.assertNotEqual(adm.classification, QA.NO_QUANT_FEATURE)
        self.assertIn(("CONSTRUCTION_AUTHORITY", "ORDER_UNVERIFIED"), adm.failed)

    def test_positive_control_reservation_leaves_admission_untouched(self):
        adm = QA.Admission(classification="PENDING", subject_key="s")
        self.assertEqual(QA.reserve_authority(_Claims(), _Pkg, adm), {"claim": "ok"})
        self.assertEqual(adm.classification, "PENDING"); self.assertEqual(adm.failed, [])
