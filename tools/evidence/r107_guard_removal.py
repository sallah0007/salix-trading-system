"""R107: each guard removed in a DISPOSABLE COPY must break an ASSERTION (CODER_AUTHORED_EXECUTION). Usage: python -B tools/evidence/r107_guard_removal.py [name-substring]. The checkout is never modified.
R105 flaw (Manager): ANY nonzero exit was labelled an assertion, so crashes, import errors and a KeyError in a test (`test_r105_commit.py:46`, `r['code']` on a successful revoke) counted as proof. R106 classifies the pytest outcome:
  STILL_PASSES            exit 0 (the guard is redundant or the test cannot fail)
  ASSERTION_BROKEN        every failing test reports AssertionError and nothing errored (the intended proof)
  CRASH_NOT_AN_ASSERTION  a failing test raised another exception (names listed), a collection/setup ERROR or a timeout: NOT evidence
  TARGET_NOT_FOUND        the text to remove is not in the file (stale harness case)
  BASELINE_FAILS          the UNMODIFIED copy already fails that test (harness or test broken, nothing is proven)
Each case also checks (1) the baseline passes on the unmodified copy and (2) RESTORATION: re-applying the inverse edit gives back the original bytes. Combined removals are a list of edits."""
import hashlib, os, re, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
C = "stage_a/candidate_s3a/"
RV = "stage_a/tracker/reverification.py"; CL = "tracker_component/claims.py"; OA = "stage_a/composer/order_authority.py"; BG = "stage_a/composer/build_gate.py"; QA = "stage_a/tracker/quant_intake_adapter.py"
CR = "stage_a/gateway/consumer_request.py"; SR = C + "sim_route.py"; SF = C + "sim_feed.py"; SN = C + "sim_numeric.py"; SD = C + "sim_durable_store.py"
T7 = lambda n: "tests/trk_stage_a/test_r107_%s.py" % n
CASES = [
 ("symmetric intent matching (key presence)", OA, "if set(a) != set(b): return False", "pass", T7("intake"), 1),
 ("owned snapshot in issue_order", OA, "rec = _copy.deepcopy(rec); lookups = _copy.deepcopy(lookups); canonical_bytes", "canonical_bytes", T7("intake"), 1),
 ("observer is not a winner (journal status)", "stage_a/coordination/object_store_journal.py", "return rec, \"OBSERVED\"", "return rec, \"WON\"", T7("intake"), 1),
 ("strict acknowledgement never invents a winner", OA, "if wrote is not None and strict_ack and au != \"WON\":", "if False:", T7("intake"), 1),
 ("guarded duty callback", "stage_a/tracker/strict_return.py", "if orig is not None and not hasattr(orig, \"_strict_return_guard\"):", "if False:", T7("status_return") + "::DutyCallback::test_12_a_callback_mutating_the_request_cannot_reach_reserve_or_consume", 1),
 ("order active at return", "stage_a/tracker/strict_return.py", "except Exception as e: self._hold(\"ORDER_NOT_ACTIVE_AT_RETURN_HELD\"", "except ZeroDivisionError as e: self._hold(\"ORDER_NOT_ACTIVE_AT_RETURN_HELD\"", T7("status_return"), 1),
 ("single payload reader (verify admitted bytes)", SF, "or raw != (\"x=%r;y=%r;%s\" % (float(x), float(y), tag)).encode(): raise", ": raise", T7("source"), 1),
 ("adopted prefix verified", SF, "r.adopt_published_prefix(i, prow[i][0]): self._verify_admitted(bar, x, y, av); continue", "r.adopt_published_prefix(i, prow[i][0]): continue", T7("source"), 1),
 ("source contract at resume", SF, "self._require_recovery(); self._check_source_contract(); AU.require_current(self.w.auth.evidence(), current_author", "self._require_recovery(); AU.require_current(self.w.auth.evidence(), current_author", T7("source"), 1),
 ("stored facts compared with the bound table", SF, "if ft is not None and (type(facts) is not dict or ft.get(bar) != tuple(sorted(facts.items()))): raise", "if False: raise", T7("facts"), 1),
 ("strict profile requires every port", SF, "if pf != \"SIM_STRICT_CONNECTED_V1\" or miss: raise", "if False: raise", T7("profile"), 1),
 ("final ML row compared (standalone)", C + "sim_ml_standalone.py", "if _got != _exp or repr(_got) != repr(_exp): RC.require", "if False: RC.require", T7("row"), 1),
 ("final ML row compared (augmented)", C + "sim_ml_composition.py", "if _got != _exp or repr(_got) != repr(_exp): RC.require", "if False: RC.require", T7("row"), 1),
 ("DOUBLE removal: both final-row checks", [(C + "sim_ml_standalone.py", "if _got != _exp or repr(_got) != repr(_exp): RC.require", "if False: RC.require", 1), (C + "sim_ml_composition.py", "if _got != _exp or repr(_got) != repr(_exp): RC.require", "if False: RC.require", 1)], None, None, T7("row"), 1),
 ("daily package: strict availability before the cutoff", C + "sim_daily_package.py", "b[0] <= cutoff and b[2] < cutoff", "b[0] <= cutoff and b[2] <= cutoff", T7("daily_package"), 1),
 ("daily package: missing stream holds the package", C + "sim_daily_package.py", "if missing: _hold(\"STREAM_MISSING_PACKAGE_HELD\"", "if False: _hold(\"STREAM_MISSING_PACKAGE_HELD\"", T7("daily_package"), 1),
]
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def replace_nth(s, old, new, n):
    i = -1
    for _ in range(n):
        i = s.find(old, i + 1)
        if i < 0: return None
    return s[:i] + new + s[i + len(old):]
