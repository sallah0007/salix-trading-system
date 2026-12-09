#!/usr/bin/env python3
"""R56 full Tracker reconciliation table (Root245). Reads the R43 clause reconciliation rows (TR-01..15, B01-B24, D1-D18/D12', A07-1..4), splits each into (a) generic Tracker work state and (b) the genuinely held governed carrier/instance/admission with its owner, and joins the post-R43 deltas listed below (each cites the merged PR that moved it). Mechanical: the R43 row text is copied, not re-interpreted. NOT a gate, acceptance or appointment. Run: python3 tools/r56_reconciliation.py > docs/closeout/TRK-STAGE-A-R56-FULL-RECONCILIATION-TABLE.md"""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/closeout/TRK-STAGE-A-R43-CLAUSE-RECONCILIATION.md"
GENERIC = {"IMPLEMENTATION_ACTIONED": "generic Tracker work CODED and tested (residual held parts are in the last column)",
           "SOURCE_SUPPLIED": "source supplies the content; code follows it",
           "SOURCE_DESIGN_DECISION_REQUIRED": "generic work built only to the extent the open decision allows; the decision/carrier is NOT supplied",
           "OPERATIONAL_INSTANCE_OR_QUALIFICATION_REQUIRED": "generic port/plumbing built where authorable; the real instance or qualification is NOT supplied",
           "MANAGER_REVIEW_OR_RECORDING_REQUIRED": "Coder reading/code exists; the Manager/Owner recording or appointment is NOT made"}
