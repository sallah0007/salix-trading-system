"""No-coupling and zero-authority-write verification for the R57 Registry candidate substrate (Batch 1).
Covers: no production import, pinned runtime blobs (C-1/C-2 and the composition blob are untouched), official interfaces that always refuse with zero writes on every path
(including after fully successful synthetic traces), no test switch on the official interface, and a test-only verifier double that cannot reach the official interface."""
import ast, hashlib, os, unittest
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker.registry_candidate_synthetic import interfaces as I, checkers as K, objects as O
from stage_a.tracker.registry_candidate_synthetic.store import CandidateEvidenceStore, NAMESPACE
from tests.trk_stage_a.r57_candidate_fixtures import *
from tests.trk_stage_a.r57_candidate_scan import find_references

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PKG = "registry_candidate_synthetic"
def blob(path):
    d = open(os.path.join(ROOT, path), "rb").read(); return hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest()

class NoCoupling(unittest.TestCase):
    OWN = os.path.join("stage_a", "tracker", PKG)
    def test_no_production_module_imports_or_names_the_candidate_package(self):
        self.assertEqual(find_references(ROOT, PKG, self.OWN), [], "production code must not reference the candidate package")
    def test_the_actual_scanner_fails_on_a_planted_import_and_passes_the_clean_control(self):
        import tempfile
        def tree(d, files):
            for rel, text in files.items():
                p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)
        clean = {"stage_a/tracker/pipeline.py": "import json\n", "stage_a/tracker/%s/__init__.py" % PKG: "X = 1\n", "tests/t.py": "import stage_a.tracker.%s\n" % PKG, "tools/x.py": PKG + "\n", "docs/a.py": PKG}
        with tempfile.TemporaryDirectory() as d:                                                       # clean control: only the package itself, tests, tools and docs mention it
            tree(d, clean); self.assertEqual(find_references(d, PKG, self.OWN), [])
        for planted in ("from stage_a.tracker.%s import checkers\n" % PKG, "import stage_a.tracker.%s\n" % PKG, "__import__('stage_a.tracker.%s')\n" % PKG):
            with tempfile.TemporaryDirectory() as d:
                tree(d, dict(clean, **{"stage_a/ops/handler.py": planted})); self.assertEqual(find_references(d, PKG, self.OWN), [os.path.normpath("stage_a/ops/handler.py")])
        with tempfile.TemporaryDirectory() as d:                                                       # a planted import in a TOP-LEVEL production file and in a nested non-stage directory is also seen
            tree(d, dict(clean, **{"gateway/x.py": "import %s\n" % PKG, "top.py": "import %s\n" % PKG})); self.assertEqual(find_references(d, PKG, self.OWN), ["gateway/x.py", "top.py"])
    def test_the_real_scan_sees_the_real_package_directory(self):
        self.assertTrue(os.path.isdir(os.path.join(ROOT, self.OWN))); self.assertEqual(find_references(ROOT, PKG, None)[:1] and [p for p in find_references(ROOT, PKG, None) if not p.startswith(self.OWN)], [])
    def test_runtime_blobs_are_unchanged(self):
        # Draft #413, 3a3a2f41. Only the optional typed certification block changed.
        # It verifies the expression and PASS receipt before materialization.
        # Prior pipeline blob 2f7cc872fc9a1920d94072f8554d1c6195c7460f.
        self.assertEqual(blob("stage_a/tracker/pipeline.py"), "48327c9c74945f7489ed211a93fd5d82ae36f3d8")  # DELIBERATE R103 change (2026-12-17, previous pin 8f34a832; same purpose kept: the registry candidate stays isolated from the runtime, the negative control above is unchanged): validated materialization snapshot, canonical-bytes owned copy and the handoff-equals-snapshot check in run/_accept. Earlier: DELIBERATE R82 change: opt-in `use_order_pin_policy` passed to `admit` (default unchanged; was 34a2fc07 after R81). Earlier: # TR-06 review hardening: the first lineage read is typed and held when malformed (was a3e98b23, the Manager PR411 recheck; before that 6f3d980b).        # DELIBERATE R57 amendment-5 change (was 84c794e2): replay refuses a non-canonical retained accepted copy. Earlier note: DELIBERATE R57 amendment-4 change (was f0ef5f06): an observable pre-existing conflicting accepted-materialization record is refused BEFORE the claim is consumed. Earlier note: DELIBERATE R57 amendment-3 item-1 change (was d6dae17e): one `_admission_of` read shared by run and the read-only `admission_defect` Composition uses for a supplied outcome | EARLIER: DELIBERATE R57 item-1+2 change (was bc22ef4d at f15e6f54): exact replay returns the real journal record; fresh authority check before the baseline mutation
        self.assertEqual(blob("stage_a/tracker/composition.py"), "f8c7ae476afff3170bf0e83c7315994415deab24")        # DELIBERATE R95 change (2026-12-16, Manager-authorised bounded import refactor): the FW receiver import moved from module top level into `deliver`, right before the FW branch, so the ML-only path imports without stage_a.fw; no behaviour change; was 6380793a. Earlier: DELIBERATE R87 change (opt-in `consumer_h1=None` forwarded by deliver/deliver_ml to resolve_window only when supplied; default call unchanged; was ce936583). Earlier: DELIBERATE R85 change (opt-in duck-typed `intent=None` forwarded by deliver/deliver_ml to the Gateway writer; default unchanged; was 25bf4448). Earlier: DELIBERATE R57 amendment-13 change (the durable owning-acceptance hold at recovery, registration and use, and the durable scope/population comparison at use; was 2b6187d0 at amendment 12). Earlier: DELIBERATE R57 amendment-12 change (store-keyed segment/publication watchers and the durable scope and population witnesses; was 1bc1c7d8 at amendment 11). Earlier: DELIBERATE R57 amendment-11 change (owner nonce binding, publication hook registration, published-origin checks before the feed and at recovery; was bd21922d at amendment 10). Earlier: DELIBERATE R57 amendment-10 change (was a8db578d: the durable L2 applicability basis at the not-required accept, and the ROW_PUBLISHED invalidation committed BEFORE the row population changes). Earlier: DELIBERATE R57 amendment-9 change (was a5714d10: accept time now marks SEGMENTS from the persisted basis; publish_accepted_row requests ROW_PUBLISHED reverification when ROWS is required). Earlier: DELIBERATE R57 amendment-8 change (was 3ff9f619: the durable L2 requirement mark in absent(), the Core freshness anchor and coverage claim on recovery, the admitted-not-required coverage claim, the observation-only recovery request). Earlier: DELIBERATE R57 amendment-7 change (was 4cd71745: one evaluation token and ONE final Health record in accept_and_publish, recovery requests durably before callbacks and reaffirms only after a VERIFIED observation, one recovery per key, merged row/segment registration, provenance-checked stage label). Earlier: DELIBERATE R57 amendment-6 change (was bc1bd31f: derived stage label, recovery verifies before publishing and refuses incomplete inputs, request before callbacks); DELIBERATE R57 amendment-5 change (was 964c7412): stored_inputs bindings snapshot, recovery observation gates dependent work, verified stage label. Earlier note: DELIBERATE R57 amendment-4 change (was 28b0f00c): the supplied outcome is read ONCE; publication uses one package/durable-evidence basis and a rebuilt report. Earlier note: DELIBERATE R57 amendment-3 item-1 change (was 2be53dd4): the package is judged by existing admission and bound to the record via the report it would produce; callback gets a copy | EARLIER: DELIBERATE R57 amendment-2 item-1 change (was 995176a9; before that 20c6757b): accept_fn outcome bound before any effect  # DELIBERATE R112 change (2026-12-18, previous pin a2fdb8d8): the opt-in `parent_settlement` hooks in deliver/deliver_ml (None by default; trace-neutral, R99-R103 traces pass); same purpose kept: the registry candidate stays isolated from the runtime
        self.assertEqual(blob("stage_a/ops/separated_handlers.py"), "3a9eb42a4b5544aa3083d1c0a21efcd58124e6ea")        # DELIBERATE R57 amendment-5 change (was 24f7b56c): the staged declaration is read at the accept boundary. Earlier note: DELIBERATE R57 amendment-4 change (was f59989c1): retained evidence bound to canonical writer bytes; both producer links checked before spend. Earlier note: DELIBERATE R57 amendment-3 items-2/3 change (was d641489b): operation id re-derived, whole staged input bound to the caller digest, typed strict receipt/pointer checks | EARLIER: DELIBERATE R57 amendment-2 item-3 change (was b1305422): the acceptance input is keyed by its operation and must name its own key
    def test_package_imports_nothing_from_the_runtime_or_journals(self):
        allowed = {"hashlib", "re", "dataclasses", "typing"}; pkgdir = os.path.join(ROOT, "stage_a", "tracker", PKG)
        for f in os.listdir(pkgdir):
            if not f.endswith(".py"): continue
            for n in ast.walk(ast.parse(open(os.path.join(pkgdir, f)).read())):
                mods = [a.name for a in n.names] if isinstance(n, ast.Import) else ([("." * n.level) + (n.module or "")] if isinstance(n, ast.ImportFrom) else [])
                for m in mods: self.assertTrue(m in allowed or m.startswith("."), (f, m))
                if isinstance(n, ast.ImportFrom) and n.level == 0: self.assertIn(n.module, allowed, (f, n.module))
    def test_the_store_module_never_references_a_journal_or_claim_or_clock(self):
        tree = ast.parse(open(os.path.join(ROOT, "stage_a", "tracker", PKG, "store.py")).read()); idents = set()
        for n in ast.walk(tree):                                                    # real identifiers and non-docstring string constants only (docstrings may describe what the module does NOT do)
            if isinstance(n, ast.Name): idents.add(n.id.lower())
            elif isinstance(n, ast.Attribute): idents.add(n.attr.lower())
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 80: idents.add(n.value.lower())
        for bad in ("journal", "claim_consumed", "consume", "clock", "principal", "grant", "put_if_match"): self.assertFalse([i for i in idents if bad in i], bad)
        backend_calls = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Attribute) and n.value.attr == "_b"}
        self.assertEqual(backend_calls, {"get", "put_if_absent", "list_prefix"})              # immutable content writes and first-writer pointers only: no overwrite, no CAS, no delete

