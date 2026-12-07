# Step 1 — decision proposal for owner sign-off (PENDING ADOPTION)

Coder finding only. Nothing here is adopted, no value is minted, no gate, hold, acceptance or stage changes, and a merge of this note clears nothing. Step 1 stays OPEN; Step 2 (A07) stays queued; D13 and the other held rows are unchanged. Base: PR #407 at f1a5e2df (CI-verified by the Manager). Evidence class for every statement below: **directly read** this session (I opened the texts); nothing is a count I derived. Sources are cited by Drive ID and heading, never copied.

Sources opened: Connected Contract V0.38 (Drive `1neiQsQ9AG-QKdyMgOqJxXE026D0uY___yhfGaTlIJ8Y`; headings "GENUINELY NEW NARROW OUTPUT — NON_DELIVERY_RESOLUTION", "CLOCK CONSISTENCY", "A. CONSUMER_BINDING REQUIRED FIELD LIST", "B. HEALTH_RESOLUTION_SNAPSHOT — OPERATIVE SCHEMA", the Gateway ownership paragraph, the Registry-lookup paragraph); Build Plan (Drive `1CVUUPJ4GSOqQiDxZgsFjzu6_R0dKZU9Tn_nEnaBHyRo`, section 5.5A AVAILABLE_ASOF OWNERSHIP, section 11.1); Frozen Tracker architecture (Drive `1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo`, headings on authority-transition evidence truth, authoritative write-path integrity, resolver determinism, historical replay / stale state); repo `tracker_identity/policy_registry.py`, `stage_a/coordination/attempt_time.py`, `stage_a/clocks.py`, `stage_a/timestamps.py`, `stage_a/gateway/v038.py`, `stage_a/schema/candidate_code_tables.py`.
**Not found:** the Build Plan "Tracker common role" passage and a separate "Registry s12" text that the Manager's note cites. I could not open them (INSUFFICIENT_EVIDENCE); I rely on the Contract's own sentence that the Consumer Gateway is Tracker-owned.

## 1. Resolver policy ID/version, governing record, and who issues vs approves

**The source already prescribes**
- RESOLVER_POLICY_ID is a required field of NON_DELIVERY_RESOLUTION and of CONSUMER_BINDING. The Gateway-minted Health snapshot pairs RESOLVER_POLICY_ID with RESOLVER_POLICY_VERSION and RESOLVED_AT, and the response package carries request/resolver policy IDs and hashes.
- ISSUER = TRACKER_CONSUMER_GATEWAY, a fixed value. It is **already wired and tested** (`v038.py` default and check; conformance tests). It names who minted the record, nothing else.
- Policy approval is an authority transition that needs evidence resolving to authoritative current evidence ("signed != valid; authorized actor != verified evidence"). Historical replay keeps the exact governing identities of the time; a stale cached policy may not authorize.

**The source does not prescribe:** the ID string, the version scheme, where the governing record lives, who approves, or what bytes the policy hash covers. "Functional owner" (the Gateway) is not an approver.

**Proposed (pending adoption)**
- Two separate roles on the record. ISSUER stays the constant above. POLICY_APPROVER is a different, named governed role. My suggestion: Manager records it in Drive, Owner approves. You name it.
- Home: one entry per (RESOLVER_POLICY_ID, RESOLVER_POLICY_VERSION), following the existing `policy_registry.py` pattern (id+version key, hash derived from governed content, never edited in place, unknown refuses).
- Candidate wording, **PROPOSED, NOT ADOPTED, not in code:** `RESOLVER_POLICY_ID = tracker.gateway.resolver`, `RESOLVER_POLICY_VERSION = 1` (same shape as the existing `tracker.identity.search` / `1`).
- On adoption, `to_v038` and `complete_non_delivery` take the policy from a lookup only; the free-string parameter goes away; the retained Ref (id, version, hash) is stored beside the record like the existing causal/temporal Refs.

**Contradictions and gaps found**
1. `policy_registry.py` is source-code resident ("new versions arrive by editing _ENTRIES"). A code merge is not governance, so it cannot be the approval act. The approval must be a governed Drive record; code may only mirror an already-approved entry. Until then any entry is PENDING and non-operative.
2. The NON_DELIVERY field list carries RESOLVER_POLICY_ID only; the version appears only in the Health snapshot. Unless the ID string itself is version-unique, replay cannot tell which version applied. The Ref above closes this, but the Spec owner should confirm.
3. That registry is the duplicate-search policy namespace. Reusing its namespace would conflate two policies.
4. A name alone is a label over nothing. The version's content (what the Gateway does with Health states) must be adopted with it; I cannot author that content.
5. `candidate_code_tables.py` has no RESOLVER_POLICY_REF type, and its tables are marked not admitted. Adding one is a held, versioned change.

## 2. Version-qualified Registry lookup for policy and temporal-contract Refs

