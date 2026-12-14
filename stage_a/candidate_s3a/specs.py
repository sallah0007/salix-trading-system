"""R70 CANDIDATE object tables (R69 S-3a byte table sections 3.1-3.8 as built) and their L1 (same-record) validators. L1 REUSES the existing checkers (`gateway.v038.check_h1/check_h2`,
`context.news_hub_v2.check_event_record/check_dimensions`) where they cover the rule, and adds only the rules R69 names. L2 is in adapter.py. CODER_AUTHORED; candidate only."""
from ..errors import Refusal
from ..gateway import v038 as V
from ..context import news_hub_v2 as N
from . import codec as C
from .codec import F, txt, TOK, VER, TS, U8, U64, H, ID, TVAL, DAY, SCOPE, enum, voc, ref, opq, opt, lst, st, tag, pgroup

def _bad(d, c): raise Refusal(str(d)[:80], code=c)

COVERAGE_BASIS = st(F("SOURCE_SET", lst(txt(1, 128), "asc", 1)), F("EVENT_CLASSES", lst(txt(1, 128), "asc", 1)),
                    F("APPLICABILITY", pgroup(F("APPLICABILITY_MAP_ID", txt(1, 128)), F("APPLICABILITY_MAP_VERSION", VER))),
                    F("WINDOW_START", TS), F("WINDOW_END", TS), F("VINTAGE_BASIS", txt(1, 128)))
# R71 (M4): ONE presence byte for the (APPLICABILITY_MAP_ID, APPLICABILITY_MAP_VERSION) group, as R69 3.8 states; the record keeps the two flat keys; a half-present group refuses at L0 and again at L1.
def cb_l1(cb, where):
    if (cb["APPLICABILITY_MAP_ID"] is None) != (cb["APPLICABILITY_MAP_VERSION"] is None): _bad(where, "CAND_COVERAGE_BASIS_APPLICABILITY_GROUP_INCOMPLETE")
    if not cb["WINDOW_START"] < cb["WINDOW_END"]: _bad(where, "CAND_COVERAGE_BASIS_WINDOW_NOT_START_BEFORE_END")      # D-S3A-11: end exclusive

REASON = lst(tag("REASON_CODE", "REASON_REF"), "ordered")

# ---- 3.1 Observation ---------------------------------------------------------------------------------------------------------------------------------------------------------
OBSERVATION = C.Obj("OBSERVATION", [F("instrument", TOK), F("timeframe", TOK), F("bar_identity", txt(1, 256)), F("broker_time", txt(1, 128)), F("utc_time", TS),
                                    F("broker_utc_rule", VER), F("source_provider", txt(1, 128)), F("raw_source_version", VER), F("schema_version", VER)])
# ---- 3.2 FINAL_RESOLUTION identity -------------------------------------------------------------------------------------------------------------------------------------
FINAL_IDENTITY = C.Obj("FINAL_RESOLUTION_IDENTITY", [F("consumer_id", txt(1, 128)), F("manifest_or_dataset_binding_id", opt(txt(1, 256))), F("scope", txt(1, 256)), F("window_fence_id", txt(1, 256))])
# ---- 3.3 TrackerSnapshotManifest ---------------------------------------------------------------------------------------------------------------------------------------
def _snap_l1(r, ctx):
    if r["query_asof"] > r["snapshot_fence_ts"]: _bad("query_asof", "CAND_SNAPSHOT_QUERY_ASOF_AFTER_FENCE")
    tfs = [w["timeframe"] for w in r["timeframe_watermarks"]]
    if len(set(tfs)) != len(tfs): _bad("timeframe_watermarks", "CAND_SNAPSHOT_TIMEFRAME_KEY_NOT_UNIQUE")      # R71 (M2): KEY uniqueness (Registry p102), not whole-element uniqueness
    for w in r["timeframe_watermarks"]:
        if w["watermark"] > r["snapshot_fence_ts"]: _bad(w["timeframe"], "CAND_SNAPSHOT_WATERMARK_AFTER_FENCE")
_T256 = txt(1, 256)
SNAPSHOT = C.Obj("TRACKER_SNAPSHOT_MANIFEST", [F("tracker_snapshot_id", _T256), F("instrument_id", TOK), F("timeframe_or_event_class", TOK)] + [F(n, _T256) for n in ("canonical_bar_or_event_identity", "broker_server_time_identity",
        "utc_identity", "broker_utc_rule_version", "source_provider_identity", "raw_source_version", "tracker_schema_calculation_family_version", "data_quality_missingness_staleness",
        "creation_effective_available_asof_identities")] +
        [F("data_vintage_mode", enum("DATA_VINTAGE_MODE")), F("external_enrichment_ids", lst(_T256, "asc", 0)), F("fence_read_boundary_identity", _T256), F("query_asof", TS), F("snapshot_fence_ts", TS),
         F("timeframe_watermarks", lst(st(F("timeframe", TOK), F("watermark", TS)), "asc", 1, key="timeframe"))], l1=_snap_l1)
