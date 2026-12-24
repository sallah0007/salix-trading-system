"""R70 separate exact-head CANDIDATE receipt (NOT part of, and not a repurposing of, the R57 row receipts). CODER_AUTHORED_EXECUTION: a Coder run of the candidate tests plus the digests of the exact files they cover.
usage: build <head_sha> <junit.xml> <collect.txt>  -> JSON on stdout;   verify <receipt.json> <junit.xml> <collect.txt> -> list of problems ([] = consistent). The verifier recomputes file digests and re-reads the junit/collect
files; it does not execute tests and is not independent evidence."""
import glob, hashlib, json, os, re, subprocess, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r57_row_receipts as R57
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def files():
    code = sorted(glob.glob(os.path.join(ROOT, "stage_a/candidate_s3a/*.py")) + glob.glob(os.path.join(ROOT, "stage_a/candidate_s3a/sim_fixtures/*.py")))
    tests = sorted(glob.glob(os.path.join(ROOT, "tests/trk_stage_a/test_r70_*.py"))) + [os.path.join(ROOT, "tests/trk_stage_a/r70_fixtures.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r76_wire_declaration.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r79_binding_snapshots.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r80_joint_snapshot.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r81_typed_program_echo.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r81_joint_aba.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_joint_authority.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_structure_intent.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r82_sealed_binding.py")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r83_%s.py" % n) for n in ("restore", "strict_route", "pins_basis", "structure_subexpr", "recording_policy")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r84_%s.py" % n) for n in ("route_effects", "restore_open", "fw_ml_bridge", "recording_strict", "typed_assurance", "receipt_strict", "c1_proof_fence")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r85_%s.py" % n) for n in ("route_intent", "receipts_replay", "strict_open", "recording_race", "calc_evidence", "root", "c1_recompute", "receipt_shapes")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r86_%s.py" % n) for n in ("calc_controls", "recording_integrity", "fw_ml_join", "write_interval", "feed", "c1_real_core")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r87_%s.py" % n) for n in ("restore_factory", "journal_chain", "authority", "feed_resume", "fw_ml_connected", "c1_four_routes", "feed_matrix")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r88_%s.py" % n) for n in ("effect_authority", "cli_chain", "fw_ml_types_causal", "calc_corpus24", "cross_store", "feed_matrix", "c1_obligation")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r89_%s.py" % n) for n in ("shared_authority", "feed_matrix", "approvals", "pre_seal", "cli_race", "fw_ml_forecast_time", "corpus_run_binding")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r90_%s.py" % n) for n in ("ml_composition", "report_recovery", "cli_processes", "matrix")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r91_%s.py" % n) for n in ("adoption", "effects", "cli_record", "approvals_authority", "arithmetic", "learned")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r92_%s.py" % n) for n in ("recording", "write_interval", "provider", "eight", "ancestry", "authority", "persistence_map", "c1", "bootstrap", "arithmetic")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r93_%s.py" % n) for n in ("recording_processes", "incremental", "probe_discrimination", "c1", "authority", "standalone")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r94_%s.py" % n) for n in ("authority", "provider", "recording", "feed_decision", "standalone", "discrimination")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r95_%s.py" % n) for n in ("isolation", "provider", "decision", "ancestry", "mlfeed", "recording_processes", "s1")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r96_%s.py" % n) for n in ("arithmetic", "evidence", "publisher", "ancestry", "recovery", "decision", "c1_controls")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r97_%s.py" % n) for n in ("sqrt", "c1_model", "witness", "ancestry", "publisher", "connected")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r98_%s.py" % n) for n in ("c1_model", "numeric", "ancestry", "integrated", "witness", "composite", "matrix_evidence")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r99_%s.py" % n) for n in ("c1_model", "composite", "effect_instant", "new_effect", "trace")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r100_%s.py" % n) for n in ("c1_model", "numeric", "decision_gate", "stored_values", "causal", "publication", "strict", "journal", "trace")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r101_%s.py" % n) for n in ("c1_model", "effect_boundary", "config", "numeric", "causal", "recording", "publication", "journal", "receipts", "trace")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r102_%s.py" % n) for n in ("c1_model", "publication", "effect", "ledger", "numeric", "range", "recording", "receipts", "journal", "crash", "trace")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r103_%s.py" % n) for n in ("c1_model", "atomic", "joint", "materialization", "strict", "numeric", "journal", "crash", "trace")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r104_%s.py" % n) for n in ("xproc", "recovery", "positive", "joint")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r105_%s.py" % n) for n in ("decision", "recovery_effect", "commit", "positive", "joined")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r106_%s.py" % n) for n in ("intake", "requirement", "gateway", "receiver", "source", "joined")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r107_%s.py" % n) for n in ("intake", "status_return", "source", "row", "facts", "profile", "daily_package")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r108_%s.py" % n) for n in ("adopted", "profile", "daily", "composition", "receipts")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r109_%s.py" % n) for n in ("late", "failed", "ledger", "recovery", "schedule")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r110_%s.py" % n) for n in ("connected", "issue", "ledger_schedule")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r111_%s.py" % n) for n in ("connected", "gate", "guards")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r112_%s.py" % n) for n in ("settlement", "recovery", "recall", "ledger")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r113_%s.py" % n) for n in ("v6", "ledger", "recall", "native")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r114_%s.py" % n) for n in ('validity', 'recall', 'restart', 'package', 'verifier', 'delivery', 'expectation', 'closure')] + [os.path.join(ROOT, "tests/trk_stage_a/r112_settlement_fixture.py"), os.path.join(ROOT, "tests/trk_stage_a/r114_restart_child.py")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r115_%s.py" % n) for n in ('attempt_time', 'acceptance_race', 'restart', 'authority', 'declared', 'ledger', 'schedule', 'verifier', 'rows')] + [os.path.join(ROOT, "tests/trk_stage_a/%s.py" % n) for n in ('r115_independent_chain', 'r115_proc', 'r115_restart_child', 'r115_interp')] + [os.path.join(ROOT, "tools/r115_row_reconcile.py")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r116_%s.py" % n) for n in ('time_source', 'removals', 'population', 'ledger', 'route_typed', 'purpose', 'profiles')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r117_%s.py" % n) for n in ('ledger', 'purpose', 'time_witness', 'cold_final')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r118_%s.py" % n) for n in ('time_marker', 'rendezvous', 'typed_pin', 'guard_identity', 'assoc_authority', 'idea_origin', 'typed_record', 'plan_shape', 'ledger_order', 'record_declared')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r119_%s.py" % n) for n in ('assoc_history', 'clock_commit', 'worker_identity', 'ledger_snapshot', 'local_reports', 'p4_receipt')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r120_%s.py" % n) for n in ('mixed_history', 'worker_prepared', 'cas_window', 'ledger_snapshot', 'local_reports', 'p4_receipt')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r121_%s.py" % n) for n in ('local_reports', 'atomic_commit')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r122_%s.py" % n) for n in ('atomic_store', 'row_acceptance', 'p4_declaration', 'ledger_current', 'consumer_evidence', 'local_reports')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r123_%s.py" % n) for n in ('legacy_scope', 'atomic_retry', 'atomic_continuity', 'consumer_value', 'consumer_feeds', 'ledger_callback', 'hygiene', 'local_reports', 'handoffs')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r124_%s.py" % n) for n in ('intent_authority', 'consumer_binding', 'obligations', 'paths', 'reports', 'approval_order', 'prefix', 'replay_commit')] + [os.path.join(ROOT, "tests/trk_stage_a/test_r125_%s.py" % n) for n in ('evidence_chain', 'wire_binding', 'source_resolution', 'settlement_effects', 'swapped_stores', 'requester_authority', 'manifest', 'reports')] + [os.path.join(ROOT, "tests/trk_stage_a/r123_consumer_child.py")] + [os.path.join(ROOT, f) for f in ("stage_a/composer/request_record.py", "stage_a/candidate_s3a/sim_route.py", "stage_a/candidate_s3a/sim_assembly.py", "stage_a/candidate_s3a/sim_ml_feed.py", "stage_a/candidate_s3a/sim_daily_package.py", "stage_a/candidate_s3a/sim_consumer_evidence.py", "stage_a/candidate_s3a/sim_local_reports.py", "stage_a/coordination/attempt_time.py", "stage_a/candidate_s3a/sim_attempt_time.py", "stage_a/storage/txn_contract.py", "stage_a/storage/authority_class.py", "stage_a/storage/object_store.py", "stage_a/coordination/attempt_time.py", "stage_a/candidate_s3a/sim_attempt_time.py", "stage_a/candidate_s3a/sim_durable_store.py", "stage_a/candidate_s3a/sim_feed.py", "stage_a/candidate_s3a/sim_consumer_evidence.py", "stage_a/candidate_s3a/sim_local_reports.py",)] + [os.path.join(ROOT, f) for f in ("stage_a/candidate_s3a/sim_daily_package.py", "stage_a/candidate_s3a/sim_settled_parent.py")] + [os.path.join(ROOT, f) for f in ("stage_a/gateway/response_issue.py", "stage_a/tracker/row_acceptance.py")] + [os.path.join(ROOT, f) for f in ("tools/r107_intake_worker.py", "stage_a/tracker/strict_return.py", "stage_a/coordination/object_store_journal.py", "tools/r104_xproc_worker.py", "stage_a/tracker/reverification.py", "stage_a/gateway/consumer_request.py", "stage_a/gateway/contracts.py", "tracker_component/claims.py", "stage_a/composer/order_authority.py", "stage_a/composer/build_gate.py", "stage_a/tracker/quant_intake_adapter.py")] + [os.path.join(ROOT, "tests/trk_stage_a/r102_controls.py")] + [os.path.join(ROOT, "tests/trk_stage_a/r97_connected.py"), os.path.join(ROOT, "tests/trk_stage_a/r93_proc.py"), os.path.join(ROOT, "tests/trk_stage_a/r91_world.py")] + [os.path.join(ROOT, "tests/trk_stage_a/test_r56_typed_certification.py"), os.path.join(ROOT, "tests/trk_stage_a/test_r56_typed_program_runtime.py")]
    tests += [p for p in sorted(glob.glob(os.path.join(ROOT, "tests/trk_stage_a/test_r12[6789]_*.py")) + glob.glob(os.path.join(ROOT, "tests/trk_stage_a/test_r130_*.py")) + glob.glob(os.path.join(ROOT, "tests/trk_stage_a/test_r131_*.py")) + glob.glob(os.path.join(ROOT, "tests/trk_stage_a/test_r132_*.py"))) if not p.endswith("_records.py")] + [os.path.join(ROOT, "tests/trk_stage_a/r126_clock.py"), os.path.join(ROOT, "tests/trk_stage_a/r126_dest.py")]      # R127: the R126/R127 tests are PART of the candidate selection (the R126 receipt selected none of its own tests)
    return [os.path.relpath(p, ROOT) for p in code + tests]