# post-R43 deltas (cite the merged PR; none clears a gate)
DELTA = {
 "B07": "wording corrected (Root225): the seven fitting-manifest fields have opt-in checks (#277) and the #299 stored-order contract correlation; the REAL carrier object/owner/admission stays held",
 "B11": "typed status boundary (#363/#364)",
 "B19": "exact-type repairs (#366)", "B23": "exact-type repairs (#366); ML row-reason shape + consume pre-write validation (#378/#381); exact REF pinning (#382/#383)",
 "B21": "consumer Gateway response-issue/readback and durable issue (TRK-STAGE-A-R56-B21-CONSUMER-GATEWAY.md): needs a REAL gateway response-package hash/provider",
 "B15": "Health profile registry direct tests incl. allowed values and malformed inputs (#376); Health expectation exact types (#372/#374): profile/threshold INSTANCE still unsupplied",
 "D13": "byte-primitive vectors: transition/status-event/delivered hashes (#375) and MANIFEST_HASH incl. Unicode-key / UINT16 opcode / fixed+scheduled refit (#376): per-object wire layouts for FINAL_RESOLUTION/PACKAGE/Event/Context remain candidate",
 "D4": "Annex vectors (#375/#376) are narrower than full D4: independent authorship and arithmetic/provider/typed-program qualifications stay open; author mutants are author evidence only",
 "D18": "Health registry/profile direct tests (#376); thresholds/registry INSTANCE unsupplied",
 "D1": "exact-type guards on Composer intake / build gate equality (#371)",
 "D6": "report verdict attribution: OIA vs completion-semantics (#377); COMPLETED_CONTAINING_T refused (#374)",
 "TR-12": "Context edge.assert_declared single-consume (#378); exact-str helpers (#379)",
 "A07-1": "Root269 row limit: `test_r47_member_reconcile` actual bodies assert wrong-member-hash refusal, parser/token behaviour and four hash shapes; they do NOT execute the V232 oracles — the R55 semantic comparisons are SEPARATE reads and are not evidenced by that test. Root271: repository R25-E (docs/a07/A07_NL0187_QUALIFIER_COMPARISON_PROPOSED_DELTA_R25.md, blob 0274f9f1) is a PROPOSAL (STATUS PROPOSED, NON-GOVERNING) of the narrow NL-0187 text correction for V235 manager_comparisons[169] (historical MLCore 1409 / current 331-334 display visibility vs 323-330 shadow counters); no governed Manager disposition and no exact Drive readback of an amended candidate record has been verified by me, so the candidate record is NOT said to be amended; R55 preserves covered visibility vs the unresolved EVERY-display equivalence; qualifier stays UR; broader display source question stays open. Root267 (reading only; no award): the 100 qualifiers stay UR. Prior reads kept (R55 all-100 semantic reads; #369's 45 partial rereads; R47/R49 member reconciliation). Addendum R02 (Drive 1dWldu6G5J1KonK1KWKcoerPR6nBVwfXt, read this pass) states the V232 population is 41 units / 100 dispositions and that extraction/counting accepts nothing; it names concrete unresolved equivalences (NL-0143/0167 FIT_INSTRUMENT_SET vs an ARTIFACT_INSTRUMENT_SCOPE field/revalidation frequency; NL-0162 historical compatibility-contract exception; NL-0174/0187 EVERY-display field mandate and the V235 NL-0187 qualifier_comparison/oracle record inconsistency; NL-0186 all-reader partial-record equivalence; NL-0223 mandatory object-level annotation vs current-trust freshness) which are source-owner questions, not inferred from hash parity",
 "A07-2": "Root267: R06 candidate V240 Drive 1V5bv2QrbD0U22ExYUbz4FuwHkvXTsCSe read directly this pass (size 13,903 B matches; SHA256 f9d9aa9a… NOT recomputed by me: the Drive connector gives no bytes to the shell, INSUFFICIENT_EVIDENCE for the hash). V03 text: three distinct accountable actor roles; Addendum R02 supersedes treating a missing third actor as an unresolved staffing decision (Claude production author, Codex Manager/reviewer; independence limitation explicit) and says V03 still needs its governed text reconciled before reliance; R06 stays a candidate (status PROPOSED_NOT_FROZEN_NOT_ADOPTED). Actual task = document the governed reconciliation/readback of the candidate against the standing two-role direction: no appointment, approval, S or evaluation assumed",
 "A07-3": "Root267: V10 (R06 candidate, read this pass) requires complete whole-domain D history, access, discovery, retention, visibility and an evidenced horizon covering the interval; sparse revision lists, numeric head IDs, endpoint equality and retention estimates do not prove completeness. Addendum R02: no bounded-history waiver granted. Needed (owner: Drive admin/custodian): an end-to-end export with interval/domain and completeness evidence; endpoint hashes or a revision list do not substitute",
 "A07-4": "Root267: QC34 obligation register Drive 1ozhu4BSkGuyPGqg5pXJm8wef9HZIxqH- (21,077 B size matched in metadata; SHA256 49b23475… not recomputed here; content not re-read this pass): whole_current_global_result ALERT(HOLD) per Root's reading, positive canonical coverage at seven homes unestablished; scoped zero counters confer no closure",
 "B16": "Root269 (reviewed link, section below): Build Plan p1669-1671 / OB2 p1815 blast radius -> Composition.deliver/deliver_ml; SIM supplied lineage/reads/sink only, not qualified Health/custody",
 "TR-13": "Root269 (reviewed link, section below): V0.38 retained H3 p286-306 structural carry (outcome_series / receive_outcome_series) and FW descriptor_binding supplied-field verdicts; does not certify H3 or real payload bindings; distinct from Gateway DeliveredFeatureEntry ownership",
 "TR-06": "Gateway Health snapshot/fence malformed refusals (#370/#374); only an issued delivery lands a final H1/CBID (#382/#383)",
}
S2 = {   # Step 2 re-trace at d4e845e2 (8 Dec 2026): cited tests re-run at the head; impact = whether Batch 109-113 touched the owning body
 "B21": "STEP 2 retrace at d4e845e2: DIRECTLY AFFECTED by Batch 109-113 (gateway/contracts.py governed candidate population, response_issue.py era disclosure/recover); cited tests 38 passed plus batch113 (18) and the issue/recovery controls; real provider and response-package hash still held",
 "B23": "STEP 2 retrace at d4e845e2: ml/receiver `_era_guard` added in Batch 109-113; cited tests 62 passed", "TR-14": "STEP 2 retrace at d4e845e2: ml/receiver `_era_guard` (Batch 109-113); cited tests 55 passed",
 "TR-13": "STEP 2 retrace at d4e845e2: h1_record/outcome_series untouched; cited tests 24 passed", "TR-07": "STEP 2 retrace at d4e845e2: gateway consumers reached via the governed route (Batch 113); cited tests 18 passed",
 "D14": "STEP 2 retrace at d4e845e2: fence arithmetic (available_asof < fence) untouched; governed after-fence evidence now in committed order; cited tests 31 passed", "D15": "STEP 2 retrace at d4e845e2: v038.py untouched; cited tests 7 passed",
 "B02": "STEP 2 retrace at d4e845e2: owning body untouched by Batch 109-113; cited tests 76 passed; still held on B01 wire layout", "B03": "STEP 2 retrace at d4e845e2: untouched; cited tests 23 passed; held on B01",
 "B07": "STEP 2 retrace at d4e845e2: untouched; cited tests 56 passed", "B10": "STEP 2 retrace at d4e845e2: untouched; cited tests 25 passed", "B13": "STEP 2 retrace at d4e845e2: untouched; cited tests 17 passed",
 "B14": "STEP 2 retrace at d4e845e2: untouched; cited tests 45 passed", "TR-12": "STEP 2 retrace at d4e845e2: untouched; cited tests 10 passed",
 "TR-15": "STEP 2 retrace at d4e845e2 (corrected 8 Dec, Manager 7505844400): the Build Plan TR-15 duty is instrument-qualified state, cache and binding keys and isolation of mutable XAUUSD state. `tests/test_registration_atomicity.py` exists at this head (blob b680f54b) but covers claim/registration ordering, a DIFFERENT property, not EURUSD isolation. Bounded isolation evidence: `tests/trk_stage_a/test_boundaries.py::test_instrument_isolation_keys_status_and_gateway`, `test_r36_cross_instrument.py` (default-deny, explicit grant, revocation) and `test_r55_core_parent_completeness.py::test_cross_instrument_member_is_refused_by_the_shared_seal_guard_for_both_candidate_forms` (owning seal rejection). The wider state/cache/binding key inventory stays explicit and any separate dependency decision is carried to Step 3. R41 atomic publication is a different property.",
}
for _k, _v in S2.items(): DELTA[_k] = (DELTA[_k] + " | " + _v) if _k in DELTA else _v
HELD_FIX = {("B07", "typed operators stay unwired and ceilings unbound"): "[reconciled R56] typed fixed-shape operators ARE exercised on the supplied state-row / row-step path (stage_a/tracker/materialization/state_rows.py uses typed_shapes.Typed/validate_state_schema; test_r53_state_rows, test_r53_row_step_verifier); they are NOT wired into the manifest DAG evaluator (no import from the evaluator/manifest) and grammar, opcode codes, component pairing, values and qualification stay open; ceilings stay unbound"}
rows = []
for l in SRC.read_text().splitlines():
    if re.match(r"^\| (B\d\d|D\d+'?|A07-\d|TR-\d\d) \|", l):
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        rows.append(c)
print("# TRK Stage A: R56 full Tracker reconciliation table (generated)\n")
print("Generated by `tools/r56_reconciliation.py` from `TRK-STAGE-A-R43-CLAUSE-RECONCILIATION.md` (row text copied, not reinterpreted) plus the post-R43 deltas in that script. Coder finding only: it clears no gate, hold, acceptance or stage; a merge or CI pass is a code event. This is INTERNAL reconciliation of the clause rows; independent source completeness/currentness is a separate axis (see the R56 reconciliation record).\n")
from collections import Counter
cnt = Counter(r[2] for r in rows); print("Counts: " + ", ".join("%s=%d" % kv for kv in sorted(cnt.items())) + "\n")
print("| Row | Source (cite) | Status | Owning body / callpath (copied) | Actual tests (file stems, copied) | (a) Generic Tracker work state | (b) Held governed carrier / instance / admission: input / owner function / consequence / recommendation (copied; reconciled where noted) | Post-R43 delta (merged PR) |")
print("|---|---|---|---|---|---|---|---|")
for c in rows:
    rid, status = c[0], c[2]
    held = " / ".join(x for x in c[5:] if x) if len(c) > 5 else ""
    held = held.replace("|", "\\|")
    if status == "IMPLEMENTATION_ACTIONED" and not held.strip(): held = "none recorded beyond the row's own limits"
    for (r0, old), new in HELD_FIX.items():
        if rid == r0 and old in held: held = held.replace(old, new)
    code = c[3].replace("|", "\\|"); tests = c[4].replace("|", "\\|")
    print("| %s | %s | %s | %s | %s | %s | %s | %s |" % (rid, c[1], status, code, tests, GENERIC.get(status, "?"), held, DELTA.get(rid, "none since R43 recorded here")))