# ---- 3.4 H1 ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def _h1_l1(r, ctx):
    V.check_h1(r, decision_window=False)          # REUSED: presence, ISSUER, PACKAGE_CLASS (class 3 refused), consumer/package mismatch, ML requirement, conditional groups, COVERAGE_BASIS rule
    if r["COVERAGE_BASIS"] is not None: cb_l1(r["COVERAGE_BASIS"], "H1.COVERAGE_BASIS")
    if not r["BOUND_FEATURE_IDS_AND_VERSIONS"]: _bad("BOUND_FEATURE_IDS_AND_VERSIONS", "CAND_H1_NO_BOUND_FEATURES")
H1 = C.Obj("H1_CONSUMER_BINDING", [
    F("CONSUMER_BINDING_ID", txt(1, 256)), F("CONSUMER_ID", txt(1, 128)), F("TARGET_CONSUMER", txt(1, 128)), F("REQUEST_ID", txt(1, 256)),
    F("BOUND_FEATURE_IDS_AND_VERSIONS", lst(st(F("feature_id", ID), F("feature_version", VER)), "asc", 1)), F("BOUND_PAYLOAD_OR_PACKAGE_ID", txt(1, 256)),
    F("PACKAGE_CLASS", enum("PACKAGE_CLASS")), F("PACKAGE_HASH", H), F("PURPOSE", txt(1, 256)), F("TEMPORAL_CONTRACT_ID", ref("TEMPORAL_CONTRACT_REF")), F("ELIGIBILITY_AS_OF_T", TS),
    F("SOURCE_VINTAGE_CAUSAL_POLICY_ID", ref("SOURCE_OR_CAUSAL_POLICY_REF")), F("RESOLVER_POLICY_ID", opq()), F("OMISSIONS_EXCLUSIONS_REASON_CODES", REASON), F("FINAL_PACKAGE_HASH", H),
    F("CREATED_TS", TS), F("ISSUER", enum("ISSUER")), F("BOUND_HEALTH_RESOLUTION_REF", ref("HEALTH_RESOLUTION_REF")), F("BOUND_HEALTH_RESOLVED_AT", TS),
    F("RESOLUTION_VISIBILITY_WATERMARK", opt(st(F("status_log_position", U64), F("resolver_observed_time", TS), F("status_log_ref", opt(opq()))))),
    F("MANIFEST_OR_DATASET_BINDING_ID", opt(txt(1, 256))), F("ML_MANIFEST_CLASS", opt(enum("ML_MANIFEST_CLASS"))), F("GENERATION_AUTHORITY_CLASS", opt(enum("GENERATION_AUTHORITY_CLASS"))),
    F("CONSUMER_STAGE", opt(voc("CONSUMER_STAGE"))), F("STAGE_ADVANCE_EVENT_REF", opt(opq())),
    F("CONTEXT_REQUIREMENT_CLASS", opt(enum("CONTEXT_REQUIREMENT_CLASS"))), F("SOURCE_AVAILABILITY_STATE", opt(enum("SOURCE_AVAILABILITY_STATE"))),
    F("COVERAGE_STATE", opt(enum("COVERAGE_STATE"))), F("EVENT_PRESENCE_STATE", opt(enum("EVENT_PRESENCE_STATE"))), F("COVERAGE_BASIS", opt(COVERAGE_BASIS)),
    F("APPLICABILITY_MAP_ID", opt(txt(1, 128))), F("APPLICABILITY_MAP_VERSION", opt(VER)), F("OPTIONAL_DEGRADED_POLICY_REF", opt(opq())),
    F("RESEARCH_FAMILY_REFERENCE", opt(opq())), F("FAMILY_LEDGER_STATE_REF", opt(opq())), F("REVOCATION_WATERMARK_REF", opt(opq())), F("REVOCATION_WATERMARK_OBSERVED_AT", opt(TS))], l1=_h1_l1)
# ---- 3.5 H2 ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def _h2_l1(r, ctx):
    V.check_h2(r)                                  # REUSED: required presence, EVENT_RECORD_REFS list, applicability group, COVERAGE_STATE vocabulary, degraded/prior-coverage reference rules
    cb_l1(r["COVERAGE_BASIS"], "H2.COVERAGE_BASIS")
    if not r["REQUESTED_WINDOW_START"] < r["REQUESTED_WINDOW_END"]: _bad("window", "CAND_H2_WINDOW_NOT_START_BEFORE_END")
    if any(len(x["candidate_opaque_hex"]) != 64 for x in r["EVENT_RECORD_REFS"]): _bad("EVENT_RECORD_REFS", "CAND_H2_EVENT_REF_NOT_A_RECORD_HASH")      # R71 (M3): each ref is the exact 32-byte EVENT_RECORD_HASH of the selected stored record