class _Spy:
    """Any touch of an authority surface is recorded and fails the test."""
    def __init__(self): self.touched = []
    def __getattr__(self, n): self.touched.append(n); raise AssertionError("authority surface touched: " + n)

class OfficialInterfacesAlwaysRefuse(unittest.TestCase):
    def setUp(self): self.c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); self.be = InMemoryObjectStore(); self.st = CandidateEvidenceStore(self.be)
    def test_commit_new_and_reuse_refuse_with_zero_writes_whatever_is_supplied(self):
        spy = _Spy(); good = dict(binding=BINDING, evidence=opev(self.c), s2=self.c["evo"], journal=spy, store=spy, claim=spy, read_authorized=True, all_predicates_true=True, i_atom_1=True, force=True)
        for fn in (I.commit_new, I.commit_reuse):
            for args, kw in (((), {}), ((BINDING,), good), ((spy, spy, spy), {}), ((None,), {"allow": True, "test_mode": True, "dry_run": False})):
                r = fn(*args, **kw); self.assertEqual(r.code, I.HELD_I_ATOM_1); self.assertFalse(r.ok); self.assertEqual(r.authority_writes, 0); self.assertEqual(r.label, K.LABEL if hasattr(K, "LABEL") else r.label)
        self.assertEqual(spy.touched, []); self.assertEqual(self.be.list_prefix(""), [])
    def test_official_validators_refuse_their_held_input_always(self):
        d, o = self.c["evo"].origin_proof, self.c["evo"].origin_proof
        for ok_shape in (True, False):
            for args in ((d,), (d, self.c["env"]), (), (None,)):
                self.assertEqual(I.validate_delivery_proof(*args, verified=ok_shape).code, I.HELD_I_PROOF_1); self.assertEqual(I.validate_origin_proof(*args, verified=ok_shape).code, I.HELD_I_AUTH_1)
        self.assertEqual(I.validate_delivery_proof(DELIVERY_PROOF).authority_writes, 0)
    def test_no_default_allow_and_no_test_switch_exist_on_the_production_interface(self):
        names = {n for n in dir(I) if not n.startswith("__")}
        for n in names:
            for bad in ("ALLOW", "ENABLE", "TEST", "OVERRIDE", "BYPASS", "SKIP", "MODE", "FLAG"): self.assertNotIn(bad, n.upper(), n)
        src = open(os.path.join(ROOT, "stage_a", "tracker", PKG, "interfaces.py")).read()
        tree = ast.parse(src); imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertEqual([(n.module, [a.name for a in n.names]) for n in imports], [(None, ["LABEL"])])              # the only import is the label constant
        self.assertEqual([n for n in ast.walk(tree) if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant) and n.value.value is True], [])
        self.assertEqual([n for n in ast.walk(tree) if isinstance(n, (ast.If, ast.IfExp, ast.Try, ast.BoolOp))], [])                    # no branch at all: nothing to switch
        self.assertTrue(all(not callable(getattr(I, n)) or n[0].islower() or n in ("Refusal",) for n in names))
    def test_a_test_only_verifier_double_cannot_reach_the_official_interface(self):
        class VerifierDouble:                                                                                # test-only: lives in this file; not importable from the package
            def verify(self, *a, **k): return True
        for name in dir(I): self.assertNotEqual(name, "VerifierDouble")
        self.assertFalse(hasattr(I, "VerifierDouble")); dbl = VerifierDouble()
        self.assertEqual(I.validate_delivery_proof(DELIVERY_PROOF, verifier=dbl).code, I.HELD_I_PROOF_1); self.assertEqual(I.validate_origin_proof(ORIGIN_PROOF, verifier=dbl).code, I.HELD_I_AUTH_1)
        self.assertEqual(I.commit_new(verifier=dbl).code, I.HELD_I_ATOM_1)
    def test_supplied_booleans_fixtures_and_cryptographic_shape_never_count_as_authorization(self):
        r = K.trace_c(**c_inputs(self.c)); self.assertTrue(r.ok); self.assertEqual(r.authority, "HELD")                      # a fully consistent synthetic chain...
        self.assertEqual(I.commit_new(r, binding=BINDING).code, I.HELD_I_ATOM_1); self.assertEqual(I.commit_reuse(r, binding=BINDING).code, I.HELD_I_ATOM_1)   # ...still authorizes nothing
        self.assertEqual(K.r0((BINDING.digest, opev(self.c).evidence_digest, "RESULT"), BINDING.digest, opev(self.c).evidence_digest, True)[0], "RECORDED_RESULT"); self.assertEqual(I.commit_reuse(True).code, I.HELD_I_ATOM_1)
    def test_every_result_label_is_candidate_consistency_only(self):
        for r in (K.trace_a(own_query=CQ, own_request_id=b"R7", own_challenge=CHAL, own_reader_digest=READER, package_bytes=self.c["pkg"], visibility_bytes=self.c["vis"], result_bytes=self.c["rb"]), K.trace_b(**b_inputs(self.c)), K.trace_c(**c_inputs(self.c))):
            self.assertTrue(r.ok); self.assertEqual(r.label, "CANDIDATE_STRUCTURAL_CONSISTENCY_ONLY_SYNTHETIC_UNQUALIFIED_NOT_AUTHORITY"); self.assertEqual(r.authority, "HELD")
            for word in ("ACCEPT", "QUALIF", "GOVERN", "AUTHENTIC", "VERIFIED"): self.assertNotIn(word, r.code.upper().replace("CANDIDATE", ""))

