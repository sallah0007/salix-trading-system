"""R57 amendment 7 scoped mutation sweep: the common health commit/coverage invariant (Core token + conditional completion + reaffirm), the grow-only known stored scope, the token on every owning caller and the direct-reverify hold.
Each mutant is applied ONE at a time to its own file, the amendment-5/6/7 tests are run, the file is restored. A surviving mutant is a finding. Run ALONE (it rewrites source files): never in parallel with another sweep.
DOCUMENTED EQUIVALENT (not listed): `tok = core.request_reverification(sub, work[sub])` -> `tok = None` in run_stored_value_pass: the maintenance call then issues its own request before any read; only the pass-level trigger record and a window of two journal appends differ, with no outcome difference."""
import os, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
T = ["tests/trk_stage_a/test_r57_amend7_b14_commit.py", "tests/trk_stage_a/test_r57_amend6_b14_health.py", "tests/trk_stage_a/test_r57_amend5_b14.py"]
TC, SV, RV, SC = "stage_a/core/tracker_core.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/reverification.py", "stage_a/tracker/stored_scope.py"
M = [
 (TC, 'if token is not None and promotable and self._superseded(st, subject, token): raise', 'if False: raise'),
 (TC, 'promotable = l2_status == "PASS" and l1 != "FAIL"', 'promotable = False'),
 (TC, 'if st["reverify"].get(subject, 0) != token: return True', 'if st["reverify"].get(subject, 0) < token: return True'),
 (TC, 'return h is not None and h["seq"] > token and not (type(h.get("token")) is int and h["token"] < token)', 'return False'),
 (TC, 'return h is not None and h["seq"] > token and not (type(h.get("token")) is int and h["token"] < token)', 'return h is not None and h["seq"] > token'),
 (TC, 'return self._commit(lambda st: (st.seq + 1,', 'return self._commit(lambda st: (0,'),
 (TC, 'if self._superseded(st, subject, token): return False, None', 'if False: return False, None'),
 (TC, 'prior = self._replay(token - 1)["health"].get(subject)', 'prior = self._replay()["health"].get(subject)'),
 (TC, '"basis": self._basis(st, subject), **({} if token is None else {"token": token})}', '"basis": self._basis(st, subject)}'),
 (SV, 'if not note_known(store, body["materialization_hash"], {k}): raise Refusal', 'if False: raise Refusal'),
 (SV, 'if overall.startswith("VERIFIED") and not recorded:', 'if False:'),
 (SV, 'keys = sorted(listed | led | ({req_key} if req_key else set()))', 'keys = sorted(listed)'),
 (SV, 'keys = sorted(listed | led | ({req_key} if req_key else set()))', 'keys = sorted(listed | ({req_key} if req_key else set()))'),
 (SV, 'recorded = note_known(store, mh, known)', 'recorded = True'),
 (SV, '    if token is None: token = _block_during_evaluation(core, feature_key.key())\n    bindings = SI.snap_bindings(bindings)', '    token = None\n    bindings = SI.snap_bindings(bindings)'),
 (SV, '    if token is None: token = _block_during_evaluation(core, feature_key.key())\n    r = verify_all_stored_segments', '    token = None\n    r = verify_all_stored_segments'),
 (SV, 'fetch=fetch, series_hash=series_hash, requested=bindings)', 'fetch=fetch, series_hash=series_hash)'),
 (SV, 'if k == req_key: out[k] = _verify_segment(found, journal, store, feature_key, requested, got[0], fetch, series_hash, base); continue', 'pass'),
 (RV, 'and scope_known(store, body["materialization_hash"]) is not False: return res, state', 'and False: return res, state'),
 (RV, 'and scope_known(store, body["materialization_hash"]) is not False: return res, state', 'and scope_known(store, body["materialization_hash"]) is True: return res, state'),
 (RV, '    if token is None: token = core.request_reverification(feature_key.key(), "SCHEDULED")', '    if token is None: token = 1'),
 (SC, 'except Exception: return None, None', 'except Exception: return set(), None'),
 (SC, 'if not (type(v) is dict and set(v) == {"keys"}', 'if not (type(v) is dict'),
 (SC, 'if keys <= cur: return True', 'if True: return True'),
]
def run():
    return subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *T], cwd=ROOT, capture_output=True, text=True, timeout=240, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")).returncode
def main():
    base = run(); print("BASELINE rc=%d" % base); assert base == 0; bad = 0
    for i, (f, a, b) in enumerate(M):
        p = ROOT / f; o = p.read_text()
        if o.count(a) < 1: print("MUTANT %d PATTERN NOT FOUND: %s" % (i, a[:70].replace("\n", " "))); bad += 1; continue
        try: p.write_text(o.replace(a, b, 1)); k = run() != 0
        except subprocess.TimeoutExpired: k = True
        finally: p.write_text(o)
        print("mutant %2d %s  %s" % (i, "KILLED  " if k else "SURVIVED", a[:70].replace("\n", " "))); bad += (not k)
    print("FINAL rc=%d" % run()); print("%d mutants, %d not killed" % (len(M), bad)); return 1 if bad else 0
if __name__ == "__main__": sys.exit(main())
