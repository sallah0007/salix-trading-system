"""Negative controls for the R57 Registry candidate substrate (Batch 1). NOT collected by pytest (no test_ prefix).
Each mutation removes or weakens ONE protection in a copy-restored candidate source file, runs the candidate test files, and requires at least one failure (CAUGHT).
The file is restored from a copy in `finally` and its blob is re-verified; nothing mutated is ever committed.   Run: python tests/trk_stage_a/mutation_sweep_r57_registry_candidate.py"""
import hashlib, os, shutil, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PKG = os.path.join(ROOT, "stage_a", "tracker", "registry_candidate_synthetic")
TESTS = ["test_r57_registry_candidate_%s.py" % n for n in ("golden", "codec", "checkers", "store", "isolation", "manifest")]
def blob(p): return hashlib.sha1(open(p, "rb").read()).hexdigest()
CH, OB, WI, ST, IF = (os.path.join(PKG, n) for n in ("checkers.py", "objects.py", "wire.py", "store.py", "interfaces.py"))
M = [
 ("satisfies: drop equal-sequence hash check", CH, "        if e.seq == q.seq and e.head_hash != q.head_hash: return False\n", "        pass\n"),
 ("satisfies: allow lower sequence", CH, "if e is None or e.epoch != q.epoch or e.seq < q.seq: return False", "if e is None or e.epoch != q.epoch: return False"),
 ("exact_heads_equal: compare only sequence", CH, "return all(c.get(q.journal_id) == q for q in _entries(expected))", "return all(c.get(q.journal_id) is not None and c[q.journal_id].seq == q.seq for q in _entries(expected))"),
 ("fork_scan: never reports a fork", CH, "if is_fork_pair(a, b): return (a.journal_id, a.epoch, a.seq)", "if False: return (a.journal_id, a.epoch, a.seq)"),
 ("trace A: fork not rejected before STALE", CH, "    if fk is not None: return _fail(\"BASIS_FORK\", h)\n    if own_query.min_basis", "    if own_query.min_basis"),
 ("trace A: envelope binding to own request/challenge/reader dropped", CH, "if (env.request_id, env.challenge, env.reader_context_digest) != (own_request_id, own_challenge, own_reader_digest): return _fail(\"A2_ENVELOPE_BINDING_MISMATCH\", h)", ""),
 ("trace A: visibility bytes comparison dropped", CH, "if env.visibility_bytes != visibility_bytes: return _fail(\"A4_VISIBILITY_BYTES_MISMATCH\", h)   # bytes to bytes", ""),
 ("trace A: result digest check dropped", CH, "if result_digest(crd, vd, result_bytes) != env.result_digest: return _fail(\"A5_RESULT_DIGEST_MISMATCH\", h)", ""),
 ("trace A: replay accepted as current", CH, "if env.delivery_mode != 1 or pkg.origin_proof is not None: return _fail(\"A1_MODE_NOT_CURRENT\", h)", ""),
 ("trace A: searched_scopes vs request dropped (Y-26)", CH, "if variant.TAG == 3 and tuple(x.key() for x in variant.searched_scopes) != tuple(x.key() for x in own_query.required_scopes): return _fail(\"A6_SEARCHED_SCOPES_NOT_REQUEST\", h)", ""),
 ("trace A: stale-but-satisfied allowed (Y-24)", CH, "if satisfies(slot.vector, variant.required_basis): return _fail(\"A6_STALE_BUT_SATISFIED\", h)", ""),
 ("trace B: operation_evidence binding field not compared", CH, "if not (obd == expected_operation_binding_digest == ev.operation_binding_digest == oe.operation_binding_digest)", "if not (obd == expected_operation_binding_digest == ev.operation_binding_digest)"),
 ("trace B: origin attest check dropped", CH, "if ev.origin_attest_bytes != origin_attest(obd, sdd): return _fail(\"ORIGIN_MISMATCH\", h)", ""),
 ("trace B: frozen pointer check dropped", CH, "if oe.evidence_digest != frozen_pointer_value: return _fail(\"FROZEN_POINTER_MISMATCH\", h)", ""),
 ("trace B: companion digest check dropped", CH, "if sha(ev.companion_bytes) != ev.report_companion_digest: return _fail(\"COMPANION_MISMATCH\", h)", ""),
 ("trace B: query digest check dropped", CH, "if crd != ev.content_request_digest: return _fail(\"QUERY_DIGEST_MISMATCH\", h)", ""),
 ("trace B: absent originating evidence not a hold", CH, "operation_evidence_bytes=operation_evidence_bytes, frozen_pointer_value=frozen_pointer_value, originating_evidence=originating_evidence)\n    if miss: return miss\n    try:\n        OperationBinding.decode", "operation_evidence_bytes=operation_evidence_bytes, frozen_pointer_value=frozen_pointer_value)\n    if miss: return miss\n    try:\n        OperationBinding.decode"),
 ("trace C: original delivery digest not compared with the frozen one", CH, "if not (env.original_s2_delivery_digest == ev.s2_delivery_digest == oe.s2_delivery_digest): return _fail(\"ORIGIN_MISMATCH\", h)", ""),
 ("trace C: original request id not compared", CH, "if env.original_request_id != orig_env.request_id: return _fail(\"REQUEST_ID_MISMATCH\", h)", ""),
 ("trace C: replay binding to fresh challenge dropped", CH, "if (env.request_id, env.challenge, env.reader_context_digest) != (replay_request_id, replay_challenge, replay_reader_digest): return _fail(\"C1_REPLAY_BINDING_MISMATCH\", h)", ""),
 ("trace C: trace B not called", CH, "    if not b.ok: return Result(b.consistency, \"C4_TRACE_B:\" + b.code, HELD, h)\n", ""),
 ("R0: binding/evidence conflict ignored", CH, "if b != operation_binding_digest or e != evidence_digest: return (\"OP_ID_CONFLICT\", None)", ""),
 ("R0: read authorization ignored", CH, "if not read_authorized: return (\"UNAUTHORIZED\", None)", ""),
 ("P1-P9: missing key treated as true", CH, "out = {k: (state.get(k) is True) for k in need}", "out = {k: (state.get(k, True) is True) for k in need}"),
 ("wire: bool accepted as an integer", WI, "if isinstance(n, bool) or not isinstance(n, int):", "if not isinstance(n, int):"),
 ("wire: sort/duplicate check disabled", WI, "        if not a < b: raise CodecError(\"MALFORMED_ORDER\"", "        if False: raise CodecError(\"MALFORMED_ORDER\""),
 ("wire: trailing bytes accepted", WI, "if self.i != len(self.d): raise CodecError(\"MALFORMED_TRAILING\"", "if False: raise CodecError(\"MALFORMED_TRAILING\""),
 ("wire: profile regex anchors weakened ($ instead of \\Z)", WI, "rb\"\\A[A-Za-z0-9][A-Za-z0-9._-]*\\Z\"", "rb\"^[A-Za-z0-9][A-Za-z0-9._-]*$\""),
 ("objects: result digest omits the visibility digest", OB, "return sha(bstr(D_RESULT), hash256(content_request_digest), hash256(visibility_digest), result_bytes)", "return sha(bstr(D_RESULT), hash256(content_request_digest), result_bytes)"),
 ("objects: mode 1 may carry original_* fields", OB, "            if any(x is not None for x in t): raise CodecError(\"MALFORMED_FORBIDDEN_FIELD\", \"mode 1 forbids original_* fields\")", "            pass"),
 ("objects: has_origin not tied to delivery mode (encode)", OB, "if (self.origin_proof is not None) != (mode == 2): raise CodecError(\"MALFORMED_ORIGIN\", \"has_origin must be 1 iff delivery_mode is 2\")\n        return bstr", "return bstr"),
 ("objects: slot presence rule dropped", OB, "if absent_slot != (slot.vector is None): raise CodecError(\"MALFORMED_SLOT\", \"slot presence is wrong for tag %d\" % variant.TAG)", ""),
 ("objects: scope_heads vs basis journals rule dropped (encode)", OB, "if variant.TAG in (1, 3) and _heads_journals(variant.scope_heads) != _slot_journals(slot): raise CodecError(\"MALFORMED_CONSISTENCY\", \"scope_heads journals differ from the basis vector's\")\n    if variant.TAG == 3 and tuple(s.key() for s in variant.searched_scopes) != tuple(s.key() for s, _ in variant.scope_heads.items): raise CodecError(\"MALFORMED_CONSISTENCY\", \"searched_scopes differ from scope_heads\")\n    return u8", "return u8"),
 ("objects: derived block rule dropped", OB, "if (self.derived is not None) != (self.variant.TAG == 1): raise CodecError(\"MALFORMED_DERIVED\", \"a derived block exists for FOUND only\")", ""),
 ("objects: visibility class rule dropped", OB, "if (self.cls == 2) != (len(self.scopes) > 0): raise CodecError(\"MALFORMED_BOUND\", \"visible_scopes only for class 2 and then 1..64\")\n        return bstr(D_VIS)", "return bstr(D_VIS)"),
 ("objects: challenge bounds dropped", OB, "bstr(self.challenge, 16, 64, \"challenge\")", "bstr(self.challenge, 0, 4096, \"challenge\")"),
 ("store: s2 key/content binding check dropped", ST, "        if ev.operation_binding_digest != operation_binding_digest: raise StoreError(\"KEY_CONTENT_MISMATCH\", \"s2-evidence\")\n", ""),
 ("store: content hash not checked on read", ST, "        if sha(got[0]).hex() != digest_hex: raise StoreError(\"CORRUPT\", kind)\n", ""),
 ("store: pointer ignores the first writer", ST, "        if self._b.put_if_absent(key, evidence_digest): self.writes += 1; return evidence_digest, True\n", "        self._b.put_if_absent(key, evidence_digest); return evidence_digest, True\n"),
 ("store: different content silently accepted", ST, "        raise StoreError(\"CONFLICT_DIFFERENT_CONTENT\", kind)", "        return \"IDEMPOTENT\""),
 ("store: namespace isolation removed", ST, "NAMESPACE = \"r57-registry-candidate-synthetic/\"", "NAMESPACE = \"\""),
 ("interface: a commit result reports ok", IF, "    ok = False", "    ok = True"),
 ("interface: commit_new no longer refuses", IF, "    \"\"\"COMMIT_NEW: held on I-ATOM-1. Reads nothing, writes nothing.\"\"\"\n    return Refusal(HELD_I_ATOM_1)", "    \"\"\"COMMIT_NEW: held on I-ATOM-1. Reads nothing, writes nothing.\"\"\"\n    return Refusal(\"OK\")"),
 ("interface: refusal reports an authority write", IF, "self.authority_writes = 0", "self.authority_writes = 1"),
]
def main():
    survived, rows = [], []
    for name, path, old, new in M:
        src = open(path, encoding="utf-8").read(); assert src.count(old) == 1, "pattern not unique/absent: " + name
        before = blob(path); tmp = tempfile.mkdtemp(); backup = os.path.join(tmp, "orig"); shutil.copy2(path, backup)
        try:
            open(path, "w", encoding="utf-8").write(src.replace(old, new))
            r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"] + [os.path.join(ROOT, "tests", "trk_stage_a", t) for t in TESTS], capture_output=True, text=True, cwd=ROOT)
            tail = [l for l in r.stdout.splitlines() if l.startswith("FAILED")][:1]
            rows.append((name, "CAUGHT" if r.returncode != 0 else "SURVIVED", tail[0][7:110] if tail else ""))
            if r.returncode == 0: survived.append(name)
        finally:
            shutil.copy2(backup, path); shutil.rmtree(tmp)
        assert blob(path) == before, "restore failed for " + name
    for n, v, t in rows: print("%-9s %s  %s" % (v, n, t))
    print("\n%d mutations, %d caught, %d survived" % (len(rows), len(rows) - len(survived), len(survived)))
    return 1 if survived else 0
if __name__ == "__main__": sys.exit(main())
