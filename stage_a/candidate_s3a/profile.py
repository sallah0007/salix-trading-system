"""R70 candidate profile: ONE pinned candidate schema/profile identity and a manifest mapping every R69 decision D-S3A-01..27 (plus R70 additions) to the choice actually built.
Every choice is an EXPERIMENTAL ENGINEERING CHOICE taken from the R69 recommendations; none is adopted. Candidate identity hashes are labelled and never governed.
Domain strings deliberately do NOT use the R69 proposed `SALIX_R57_*` strings: a candidate digest must not be mistakable for (or equal to) a governed identity."""
import hashlib, json
from ..schema.encoding import CodeTables
from ..schema.candidate_code_tables import candidate_tables as _base_tables

PROFILE_ID = "SALIX_R71_CANDIDATE_S3A_PROFILE_V2"
PRIOR_PROFILE_IDS = ("SALIX_R70_CANDIDATE_S3A_PROFILE_V1",)      # V1 bytes/digests are NOT readable under V2: the envelope refuses them (CAND_ENVELOPE_PROFILE_MISMATCH); no V1 reader exists; V1 evidence is historical only
NOT_GOVERNED = "CANDIDATE_NOT_GOVERNED_NOT_ADOPTED"
def domain(kind: str) -> bytes: return ("%s/%s" % (PROFILE_ID, kind)).encode("ascii")

# Candidate numbering for enums the R69 table needs (names source-backed where R69 says so; NUMBERS are the author's proposal, same convention as candidate_code_tables: start at 1 in listed order, 0 invalid).
_NEW_ENUMS = {
    "PACKAGE_CLASS": ("FW_PACKAGE", "ML_PACKAGE", "NEUTRAL_GOVERNED_PACKAGE"),
    "ISSUER": ("TRACKER_CONSUMER_GATEWAY",),
    "DATA_VINTAGE_MODE": ("ORIGINAL_AS_OBSERVED", "CURRENT_CORRECTED", "CURRENT_RECOMPUTED"),
    "ML_MANIFEST_CLASS": ("OFFICIAL_ML_TRAINING_MANIFEST", "ML_SIMULATION_MANIFEST", "RESEARCH_MANIFEST"),
    "GENERATION_AUTHORITY_CLASS": ("ML_STANDALONE", "ML_FW_AUGMENTED"),
    "CONTEXT_REQUIREMENT_CLASS": ("REQUIRED", "OPTIONAL", "NOT_REQUESTED"),
    "SOURCE_AVAILABILITY_STATE": ("AVAILABLE", "UNAVAILABLE", "NOT_EVALUATED"),
    "COVERAGE_STATE": ("COMPLETE", "PARTIAL", "DELAYED", "UNKNOWN", "NOT_EVALUATED"),
    "EVENT_PRESENCE_STATE": ("EVENTS_PRESENT", "NO_EVENT_RECORDED", "UNKNOWN", "NOT_EVALUATED"),
    "KNOWABILITY_MODE": ("OBSERVED", "MODELED_VALIDATED", "MODELED_EXPLORATORY", "UNKNOWN"),
}
def candidate_tables(extra_enums=None) -> CodeTables:
    """The base candidate tables (REF families included) plus the R70 enums. `extra_enums` = SYNTHETIC FIXTURE tables a test supplies (e.g. a REASON_CODE set): absent means every use of that set refuses. admitted_source stays None (provisional)."""
    b = _base_tables(); enums = dict(b.enums)
    enums.update({k: {s: i for i, s in enumerate(v, 1)} for k, v in _NEW_ENUMS.items()})
    if extra_enums: enums.update(extra_enums)
    return CodeTables(enums=enums, ref_types=dict(b.ref_types), admitted_source=None)

