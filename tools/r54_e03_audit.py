"""R54 E-03 module-map audit: every path of the Build Plan E-03 FINAL REPOSITORY MODULE MAP (57 paths, re-read from the live Build Plan in the R54 resume) is checked against the CURRENT tree. For a path that exists the first docstring line is shown; for an absent path the responsibility's actual home is a HAND mapping whose every named symbol is VERIFIED to exist by this generator (the run fails if one does not), plus its class (EQ behaviour exists elsewhere; LATER counterpart-owned; MISSING genuinely absent). Filename equality is NOT closure. Run: python tools/r54_e03_audit.py > docs/closeout/TRK-STAGE-A-R54-E03-AUDIT.md"""
import ast, hashlib, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
PATHS = """authority.py identifiers.py errors.py clocks.py currentness.py replay.py observability.py
composer/request_classification.py composer/governed_order_adapter.py composer/build_executor.py composer/refit_executor.py composer/build_output.py composer/expression/manifest.py composer/expression/schema.py composer/expression/canonical_encoding.py composer/expression/hashing.py composer/expression/opcodes.py composer/expression/capability.py composer/expression/evaluator.py composer/expression/fit_generation.py composer/expression/artifacts.py
tracker/quant_intake_adapter.py tracker/quant_certification.py tracker/publication.py tracker/materialization/stateful_materializer.py tracker/verification/stateful_verifier.py tracker/verification/verification_result.py
context/event_identity.py context/coverage.py context/applicability.py context/resolver.py context/causal_gate.py
gateway/dependency_resolution.py gateway/binding.py gateway/non_delivery.py gateway/settlement.py gateway/health_snapshot.py
fw/request_adapter.py fw/input_binding.py fw/return_lineage.py
ml/dataset_binding.py ml/standalone_ancestry.py ml/fw_augmented_rebind.py ml/generation_lineage.py
health/b0_adapter.py health/quant_evidence.py health/blast_radius.py health/expectation.py
coordination/interface.py coordination/transition_record.py coordination/object_store_journal.py coordination/fencing.py coordination/recovery.py coordination/scheduler.py
storage/object_store.py storage/postgres_read_model.py storage/keys.py""".split()
assert len(PATHS) == 57
# absent path -> (class, [(file, symbol)...], note). Symbols are verified to exist.
M = {
 "composer/governed_order_adapter.py": ("LATER", [("tracker/authority_bridge.py", "")], "Composer-side order adapter; the Tracker is sole order issuer"),
 "composer/build_executor.py": ("LATER", [], "Composer build execution is counterpart work; Tracker consumes BuildPackage in quant_intake_adapter"),
 "composer/refit_executor.py": ("LATER", [], "Composer refit execution; fit generations are consumed via expression/fit_generation + check_fit_refs"),
 "composer/build_output.py": ("EQ", [("tracker/build_output_check.py", "check_build_output"), ("tracker/build_output_check.py", "section27_status")], "Tracker-side check/report of a SUPPLIED package (producer LATER); s27 33 groups / s28 compared in TRK-STAGE-A-R54-S27-S28-COMPARISON.md"),
 "context/event_identity.py": ("EQ-partial", [("context/decision_context.py", "check_envelope"), ("context/decision_context.py", "domain_for_event")], "event identity key derivation not source-defined beyond the envelope"),
 "context/coverage.py": ("EQ", [("context/news_hub_v2.py", "check_dimensions")], "coverage dimensions"),
 "context/applicability.py": ("EQ-partial", [("context/news_hub_v2.py", "check_dimensions")], "applicability relation to the consumer requirement class is a named source gap"),
 "context/resolver.py": ("EQ", [("context/news_hub_v2.py", "resolve_context"), ("context/news_hub_v2.py", "event_consumable")], "market Event/Context resolver (News Hub V2 9.0/9.2A/9.3); NOT consulted by Composition.deliver"),
 "context/causal_gate.py": ("EQ", [("context/decision_context.py", "as_of_visible"), ("context/news_hub_v2.py", "actual_available_asof")], "as-of visibility"),
 "gateway/dependency_resolution.py": ("EQ-SIMULATED", [("gateway/contracts.py", "DependencyEntry"), ("gateway/contracts.py", "SimulatedGateway")], "resolution is SIMULATED, not a real Gateway"),
 "gateway/non_delivery.py": ("EQ", [("gateway/v038.py", "NonDeliveryResolutionV038"), ("gateway/v038.py", "FinalResolutionStore")], "structured omissions; one final per identity"),
 "gateway/settlement.py": ("EQ", [("gateway/v038.py", "check_settlement"), ("gateway/v038.py", "classify_late")], "delay value D16 unsupplied"),
 "gateway/health_snapshot.py": ("EQ-SIMULATED", [("gateway/contracts.py", "HealthSnapshot")], "Core gateway_health composes it in Composition"),
 "fw/request_adapter.py": ("EQ-partial", [("fw/receiver.py", "receive_verified"), ("fw/outcome_desk.py", "OutcomeSeriesDesk")], "request/return generic; FW payload fields unbound"),
 "fw/input_binding.py": ("EQ-partial", [("fw/descriptor_crosswalk.py", "require_real_binding"), ("fw/descriptor_binding.py", "")], "ten-field bindings undeclared (documentary)"),
 "ml/dataset_binding.py": ("EQ-partial", [("ml/receiver.py", "build_row"), ("ml/consumer_path.py", "MLConsumerPath")], "dataset manifest registry/authority are ML-owned ports (tests only)"),
 "ml/standalone_ancestry.py": ("EQ-partial", [("ml/receiver.py", "check_generation")], "standalone ancestry; closure record consumption absent"),
 "ml/fw_augmented_rebind.py": ("EQ-partial", [("ml/receiver.py", "check_fw_augmented"), ("ml/augmented_desk.py", "AugmentedDesk")], "association HELD until reverse-H1 mapping"),
 "ml/generation_lineage.py": ("EQ-partial", [("ml/generation_lifecycle.py", ""), ("ml/receiver.py", "check_generation")], "writer/finalizer facade is ML-owned"),
 "health/b0_adapter.py": ("EQ", [("health/adapters.py", "")], "B0 evidence adapters; B0_HELD_SLOTS named, none invented"),
 "health/quant_evidence.py": ("EQ", [("health/evidence.py", ""), ("health/adapters.py", "")], "quant evidence observations"),
}
def exists_sym(f, s):
    p = ROOT / "stage_a" / f
    if not p.exists(): return False
    return (not s) or re.search(r"(def|class)\s+" + s + r"\b|^" + s + r"\s*=", p.read_text(), re.M) is not None