def run_pytest(dst, test, timeout=420):
    xml = os.path.join(dst, "_r107.xml")
    try: r = subprocess.run([sys.executable, "-B", "-m", "pytest", test, "-q", "-p", "no:cacheprovider", "-x", "--junitxml=" + xml], cwd=dst, env={**os.environ, "PYTHONPATH": dst}, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: return 124, []
    kinds = []
    if os.path.exists(xml):
        import xml.etree.ElementTree as ET
        for tc in ET.parse(xml).getroot().iter("testcase"):
            for el in tc:
                if el.tag in ("failure", "error"): kinds.append((el.tag, (el.get("type") or el.get("message") or "").split(":")[0].strip().split(".")[-1]))
    return r.returncode, kinds
def classify(code, kinds):
    """STILL_PASSES / ASSERTION_BROKEN (every failure is an AssertionError and none is an <error>) / CRASH_NOT_AN_ASSERTION (anything else, collection and setup errors, timeouts and exit codes other than 1)"""
    if code == 0: return "STILL_PASSES", ""
    if code == 124: return "CRASH_NOT_AN_ASSERTION", "timeout"
    if code != 1 or not kinds: return "CRASH_NOT_AN_ASSERTION", "pytest exit %d with no test failure record" % code
    bad = sorted({("error:" if t == "error" else "") + (n or "?") for t, n in kinds if t == "error" or n != "AssertionError"})
    if bad: return "CRASH_NOT_AN_ASSERTION", "failing test raised " + ",".join(bad)
    return "ASSERTION_BROKEN", ""
def main(only=None):
    for name, rel, old, new, test, nth in CASES:
        if only and only not in name: continue
        edits = rel if isinstance(rel, list) else [(rel, old, new, nth)]
        tmp = tempfile.mkdtemp(prefix="r107_mut_"); dst = os.path.join(tmp, "repo")
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        orig = {r_: open(os.path.join(dst, r_)).read() for r_, _, _, _ in edits}
        bcode = run_pytest(dst, test)[0]
        if bcode != 0: print("%s\tBASELINE_FAILS\t" % name); shutil.rmtree(tmp, ignore_errors=True); continue
        applied = []; missing = False
        for r_, o_, n_, k_ in edits:
            f = os.path.join(dst, r_); t = replace_nth(open(f).read(), o_, n_, k_)
            if t is None: missing = True; break
            open(f, "w").write(t); applied.append((r_, o_, n_, k_))
        if missing: print("%s\tTARGET_NOT_FOUND\t" % name); shutil.rmtree(tmp, ignore_errors=True); continue
        label, why = classify(*run_pytest(dst, test))
        for r_ in orig: open(os.path.join(dst, r_), "w").write(orig[r_])      # RESTORATION: write the saved originals back, require byte equality with the checkout AND the baseline test passing again
        restored = all(open(os.path.join(dst, r_), "rb").read() == open(os.path.join(ROOT, r_), "rb").read() for r_ in orig) and run_pytest(dst, test)[0] == 0
        print("%s\t%s\t%s\trestored=%s" % (name, label, why, restored)); sys.stdout.flush(); shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else None)
