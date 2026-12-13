"""Regenerate docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv and print the Markdown row table.

Inputs (read only): TRK-STAGE-A-R57-COMPONENT-QUEUE-62.csv (the 62-row inventory, history), TRK-STAGE-A-R57-FINISH-TRACE.md (current per-row disposition),
and the git file list (pointer resolution at HEAD). The per-row hold flags, roles and one-line summaries are AUTHORED below (Coder reading, not decisions).
Nothing is promoted from CI. Run:  python tools/r57_closure_map.py  (writes the CSV, prints the Markdown table block)
"""
import csv, collections, json, re, subprocess, sys

DOC = "docs/closeout/"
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
"B24": ("M", "Manager", "S3-6", "Manager confirms which detailed schema governs"),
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
"B14": ["stage_a/tracker/composition.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/source_inputs.py", "stage_a/tracker/reverification.py", "stage_a/tracker/pipeline.py", "stage_a/tracker/row_maintenance.py", "stage_a/tracker/stored_scope.py", "stage_a/tracker/reverify_scheduler.py", "stage_a/core/tracker_core.py", "tests/trk_stage_a/test_r57_amend8_b14_writers.py", "tests/trk_stage_a/sweep_harness.py", "tests/trk_stage_a/mutation_sweep_r57_amend8.py", "tests/trk_stage_a/test_r57_amend5_b14.py", "tests/trk_stage_a/test_r57_amend6_b14_health.py", "tests/trk_stage_a/test_r57_amend7_b14_commit.py", "tests/trk_stage_a/test_r53_row_l2_maintenance.py", "tests/trk_stage_a/test_r57_amend9_b14_population.py", "tests/trk_stage_a/mutation_sweep_r57_amend9.py", "tests/trk_stage_a/test_r57_amend10_b14_renewal.py", "tests/trk_stage_a/test_r57_amend10_sweep_harness.py", "tests/trk_stage_a/mutation_sweep_r57_amend10.py", "stage_a/tracker/l2_scope.py", "stage_a/tracker/row_publication.py", "stage_a/tracker/sim_publication_path.py", "tests/trk_stage_a/test_r57_amend11_b14_owner_publication.py", "tests/trk_stage_a/test_r57_amend11_b14_renewal.py", "tests/trk_stage_a/test_r57_amend11_sweep_harness.py", "tests/trk_stage_a/mutation_sweep_r57_amend11.py", "stage_a/tracker/stored_scope.py", "tests/trk_stage_a/test_r57_amend12_b14_scope_growth.py", "tests/trk_stage_a/test_r57_amend12_b14_provenance.py", "tests/trk_stage_a/mutation_sweep_r57_amend12.py", "tests/trk_stage_a/test_r57_amend13_b14_unprovable_acceptance.py", "tests/trk_stage_a/test_r57_amend13_b14_coherence_and_interleaving.py", "tests/trk_stage_a/mutation_sweep_r57_amend13.py"],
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
"D14": ["stage_a/tracker/registry_semantics.py", "stage_a/context/news_hub_v2.py", "tests/trk_stage_a/test_r44_d14_boundary.py"],
"A07-2": ["docs/a07/A07_R44_R06_V240_RECORD.md", "docs/a07/A07_R48_R06_DEPENDENCIES_SEMANTIC_READ.md"],
})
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

def import_reach(files):
    """13 Dec reconciliation: a deterministic STATIC import-graph screen (stage_a only), NOT caller proof. It asks which code modules of a row are importable from the two owning entry
    modules (stage_a.tracker.pipeline, stage_a.tracker.composition). A module not reached here may still have a production caller through a runtime-composed path (Gateway, scheduler,
    injected port); a module reached here may be imported without being invoked. The value is a screen for where to look, never a closure claim."""
    import ast
    mods = {f[:-3].replace("/", "."): f for f in files if f.startswith("stage_a/") and f.endswith(".py")}
    mods = {(m[:-9] if m.endswith(".__init__") else m): f for m, f in mods.items()}
    g = {}
    for m, f in mods.items():
        pkg = m if f.endswith("__init__.py") else m.rsplit(".", 1)[0]; out = set()
        for n in ast.walk(ast.parse(open(f).read())):
            if isinstance(n, ast.Import): out.update(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom):
                base = pkg.split("."); base = base[:len(base) - (n.level - 1)] if n.level else []
                mod = ".".join(base + ([n.module] if n.module else [])) if n.level else (n.module or "")
                out.add(mod); out.update(mod + "." + a.name for a in n.names)
        g[m] = {x for x in out if x in mods}
    seen = {"stage_a.tracker.pipeline", "stage_a.tracker.composition"}; st = list(seen)
    while st:
        for y in g.get(st.pop(), ()):
            if y not in seen: seen.add(y); st.append(y)
    return seen, {f: m for m, f in mods.items()}

def main(write=True):
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.split("\n")
    py = [f for f in files if f.endswith(".py")]
    dirs = {f.rsplit("/", 1)[0] for f in files if "/" in f}
    base = collections.defaultdict(list)
    for f in py: base[f.rsplit("/", 1)[-1]].append(f)
    reached, mod_of = import_reach(files)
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
        out.append(dict(row=k, queue_status_history=r["status"] if k != "D11" else "SOURCE_SUPPLIED", finish_trace_disposition=disp,
            implemented_candidate_subparts_present=present, implemented_candidate_subparts=subparts, code_paths_at_head=";".join(code),
            test_files_at_head=";".join(tests), unresolved_symbol_files=";".join(unres),
            hold_source_decision="Y" if "S" in holds else "", hold_operational_qualification="Y" if "O" in holds else "",
            hold_manager_act="Y" if "M" in holds else "", hold_owner_appointment="Y" if "W" in holds else "",
            missing_input_or_decision_summary=H[k][3], missing_input_or_decision_full=fix(f[4]), responsible_role=H[k][1],
            next_dependency=H[k][2], step3_group=f[5], reconciliation_note=NOTES.get(k, ""), queue_current_status_8Dec_history=r["current_status_8Dec"] if k != "D11" else "",
            static_import_reach_13dec=("NO_CODE_PATH" if not code else "REACHED" if all(mod_of.get(c) in reached for c in code if c in mod_of) else "NOT_REACHED" if not any(mod_of.get(c) in reached for c in code) else "PARTIAL"),
            lanes_13dec="+".join(n for n, f in (("SOURCE_OR_SPEC_DECISION", "S"), ("MANAGER_ASSURANCE_OR_RECORDING", "M"), ("OWNER_POLICY_OR_APPOINTMENT", "W"), ("OPERATIONAL_QUALIFICATION", "O")) if f in holds) or "NO_HOLD_RECORDED"))
    if write:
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
