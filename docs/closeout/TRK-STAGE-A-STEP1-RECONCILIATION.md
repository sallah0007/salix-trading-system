# TRK STAGE A — STEP 1 WHOLE-CHECKLIST RECONCILIATION (PR #407, branch r56-s37) — REVISED for Batch 105 (G1/G4, 8 Dec 2026) and the independent whole-candidate review of da04d1f9

STATUS: CODER FINDING, not a SALIX decision. Step 1 stays OPEN. A07 queued; all 100 qualifiers unawarded; QC34 ALERT(HOLD); Stage A HOLD; READY_TO_CODE NO. A merge, a passing test or CI clears no gate. Drive was read only. Governing text is cited by Drive ID and clause and paraphrased; none is copied here.

## Sources read (opened, Drive read-only)
| Short name | Drive ID | Used for |
|---|---|---|
| Change Register (live) | 13hnExjvwUwQ8E_zCaotp0-dqyouwd7aiXrlim8vxF5A | the five adopted rules, "Tracker Step 1 — five Gateway decisions for D11/D12", revision 1, 7 Dec 2026; the 7 Dec resolver v1 decision |
| Connected Contract V0.38 | 1neiQsQ9AG-QKdyMgOqJxXE026D0uY___yhfGaTlIJ8Y | NON_DELIVERY_RESOLUTION field list, status set, one final outcome per identity, half-open causality, settlement delay, late dependency |
| Integrated Blueprint V1.2 | 1xf9Lv0qCoUkGaJ5k_MBDvOzm_W19SosiDZMey454wRA | CC-04, CC-05, CC-06; bind-time HEALTH_RESOLUTION_SNAPSHOT schema |
| Build Plan | 1CVUUPJ4GSOqQiDxZgsFjzu6_R0dKZU9Tn_nEnaBHyRo | 5.5A AVAILABLE_ASOF ownership, 5.7 NonDeliveryResolution, 5.8 HealthResolutionSnapshot |
| Matrix V5 | 1RRZD4i_81Q4L6koxqyNs4INELOuI8aKVupznM-aBmTc | currentness; implementation authority = NO unless separately granted |
| Registry §12 | 1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo | Consumer Gateway manifest vintage / lineage |

Entry points walked: FW `Composition.deliver`, ML `Composition.deliver_ml`, then `Gateway.resolve_window`, then the durable final store, then the consumer receipt (FW `receive_verified` Binding or NON_DELIVERY refusal; ML `build_row` included or excluded row).

## Requirement, implementation, evidence, verdict
Verdict values: MET (guarantee implemented and tested), MET-WITH-HOLD (safe fail-closed result, input owned elsewhere), PROPOSAL-NEEDED (clause leaves a decision undefined).

| Req | Source clause | Implementation path | Evidence (tests) | Verdict |
|---|---|---|---|---|
| R1 cause classification | Register rule 1; Contract V0.38 status set, REQUIRED dependency never a partial package | resolve_window cause map; complete_non_delivery | rev1 classification table (Gateway level); Batch 105 `test_rule1_a_row_available_only_at_the_fence...` walks NOT_AVAILABLE_BEFORE_FENCE through `deliver` and `deliver_ml` to the stored record and authoritative completion | MET. Precedence between a not-yet-visible row and a wrong-vintage/untrusted-status row is not defined by any source read (review LOW-2): see O-6 |
| R2 Health refusals | Register rule 2; Blueprint HEALTH_RESOLUTION_SNAPSHOT | Core gateway_health inside the lazy supplier; refusal carries the original pair | rev1 tests; walk test_2 (FW+ML, replay, fresh process, no new Health work on replay) | MET |
| R3 admission strictly before F; T = F + S; late single refusal | Register rule 3; Contract settlement delay; Blueprint CC-05/CC-06 | `_admit`, first-writer-wins admission, due point T, late reason ADMITTED_AT_OR_AFTER_FENCE | batch103/104/104b suites; walk tests (F-1, F, T-1, T, after T, concurrent, fresh process) | MET |
| R3 absent time / admission history / certification holds | Register rule 3 | ADMISSION_TIME_NOT_CERTIFIED_HELD, SETTLEMENT_BOUND_UNAVAILABLE, SETTLEMENT_NOT_WIRED_HELD | walk test_3 absent; batch104 | MET |
| R3 receipt vs unreadable clock | Register rule 3 ("resolve uncertain earlier writes first") | attempt-first trace markers; ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD | batch104b (34 tests), walk receipt test | MET-WITH-HOLD (see O-1) |
| R4 source values for missing fields | Register rule 4; 8 Dec G4 | recorded observation time, status-log ref; per-dependency mode and source/vintage basis from the admitted manifest `vintage_requirements` and/or the request binding (`RequestBasis`), carried by BOTH `Composition.deliver` and `deliver_ml` (review MEDIUM-2 repaired: `deliver_ml` no longer drops its mode); target consumer from the governed manifest where H1 is inapplicable | rev1 tests; walk test_4; Batch 105 G4 tests | MET for supplied bases; with NO basis supplied the legacy hold stays (authoritative completion held, never guessed) |
| R5 Health outage at T | Register rule 5 | HealthSourceUnavailable typed signal; attested at T; hold + idempotent escalation; review MEDIUM-1 repaired: the lazy supplier's own first Health read (`Core.gateway_health`) can now signal it and is judged at T (distinct refusal, one escalation, no pair); any other supplier exception is HEALTH_SOURCE_PORT_RAISED_HELD | rev1 and batch103 outage tests; Batch 105 `MediumOne` (FW+ML, retry, unattested late report) | MET against the typed port signal; no real component raises it (O-4) |
| Historical rules | Register "Historical evidence and acceptance" | RULESET_REVISION stored; old layouts read in supported scope; no retroactive label | batch103/104 old-layout tests | MET |
| One final outcome per identity, retry returns it | Contract V0.38; Blueprint CC-05 | final store first-writer-wins | walk concurrent and fresh-process tests | MET |
| Late dependency never re-resolves | Contract V0.38 | immutable replay | walk tests | MET |
| No operational pile-up | Contract V0.38 | no resend queue is created | design only; NO test asserts a queue's absence (review LOW-4) | UNTESTED (by design absence); not rated MET |
| G1 causal policy of an unevaluated refusal | Register entry 8 Dec G1; Contract V0.38 field list; Registry §12 | `request_basis.RequestBasis`, `Gateway._request_semantics`, `resolver_policy.lookup_causal` / `readback_completion_refs`; stored `request_semantics` (REQUEST vs EVALUATED_ROW origin) | Batch 105 (26 tests, 15 mutants killed): late, absence, timely row, compatible/incompatible row, wrong role, unbound subject, revoked, stale, unknown, ambiguous, absent, registry down, disagreeing second representation, entry-vintage and temporal-link origins, replay after policy change (SUPERSEDED verifies historically; REVOKED holds), zero dependency work when late | MET against a SYNTHETIC role-binding registry (O-7) |
| G4 request vintage basis | Register entry 8 Dec G4; Contract V0.38 Axis H; Registry §§7A, 12 | `RequestBasis` merge/agree rules, `from_manifest`, `semantic_refusal`, `check_view`; Composition forwarding | Batch 105: three modes, AS_KNOWN(F) refuses corrected/recomputed and EVENTUAL/LATENESS/LATEST, research purpose cannot borrow the original row, held mapping refused with no evaluation, mixed-view policy and lineage, legacy manifest claims no basis | MET for the supplied/structured forms; the exact source-owned mapping of existing governed structured manifest forms beyond `VintageRequirement` is not defined (O-8) |