def first_doc(p):
    try: return (ast.get_docstring(ast.parse(p.read_text())) or "(no docstring)").split("\n")[0][:140]
    except SyntaxError: return "PARSE ERROR"
def blob(rel):
    d = (ROOT / rel).read_bytes(); return hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest()[:12]
FUNC = {
 "composer/governed_order_adapter.py": "absent by that filename; `composer/order_authority.py::issue_order` validates intake, derives the applicable constraints and calls the existing ClaimService order journal; unchecked constraints=None coalescing is refused. Bodies: test_r29_intake_order, test_r31_order_lifecycle, test_r56_order_local_contract_readback, test_r56_order_local_contract_pipeline (matching build start, omission, restoration, separate genuine legacy; #388/#390), test_r56_order_issue_exact_inputs (exact-type issue inputs; RE-REVIEWED after that owner change: statement unchanged, pin advanced). Composer V9 p364-384. Counterpart qualifications and real principals HELD",
 "context/resolver.py": "News Hub V2 9.0/9.2A/9.3: `ops/context_delivery_wiring.py::store_resolver` -> News Hub store reads -> `gateway/context_delivery.py::bind_event_context`. Bodies as read: test_r55_stored_context_route proves store-to-resolver only; test_r55_gateway_context_delivery owns the cited both-lane (FW and ML) H2 checks (genuine store/H1 gives H2; missing port/fact/unusable context refuses). TEST evaluators and an explicitly SUPPLIED resolver: no automatic Composition.deliver wiring, no real provider / semantic validator / input applicability evidence",
 "ml/standalone_ancestry.py": "V0.38 X.1 p616-637 closure object: `ml/closure.py::derive` + `ml/receiver.py::check_standalone_with_closure` bind manifest id/version; body test_r28_closure (PASS, missing edge and wrong subject refuse; qualification needs the unadmitted completeness witness). Supersedes the HISTORICAL R54 note 'closure record consumption absent' FOR THIS HELPER; live input/edge completeness, scope/authority and hash layout HELD; distinct from the FW linear closure walk",
 "ml/fw_augmented_rebind.py": "Build Plan p1622-1634, V0.38 p217-218/p614/643: `ml/augmented_desk.py::AugmentedDesk.rebind/associate` uses an explicit typed reverse-H1 and checks the issued ML final-store identity; body test_r50_h1_augmented (HELD->BOUND with distinct CBID and manifest binding and replay; foreign identity / absent binding stay HELD). Mapping explicitly SUPPLIED; real mapping/custody HELD",
 "ml/dataset_binding.py": "candidate path: `MLConsumerPath.consume` runs `check_binding_request` and row validation before `DatasetAuthority.request_binding`; bodies test_r56_consume_reason_no_effects, test_r56_ml_request_binding_no_orphan (#390/#391: assessed writes only: no orphan manifest, structural refusal first); no qualification",
}
REVIEWED_BASIS = {          # Root267: the owner/test blobs (git blob SHA1 prefix, 12) of the tree #394 was assessed on; generated text below compares them with the CURRENT bytes and prints RE-REVIEW REQUIRED on any drift
 'composer/governed_order_adapter.py': ({'composer/order_authority.py': 'd27d230ce606'}, {'test_r29_intake_order.py': 'e955555b185e', 'test_r31_order_lifecycle.py': 'a10336ec730e', 'test_r56_order_local_contract_readback.py': '73cbbce34f46', 'test_r56_order_local_contract_pipeline.py': 'bfc076b6d9c1', 'test_r56_order_issue_exact_inputs.py': '387082799ba3'}),
 'context/resolver.py': ({'ops/context_delivery_wiring.py': '8cc80537ec0e', 'gateway/context_delivery.py': '7420a4af7467'}, {'test_r55_gateway_context_delivery.py': 'db8da21eedd8', 'test_r55_stored_context_route.py': 'd207e285a321'}),
 'ml/standalone_ancestry.py': ({'ml/closure.py': '56055ad3eb49', 'ml/receiver.py': 'c1942f298203'}, {'test_r28_closure.py': '71fc5cb8cb8a'}),
 'ml/fw_augmented_rebind.py': ({'ml/augmented_desk.py': '81d6d30010a4'}, {'test_r50_h1_augmented.py': '8c2e347bd93d'}),
 'ml/dataset_binding.py': ({'ml/consumer_path.py': 'ef1663b21387', 'ml/dataset_authority.py': 'f13eaf7228c8', 'ml/dataset_manifest.py': '498edf52a28e'}, {'test_r56_consume_reason_no_effects.py': '5a42b9f96f76', 'test_r56_ml_request_binding_no_orphan.py': '77b4f505e5fc'}),
}
def basis_cell(p):
    """Reviewed-basis status: the pinned owner/test blobs (the bytes the behavioural statements above were assessed on) against the CURRENT bytes. A MATCH carries the earlier review forward; a DRIFT means a behaviour-bearing file changed and the functional link needs a RE-REVIEW (this generator cannot do that review)."""
    if p not in REVIEWED_BASIS: return "-"
    own, tst = REVIEWED_BASIS[p]; parts, drift = [], False
    for kind, base, d in (("owner", "stage_a/", own), ("test", "tests/trk_stage_a/", tst)):
        for f, pin in d.items():
            try: cur = blob(base + f)
            except OSError: cur = "MISSING"
            drift |= cur != pin; parts.append("%s %s %s" % (kind, f, pin if cur == pin else "%s -> now %s" % (pin, cur)))
    return ("MATCH: " if not drift else "RE-REVIEW REQUIRED (drift): ") + "; ".join(parts)
