"""R57 amendment 8 scoped mutation sweep: the ONE coverage/token/freshness invariant across every owning writer. Uses the shared evidence-quality harness (clean nonempty baseline and final, no timeout/collection credit, assertion vs exception reported separately). DOCUMENTED REDUNDANT DEFENCES (removed from the list: each is covered by a second, independent mechanism, so the single removal is behaviourally equivalent): (a) `prior["basis"] != self._basis(...)` in reaffirm_health (the `hard` epoch/invalidation/reactivation marker rejects the same cases and more), (b) `st["hard"][key] = r.seq` on the EPOCH record itself (the basis check rejects every epoch advance; the marker is distinguishing for reactivation and for the dependency closure and is killed there), (c) the SEGMENTS mark in record_row_maintenance (`verify_feature(b, core)` writes the same mark through `_observe_scope`). Run ALONE; check `git status --short stage_a` afterwards."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_amend8_b14_writers.py", "tests/trk_stage_a/test_r57_amend7_b14_commit.py", "tests/trk_stage_a/test_r57_amend6_b14_health.py", "tests/trk_stage_a/test_r57_amend5_b14.py"]
TC, SV, RV, RS, RM, CO = "stage_a/core/tracker_core.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/reverification.py", "stage_a/tracker/reverify_scheduler.py", "stage_a/tracker/row_maintenance.py", "stage_a/tracker/composition.py"
M = [
 (TC, 'return set(st["cov"].get(subject, ())) <= cls._expand(covers, trust_exemption)', 'return True'),
 (TC, 'if "SEGMENTS" in c or ("L2_NOT_REQUIRED" in c and trust_exemption): c.add("L2")', 'if ("L2_NOT_REQUIRED" in c and trust_exemption): c.add("L2")'),
 (TC, 'or token in st["tokens"].get(subject, ()) or', 'or'),
 (TC, 'or st["untok"].get(subject, 0) > token', ''),
 (TC, 'st["hard"].get(subject, 0) > prior["seq"]', 'False'),
 (TC, 'or not self._covered(st, subject, prior.get("covers"))', ''),
 (TC, 'if self._superseded(st, subject, token) or not self._covered(st, subject, covers, False): return False, None', 'if self._superseded(st, subject, token): return False, None'),
 (TC, 'if promotable and not self._covered(st, subject, cov): raise', 'if False: raise'),
 (TC, 'if type(b.get("token")) is int: st["tokens"]', 'if False: st["tokens"]'),
 (RV, 'if core.required_coverage(subject) or core.known_scope_keys(subject): return True', 'if False: return True'),
 (RV, 'and prototype_held(core, subject, store, mh):\n', 'and False:\n'),
 (RV, 'if token is None: token = core.request_reverification(fk.key(), "SCHEDULED")          # R57 amendment 8', 'if False: token = core.request_reverification(fk.key(), "SCHEDULED")          # R57 amendment 8'),
 (RV, 'and prototype_held(core, feature_key.key(), store, body["materialization_hash"]):\n', 'and False:\n'),
 (RS, 'return "VERIFIED" if core.evaluation_completed(subject, token) else "PROBE_ONLY_HEALTH_HELD"', 'return "VERIFIED"'),
 (RS, 'feature_key=b.feature_key, now=now, max_age=max_age, token=token, l2_resolver=b.l2_resolver)', 'feature_key=b.feature_key, now=now, max_age=max_age, l2_resolver=b.l2_resolver)'),
 (CO, 'self._core.require_coverage(key, "L2")', 'pass'),
 (CO, 'anchor=self._core.known_scope_keys(key))', 'anchor=())'),
 (CO, 'covers=("SEGMENTS",))', 'covers=("SEGMENTS", "ROWS", "L2"))'),
 (SV, 'keys = sorted(listed | led | anchor |', 'keys = sorted(listed | led |'),
 (SV, 'if overall.startswith("VERIFIED") and stale:', 'if False:'),
 (SV, 'core.note_scope_keys(', '(lambda *a: None)('),
 (SV, 'if mark: core.require_coverage(', 'if False: core.require_coverage('),
 (SV, 'now, max_age, VERIFIER_ID, digest, token=token, covers=("SEGMENTS",))\n    return dict(r, result_digest=digest)\ndef _observe', 'now, max_age, VERIFIER_ID, digest, token=token, covers=("SEGMENTS", "ROWS"))\n    return dict(r, result_digest=digest)\ndef _observe'),
 (RM, 'covers=("ROWS", "SEGMENTS") if b.segments is not None else ("ROWS",)', 'covers=("ROWS",)'),
 (RM, 'core.require_coverage(b.feature_key.key(), "ROWS")', 'pass'),
]
def main(): return SH.sweep(M, T, label="amend8")
if __name__ == "__main__": sys.exit(main())
