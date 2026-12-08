# R57 cross-component reconciliation of the 62-row queue against current sources (8 Dec 2026, Sydney)

Status: Coder finding. It records; it decides nothing, adopts nothing and clears no gate. A merge, a passing test or this file is not a governance event.
Base: PR #408 head 9eed8e0b (tree 9e84404514f13bb21e3529d4e1c92e7a610d56df).

## Evidence (section 5 of the operating standard)
- DERIVATION_CLASS = INDEPENDENTLY_DERIVED for the code/test facts below (grep and file reads in this repository at 9eed8e0b); MANAGER_CLAIM for anything quoted from Drive state.
- EXACT_INPUTS = Trading SALIX Change Register (Drive 13hnExjvwUwQ8E_zCaotp0-dqyouwd7aiXrlim8vxF5A) entries 8 Dec, 7 Dec rev 1, 7 Dec resolver policy v1, 19 Nov B01-B06 reconciliation and A07 deltas 01-04; Matrix V5; Build Plan; Blueprint V1.2; Tracker Registry; News Hub Event/Context Delivery Contract V2 (Drive 1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw) section 9.0.
- METHOD = extracted each Drive document to text, searched queue vocabulary by meaning, then traced each hit to its owning module and test.
- REPRODUCIBLE_BY_MANAGER = YES (same Drive IDs; commands are plain greps).
- Limit: this is not a whole-source absence certificate. Most queue code labels (DIRECT_TRACKER_FEATURE, UNDETERMINED, NO_QUANT, SETTLEMENT_DELAY, "allowed edge", "ledger schema") have zero verbatim hits in the current sources. CORRECTION (Manager, comment 7511452954): D13 is NOT in that list; the December Change Register mentions D13 hash bytes in its resolver decision, though it supplies no D13 byte layout. Mapping is by meaning only.

## 1. Already resolved by a current source and already implemented (no new code needed)
| Register decision | Owning code | Test evidence |
|---|---|---|
| 8 Dec G1/G4 request causal policy and vintage modes | `stage_a/gateway/contracts.py`, `stage_a/gateway/resolver_policy.py` (CAUSAL_POLICY_ID, ORIGINAL_AS_OBSERVED / CURRENT_CORRECTED / CURRENT_RECOMPUTED / MIXED_DECLARED) | tests reference the modes in 55 / 5 / 10 / 4 test files |
| 7 Dec decision 1 non-delivery classes | `gateway/v038.py` `status_for_reason`, `reason_is_known` (exact match, unknown refused, REQUEST_AFTER_CUTOFF) | Step 1, accepted by Manager at d4e845e2 |
| 7 Dec decision 2 Health refusal classes | `gateway/v038.py` `_REJECTED_REASONS`, `HEALTH_INFORMED_REASONS` | same |
| 7 Dec decision 3 admission strictly before F, T = F + S, S may be zero | `gateway/v038.py` `check_settlement` | same |
| 7 Dec decision 5 Health outage bounded at T | `gateway/contracts.py` `HEALTH_OUTAGE_REASON`, `HealthSourceUnavailable`, `OUTAGE_BASES` | same |
| D14 cutoff versus fence | `context/news_hub_v2.py` `CUTOFF_KINDS`, `_past`; `gateway/context_delivery.py` `FENCE_KIND = "SNAPSHOT_FENCE"` (strict; the inclusive comparator never feeds Gateway inclusion) | `test_r14_event_causality`, `test_r44_d14_boundary` |
| News Hub V2 section 9.0 EVENT_RECORD, enforced part | `EVENT_REQUIRED` in `context/news_hub_v2.py` | 24 machine-key groups enforced; NOT complete coverage of the 27-line source list (see section 2) |

Not a new finding: the earlier summary named D16 as "SETTLEMENT_DELAY, value unknown". The mechanism (`check_settlement`, certified-lag floor, due-time range check) exists; only the operational value is missing (section 3).