print()
import hashlib, pathlib
_R = pathlib.Path(__file__).resolve().parents[1]
def _blob(rel):
    try: d = (_R / rel).read_bytes()
    except OSError: return "MISSING"
    return hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest()[:12]
LINKS = [
 ("Health blast radius to both consumers (B16 area)", "Build Plan p1669-1671; OB2 p1815", {"stage_a/health/blast_radius.py": "2775683cb4fc", "stage_a/tracker/health_wiring.py": "b813f9764adc", "stage_a/tracker/composition.py": "9c68c8a7cc25", "tests/trk_stage_a/test_r56_health_both_consumers.py": "4a862804d85f"},
  "HealthBothConsumers bodies: proven A blocks both consumers, unrelated B delivers both in the same world; A LOCAL stays HEALTHY and clearing the supplied failure restores A on both; unknown required ancestry blocks A while B delivers; an unreadable failure source refuses both (readable control is a new world). CarriedEvidenceRecording (same file): the both-bodies method verifies exact supplied sink records distinct from LOCAL; the unavailable-sink method verifies no final-store identities.", "SUPPLIED SIM lineage/reads/sink; not qualified Health or custody"),
 ("B0 runtime evidence path", "Build Plan p1645-1651", {"stage_a/health/adapters.py": "0836e195ff9d", "stage_a/health/b0_producer.py": "7da2d3d4c245", "stage_a/tracker/composition.py": "9c68c8a7cc25", "tests/trk_stage_a/test_r56_b0_profile_seam.py": "24c57dd6c62f"},
  "adapters map derived observations; optional Composition.register_b0_producer / _emit_b0 (composition.py) reaches B0Producer; profile seam: own pin / missing / foreign / drift / restoration and actual Composition refusal/restoration.", "scoped plumbing; not live profile or admission"),
 ("V0.38 retained H3 structural carry (TR-13 area)", "V0.38 retained H3 p286-306", {"stage_a/gateway/outcome_series.py": "f8701d036264", "stage_a/fw/receiver.py": "458f007de8e7", "tests/trk_stage_a/test_r28_h3.py": "c69871ce3497"},
  "every missing required field, unresolved unseal, interval/segment refusals and the structural positive with authorized_delivery=False (fw/receiver.py::receive_outcome_series on the FW side).", "does not certify H3 or real payload bindings"),
 ("FW descriptor binding", "R32 descriptor", {"stage_a/fw/descriptor_binding.py": "c8d460d012ab", "tests/trk_stage_a/test_r32_descriptor.py": "1dfaa60425c6"},
  "seven supplied fields DIRECT/PARTIAL_UNVERIFIED and three precise holds; individual binding/key omission, substituted time/policy and unordered interval refuse.", "HELD inputs: exact mapping for SEGMENT_REF and KNOWABLE_AT (Gateway/Composer source owner); FW-owned ADMISSIBILITY_STATE derivation"),
]
print("## Reviewed source-to-body links (Root269; basis = git blob SHA1 prefixes of the listed files only; transitive imports, fixtures and test-case scope are NOT bound)")
print("Method: each link names the source passage, the owning body and the actual test bodies a reviewer read; the generated status compares the pinned blobs with the current bytes (MATCH, or RE-REVIEW REQUIRED if any file drifted or is missing). Unchanged tests were not rerun for this link.\n")
print("| Link | Source | Pinned files / status | Actual bodies (as read) | Limit |\n|---|---|---|---|---|")
for nm, src, pins, bodies, lim in LINKS:
    st = "; ".join("%s %s" % (f, pn if _blob(f) == pn else "%s -> now %s" % (pn, _blob(f))) for f, pn in pins.items()); dr = any(_blob(f) != pn for f, pn in pins.items())
    print("| %s | %s | %s %s | %s | %s |" % (nm, src, "RE-REVIEW REQUIRED (drift):" if dr else "MATCH:", st, bodies, lim))
print()
print("## Live review items (kept open)")
print("- **Scope/version drift:** the R43 row text was last updated in R44, R48 and R50; later batches (R51-R56) changed code and tests for many rows. A row with no delta here is NOT thereby unchanged: the delta column lists only changes someone has attributed to a merged PR. Each historical row stays; a fresh row-by-row source-to-body re-derivation is a separate, not-yet-done step.")
print("- **Source completeness/currentness** (Drive governed record) is a separate axis from this internal index and from the closeout sections 1-28.15 / the single current section 28.16 and checklist; nothing in this table asserts that a cited source is the current authority.")
print("- **Not covered here:** the individual 57 E03 module-map paths (`TRK-STAGE-A-R54-E03-AUDIT.md`, generated and test-enforced) and the 100 A07 qualifier rows (A07 documents and the all100 comparison records under docs/a07 and the closeout A07 sections; all100 stay UR with no awards).")
