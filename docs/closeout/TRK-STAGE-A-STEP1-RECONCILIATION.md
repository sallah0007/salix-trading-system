# TRK STAGE A — STEP 1 WHOLE-CHECKLIST RECONCILIATION (PR #407, branch r56-s37)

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
| R1 cause classification | Register rule 1; Contract V0.38 status set, REQUIRED dependency never a partial package | resolve_window cause map; complete_non_delivery | test_r56_step1_rev1_five_decisions (classification table, equality-with-fence excluded) | MET |
| R2 Health refusals | Register rule 2; Blueprint HEALTH_RESOLUTION_SNAPSHOT | Core gateway_health inside the lazy supplier; refusal carries the original pair | rev1 tests; walk test_2 (FW+ML, replay, fresh process, no new Health work on replay) | MET |
| R3 admission strictly before F; T = F + S; late single refusal | Register rule 3; Contract settlement delay; Blueprint CC-05/CC-06 | `_admit`, first-writer-wins admission, due point T, late reason ADMITTED_AT_OR_AFTER_FENCE | batch103/104/104b suites; walk tests (F-1, F, T-1, T, after T, concurrent, fresh process) | MET |
| R3 absent time / admission history / certification holds | Register rule 3 | ADMISSION_TIME_NOT_CERTIFIED_HELD, SETTLEMENT_BOUND_UNAVAILABLE, SETTLEMENT_NOT_WIRED_HELD | walk test_3 absent; batch104 | MET |
| R3 receipt vs unreadable clock | Register rule 3 ("resolve uncertain earlier writes first") | attempt-first trace markers; ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD | batch104b (34 tests), walk receipt test | MET-WITH-HOLD (see O-1) |
| R4 source values for missing fields | Register rule 4 | recorded observation time, status-log ref, vintage basis, target consumer; holds on absent/contradictory | rev1 tests; walk test_4 | MET for stored values; ordinary entry points never plumb vintage/H1 (see O-3) |
| R5 Health outage at T | Register rule 5 | HealthSourceUnavailable typed signal; attested at T; hold + idempotent escalation | rev1 and batch103 outage tests | MET against the port; no real component raises the signal (see O-4) |
| Historical rules | Register "Historical evidence and acceptance" | RULESET_REVISION stored; old layouts read in supported scope; no retroactive label | batch103/104 old-layout tests | MET |
| One final outcome per identity, retry returns it | Contract V0.38; Blueprint CC-05 | final store first-writer-wins | walk concurrent and fresh-process tests | MET |
| Late dependency never re-resolves | Contract V0.38 | immutable replay | walk tests | MET |
| No operational pile-up | Contract V0.38 | no resend queue is created | design; no test of a queue's absence beyond replay | MET (by absence; no counter-test) |

## Open items (owner and proposal; each is a PROPOSAL, not a decision)
O-1 Receipt time when no durable trace survives. Clause: Register rule 3 (first governed admission) plus rule "resolve uncertain earlier writes first". Smallest example: a marker write fails, the process dies, every durable byte is lost, a later process sees an unseen identity. Effect: the store is byte-identical to one that never saw the request, so only the first RECORDED admission can be known. Owner: storage / ingress authority. Proposal: an external ingress or storage authority that records arrival before the Gateway acts. Until then the hold stays and a late refusal states exactly the recorded admission.
O-2 Historical settlement terms. Clause: Register rule 3 ("S may be zero", certified S). Missing: a governed source of policy history. Owner: the owner of operational inputs. Implementation: optional `historical_policy` port (synthetic fixture); absent means hold.
O-3 G4 / rule 4 vintage and consumer. Clause: Registry §12 manifest vintage requirements; Contract NON_DELIVERY field list (SOURCE / VINTAGE / CAUSAL_POLICY_ID). Missing: vocabulary for a vintage requirement and a rule for an unevaluated window. Smallest example: Composition.deliver sends no data_vintage_mode or H1, so V0.38 completion holds with TO_V038_HELD_INPUT_NOT_SUPPLIED. Owner: Registry §12 / manifest source owner. Proposal: name the vintage-requirement field the Composition entry points must forward.
O-4 G1 unevaluated refusal causal-policy ID. Clause: Contract NON_DELIVERY field list lists CAUSAL_POLICY_ID with no rule for a window that is refused unevaluated. Owner: Contract source owner. Proposal: state that an unevaluated late refusal carries a stated "none evaluated" value or is exempt. Also: no real Health component raises the typed outage signal, so rule 5 is proven against the port only; owner: Health provider owner.
O-5 D10 stays as recorded: cross-journal atomicity with single-process journals; a real provider is needed. Not the final-store receipt records.

## Verification state
Local full suite (`python -m pytest tests -q`): 3678 passed, 70 subtests passed. CI green on both Python versions for 5754c2c8. Final candidate CI: pending.