## Open items (owner and proposal; each is a PROPOSAL, not a decision)
O-1 Receipt time when no durable trace survives. Clause: Register rule 3 (first governed admission) plus rule "resolve uncertain earlier writes first". Smallest example: a marker write fails, the process dies, every durable byte is lost, a later process sees an unseen identity. Effect: the store is byte-identical to one that never saw the request, so only the first RECORDED admission can be known. Owner: storage / ingress authority. Proposal: an external ingress or storage authority that records arrival before the Gateway acts. Until then the hold stays and a late refusal states exactly the recorded admission.
O-2 Historical settlement terms. Clause: Register rule 3 ("S may be zero", certified S). Missing: a governed source of policy history. Owner: the owner of operational inputs. Implementation: optional `historical_policy` port (synthetic fixture); absent means hold.
O-3 (RESOLVED in code by the 8 Dec decision, Batch 105) G4/rule 4 vintage basis: carried from both entry points; remaining dependence is operational: real manifests must supply structured `vintage_requirements` and the registry must bind source/vintage refs.
O-4 (G1 RESOLVED in code by the 8 Dec decision) causal-policy ID of an unevaluated refusal. Still open: no real Health component raises the typed outage signal, so rule 5 is proven against the port only; owner: Health provider owner.
O-5 D10 stays as recorded: cross-journal atomicity with single-process journals; a real provider is needed. Not the final-store receipt records.

## Verification state
Superseded by the Batch 105 section below.

## Added by Batch 105 (review of da04d1f9 and the 8 Dec G1/G4 decision)
O-6 Precedence (review LOW-2): `_compute` judges LATE_VISIBILITY (NOT_READY) before DATA_VINTAGE_MODE_MISMATCH and the status-trust checks (REJECTED). No source read orders them. Owner: Contract source owner. PROPOSAL: state whether authority failures outrank visibility delay. Behaviour unchanged.
O-7 G1 registry binding is a SYNTHETIC fixture: `GovernedEntry.role` / `binds` / `causal_link` model "the owning registry explicitly binds the entry to the causal-policy role and the exact consumer, dependency, scope and window". The real registry's representation, hash bytes and admitted instances are not supplied. Owner: registry owner. A causal reference with no such binding is refused, never defaulted.
O-8 G4 source-owned mapping: only the structured `VintageRequirement` form is interpreted; free text, bare mode words and aliases have no authority (per the decision). Owner: Registry §12 owner to supply any other governed structured form.
O-9 Post-T Health-impact block (review LOW-1): `HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY` / `HEALTH_IMPACT_REFUSE_*` stay technical holds with no final outcome after T (older behaviour, pinned by a Batch 105 test). Register rule 2 does not name this case. Owner: Manager. PROPOSAL: decide whether it becomes REJECTED_FAIL_CLOSED.
Operational evidence still required from real sources (separately, not supplied): receipt history, historical settlement certification, Health availability, storage guarantees, grants/appointments.

## Verification state (Batch 105)
Local full suite: 3704 passed, 70 subtests passed. CI green on both Python versions for da04d1f9 (previous head). Final candidate CI and re-review: see the PR #407 checkpoint.
