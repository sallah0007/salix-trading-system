"""R57 amendment 10 scoped mutation sweep (run ALONE, serially): the durable applicability basis and its re-resolution at every fresh promotion, the healthy-capable Core guard, invalidation before row publication, row-reader store provenance, and the sweep harness itself."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_amend10_b14_renewal.py", "tests/trk_stage_a/test_r57_amend9_b14_population.py", "tests/trk_stage_a/test_r57_amend8_b14_writers.py"]
TH = ["tests/trk_stage_a/test_r57_amend10_sweep_harness.py"]
TC, RV, RS, CO, RM, SHF = "stage_a/core/tracker_core.py", "stage_a/tracker/reverification.py", "stage_a/tracker/reverify_scheduler.py", "stage_a/tracker/composition.py", "stage_a/tracker/row_maintenance.py", "tests/trk_stage_a/sweep_harness.py"
M = [
    (TC, 'promotable = l1 != "FAIL" and l2_status != "FAIL" and (l2_requirement != "REQUIRED" or l2_status == "PASS")', 'promotable = l2_status == "PASS" and l1 != "FAIL"'),          # NOT_APPLICABLE is no longer healthy-capable
    (TC, 'if covers is not None and "L2_NOT_REQUIRED" in covers and (l2_basis is None or tuple(l2_basis) != st["l2app"].get(subject)): raise', 'if False: raise'),
    (TC, '(l2_basis is None or tuple(l2_basis) != st["l2app"].get(subject))', '(l2_basis is None)'),
    (TC, 'if cur != (scope_ref, contract_ref): raise Refusal(subject, code="L2_BASIS_CHANGE_REFUSED")', 'if False: raise Refusal(subject, code="L2_BASIS_CHANGE_REFUSED")'),
    (TC, 'elif k == "L2_BASIS": st["l2app"].setdefault(b["subject"], (b["scope_ref"], b["contract_ref"]))', 'elif k == "L2_BASIS": st["l2app"][b["subject"]] = (b["scope_ref"], b["contract_ref"])'),
    (RV, 'if basis is None or core.known_scope_keys(subject) or set(core.required_coverage(subject)) - {"L2"}: return None', 'if basis is None or set(core.required_coverage(subject)) - {"L2"}: return None'),
    (RV, 'if basis is None or core.known_scope_keys(subject) or set(core.required_coverage(subject)) - {"L2"}: return None', 'if basis is None or core.known_scope_keys(subject): return None'),
    (RV, 'if scope_known(store, mh) is not False: return None\n    state, _why', 'pass\n    state, _why'),
    (RV, 'return basis if state == "NOT_REQUIRED_ADMITTED" else None', 'return basis'),
    (RV, 'if ex is None: return False', 'pass'),
    (RV, 'if ex is None: return res, state', 'pass'),
    (RV, 'covers=("L2_NOT_REQUIRED",), l2_basis=ex); return res, state', 'covers=("L2_NOT_REQUIRED",), l2_basis=("X", "Y")); return res, state'),
    (RS, 'token=token, l2_resolver=b.l2_resolver)', 'token=token)'),
    (RS, 'l2_resolver = rest[0] if len(rest) == 1 else None', 'l2_resolver = None'),
    (CO, 'self._core.require_coverage(key, "L2"); self._core.note_l2_basis(key, l2_applicability.scope_ref, l2_applicability.contract_ref)', 'pass'),
    (CO, 'self._core.require_coverage(key, "L2"); self._core.note_l2_basis(', 'self._core.note_l2_basis('),
    (CO, 'if rows_req: self._core.request_reverification(fk.key(), "ROW_PUBLISHED")', 'pass'),
    (CO, 'if rows_req or "ROWS" in self._core.required_coverage(fk.key()): self._core.request_reverification(fk.key(), "ROW_PUBLISHED")', 'pass'),
    (RM, 'if b.rows is not None and rs is not b.store: return "BINDING_ROW_READER_FOREIGN_STORE"', 'pass'),
    (RM, 'if getattr(fj(fk.namespace()), "_s", b.store) is not b.store: return "BINDING_ROW_JOURNALS_FOREIGN_STORE"', 'pass'),
    (RM, 'if store is not None and getattr(j, "_s", store) is not store: return None', 'pass'),
    (RM, 'todo[h] = "SIDECAR_NOT_AUTHENTIC" if h in badset else "SIDECAR_ABSENT_OR_UNREADABLE"', 'todo[h] = "SIDECAR_ABSENT_OR_UNREADABLE"'),
    (RM, 'except Exception: return None          # unreadable journals/store: unprovable, never a basis', 'except Exception: return {}'),
    (RM, 'if got is None: return None\n    heads, exp = got\n    try: pub', 'if got is None: return {}\n    heads, exp = got\n    try: pub'),
]
MH = [
    (SHF, 'elif sk: skipped += 1; skipped_ids.add(tid)', 'elif sk: passed += 1'),
    (SHF, 'return baseline is None or (r["ids"] == baseline["ids"] and r["skipped_ids"] == baseline["skipped_ids"])', 'return True'),
    (SHF, 'r["ids"] == baseline["ids"] and r["skipped_ids"] == baseline["skipped_ids"]', 'r["ids"] >= baseline["ids"]'),
    (SHF, 'p.write_bytes(m.encode("utf-8"))', 'p.write_text(m)'),
    (SHF, 'ob = p.read_bytes(); o = ob.decode("utf-8")', 'o = p.read_text(); ob = o.encode("utf-8")'),
    (SHF, 'if first == "assert" or first.startswith("assert "): return "AssertionError"', 'if "assert" in first: return "AssertionError"'),
    (SHF, 'return m.group(1).rsplit(".", 1)[-1] if m else "UNKNOWN"', 'return first.split(":")[0].split(" ")[0].rsplit(".", 1)[-1]'),
    (SHF, 'if any(t in INFRA for t in types) or errors:', 'if errors:'),
    (SHF, 'return dict(base, kind="CLEAN" if passed > 0 and not failed and not errors else "INVALID"', 'return dict(base, kind="CLEAN" if not failed and not errors else "INVALID"'),
]
# DOCUMENTED SURVIVORS (EQUIVALENT mutants, not missing tests): runtime `setdefault` -> overwrite in the L2_BASIS replay (note_l2_basis REFUSES a differing basis at write time, so two differing L2_BASIS events cannot exist in a journal written through the API; the first-wins replay is defence in depth against a hand-injected record); harness `write_bytes` -> `write_text` on POSIX (text mode does not translate the `\\r\\n` already held in the decoded text, so the bytes are identical; on a platform with newline translation the CRLF control test would detect it). Each is reported as survived, never as killed.
def main():
    a = SH.sweep(M, T, label="amend10-runtime"); b = SH.sweep(MH, TH, label="amend10-harness"); return max(a, b)
if __name__ == "__main__": sys.exit(main())
