"""R104: each guard removed in a DISPOSABLE COPY must break an assertion (CODER_AUTHORED_EXECUTION). Usage: python -B tools/evidence/r104_guard_removal.py  (copies the repo to a temp dir; the checkout is never edited)"""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP, SF, SR, SD, SS = "stage_a/candidate_s3a/sim_prerequisites.py", "stage_a/candidate_s3a/sim_feed.py", "stage_a/candidate_s3a/sim_recording.py", "stage_a/candidate_s3a/sim_durable_store.py", "stage_a/candidate_s3a/sim_sources.py"
X, REC, POS, JNT = "tests/trk_stage_a/test_r104_xproc.py", "tests/trk_stage_a/test_r104_recovery.py", "tests/trk_stage_a/test_r104_positive.py", "tests/trk_stage_a/test_r104_joint.py"
CASES = [
 ("durable condition inside the write transaction", SD, "                    cond(); self._pt(\"after_check\")", "                    self._pt(\"after_check\")", X),
 ("total loss of a witnessed decision hold", SR, "if cur is None and out is None and self.strict_loss and self._witnessed_total_loss(key): held(", "if False and self._witnessed_total_loss(key): held(", REC),
 ("connected recovery required at resume", SF, "        if self.connected and self.current_recovery() != \"ELIGIBLE\": raise Refusal(", "        if False: raise Refusal(", REC),
 ("connected mode lock on the Feed", SF, "    if name == \"connected\" and self.__dict__.get(\"connected\") and value is not True: raise", "    if False: raise", REC),
 ("positive-comparison gate (maintenance PASS)", "stage_a/tracker/reverification.py", "    if positive is not None and l2 == \"PASS\" and l1 != \"FAIL\" and _positive(", "    if False and _positive(", POS),
 ("positive-comparison gate fails closed on raise", "stage_a/tracker/reverification.py", "    except Exception as e: return \"POSITIVE_GATE_FAILED_CLOSED:\"", "    except KeyError as e: return \"POSITIVE_GATE_FAILED_CLOSED:\"", POS),
 ("connected joint lock", SP, "    if self.__dict__.get(\"connected\") and name in ConnectedMixin._CONNECTED_LOCKED and value is not self.__dict__.get(name): raise", "    if False: raise", JNT),
 ("connected readiness before any write", "stage_a/candidate_s3a/sim_ml_standalone.py", "        if self.connected and not (self.joint_strict is True", "        if False and not (self.joint_strict is True", JNT),
 ("fixture must be labelled", SS, "        if label != LABEL: raise", "        if False: raise", JNT),
 ("unappointed sources fail closed", SS, "    def expectation(self): raise Refusal(\"sources\", code=\"SIM_JOINT_SOURCES_UNAPPOINTED_HELD\")", "    def expectation(self): return {}", JNT),
 ("connected object never accepts LEGACY_ABSENT", "stage_a/candidate_s3a/sim_ml_standalone.py", "in ((\"ELIGIBLE\",) if self.connected else (\"ELIGIBLE\", \"LEGACY_ABSENT\"))", "in (\"ELIGIBLE\", \"LEGACY_ABSENT\")", JNT),
]
def main():
    for name, rel, old, new, test in CASES:
        tmp = tempfile.mkdtemp(prefix="r104_mut_"); dst = os.path.join(tmp, "repo")
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        f = os.path.join(dst, rel); s = open(f).read()
        if old not in s: print("%s\tTARGET_NOT_FOUND" % name); shutil.rmtree(tmp, ignore_errors=True); continue
        open(f, "w").write(s.replace(old, new, 1))
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", test, "-q", "-p", "no:cacheprovider", "-x"], cwd=dst, env={**os.environ, "PYTHONPATH": dst}, capture_output=True, text=True)
        last = [l for l in r.stdout.splitlines() if l.strip()][-1] if r.stdout.strip() else r.stderr[-200:]
        print("%s\t%s\t%s" % (name, "ASSERTION_BROKEN" if r.returncode != 0 else "STILL_PASSES", last)); shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__": main()