H2 = C.Obj("H2_CONTEXT_BINDING", [
    F("CONSUMER_BINDING_ID", txt(1, 256)), F("CONTEXT_REQUIREMENT_CLASS", enum("CONTEXT_REQUIREMENT_CLASS")), F("SOURCE_AVAILABILITY_STATE", enum("SOURCE_AVAILABILITY_STATE")),
    F("COVERAGE_STATE", enum("COVERAGE_STATE")), F("EVENT_PRESENCE_STATE", enum("EVENT_PRESENCE_STATE")), F("COVERAGE_BASIS", COVERAGE_BASIS),
    F("REQUESTED_WINDOW_START", TS), F("REQUESTED_WINDOW_END", TS), F("EVENT_RECORD_REFS", lst(opq(), "asc", 0)),
    F("APPLICABILITY_MAP_ID", opt(txt(1, 128))), F("APPLICABILITY_MAP_VERSION", opt(VER)), F("AVAILABLE_ASOF", TS),
    F("CONTEXT_PACKAGE_ID", txt(1, 256)), F("CONTEXT_PACKAGE_HASH", H), F("CONTEXT_OMISSIONS_REASON_CODES", REASON),
    F("OPTIONAL_DEGRADED_POLICY_REF", opt(opq())), F("PRIOR_COVERAGE_OBJECT_REF", opt(opq()))], l1=_h2_l1)
# ---- 3.6 EVENT_RECORD --------------------------------------------------------------------------------------------------------------------------------------------------------
def _event_l1(r, ctx):
    N.check_event_record(r)                        # REUSED: required presence, timestamps, ACTUAL stamps and max rule, value stamps, IMPACT_RATING vintage
    for grp in (("CONSENSUS_VALUE", "CONSENSUS_AVAILABLE_ASOF", "CONSENSUS_VALUE_VINTAGE"), ("PREVIOUS", "PREVIOUS_AVAILABLE_ASOF"), ("IMPACT_RATING", "IMPACT_RATING_VINTAGE")):
        have = [k for k in grp if r.get(k) is not None]
        if have and len(have) != len(grp): _bad(",".join(k for k in grp if k not in have), "CAND_EVENT_CONDITIONAL_GROUP_INCOMPLETE")
    act = ("ACTUAL_PUBLICLY_AVAILABLE_AT", "ACTUAL_SALIX_RECEIVED_AT", "ACTUAL_AVAILABLE_ASOF")
    if r["ACTUAL_VALUE"] is None and any(r.get(k) is not None for k in ("ACTUAL_RELEASE_AT",) + act): _bad("ACTUAL_*", "CAND_EVENT_ACTUAL_STAMPS_WITHOUT_VALUE")
    if r["ACTUAL_VALUE"] is not None and any(r.get(k) is None for k in act): _bad("ACTUAL_*", "CAND_EVENT_ACTUAL_STAMPS_MISSING")
    if r["REVISION_SEQ"] < 1: _bad("REVISION_SEQ", "CAND_EVENT_REVISION_SEQ_BELOW_ONE")
_EV = [F("EVENT_RECORD_ID", txt(1, 256)), F("EVENT_CLASS", txt(1, 128)), F("SOURCE_ID", txt(1, 128)), F("PROVIDER_ID", txt(1, 128)), F("SOURCE_VERSION", VER), F("SOURCE_CONTRACT_VERSION", VER),
       F("CONTEXT_SCOPE", SCOPE), F("EVENT_SCHEDULED_AT", TS), F("SCHEDULE_VINTAGE", txt(1, 128)), F("SCHEDULE_CLOCK_DOMAIN", txt(1, 128)), F("VALUE_VINTAGE", txt(1, 128)), F("RELEASE_NUMBER", U64),
       F("REVISION_ID", txt(1, 128)), F("REVISION_SEQ", U64), F("REVISION_AVAILABLE_AT", TS), F("PUBLICLY_AVAILABLE_AT", TS), F("SALIX_RECEIVED_AT", TS), F("AVAILABLE_ASOF", TS),
       F("SOURCE_TIMEZONE", txt(1, 64)), F("TIME_NORMALISATION_ID", VER), F("KNOWABILITY_MODE", enum("KNOWABILITY_MODE")), F("FACTUAL_PAYLOAD_HASH", H), F("QUALITY_STATE", voc("QUALITY_STATE")),
       F("SOURCE_CONTRACT_STATE", voc("SOURCE_CONTRACT_STATE")), F("MISSINGNESS_STALENESS_STATE", voc("MISSINGNESS_STALENESS_STATE")), F("REVISION_CORRECTION_LINEAGE", lst(opq(), "ordered", 0)),
       F("CAUSAL_AVAILABILITY", voc("CAUSAL_AVAILABILITY")), F("GOVERNING_MANIFEST_OR_PACKAGE_ID", txt(1, 256)), F("GOVERNING_MANIFEST_OR_PACKAGE_HASH", H),
       F("CONSENSUS_VALUE", opt(TVAL)), F("CONSENSUS_AVAILABLE_ASOF", opt(TS)), F("CONSENSUS_VALUE_VINTAGE", opt(txt(1, 128))), F("PREVIOUS", opt(TVAL)), F("PREVIOUS_AVAILABLE_ASOF", opt(TS)),
       F("ACTUAL_VALUE", opt(TVAL)), F("ACTUAL_RELEASE_AT", opt(TS)), F("ACTUAL_PUBLICLY_AVAILABLE_AT", opt(TS)), F("ACTUAL_SALIX_RECEIVED_AT", opt(TS)), F("ACTUAL_AVAILABLE_ASOF", opt(TS)),
       F("IMPACT_RATING", opt(voc("IMPACT_RATING"))), F("IMPACT_RATING_VINTAGE", opt(txt(1, 128))), F("SUPERSEDES_REF", opt(opq())), F("EVENT_RECORD_HASH", H)]