# R127: independent REQUIRED test files, written here and NOT derived from the receipt or the collection under test: a candidate run that collected none of them cannot verify
REQUIRED_TEST_FILES = ("tests/trk_stage_a/test_r126_decision_clock.py", "tests/trk_stage_a/test_r126_replay_conflicts.py", "tests/trk_stage_a/test_r126_reports.py", "tests/trk_stage_a/test_r126_tick_journal.py", "tests/trk_stage_a/test_r127_selected_version.py", "tests/trk_stage_a/test_r127_tick_recovery.py", "tests/trk_stage_a/test_r127_reports.py", "tests/trk_stage_a/test_r127_reactivation.py", "tests/trk_stage_a/test_r126_news_scenario.py", "tests/trk_stage_a/test_r128_storage.py", "tests/trk_stage_a/test_r128_intake.py", "tests/trk_stage_a/test_r128_reproof_binding.py", "tests/trk_stage_a/test_r129_journal.py", "tests/trk_stage_a/test_r129_intake.py", "tests/trk_stage_a/test_r129_selection.py", "tests/trk_stage_a/test_r130_requirement.py", "tests/trk_stage_a/test_r130_fence.py", "tests/trk_stage_a/test_r130_provenance.py", "tests/trk_stage_a/test_r130_news.py", "tests/trk_stage_a/test_r130_adapter.py", "tests/trk_stage_a/test_r129_news.py", "tests/trk_stage_a/test_r131_coverage.py", "tests/trk_stage_a/test_r131_requirement.py", "tests/trk_stage_a/test_r131_identity.py", "tests/trk_stage_a/test_r131_news.py", "tests/trk_stage_a/test_r132_timing.py", "tests/trk_stage_a/test_r132_due.py", "tests/trk_stage_a/test_r132_clone.py", "tests/trk_stage_a/test_r132_reader.py", "tests/trk_stage_a/test_r132_basis.py", "tests/trk_stage_a/test_r132_news.py")
def expected_population():
    """R128: the EXACT expected candidate population, derived by a FRESH `pytest --collect-only` of the test files this module selects (`files()`), independently of the receipt, the supplied collect file and the JUnit under test. A consistent disposable subset (a rebuilt receipt + junit + collect that omit tests) can no longer verify, because the population is re-derived from the real tree, not read from the evidence."""
    fs = [f for f in files() if os.path.basename(f).startswith("test_")]
    p = subprocess.run([sys.executable, "-B", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"] + fs, cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True)
    if p.returncode != 0: raise RuntimeError("independent collection failed: " + p.stdout[-300:] + p.stderr[-300:])
    return sorted(l.strip() for l in p.stdout.splitlines() if "::" in l and l.strip().startswith("tests/"))
def sha(p):
    with open(os.path.join(ROOT, p) if not os.path.isabs(p) else p, "rb") as f: return hashlib.sha256(f.read()).hexdigest()
def counts(junit):
    r = ET.parse(junit).getroot(); s = r if r.tag == "testsuite" else r.find("testsuite")
    return {k: int(s.get(k, 0)) for k in ("tests", "failures", "errors", "skipped")}
def build(head, junit, collect):
    return {"kind": "R70_CANDIDATE_RECEIPT", "derivation_class": "CODER_AUTHORED_EXECUTION", "covers": "candidate S-3a package and its own tests ONLY; not the R57 row receipts", "head": head, "binding": "RUNTIME_BOUND: the tests were EXECUTED at `head`; every covered file is digest-pinned, so a later head whose covered files hash identically is covered-file-identical, NOT re-executed there (hosted CI covers a later final tree separately)",
            "files": {p: sha(p) for p in files()}, "junit_sha256": sha(junit), "collect_sha256": sha(collect), "junit_counts": counts(junit),
            "collected": sorted(l.strip() for l in open(collect) if "::" in l),
            "test_files": sorted({l.strip().split("::")[0] for l in open(collect) if "::" in l}), "argv": R57.expected_argv(sorted({l.strip().split("::")[0] for l in open(collect) if "::" in l}), "<junit>")}
def parse_collect(collect):
    """R83: the SUPPORTED candidate collection format is exactly one `tests/<file>.py::[Class::]name` identity per non-blank line (the output of `pytest --collect-only -q` filtered on `::`): no summary line, no other text, no foreign path, no duplicate. -> (identities, problems)"""
    ids, bad = [], []
    for ln in open(collect).read().splitlines():
        ln = ln.strip()
        if not ln: continue
        if "::" not in ln or not (ln.startswith("tests/") and ".py::" in ln): bad.append("unsupported collection line: " + ln[:80]); continue
        ids.append(ln)
    if len(set(ids)) != len(ids): bad.append("duplicate collected identity")
    return ids, bad
def _git(*a):
    try: return subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError): return None
def verify_with_limits(receipt, junit, collect, *, expected_head=None, expected_tree=None, git=True, required=(), exact=False):
    """-> (problems, limits). `problems` empty = consistent. R83: the executed JUnit testcases must be EXACTLY the collected identities (the R57 loader: unique, status, totals, test-file classnames); the head must be a 40-hex non-zero commit id (and equal `expected_head` when the TRUSTED caller supplies it); when the head object exists locally every covered file's blob at that head must hash to the receipt's digest and the tree must equal `expected_tree` when supplied; when the object is missing the check is reported in `limits` (offline), never silently passed."""
    out, limits = [], []
    if receipt.get("kind") != "R70_CANDIDATE_RECEIPT": out.append("kind")
    for p, h in receipt["files"].items():
        try:
            if sha(p) != h: out.append("digest differs: " + p)
        except FileNotFoundError: out.append("missing: " + p)
    if set(receipt["files"]) != set(files()): out.append("file set differs from the current candidate file set")
    for rf in required:
        if not any(i.startswith(rf + "::") for i in receipt.get("collected", ())): out.append("required test file not collected: " + rf)
    if exact:      # R128: the receipt's population, the supplied collect file and the executed JUnit testcases must ALL equal the independently re-collected population
        want = expected_population(); got = set(receipt.get("collected", ())); wset = set(want)
        if got != wset: out.append("receipt population differs from the independently collected one: missing %d, extra %d" % (len(wset - got), len(got - wset)))
        try:
            ids, _bad = parse_collect(collect)
            if set(ids) != wset: out.append("collect file differs from the independently collected population: missing %d, extra %d" % (len(wset - set(ids)), len(set(ids) - wset)))
        except OSError: out.append("collect file unreadable")
    if sha(junit) != receipt["junit_sha256"]: out.append("junit digest")
    if sha(collect) != receipt["collect_sha256"]: out.append("collect digest")
    c = counts(junit)
    if c != receipt["junit_counts"]: out.append("junit counts")
    if c["failures"] or c["errors"]: out.append("failures or errors in junit")
    coll, bad = parse_collect(collect); out += bad
    if coll != receipt["collected"] and sorted(coll) != receipt["collected"]: out.append("collected list differs from the receipt")
    if len(coll) != c["tests"]: out.append("collected list differs from junit test count")
    if "test_files" in receipt:                                                    # R83 receipts record the source set and command; a collection from other files / another command is refused (older receipts have neither and are not rewritten)
        if sorted({i.split("::")[0] for i in coll}) != receipt["test_files"]: out.append("collected source set differs from the receipt's test_files")
        if receipt.get("argv") != R57.expected_argv(receipt["test_files"], "<junit>"): out.append("recorded command differs from the expected command for the source set")
    try: R57.load(junit, collected=coll)
    except R57.Invalid as e: out.append("junit/collection identity: " + str(e)[:160])
    head = receipt.get("head")
    if type(head) is not str or not re.fullmatch(r"[0-9a-f]{40}", head) or head == "0" * 40: out.append("head is not a 40-hex non-zero commit id")
    elif expected_head is not None and head != expected_head: out.append("head differs from the trusted expected head")
    elif git:
        if _git("cat-file", "-e", head + "^{commit}") is None: limits.append("OFFLINE_LIMIT: head object not present locally; covered blobs and tree at the head were not checked")
        else:
            for p, h in receipt["files"].items():
                blob = _git("show", "%s:%s" % (head, p))
                if blob is None: out.append("covered file absent at head: " + p)
                elif hashlib.sha256(blob).hexdigest() != h: out.append("covered blob at head differs: " + p)
            if expected_tree is not None and (_git("rev-parse", head + "^{tree}") or b"").decode().strip() != expected_tree: out.append("tree at head differs from the trusted expected tree")
    return out, limits
def verify(receipt, junit, collect, **kw): return verify_with_limits(receipt, junit, collect, **kw)[0]
def verify_candidate(receipt, junit, collect, **kw): return verify_with_limits(receipt, junit, collect, required=REQUIRED_TEST_FILES, exact=True, **kw)[0]      # R127: the full-candidate path with the INDEPENDENT required test files

# ---- R84 STRICT path: every expectation comes from OUTSIDE the receipt ------------------------------------------------------------------------------------------------
VERIFIED, INCOMPLETE, FAILED = "VERIFIED", "INCOMPLETE_OFFLINE", "FAILED"
EXIT = {VERIFIED: 0, FAILED: 1, INCOMPLETE: 3}                       # an offline/incomplete check is NEVER exit 0
REQUIRED_RECEIPT_KEYS = ("kind", "head", "files", "junit_sha256", "collect_sha256", "junit_counts", "collected", "test_files", "argv")
def skipped_identities(junit):
    r = ET.parse(junit).getroot(); out = []
    for tc in r.iter("testcase"):
        if tc.find("skipped") is not None: out.append("%s::%s" % (tc.get("classname"), tc.get("name")))
    return sorted(out)
def population_digest(ids): return hashlib.sha256("\n".join(sorted(ids)).encode("utf-8")).hexdigest()
def _shape_problems(receipt, junit, collect, expected):
    """R85: every strict input must have its exact shape (the Manager probe: a receipt with `test_files=None` raised TypeError)"""
    bad = []
    def strs(x): return type(x) is list and all(type(i) is str and i for i in x)
    for k in ("head", "tree", "population_sha256"):
        if type(expected[k]) is not str or not expected[k]: bad.append("expected %s is not a non-empty string" % k)
    for k in ("test_files", "argv"):
        if not strs(expected[k]) or not expected[k]: bad.append("expected %s is not a non-empty list of strings" % k)
    if not strs(expected["skips"]): bad.append("expected skips is not a list of strings")
    if type(expected["tests"]) is not int or expected["tests"] < 0: bad.append("expected tests is not a non-negative integer")
    for name, v in (("junit", junit), ("collect", collect)):
        if not isinstance(v, (str, os.PathLike)): bad.append(name + " is not a path")
    if "test_files" in receipt and not strs(receipt["test_files"]): bad.append("receipt test_files is not a list of strings")
    if "argv" in receipt and not strs(receipt["argv"]): bad.append("receipt argv is not a list of strings")
    if "skips" in receipt and not strs(receipt["skips"]): bad.append("receipt skips is not a list of strings")
    for k in ("head", "tree"):
        if k in receipt and type(receipt[k]) is not str: bad.append("receipt %s is not a string" % k)
    return bad
def verify_strict(receipt, junit, collect, *, expected):
    """-> {"status": VERIFIED | INCOMPLETE_OFFLINE | FAILED, "problems": [...], "limits": [...], "exit": int}. `expected` is supplied OUTSIDE the receipt (a Manager/Owner-held record): {head, tree, test_files, argv, skips, population_sha256, tests}. The receipt's own `test_files`/`argv`/counts are NEVER the reference: a receipt with a popped key, a changed skip with refreshed counts/digests, or a consistently REDUCED population is FAILED. A missing Git object (offline) is INCOMPLETE, never VERIFIED. Historical receipts (no strict keys) are read by `verify_with_limits` explicitly, not here."""
    out = []
    need = ("head", "tree", "test_files", "argv", "skips", "population_sha256", "tests")
    if type(expected) is not dict or any(k not in expected or expected[k] is None for k in need): return {"status": FAILED, "problems": ["expectation incomplete: " + ",".join(k for k in need if type(expected) is not dict or expected.get(k) is None)], "limits": [], "exit": 1}
    if type(receipt) is not dict: return {"status": FAILED, "problems": ["receipt is not an object"], "limits": [], "exit": 1}
    shape = _shape_problems(receipt, junit, collect, expected)                                       # R85: input SHAPES are typed before anything is read; a malformed input is FAILED, never an exception
    if shape: return {"status": FAILED, "problems": shape, "limits": [], "exit": 1}
    miss = [k for k in REQUIRED_RECEIPT_KEYS if k not in receipt]
    limits = []
    if miss: out.append("receipt lacks required strict keys (a historical format is not accepted on the strict path): " + ",".join(miss))
    else:
        try: probs, limits = verify_with_limits(receipt, junit, collect, expected_head=expected["head"], expected_tree=expected["tree"], git=True); out += probs
        except Exception as e: out.append("malformed receipt or evidence: " + type(e).__name__); limits = []
    limits = [] if miss else limits
    try:
        coll, _bad = parse_collect(collect); c = counts(junit); sk = skipped_identities(junit)
        if sorted({i.split("::")[0] for i in coll}) != sorted(expected["test_files"]): out.append("collected source set differs from the EXPECTED test files")
        if receipt.get("argv") != expected["argv"] or expected["argv"] != R57.expected_argv(sorted(expected["test_files"]), "<junit>"): out.append("recorded command differs from the EXPECTED command")
        if population_digest(coll) != expected["population_sha256"] or len(coll) != expected["tests"] or c["tests"] != expected["tests"]: out.append("collected population differs from the EXPECTED population")
        if sk != sorted(expected["skips"]) or c["skipped"] != len(expected["skips"]): out.append("skipped identities differ from the EXPECTED skips")
    except Exception as e: out.append("unreadable evidence: " + type(e).__name__)
    if receipt.get("head") != expected["head"]: out.append("head differs from the EXPECTED head")
    status = FAILED if out else (INCOMPLETE if limits else VERIFIED)
    return {"status": status, "problems": out, "limits": limits, "exit": EXIT[status]}

if __name__ == "__main__":
    if sys.argv[1] == "build":      # R128: a clean, NON-circular build: the supplied collect must equal a fresh independent collection before a receipt is written
        want = expected_population(); got = sorted(l.strip() for l in open(sys.argv[4]) if "::" in l)
        if got != want: print(json.dumps({"problems": ["collect file differs from the independently collected population: missing %d, extra %d" % (len(set(want) - set(got)), len(set(got) - set(want)))]})); sys.exit(1)
        print(json.dumps(build(sys.argv[2], sys.argv[3], sys.argv[4]), indent=1, sort_keys=True))
    elif sys.argv[1] == "verify-full":      # R127: the full-candidate verification with the independent required test files
        probs, limits = verify_with_limits(json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4], required=REQUIRED_TEST_FILES, exact=True); print(json.dumps({"problems": probs, "limits": limits}, sort_keys=True)); sys.exit(1 if probs else 0)
    elif sys.argv[1] == "verify-strict":                                                       # verify-strict <receipt.json> <junit.xml> <collect.txt> <expected.json>
        res = verify_strict(json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4], expected=json.load(open(sys.argv[5]))); print(json.dumps(res, sort_keys=True)); sys.exit(res["exit"])
    else:                                                                                      # historical, explicit: prints problems AND limits; exit 1 on problems, 3 when only limits (offline) remain
        probs, limits = verify_with_limits(json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4]); print(json.dumps({"problems": probs, "limits": limits}, sort_keys=True)); sys.exit(1 if probs else 3 if limits else 0)