TESTS = sorted((ROOT / "tests").rglob("*.py")); TEXT = {t: t.read_text(errors="replace") for t in TESTS}
def refs(fl):
    """FILE-STEM heuristic: test_*.py files whose text names this module stem in an import line or a dotted reference. It is NOT a direct-import proof, NOT a statement that any body exercises the module, and NOT adequacy evidence."""
    stem = pathlib.Path(fl).stem
    pat = re.compile(r"^\s*(?:from|import)\s[^\n]*\b" + re.escape(stem) + r"\b|\." + re.escape(stem) + r"\b", re.M)          # an import line naming the stem, or a dotted module reference
    hit = [t.name for t, x in TEXT.items() if t.name.startswith("test_") and pat.search(x)]          # test_*.py files only (helpers and mutation sweeps excluded)
    return hit
LIMIT = {
 "composer/request_classification.py": "source-owned classification mapping for the QUALIFIED route unbound (pipeline holds CLASSIFICATION_UNRESOLVED)",
 "composer/expression/opcodes.py": "opcode/value/qualification open (B07); typed operators exercised on the state-row path only, not the manifest DAG",
 "composer/expression/capability.py": "TR-09 declared==extracted; independent verifier compare controls observed by Root; provider qualification not claimed",
 "composer/expression/evaluator.py": "TR-01 static test (R55 two-file AST) has a dynamic-dispatch limit",
 "tracker/quant_intake_adapter.py": "SIM simulation boundary; qualified acceptance needs real DutyEvidence provider (none exists)",
 "tracker/quant_certification.py": "component-side; NOT independent evidence",
 "tracker/publication.py": "eligibility evidence only; no delivery/Health effect",
 "gateway/binding.py": "real gateway response-package hash held (B21)",
 "fw/return_lineage.py": "FW return PAYLOAD fields not defined by source",
 "health/blast_radius.py": "derived from SUPPLIED lineage; real Health instance not claimed",
 "health/expectation.py": "carry/validation only; Health owns the meaning",
 "coordination/object_store_journal.py": "in-memory/simulated stores; no provider selected; no cross-process atomicity claimed",
 "storage/postgres_read_model.py": "isolated SQLite prototype (E01-H1 basis fix in #392); no Postgres provider, not wired/qualified",
 "storage/object_store.py": "port + in-memory implementation only",
}
print("# R54 E-03 module-map audit (57 paths; NOT a gate; nothing adopted)\n")
print("DERIVATION_CLASS = INDEPENDENTLY_DERIVED. EXACT_INPUTS = Build Plan 1CVUUPJ4GSOqQiDxZgsFjzu6_R0dKZU9Tn_nEnaBHyRo, section 'E-03 FINAL REPOSITORY MODULE MAP' (re-read live; the tree lists 57 .py paths) and the current tree. METHOD = compare each path with `stage_a/<path>`; absent paths are mapped by hand to the symbols that implement the responsibility, and this generator FAILS if a named symbol is missing. Filename equality is not closure: 'exists' rows show the module's own first docstring line only; whether the content discharges the E-03 responsibility is the Coder reading in the last column of the manual audit (TRK-STAGE-A-R54-MANUAL-AUDIT.md).\n")
ex = [p for p in PATHS if (ROOT / "stage_a" / p).exists()]; ab = [p for p in PATHS if p not in ex]
print("Result: %d exist, %d absent (R11 had 32/25). Every absent path has a verified mapping or a LATER/counterpart class.\n" % (len(ex), len(ab)))
print("| E-03 path | State | Where the responsibility lives (verified symbols) / first docstring line | Class (HISTORICAL R54 label) | Test files with matching module stems (file-stem HEURISTIC: not a direct-import proof, not test-body evidence; count / first 3) | Limit / owner (HISTORICAL R54 mapping note; later functional link supersedes where stated) | Functional link (documentary, Root265; actual bodies, not generated evidence) | Reviewed basis (pinned owner/test blobs vs current) |\n|---|---|---|---|---|---|---|---|")
bad = []
for p in PATHS:
    f = ROOT / "stage_a" / p
    if f.exists():
        h = refs(p); print("| %s | EXISTS | %s | FILE | %d / %s | %s | %s | %s |" % (p, first_doc(f).replace("|", "/"), len(h), ", ".join(h[:3]) or "none", LIMIT.get(p, "none recorded by this tool (see closeout / reconciliation table)"), FUNC.get(p, "-"), basis_cell(p))); continue
    cls, syms, note = M[p]
    for fl, s in syms:
        if not exists_sym(fl, s): bad.append((p, fl, s))
    h = sorted({x for fl, _ in syms for x in refs(fl)})
    tcol = "n/a (no mapped symbol: the heuristic has no input; NOT a claim of no tests)" if not syms else "%d / %s" % (len(h), ", ".join(h[:3]) or "none")
    print("| %s | ABSENT | %s %s| %s | %s | %s | %s | %s |" % (p, "; ".join("%s%s" % (fl, ("::" + s) if s else "") for fl, s in syms) or "none (counterpart)", "- " + note + " ", cls, tcol, note, FUNC.get(p, "-"), basis_cell(p)))
if bad: sys.stderr.write("UNVERIFIED MAPPING: %r\n" % bad); sys.exit(2)
