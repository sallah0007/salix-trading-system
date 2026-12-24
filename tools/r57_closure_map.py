"""Regenerate docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv and print the Markdown row table.

Inputs (read only): TRK-STAGE-A-R57-COMPONENT-QUEUE-62.csv (the 62-row inventory, history), TRK-STAGE-A-R57-FINISH-TRACE.md (current per-row disposition),
and the git file list (pointer resolution at HEAD). The per-row hold flags, roles and one-line summaries are AUTHORED below (Coder reading, not decisions).
Nothing is promoted from CI. Run:  python tools/r57_closure_map.py  (writes the CSV, prints the Markdown table block)
"""
import csv, collections, json, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]                       # R58: every path is anchored here; nothing depends on the process cwd or on sys.argv at import time
sys.path.insert(0, str(ROOT / "tools")) if str(ROOT / "tools") not in sys.path else None
import r57_row_receipts as RR, r57_symbol_trace as ST
DOC = str(ROOT / "docs" / "closeout") + "/"
FULL_ID = {"13PE_pli3...": "13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA", "1i5P8zxQ...": "1i5P8zxQmvBDKz397BxIUKM8AnBY00-ItzLMOjNGOkRM",
           "1QGcZiIQ...": "1QGcZiIQvpHUSWzVc3JVzSwCNbD987DgSnkZc2gqI-Nc", "1JIJFa4e...": "1JIJFa4e8DQx2piugWiamzCo8DuPIrWKGJNGNdw1udjg",
           "1cf1uR0w...": "1cf1uR0wJLPVsWitIy9aVLM9CZPk2fyd4bP_3tFyLKrw", "1GSaxvVS...": "1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw",
           "certified(...)": "certified()"}

