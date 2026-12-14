"""R63: the consolidated decision packet for the 62-row closure map, grouped by ACTUAL decision (not by row), generated from the data below and cross-checked against the map CSV.
A projection and a Coder finding: it decides nothing, appoints nobody, adopts no policy and clears no gate (CODER FINDING != SALIX DECISION). Source text is cited by Drive ID and section name, never copied.
Usage: python tools/r63_decision_packet.py > docs/closeout/TRK-STAGE-A-R63-DECISION-PACKET.md

SOURCE READING (CODER_AUTHORED_EXECUTION, 14 Dec 2026, Drive read-only): the documents below were opened in full through the Drive connector and searched by term; counts are of the term in the document text. A zero count is NOT proof of absence (an alias or a differently worded clause would be invisible); it is recorded as NOT_FOUND_IN_SEARCHED_TERMS.
Nothing in Drive was modified after 10 Dec 2026 (Drive search, modifiedTime > 8 Dec 22:00 UTC); the newest governance records are the 9 Dec ones, which postdate the map's 8 Dec snapshot."""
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
    ("CA", "1xBZdg-jI6ukTJapwHAHHpypEQlSEGPhV87rBmygFYXo", "Composer Binding Addendum V1 (R7 selected-design header 11 Nov), modified 2026-11-11"),
)
# status: SUPPLIED_PARTIAL = a governed source supplies part of what the row needs; NOT_FOUND_IN_SEARCHED_TERMS; EXTERNAL = needs a real provider/instance that no document can supply.
# kind: SPEC (a source/spec value or layout; Manager records it, the named spec owner supplies it), OWNER (an appointment or policy the Owner makes), EXTERNAL (qualification evidence from a real provider/clock/store), MANAGER (a Manager/Codex assurance or recording act).
GROUPS = (
    dict(id="DG-01", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B06", "B07", "D3", "TR-01"),
         question="Which numeric ENUM / REF_TYPE / opcode / capability-class codes and which program byte grammar are normative for Annex-conformant objects?",
         source="BP section 5.2 ProgramArtifact names PROGRAM_CAPABILITY_CLASS and OPCODE_SET_USED and requires independent opcode extraction with exact equality; the Composer/Registry review text requires append-only enum codes. No numeric value, REF_TYPE table or byte grammar found (REF_TYPE 0, byte grammar 0, type tag 0, tag assignment 0, numeric assignment 0 across BP/MX/CR/HO/D22/QC/RG).",
         now="`stage_a/schema/candidate_code_tables.py` carries PROVISIONAL tables; production binding refuses (README non-conformant notice).",
         rec="Adopt the candidate tables as version 1, append-only, by one recorded Spec decision with its golden vectors; or supply the real tables. Either closes four rows.",
         unblocks="Binding candidate_code_tables to the typed-program path (B06/B07/D3/TR-01) without changing hashes later."),
    dict(id="DG-02", kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("B01", "D13", "TR-03", "TR-12"),
         question="What are the per-object wire layouts for the observation, FINAL_RESOLUTION, PACKAGE, Event and Context objects (the D13 layouts)?",
         source="BP R3 overlay E09-M1 fixes the binding KEY (stage-a/v1/bindings/{consumer_binding_id}.bin, write-if-absent, one final object per binding id) and CR 7 Dec resolver-v1 'Review boundary' states that D13 hash bytes and a binary reference type are NOT supplied. No byte layout found (FINAL_RESOLUTION 0, wire layout 0, normative bytes 0).",
         now="Envelope proposal R54_DECISION_PACK (Coder proposal, not adopted); `test_r35_durable_final_store` pins labelled candidate hashes only.",
         rec="Approve the Annex Section I primitive envelope as the v1 layout for all four objects in one decision; the keys are already built to E09-M1.",
         unblocks="`admit_observation` wiring (B01), durable final store and Event/Context stores (D13, TR-12), TR-03 caller binding."),
    dict(id="DG-03", kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("B10",),
         question="What are the registry-entry bytes and the canonical-survivor slot encoding?",
         source="RG supplies the SEMANTICS (CANONICAL_SURVIVOR_ID transitive, acyclic and terminating; NATIVE vs BUILDER merge direction recorded; a discarded lineage not resurrected) but no byte layout.",
         now="Candidate entry codec in the isolated Registry Batch 1 substrate; official interfaces refuse.",
         rec="Decide together with DG-01/DG-02 (same primitive set); keep Batch 1 isolation until then.",
         unblocks="B10 production entry codec."),
    dict(id="DG-04", kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("TR-04",),
         question="What are the frozen QuantManifest normative bytes?",
         source="BP section 5.1 lists QuantitativeFeatureManifest fields; 'QuantManifest' appears once in BP and nowhere else searched; the Typed Schema Annex (not among the eight sources searched in this pass) covers quant objects.",
         now="Composer-expression prototype is marked NON-CONFORMANT in the README; Annex-conformant objects live in stage_a/schema.",
         rec="Confirm that Annex V1.2 is the governing byte source for TR-04 (a Manager recording), then bind.",
         unblocks="TR-04 conformance claim."),
    dict(id="DG-05", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B09", "B21"),
         question="What is the Gateway response-package reference (Registry p322) and the Health sub-surface, and which real provider issues it?",
         source="RG (FW_INPUT_BINDING_RECORD paragraph) names RESPONSE_PACKAGE_ID/HASH, FW_FEATURE_VIEW_MANIFEST_ID/HASH and FEATURE_VERSION_RELATIONSHIP_ID/HASH; a response containing a successor version MUST reference the relationship. The wire form and the provider are not supplied.",
         now="Names carried structurally (`ResponsePackage`, `package_hash`); the successor-reference rule is ENFORCED (CONSUMER_RESPONSE_SUCCESSOR_RELATIONSHIP_REFERENCE_MISSING); issuer/hasher/content_of are injected and unbound.",
         rec="Supply the reference wire form with DG-02; appoint the issuing provider under DG-16/DG-17.",
         unblocks="Binding ResponseIssuer/SimulatedGateway in a composition root."),
    dict(id="DG-06", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B11", "B13"),
         question="Which edges are allowed between the twelve lifecycle states, is DISCARDED terminal, and how does a subject map to a materialization version?",
         source="RG: the registry entry is the sole authority for candidate lifecycle state; DISPOSITION_HISTORY is append-only and references the reason ledger; terminal REJECTED_INVALID, RETIRED and DISCARDED identities are returned (never 'not found'); no resurrection without new evidence. No edge list found (allowed-edge 0, twelve lifecycle 0).",
         now="DISCARDED stays an exact string of class UNLISTED; lifecycle framework and status emitter are unreached.",
         rec="The Registry function supplies the edge list once; until then keep refusing.",
         unblocks="B11/B13 wiring and the status emitter."),
    dict(id="DG-07", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B12",),
         question="What is the ADD-4 eligibility-as-of-T ledger schema?",
         source="RG ADD-4 'Eligibility-As-Of-T Ledger' states the semantics (time-scoped eligibility; replay uses the as-of-T state; current use resolves current authority). No schema found (ADD-4 appears only in RG).",
         now="Append-only transition-log candidate; as-of-T by fold.", rec="Supply the field list; the fold needs no new semantics.", unblocks="B12 production ledger."),
    dict(id="DG-08", kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("B15", "B16", "D18", "TR-08"),
         question="What are the Health thresholds, the per-subject/profile assertions, the registry, and the rule for an UNDETERMINED non-required consumer?",
         source="No threshold value or UNDETERMINED non-required rule found (Health threshold: 1 hit each in CR and QC, a sentence about thresholds not a value). The Master Health Extension V3 (1paXK6vP...) is the operative Health source named by the plan and was not re-read in this pass.",
         now="`health/*` modules return NO_SOURCE_RULE_UNDETERMINED_NON_REQUIRED_USE; B0 envelope follows V3.",
         rec="Health owner supplies thresholds; Manager records the non-required rule.", unblocks="B15/B16/TR-08 binding."),
    dict(id="DG-09", kind="MANAGER", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("D17",),
         question="Where does the News/Context Health profile live, and under what profile id?",
         source="Only the plan's drafting direction (D17-O3) exists; D17-O3 0 hits, NEWS_CONTEXT 0 hits in the eight sources.",
         now="Held; no profile promoted.", rec="Manager records the home (this is a recording act the plan assigns to the Manager).", unblocks="D17, then DG-08."),
    dict(id="DG-10", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("D8", "TR-06"),
         question="Which attribute of a governed request selects DIRECT_TRACKER_FEATURE, COMPOSER_BUILT_QUANT_FEATURE or NO_QUANT_FEATURE?",
         source="BP (section 3, 'Request classification home') supplies the home and the three routing names, 'routing only', no second request/identity authority; the selecting attribute is not supplied.",
         now="Names and a fail-closed mapping port are IMPLEMENTED (`composer/request_classification.py`, `tracker/request_classification_source.py`); the unsupplied port refuses.",
         rec="Supply the source-owned mapping (Spec/Composer); closed three-value field, absent or unknown refuses.", unblocks="D8, TR-06 production routing."),
    dict(id="DG-11", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("D10", "B23", "TR-14"),
         question="Which shadow/ML instances, event-key encodings, schedule, fence source and reverse-H1 / J2 mapping apply?",
         source="D22 candidate (effectiveness pending, NOT operative) section 28.D: PREDICTION_EVENT_ID derived from governed identity including at least INSTRUMENT_ID, GENERATION_ID, TARGET_ID, HORIZON_ID, FORECAST_TS, identical retry idempotent, same key with a different payload an integrity failure; section 18: each logical event ends in exactly one of PUBLISHED, MODEL_ABSTAINED, LIFECYCLE_FENCED; stale-reconstruction => MISSED / QUARANTINED. Encodings, schedule and fence source not supplied.",
         now="`shadow_ledger.OUTCOMES` equals the D22 terminal set; id/idempotency conflict refusals exist; id derivation, schedule and fence source are injected.",
         rec="Make D22 effective or supply the derivation encoding separately; then supply instances.", unblocks="ML shadow path, consumer path, augmented desk."),
    dict(id="DG-12", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B02", "D16"),
         question="What are the measured SETTLEMENT_DELAY and certified maximum visibility lag (value, unit, clock domain, certifier) and the watermark source/calendar instance?",
         source="CR 7 Dec decision 3: T = F + S, S a versioned settlement delay certified to cover the applicable maximum visibility lag; admission strictly before F; REQUEST_AFTER_CUTOFF at or after T; decision 5: outage deadline T with zero grace. The rule is supplied, no value.",
         now="Both policy forms implemented; no production caller wires either.", rec="Measure and certify S (external) and record it; supply the calendar/watermark instance.", unblocks="B02 resolve_and_bind caller, D16 wiring."),
    dict(id="DG-13", kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("D12'",),
         question="Which governed event opens a NEW request after a refused or late one?",
         source="No clause found (re-request: 1 hit each in CR and QC, not a rule).",
         now="Accepted Step 1 reason-to-status rule is not reopened; late/refused requests stay final.", rec="Manager records whether any such event is wanted; absent, nothing is built.", unblocks="Only a retry route."),
    dict(id="DG-14", kind="SPEC", status="NOT_FOUND_IN_SEARCHED_TERMS", rows=("B03", "B14", "D11", "D6", "TR-13"),
         question="Which governed reference instances exist: the seven snapshot field instances, admitted scope instances, lane names / neutral-package classes, the D6 applicability predicate and fitting-contract reference, and the H1/H3 field instances with the CBID issuer?",
         source="No instance found (snapshot field 0, fitting-contract 0, applicability predicate 0, keyless 0, lane name 0, NEUTRAL_GOVERNED_PACKAGE 0). CR 7 Dec 'Review boundary': runtime reference instances are not supplied.",
         now="Held as explicit inputs (authoritative=False); AUTHORIZED_NEUTRAL_PACKAGE_CLASSES is empty and refuses.", rec="Supply instance values by source owner; none can be defaulted.", unblocks="B03, B14, D11, D6, TR-13."),
    dict(id="DG-15", kind="SPEC", status="SUPPLIED_PARTIAL", rows=("B04", "B08"),
         question="Is the Coder battery content normative, and where does the duplicate/similarity detector policy live?",
         source="RG 'VALIDATION-BATTERY AUTHORITY': challenge batteries, expected labels and ground-truth references are themselves versioned authoritative governed objects. A battery therefore needs a governed definition, not a Coder file. No detector home found (detector policy 0, semantic similarity 0).",
         now="R54_DECISION_PACK is a Coder proposal; semantic similarity stays NOT_IMPLEMENTED_ADVISORY_ONLY.", rec="Approve or replace the battery as a governed versioned object; name the detector home.", unblocks="B04 admission battery, B08 advisory."),
    dict(id="DG-16", kind="OWNER", status="EXTERNAL_INPUT_NOT_IN_ANY_DOCUMENT", rows=("B22", "B23", "D1", "D2", "D16", "TR-02", "TR-07", "TR-14"),
         question="Who are the admitted principals, grants and appointed roles (construction/status/Gateway principals, certifier roles, shadow principals)?",
         source="CA/R7 header (11 Nov) and CR resolver-v1 boundary state that actual principal appointments, grants, operation instances and clock/config/namespace/provider evidence are NOT supplied; MX header: no runtime actor appointment.",
         now="Production defaults refuse; the install point is recorded.", rec="Owner appoints; the Coder cannot, and the code must keep refusing until then.", unblocks="Every principal-bound seam (about eight rows)."),
    dict(id="DG-17", kind="EXTERNAL", status="EXTERNAL_INPUT_NOT_IN_ANY_DOCUMENT", rows=("B14", "B18", "B19", "B20", "B21", "B23", "D5", "D10", "D12'", "D16", "TR-11", "A07-3"),
         question="Which real atomic provider, trusted clock, restore/split-brain qualification, evidence store and Drive Activity coverage exist?",
         source="CR resolver-v1 boundary: an atomic primitive and a clock provider are not supplied; MX header: strict Branch A is conditional direction, proof unqualified.",
         now="SQLite, in-memory and flock stand-ins are not provider proof; interfaces refuse operationally.", rec="Platform/Owner qualify providers; none is a code task.", unblocks="Operational claims only; not the code."),
    dict(id="DG-18", kind="MANAGER", status="MANAGER_ACT", rows=("B17", "B24", "D1", "D4", "D7", "D15", "D16", "A07-1", "A07-2", "A07-4", "TR-02", "TR-05", "TR-09"),
         question="Manager/Codex assurance and recording acts (release-identity coupling object, Blueprint section 22 schema, install-point admission, oracle re-derivation, certified-ABSENT role, reason-to-status extension, A07-1/2/4, QC34, Composer upstream, Parent s3 independence).",
         source="MX/CA/HO headers (dated): A07/COVERAGE OPEN, P12 UNSATISFIED, A02 HOLD, QC34 ALERT(HOLD), zero operational bindings. 'release identity' 0 hits, 'certified ABSENT' 0 hits.",
         now="Same-author verification code exists; no acceptance claimed.", rec="Manager performs the recordings; none requires new Owner authority except QC34, which the Owner holds.", unblocks="Acceptance claims, not code."),
)
NO_INPUT = ("B05", "D9", "D12", "D14", "TR-10", "TR-15")
KIND_LANE = {"SPEC": "SOURCE_OR_SPEC_DECISION", "OWNER": "OWNER_POLICY_OR_APPOINTMENT", "EXTERNAL": "OPERATIONAL_QUALIFICATION", "MANAGER": "MANAGER_ASSURANCE_OR_RECORDING"}
def load(): return list(csv.DictReader(open(CSV, newline="")))
def check(rows=None, groups=GROUPS, no_input=NO_INPUT):
    """Returns a list of problems; empty means the packet is consistent with the map (every row accounted for, no unknown row, every lane the map records covered by a group of the matching kind)."""
    rows = rows if rows is not None else load(); bad = []; ids = {r["row"]: r for r in rows}
    seen = collections.defaultdict(list)
    for g in groups:
        for x in g["rows"]:
            if x not in ids: bad.append("UNKNOWN_ROW %s in %s" % (x, g["id"]))
            seen[x].append(g)
    for x in no_input:
        if x not in ids: bad.append("UNKNOWN_ROW %s in NO_INPUT" % x)
        if x in seen: bad.append("NO_INPUT_ROW_ALSO_GROUPED %s" % x)
    for x, r in ids.items():
        if x in no_input: continue
        if x not in seen: bad.append("ROW_NOT_ACCOUNTED %s" % x); continue
        lanes = set(r["lanes_13dec"].split("+")); kinds = {KIND_LANE[g["kind"]] for g in seen[x]}
        for l in lanes - {"NO_HOLD_RECORDED"}:
            if l not in kinds: bad.append("LANE_NOT_COVERED %s %s" % (x, l))
    return bad
