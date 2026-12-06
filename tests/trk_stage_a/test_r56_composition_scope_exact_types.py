"""R56 s33: composition compares an integrity report's subject/request and a research-lineage triple with `!=`/tuple equality; forged str comparisons made a report for another subject/request, or a foreign lineage, look matching. Synthetic only."""
from types import SimpleNamespace as NS
from stage_a.tracker.composition import Composition
from stage_a.tracker.registry_integrity import IntegrityReport

class NeverNe(str):
    def __ne__(self, o): return False
    def __eq__(self, o): return True
    __hash__ = str.__hash__
class SubReport(IntegrityReport): pass

def rep(**k):
    d = dict(subject="F:1", findings=(), overall="PASS", creation_request_id="REQ-1", checked_at=10); d.update(k); return IntegrityReport(**d)
PKG = NS(request_id="REQ-1")
def defect(r): return Composition._report_scope_defect(r, "F:1", PKG, 12, 5)

def test_plain_report_in_scope_has_no_defect_and_wrong_ones_are_named():
    assert defect(rep()) is None
    assert defect(rep(subject="F:2")) == "SUBJECT_DIFFERS_FROM_ACCEPTED_FEATURE"
    assert defect(rep(creation_request_id="REQ-2")) == "CREATION_REQUEST_DIFFERS_FROM_PACKAGE"
def test_forged_ne_subject_or_request_and_subclassed_report_are_malformed():
    assert defect(rep(subject=NeverNe("F:2"))) == "MALFORMED"
    assert defect(rep(creation_request_id=NeverNe("REQ-2"))) == "MALFORMED"
    assert defect(SubReport(subject="F:1", findings=(), overall="PASS", creation_request_id="REQ-1", checked_at=10)) == "MALFORMED"