# Per-field REF family map (R69-M1). FAMILY = an existing Annex REF family name in candidate_code_tables (structured REF encoding preserved);
# UNMAPPED = no family exists in the tables read; carried as a separately labelled candidate opaque field which can establish NO governed authority.
FIELD_REF_MAP = {
    "H1.TEMPORAL_CONTRACT_ID": ("FAMILY", "TEMPORAL_CONTRACT_REF"),
    "H1.SOURCE_VINTAGE_CAUSAL_POLICY_ID": ("FAMILY", "SOURCE_OR_CAUSAL_POLICY_REF"),
    "H1.BOUND_HEALTH_RESOLUTION_REF": ("FAMILY", "HEALTH_RESOLUTION_REF"),
    "H1.OMISSIONS_EXCLUSIONS_REASON_CODES[ref]": ("FAMILY", "REASON_REF"),
    "H2.CONTEXT_OMISSIONS_REASON_CODES[ref]": ("FAMILY", "REASON_REF"),
    "DAILY.REASON_CODES[ref]": ("FAMILY", "REASON_REF"),
    "H1.RESOLVER_POLICY_ID": ("UNMAPPED", "no RESOLVER_POLICY family in the candidate tables; contracts.py holds a governed 4-part reference not in the Annex family list"),
    "H1.STAGE_ADVANCE_EVENT_REF": ("UNMAPPED", "no family; no consumer in the repository"),
    "H1.RESEARCH_FAMILY_REFERENCE": ("UNMAPPED", "no family; no consumer in the repository"),
    "H1.FAMILY_LEDGER_STATE_REF": ("UNMAPPED", "no family in the tables read (ml/consumption_claim names the concept)"),
    "H1.OPTIONAL_DEGRADED_POLICY_REF": ("UNMAPPED", "no family"),
    "H1.REVOCATION_WATERMARK_REF": ("UNMAPPED", "no family"),
    "H1.RESOLUTION_VISIBILITY_WATERMARK.status_log_ref": ("UNMAPPED", "no family"),
    "H2.OPTIONAL_DEGRADED_POLICY_REF": ("UNMAPPED", "no family"),
    "H2.PRIOR_COVERAGE_OBJECT_REF": ("UNMAPPED", "no family"),
    "H2.EVENT_RECORD_REFS[]": ("UNMAPPED", "no family; V2 candidate convention (R71-03): the raw 32-byte EVENT_RECORD_HASH of the exact stored record selected at the cutoff (revisions share EVENT_RECORD_ID, so the logical id is NOT the reference)"),
    "DAILY.OPTIONAL_DEGRADED_POLICY_REF": ("UNMAPPED", "no family"),
    "DAILY.PRIOR_COVERAGE_OBJECT_REF": ("UNMAPPED", "no family"),
    "EVENT.REVISION_CORRECTION_LINEAGE[]": ("UNMAPPED", "no family"),
    "EVENT.SUPERSEDES_REF": ("UNMAPPED", "no family (candidate value: predecessor EVENT_RECORD_HASH bytes)"),
}

