"""R70 SYNTHETIC FIXTURES (never defaults, never adopted values): every code, vocabulary member, ceiling value, hash and id here exists only for candidate tests."""
import copy
from stage_a.candidate_s3a import profile as P, codec as C, specs as S
SYN_ENUMS = {"REASON_CODE": {"SYN_REASON_A": 1, "SYN_REASON_B": 2}}              # SYNTHETIC reason-code table
SYN_VOCAB = {"QUALITY_STATE": {"SYN_Q_OK"}, "SOURCE_CONTRACT_STATE": {"SYN_SC_OK"}, "MISSINGNESS_STALENESS_STATE": {"SYN_M_NONE"}, "CAUSAL_AVAILABILITY": {"SYN_CA_OK"},
             "IMPACT_RATING": {"SYN_IMPACT_HIGH"}, "CONSUMER_STAGE": {"SYN_STAGE_1"}}
SYN_CEIL = {"MAX_OPCODE_COUNT_PER_PROGRAM": 20, "MAX_BRANCH_COUNT": 4, "MAX_VECTOR_LENGTH": 0, "MAX_MATRIX_ROWS": 0, "MAX_MATRIX_COLS": 0, "MAX_STATE_ELEMENTS": 0, "MAX_REDUCTION_LENGTH": 0}   # SYNTHETIC
def ctx(vocab=True, enums=True): return C.Ctx(P.candidate_tables(SYN_ENUMS if enums else None), SYN_VOCAB if vocab else None)
def hx(n, b): return ("%02x" % b) * n
def rref(fam, tid="aa", ver="", h=None): return {"ref_type": fam, "target_id_hex": tid, "target_version_hex": ver, "target_hash_hex": h}
def opaque(hexs): return {"candidate_opaque_hex": hexs}
CB = {"SOURCE_SET": ["src-b", "src-a"], "EVENT_CLASSES": ["cls-1"], "APPLICABILITY_MAP_ID": "map-1", "APPLICABILITY_MAP_VERSION": "v1", "WINDOW_START": 1000, "WINDOW_END": 2000, "VINTAGE_BASIS": "vint-1"}
def observation(): return {"instrument": "XAUUSD", "timeframe": "H4", "bar_identity": "bar-0001", "broker_time": "2026-01-02T03:00:00", "utc_time": 1767322800000000000,
                            "broker_utc_rule": "rule-1", "source_provider": "prov-1", "raw_source_version": "raw-1", "schema_version": "obs-1"}
def final_identity(): return {"consumer_id": "FW", "manifest_or_dataset_binding_id": None, "scope": "scope-1", "window_fence_id": "wf-1"}
def snapshot():
    r = {n: "v-" + n[:6] for n in ("tracker_snapshot_id", "instrument_id", "timeframe_or_event_class", "canonical_bar_or_event_identity", "broker_server_time_identity", "utc_identity",
         "broker_utc_rule_version", "source_provider_identity", "raw_source_version", "tracker_schema_calculation_family_version", "data_quality_missingness_staleness", "creation_effective_available_asof_identities", "fence_read_boundary_identity")}
    r.update({"data_vintage_mode": "ORIGINAL_AS_OBSERVED", "external_enrichment_ids": ["enr-b", "enr-a"], "query_asof": 90, "snapshot_fence_ts": 100,
              "timeframe_watermarks": [{"timeframe": "M5", "watermark": 80}, {"timeframe": "H4", "watermark": 70}]}); return r
def h1(ctx_group=True):
    r = {"CONSUMER_BINDING_ID": "cbid-1", "CONSUMER_ID": "FW", "TARGET_CONSUMER": "FW", "REQUEST_ID": "req-1", "BOUND_FEATURE_IDS_AND_VERSIONS": [{"feature_id": hx(16, 2), "feature_version": "f-v1"}],
         "BOUND_PAYLOAD_OR_PACKAGE_ID": "pkg-1", "PACKAGE_CLASS": "FW_PACKAGE", "PACKAGE_HASH": hx(32, 0x11), "PURPOSE": "purpose-1", "TEMPORAL_CONTRACT_ID": rref("TEMPORAL_CONTRACT_REF", "01", "7631", hx(32, 3)),
         "ELIGIBILITY_AS_OF_T": 100, "SOURCE_VINTAGE_CAUSAL_POLICY_ID": rref("SOURCE_OR_CAUSAL_POLICY_REF", "02"), "RESOLVER_POLICY_ID": opaque("0a0b"),
         "OMISSIONS_EXCLUSIONS_REASON_CODES": [{"enum": "SYN_REASON_A"}, {"ref": rref("REASON_REF", "03")}], "FINAL_PACKAGE_HASH": hx(32, 0x22), "CREATED_TS": 50, "ISSUER": "TRACKER_CONSUMER_GATEWAY",
         "BOUND_HEALTH_RESOLUTION_REF": rref("HEALTH_RESOLUTION_REF", "04", "7631", hx(32, 4)), "BOUND_HEALTH_RESOLVED_AT": 60,
         "RESOLUTION_VISIBILITY_WATERMARK": {"status_log_position": 7, "resolver_observed_time": 61, "status_log_ref": None}}
    if ctx_group: r.update({"CONTEXT_REQUIREMENT_CLASS": "REQUIRED", "SOURCE_AVAILABILITY_STATE": "AVAILABLE", "COVERAGE_STATE": "COMPLETE", "EVENT_PRESENCE_STATE": "EVENTS_PRESENT", "COVERAGE_BASIS": copy.deepcopy(CB),
                            "APPLICABILITY_MAP_ID": "map-1", "APPLICABILITY_MAP_VERSION": "v1"})
    return r
