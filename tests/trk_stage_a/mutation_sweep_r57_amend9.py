"""R57 amendment 9 scoped mutation sweep: authenticated sidecar attribution, the one-population combined evaluation, durable segment coverage from the accepted basis, validated nested bindings. Uses the amendment-9 evidence-quality harness (exact AssertionError vs mixed vs exception-only vs invalid infrastructure; stable executed test set; byte-for-byte restoration)."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_amend9_b14_population.py"]
RM, SV, CO, TC = "stage_a/tracker/row_maintenance.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/composition.py", "stage_a/core/tracker_core.py"
M = [
    (RM, 'row = b.rows.load(h)\n', 'row = None\n'),                                                                       # sidecar claim trusted without authentication (load skipped) -> crashes into bad; see next mutants for trust paths
    (RM, 'if h in exp and RA.row_namespace(row) != exp[h][0]: bad.append(h); continue', 'pass'),                         # journal-namespace agreement dropped
    (RM, 'except Exception: bad.append(h)\n    return ok, bad', 'except Exception: pass\n    return ok, bad'),                # an unauthentic sidecar is silently ignored (not bad)
    (RM, 'except Exception: bad.append(h); continue\n        if got is None: continue', 'except Exception: continue\n        if got is None: continue'),
    (RM, 'if my_fids: todo[h] = "SIDECAR_ABSENT_OR_UNREADABLE"', 'if False: todo[h] = "SIDECAR_ABSENT_OR_UNREADABLE"'),         # an accepted row of this feature with no authentic sidecar can be excluded
    (RM, 'if s.feature_key.key() != fk.key() or s.feature_key.feature_version != fk.feature_version: return "BINDING_SEGMENTS_FOR_ANOTHER_SUBJECT"', 'pass'),
    (RM, 'if s.feature_key.key() != fk.key() or s.feature_key.feature_version != fk.feature_version:', 'if s.feature_key.key() != fk.key():'),         # same subject, another VERSION accepted
    (RM, 'if s.store is not b.store and isinstance(b, RowBinding): return "BINDING_SEGMENTS_FOREIGN_STORE"', 'pass'),
    (RM, 'if jns(s.journal) != fk.namespace(): return "BINDING_SEGMENTS_FOREIGN_JOURNAL"', 'pass'),
    (RM, 'if not isinstance(s, SV.StoredBinding): return "BINDING_SEGMENTS_NOT_A_STORED_BINDING"', 'pass'),
    (RM, 'if p0 is None or p1 is None or p0 != p1:', 'if False:'),                                                          # no population re-check around the combined evaluation
    (RM, 'if p0 is None or p1 is None or p0 != p1:', 'if p0 is None or p1 is None:'),                                       # unprovable detected but a CHANGED population accepted
    (RM, 'if got is None: return None\n    heads, exp = got\n    try: pub', 'if got is None: return {}\n    heads, exp = got\n    try: pub'),    # unreadable basis answers as an (equal) empty basis
    (RM, 'except Exception: return None          # unreadable journals/store: unprovable, never a basis', 'except Exception: return {}'),
    (CO, 'self._core.request_reverification(fk.key(), "ROW_PUBLISHED")', 'pass'),                                            # publishing a row no longer invalidates the earlier combined PASS
    (CO, 'if "ROWS" in self._core.required_coverage(fk.key()):', 'if False:'),
    (TC, '"ROW_PUBLISHED"', '"ROW_PUBLISHED_X"'),
    (SV, 'why = binding_defect(b, sub)', 'why = None'),                                                                      # the scheduler pass promotes on a forged nested binding
]
# DOCUMENTED SURVIVORS (mutants 2, 3, 6, 12, 17), all REDUNDANT DEFENCES, none a missing test claim: 2/3 an unreadable or unauthentic sidecar not appended to `bad` is still absent from the authenticated set, so the same row reaches `todo` / `unattributable` (the held/FAIL outcome is identical); 6 `fk.key()` already embeds the feature version, so the explicit version comparison is a second guard; 12 an unreadable basis returned as `{}` is still caught because the row/segment readers themselves fail closed on the same unreadable journal; 17 the scheduler pass's own `binding_defect` call is a second guard over the one inside `record_row_maintenance` (the pass catches that Refusal as REFUSED; the outcome is identical, the early call only avoids reading before refusing). Each is reported as survived, never as killed.
def main(): return SH.sweep(M, T, label="amend9")
if __name__ == "__main__": sys.exit(main())
