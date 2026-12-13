# R57 Segment E: lifecycle rejection-evidence coverage (candidate, isolated replica)

Coder finding only. Reuses the EXISTING optional `rejected_transition_sink` pattern (R56, `claims._recorded`). Adds NO journal kind, persistence provider, principal, wire schema, retention policy, clock or authority. A receipt is an internal, non-authoritative (`AUTHORITATIVE=False`), bounded, detached candidate dict handed to a SUPPLIED sink before the refusal propagates. Synthetic receipt emission is not proven durable retention and is not the R7 authenticated authoritative-audit operation (R7 s2/s3 audit/conflict-readback origin); neither is qualified here.
DERIVATION_CLASS = INDEPENDENTLY_DERIVED (code read and run; selected R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` s2 failed-stage/late-output-as-audit-only wording read this session). REPRODUCIBLE_BY_MANAGER = YES (`test_r57_lifecycle_rejection_evidence.py`, `mutation_sweep_r57_rejection_evidence.py`).

## 1. What changed in the plumbing (claims.py `_recorded`, lifecycle.py decorators)
- One receipt per OUTERMOST public operation. Nested wrapped calls add none (depth counter) and are named in `via` (revoke_grant -> settle, replace_creation -> reserve). With no sink the wrapper is a pass-through: behaviour is byte-for-byte as before.
- CAS retries inside one operation produce ONE receipt for the FINAL refusal, with `head_seq` = the last pinned basis (not the stale first one). Exhausted retries (`FENCE_RACE_EXHAUSTED`) are one receipt.
- `journal_writes` = appends the operation had already made when refused (revoke_grant that wrote GRANT_REVOKED and then failed in settle shows 1), so a partial effect is visible and a refusal is never presented as a success or as a registry effect. (additive candidate field)
- References carried: only bounded plain scalars (str up to 256 chars, int), allow-listed names: subject/request/order/claim/build/package/report/hash/grant/creation/lineage ids, role, verdict. Non-scalar objects (deadline refs, ports, lookup outcomes), bools, free text (reason, decision) and oversize strings are omitted, never truncated into a different id and never aliased.
- Sink failure: `Refusal REJECTION_SINK_RAISED` with `original_code` naming the first failure (unchanged from R56, now structured); no effect is implied.
- Replay, reads and successes raise nothing and record nothing.
- Late output stays evidence only: after a refused late report/review/admission the journal, the projection and `current_disposition` are unchanged (tested); no new lifecycle disposition is created to retain it.

## 2. Covered / uncovered path table
| Surface | Covered by | Notes |
|---|---|---|
| ClaimService issue_order, attach_provenance, revoke_order, reserve, consume, release | R56 tests + base-service control here | unchanged contract; adds `journal_writes`; nested-safe |
| ReplicaLifecycle.admit_attempt, lease_admit_attempt, reject_attempt | late/terminal (AT_HEAD), lease pre-validation (no port, PRE_VALIDATION), port never reached | exact replay of an admission records nothing |
| ReplicaLifecycle.dispose, record_review | late/terminal order, bad verdict (PRE_VALIDATION), typed journal rejection, untyped error not recorded, sink failure | exact replay of a report records nothing |
| ReplicaLifecycle.replace_creation | final lineage refusal, incomplete lookup (PRE_VALIDATION), partial effect via reserve | one receipt, `via` RESERVE, `journal_writes` 1 |
| ReplicaLifecycle.revoke_grant, settle | unknown role (PRE_VALIDATION), partial effect via settle | replay and unrelated grants record nothing |
| CAS races | final-vs-reject (one receipt, last basis), exhausted race (one receipt) | |
| Reads (current_disposition, report_readback, attempt, parent_of, claim, authorizes, verified_order, claim_order_snapshot, consumed_record, verify_projection) | exercised as non-recording | not transitions; a refused read is not a rejected transition |
| UNCOVERED by design | unknown-outcome/unexpected exceptions (not Refusal, not typed JournalWriteRejected) | R56 rule kept: a programming/adapter error is not a rejected transition |
| UNCOVERED | the pipeline acceptance path (`stage_a/tracker/pipeline.py`) and any other caller composition | only its `consume` call goes through the wrapped ClaimService |
| UNCOVERED | refusals raised by `_verify_order` inside READ helpers (`verified_order`) | reads |

## 3. Evidence limits (not closable by code here)
- No operation id, sequence or timestamp: two identical refusals give two indistinguishable receipts, and receipt order is only the sink's arrival order. Inventing an id or clock would invent a canonical field; R7's operation id belongs to the authenticated authoritative path.
- A crash between the refusal and the sink call loses the receipt; the sink is called synchronously and its durability, retention, readback and access control are the supplier's. Tested with a list sink only.
- A receipt carries references, not the refused artifact; custody of the late artifact itself (the report bytes) needs a governed contract and is not provided.
- Not qualified: any provider, store, principal, the R7 authoritative-audit operation, retention policy.
Mutation checks (Coder-derived): 19 mutants, 0 survivors; 12 of the 14 new tests fail on the previous source (the other 2 are controls).
