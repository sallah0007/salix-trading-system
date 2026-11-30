"""R55 item 8: s28 report - identity decisions that ARE the survivor / relationship cases must carry the reference ('where applicable', Composer s28). Cross-field rule = reviewer judgement (labelled in report.py); nothing else changes."""
import unittest
from tracker_component import report as R

def body(**kw):
    b = {"SAFE_INTAKE_REPORT_ID": "T1", "BUILD_OUTPUT_PACKAGE": {"ID": "p", "HASH": "h"}, "REQUEST": {"REQUEST_ID": "r", "CREATION_REQUEST_ID": "c"}, "INTAKE_VERDICT": "REUSE_EXISTING", "FAILED_DIMENSIONS": [], "FAILED_DIMENSION_REASON_CODES": [],
         "IDENTITY_DECISION": "REUSE_EXISTING_CANONICAL_FEATURE", "RESULTING_FEATURE": None, "CANONICAL_SURVIVOR": None, "FEATURE_VERSION_RELATIONSHIP_REF": None, "DEPENDENCY_CLOSURE_REF": "d", "ANCESTRY_COMPLETENESS": "UNKNOWN",
         "CAUSAL_AVAILABILITY_VERDICT": "x", "SOURCE_VINTAGE_PROVENANCE_VERDICT": "x", "OUTCOME_INFORMATION_ACCESS_VERDICT": "x", "LEARNED_OR_FITTED_ANCESTRY_VERDICT": "x", "COMPLETION_SEMANTICS_VERDICT": "x",
         "CURRENTNESS_HEALTH_ELIGIBILITY_INITIAL_STATE": "x", "OMISSIONS_EXCLUSIONS_REASONS": [], "SAFE_INTAKE_TS": "t", "TRACKER_VERIFIER_ID": "v", "POLICY": {"ID": "i", "VERSION": "v", "HASH": "h"}}
    b.update(kw); return b
class T(unittest.TestCase):
    def test_survivor_and_relationship_decisions_need_their_reference(self):
        with self.assertRaises(R.ReportError): R.build_report(body(IDENTITY_DECISION="PURE_DUPLICATE_CANONICAL_SURVIVOR"))
        with self.assertRaises(R.ReportError): R.build_report(body(IDENTITY_DECISION="NEW_VERSION_OR_RELATIONSHIP"))
        self.assertIn("FINAL_REPORT_HASH", R.build_report(body(IDENTITY_DECISION="PURE_DUPLICATE_CANONICAL_SURVIVOR", CANONICAL_SURVIVOR="F9")))
        self.assertIn("FINAL_REPORT_HASH", R.build_report(body(IDENTITY_DECISION="NEW_VERSION_OR_RELATIONSHIP", FEATURE_VERSION_RELATIONSHIP_REF="FVR1")))
        self.assertIn("FINAL_REPORT_HASH", R.build_report(body()))                                                                           # other decisions unaffected
if __name__ == "__main__": unittest.main()