# row: (holds, role, next_dependency, one-line missing input or decision)   holds letters: S source/spec decision, O operational/provider/qualification, M Manager act, W Owner appointment/policy
H = {
"B01": ("S", "Registry/Spec function", "S3-2 (D13 layout), then wiring", "per-object wire layout of the observation (D13); then wire admit_observation into the pipeline"),
"B02": ("S", "Registry function", "B01 layout; S3-2", "watermark source and registry/calendar instance; resolve_and_bind has no caller outside tests"),
"B03": ("S", "Registry function", "B01 layout; S3-2", "seven held snapshot field instances and manifest bytes (carried as explicit held inputs, authoritative=False)"),
"B04": ("S", "Spec function", "S3-4", "Spec approval of the battery content as normative (R54_DECISION_PACK is a Coder proposal, not adopted)"),
"B05": ("", "Owner (recorded)", "none", "none outstanding: Owner reservation recorded 8 Dec from frozen Master s6; any irreversible downgrade stays unapproved"),
"B06": ("S", "A02/Spec function", "S3-2", "numeric ENUM/REF_TYPE/opcode/capability-class codes and the program byte grammar"),
"B07": ("S", "A02/Composer/Spec function", "S3-2", "program byte grammar, opcode codes, component-type/rank pairing, seven ceiling values, fit-manifest instance"),
"B08": ("S", "Research/Registry function", "S3-4", "detector policy home; what hashes into the exact governed identity beyond the supplied subject; semantic similarity stays NOT_IMPLEMENTED_ADVISORY_ONLY"),
"B09": ("S", "Spec function", "S3-4", "Gateway response-package reference (p322) and Health sub-surface"),
"B10": ("S", "Registry function", "S3-2 (entry bytes, b1)", "registry-entry bytes and survivor slot encoding"),
"B11": ("S", "Registry function", "S3-4", "allowed-edge list between the twelve lifecycle states; DISCARDED terminal question; subject-to-MV mapping"),
"B12": ("S", "ADD-4 function", "S3-4", "ADD-4 ledger schema"),
"B13": ("S", "Spec function", "no Step 3 group", "subject-to-MV mapping"),
"B14": ("SO", "Registry function; Platform for provider proof", "no Step 3 group", "admitted scope instances and provider proof"),
"B15": ("S", "Health function", "S3-3", "per-subject/profile/threshold assertions (D17/D18)"),
"B16": ("S", "Health function/Manager (future Main Health owner)", "S3-3", "rule for an UNDETERMINED non-required consumer; no reviewed clause defines it (module returns NO_SOURCE_RULE_UNDETERMINED_NON_REQUIRED_USE)"),
"B17": ("M", "Manager", "S3-6", "exact release-identity coupling wire object (not recovered in the bounded Blueprint prefix)"),
"B18": ("O", "Platform function", "S3-5", "provider qualification for restore and split-brain"),
"B19": ("O", "Registry function/provider", "S3-5", "admitted evidence store and restricted writer"),
"B20": ("O", "Research function", "S3-5", "governed battery definitions, currentness and revocation instance"),
"B21": ("SO", "Platform function; Spec function for the reference", "S3-4 (b5) and S3-5", "real provider and the Gateway response-package reference"),
"B22": ("W", "Owner", "S3-1", "principal admission (D2)"),
"B23": ("SOW", "ML function; Owner; Platform/Time function", "S3-1, S3-5, b9", "grants/principals, era and ledger instances, schedule, prediction-event-id derivation and fence source"),
"B24": ("M", "Manager", "S3-6", "Manager confirmed LATER in Tracker Blueprint section 22. Detailed governing implementation schema still to be identified"),
"D1": ("MW", "Manager (admission); Owner (principal set)", "S3-1", "principal and source admission; the install point is recorded and the production default still refuses"),
"D2": ("W", "Owner", "S3-1", "appointment of the principal set"),
"D3": ("S", "A02/Spec function", "S3-2", "numeric ENUM/REF_TYPE/opcode/capability-class codes and program grammar (formats are supplied)"),
"D4": ("M", "Manager/Codex", "S3-6", "independent oracle re-derivation (same-author verification code exists)"),
"D5": ("O", "provider", "S3-5", "provider qualification (SQLite, in-memory and flock are not provider proof)"),
"D6": ("S", "Composer function with Spec function", "S3-4 (b3)", "applicability predicate, keys/types for the eleven keyless groups, fitting-contract reference"),
"D7": ("M", "Manager", "S3-6", "certified-ABSENT certifier role, scope and interval"),
"D8": ("S", "Spec function", "S3-4", "exact DIRECT_TRACKER_FEATURE selector (branch refuses until supplied)"),
"D9": ("", "Manager (recorded)", "none", "none outstanding: Manager code-side mapping recorded 8 Dec"),
"D10": ("SO", "ML function; Platform/Time function; Manager (resolver home)", "S3-5, b9, b10", "real lifecycle-ledger resolver and generation identity, durable terminal store and layout, MISSED/QUARANTINED taxonomy, the two event keys' encodings, scheduler, fence source, provider qualification"),
"D11": ("S", "Spec function", "no Step 3 group", "lane-name instances; confirm the NEUTRAL_GOVERNED_PACKAGE mapping (AUTHORIZED_NEUTRAL_PACKAGE_CLASSES is empty and refuses)"),
"D12": ("", "none", "none", "none (source supplied)"),
"D12'": ("SO", "Spec function (new-request trigger); external qualification of the accepted Step 1 rule", "S3-5", "the governed event that opens a NEW request after a refused or late one is undefined in any reviewed source; the accepted Step 1 reason-to-status rule is NOT reopened and needs only external qualification/history"),
"D13": ("S", "Spec function", "S3-2", "per-object wire layouts for FINAL_RESOLUTION/PACKAGE/Event/Context (approve the envelope or supply layouts)"),
"D14": ("", "none", "none", "none (half-open fence implemented; no epsilon)"),
"D15": ("M", "Manager", "no Step 3 group", "Manager decides whether any reason-to-status extension beyond the accepted Step 1 rules is wanted"),
"D16": ("OMW", "Manager/Owner with the Time function", "S3-5", "measured SETTLEMENT_DELAY, certified maximum visibility lag, unit, clock domain, certifier/evidence reference; no production caller wires either policy form"),
"D17": ("M", "Manager", "S3-3", "decide the News profile home (D17-O3 selected as drafting direction only; promotion and any profile id open)"),
"D18": ("S", "Health function", "S3-3", "Health thresholds and registry"),
"A07-1": ("M", "ML source owner/Manager", "S3-6", "per-qualifier confirmation of the R47/R49 readings against D22/D24/D26"),
"A07-2": ("M", "Manager", "S3-6", "governed R06 reconciliation and readback; V03 candidate conflicts with the Owner staffing direction; candidate not adopted"),
"A07-3": ("O", "Drive admin; Owner as custodian of the personally owned folder", "S3-5", "Drive Activity coverage evidence for the T0 windows and a custodian receipt"),
"A07-4": ("M", "Manager", "S3-6", "QC34 ALERT(HOLD) decision"),
"TR-01": ("S", "A02/Spec function", "S3-2", "D3 normative bytes"),
"TR-02": ("MW", "Manager/Owner", "S3-1", "D1/D2 admission"),
"TR-03": ("S", "Spec function", "S3-2", "D3/D13 layouts"),
"TR-04": ("S", "Spec function", "S3-2", "frozen QuantManifest normative bytes"),
"TR-05": ("M", "Manager", "S3-6", "Composer producer (later); package/report and seven-field admission upstream not re-read"),
"TR-06": ("S", "Spec/Tracker function", "S3-4", "source-owned mapping from a governed request to its classification; the supplied port is unqualified"),
"TR-07": ("W", "Owner", "S3-1", "real Gateway/status principal"),
"TR-08": ("S", "Health function", "S3-3", "D17/D18"),
"TR-09": ("M", "Manager", "S3-6", "Parent V1.2 s3 independence review"),
"TR-10": ("", "none", "none", "none (mapping recorded)"),
"TR-11": ("O", "provider", "S3-5", "D1 admission and provider qualification (D5/D10)"),
"TR-12": ("S", "Spec function", "S3-2", "encoding interface and D13 layouts"),
"TR-13": ("S", "Spec function", "S3-2", "H1/H3 field instances and CBID issuer"),
"TR-14": ("SW", "Owner (grants/principals); ML function", "S3-1, b9", "reverse-H1 mapping, FW return fields, J2 extras policy, shadow schedule, logical-event key, prediction-event-id derivation, fence source"),
"TR-15": ("", "Spec", "none", "none: no cross-instrument consumer exists; confirm LATER"),
}
# authored corrections where the queue/FINISH-TRACE text is displaced or truncated
SUBPARTS_OVERRIDE = {
"D11": "stage_a/gateway/v038.py (check_h1 PACKAGE_CLASS enumeration FW_PACKAGE/ML_PACKAGE/NEUTRAL_GOVERNED_PACKAGE, consumer/package-class mismatch refusal, AUTHORIZED_NEUTRAL_PACKAGE_CLASSES = () so a neutral class is refused, BOTH_LANES); tests test_r56_neutral_package_authority, test_r50_h1_augmented, test_r42_consumer_path",
}
EXTRA_PATHS = {"D11": ["stage_a/gateway/v038.py", "tests/trk_stage_a/test_r56_neutral_package_authority.py", "tests/trk_stage_a/test_r50_h1_augmented.py", "tests/trk_stage_a/test_r42_consumer_path.py"]}
EXTRA_PATHS.update({
"TR-09": ["stage_a/tracker/verification/independent_typed_receipt.py", "stage_a/tracker/typed_certification.py", "stage_a/tracker/typed_program_runtime.py", "tests/trk_stage_a/test_r56_typed_certification.py", "tests/trk_stage_a/test_r56_typed_program_runtime.py"],
"B11": ["stage_a/tracker/status_decoder.py", "stage_a/tracker/sim_publication_path.py",
        "tests/trk_stage_a/test_r36_status_decoder.py", "tests/trk_stage_a/test_r37_sim_publication_path.py",
        "tests/trk_stage_a/mutation_sweep_r62_exact_widths.py", "tests/trk_stage_a/mutation_sweep_r64_hash_equality.py"],
"B14": ["tests/trk_stage_a/test_r64_hash_equality.py", "tests/trk_stage_a/test_r65_recovery_callbacks.py", "tests/trk_stage_a/mutation_sweep_r64_hash_equality.py", "stage_a/tracker/composition.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/source_inputs.py", "stage_a/tracker/reverification.py", "stage_a/tracker/pipeline.py", "stage_a/tracker/row_maintenance.py", "stage_a/tracker/stored_scope.py", "stage_a/tracker/reverify_scheduler.py", "stage_a/core/tracker_core.py", "tests/trk_stage_a/test_r57_amend8_b14_writers.py", "tests/trk_stage_a/sweep_harness.py", "tests/trk_stage_a/mutation_sweep_r57_amend8.py", "tests/trk_stage_a/test_r57_amend5_b14.py", "tests/trk_stage_a/test_r57_amend6_b14_health.py", "tests/trk_stage_a/test_r57_amend7_b14_commit.py", "tests/trk_stage_a/test_r53_row_l2_maintenance.py", "tests/trk_stage_a/test_r57_amend9_b14_population.py", "tests/trk_stage_a/mutation_sweep_r57_amend9.py", "tests/trk_stage_a/test_r57_amend10_b14_renewal.py", "tests/trk_stage_a/test_r57_amend10_sweep_harness.py", "tests/trk_stage_a/mutation_sweep_r57_amend10.py", "stage_a/tracker/l2_scope.py", "stage_a/tracker/row_publication.py", "stage_a/tracker/sim_publication_path.py", "tests/trk_stage_a/test_r57_amend11_b14_owner_publication.py", "tests/trk_stage_a/test_r57_amend11_b14_renewal.py", "tests/trk_stage_a/test_r57_amend11_sweep_harness.py", "tests/trk_stage_a/mutation_sweep_r57_amend11.py", "stage_a/tracker/stored_scope.py", "tests/trk_stage_a/test_r57_amend12_b14_scope_growth.py", "tests/trk_stage_a/test_r57_amend12_b14_provenance.py", "tests/trk_stage_a/mutation_sweep_r57_amend12.py", "tests/trk_stage_a/test_r57_amend13_b14_unprovable_acceptance.py", "tests/trk_stage_a/test_r57_amend13_b14_coherence_and_interleaving.py", "tests/trk_stage_a/mutation_sweep_r57_amend13.py"],
"B05": ["stage_a/core/tracker_core.py", "stage_a/tracker/epoch_reresolution.py"],
"B10": ["stage_a/tracker/composition.py"],
"B22": ["stage_a/core/tracker_core.py"],
"D2": ["stage_a/security/principals.py", "tests/trk_stage_a/test_r10_replica_roles.py"],
"D4": ["stage_a/tracker/verification/independent_encoding.py", "stage_a/tracker/verification/independent_hashing.py", "stage_a/tracker/verification/independent_traversal.py"],
"D5": ["tests/provider_conformance/README.md"],
"D8": ["stage_a/composer/request_classification.py", "stage_a/tracker/request_classification_source.py", "tests/trk_stage_a/test_r57_classification_source_port.py"],
"D9": ["tests/trk_stage_a/test_dependency_direction.py"],
"D13": ["stage_a/gateway/durable_final_store.py"],
"B18": ["stage_a/core/tracker_core.py"],
"D12'": ["stage_a/gateway/v038.py", "tests/trk_stage_a/test_r56_step1_rev1_five_decisions.py", "tests/trk_stage_a/test_r56_step1_batch103_admission_basis.py", "tests/trk_stage_a/test_r56_step1_batch104_old_layout_and_legacy_routes.py"],
"B21": ["stage_a/gateway/response_issue.py", "stage_a/gateway/contracts.py", "stage_a/gateway/exact_content.py", "stage_a/gateway/v038.py", "stage_a/gateway/durable_final_store.py", "stage_a/gateway/binding_registry.py", "stage_a/ml/augmented_desk.py", "tests/trk_stage_a/test_r56_response_issue.py", "tests/trk_stage_a/test_r50_h1_augmented.py", "tests/trk_stage_a/test_r59_replay_race.py", "tests/trk_stage_a/mutation_sweep_r59_replay_and_exact.py", "stage_a/gateway/consumer_request.py", "stage_a/gateway/request_basis.py", "stage_a/gateway/resolver_policy.py", "stage_a/fw/outcome_desk.py", "tests/trk_stage_a/test_r60_request_correlation.py", "tests/trk_stage_a/mutation_sweep_r60_correlation.py"],
"D14": ["stage_a/tracker/registry_semantics.py", "stage_a/context/news_hub_v2.py", "tests/trk_stage_a/test_r44_d14_boundary.py"],
"TR-06": ["tests/trk_stage_a/test_r57_tr06_lineage_recheck_review.py", "tests/trk_stage_a/mutation_sweep_r57_tr06.py", "stage_a/tracker/pipeline.py"],
"TR-13": ["stage_a/fw/outcome_desk.py", "stage_a/gateway/outcome_series.py", "stage_a/gateway/binding_registry.py", "stage_a/gateway/exact_content.py", "stage_a/gateway/contracts.py", "stage_a/gateway/v038.py", "stage_a/gateway/durable_final_store.py", "stage_a/ml/augmented_desk.py", "tests/trk_stage_a/test_r59_replay_race.py", "tests/trk_stage_a/test_r28_h3.py", "tests/trk_stage_a/test_r55_h1_binding_immutable.py",
          "tests/trk_stage_a/test_r58_exact_content_pins.py", "tests/trk_stage_a/test_r58_exact_content_adjacent_readbacks.py", "tests/trk_stage_a/mutation_sweep_r58_exact_content.py"],
"A07-2": ["docs/a07/A07_R44_R06_V240_RECORD.md", "docs/a07/A07_R48_R06_DEPENDENCIES_SEMANTIC_READ.md", "tools/r57_r06_pa_edit.py", "tests/trk_stage_a/test_r57_r06_pa_edit.py"],
})
# Request ownership and restart checks span the issue path and FW window use.
# The ML p337 comparison is adjacent evidence only, not a production binding.
EXTRA_PATHS["B21"].extend([
    "tests/trk_stage_a/test_r56_consumer_request.py",
    "tests/trk_stage_a/test_r56_durable_issue.py",
    "tests/trk_stage_a/test_r56_step1_package_policy.py",
    "tests/trk_stage_a/test_r56_step1_batch105_g1_g4_request_basis.py",
    "tests/trk_stage_a/test_r56_step1_batch106_g4_aggregate_issue.py",
    "tests/trk_stage_a/test_r59_manager_correlation.py",
    "tests/trk_stage_a/test_r61_review_of_413.py",
    "tests/trk_stage_a/mutation_sweep_r61_review_413.py", "tests/trk_stage_a/test_r62_remaining_by_owner.py",
])
EXTRA_PATHS["TR-13"].extend([
    "stage_a/gateway/consumer_request.py",
    "tests/trk_stage_a/test_r59_manager_correlation.py",
])
EXTRA_PATHS.setdefault("TR-14", []).extend([
    "stage_a/ml/tracker_ml_contract.py",
    "tests/trk_stage_a/test_r53_tracker_ml_contract.py",
    "tests/trk_stage_a/test_r59_manager_correlation.py",
])
EXTRA_PATHS.setdefault("TR-04", []).extend(["stage_a/tracker/typed_manifest_store.py", "stage_a/tracker/materialization/row_store.py", "tests/trk_stage_a/test_r66_typed_manifest_snapshot.py", "tests/trk_stage_a/test_r66_row_store_snapshot.py", "tests/trk_stage_a/mutation_sweep_r66_snapshots.py"])
EXTRA_PATHS.setdefault("TR-08", []).extend(["tests/trk_stage_a/test_r66_b0_profile_single_read.py", "tests/trk_stage_a/test_r56_b0_profile_seam.py"])
EXTRA_PATHS.setdefault("TR-11", []).extend(["stage_a/ops/read_model.py", "stage_a/currentness.py", "tests/trk_stage_a/test_r67_read_model_exact_types.py", "tests/trk_stage_a/test_r67_currentness_exact_types.py", "tests/trk_stage_a/test_r56_read_model_basis.py"])      # R67: projection gate and as-of resolution exact-type repairs
EXTRA_PATHS.setdefault("TR-04", []).extend(["tests/trk_stage_a/test_r74_runtime_repairs.py", "tests/trk_stage_a/test_r75_upgrade_compat.py"])       # R74: exact pending-row claim readback
EXTRA_PATHS.setdefault("TR-11", []).append("tests/trk_stage_a/test_r74_runtime_repairs.py")       # R74: read-model detach and catch-up invalidation
EXTRA_PATHS.setdefault("B14", []).extend(["stage_a/tracker/row_acceptance.py", "stage_a/tracker/verification/row_step_verifier.py", "stage_a/tracker/typed_profile.py", "tests/trk_stage_a/test_r74_runtime_repairs.py", "tests/trk_stage_a/test_r75_upgrade_compat.py", "tests/trk_stage_a/test_r76_upgrade_timing.py", "tests/trk_stage_a/test_r78_c1_ordering_controls.py", "tests/trk_stage_a/test_r79_c1_interruption_controls.py"])      # R74/R75/R76 (timing): stored-row evidence binding and single typed expression
EXTRA_PATHS.setdefault("B01", []).extend(["tests/trk_stage_a/test_r80_s0_observation_composition.py", "tests/trk_stage_a/test_r80_s3_rehearsal.py"])      # R80: S0 isolated synthetic composition and S3 raw-to-both-receipts rehearsal (synthetic; not real-caller proof)
EXTRA_PATHS.setdefault("B14", []).append("tests/trk_stage_a/test_r80_c1_strict_settlement_controls.py")      # R80: C1 design-only strict-settlement controls
EXTRA_PATHS.setdefault("B03", []).append("tests/trk_stage_a/test_r80_s2_section27_and_cadence.py")      # R80: S2 s27 classification and cadence examples (synthetic)
EXTRA_PATHS.setdefault("TR-05", []).extend(["stage_a/composer/build_gate.py", "stage_a/tracker/quant_intake_adapter.py", "tests/trk_stage_a/test_r81_request_pin.py"])      # R81: pinned request schema version and BUILD_BOUND fields
EXTRA_PATHS.setdefault("TR-09", []).extend(["stage_a/tracker/typed_program_runtime.py", "tests/trk_stage_a/test_r81_typed_program_echo.py"])      # R81: exact echoed program identity, golden corpus evidence
EXTRA_PATHS.setdefault("B01", []).extend(["stage_a/tracker/sim_value_chain.py", "stage_a/candidate_s3a/sim_chain.py", "tests/trk_stage_a/test_r81_value_chain.py", "tests/trk_stage_a/test_r81_value_chain_controls.py", "tests/trk_stage_a/test_r81_joint_aba.py", "tests/trk_stage_a/test_r81_saved_journal_reopen.py"])      # R81: executable SIM value chain
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r81_c1_reference_model.py", "tests/trk_stage_a/test_r81_saved_journal_reopen.py"])      # R81: C1 design-only reference model and saved-image reopen
EXTRA_PATHS.setdefault("B11", []).append("tests/trk_stage_a/test_r81_fw_ml_matrix.py")      # R81: FW/ML matrix
EXTRA_PATHS.setdefault("B12", []).append("tests/trk_stage_a/test_r81_fw_ml_matrix.py")
EXTRA_PATHS.setdefault("B13", []).append("tests/trk_stage_a/test_r81_fw_ml_matrix.py")
# R82: sealed-member binding, rights/history, strict pins, joint authority, golden freeze, structure/intent, recording policy, C1 model, full reopen (synthetic; not real-caller proof)
EXTRA_PATHS.setdefault("B01", []).extend(["stage_a/tracker/sim_value_chain.py", "stage_a/candidate_s3a/sim_chain.py", "tests/trk_stage_a/test_r82_sealed_binding.py", "tests/trk_stage_a/test_r82_full_reopen.py"])
EXTRA_PATHS.setdefault("B02", []).append("tests/trk_stage_a/test_r82_sealed_binding.py")
EXTRA_PATHS.setdefault("B03", []).append("tests/trk_stage_a/test_r82_recording_policy.py")
EXTRA_PATHS.setdefault("B04", []).extend(["stage_a/tracker/quant_intake_adapter.py", "stage_a/composer/build_gate.py", "tests/trk_stage_a/test_r82_request_integrity.py"])
EXTRA_PATHS.setdefault("B11", []).append("tests/trk_stage_a/test_r82_joint_authority.py")
EXTRA_PATHS.setdefault("B12", []).extend(["stage_a/candidate_s3a/structure.py", "tests/trk_stage_a/test_r82_structure_intent.py"])
EXTRA_PATHS.setdefault("B13", []).extend(["stage_a/tracker/typed_program_runtime.py", "tests/trk_stage_a/test_r82_golden_freeze.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["stage_a/coordination/object_store_journal.py", "tests/trk_stage_a/test_r82_c1_model.py"])
# R83: supplied-witness restore, typed persisted formats, strict route/pins, coherent basis, typed projections, subexpression structure, recording rehearsal, C1 pre-use proof, receipt verifier (synthetic; not real-caller proof)
EXTRA_PATHS.setdefault("B14", []).extend(["stage_a/candidate_s3a/sim_restore.py", "stage_a/gateway/durable_final_store.py", "tests/trk_stage_a/test_r83_restore.py", "tests/trk_stage_a/test_r83_persisted_format.py"])
EXTRA_PATHS.setdefault("B15", []).append("tests/trk_stage_a/test_r83_restore.py")
EXTRA_PATHS.setdefault("B01", []).extend(["stage_a/candidate_s3a/sim_route.py", "tests/trk_stage_a/test_r83_strict_route.py"])
EXTRA_PATHS.setdefault("B02", []).append("tests/trk_stage_a/test_r83_pins_basis.py")
EXTRA_PATHS.setdefault("B03", []).extend(["stage_a/candidate_s3a/sim_recording.py", "tests/trk_stage_a/test_r83_recording_policy.py"])
EXTRA_PATHS.setdefault("B04", []).extend(["stage_a/tracker/typed_certification.py", "tests/trk_stage_a/test_r83_typed_projection.py"])
EXTRA_PATHS.setdefault("B12", []).append("tests/trk_stage_a/test_r83_structure_subexpr.py")
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r83_c1_preuse.py")
EXTRA_PATHS.setdefault("B18", []).extend(["tools/r70_candidate_receipt.py", "tests/trk_stage_a/test_r83_candidate_receipt_verifier.py", "tests/trk_stage_a/test_r83_independent_sample.py"])
# R84: fresh-effect basis proof and exact legs, immutable minted restore + orchestration, FW->ML adapter, recording exactness, exact-container shapes + golden assurance, strict receipt verifier (synthetic; not real-caller proof)
EXTRA_PATHS.setdefault("B01", []).extend(["stage_a/candidate_s3a/sim_fw_ml.py", "tests/trk_stage_a/test_r84_route_effects.py", "tests/trk_stage_a/test_r84_fw_ml_bridge.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["stage_a/candidate_s3a/sim_open.py", "tests/trk_stage_a/test_r84_restore_open.py"])
EXTRA_PATHS.setdefault("B03", []).append("tests/trk_stage_a/test_r84_recording_strict.py")
EXTRA_PATHS.setdefault("B13", []).extend(["stage_a/candidate_s3a/sim_golden.py", "stage_a/composer/expression/sqe_opset.py", "stage_a/composer/expression/typed_shapes.py", "tests/trk_stage_a/test_r84_typed_assurance.py"])
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r84_c1_proof_fence.py")
EXTRA_PATHS.setdefault("B18", []).append("tests/trk_stage_a/test_r84_receipt_strict.py")
# R85: operation intent enforced inside the Gateway writer + durable receipts/replay, strict reopen + head verification, recording route identity/durable-first, freeze-once calculation assurance + 14-case VEC, FW->ML ownership (persisted issuance), SimRoot state root, C1 recompute model, strict receipt shapes (synthetic; not real-caller proof)
EXTRA_PATHS.setdefault("B01", []).extend(["stage_a/candidate_s3a/sim_intent.py", "stage_a/candidate_s3a/sim_route.py", "tests/trk_stage_a/test_r85_route_intent.py", "tests/trk_stage_a/test_r85_receipts_replay.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["stage_a/candidate_s3a/sim_root.py", "stage_a/candidate_s3a/sim_restore.py", "tests/trk_stage_a/test_r85_strict_open.py", "tests/trk_stage_a/test_r85_root.py"])
EXTRA_PATHS.setdefault("B03", []).append("tests/trk_stage_a/test_r85_recording_race.py")
EXTRA_PATHS.setdefault("B13", []).extend(["tests/trk_stage_a/test_r85_calc_evidence.py", "stage_a/tracker/typed_certification.py"])
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r85_c1_recompute.py")
EXTRA_PATHS.setdefault("B18", []).append("tests/trk_stage_a/test_r85_receipt_shapes.py")
# R86: ONE non-test opt-in SIM feed assembly (`sim_feed.py`, `sim_assembly.py`, vendored synthetic `sim_fixtures/`) over SEVEN store roles with a cold restart in a fresh process; the write interval serialized under the authority coordinator (conditional commit gate in the final stores); recording claims-first with digest-bound derived records; FW->ML refs derived from the actual FW binding; six literal VEC cases + setting-independent integer identity; C1 model run against a real Core (synthetic; not real-caller proof)
EXTRA_PATHS.setdefault("B01", []).extend(["stage_a/candidate_s3a/sim_feed.py", "stage_a/candidate_s3a/sim_assembly.py", "stage_a/gateway/durable_final_store.py", "stage_a/gateway/v038.py", "tests/trk_stage_a/test_r86_write_interval.py", "tests/trk_stage_a/test_r86_fw_ml_join.py"])
EXTRA_PATHS.setdefault("B14", []).append("tests/trk_stage_a/test_r86_feed.py")
EXTRA_PATHS.setdefault("B03", []).append("tests/trk_stage_a/test_r86_recording_integrity.py")
EXTRA_PATHS.setdefault("B13", []).extend(["stage_a/tracker/typed_program_runtime.py", "tests/trk_stage_a/test_r86_calc_controls.py"])
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r86_c1_real_core.py")
# R87: durable authority + restore factory + journal chain + pure read/resume + connected FW->ML consume + C1 four-route controls (SIM, opt-in; no runtime adoption)
EXTRA_PATHS.setdefault("B01", []).extend(["stage_a/candidate_s3a/sim_authority.py", "stage_a/candidate_s3a/sim_restore.py", "tests/trk_stage_a/test_r87_restore_factory.py", "tests/trk_stage_a/test_r87_journal_chain.py", "tests/trk_stage_a/test_r87_authority.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r87_feed_resume.py", "tests/trk_stage_a/test_r87_fw_ml_connected.py", "tests/trk_stage_a/test_r87_feed_matrix.py"])
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r87_c1_four_routes.py")
# R88: effect-instant authority, chained CLI resume, cross-store seals, explicit SIM config + recording-time binding, calc corpus24, FW/ML types and causal timing, C1 obligation model (SIM, opt-in; no runtime adoption)
EXTRA_PATHS.setdefault("B01", []).extend(["tests/trk_stage_a/test_r88_effect_authority.py", "tests/trk_stage_a/test_r88_cli_chain.py"])
EXTRA_PATHS.setdefault("B13", []).append("tests/trk_stage_a/test_r88_calc_corpus24.py")
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r88_fw_ml_types_causal.py", "tests/trk_stage_a/test_r88_cross_store.py", "tests/trk_stage_a/test_r88_feed_matrix.py"])
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r88_c1_obligation.py")
EXTRA_PATHS.setdefault("B01", []).extend(["tests/trk_stage_a/test_r89_shared_authority.py", "tests/trk_stage_a/test_r89_approvals.py", "tests/trk_stage_a/test_r89_pre_seal.py", "tests/trk_stage_a/test_r89_cli_race.py"])
EXTRA_PATHS.setdefault("B13", []).append("tests/trk_stage_a/test_r89_corpus_run_binding.py")
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r89_fw_ml_forecast_time.py", "tests/trk_stage_a/test_r89_feed_matrix.py"])
EXTRA_PATHS.setdefault("B01", []).extend(["tests/trk_stage_a/test_r90_cli_processes.py", "tests/trk_stage_a/test_r90_report_recovery.py", "tests/trk_stage_a/test_r90_matrix.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r90_ml_composition.py"])
EXTRA_PATHS.setdefault("B01", []).extend(["tests/trk_stage_a/test_r91_cli_record.py", "tests/trk_stage_a/test_r91_approvals_authority.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r91_adoption.py", "tests/trk_stage_a/test_r91_effects.py", "tests/trk_stage_a/test_r91_learned.py"])
EXTRA_PATHS.setdefault("B13", []).extend(["tests/trk_stage_a/test_r91_arithmetic.py", "stage_a/candidate_s3a/sim_incremental.py"])
GLOBS = {  # rows whose queue pointer is a directory or name glob; expanded at HEAD
"TR-01": ["stage_a/composer/expression/"], "TR-08": ["stage_a/health/"], "TR-11": ["stage_a/coordination/", "stage_a/storage/e05_", "stage_a/ops/separated_"],
}
NOTES = {
"TR-10": "gateway/dependency_resolution.py is named by the queue as an ABSENT filename that is already mapped; it is intentionally not a pointer and is listed under unresolved_symbol_files.",
"D12": "The queue records only 'code follows' and no pointer; FINISH-TRACE records VERIFIED_AT_SCOPE with no residual. No code pointer is verified here (UNPOINTED); not a gate clearance.",
"B04": "CORRECTS the previous map (it said documented-only and pointed at test_pipeline): FINISH-TRACE FIXED_THIS_PASS - provenance field gate in quant_intake_adapter.admit (names only) with test_r57_b04_admission_battery; the normative battery approval is separately held.",
"B08": "CORRECTS the previous map: tracker/duplicate_advisory.py exact definition-hash grouping, authoritative=False, no production caller, test_r57_d16_b08; semantic similarity is NOT_IMPLEMENTED_ADVISORY_ONLY. The mandatory pre-creation exact-identity query is separate and exists in pipeline._register_baseline.",
"D16": "CORRECTS the previous map (it showed no tests): gateway/settlement_certification.py, SettlementPolicy.certified, Gateway._establish_original_basis, tests test_r57_d16_gateway_certified (FINISH-TRACE cites 47) and test_r57_d16_b08; fixture values only; measured values held.",
"TR-06": "CORRECTS the previous map: request_classification_source.py and test_r57_classification_source_port; the supplied source is a bounded PORT, unqualified, outcome SUPPLIED_CLASSIFICATION_SOURCE_NOT_QUALIFIED, not an acceptance; with no source the route stays CLASSIFICATION_UNRESOLVED_HELD.",
"D12'": "Two things kept apart: (1) the reason-to-status rule (unknown reasons REJECTED_FAIL_CLOSED, late admission REQUEST_AFTER_CUTOFF) is decided, implemented and accepted in Step 1 d4e845e2 and is not reopened; (2) the governed new-request trigger is genuinely undefined in the reviewed sources and the code creates no new request on its own.",
"D11": "Queue CSV columns for D11 are displaced (FW_PACKAGE/ML_PACKAGE/NEUTRAL_GOVERNED_PACKAGE spread across code/test/owner columns); not propagated. Row reconstructed from v038.py and the named tests; FINISH-TRACE cites only 'PACKAGE_CLASS FW_PACKAGE'.",
"D1": "Install point recorded by the Manager (PR408 comment 7511452954, a Manager claim); production default refuses (_governed_construction_authority is always False); admission held.",
"D10": "PARTIAL: ports and synthetic doubles only; no production invoker; liveness blocked, not solved; no takeover rule invented.",
"TR-14": "Same residual as D10: slots supplied, ShadowPublisher not invoked by any governed caller.",
}

# 13 Dec 2026: rows whose caller class was HAND-INSPECTED (symbol and call-site reading, not the screen alone). Classes: RUNTIME_ENTRY_CALL_SITE (a call site in code reachable from the owning entry; the entry
# itself is bound in production NOWHERE, see PRODUCTION_BINDING), INJECTED_UNBOUND (a port/parameter/opt-in constructor exists and no non-test code binds it), ISOLATED_SYNTHETIC (only tests call it),
# DISCONNECTED (call sites only in modules the entry cannot reach), DOCUMENTARY, NO_EVIDENCE. Each text states the evidence; older R54 callsite readings are reused with their date.
INSPECTED_13DEC = {
 "B04": ("RUNTIME_ENTRY_CALL_SITE", "admit() is called unconditionally in TrackerPipeline._admission_of (pipeline.py:173; 13 Dec read). The optional conformance_source port has no non-test binder. Normative battery approval held."),
 "D8": ("INJECTED_UNBOUND", "request_classification_source is reached only when a classification_source port is supplied to TrackerPipeline (no non-test binder, 13 Dec grep) and then only on the supplied no-quant route; composer/request_classification.route_from_adapter has no non-test caller (R54 reading, still true at 13 Dec). Selector predicate (D-9) held; DIRECT_TRACKER_FEATURE has no producer."),
 "TR-06": ("INJECTED_UNBOUND", "The first lineage read and the lineage conflict reject are unconditional in TrackerPipeline.run for an adapter NO_QUANT classification (runtime call site); the supplied-source branch and its recheck exist only when classification_source is bound (no non-test binder). Tests: test_r57_classification_source_port, test_r57_tr06_lineage_recheck_review (dated receipt column)."),
 "B08": ("ISOLATED_SYNTHETIC", "tracker/duplicate_advisory has no non-test caller; it is advisory (authoritative=False) and exact definition-hash grouping only. The mandatory pre-creation exact-identity query is separate and exists in TrackerPipeline._register_baseline (pipeline.py:373). Detector policy home held."),
 "D16": ("INJECTED_UNBOUND", "settlement_certification is reached only through SettlementPolicy.certified(), an opt-in classmethod with NO non-test caller (13 Dec grep of stage_a/tools for '.certified(' finds only a docstring), and SimulatedGateway is never constructed outside tests. A plain SettlementPolicy keeps accepted Step 1 behaviour. check_settlement has no production caller (R56/R54 reading). Certifier, delay and measured values held."),
 "D10": ("ISOLATED_SYNTHETIC", "QUEUE row D10 (ML shadow publication and lifecycle status; NOT decision D-10, the Registry lifecycle-edge list). ml/shadow_publication has no importer outside tests (13 Dec grep: ShadowPublisher is named only in its own module, tools and docs). The status owning emitter is reached only through the status_emitter= parameter of Composition.accept_and_publish (R54 reading) and lifecycle through the lifecycle= parameter: INJECTED_UNBOUND. Resolver home, schedule, event identity and provider held."),
 "TR-14": ("ISOLATED_SYNTHETIC", "14 Dec follow-up to the 13 Dec screen. With a supplied feature view, ml/consumer_path._view_blockers calls tracker_ml_contract.evaluate. No entry path to the consumer was found. Shadow publication imports shadow_ledger. Source and vintage readback, shadow association, reverse-H1 mapping, schedule and prediction-event identity held."),
 "B23": ("ISOLATED_SYNTHETIC", "The 13 Dec screen found no governed caller for shadow publication. The shadow_ledger import does not establish one. Grants, principals, ledger instances and schedule held."),
 "B11": ("INJECTED_UNBOUND", "lifecycle_framework and the status emitter are reached only through the lifecycle= and status_emitter= PARAMETERS of Composition.accept_and_publish (R54 reading; 13 Dec screen: no non-test reference). The edge matrix is unadopted; decision D-10 (Registry function) is the edge list. Not queue row D10."),
 "D3": ("ISOLATED_SYNTHETIC", "candidate_code_tables has no production importer by design (R54/R56 reading; 13 Dec screen: referenced, not called, by tracker/candidate_status). Numeric tables and grammar held (D-3/D-7)."),
 "TR-12": ("ISOLATED_SYNTHETIC", "event_context_store has no owning caller; its ports are caller-supplied and held by D13 (R54 reading; 13 Dec screen: referenced, not called, by news_hub_v2)."),
 "D2": ("ISOLATED_SYNTHETIC", "security/principals has no non-test reference (13 Dec screen). Appointment of the principal set is an Owner act."),
 "D1": ("INJECTED_UNBOUND", "construction_binding is a prepared wrapper whose `installed` is always False; the production default of the governed construction authority refuses (13 Dec read of the module header and tracker_component/__init__). Principal and source admission held."),
 "TR-13": ("INJECTED_UNBOUND", "13 Dec symbol trace: OutcomeSeriesDesk.register_h1 (-> TypedH1.correlation -> ConsumerBindingRecord) and OutcomeSeriesDesk.request have NO non-test caller of those names; TypedH1 is constructed by no non-test code; the only non-test construction of the desk is Composition.outcome_desk() (tracker/composition.py:443) with the gateway alone, so its currentness, ledgers and issuer ports are bound nowhere, and Composition is itself never constructed by non-test code. H3 evaluation (gateway/outcome_series.evaluate) is reached only through that desk. R58 (13 Dec): ONE exact content rule now governs the H1/H2 pin, replay, readback, TypedH1 equality/hash, FinalBindingRegistry payload, desk pin check and the issued-package readback (tests test_r58_*). R59 (14 Dec): the rule also round-trips the WRAPPED pin before any effect, and the pin is compared inside the serialized replay (tests test_r59_replay_race). Held: CBID issuer, H1/H3 field instances, D13 byte codec."),
 "B21": ("INJECTED_UNBOUND", "14 Dec symbol trace and read: ResponseIssuer (gateway/response_issue.py), SimulatedGateway (gateway/contracts.py) and AugmentedDesk (ml/augmented_desk.py) are constructed by NO non-test code. OutcomeSeriesDesk and the ML consumer path accept the issuer as an optional port that no non-test code supplies, so the issued-package readback runs only in tests (static evidence, not an invocation claim). R59 (14 Dec): the pinned-parameter comparison is made inside the final store's serialized replay (v038/durable_final_store resolve), the wrapped pin must round-trip before any effect (gateway/exact_content), ResponseIssuer.issue compares exact key types/values on retry, AugmentedDesk.associate checks the Gateway's pinned H1 and the registry before association and replay. Held: CBID issuer, H1/H3 field instances, D13 byte codec, the real Gateway provider. R60 (14 Dec, Manager Page sequence157): ManifestRegistry.register refuses a bound child as a direct manifest (CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST; bind_sub already refused the reverse); ResponseIssuer owns ids across the cache, the registry binding and EVERY durable issue/package record (_owners/_check_ownership) before issue, recovery and readback, under one per-store lock (single-process serialization only; no cross-process atomicity is claimed); an unreadable membership source is RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD, never an absence."),
 "A07-1": ("OUT_OF_GRAPH_ONLY", "tools/a07_r47_member_reconcile.py is an out-of-graph reconciliation tool with tests/trk_stage_a/test_r47_member_reconcile.py; no Tracker runtime caller by design. Per-qualifier confirmation against D22/D24/D26 is a Manager/ML-source-owner act."),
 "A07-2": ("DOCUMENTARY_PLUS_CANDIDATE_TOOL", "Two documents plus the existing proposal-only candidate tools/r57_r06_pa_edit.py with tests/trk_stage_a/test_r57_r06_pa_edit.py. LIMITS: the real-bytes test runs only when R06_ORIGINAL and R06_CASES point at the original V240 files (the single hosted skip); no original file was searched for or supplied; the tool incorporates nothing, edits no Drive object and appoints no one. Governed R06 reconciliation and readback are Manager acts."),
}
PRODUCTION_BINDING = "13 Dec: non-test code constructs TrackerPipeline once (ops/separated_handlers.py, simulation=True, no optional port, drives _accept only) and never constructs Composition. So every ENTRY_REACHABLE_CALL_SITE is a static call site under an entry that production does not bind; none is proof of runtime invocation."

AUTO_CLASS = {"ENTRY_REACHABLE_CALL_SITE": "RUNTIME_ENTRY_CALL_SITE", "PARTIAL_ENTRY_REACHABLE_CALL_SITE": "RUNTIME_ENTRY_CALL_SITE_PARTIAL", "CALLED_ONLY_FROM_UNREACHED_MODULES": "CALLED_ONLY_FROM_UNREACHED_MODULES",
              "REFERENCED_NOT_CALLED_NOT_PROVEN_DISCONNECTED": "REFERENCED_NOT_CALLED_NOT_PROVEN_DISCONNECTED", "NO_NON_TEST_GRAPH_REFERENCE": "NO_NON_TEST_MODULE_REFERENCE", "NO_EVIDENCE": "NO_EVIDENCE", "OUT_OF_GRAPH_ONLY": "OUT_OF_GRAPH_ONLY", "DOCUMENTARY_ONLY": "DOCUMENTARY"}
WIRING_NOTE = {"RUNTIME_ENTRY_CALL_SITE": "a static call site under an entry that production does not bind (PRODUCTION_BINDING)", "RUNTIME_ENTRY_CALL_SITE_PARTIAL": "some modules have a static call site under an unbound entry; the others have none",
               "CALLED_ONLY_FROM_UNREACHED_MODULES": "name-matched call sites exist only in modules the entries cannot reach (static; not proof of runtime absence)",
               "REFERENCED_NOT_CALLED_NOT_PROVEN_DISCONNECTED": "the module is only imported or referenced by other non-test modules; a call through an instance, a parameter or a string dispatch is invisible to this screen, so DISCONNECTED is NOT claimed (see symbol_trace_13dec)",
               "NO_NON_TEST_MODULE_REFERENCE": "no non-test module imports or references it (module level); exercised by tests only",
               "NAMED_SYMBOLS_NO_NON_TEST_CALLER": "every symbol the row names has NO call of that name in any non-test file (firm negative for direct static calls; reflection or dynamic dispatch would be invisible)",
               "ISOLATED_SYNTHETIC": "exercised by tests only", "INJECTED_UNBOUND": "a port/opt-in constructor exists and no non-test code binds it", "DISCONNECTED": "call sites only in modules the entries cannot reach",
               "NO_EVIDENCE": "no code pointer exists, so there is nothing to wire", "OUT_OF_GRAPH_ONLY": "a tool outside the runtime graph", "DOCUMENTARY": "documents only",
               "DOCUMENTARY_PLUS_CANDIDATE_TOOL": "documents plus an out-of-graph proposal-only candidate tool; no Tracker runtime caller by design; the real-bytes test needs the original V240 files (not supplied)"}

ENTRY_MODULES = ("stage_a.tracker.pipeline", "stage_a.tracker.composition")
def screen(files, root=ROOT):
    """13 Dec reconciliation (amended): a deterministic STATIC symbol/caller screen over stage_a (AST; nothing is executed). It answers only where a name from a module is CALLED or REFERENCED in other
    non-test stage_a code, and whether that other module is reachable by imports from the owning entry modules. A call site is not an invocation, an import is not a call, and a runtime-composed
    caller is invisible to it. Returns (reached, module_of_path, kind_of_module, callers_of_module)."""
    import ast
    mods = {f[:-3].replace("/", "."): f for f in files if f.startswith(("stage_a/", "tracker_component/")) and f.endswith(".py")}
    mods = {(m[:-9] if m.endswith(".__init__") else m): f for m, f in mods.items()}
    tree = {m: ast.parse((pathlib.Path(root) / f).read_text()) for m, f in mods.items()}
    def binds(m):
        f = mods[m]; pkg = m if f.endswith("__init__.py") else m.rsplit(".", 1)[0]; out = {}
        for n in ast.walk(tree[m]):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in mods: out.setdefault(a.name, set()).add(a.asname or a.name)
            elif isinstance(n, ast.ImportFrom):
                base = pkg.split("."); base = base[:len(base) - (n.level - 1)] if n.level else []
                mod = ".".join(base + ([n.module] if n.module else [])) if n.level else (n.module or "")
                for a in n.names:
                    full = mod + "." + a.name
                    if full in mods: out.setdefault(full, set()).add(a.asname or a.name)
                    elif mod in mods: out.setdefault(mod, set()).add(a.asname or a.name)
        return out
    G = {m: binds(m) for m in mods}
    reached = set(ENTRY_MODULES); st = list(reached)
    while st:
        for y in G.get(st.pop(), ()):
            if y not in reached: reached.add(y); st.append(y)
    called, refd = collections.defaultdict(set), collections.defaultdict(set)      # module -> callers
    for N in mods:
        for M, names in G[N].items():
            if M == N: continue
            c = r = False
            for n in ast.walk(tree[N]):
                if isinstance(n, ast.Call):
                    f = n.func
                    if (isinstance(f, ast.Name) and f.id in names) or (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in names): c = True
                if isinstance(n, ast.Name) and n.id in names: r = True
            if c: called[M].add(N)
            elif r: refd[M].add(N)
    kind = {}
    for M in mods:
        if M in ENTRY_MODULES: kind[M] = ("IS_OWNING_ENTRY", [])
        elif any(n in reached for n in called[M]): kind[M] = ("ENTRY_REACHABLE_CALL_SITE", sorted(n for n in called[M] if n in reached))
        elif called[M]: kind[M] = ("NON_REACHED_CALL_SITE", sorted(called[M]))
        elif refd[M]: kind[M] = ("REFERENCED_NOT_CALLED", sorted(refd[M]))
        else: kind[M] = ("NO_NON_TEST_GRAPH_REFERENCE", [])
    return reached, {f: m for m, f in mods.items()}, kind

def row_screen(code_paths, unresolved, reached, mod_of, kind):
    """Row-level typing with NO vacuous success: every input path is typed into exactly one of GRAPH_MODULE, OUT_OF_GRAPH_TOOL (a .py outside stage_a), DOCUMENT (a non-.py file) or UNRESOLVED
    (a named symbol file that resolves to no path). The stage_a verdict is computed ONLY over the stage_a modules, and an empty stage_a set is NO_GRAPH_MODULE, never REACHED."""
    st = [p for p in code_paths if p in mod_of]; tool = [p for p in code_paths if p.endswith(".py") and p not in mod_of]; doc = [p for p in code_paths if not p.endswith(".py")]
    unres = [u for u in unresolved if u]
    kinds = sorted({t for t, f in ((("GRAPH_MODULE"), st), ("OUT_OF_GRAPH_TOOL", tool), ("DOCUMENT", doc), ("UNRESOLVED", unres)) if f for t in [t]})
    path_kind = "+".join(kinds) if kinds else "NO_PATH"
    if not st: reach = "NO_GRAPH_MODULE"
    else:
        r = [mod_of[p] in reached for p in st]
        reach = "REACHED" if all(r) else "NOT_REACHED" if not any(r) else "PARTIAL"
    mk = {}
    for p in st: mk.setdefault(kind[mod_of[p]][0], []).append(mod_of[p].replace("stage_a.", ""))
    detail = "; ".join("%s: %s" % (k, ",".join(v)) for k, v in sorted(mk.items())) or "-"
    if not st:
        cls = {"NO_PATH": "NO_EVIDENCE"}.get(path_kind) or ("DOCUMENTARY_ONLY" if kinds == ["DOCUMENT"] else "OUT_OF_GRAPH_ONLY" if kinds == ["OUT_OF_GRAPH_TOOL"] else "MIXED_NO_GRAPH_MODULE:" + path_kind)
    else:
        good = {"IS_OWNING_ENTRY", "ENTRY_REACHABLE_CALL_SITE"}
        if all(k in good for k in mk): cls = "ENTRY_REACHABLE_CALL_SITE"
        elif any(k in good for k in mk): cls = "PARTIAL_ENTRY_REACHABLE_CALL_SITE"
        elif "NON_REACHED_CALL_SITE" in mk: cls = "CALLED_ONLY_FROM_UNREACHED_MODULES"
        elif "REFERENCED_NOT_CALLED" in mk: cls = "REFERENCED_NOT_CALLED_NOT_PROVEN_DISCONNECTED"
        else: cls = "NO_NON_TEST_GRAPH_REFERENCE"
    return path_kind, reach, cls, detail

RECEIPTS = ROOT / "tools" / "r57_row_receipts_13dec.json"; RAW_REPORT = ROOT / "tools" / "evidence" / "r57_row_receipts_13dec.junit.xml"
def receipt_of(tests, rc, stale=()):
    """Dated receipt from tools/r57_row_receipts_13dec.json (validated against the raw JUnit report by tools/r57_row_receipts.py): sums the recorded per-file counts. A pointer that is not a collected test file (a sweep or harness script, a README) or has no record is NAMED, never counted;
    a file whose recorded blob no longer matches this checkout, or a code digest that differs, is named STALE."""
    if not tests: return "NO_TEST_POINTER"
    ok = [rc["files"][t] for t in tests if t in rc["files"]]; miss = [t.rsplit("/", 1)[-1] for t in tests if t not in rc["files"]]
    txt = "%d passed, %d skipped, %d failed (%d files) at %s on %s" % (sum(x["passed"] for x in ok), sum(x["skipped"] for x in ok), sum(x["failed"] for x in ok), len(ok), rc["runtime_head"][:8], rc["date"])
    st = [w for w in stale if w == "CODE_DIGEST_DIFFERS" or w.split(":", 1)[-1] in tests]
    return txt + ("; NOT_A_COLLECTED_TEST_FILE or no record: " + ",".join(miss) if miss else "") + ("; RECEIPT_STALE: " + ",".join(st) if st else "")

def main(write=True, root=ROOT):
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=root).stdout.split("\n")
    py = [f for f in files if f.endswith(".py")]
    dirs = {f.rsplit("/", 1)[0] for f in files if "/" in f}
    base = collections.defaultdict(list)
    for f in py: base[f.rsplit("/", 1)[-1]].append(f)
    reached, mod_of, kind = screen(files, root); rc = json.load(open(pathlib.Path(root) / "tools" / "r57_row_receipts_13dec.json")); stale = RR.staleness(rc, root)
    idx = ST.build(files, root)
    raw = list(csv.DictReader(open(DOC + "TRK-STAGE-A-R57-COMPONENT-QUEUE-62.csv")))[:62]
    ft = {}
    for l in open(DOC + "TRK-STAGE-A-R57-FINISH-TRACE.md").read().splitlines():
        if l.startswith("| ") and not l.startswith("| Row") and not l.startswith("|---"):
            p = [x.strip() for x in l.strip().strip("|").split(" | ")]
            if len(p) == 6: ft[p[0]] = p
    assert len(raw) == 62 and len(ft) == 62 and set(ft) == {r["row"] for r in raw} == set(H), (len(raw), len(ft))

    def fix(t):
        for a, b in FULL_ID.items(): t = t.replace(a, b)
        return t
    def resolve(text):
        paths, unresolved = [], []
        for tok in sorted(set(re.findall(r"[A-Za-z_][\w/]*\.py", text))):
            m = [f for f in py if f == tok or f.endswith("/" + tok)]
            (paths.extend(m) if m else unresolved.append(tok))
        for tok in sorted(set(re.findall(r"\b(test_[a-z0-9_]+)\b", text))):
            m = [f for f in base.get(tok + ".py", []) if f.startswith("tests/")]
            paths.extend(m)
        for tok in sorted(set(re.findall(r"\b([a-z_0-9]+/[a-z_0-9]+)\b", text))):
            m = [f for f in py if f.endswith("/" + tok + ".py")]
            paths.extend(m)
        for tok in sorted(set(re.findall(r"\b([a-z]+[a-z0-9]*_[a-z0-9_]+)\b", text))):
            m = [f for f in base.get(tok + ".py", []) if not f.startswith("tests/")]
            if len(m) == 1: paths.append(m[0])
        return sorted(set(paths)), unresolved
    out = []
    for r in raw:
        k = r["row"]; f = ft[k]; disp = f[2]
        queue_body, queue_tests = r["owning_body"], r["tests"]
        if k == "D11": queue_body, queue_tests = "", ""
        ftcode = f[3]
        subparts = SUBPARTS_OVERRIDE.get(k) or (ftcode if not ftcode.startswith("existing:") else "queue owning_body: " + queue_body + " | queue tests: " + queue_tests)
        if not SUBPARTS_OVERRIDE.get(k) and not ftcode.startswith("existing:") and ftcode != "-":
            subparts = "FINISH-TRACE: " + ftcode
        if ftcode == "-" and queue_body not in ("", "-"): subparts = "queue owning_body: " + queue_body + " | queue tests: " + queue_tests
        if ftcode == "-" and queue_body in ("", "-"): subparts = "none"
        subparts = fix(subparts)
        paths, unres = resolve(subparts)
        if k in EXTRA_PATHS: paths = sorted(set(paths) | set(EXTRA_PATHS[k]))
        for g in GLOBS.get(k, []): paths = sorted(set(paths) | {f for f in files if f.startswith(g) and f.endswith(".py")})
        for p in paths: assert p in files, p
        tests = [p for p in paths if p.startswith("tests/")]; code = [p for p in paths if not p.startswith("tests/")]
        if subparts == "none": present = "NONE"
        elif not paths: present = "UNPOINTED"
        elif disp in ("VERIFIED_AT_SCOPE", "FIXED_THIS_PASS"): present = "YES"
        elif disp == "OPEN_SEMANTIC_GAPS_PORTS_ONLY": present = "PORTS_ONLY"
        else: present = "CANDIDATE_ONLY"
        holds = H[k][0]
        rs = row_screen(code, unres, reached, mod_of, kind)
        trs = [dict(ST.trace(idx, f_, q_), kind=k_, line=l_) for f_, q_, k_, l_ in idx["defs"] if f_ in code]; short = lambda q: q.split(".")[-1]
        toks = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]{4,}", subparts)); named = [t for t in trs if short(t["symbol"]) in toks]
        named13 = "; ".join("%s: %s non-test caller file(s)%s, %d test file(s)%s" % (t["symbol"], len(t["nontest_caller_files"]), " (" + ",".join(c.rsplit("/", 1)[-1] for c in t["nontest_caller_files"][:3]) + ")" if t["nontest_caller_files"] else "", len(t["test_files"]), ", unbound ports " + ",".join(t["unbound_ports"]) if t["unbound_ports"] else "") for t in named[:6]) or "-"
        sym13 = ST.summary(trs)
        if k in INSPECTED_13DEC: cls13, ev13, basis13 = INSPECTED_13DEC[k][0], INSPECTED_13DEC[k][1], "HAND_INSPECTED_13DEC"
        else:
            cls13 = AUTO_CLASS.get(rs[2], "MIXED_OR_UNTYPED:" + rs[2])
            if named and all(not t["nontest_caller_files"] and not t["same_file_call"] for t in named): cls13 = "NAMED_SYMBOLS_NO_NON_TEST_CALLER"
            ev13 = "AST screen + symbol trace (name match; no execution; see symbol_trace_13dec and named_symbols_13dec); %s" % WIRING_NOTE.get(cls13, "MIXED_OR_UNTYPED")
            basis13 = "AST_SCREEN_PLUS_SYMBOL_TRACE_13DEC" if trs else "AST_SCREEN_ONLY"
        WIRING_NOTE.setdefault(cls13, "MIXED_OR_UNTYPED: " + cls13)
        out.append(dict(row=k, queue_status_history=r["status"] if k != "D11" else "SOURCE_SUPPLIED", finish_trace_disposition=disp,
            implemented_candidate_subparts_present=present, implemented_candidate_subparts=subparts, code_paths_at_head=";".join(code),
            test_files_at_head=";".join(tests), unresolved_symbol_files=";".join(unres),
            hold_source_decision="Y" if "S" in holds else "", hold_operational_qualification="Y" if "O" in holds else "",
            hold_manager_act="Y" if "M" in holds else "", hold_owner_appointment="Y" if "W" in holds else "",
            missing_input_or_decision_summary=H[k][3], missing_input_or_decision_full=fix(f[4]), responsible_role=H[k][1],
            next_dependency=H[k][2], step3_group=f[5], reconciliation_note=NOTES.get(k, ""), queue_current_status_8Dec_history=r["current_status_8Dec"] if k != "D11" else "",
            **dict(zip(("path_kind_13dec", "graph_reach_13dec", "caller_screen_13dec", "caller_screen_detail_13dec"), rs)),
            caller_class_13dec=cls13, caller_evidence_13dec=ev13, inspection_basis_13dec=basis13, symbol_trace_13dec=sym13, named_symbols_13dec=named13,
            test_receipt_13dec=receipt_of(tests, rc, stale),
            remaining_work_13dec=("INPUT/DECISION: %s | WIRING: %s" % (H[k][3], WIRING_NOTE[cls13])),
            lanes_13dec="+".join(n for n, f in (("SOURCE_OR_SPEC_DECISION", "S"), ("MANAGER_ASSURANCE_OR_RECORDING", "M"), ("OWNER_POLICY_OR_APPOINTMENT", "W"), ("OPERATIONAL_QUALIFICATION", "O")) if f in holds) or "NO_HOLD_RECORDED"))
    by_file = collections.defaultdict(list)
    for o in out:
        for f_ in [x for x in o["code_paths_at_head"].split(";") if x]: by_file[f_].append(o["row"])
    sym_rows = []
    for f_, q_, k_, l_ in idx["defs"]:
        if f_ not in by_file: continue
        t = ST.trace(idx, f_, q_)
        sym_rows.append(dict(owning_path=f_, rows=";".join(by_file[f_]), symbol=q_, kind=k_, line=l_, nontest_caller_files=";".join(t["nontest_caller_files"]), same_file_call="Y" if t["same_file_call"] else "", test_file_count=len(t["test_files"]), test_files_first3=";".join(t["test_files"][:3]), unbound_optional_ports=",".join(t["unbound_ports"])))
    if write:
        with open(DOC + "TRK-STAGE-A-R57-SYMBOL-TRACE.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(sym_rows[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(sym_rows)
        with open(DOC + "TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(out)
    return out

def show(paths):
    ps = [x for x in paths.split(";") if x]
    if len(ps) <= 6: return "; ".join(ps) if ps else "-"
    d = collections.Counter(x.rsplit("/", 1)[0] + "/" for x in ps)
    return "%d files under %s (full list in the CSV)" % (len(ps), ", ".join(sorted(d)))

def md_table(out):
    L = ["| Row | FINISH-TRACE disposition | Candidate subparts | Code at HEAD | Tests at HEAD | Holds | Missing input or decision | Role | Next dependency |", "|---|---|---|---|---|---|---|---|---|"]
    for o in out:
        h = " ".join(l for l, k in (("S", "hold_source_decision"), ("O", "hold_operational_qualification"), ("M", "hold_manager_act"), ("W", "hold_owner_appointment")) if o[k]) or "none"
        c = lambda t: t.replace("|", "/")
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (o["row"], o["finish_trace_disposition"], o["implemented_candidate_subparts_present"], c(show(o["code_paths_at_head"])), c(show(o["test_files_at_head"])), h, c(o["missing_input_or_decision_summary"]), c(o["responsible_role"]), c(o["next_dependency"])))
    return "\n".join(L)

EXTRA_PATHS.setdefault("B01", []).extend(["tests/trk_stage_a/test_r92_recording.py", "tests/trk_stage_a/test_r92_write_interval.py", "tests/trk_stage_a/test_r92_authority.py", "tests/trk_stage_a/test_r92_bootstrap.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r92_provider.py", "tests/trk_stage_a/test_r92_eight.py", "tests/trk_stage_a/test_r92_ancestry.py", "tests/trk_stage_a/test_r92_persistence_map.py"])
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r92_c1.py")
EXTRA_PATHS.setdefault("B13", []).append("tests/trk_stage_a/test_r92_arithmetic.py")
EXTRA_PATHS.setdefault("B03", []).extend(["tests/trk_stage_a/test_r93_recording_processes.py"])
EXTRA_PATHS.setdefault("B01", []).append("tests/trk_stage_a/test_r93_authority.py")
EXTRA_PATHS.setdefault("B14", []).append("tests/trk_stage_a/test_r93_standalone.py")
EXTRA_PATHS.setdefault("B16", []).extend(["tests/trk_stage_a/test_r93_c1.py", "tests/trk_stage_a/test_r93_incremental.py"])
EXTRA_PATHS.setdefault("B13", []).append("tests/trk_stage_a/test_r93_probe_discrimination.py")
EXTRA_PATHS.setdefault("B01", []).append("tests/trk_stage_a/test_r94_authority.py")
EXTRA_PATHS.setdefault("B23", []).append("tests/trk_stage_a/test_r94_provider.py")
EXTRA_PATHS.setdefault("B03", []).extend(["tests/trk_stage_a/test_r94_recording.py", "tests/trk_stage_a/test_r94_feed_decision.py"])
EXTRA_PATHS.setdefault("B14", []).append("tests/trk_stage_a/test_r94_standalone.py")
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r94_discrimination.py")
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r95_isolation.py", "tests/trk_stage_a/test_r95_ancestry.py", "tests/trk_stage_a/test_r95_mlfeed.py"])
EXTRA_PATHS.setdefault("B23", []).append("tests/trk_stage_a/test_r95_provider.py")
EXTRA_PATHS.setdefault("B03", []).extend(["tests/trk_stage_a/test_r95_decision.py", "tests/trk_stage_a/test_r95_recording_processes.py"])
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r95_s1.py")
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r96_ancestry.py", "tests/trk_stage_a/test_r96_recovery.py"])      # R96: world-bound ancestry on both paths, symmetric recovery
EXTRA_PATHS.setdefault("B23", []).append("tests/trk_stage_a/test_r96_publisher.py")      # R96: provider use fence / final read / strictness by type
EXTRA_PATHS.setdefault("B03", []).append("tests/trk_stage_a/test_r96_decision.py")      # R96: witnessed historical decision read
EXTRA_PATHS.setdefault("B13", []).extend(["tests/trk_stage_a/test_r96_arithmetic.py", "tests/trk_stage_a/test_r96_evidence.py"])      # R96: arithmetic controls and fingerprint / run-binding evidence
EXTRA_PATHS.setdefault("B13", []).extend(["tests/trk_stage_a/test_r97_sqrt.py"])      # R97: independent binary64 sqrt reference, common-injection and scalar expected-byte controls
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r97_witness.py", "tests/trk_stage_a/test_r97_ancestry.py", "tests/trk_stage_a/test_r97_c1_model.py"])      # R97: pinned witness source, exact ancestry structure, C1 exact-kind model
EXTRA_PATHS.setdefault("B23", []).append("tests/trk_stage_a/test_r97_publisher.py")      # R97: no append inside an active use, pre-commit effect-instant re-read
EXTRA_PATHS.setdefault("B21", []).append("tests/trk_stage_a/test_r97_connected.py")
EXTRA_PATHS.setdefault("B16", []).append("tests/trk_stage_a/test_r96_c1_controls.py")      # R96 C1 controls (added after the R96 receipts; included from R97)      # R97: one labelled connected synthetic path

EXTRA_PATHS.setdefault("B13", []).append("tests/trk_stage_a/test_r98_numeric.py")      # R98: successful-value check on the same program (both paths, prefix, lazy, retry), fail-closed
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r98_ancestry.py", "tests/trk_stage_a/test_r98_witness.py"])      # R98: strict integrated ancestry on both paths, withdrawal/swap at every final read, witness re-pin characterisation
for _b in ("B14", "B16", "B20", "D18"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r98_c1_model.py")      # R98: C1 model repaired (grant valid at issuance, obligation/generation/history binding, independent anchor, joint token)
EXTRA_PATHS.setdefault("B03", []).append("tests/trk_stage_a/test_r98_matrix_evidence.py")      # R98: instrumented 12-call matrix evidence
EXTRA_PATHS.setdefault("B21", []).extend(["tests/trk_stage_a/test_r98_integrated.py", "tests/trk_stage_a/test_r98_composite.py"])      # R98: opt-in strict integrated entry; world-bound anchored composite, per-key faults, exact traces

EXTRA_PATHS.setdefault("B13", []).append("tests/trk_stage_a/test_r99_composite.py")      # R99: independent stored-value derivation, typed numeric (>=1 defined finite value, four distinct paths)
for _b in ("B14", "B16", "B20", "D18"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r99_c1_model.py")      # R99: C1 use3 >= grant bug, typed unavailable final read, explicit applicability
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r99_effect_instant.py", "tests/trk_stage_a/test_r99_new_effect.py"])      # R99: one fenced effect instant; marker-less decision gate on new effects
EXTRA_PATHS.setdefault("B21", []).append("tests/trk_stage_a/test_r99_trace.py")      # R99: regenerated connected/standalone traces asserted by exact edges

# R100: C1 token over the required/applicable/exemption/proof content; specific NaN refusal; closed recording decision gate; independent bounded stored values; opt-in causal demonstration; publication exclusion; strict consumer/entry; journal/evidence anchor; regenerated strict traces; receipt dates
for _b in ("B14", "B16", "B20", "D18"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r100_c1_model.py")
EXTRA_PATHS.setdefault("B13", []).extend(["tests/trk_stage_a/test_r100_numeric.py", "tests/trk_stage_a/test_r100_stored_values.py", "tests/trk_stage_a/test_r100_journal.py"])
EXTRA_PATHS.setdefault("B14", []).extend(["tests/trk_stage_a/test_r100_decision_gate.py", "tests/trk_stage_a/test_r100_strict.py"])
EXTRA_PATHS.setdefault("B15", []).extend(["tests/trk_stage_a/test_r100_decision_gate.py", "tests/trk_stage_a/test_r100_publication.py"])
EXTRA_PATHS.setdefault("B16", []).extend(["tests/trk_stage_a/test_r100_publication.py", "tests/trk_stage_a/test_r100_journal.py"])
EXTRA_PATHS.setdefault("B21", []).extend(["tests/trk_stage_a/test_r100_causal.py", "tests/trk_stage_a/test_r100_strict.py", "tests/trk_stage_a/test_r100_trace.py", "tests/trk_stage_a/test_r100_stored_values.py"])
EXTRA_PATHS.setdefault("B18", []).append("tests/trk_stage_a/test_r100_receipts.py")
# R101 pointers (the partition P1/P3/P4/P5/P6 of the R101 brief; a row is pointed ONLY where the named R101 test file exercises that row's subject; B24 D3 D7 D12 D17 A07-3 A07-4 and the P2 / P7 rows without an R101 test stay UNPOINTED and are stated as gaps in the R101 closeout)
for _b in ("B05", "B17", "B19", "B22", "D1", "D2", "TR-02"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r101_config.py")
for _b in ("B04", "B06", "B07", "B08", "B09", "B10", "B20", "D6", "D8", "D9", "TR-01", "TR-04", "TR-05", "TR-06"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r101_causal.py")
for _b in ("B11", "B12", "B13"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r101_numeric.py")
for _b in ("B14", "B15", "B16", "D18", "TR-08", "TR-11"): EXTRA_PATHS.setdefault(_b, []).extend(["tests/trk_stage_a/test_r101_effect_boundary.py", "tests/trk_stage_a/test_r101_publication.py"])
for _b in ("B21", "B23", "D10", "D11", "D15", "D16", "TR-07", "TR-13", "TR-14", "TR-15"): EXTRA_PATHS.setdefault(_b, []).extend(["tests/trk_stage_a/test_r101_recording.py", "tests/trk_stage_a/test_r101_journal.py", "tests/trk_stage_a/test_r101_trace.py"])
for _b in ("B18", "TR-09"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r101_receipts.py")
for _b in ("B14", "B16", "B20", "D18"): EXTRA_PATHS.setdefault(_b, []).append("tests/trk_stage_a/test_r101_c1_model.py")

# R102 pointers (partition P1-P7 of the R102 brief; a row is pointed ONLY where the named R102 test file exercises that row's subject; B24 D3 D7 D12 D17 A07-3 A07-4 stay UNPOINTED gaps: no R102 test covers their actual requirement, and the receipt / journal tests are evidence-only for A07-3 / A07-4)
def _r102(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r102_%s.py" % f for f in files)
_r102(("B14", "B15", "B16", "B20", "D18", "TR-08", "TR-11"), "c1_model")
_r102(("B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "B21", "B23"), "effect", "publication")
_r102(("B03", "B11", "B12", "B13", "B14", "B15", "B16", "B21", "TR-07", "TR-11", "TR-13", "TR-14", "TR-15"), "ledger")
_r102(("B11", "B12", "B13", "B14"), "numeric")
_r102(("B01", "B02", "B03", "D13", "D14", "TR-03", "TR-10", "TR-12"), "range")
_r102(("B03", "B11", "B12", "B13", "B14", "B15", "B16", "B21", "B23", "D10", "D11", "D15", "D16", "TR-07", "TR-13", "TR-14", "TR-15"), "recording", "crash", "trace")
_r102(("B21", "B23"), "journal")
_r102(("B18", "TR-09"), "receipts")
# R103 pointers (partition P1-P7 of the R103 brief; a row is pointed ONLY where the named R103 test file exercises that row's subject). B24 D3 D7 D12 D17 A07-3 A07-4 stay UNPOINTED explicit gaps: A07-4 is a Manager decision row (QC34 ALERT(HOLD)); test_r103_journal is journal-chain SUPPORTING evidence for B21/B23 only and is NOT pointed at a Manager decision.
def _r103(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r103_%s.py" % f for f in files)
_r103(("B14", "B15", "B16", "B20", "D18", "TR-08"), "c1_model")
_r103(("B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "B21", "B23"), "atomic", "joint")
_r103(("B11", "B12", "B13", "B14", "B15", "B16", "B17", "B18", "D4", "TR-09", "TR-11"), "materialization")
_r103(("B03", "B11", "B12", "B13", "B14", "B15", "B16", "B21", "B23", "D10", "D11", "D15", "D16", "TR-07", "TR-13", "TR-14", "TR-15"), "strict", "crash", "trace")
_r103(("B11", "B12", "B13", "B14", "TR-09"), "numeric")
_r103(("B21", "B23"), "journal")
# R104 pointers (a row is pointed ONLY where the named R104 test file exercises that row's subject). B24 D3 D7 D12 D17 A07-3 A07-4 stay UNPOINTED explicit gaps (R104 adds no test for them: no governed source is appointed).
def _r104(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r104_%s.py" % f for f in files)
_r104(("B03", "B11", "B12", "B13", "B14", "B15", "B16", "B21", "B23", "D10", "D11", "D15", "D16", "TR-07", "TR-13", "TR-14", "TR-15"), "recovery")
_r104(("B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "B21", "B23"), "joint")
_r104(("B11", "B12", "B13", "B14", "TR-09"), "positive")
_r104(("B15", "B16", "B21", "B23"), "xproc")
# R105 pointers (a row is pointed ONLY where the named R105 test file exercises that row's subject). B24 D3 D7 D12 D17 A07-3 A07-4 stay UNPOINTED explicit gaps.
def _r105(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r105_%s.py" % f for f in files)
_r105(("B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "B21", "B23"), "decision")
_r105(("B03", "B11", "B12", "B13", "B14", "B15", "B16", "B21", "B23", "D10", "D11", "D15", "D16", "TR-07", "TR-13", "TR-14", "TR-15"), "recovery_effect")
_r105(("B15", "B16", "B21", "B23"), "commit", "joined")
_r105(("B11", "B12", "B13", "B14", "B17", "TR-09"), "positive")
def _r106(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r106_%s.py" % f for f in files)
_r106(("TR-02", "TR-05", "TR-07", "TR-11", "D1", "D6", "D8"), "intake")
_r106(("B11", "B12", "B13", "B14", "B16", "B18", "D4", "D5", "D18", "TR-08", "TR-09", "TR-11"), "requirement")
_r106(("B21", "B23", "TR-07", "TR-10", "TR-12", "TR-13", "TR-14", "TR-15"), "gateway", "receiver")
_r106(("B01", "B02", "B03", "B04", "D13", "D14", "B11", "B12", "B13", "B14", "B15", "B16", "B18", "B19", "TR-08", "TR-11", "TR-15"), "source")
_r106(("B15", "B16", "B21", "B23"), "joined")
def _r107(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r107_%s.py" % f for f in files)
_r107(("TR-02", "TR-05", "TR-07", "TR-11", "D1", "D6", "D8"), "intake", "status_return")
_r107(("B01", "B02", "B03", "B04", "D13", "D14", "B11", "B12", "B13", "B14", "B15", "B16", "B18", "B19", "TR-08", "TR-11", "TR-15"), "source")
_r107(("B01", "B02", "B03", "D7", "D13", "D14", "D17", "TR-03", "TR-10", "TR-12"), "facts", "profile")
_r107(("B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15"), "row")
_r107(("F01", "F02", "F03", "F04", "F06", "B01", "B02", "B03", "B04", "B11", "B12", "B13"), "daily_package")

def _r108(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r108_%s.py" % f for f in files)
_r108(("B01", "B02", "B03", "B04", "D13", "D14", "B11", "B12", "B13", "B14", "B15", "B16", "B18", "B19", "TR-08", "TR-11", "TR-15"), "adopted")
_r108(("B01", "B02", "B03", "D7", "D13", "D14", "D17", "TR-03", "TR-10", "TR-12"), "profile", "receipts")
_r108(("TR-02", "TR-05", "TR-07", "TR-11", "D1", "D6", "D8"), "composition")
_r108(("F01", "F02", "F03", "F04", "F06", "B01", "B02", "B03", "B04", "B11", "B12", "B13"), "daily")
def _r109(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r109_%s.py" % f for f in files)
_r109(("B01", "B02", "B03", "D7", "D13", "D14", "D17", "TR-03", "TR-10", "TR-12"), "late")
_r109(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "failed")
_r109(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger", "schedule")
_r109(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "recovery")
def _r110(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r110_%s.py" % f for f in files)
_r110(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "connected")
_r110(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "issue")
_r110(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger_schedule")
def _r111(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r111_%s.py" % f for f in files)
_r111(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "connected")
_r111(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "gate")
_r111(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "guards")
def _r112(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r112_%s.py" % f for f in files)
_r112(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "settlement", "recovery")
_r112(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "settlement", "recovery", "recall")
_r112(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger", "recall")
def _r113(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r113_%s.py" % f for f in files)
_r113(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "v6", "native")
_r113(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "v6", "recall")
_r113(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger", "recall", "native")
def _r114(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r114_%s.py" % f for f in files)
_r114(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "validity", "restart", "closure", "expectation")
_r114(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "recall", "restart")
_r114(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "package", "verifier", "delivery", "recall")
def _r115(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r115_%s.py" % f for f in files)
_r115(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "attempt_time", "acceptance_race", "restart", "declared", "authority")
_r115(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "declared", "restart")
_r115(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger", "schedule", "verifier")
def _r116(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r116_%s.py" % f for f in files)
_r116(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "time_source", "removals")
_r116(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "population")
_r116(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger", "profiles", "route_typed", "purpose")

def _r117(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r117_%s.py" % f for f in files)
_r117(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "time_witness")
_r117(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "cold_final")
_r117(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger", "purpose")

def _r118(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r118_%s.py" % f for f in files)
_r118(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "time_marker", "rendezvous")
_r118(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "plan_shape", "record_declared", "typed_record", "typed_pin")
_r118(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger_order", "assoc_authority", "idea_origin", "guard_identity")

def _r119(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r119_%s.py" % f for f in files)
_r119(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "clock_commit")
_r119(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "worker_identity", "p4_receipt")
_r119(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "assoc_history", "ledger_snapshot")
def _r120(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r120_%s.py" % f for f in files)
_r120(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "mixed_history", "ledger_snapshot")
_r120(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "cas_window")
_r120(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "worker_prepared", "p4_receipt")
def _r121(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r121_%s.py" % f for f in files)
_r121(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "atomic_commit")
def _r122(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r122_%s.py" % f for f in files)
_r122(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "atomic_store", "row_acceptance")
_r122(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "p4_declaration")
_r122(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "ledger_current", "consumer_evidence")
def _r123(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r123_%s.py" % f for f in files)
_r123(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11", "F03", "B04", "B06"), "legacy_scope", "atomic_retry", "atomic_continuity")
_r123(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "consumer_value", "consumer_feeds", "ledger_callback", "handoffs")
_r123(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "local_reports")
def _r124(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r124_%s.py" % f for f in files)
_r124(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "intent_authority", "consumer_binding", "obligations", "paths", "replay_commit", "approval_order")
_r124(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "reports")
_r124(("F05", "F10", "F11", "B14", "B15", "B16", "B18", "D5", "D18", "TR-08", "TR-11"), "prefix")
def _r125(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r125_%s.py" % f for f in files)
_r125(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "evidence_chain", "wire_binding", "source_resolution", "settlement_effects", "swapped_stores", "requester_authority", "manifest")
_r125(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "reports")

def _r126(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r126_%s.py" % f for f in files)
_r126(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "decision_clock", "replay_conflicts", "wires", "tick_journal", "news_scenario")
_r126(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "reports")

def _r127(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r127_%s.py" % f for f in files)
_r127(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "selected_version", "tick_recovery", "reactivation")
_r127(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "reports")
def _r128(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r128_%s.py" % f for f in files)
_r128(("F01", "F02", "F03", "F04", "F06", "B11", "B12", "B13", "D1", "D2"), "storage", "intake", "reproof_binding", "old_controls")
_r128(("F08", "F09", "B21", "B23", "TR-07", "TR-13", "TR-14", "TR-15", "D10", "D11"), "report_producer", "evidence_population")
def _r129(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r129_%s.py" % f for f in files)
_r129(("F01", "F02", "F03", "F04", "F06", "B05", "B11", "B12", "B13", "B17", "B18", "D1", "D2", "D5", "TR-11"), "journal", "intake")
_r129(("B01", "B02", "B03", "B04", "B08", "B10", "B14", "B19", "D7", "D14", "D16", "TR-10", "TR-15"), "selection")
_r129(("B20", "D17", "TR-12"), "news")
def _r130(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r130_%s.py" % f for f in files)
_r130(("F01", "F02", "F03", "F04", "F06", "B05", "B11", "B12", "B13", "B17", "B18", "D1", "D2", "D5", "TR-11"), "requirement", "fence")
_r130(("B04", "B18", "D5", "TR-11", "TR-15"), "provenance")
_r130(("B20", "D17", "TR-12"), "news")
def _r131(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r131_%s.py" % f for f in files)
_r131(("F01", "F02", "F03", "F04", "F06", "B04", "B05", "B11", "B12", "B13", "B17", "B18", "D1", "D2", "D5", "TR-11", "TR-15"), "coverage", "requirement", "identity")
_r131(("B20", "D17", "TR-12"), "news")
def _r132(rows, *files):
    for _b in rows: EXTRA_PATHS.setdefault(_b, []).extend("tests/trk_stage_a/test_r132_%s.py" % f for f in files)
_r132(("F01", "F02", "F03", "F04", "F06", "B04", "B05", "B11", "B12", "B13", "B17", "B18", "D1", "D2", "D5", "TR-11", "TR-15"), "timing", "due", "clone", "reader", "basis")
_r132(("B20", "D17", "TR-12"), "news")

if __name__ == "__main__" and "--md" in sys.argv:
    print(md_table(main(write=False))); sys.exit(0)

if __name__ == "__main__":
    out = main()
    c = collections.Counter(o["implemented_candidate_subparts_present"] for o in out)
    print(dict(c))
    for key in ("hold_source_decision", "hold_operational_qualification", "hold_manager_act", "hold_owner_appointment"):
        print(key, sum(1 for o in out if o[key]))
    print("no holds:", [o["row"] for o in out if not any(o[k] for k in ("hold_source_decision","hold_operational_qualification","hold_manager_act","hold_owner_appointment"))])
    print("unresolved:", {o["row"]: o["unresolved_symbol_files"] for o in out if o["unresolved_symbol_files"]})
    print("no code paths but present!=NONE:", [o["row"] for o in out if o["implemented_candidate_subparts_present"] != "NONE" and not o["code_paths_at_head"]])
