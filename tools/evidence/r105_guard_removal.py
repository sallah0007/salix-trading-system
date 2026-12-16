"""R105: each guard removed in a DISPOSABLE COPY must break an assertion (CODER_AUTHORED_EXECUTION). Usage: python -B tools/evidence/r105_guard_removal.py  (copies the repo to a temp dir; the checkout is never edited). `nth` selects the n-th textual occurrence."""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
C = "stage_a/candidate_s3a/"
SP, SF, SD, SS, SM, SC, SI, SN = (C + x for x in ("sim_prerequisites.py", "sim_feed.py", "sim_durable_store.py", "sim_sources.py", "sim_ml_composition.py", "sim_composite.py", "sim_integrated.py", "sim_numeric.py"))
RV = "stage_a/tracker/reverification.py"
DEC, REC, COM, POS, JND = ("tests/trk_stage_a/test_r105_%s.py" % x for x in ("decision", "recovery_effect", "commit", "positive", "joined"))
CASES = [
 ("stable double read of the joint decision", SP, "a = read(); b = read(); return a, a == b", "a = read(); return a, True", DEC, 1),
 ("recovery gate inside the insertion condition", SM, "            if self.connected and self.f.current_recovery() != \"ELIGIBLE\": raise Refusal(REQ_ML", "            if False: raise Refusal(REQ_ML", REC, 1),
 ("recovery gate at the effect guard (REDUNDANT LAYER: the insertion condition re-checks inside the same put, so a single removal passes)", SM, "\n        if self.connected and self.f.current_recovery() != \"ELIGIBLE\": raise Refusal(REQ_ML", "\n        if False: raise Refusal(REQ_ML", REC, 1),
 ("recovery gate before Composite.run (REDUNDANT LAYER: the consume guard also holds, so a single removal passes)", SC, "        if getattr(self.c, \"connected\", False) and self.f.current_recovery() != \"ELIGIBLE\": _held(", "        if False: _held(", REC, 1),
 ("recovery gate before the seal", SC, "        if getattr(self.c, \"connected\", False) and self.f.current_recovery() != \"ELIGIBLE\": _held(", "        if False: _held(", REC, 2),
 ("DOUBLE removal: effect guard AND insertion condition gates", [(SM, "            if self.connected and self.f.current_recovery() != \"ELIGIBLE\": raise Refusal(REQ_ML", "            if False: raise Refusal(REQ_ML", 1), (SM, "\n        if self.connected and self.f.current_recovery() != \"ELIGIBLE\": raise Refusal(REQ_ML", "\n        if False: raise Refusal(REQ_ML", 1)], None, None, REC, 1),
 ("DOUBLE removal: Composite.run gate AND the consume effect gates", [(SM, "            if self.connected and self.f.current_recovery() != \"ELIGIBLE\": raise Refusal(REQ_ML", "            if False: raise Refusal(REQ_ML", 1), (SM, "\n        if self.connected and self.f.current_recovery() != \"ELIGIBLE\": raise Refusal(REQ_ML", "\n        if False: raise Refusal(REQ_ML", 1), (SC, "        if getattr(self.c, \"connected\", False) and self.f.current_recovery() != \"ELIGIBLE\": _held(", "        if False: _held(", 1)], None, None, REC, 1),
 ("read-only expectation mapping", SS, "types.MappingProxyType(dict(exp))", "dict(exp)", REC, 1),
 ("delattr lock on connected names", SP, "def _locked_delattr(self, name):\n    if self.__dict__.get(\"connected\") and name in ConnectedMixin._CONNECTED_LOCKED: raise", "def _locked_delattr(self, name):\n    if False: raise", REC, 1),
 ("typed identity/scope before SQLite conversion", SD, "if (x is None and need_ident) or (x is not None and (type(x) is not str or not x)): raise", "if False: raise", REC, 1),
 ("failed commit is a typed not-applied hold", SD, "if rolled: raise Refusal(\"store\", code=\"SIM_DURABLE_COMMIT_FAILED_NOT_APPLIED_HELD\") from e", "if rolled: return", COM, 1),
 ("BEGIN IMMEDIATE (entry exclusion)", SD, "self._c.execute(\"BEGIN IMMEDIATE\")", "self._c.execute(\"BEGIN\")", COM, 1),
 ("required positive gate on the scheduled/pinned path", RV, "    ex = None\n    positive = _effective(positive, store)\n", "    ex = None\n", POS, 1),
 ("required positive gate on the accepted path", RV, "        positive = _effective(positive, store)\n        if positive is not None and l2", "        if positive is not None and l2", POS, 1),
 ("required gate binds the raw series digest", SN, "if self._dg(series) != adm[2]: return", "if False: return", POS, 1),
 ("order-sensitive challenge", SN, "        a = _adversarial(mf, list(series))\n        if a:", "        a = None\n        if a:", POS, 1),
 ("issuer store through compose_connected", SF, "expect_strict_loss=True, issuer_store=issuer_store)", "expect_strict_loss=True)", JND, 1),
]
def replace_nth(s, old, new, n):
    i = -1
    for _ in range(n):
        i = s.find(old, i + 1)
        if i < 0: return None
    return s[:i] + new + s[i + len(old):]
def main():
    for name, rel, old, new, test, nth in CASES:
        tmp = tempfile.mkdtemp(prefix="r105_mut_"); dst = os.path.join(tmp, "repo")
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        edits = rel if isinstance(rel, list) else [(rel, old, new, nth)]; missing = False
        for r_, o_, n_, k_ in edits:
            f = os.path.join(dst, r_); s = open(f).read(); t = replace_nth(s, o_, n_, k_)
            if t is None: missing = True; break
            open(f, "w").write(t)
        if missing: print("%s\tTARGET_NOT_FOUND" % name); shutil.rmtree(tmp, ignore_errors=True); continue
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", test, "-q", "-p", "no:cacheprovider", "-x"], cwd=dst, env={**os.environ, "PYTHONPATH": dst}, capture_output=True, text=True)
        last = [l for l in r.stdout.splitlines() if l.strip()][-1] if r.stdout.strip() else r.stderr[-200:]
        print("%s\t%s\t%s" % (name, "ASSERTION_BROKEN" if r.returncode != 0 else "STILL_PASSES", last)); sys.stdout.flush(); shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__": main()