**The source already prescribes:** Registry lookup returns identity/state/metadata authority and is not a value channel. The code `Ref` already carries type, id, version and optional hash. Replay preserves historic identities; ambiguity needs a deterministic, disclosed rule or an explicit MULTIPLE_CANDIDATES outcome (never registration or cache order); terminal state is returned and never reported as a false "not found".

**Not prescribed:** any Ref-to-ID mapping, which registry holds these entries, or what "stale" means for them. Row 2 of the BATCH 89 table stands.

**Proposed rule (pending):** the lookup key is the full Ref (type, id, version, hash), exact. The ID string comes only from the matched entry; a caller-supplied ID must equal it, and then it is no longer listed as unbound.

| Case | Proposed behaviour |
|---|---|
| Unknown (no exact entry) | refuse `GOVERNED_REF_NOT_FOUND`; no "latest" guess; compact outcome stays, completion held |
| Unqualified (empty version) | refuse; no implicit latest |
| Hash differs from entry | refuse `GOVERNED_REF_HASH_MISMATCH` |
| Ambiguous (two matches, or same id+version with different hash/ID text) | refuse `GOVERNED_REF_AMBIGUOUS`; never first-match; registry build refuses duplicates |
| Stale (entry superseded or revoked) | **new record:** refuse. **replay/readback of a record that already cites it:** resolve exactly that recorded version, marked historical, never current authority |
| Currentness unreadable | refuse, reported as distinct from unknown |

**Contradictions and gaps found**
1. The Contract line reads "TEMPORAL_CONTRACT_ID / decision-window or fence identity". If the slash means they are the same item, `window_fence_id` is already held and row 2 half-closes for the temporal ID. This is a question for the V0.38 Spec owner; I have not decided it.
2. The existing registry has no superseded/revoked concept. Stale behaviour is new design and, per the Contract, must ride on the normal status-event/currentness authority, not a new store.
3. The Ref type codes in the candidate tables are provisional.

## 3. Creation time (CREATED_TS)

**The source already prescribes:** CREATED_TS is a required field. Fence and AVAILABLE_ASOF comparisons use the governed Tracker time source (Contract, CLOCK CONSISTENCY). Build Plan 5.5A: the Tracker stamps AVAILABLE_ASOF from that source; the materializer, Composer, worker host clock, cache, database commit time or an external source may not author it. TIMESTAMP_UTC is signed int64 nanoseconds UTC. One final record per identity; retries return the stored record.

**Not prescribed:** that CREATED_TS uses the same source (the sources bind AVAILABLE_ASOF and fence comparisons), when it is read, or what happens to records made before the field existed.

**Proposed (pending)**
- Same admitted Tracker UTC time port that stamps CANONICAL_ACCEPTED_AT, supplied to the Gateway. No SystemClock fallback; the existing refusal of an identity `Clock` stays. One clock domain, because comparing times from different domains is meaningless.
- **Option A (my recommendation):** read once, at the moment the identity record is first committed (put_if_absent succeeds), stored with the record; replay and readback return the stored value and never read the clock. Needs a new compact layout (a version bump, additive, historical layouts stay readable and are never rewritten).
- Option B: stamp on first V0.38 completion into a separate once-only record. No layout change, but that is not the Gateway's finalization time.
- **Missing clock:** explicit, not silent. With no admitted port the outcome still finalizes with creation time recorded as NOT_RECORDED, and V0.38 completion refuses that record permanently (`CREATED_TS_NOT_RECORDED`). A later time would not be the creation time, so there is no backfill. This avoids turning a missing clock into a full Gateway outage. An invalid clock value (not an exact int64) refuses.
- I add no ordering check between created time and the fence; no source asks for one.

**Dependency:** `attempt_time.py` already holds qualified use until "an admitted trusted clock and a time-aware atomic primitive exist". The clock admission here is the same missing admission, so one decision serves both.

## Held rows, by reference
D13 FINAL_RESOLUTION_HASH bytes (row 4) is separate and unadvanced. It will cover the policy ID and creation time, so those must be settled before D13 can be certified. Rows 5-9 (observed-time/log-position defaults, vintage-basis mapping, target consumer without H1, grants for non-FW/ML consumers and neutral classes, NOT_READY/REJECTED mapping, D12-prime) are unchanged in BATCH 89.

## What I wired
Nothing new. The only admitted record in scope is ISSUER = TRACKER_CONSUMER_GATEWAY, which is already enforced and tested. No simulated provider was added; no duplicate test batch.

## Ten Coder Reviewer lenses
Software Architecture YES; Distributed Systems YES (once-only stamp, retry, restart); Data Lineage YES (Ref retention, historical replay); Quant Research NA (no signal or statistic involved); ML Engineering NA; Market Data NA; Rights/Compliance NA; Governance Currentness YES (code merge is not approval; stale/superseded rule); Adversarial YES (caller-supplied IDs, clock substitution, forged equality already exact-typed); Falsification YES (each refusal row above must be failing-first when adopted).