# D-S3A-01..27 -> the choice built. "REC" = R69 recommendation taken; "CAND" = candidate-only deviation or addition, stated.
CHOICES = {
 "D-S3A-01": ("REC", "instrument/timeframe are TOKEN64 text (V2: also the snapshot instrument_id, timeframe_or_event_class and watermark timeframe fields; V1 declared the first two as 1..256 text)"),
 "D-S3A-02": ("REC", "broker_time is BYTE_STRING 1..128 identity text"),
 "D-S3A-03": ("REC", "external_enrichment_ids ascending by element encoding, empty allowed"),
 "D-S3A-04": ("REC", "bound feature list ascending, count >= 1"),
 "D-S3A-05": ("REC", "PACKAGE_HASH, FINAL_PACKAGE_HASH, CONTEXT_PACKAGE_HASH are SUPPLIED HASH256 values; the codec computes none and checks length only"),
 "D-S3A-06": ("CAND", "R69-M1 correction: known REF families keep the Annex structured REF encoding; unmapped references are labelled candidate opaque fields (FIELD_REF_MAP)"),
 "D-S3A-07": ("REC", "H1 excludes PRIOR_COVERAGE_OBJECT_REF"),
 "D-S3A-08": ("REC", "CONSUMER_STAGE, STAGE_ADVANCE_EVENT_REF, RESEARCH_FAMILY_REFERENCE, FAMILY_LEDGER_STATE_REF carried, no L2 interpretation; delivery using them stays unqualified in the adapter"),
 "D-S3A-09": ("REC", "H2 INCLUDED"),
 "D-S3A-10": ("REC", "visibility watermark is one optional struct"),
 "D-S3A-11": ("REC", "window end exclusive; start < end required"),
 "D-S3A-12": ("REC", "COVERAGE_BASIS is the 3.8 struct; V2 uses ONE presence byte for the (APPLICABILITY_MAP_ID, APPLICABILITY_MAP_VERSION) group as the table states (V1 emitted two bytes: a deviation, withdrawn in V2)"),
 "D-S3A-13": ("REC", "R-E1..R-E5,R-E7..R-E9 as R68 2.3"),
 "D-S3A-14": ("REC", "REVISION_ID and REVISION_SEQ are two fields"),
 "D-S3A-15": ("REC", "TAGGED_VALUE for consensus/previous/actual: UINT8 value_kind {1 BINARY64_BITS, 2 BYTE_STRING} (V2; V1 used ENUM UINT16: a deviation, withdrawn)"),
 "D-S3A-16": ("REC", "vintage fields opaque text; RELEASE_NUMBER UINT64"),
 "D-S3A-17": ("REC", "stored hash is the LAST field; preimage = domain + all earlier fields"),
 "D-S3A-18": ("REC", "GOVERNED_DAY is 10-byte ISO date text"),
 "D-S3A-19": ("REC", "R-S1/R-S2; wire field OMISSIONS_DELAYS_REASON_CODES appears as record key REASON_CODES (the repository's 'either name' convention)"),
 "D-S3A-20": ("REC", "closed vocabularies are codec parameters; absent set refuses; V2 also enforces the TOKEN64 grammar on every VOC value and on every supplied set member"),
 "D-S3A-21": ("REC", "reason-code enum table is a parameter; absent set refuses every ENUM branch, REF branch (REASON_REF) works"),
 "D-S3A-22": ("REC", "SELECT only (R-C1); CASE refused"),
 "D-S3A-23": ("REC", "candidate profile counts OPERATOR nodes only (default profile counts all nodes and is unchanged)"),
 "D-S3A-24": ("REC", "branch count = SELECT nodes"),
 "D-S3A-25": ("CAND", "R69-M2 correction: all seven ceilings must be BOUND (absent refuses); explicit zero is accepted as a bound (not an Annex fact that zero is forbidden); measured-zero constructs satisfy any bound; 'waive' not implementable"),
 "D-S3A-26": ("CAND", "class compatibility of a stateless scalar graph with SCALAR_CLOSED_FORM_RATIO is unsettled: certification refuses unless an explicit synthetic-fixture acceptance is supplied"),
 "D-S3A-27": ("REC", "opcode numbering N1: ADD1 SUBTRACT2 MULTIPLY3 DIVIDE_GUARDED4 NEGATE5 ABS6 SQRT_GUARDED7 MIN_TOTAL8 MAX_TOTAL9 LT10 LE11 GE12 GT13 EQ_CANONICAL14 SELECT15; 16-25 assigned and refused (S-3b)"),
 "R70-01": ("CAND", "record bytes carry no profile header; the profile id is inside every hash domain and inside the storage envelope"),
 "R70-02": ("CAND", "converse ML rule (ML classes only when ML) is NOT enforced: the source says 'when CONSUMER_ID = ML' only"),
 "R70-03": ("CAND", "PACKAGE_CLASS NEUTRAL_GOVERNED_PACKAGE is encodable but refused by the reused check_h1 (no governed enumeration)"),
 "R70-04": ("CAND", "list order rule: 'ascending' = ascending bytes of the WHOLE ELEMENT ENCODING (length prefix included, so for variable-length text a shorter string sorts before a longer one: this is NOT raw-key order), whole-element duplicates refused; encoder sorts, decoder refuses non-ascending. KEYED lists (V2) are ordered and unique by RAW KEY BYTES: snapshot timeframe_watermarks by timeframe, scalar nodes by node id, scalar fit_refs by generation"),
 "R70-05": ("CAND", "REF bounds: target_id 1..256 bytes, target_version 0..128 bytes; opaque 1..512 bytes"),
 "R70-06": ("CAND", "adapter convention: SUPERSEDES_REF and PRIOR_COVERAGE_OBJECT_REF carry the raw 32-byte record hash of the referenced Event/Daily record"),
 "R70-07": ("CAND", "adapter L2 candidate rules beyond the source: a prior coverage object must be COMPLETE, same scope and day, equal in every non-window COVERAGE_BASIS component; a first Event record must have no stored record with a lower REVISION_SEQ under its id"),
 "R71-01": ("CAND", "one frozen basis: every codec/persistence entry point freezes the caller's record ONCE into an exact plain snapshot (dict/list/tuple/str/int/None only), encodes once, hashes those bytes, validates, and decodes the same bytes; the caller's object is not read again"),
 "R71-02": ("CAND", "candidate persistence: envelope = BYTE_STRING(profile id) + u8 kind (1 event, 2 daily, 3 other object) + record bytes; the expected kind is enforced on every read; write = put_if_absent then readback of the exact bytes; same-key different bytes is an integrity failure; an uncertain commit propagates and the exact retry is idempotent"),
 "R71-03": ("CAND", "H2 EVENT_RECORD_REFS elements are the raw 32-byte EVENT_RECORD_HASH of the exact stored record selected at the cutoff; the logical EVENT_RECORD_ID is descriptive only (CandidateDelivery); each ref is verified to resolve to the selected stored record"),
 "R71-04": ("CAND", "profile version V2 (R71): V1 is separated from V2 ONLY by the profile-tagged storage envelope (a V1 envelope refuses: CAND_ENVELOPE_PROFILE_MISMATCH) and by the identity domains (V1 digests are a different identity). Raw record bytes carry no profile header: a record whose layout is unchanged (OBSERVATION, FINAL identity, SNAPSHOT) is byte-identical under V1 and V2 and a bare byte string does not identify its version; records whose layout changed (H1, H2, EVENT, DAILY) fail V2 decoding on their own bounds or round trip, not by version detection"),
 "R72-01": ("CAND", "producer-handoff ownership: bind_h2 captures the resolver-established H2 and the selected record identities as exact plain snapshots BEFORE the producer call, gives the producer its own detached view, binds the producer result once (exactly the three permitted fields), composes from the retained snapshot, and compares the resolver-owned fields and exact selected identities through the encoded/decoded H2 and against the stored records; no wire byte or domain changes"),
 "R70-08": ("CAND", "REVISION_CORRECTION_LINEAGE content is carried but not tied to SUPERSEDES_REF (no source rule read); candidate limitation"),
}
def manifest_bytes() -> bytes:
    return json.dumps({"profile": PROFILE_ID, "choices": CHOICES, "ref_map": FIELD_REF_MAP, "enums": _NEW_ENUMS}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
def profile_digest() -> str: return hashlib.sha256(manifest_bytes()).hexdigest()