def event_ref_hash():
    """R71 (M3): H2 refs are the EVENT_RECORD_HASH of the exact stored record: the sealed fixture event's hash (the codec's seal; cross-checked against the stored record in the adapter tests)."""
    return C.seal(S.EVENT, event(), ctx())["EVENT_RECORD_HASH"]
def h2():
    return {"CONSUMER_BINDING_ID": "cbid-1", "CONTEXT_REQUIREMENT_CLASS": "REQUIRED", "SOURCE_AVAILABILITY_STATE": "AVAILABLE", "COVERAGE_STATE": "COMPLETE", "EVENT_PRESENCE_STATE": "EVENTS_PRESENT",
            "COVERAGE_BASIS": copy.deepcopy(CB), "REQUESTED_WINDOW_START": 1000, "REQUESTED_WINDOW_END": 2000, "EVENT_RECORD_REFS": [opaque(event_ref_hash())], "APPLICABILITY_MAP_ID": "map-1", "APPLICABILITY_MAP_VERSION": "v1",
            "AVAILABLE_ASOF": 100, "CONTEXT_PACKAGE_ID": "ctxpkg-1", "CONTEXT_PACKAGE_HASH": hx(32, 0x33), "CONTEXT_OMISSIONS_REASON_CODES": []}
def event(eid="ev1-1", seq=1, payload=0x55, actual=True):
    r = {"EVENT_RECORD_ID": eid, "EVENT_CLASS": "cls-1", "SOURCE_ID": "src-a", "PROVIDER_ID": "prov-1", "SOURCE_VERSION": "sv-1", "SOURCE_CONTRACT_VERSION": "scv-1", "CONTEXT_SCOPE": {"scope_kind": "INSTRUMENT", "value": "XAUUSD"},
         "EVENT_SCHEDULED_AT": 10, "SCHEDULE_VINTAGE": "sch-1", "SCHEDULE_CLOCK_DOMAIN": "clk-1", "VALUE_VINTAGE": "val-1", "RELEASE_NUMBER": 1, "REVISION_ID": "rev-%d" % seq, "REVISION_SEQ": seq,
         "REVISION_AVAILABLE_AT": 20, "PUBLICLY_AVAILABLE_AT": 20, "SALIX_RECEIVED_AT": 21, "AVAILABLE_ASOF": 21, "SOURCE_TIMEZONE": "UTC", "TIME_NORMALISATION_ID": "tn-1", "KNOWABILITY_MODE": "OBSERVED",
         "FACTUAL_PAYLOAD_HASH": hx(32, payload), "QUALITY_STATE": "SYN_Q_OK", "SOURCE_CONTRACT_STATE": "SYN_SC_OK", "MISSINGNESS_STALENESS_STATE": "SYN_M_NONE", "REVISION_CORRECTION_LINEAGE": [],
         "CAUSAL_AVAILABILITY": "SYN_CA_OK", "GOVERNING_MANIFEST_OR_PACKAGE_ID": "gov-1", "GOVERNING_MANIFEST_OR_PACKAGE_HASH": hx(32, 0x66),
         "CONSENSUS_VALUE": None, "CONSENSUS_AVAILABLE_ASOF": None, "CONSENSUS_VALUE_VINTAGE": None, "PREVIOUS": None, "PREVIOUS_AVAILABLE_ASOF": None, "ACTUAL_VALUE": None, "ACTUAL_RELEASE_AT": None,
         "ACTUAL_PUBLICLY_AVAILABLE_AT": None, "ACTUAL_SALIX_RECEIVED_AT": None, "ACTUAL_AVAILABLE_ASOF": None, "IMPACT_RATING": None, "IMPACT_RATING_VINTAGE": None, "SUPERSEDES_REF": None, "EVENT_RECORD_HASH": None}
    if actual: r.update({"ACTUAL_VALUE": {"value_kind": "BINARY64_BITS", "bits_hex": "3ff0000000000000"}, "ACTUAL_RELEASE_AT": 19, "ACTUAL_PUBLICLY_AVAILABLE_AT": 20, "ACTUAL_SALIX_RECEIVED_AT": 21, "ACTUAL_AVAILABLE_ASOF": 21,
                         "IMPACT_RATING": "SYN_IMPACT_HIGH", "IMPACT_RATING_VINTAGE": "imp-1"})
    return r
def daily(did="day-1", issued=30, **kw):
    r = {"DAILY_EVENT_STATE_ID": did, "GOVERNED_SCOPE": {"scope_kind": "INSTRUMENT", "value": "XAUUSD"}, "GOVERNED_DAY": "2026-01-02", "ISSUED_AT": issued, "CONTEXT_REQUIREMENT_CLASS": "REQUIRED",
         "SOURCE_AVAILABILITY_STATE": "AVAILABLE", "COVERAGE_STATE": "COMPLETE", "EVENT_PRESENCE_STATE": "EVENTS_PRESENT", "COVERAGE_BASIS": copy.deepcopy(CB), "SOURCE_POLICY_VERSION": "pol-1", "REASON_CODES": [],
         "OPTIONAL_DEGRADED_POLICY_REF": None, "CORRECTS_DAILY_EVENT_STATE_ID": None, "PRIOR_COVERAGE_OBJECT_REF": None, "RECORD_HASH": None}
    r.update(kw); return r
