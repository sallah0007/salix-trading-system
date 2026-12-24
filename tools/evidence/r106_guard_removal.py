"""R106: each guard removed in a DISPOSABLE COPY must break an ASSERTION (CODER_AUTHORED_EXECUTION). Usage: python -B tools/evidence/r106_guard_removal.py [name-substring]. The checkout is never modified.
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
T = lambda n: "tests/trk_stage_a/test_r106_%s.py" % n
CASES = [
 ("atomic provenance recheck in attach_provenance (revoked/expired)", CL, "self._verify_order(order_id, None, head.seq)      # R106", "None      # R106", T("intake"), 1),
 ("idempotent exact-retry check in attach_provenance", CL, "if {k: v for k, v in p.items() if k != \"seq\"} == body: return None, None", "if False: return None, None", T("intake"), 1),
 ("intent check in the strict intake adapter", QA, "intent_check(rr, oc, fail)", "None", T("intake"), 1),
 ("intent check in the build gate", BG, "intent_check(build_request, cons, lambda d, c: bad.append(c), require=False)", "None", T("intake"), 1),
 ("durable requirement record", RV, "store.put_if_absent(REQ_KEY", "store.put_if_absent(REQ_KEY + \"-unused\"", T("requirement"), 1),
 ("callable-only gate refused", RV, "getattr(gate, \"KIND\", None) != GATE_KIND or not callable(gate) or", "False or", T("requirement"), 1),
 ("resolver-bound exemption", SN, "if not self._resolve(\"exemption\", subject, reference)", "if False", T("requirement"), 1),
 ("provenance re-resolution at every use", SN, "if not self._resolve(\"provenance\", subject, adm[2], adm[3])", "if False", T("requirement"), 1),
 ("known-answer mismatch", SN, "return \"POSITIVE_KNOWN_ANSWER_MISMATCH\"", "pass", T("requirement"), 1),
 ("fence inside the declared as-of interval", CR, "CONSUMER_REQUEST_FENCE_OUTSIDE_THE_DECLARED_ASOF_INTERVAL", "CONSUMER_REQUEST_FENCE_IGNORED", T("gateway"), 1),
 ("run port comparison", CR, "if run != m.run:", "if False:", T("gateway"), 1),
 ("provider port comparison", CR, "if prov not in m.source_provider_constraints:", "if False:", T("gateway"), 1),
 ("receiver binds the returned object", SR, "if bad: raise Refusal(k, code=\"SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:\" + bad)", "pass", T("receiver"), 1),
 ("decoded observation verified before dependent effects", SF, "if have != want: raise Refusal(bar, code=\"SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_PLAN_HELD\")", "pass", T("source"), 1),
 ("source contract compared before the plan write", SF, "if c is not None and tuple(tuple(x) for x in self.steps) != tuple(tuple(x) for x in c): raise", "if False: raise", T("source"), 1),
 ("DOUBLE removal: fence AND run comparison", [(CR, "CONSUMER_REQUEST_FENCE_OUTSIDE_THE_DECLARED_ASOF_INTERVAL", "CONSUMER_REQUEST_FENCE_IGNORED", 1), (CR, "if run != m.run:", "if False:", 1)], None, None, T("gateway"), 1),
 ("BEGIN IMMEDIATE (entry exclusion; the R105 test now reports the actual value)", SD, "self._c.execute(\"BEGIN IMMEDIATE\")", "self._c.execute(\"BEGIN\")", "tests/trk_stage_a/test_r105_commit.py", 1),
]
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def replace_nth(s, old, new, n):
    i = -1
    for _ in range(n):
        i = s.find(old, i + 1)
        if i < 0: return None
    return s[:i] + new + s[i + len(old):]
def run_pytest(dst, test, timeout=420):
    xml = os.path.join(dst, "_r106.xml")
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
        tmp = tempfile.mkdtemp(prefix="r106_mut_"); dst = os.path.join(tmp, "repo")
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
