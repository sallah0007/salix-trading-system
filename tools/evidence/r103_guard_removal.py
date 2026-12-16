"""R103: each guard removed in a DISPOSABLE COPY must break an assertion (CODER_AUTHORED_EXECUTION). Usage: python -B tools/evidence/r103_guard_removal.py  (copies the repo to a temp dir; the checkout is never edited)"""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CASES = [
 ("native insertion refusal", "stage_a/candidate_s3a/sim_prerequisites.py", "            if not native: raise Refusal(key, code=\"SIM_PREREQ_STORE_INSERTION_NOT_NATIVE_HELD\")", "            if False: raise Refusal(key, code=\"SIM_PREREQ_STORE_INSERTION_NOT_NATIVE_HELD\")", "tests/trk_stage_a/test_r103_atomic.py", None, None),
 ("joint check", "stage_a/candidate_s3a/sim_prerequisites.py", "    if pb: raise Refusal(\"joint\", code=prefix", "    if False: raise Refusal(\"joint\", code=prefix", "tests/trk_stage_a/test_r103_joint.py", None, None),
 ("record shape validation", "stage_a/tracker/verification/stateful_verifier.py", "    if type(record) is not dict: return [\"record_not_a_dict\"]", "    return []\n    if type(record) is not dict: return [\"record_not_a_dict\"]", "tests/trk_stage_a/test_r103_materialization.py", None, None),
 ("handoff snapshot comparison", "stage_a/tracker/pipeline.py", "        elif canonical_bytes(rec) != _snap: raise IntegrityFailure(", "        elif False: raise IntegrityFailure(", "tests/trk_stage_a/test_r103_materialization.py", None, None),
 ("strict mode expectation", "stage_a/candidate_s3a/sim_feed.py", "        if mode is not expect: raise Refusal(", "        if False: raise Refusal(", "tests/trk_stage_a/test_r103_strict.py", None, None),
 ("strict mode lock", "stage_a/candidate_s3a/sim_recording.py", "if name == \"strict_loss\" and self.__dict__.get(\"_mode_locked\")", "if False and self.__dict__.get(\"_mode_locked\")", "tests/trk_stage_a/test_r103_strict.py", None, None),
 ("numeric challenge growth", "stage_a/candidate_s3a/sim_numeric.py", "LENGTHS = (30, 64, 128, 256, 512)", "LENGTHS = (30,)", "tests/trk_stage_a/test_r103_numeric.py", None, None),
 ("numeric no-stand-in rule", "stage_a/candidate_s3a/sim_numeric.py", "    if var[\"status\"] == NO_ORACLE: return {\"status\": NO_ORACLE, \"prefix\": k, \"refusal_only\": fail, \"paths\": {}, \"prefix_varied\"", "    if False: return {\"status\": NO_ORACLE, \"prefix\": k, \"refusal_only\": fail, \"paths\": {}, \"prefix_varied\"", "tests/trk_stage_a/test_r103_numeric.py", None, None),
 ("trace pairing inside-condition requirement", "tools/r103_trace.py", "ok = wo >= 0 and gb >= 1 and ri >= 1 and", "ok = wo >= 0 and gb >= 1 and", "tests/trk_stage_a/test_r103_trace.py", None, None),
 ("per-item pass refusal", "stage_a/tracker/reverify_scheduler.py", "    except Exception as e: return PassItem(subject, trigger, \"REFUSED\", \"PASS_ITEM_FAILED_CLOSED:\" + type(e).__name__)", "    except KeyboardInterrupt as e: raise", "tests/trk_stage_a/test_r103_materialization.py", None, None),
]
def main():
    for name, rel, old, new, test, _a, _b in CASES:
        tmp = tempfile.mkdtemp(prefix="r103_mut_"); dst = os.path.join(tmp, "repo")
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        f = os.path.join(dst, rel); s = open(f).read()
        if old not in s: print("%s\tTARGET_NOT_FOUND" % name); continue
        open(f, "w").write(s.replace(old, new))
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", test, "-q", "-p", "no:cacheprovider", "-x"], cwd=dst, env={**os.environ, "PYTHONPATH": dst}, capture_output=True, text=True)
        last = [l for l in r.stdout.splitlines() if l.strip()][-1] if r.stdout.strip() else r.stderr[-200:]
        print("%s\t%s\t%s" % (name, "ASSERTION_BROKEN" if r.returncode != 0 else "STILL_PASSES", last)); shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__": main()