## 2. Genuinely open, with a source-verified fact that tightens the existing proposal
- **News Hub V2 EVENT_RECORD: the section 9.0 REQUIRED list has 27 lines (text-export lines 139-165, Manager-verified); the module defines 24 groups, so 24-of-24 is not full coverage. Three REQUIRED entries have no token key names**: MISSINGNESS / STALENESS STATE, REVISION / CORRECTION LINEAGE, GOVERNING_MANIFEST_OR_PACKAGE_ID / HASH. Code deliberately does not enforce them (`news_hub_v2.py` lines 84-85); R52 already records this. Decision owner: News Hub / Event-Context source owner. Proposed resolution (not adopted): the owner supplies the exact key names and types; consequence: `EVENT_REQUIRED` gains three groups and every stored Event fixture without them is refused. Until then the validator accepts a record lacking these concepts, which is a known fail-open to be read as "unenforced", not "satisfied".
- **D17 (News/Event profile home).** R54 section 3 recommended O2 (News Hub V2 owns it) only if News Hub V2 already declares it, "not verified here". Now verified: News Hub V2 section 9 declares no profile home, and the 19 Nov register entries still say the NewsContext runtime profile/home is "source-owned". Effect: the R54 condition for O2 is not met, so O1 (Health profile registry) is the recommendation, still a proposal. Owner: Manager decides the home.
- **D18 / Health profiles.** Build Plan and register state the Composer/build/candidate Health profiles are missing source-owned gaps. No thresholds exist to implement. R54 O1 (registry of subject / profile / threshold entries with owner and version) stands.
- **COMPOSER B05 (not Tracker B05) manifest referent, creation, finalization and immutable final-provenance linkage.** The 19 Nov reconciliation says source governance must supply the disposition, "not arbitrary IDs". No coding unlocked.
- **COMPOSER B04 descriptor fields, COMPOSER B06 rights route versus V0.39 candidate, COMPOSER B01 subject.** The 19 Nov B01-B06 reconciliation is expressly for Composer. Tracker B01-B06 are different rows (Tracker B04 = test battery, B05 = reconstructability reservation, B06 = code-table/wire issue); a cross-component dependency is stated only where an owning interface establishes one. Same entry: need real payload / evidence-home admissions. No coding unlocked.
- **D3 / D13 byte layouts, opcode / REF_TYPE numbers (Build Plan 15 hits supply format only).** R54 sections 1 and 2 recommendations stand (O3 node-graph program; per-object O1 envelope unless the owning source defines a layout). No source read supplies the numbers.

## 3. Needs admitted operational inputs (not decisions the Coder can close)
D16 value of S, certified maximum visibility lag, provider and clock-domain guarantees. The 7 Dec decision fixes the rule (S may be zero); the value is operational. R54 D16 options O1 (measured per feed, certified) / O2 (declared zero delay) stand.

## 4. Withdrawn or corrected
- None withdrawn in this pass. The earlier note that D16 was "SETTLEMENT_DELAY value unknown" is refined: the rule is source-supplied, only the value is open.

## 5. What this pass did not do
- It did not re-derive every row of the 62; rows not named above keep their R57 queue status unchanged.
- No code changed, so no new tests or mutants were needed. Adding tests for decisions already covered would duplicate existing coverage.
- Lenses: MATHEMATICAL NA (no new invariants); DATA_SCIENCE NA; SOFTWARE_ARCHITECTURE YES; ADVERSARIAL YES (fail-open note above); TRADING_MICROSTRUCTURE YES (D14/D16); GOVERNANCE YES; FALSIFICATION YES (the three-field gap is a counterexample to "section 9.0 fully enforced").
- Gates unchanged: A07 active, QC34 ALERT(HOLD), Stage A HOLD, READY_TO_CODE NO, strict fence, source and operational qualification and Sallah's final sign-off unchanged.

## 6. Manager recordings incorporated (8 Dec, PR #408 comment 7511366134; MANAGER_CLAIM, not re-derived)
- D9: code-side dependency mapping recorded. Queue row D9 delta updated; historical status kept. Grants no authority.
- B05: Owner reservation recorded from frozen Master s6. Row delta updated; no downgrade authorized; the downgrade path stays unapproved.
- B17: duty recorded (link component, specialist Health, contract Health, release identity); wire object and producer still undefined. Not inferred. Row stays open.
- Health outage reason (decision 5): Manager reports `HEALTH_SOURCE_UNAVAILABLE_AT_SETTLEMENT` already implemented (contracts.py ~60, ~775) and 11 outage/recovery tests passing at 9eed8e0b. I read the constant and the supplier-outage path in contracts.py and found nothing different; kept as implemented.

## 7. D1, D12', and the queue itself (Manager review of df431829, comment 7511452954)
- D1: install location recorded (code scope, MANAGER_CLAIM; 9 binding tests passed). Principal/source admission and permission to install stay held; D2 appointments held.
- D12': Register decision (identified by the Manager as decision 3) settles it; no new-request trigger. Queue row now says so in the new column `current_status_8Dec`; the original `status` and `held_input_owner_consequence` text is kept as history.
- Every one of the queue rows now carries `current_status_8Dec`; only rows named here changed. The generator (`tools/r57_step3_step4_package.py`) reads it, so the Step 3 package no longer lists D9/B05 as outstanding recordings nor D1 as lacking an install point.
- Real external blockers (unchanged by this pass): Owner appoints principals (D2) and principal/source admission/permission to install (D1); source owners for normative bytes and code tables (D3, D13, Tracker B01/B06, TR-01/03/04); the three unenforced section 9.0 key names; Health profile home and thresholds (D17/D18, B15, TR-08, B16); B17 wire object and producer; specification statements B04/B08/B09/B11/B12/D6/D8; operational values and providers (S, certified lag, B18-B20, D5, D10, D16, TR-11); ML source owner items (A07-1, redelivery caller, closure producer, resolved-through carrier); QC34 hold (A07-4); R06 V03 P-A/P-B choice (A07-2); history export (A07-3); Sallah's final sign-off.