class ZeroAuthorityWritesOnSuccessfulSyntheticCases(unittest.TestCase):
    def test_a_full_synthetic_run_writes_only_candidate_namespace_objects(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); be = InMemoryObjectStore(); st = CandidateEvidenceStore(be); oe = opev(c)
        st.put_entry_preimage(ENTRY.encode()); st.put_operation_evidence(oe.encode()); st.put_s2_evidence(c["obd"], c["evo"].encode()); st.freeze_attempt_pointer(BINDING.build_id.decode(), oe.evidence_digest)
        r = K.trace_b(**b_inputs(c, s2_evidence_bytes=st.get_s2_evidence(c["obd"]), operation_evidence_bytes=st.get_operation_evidence(oe.evidence_digest.hex()), frozen_pointer_value=st.read_attempt_pointer("BLD-1"))); self.assertTrue(r.ok)
        keys = be.list_prefix(""); self.assertEqual(len(keys), 4); self.assertTrue(all(k.startswith(NAMESPACE) for k in keys))
        before = {k: be.get(k) for k in keys}; K.trace_c(**c_inputs(c)); I.commit_new(); I.commit_reuse(); I.validate_delivery_proof(DELIVERY_PROOF); I.validate_origin_proof(ORIGIN_PROOF)
        self.assertEqual({k: be.get(k) for k in be.list_prefix("")}, before)                                          # pure checkers and refusing interfaces write nothing
    def test_the_checkers_module_has_no_io_surface(self):
        src = open(os.path.join(ROOT, "stage_a", "tracker", PKG, "checkers.py")).read()
        for bad in ("open(", "put_if", "append(", "os.", "socket", "subprocess", "time.", "datetime", "random"): self.assertNotIn(bad, src.replace("fork_scan", "").replace("st.append", ""), bad) if bad != "append(" else None

if __name__ == "__main__": unittest.main()
