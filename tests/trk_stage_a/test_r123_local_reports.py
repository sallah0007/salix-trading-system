"""R123 S3 (L11/L12; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; read only). TB74 reproductions on R122: (1) a GOOD row with the authorised request accepted Instrument EURUSD while the exact broker symbol stayed gold, and a changed Variable ID / version / units / value revision / calculation run / input interval; (2) `verified_use` passed with the correct six destination keys although the delivered row carried Sample value 109 or Status Quarantined, or the proof was the same receipt at check 2000 or at an OLD revision; (3) MR10 strict scope still completed when the evidence validation record's requester or request id had changed."""
import unittest
from stage_a.candidate_s3a import sim_local_reports as R
from .test_r119_local_reports import GOOD, EVID, SRC, AUTH, IDENT, PROOF, RECORDS, Mr10Mr13
from .r126_dest import complete
OK = dict(cadence_known=True, calendar_known=True, adapter_known=True)
FW = complete({"Receipt ID": "RC-F", "Package ID": "PK-F", "Use reference": "U-F", "Requested by": "FW", "Request version": "v1", "Destination": "FW", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
def V(row, **k): return R.validate_composer_row(row, **dict(dict(evidence=dict(EVID), source_values=SRC, request=AUTH), **k))
class Identity(unittest.TestCase):
    def test_1_each_authorised_identity_field_changed_alone_is_refused(self):
        self.assertTrue(V(dict(GOOD))["verified_use"])
        for col, val, code in (("Instrument", "EURUSD", "INSTRUMENT_NOT_THE_AUTHORISED_INSTRUMENT"), ("Variable ID", "OTHER", "VARIABLE_ID_NOT_THE_AUTHORISED_VARIABLE_ID"), ("Version", "v2", "VERSION_NOT_THE_AUTHORISED_VERSION"), ("Units", "pips", "UNITS_NOT_THE_AUTHORISED_UNITS"), ("Input interval", "M15", "INPUT_INTERVAL_NOT_THE_AUTHORISED_INPUT_INTERVAL"), ("Output interval", "M15", "OUTPUT_INTERVAL_NOT_THE_AUTHORISED_OUTPUT_INTERVAL"), ("Value ID and revision", GOOD["Value ID and revision"] + "-OLD", "VALUE_REVISION_NOT_THE_AUTHORISED_VALUE_REVISION"), ("Calculation run", "RUN-OTHER", "CALCULATION_RUN_NOT_THE_AUTHORISED_CALCULATION_RUN")):
            got = V(dict(GOOD, **{col: val})); self.assertFalse(got["verified_use"], col); self.assertIn(code, got["problems"], col)
    def test_2_an_authorised_request_missing_any_identity_key_is_malformed(self):
        for k in ("instrument", "variable_id", "version", "units", "input_interval", "output_interval", "value_revision", "calculation_run"): self.assertIn("AUTHORISED_REQUEST_MALFORMED", V(dict(GOOD), request={a: b for a, b in AUTH.items() if a != k})["problems"], k)
class Use(unittest.TestCase):
    def test_3_the_delivered_row_and_the_proof_are_bound_to_the_sample_status_check_revision_and_cutoff(self):
        base = V(dict(GOOD)); self.assertTrue(R.verified_use(FW, expected=FW, proof=PROOF, base=base, identity=IDENT, **OK)["verified_use"])
        self.assertTrue(R.verified_use(dict(FW, **{"Sample value": IDENT["sample"], "Status": "proven-use"}), expected=FW, proof=PROOF, base=base, identity=IDENT, **OK)["verified_use"])
        for n, dest, proof, want in (("sample 109", dict(FW, **{"Sample value": "109"}), PROOF, "DESTINATION_SAMPLE_VALUE_NOT_THE_PROVEN_SAMPLE"), ("quarantined", dict(FW, Status="Quarantined"), PROOF, "DESTINATION_STATUS_NOT_PROVEN_USE"),
                                     ("check 2000", FW, dict(PROOF, check=2000), "PROOF_NOT_FOR_THIS_DELIVERY:check"), ("revision OLD", FW, dict(PROOF, revision="OLD"), "PROOF_NOT_FOR_THIS_DELIVERY:revision"), ("cutoff", FW, dict(PROOF, cutoff=5), "PROOF_NOT_FOR_THIS_DELIVERY:cutoff"), ("check bool", FW, dict(PROOF, check=True), "PROOF_NOT_FOR_THIS_DELIVERY:check")):
            got = R.verified_use(dest, expected=FW, proof=proof, base=base, identity=IDENT, **OK); self.assertFalse(got["verified_use"], n); self.assertIn(want, got["why"], n)
        self.assertIn("PROOF_IDENTITY_NOT_SUPPLIED", R.verified_use(FW, expected=FW, proof=PROOF, base=base, identity={k: v for k, v in IDENT.items() if k != "check"}, **OK)["why"])
class Mr10(unittest.TestCase):
    CH = dict(Mr10Mr13.CH, request_id="REQ-1")
    def recs(self, **over): return {k: dict(v, order="ORD-1", requester=self.CH["requester"], request_id="REQ-1", **over) for k, v in RECORDS.items()}
    def test_4_a_validation_record_of_another_requester_or_request_is_no_evidence(self):
        self.assertTrue(R.join_mr10(dict(self.CH), records=self.recs(), strict_scope=True)["complete"])
        r1 = self.recs(); r1["EV-validation"] = dict(r1["EV-validation"], requester="someone-else"); g1 = R.join_mr10(dict(self.CH), records=r1, strict_scope=True); self.assertFalse(g1["complete"]); self.assertIn("EVIDENCE_FOR_ANOTHER_REQUESTER:validation", g1["withheld"])
        r2 = self.recs(); r2["EV-validation"] = dict(r2["EV-validation"], request_id="REQ-2"); g2 = R.join_mr10(dict(self.CH), records=r2, strict_scope=True); self.assertFalse(g2["complete"]); self.assertIn("EVIDENCE_FOR_ANOTHER_REQUEST:validation", g2["withheld"])
    def test_5_strict_scope_requires_the_requester_and_request_id_on_every_record(self):
        for k in ("requester", "request_id", "order"):
            r = self.recs(); r["EV-validation"] = {a: b for a, b in r["EV-validation"].items() if a != k}; self.assertFalse(R.join_mr10(dict(self.CH), records=r, strict_scope=True)["complete"], k)
if __name__ == "__main__": unittest.main()