def render(rows=None):
    rows = rows if rows is not None else load(); problems = check(rows)
    if problems: raise ValueError("packet inconsistent with the map: %s" % problems[:5])
    out = ["# R63 consolidated decision packet (generated)", "",
           "GENERATED by `tools/r63_decision_packet.py`; cross-checked against `docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv` by `test_r63_decision_packet`. CODER FINDING != SALIX DECISION: nothing here decides, appoints, adopts policy or clears a gate. Source text is cited by Drive ID and section, never copied.", "",
           "## Sources reopened this pass (Drive, read-only)", "", "| Key | Drive ID | Document |", "| --- | --- | --- |"] + ["| %s | `%s` | %s |" % s for s in SOURCES] + ["",
           "Method and limit: each document was opened in full through the Drive connector and searched by term; counts are per document text. A zero count is `NOT_FOUND_IN_SEARCHED_TERMS`, not proof of absence. The Master Health Extension V3, Typed Schema Annex V1.2, Connected Contract V0.38 and Integrated Blueprint V1.2 were NOT re-read in full in this pass (INSUFFICIENT_EVIDENCE for any claim about their absence of a value). Nothing in Drive changed after 10 Dec 2026, so the 9 Dec records are the newest governance state.", ""]
    kinds = collections.Counter(g["kind"] for g in groups_of(GROUPS)); accounted = {x for g in GROUPS for x in g["rows"]}
    out += ["## Deduplicated blockers", "", "%d rows need some input; %d rows need none. They reduce to %d distinct decisions:" % (len(accounted), len(NO_INPUT), len(GROUPS)), "", "| Kind | Decisions | Meaning |", "| --- | --- | --- |",
            "| SPEC | %d | a source/spec value or layout; the Manager records it, the named spec owner supplies it |" % kinds["SPEC"], "| OWNER | %d | an appointment or policy only the Owner can make |" % kinds["OWNER"], "| EXTERNAL | %d | qualification evidence from a real provider, clock or store; not engineering |" % kinds["EXTERNAL"], "| MANAGER | %d | a Manager/Codex assurance or recording act |" % kinds["MANAGER"], "",
            "Rows with no outstanding input in the map: %s (see the by-owner view for their caller class; none is a code gap)." % ", ".join(NO_INPUT), ""]
    out += ["## Decisions", ""]
    for g in GROUPS:
        out += ["### %s (%s; %s)" % (g["id"], g["kind"], g["status"]), "", "- **Question:** " + g["question"], "- **Current source:** " + g["source"], "- **Affected rows:** " + ", ".join(g["rows"]), "- **What the code does meanwhile:** " + g["now"], "- **Recommendation (Coder finding):** " + g["rec"], "- **Would unblock:** " + g["unblocks"], ""]
    return "\n".join(out) + "\n"
def groups_of(g): return g
if __name__ == "__main__": print(render(), end="")
