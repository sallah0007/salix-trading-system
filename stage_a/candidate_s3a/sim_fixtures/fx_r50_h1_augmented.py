"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r50_h1_augmented.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.shared.consumer_lanes import ConsumerManifest as M
def h1(**o):
    d = {k: "x" for k in ("CONSUMER_BINDING_ID", "CONSUMER_ID", "TARGET_CONSUMER", "REQUEST_ID", "BOUND_PAYLOAD_OR_PACKAGE_ID", "PACKAGE_HASH", "PURPOSE", "TEMPORAL_CONTRACT_ID", "SOURCE_VINTAGE_CAUSAL_POLICY_ID", "RESOLVER_POLICY_ID", "FINAL_PACKAGE_HASH", "BOUND_HEALTH_RESOLUTION_REF")}
    d.update(CONSUMER_BINDING_ID="B1", CONSUMER_ID="FW", TARGET_CONSUMER="FW", REQUEST_ID="rq1", PACKAGE_CLASS="FW_PACKAGE", BOUND_FEATURE_IDS_AND_VERSIONS=[["f", "1"]], ELIGIBILITY_AS_OF_T=10, OMISSIONS_EXCLUSIONS_REASON_CODES=[], CREATED_TS=1,
             ISSUER="TRACKER_CONSUMER_GATEWAY", BOUND_HEALTH_RESOLVED_AT=1, RESOLUTION_VISIBILITY_WATERMARK=1, MANIFEST_OR_DATASET_BINDING_ID="M1"); d.update(o); return d
FWML = lambda: {"fw": M("fw", "FW", (b"a",)), "ml": M("ml", "ML", (b"a",), derived_from="fw")}
Q = b"quant"
def mlh1(req="ml-rq", mid="MM1", **o):
    d = dict(CONSUMER_BINDING_ID="MB1", CONSUMER_ID="ML", TARGET_CONSUMER="ML", REQUEST_ID=req, PACKAGE_CLASS="ML_PACKAGE", ML_MANIFEST_CLASS="OFFICIAL_ML_TRAINING_MANIFEST", GENERATION_AUTHORITY_CLASS="ML_STANDALONE", MANIFEST_OR_DATASET_BINDING_ID=mid); d.update(o); return h1(**d)
