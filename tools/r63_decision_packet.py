"""R63: the consolidated decision packet for the 62-row closure map, grouped by ACTUAL decision (not by row), generated from the data below and cross-checked against the map CSV.
A projection and a Coder finding: it decides nothing, appoints nobody, adopts no policy and clears no gate (CODER FINDING != SALIX DECISION). Source text is cited by Drive ID and section name, never copied.
Usage: python tools/r63_decision_packet.py > docs/closeout/TRK-STAGE-A-R63-DECISION-PACKET.md

SOURCE READING (CODER_AUTHORED_EXECUTION, 14 Dec 2026, Drive read-only): the documents below were opened in full through the Drive connector and searched by term; counts are of the term in the document text. A zero count is NOT proof of absence (an alias or a differently worded clause would be invisible); it is recorded as NOT_FOUND_IN_SEARCHED_TERMS.
Among the files returned by the searches run for this pass, none was modified after 10 Dec 2026 and the newest governance records are the 9 Dec ones, which postdate the map's 8 Dec snapshot. This is not a whole-Drive currentness claim."""
import csv, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV = ROOT / "docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv"
SOURCES = (
    ("BP", "1CVUUPJ4GSOqQiDxZgsFjzu6_R0dKZU9Tn_nEnaBHyRo", "Stage A Current Build Plan (Matrix V5 / Connected Contract V0.38), modified 2026-11-11"),
    ("MX", "1RRZD4i_81Q4L6koxqyNs4INELOuI8aKVupznM-aBmTc", "Stage A Frozen Current Control 00 / Matrix V5 (R7 source-selection change set 01), modified 2026-11-11"),
    ("CR", "13hnExjvwUwQ8E_zCaotp0-dqyouwd7aiXrlim8vxF5A", "Tracker-FW-ML Current Change Register (head: 9 Dec current-status cross-reference; 8 Dec G1/G4; 7 Dec five Gateway decisions and resolver v1), modified 2026-12-08"),
    ("HO", "1g7r24VIvdwDLD-8CDTAhEfZcNI_Thv_Ap6G0Hb3RBbg", "SALIX Master Handoff - Current, modified 2026-12-09"),
    ("D22", "1J0fxMLscVFfmxvsA6E0HrQAz4tK6udUVm14R4l-wtEU", "D22 candidate - ML Core V1.16 with section 19.A - Effectiveness Pending, 2026-12-09 (CANDIDATE, not operative)"),
    ("QC", "1gzUPf4DEL48_UObXaFr9OfATyEskgosE", "Trading SALIX QC/Governance scoped successor (Route D / D19 incorporation readback), modified 2026-12-09"),
    ("RG", "1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo", "Tracker Integrated Architecture + Feature Registry / Version Relationship - FROZEN 2026-09-16"),
    ("TA", "13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA", "Typed Schema Annex V1.2 (Owner-frozen Matrix-V5 status overlay 2026-09-23: governed Matrix-pinned adjunct; IMPLEMENTATION AUTHORITY = NO) - read in full in R64"),
    ("HX", "1paXK6vPORaZ4QtQo3Vv3f49h7w2oHVt1-McSC2g6Bkk", "Master Health Extension V3 (Matrix V3 promoted 2026-09-22; currentness note 2026-09-25) - read in full in R64"),
    ("CC", "1neiQsQ9AG-QKdyMgOqJxXE026D0uY___yhfGaTlIJ8Y", "Connected Contract V0.38 (current Stage A connected-interface authority per the 2026-09-25 currentness note) - read in full in R64 (sections H1-H3, settlement delay, NON_DELIVERY_RESOLUTION)"),
    ("BP12", "1xf9Lv0qCoUkGaJ5k_MBDvOzm_W19SosiDZMey454wRA", "Integrated Blueprint V1.2 - read in full in R64 and searched by term (sections 13, 14, 29.8, request classification)"),
    ("CA", "1xBZdg-jI6ukTJapwHAHHpypEQlSEGPhV87rBmygFYXo", "Composer Binding Addendum V1 (R7 selected-design header 11 Nov), modified 2026-11-11"),
)
# status: SUPPLIED_PARTIAL = a governed source supplies part of what the row needs; NOT_FOUND_IN_SEARCHED_TERMS; EXTERNAL = needs a real provider/instance that no document can supply.
# kind: SPEC (a source/spec value or layout; Manager records it, the named spec owner supplies it), OWNER (an appointment or policy the Owner makes), EXTERNAL (qualification evidence from a real provider/clock/store), MANAGER (a Manager/Codex assurance or recording act).
GROUPS = (
    dict(id="DG-01", owner='Schema/Spec owner decides; Manager records', parts=('numeric ENUM codes', 'REF_TYPE table', 'opcode and capability-class codes', 'program byte grammar'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B06", "B07", "D3", "TR-01"),
         question="Which numeric ENUM / REF_TYPE / opcode / capability-class codes and which program byte grammar are normative for Annex-conformant objects?",
         source="BP section 5.2 ProgramArtifact names PROGRAM_CAPABILITY_CLASS and OPCODE_SET_USED and requires independent opcode extraction with exact equality; the Composer/Registry review text requires append-only enum codes. No numeric value, REF_TYPE table or byte grammar found (REF_TYPE 0, byte grammar 0, type tag 0, tag assignment 0, numeric assignment 0 across BP/MX/CR/HO/D22/QC/RG). R64 direct reading: TA section I defines ENUM and REF_TYPE only as a 'closed numeric code under schema version' (UINT16 big-endian) with no assignment; BP12 section 29.8 and TA V1.1 list the SQE_OPSET_V1_1 operators by NAME only (admitted scalar, comparison/control, elementwise, FIXED_SUM/FIXED_DOT; LOG/EXP/POW not admitted). The names are implemented as reference semantics (`composer/expression/sqe_opset.py`, `opcodes.py`); the numeric table is the missing input.",
         now="`stage_a/schema/candidate_code_tables.py` carries PROVISIONAL tables; production binding refuses (README non-conformant notice).",
         rec="Adopt the candidate tables as version 1, append-only, by one recorded Spec decision with its golden vectors; or supply the real tables. Either would supply the input for B06, B07, D3 and TR-01; each row still needs its own binding, caller, tests and regenerated map evidence before it can be closed.",
         unblocks="Binding candidate_code_tables to the typed-program path (B06/B07/D3/TR-01) without changing hashes later."),
    dict(id="DG-02", owner='Schema/Spec owner decides; Manager records', parts=('observation layout', 'FINAL_RESOLUTION layout', 'PACKAGE layout', 'Event/Context layout'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B01", "D13", "TR-03", "TR-12"),
         question="What are the byte layouts for the Gateway-side observation, FINAL_RESOLUTION, PACKAGE, Event and Context objects (the D13 layouts; the Annex primitives and quant-object hash orders are supplied)?",
         source="R64 correction of the R63 wording: TA sections I-II DO supply the primitive encodings (REF, VERSION_ID, ID128, INT64, BINARY64_BITS, LIST, optional-presence byte) and the exact hash-coverage field orders for ROW_CONTENT_HASH, TRANSITION_HASH, STATUS_EVENT_HASH, DELIVERED_FEATURE_HASH and MANIFEST_HASH; those are implemented in `stage_a/schema` (numeric enum/REF_TYPE codes excepted, DG-01). CC V0.38 sections H1-H3 and the NON_DELIVERY_RESOLUTION section supply FIELD LISTS for CONSUMER_BINDING, EVENT_CONTEXT_DELIVERY_BINDING, OUTCOME_SERIES delivery and non-delivery, with no byte layout. So the open question is only the byte layout of the Gateway-side objects (observation, FINAL_RESOLUTION, PACKAGE, Event/Context). BP R3 overlay E09-M1 fixes the binding KEY (stage-a/v1/bindings/{consumer_binding_id}.bin, write-if-absent, one final object per binding id) and CR 7 Dec resolver-v1 'Review boundary' states that D13 hash bytes and a binary reference type are NOT supplied. No byte layout found (FINAL_RESOLUTION 0, wire layout 0, normative bytes 0).",
         now="Envelope proposal R54_DECISION_PACK (Coder proposal, not adopted); `test_r35_durable_final_store` pins labelled candidate hashes only.",
         rec="Approve the Annex Section I primitive envelope as the v1 layout for all four objects in one decision; the keys are already built to E09-M1.",
         unblocks="`admit_observation` wiring (B01), durable final store and Event/Context stores (D13, TR-12), TR-03 caller binding."),
    dict(id="DG-03", owner='Registry function owner decides; Manager records', parts=('registry-entry bytes', 'canonical-survivor slot encoding'), kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("B10",),
         question="What are the registry-entry bytes and the canonical-survivor slot encoding?",
         source="RG supplies the SEMANTICS (CANONICAL_SURVIVOR_ID transitive, acyclic and terminating; NATIVE vs BUILDER merge direction recorded; a discarded lineage not resurrected) but no byte layout.",
         now="Candidate entry codec in the isolated Registry Batch 1 substrate; official interfaces refuse.",
         rec="Decide together with DG-01/DG-02 (same primitive set); keep Batch 1 isolation until then.",
         unblocks="B10 production entry codec."),
    dict(id="DG-04", owner='Manager (records the governing byte source)', parts=('QuantManifest governing byte source',), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("TR-04",),
         question="What are the frozen QuantManifest normative bytes?",
         source="R64 direct reading of TA (Typed Schema Annex V1.2): the QUANTITATIVE_FEATURE_MANIFEST typed schema and the exact MANIFEST_HASH field order and keyed-list canonical ordering rule ARE supplied (section 'QUANTITATIVE FEATURE MANIFEST TYPED SCHEMA' and 'CANONICAL KEYED-LIST ORDERING RULE'); the remaining dependency is the numeric ENUM/REF_TYPE codes (DG-01). TA's own status overlay: Matrix-pinned governed adjunct, IMPLEMENTATION AUTHORITY = NO.",
         now="Composer-expression prototype is marked NON-CONFORMANT in the README; Annex-conformant objects live in stage_a/schema.",
         rec="Manager records that Annex V1.2 is the governing source for the manifest bytes (its overlay says implementation authority = NO, so the recording is what lets the binding be called conformant); the codes follow DG-01.",
         unblocks="TR-04 conformance claim."),
    dict(id="DG-05", owner='Spec owner (wire form) and Platform owner (issuing provider)', parts=('response-package reference wire form', 'Health sub-surface', 'issuing provider'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B09", "B21"),
         question="What is the Gateway response-package reference (Registry p322) and the Health sub-surface, and which real provider issues it?",
         source="RG (FW_INPUT_BINDING_RECORD paragraph) names RESPONSE_PACKAGE_ID/HASH, FW_FEATURE_VIEW_MANIFEST_ID/HASH and FEATURE_VERSION_RELATIONSHIP_ID/HASH; a response containing a successor version MUST reference the relationship. The wire form and the provider are not supplied.",
         now="Names carried structurally (`ResponsePackage`, `package_hash`); the successor-reference rule is ENFORCED (CONSUMER_RESPONSE_SUCCESSOR_RELATIONSHIP_REFERENCE_MISSING); issuer/hasher/content_of are injected and unbound.",
         rec="Supply the reference wire form with DG-02; appoint the issuing provider under DG-16/DG-17.",
         unblocks="Binding ResponseIssuer/SimulatedGateway in a composition root."),
    dict(id="DG-06", owner='Registry function owner decides; Manager records', parts=('allowed lifecycle edges', 'DISCARDED terminality', 'subject-to-materialization-version mapping'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B11", "B13"),
         question="Which edges are allowed between the twelve lifecycle states, is DISCARDED terminal, and how does a subject map to a materialization version?",
         source="RG: the registry entry is the sole authority for candidate lifecycle state; DISPOSITION_HISTORY is append-only and references the reason ledger; terminal REJECTED_INVALID, RETIRED and DISCARDED identities are returned (never 'not found'); no resurrection without new evidence. No edge list found (allowed-edge 0, twelve lifecycle 0).",
         now="DISCARDED stays an exact string of class UNLISTED; lifecycle framework and status emitter are unreached.",
         rec="The Registry function supplies the edge list once; until then keep refusing.",
         unblocks="B11/B13 wiring and the status emitter."),
    dict(id="DG-07", owner='Registry function owner decides; Manager records', parts=('ADD-4 ledger schema',), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B12",),
         question="What is the ADD-4 eligibility-as-of-T ledger schema?",
         source="RG ADD-4 'Eligibility-As-Of-T Ledger' states the semantics (time-scoped eligibility; replay uses the as-of-T state; current use resolves current authority). No schema found (ADD-4 appears only in RG).",
         now="Append-only transition-log candidate; as-of-T by fold.", rec="Supply the field list; the fold needs no new semantics.", unblocks="B12 production ledger."),
    dict(id="DG-08", owner='Health function owner decides; Manager records', parts=('Health thresholds', 'per-subject/profile assertions', 'Health registry', 'UNDETERMINED non-required rule'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B15", "B16", "D18", "TR-08"),
         question="What are the Health thresholds, the per-subject/profile assertions, the registry, and the rule for an UNDETERMINED non-required consumer?",
         source="R64 direct reading of HX (Master Health Extension V3): the B0 common envelope field list is supplied and implemented (`health/envelope.py`); the same document states that threshold values, flap thresholds and critical-set membership lists are DEFERRED to separately governed policy (V1 body section 14 'DEFERRED'; V2 section D), and recovery classes come from a versioned governed reason-code registry that is not supplied. No UNDETERMINED non-required consumer rule found.",
         now="`health/*` modules return NO_SOURCE_RULE_UNDETERMINED_NON_REQUIRED_USE; B0 envelope follows V3.",
         rec="Health owner supplies thresholds; Manager records the non-required rule.", unblocks="B15/B16/TR-08 binding."),
    dict(id="DG-09", owner='Manager (records the profile home)', parts=('News/Context profile home and id',), kind="MANAGER", status="SUPPLIED_PARTIAL", rows=("D17",),
         question="Where does the News/Context Health profile live, and under what profile id?",
         source="HX section G states it directly: NEWS_CONTEXT_HEALTH_PROFILE_HOME is REQUIRED BEFORE FIRST FW/ML EXECUTION, no separate profile is promoted, and News/Context Health runtime authority is NOT READY (fail-closed). The home and id are not supplied.",
         now="Held; no profile promoted.", rec="Manager records the home (this is a recording act the plan assigns to the Manager).", unblocks="D17, then DG-08."),
    dict(id="DG-10", owner='Spec/Composer owner decides; Manager records', parts=('request-class selecting attribute and mapping',), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("D8", "TR-06"),
         question="Which attribute of a governed request selects DIRECT_TRACKER_FEATURE, COMPOSER_BUILT_QUANT_FEATURE or NO_QUANT_FEATURE?",
         source="BP (section 3, 'Request classification home') and BP12 (request classification item 4, with the routing semantics of each class) supply the home and the three routing names, 'routing only', no second request/identity authority; the selecting attribute is not supplied.",
         now="Names and a fail-closed mapping port are IMPLEMENTED (`composer/request_classification.py`, `tracker/request_classification_source.py`); the unsupplied port refuses.",
         rec="Supply the source-owned mapping (Spec/Composer); closed three-value field, absent or unknown refuses.", unblocks="D8, TR-06 production routing."),
    dict(id="DG-11", owner='ML function owner and Manager (D22 effectiveness)', parts=('PREDICTION_EVENT_ID derivation encoding', 'schedule', 'fence source', 'reverse-H1 / J2 mapping', 'D22 effectiveness'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("D10", "B23", "TR-14"),
         question="Which shadow/ML instances, event-key encodings, schedule, fence source and reverse-H1 / J2 mapping apply?",
         source="D22 candidate (effectiveness pending, NOT operative) section 28.D: PREDICTION_EVENT_ID derived from governed identity including at least INSTRUMENT_ID, GENERATION_ID, TARGET_ID, HORIZON_ID, FORECAST_TS, identical retry idempotent, same key with a different payload an integrity failure; section 18: each logical event ends in exactly one of PUBLISHED, MODEL_ABSTAINED, LIFECYCLE_FENCED; stale-reconstruction => MISSED / QUARANTINED. Encodings, schedule and fence source not supplied.",
         now="`shadow_ledger.OUTCOMES` equals the D22 terminal set; id/idempotency conflict refusals exist; id derivation, schedule and fence source are injected.",
         rec="Make D22 effective or supply the derivation encoding separately; then supply instances.", unblocks="ML shadow path, consumer path, augmented desk."),
    dict(id="DG-12", owner='Platform owner (measures and certifies S); Manager records', parts=('SETTLEMENT_DELAY value', 'certified maximum visibility lag (unit, clock domain, certifier)', 'watermark/calendar instance'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B02",),
         question="What are the measured SETTLEMENT_DELAY and certified maximum visibility lag (value, unit, clock domain, certifier) and the watermark source/calendar instance?",
         source="CR 7 Dec decision 3: T = F + S, S a versioned settlement delay certified to cover the applicable maximum visibility lag; admission strictly before F; REQUEST_AFTER_CUTOFF at or after T; decision 5: outage deadline T with zero grace. The rule is supplied, no value.",
         now="Both policy forms implemented; no production caller wires either.", rec="Record S as the versioned policy input once measured and certified (the measurement is DG-17, external); supply the calendar/watermark instance.", unblocks="B02 resolve_and_bind caller, D16 wiring."),
    dict(id="DG-13", owner='Manager (records whether any such event exists)', parts=('new-request event after refusal or lateness',), kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("D12'",),
         question="Which governed event opens a NEW request after a refused or late one?",
         source="No clause found (re-request: 1 hit each in CR and QC, not a rule).",
         now="Accepted Step 1 reason-to-status rule is not reopened; late/refused requests stay final.", rec="Manager records whether any such event is wanted; absent, nothing is built.", unblocks="Only a retry route."),
    dict(id="DG-14", owner='Each named source owner; Manager records', parts=('seven snapshot field instances', 'admitted scope instances', 'lane names / neutral-package classes', 'D6 applicability predicate and fitting-contract reference', 'H1/H3 instances and the CONSUMER_BINDING_ID derivation'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B03", "B14", "D11", "D6", "TR-13"),
         question="Which governed reference INSTANCES exist (the field lists are supplied): the seven snapshot field instances, admitted scope instances, authorized neutral-package classes, the D6 applicability map and fitting-contract reference, and the H1/H3 instances with the CONSUMER_BINDING_ID derivation?",
         source="R64 correction of the R63 wording: the FIELD LISTS are supplied (CC V0.38 H1-H3, implemented structurally in `gateway/v038.py`, `gateway/outcome_series.py`; ISSUER = TRACKER_CONSUMER_GATEWAY is stated). What is not supplied are INSTANCES: CC says lane names (baseline/GARCH/confluence) are descriptions, not PACKAGE_CLASS values, and NEUTRAL_GOVERNED_PACKAGE applies only 'where explicitly authorized' (no authorization instance found); BP12 section 13 requires a separate versioned APPLICABILITY_MAP and BP12 makes OUTCOME_INFORMATION_ACCESS = FORBIDDEN | PERMITTED_UNDER_DECLARED_FITTING_CONTRACT load-bearing, with no map or contract instance found. CR 7 Dec 'Review boundary': runtime reference instances are not supplied.",
         now="Held as explicit inputs (authoritative=False); AUTHORIZED_NEUTRAL_PACKAGE_CLASSES is empty and refuses.", rec="Supply instance values by source owner; none can be defaulted.", unblocks="B03, B14, D11, D6, TR-13."),
    dict(id="DG-15", owner='Registry validation owner decides; Manager records', parts=('battery content as a governed versioned object', 'detector policy home'), kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B04", "B08"),
         question="Is the Coder battery content normative, and where does the duplicate/similarity detector policy live?",
         source="RG 'VALIDATION-BATTERY AUTHORITY': challenge batteries, expected labels and ground-truth references are themselves versioned authoritative governed objects. A battery therefore needs a governed definition, not a Coder file. No detector home found (detector policy 0, semantic similarity 0).",
         now="R54_DECISION_PACK is a Coder proposal; semantic similarity stays NOT_IMPLEMENTED_ADVISORY_ONLY.", rec="Approve or replace the battery as a governed versioned object; name the detector home.", unblocks="B04 admission battery, B08 advisory."),
    dict(id="DG-16", owner='Owner (Sallah)', parts=('construction/status/Gateway principals', 'certifier roles', 'shadow principals', 'grants'), kind="OWNER", status="EXTERNAL_INPUT_NOT_IN_ANY_DOCUMENT", rows=("B22", "B23", "D1", "D2", "D16", "TR-02", "TR-07", "TR-14"),
         question="Who are the admitted principals, grants and appointed roles (construction/status/Gateway principals, certifier roles, shadow principals)?",
         source="CA/R7 header (11 Nov) and CR resolver-v1 boundary state that actual principal appointments, grants, operation instances and clock/config/namespace/provider evidence are NOT supplied; MX header: no runtime actor appointment.",
         now="Production defaults refuse; the install point is recorded.", rec="Owner appoints; the Coder cannot, and the code must keep refusing until then.", unblocks="Every principal-bound seam (about eight rows)."),
    dict(id="DG-17", owner='Platform owner with Owner qualification sign-off', parts=('atomic provider', 'trusted clock', 'restore/split-brain qualification', 'evidence store', 'Drive Activity coverage'), kind="EXTERNAL", status="EXTERNAL_INPUT_NOT_IN_ANY_DOCUMENT", rows=("B14", "B18", "B19", "B20", "B21", "B23", "D5", "D10", "D12'", "D16", "TR-11", "A07-3"),
         question="Which real atomic provider, trusted clock, restore/split-brain qualification, evidence store and Drive Activity coverage exist?",
         source="CR resolver-v1 boundary: an atomic primitive and a clock provider are not supplied; MX header: strict Branch A is conditional direction, proof unqualified.",
         now="SQLite, in-memory and flock stand-ins are not provider proof; interfaces refuse operationally.", rec="Platform/Owner qualify providers; none is a code task.", unblocks="Operational claims only; not the code."),
    dict(id="DG-18", owner='Manager/Codex', parts=('release-identity coupling object', 'Blueprint section 22 schema', 'install-point admission', 'oracle re-derivation', 'certified-ABSENT role', 'reason-to-status extension', 'A07-1/2/4', 'QC34 (Owner holds)', 'Composer upstream', 'Parent s3 independence'), kind="MANAGER", status="MANAGER_ACT", rows=("B17", "B24", "D1", "D4", "D7", "D15", "D16", "A07-1", "A07-2", "A07-4", "TR-02", "TR-05", "TR-09"),
         question="Manager/Codex assurance and recording acts (release-identity coupling object, Blueprint section 22 schema, install-point admission, oracle re-derivation, certified-ABSENT role, reason-to-status extension, A07-1/2/4, QC34, Composer upstream, Parent s3 independence).",
         source="MX/CA/HO headers (dated): A07/COVERAGE OPEN, P12 UNSATISFIED, A02 HOLD, QC34 ALERT(HOLD), zero operational bindings. 'release identity' 0 hits, 'certified ABSENT' 0 hits.",
         now="Same-author verification code exists; no acceptance claimed.", rec="Manager performs the recordings; none requires new Owner authority except QC34, which the Owner holds.", unblocks="Acceptance claims, not code."),
)
NO_INPUT = ("B05", "D9", "D12", "D14", "TR-10", "TR-15")
KIND_LANE = {"SPEC": "SOURCE_OR_SPEC_DECISION", "OWNER": "OWNER_POLICY_OR_APPOINTMENT", "EXTERNAL": "OPERATIONAL_QUALIFICATION", "MANAGER": "MANAGER_ASSURANCE_OR_RECORDING"}
def load(): return list(csv.DictReader(open(CSV, newline="")))
LANE_SET = frozenset(KIND_LANE.values()) | {"NO_HOLD_RECORDED"}
def queue_ids():
    """The ACTUAL queue population: the first 62 data rows of the component-queue CSV. The file's trailing 'Link' header and four crosslink lines are NOT queue rows and are excluded."""
    raw = list(csv.DictReader(open(ROOT / "docs/closeout/TRK-STAGE-A-R57-COMPONENT-QUEUE-62.csv", newline="")))[:62]
    return [r["row"] for r in raw]
def check(rows=None, groups=GROUPS, no_input=NO_INPUT, queue=None):
    """Returns a list of problems; empty means the packet is consistent with the map AND the actual queue: the map rows are an exact typed UNIQUE population equal to the queue's 62 ids; group ids unique; per group: exact-typed unique rows, a concrete owner, at least one part, a known kind; every membership justified by a lane of that row of the matching kind; every lane of every row covered; the no-input set is EXACTLY the rows whose only lane is NO_HOLD_RECORDED."""
    rows = rows if rows is not None else load(); bad = []; queue = queue if queue is not None else queue_ids()
    if type(rows) is not list or not all(type(r) is dict and type(r.get("row")) is str and type(r.get("lanes_13dec")) is str for r in rows): return ["MAP_ROWS_MALFORMED"]
    mids = [r["row"] for r in rows]
    if len(set(mids)) != len(mids): bad.append("MAP_DUPLICATE_ROWS %s" % sorted({x for x in mids if mids.count(x) > 1}))
    if len(set(queue)) != len(queue): bad.append("QUEUE_DUPLICATE_ROWS")
    if set(mids) != set(queue): bad.append("MAP_NOT_THE_QUEUE missing=%s extra=%s" % (sorted(set(queue) - set(mids)), sorted(set(mids) - set(queue))))
    ids = {r["row"]: r for r in rows}
    toks = {}          # R66: lane TOKENS are validated BEFORE any set conversion (a doubled or contradictory label must not collapse into a valid-looking set)
    for x, r in ids.items():
        t = r["lanes_13dec"].split("+")
        if not all(l in LANE_SET for l in t): bad.append("LANE_UNKNOWN %s %s" % (x, sorted({l for l in t if l not in LANE_SET}))); continue
        if len(set(t)) != len(t): bad.append("LANE_TOKEN_REPEATED %s %s" % (x, r["lanes_13dec"])); continue
        if "NO_HOLD_RECORDED" in t and len(t) != 1: bad.append("LANE_CONTRADICTORY %s %s" % (x, r["lanes_13dec"])); continue
        toks[x] = t
    gids = [g.get("id") for g in groups]
    if len(set(gids)) != len(gids) or not all(type(x) is str and x for x in gids): bad.append("GROUP_IDS_NOT_UNIQUE_STRINGS")
    if type(no_input) is not tuple or len(set(no_input)) != len(no_input) or not all(type(x) is str for x in no_input): bad.append("NO_INPUT_MALFORMED")
    seen = collections.defaultdict(list)
    for g in groups:
        gid = g.get("id"); rr = g.get("rows")
        if type(rr) is not tuple or not rr or not all(type(x) is str for x in rr): bad.append("GROUP_ROWS_MALFORMED %s" % gid); continue
        if len(set(rr)) != len(rr): bad.append("GROUP_DUPLICATE_ROWS %s" % gid)
        if g.get("kind") not in KIND_LANE: bad.append("GROUP_KIND_UNKNOWN %s" % gid)
        if not (type(g.get("owner")) is str and len(g["owner"].strip()) >= 8): bad.append("GROUP_OWNER_MISSING %s" % gid)
        pt = g.get("parts")
        if not (type(pt) is tuple and pt and all(type(x) is str and x for x in pt) and len(set(pt)) == len(pt)): bad.append("GROUP_PARTS_MALFORMED %s" % gid)
        for k in ("question", "source", "now", "rec", "unblocks", "status"):
            if not (type(g.get(k)) is str and g[k].strip()): bad.append("GROUP_FIELD_MISSING %s.%s" % (gid, k))
        for x in dict.fromkeys(rr):
            if x not in ids: bad.append("UNKNOWN_ROW %s in %s" % (x, gid)); continue
            seen[x].append(g)
            if g.get("kind") in KIND_LANE and KIND_LANE[g["kind"]] not in toks.get(x, ids[x]["lanes_13dec"].split("+")): bad.append("UNJUSTIFIED_MEMBERSHIP %s in %s (%s)" % (x, gid, g["kind"]))
    for x in no_input:
        if x not in ids: bad.append("UNKNOWN_ROW %s in NO_INPUT" % x)
        if x in seen: bad.append("NO_INPUT_ROW_ALSO_GROUPED %s" % x)
    exact_no_input = {x for x, t in toks.items() if t == ["NO_HOLD_RECORDED"]}
    if set(no_input) != exact_no_input: bad.append("NO_INPUT_SET_DIFFERS_FROM_MAP expected=%s got=%s" % (sorted(exact_no_input), sorted(no_input)))
    for x, r in ids.items():
        if x not in toks: continue          # already reported above
        lanes = set(toks[x])
        if x in no_input: continue
        if x not in seen: bad.append("ROW_NOT_ACCOUNTED %s" % x); continue
        kinds = {KIND_LANE[g["kind"]] for g in seen[x] if g.get("kind") in KIND_LANE}
        for l in lanes - {"NO_HOLD_RECORDED"}:
            if l not in kinds: bad.append("LANE_NOT_COVERED %s %s" % (x, l))
    return bad
# R64: the six rows the map records with NO outstanding lane, examined individually. A map label is not proof of readiness or of a gap; each entry names concrete code and tests (existence is drift-tested) and states the residual honestly.
NO_HOLD_EVIDENCE = {
    "B05": dict(code=("stage_a/core/tracker_core.py", "stage_a/tracker/epoch_reresolution.py"), tests=("tests/trk_stage_a/test_r24_core.py",),
        finding="The Owner reservation (planned irreversible loss of reconstructability needs Sallah's prior approval) is a recording, and the code has no downgrade path: `grep -i downgrade` over both modules finds nothing, and `_reconstructable` / NOT_RECONSTRUCTABLE enforces genuine reconstruction. `advance_epoch`, `reresolve` and `epoch_reresolution` have no non-test caller (static screen), so they are not production-bound; that is the same unbound-entry condition as every other path, not a B05-specific gap.",
        residual="No code gap. Production binding stays with the Manager/Owner entry decisions; any future downgrade needs the Owner's prior approval and is not built."),
    "D9": dict(code=(), tests=("tests/trk_stage_a/test_dependency_direction.py",),
        finding="No code pointer exists by design: the row is a Manager recording of the stage_a -> tracker_component mapping, enforced by the four dependency-direction tests (they pass on this head).",
        residual="No code gap; the recording is MANAGER_CLAIM and grants no authority."),
    "D12": dict(code=("stage_a/gateway/v038.py",), tests=("tests/trk_stage_a/test_r56_step1_rev1_five_decisions.py", "tests/trk_stage_a/test_r56_step1_batch103_outage_observation_and_proof.py", "tests/trk_stage_a/test_r56_step1_batch104b_whole_step1_walk.py"),
        finding="The map has no pointer, but the change record names D12 as part of the accepted Step 1 five Gateway decisions (7 Dec), implemented in `gateway/v038` (`status_for_reason` at RULESET_REVISION: unknown reasons REJECTED_FAIL_CLOSED, late admission REQUEST_AFTER_CUTOFF) and covered by the Step 1 suites named here.",
        residual="No gap in the bounded Step 1 scope. The settlement-delay VALUE and the clock are outside that scope (DG-12, DG-17)."),
    "D14": dict(code=("stage_a/tracker/registry_semantics.py", "stage_a/context/news_hub_v2.py", "stage_a/ops/context_delivery_wiring.py"), tests=("tests/trk_stage_a/test_r44_d14_boundary.py", "tests/trk_stage_a/test_r14_event_causality.py"),
        finding="The half-open fence (available_asof strictly before the fence; equality excluded; no epsilon) is implemented. The partial static caller coverage is real: `registry_semantics` is imported by the snapshot modules; `news_hub_v2` is imported only by `ops/context_delivery_wiring`, which has no production entry.",
        residual="No semantic gap; the News comparator is inclusive by source and import-guarded. `news_hub_v2` remains unbound until the News/Context Health home exists (DG-09)."),
    "TR-10": dict(code=("stage_a/core/time_family.py", "stage_a/tracker/lifecycle_eligibility.py"), tests=("tests/trk_stage_a/test_r42_lifecycle_eligibility.py",),
        finding="`core/time_family` is imported by `tracker/snapshot_binding` and `core/tracker_core`; `lifecycle_eligibility` is imported by `ml/historical_reconstruction` only (a module with no production entry). The queue's absent `gateway/dependency_resolution.py` is already mapped, not missing authority.",
        residual="No gap in the supplied rule; reach is partial and unbound."),
    "TR-15": dict(code=("stage_a/storage/keys.py",), tests=("tests/test_registration_atomicity.py",),
        finding="`storage/keys` is imported by the separated caller and handlers, the reverification path and the stateful materializer. The queue's input is a confirmation that no cross-instrument consumer exists; none was found in this tree, which is a static observation, not the Spec owner's confirmation.",
        residual="Static only; the Spec owner's LATER confirmation is not given."),
}
def check_no_hold_evidence(root=ROOT, evidence=NO_HOLD_EVIDENCE, no_input=NO_INPUT):
    bad = []
    if set(evidence) != set(no_input): bad.append("NO_HOLD_EVIDENCE_ROWS_DIFFER %s" % sorted(set(evidence) ^ set(no_input)))
    for r, e in evidence.items():
        for f in tuple(e.get("code", ())) + tuple(e.get("tests", ())):
            if not (pathlib.Path(root) / f).is_file(): bad.append("MISSING_FILE %s %s" % (r, f))
        if not (e.get("finding") and e.get("residual")): bad.append("EVIDENCE_TEXT_MISSING %s" % r)
        if not (e.get("tests") or r == "TR-15"): bad.append("NO_TEST_NAMED %s" % r)
    return bad

def render(rows=None):
    rows = rows if rows is not None else load(); problems = check(rows)
    if problems: raise ValueError("packet inconsistent with the map: %s" % problems[:5])
    out = ["# R63 consolidated decision packet (generated)", "",
           "GENERATED by `tools/r63_decision_packet.py`; cross-checked against `docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv` by `test_r63_decision_packet`. CODER FINDING != SALIX DECISION: nothing here decides, appoints, adopts policy or clears a gate. Source text is cited by Drive ID and section, never copied.", "",
           "## Sources reopened this pass (Drive, read-only)", "", "| Key | Drive ID | Document |", "| --- | --- | --- |"] + ["| %s | `%s` | %s |" % s for s in SOURCES] + ["",
           "Method and limit: each document was opened in full through the Drive connector and searched by term; counts are per document text. A zero count is `NOT_FOUND_IN_SEARCHED_TERMS`, not proof of absence. The Typed Schema Annex V1.2, Master Health Extension V3, Connected Contract V0.38 and Integrated Blueprint V1.2 were NOT read in the R63 pass; R64 read them in full (entries marked R64). The Parent Stateful Quant Contract V1.2 (1i5P8zxQmvBDKz397BxIUKM8AnBY00-ItzLMOjNGOkRM) and the Registry Batch documents stand as read in earlier passes and are not re-read here. Among the files the searches returned, none was modified after 10 Dec 2026; whole-Drive currentness is not claimed.", ""]
    kinds = collections.Counter(g["kind"] for g in groups_of(GROUPS)); accounted = {x for g in GROUPS for x in g["rows"]}
    out += ["## Deduplicated blockers", "", "%d rows carry at least one outstanding lane; %d rows record none. The lanes reduce to %d GROUPED decisions containing %d independently answerable parts (a group is one subject, not one answer; several parts of one group can be answered separately, and one row can sit in several groups):" % (len(accounted), len(NO_INPUT), len(GROUPS), sum(len(g["parts"]) for g in GROUPS)), "", "| Kind | Decisions | Meaning |", "| --- | --- | --- |",
            "| SPEC | %d | a source/spec value or layout; the Manager records it, the named spec owner supplies it |" % kinds["SPEC"], "| OWNER | %d | an appointment or policy only the Owner can make |" % kinds["OWNER"], "| EXTERNAL | %d | qualification evidence from a real provider, clock or store; not engineering |" % kinds["EXTERNAL"], "| MANAGER | %d | a Manager/Codex assurance or recording act |" % kinds["MANAGER"], "",
            "Rows with no lane recorded in the map: %s. That is a map label, not a proof of readiness or of a gap (R64 examined them separately in the R64 section of the register)." % ", ".join(NO_INPUT), "",
            "Approving a decision does NOT close a row: each affected row still needs its own binding, caller, tests and regenerated map evidence, and stays open until then.", ""]
    out += ["## The six rows with no lane in the map (R64 examination)", "", "A map label proves neither a gap nor readiness. Each row below names its code and tests (file existence is drift-tested); the findings are static readings plus the named tests, not production binding.", ""]
    for r in NO_INPUT:
        e = NO_HOLD_EVIDENCE[r]
        out += ["### " + r, "", "- **Code:** " + (", ".join("`%s`" % c for c in e["code"]) or "none by design"), "- **Tests:** " + ", ".join("`%s`" % t for t in e["tests"]), "- **Finding:** " + e["finding"], "- **Residual:** " + e["residual"], ""]
    out += ["## Decisions", ""]
    for g in GROUPS:
        out += ["### %s (%s; %s)" % (g["id"], g["kind"], g["status"]), "", "- **Question:** " + g["question"], "- **Current source:** " + g["source"], "- **Responsible owner:** " + g["owner"], "- **Independently answerable parts (%d):** " % len(g["parts"]) + "; ".join(g["parts"]), "- **Affected rows:** " + ", ".join(g["rows"]), "- **What the code does meanwhile:** " + g["now"], "- **Recommendation (Coder finding):** " + g["rec"], "- **Would unblock:** " + g["unblocks"], ""]
    return "\n".join(out) + "\n"
def groups_of(g): return g
if __name__ == "__main__": print(render(), end="")
