"""R57 amendment 7 scoped mutation sweep: the common health commit/coverage invariant (Core token + conditional completion + reaffirm), the grow-only known stored scope, the token on every owning caller and the direct-reverify hold.
Each mutant is applied ONE at a time to its own file, the amendment-5/6/7 tests are run, the file is restored. A surviving mutant is a finding. Run ALONE (it rewrites source files): never in parallel with another sweep.
DOCUMENTED EQUIVALENT (not listed): `tok = core.request_reverification(sub, work[sub])` -> `tok = None` in run_stored_value_pass: the maintenance call then issues its own request before any read; only the pass-level trigger record and a window of two journal appends differ, with no outcome difference."""
import os, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
T = ["tests/trk_stage_a/test_r57_amend8_b14_writers.py", "tests/trk_stage_a/test_r57_amend7_b14_commit.py", "tests/trk_stage_a/test_r57_amend6_b14_health.py", "tests/trk_stage_a/test_r57_amend5_b14.py"]
TC, SV, RV, SC = "stage_a/core/tracker_core.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/reverification.py", "stage_a/tracker/stored_scope.py"
M = [
 (TC, 'if token is not None and promotable and self._superseded(st, subject, token): raise', 'if False: raise'),
 (TC, 'promotable = l1 != "FAIL" and l2_status != "FAIL" and (l2_requirement != "REQUIRED" or l2_status == "PASS")', 'promotable = False'),
 (TC, 'return st["reverify"].get(subject, 0) != token or', 'return st["reverify"].get(subject, 0) < token or'),          # amendment 8 text
 (TC, 'or st["untok"].get(subject, 0) > token', 'or False'),          # amendment 8 text: an UNTOKENED Health record after the request blocks
 (TC, 'or st["untok"].get(subject, 0) > token', 'or st["untok"].get(subject, 0) > 0'),
 (TC, 'return self._commit(lambda st: (st.seq + 1,', 'return self._commit(lambda st: (0,'),
 (TC, 'if self._superseded(st, subject, token) or not self._covered(st, subject, covers, False): return False, None', 'if not self._covered(st, subject, covers, False): return False, None'),
 (TC, 'prior = self._replay(token - 1)["health"].get(subject)', 'prior = self._replay()["health"].get(subject)'),
 (TC, '"basis": self._basis(st, subject), **({} if token is None else {"token": token}), ', '"basis": self._basis(st, subject), '),
 (SV, 'if not note_known(store, body["materialization_hash"], {k}): raise Refusal', 'if False: raise Refusal'),
 (SV, 'if overall.startswith("VERIFIED") and not recorded:', 'if False:'),
 (SV, 'keys = sorted(listed | led | anchor | ({req_key} if req_key else set()))', 'keys = sorted(listed)'),
 (SV, 'keys = sorted(listed | led | anchor | ({req_key} if req_key else set()))', 'keys = sorted(listed | anchor | ({req_key} if req_key else set()))'),
 (SV, 'recorded = note_known(store, mh, known | grown)', 'recorded = True'),
 (SV, '    if token is None: token = _block_during_evaluation(core, feature_key.key())\n    allv = verify_all_stored_segments', '    token = None\n    allv = verify_all_stored_segments'),
 (SV, '    if token is None: token = _block_during_evaluation(core, feature_key.key())\n    r = verify_all_stored_segments', '    token = None\n    r = verify_all_stored_segments'),
 (SV, 'series_hash=series_hash, requested=bindings, anchor=', 'series_hash=series_hash, anchor='),
 (SV, 'if k == req_key: out[k] = _verify_segment(found, journal, store, feature_key, requested, got[0], fetch, series_hash, base); continue', 'pass'),
 (RV, 'and prototype_held(core, feature_key.key(), store, body["materialization_hash"]):\n', 'and False:\n'),
 (RV, 'return scope_known(store, mh) is not False', 'return scope_known(store, mh) is True'),
 (RV, '    if token is None: token = core.request_reverification(feature_key.key(), "SCHEDULED")', '    if token is None: token = 1'),
 (SC, 'except Exception: return None, None', 'except Exception: return set(), None'),
 (SC, 'if not (type(v) is dict and set(v) == {"keys"}', 'if not (type(v) is dict'),
 (SC, 'if keys <= cur: return True', 'if True: return True'),
]
from tests.trk_stage_a import sweep_harness as SH          # R57 amendment 8: evidence-quality harness (no timeout/collection credit; clean nonempty baseline AND final; assertion vs exception)
def main(): return SH.sweep(M, T, label="amend7")
if __name__ == "__main__": sys.exit(main())