EVENT = C.Obj("EVENT_RECORD", _EV, self_hash="EVENT_RECORD_HASH", l1=_event_l1)
# ---- 3.7 DAILY_EVENT_STATE_RECORD --------------------------------------------------------------------------------------------------------------------------------------------
def _daily_l1(r, ctx):
    cb_l1(r["COVERAGE_BASIS"], "DAILY.COVERAGE_BASIS")
    req, src, cov, pres = r["CONTEXT_REQUIREMENT_CLASS"], r["SOURCE_AVAILABILITY_STATE"], r["COVERAGE_STATE"], r["EVENT_PRESENCE_STATE"]
    if pres == "NO_EVENT_RECORDED" and cov != "COMPLETE": _bad("NO_EVENT_RECORDED", "NO_EVENT_WITHOUT_COMPLETE")
    if src == "UNAVAILABLE" and cov == "COMPLETE":
        if r["PRIOR_COVERAGE_OBJECT_REF"] is None: _bad("PRIOR_COVERAGE_OBJECT_REF", "UNAVAILABLE_COMPLETE_INVALID")      # presence only here; containment and issue time are L2 (adapter)
    else:
        N.check_dimensions("OPTIONAL" if req == "OPTIONAL" else "NOT_REQUESTED", src, cov, pres, r["COVERAGE_BASIS"], r["OPTIONAL_DEGRADED_POLICY_REF"], r["PRIOR_COVERAGE_OBJECT_REF"] is not None, None, r["ISSUED_AT"], "DECISION_CUTOFF")
    if r["OPTIONAL_DEGRADED_POLICY_REF"] is not None and req != "OPTIONAL": _bad("OPTIONAL_DEGRADED_POLICY_REF", "CAND_DAILY_POLICY_REF_WITHOUT_OPTIONAL_CLASS")
    if r["CORRECTS_DAILY_EVENT_STATE_ID"] == r["DAILY_EVENT_STATE_ID"]: _bad("CORRECTS_DAILY_EVENT_STATE_ID", "CAND_DAILY_CORRECTS_ITSELF")
DAILY = C.Obj("DAILY_EVENT_STATE_RECORD", [
    F("DAILY_EVENT_STATE_ID", txt(1, 256)), F("GOVERNED_SCOPE", SCOPE), F("GOVERNED_DAY", DAY), F("ISSUED_AT", TS), F("CONTEXT_REQUIREMENT_CLASS", enum("CONTEXT_REQUIREMENT_CLASS")),
    F("SOURCE_AVAILABILITY_STATE", enum("SOURCE_AVAILABILITY_STATE")), F("COVERAGE_STATE", enum("COVERAGE_STATE")), F("EVENT_PRESENCE_STATE", enum("EVENT_PRESENCE_STATE")),
    F("COVERAGE_BASIS", COVERAGE_BASIS), F("SOURCE_POLICY_VERSION", VER), F("REASON_CODES", REASON), F("OPTIONAL_DEGRADED_POLICY_REF", opt(opq())),
    F("CORRECTS_DAILY_EVENT_STATE_ID", opt(txt(1, 256))), F("PRIOR_COVERAGE_OBJECT_REF", opt(opq())), F("RECORD_HASH", H)], self_hash="RECORD_HASH", l1=_daily_l1)
OBJECTS = {o.kind: o for o in (OBSERVATION, FINAL_IDENTITY, SNAPSHOT, H1, H2, EVENT, DAILY)}
