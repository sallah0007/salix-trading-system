"""R115 item 6: the cross-interpreter fingerprint comparison, with EVERY run recorded and judged (CODER_AUTHORED_EXECUTION). The R114 test dropped an interpreter whose children failed (`if all(returncode == 0)`) and compared whatever survived, so a launched child that exited 9 while an alias of the same interpreter succeeded passed silently. `judge` is pure over the recorded runs and returns the problems; the test asserts there are none."""
import os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = "import sys;sys.path.insert(0,%r);from tests.trk_stage_a.test_r114_verifier import mkn;from stage_a.candidate_s3a import sim_daily_package as D;print('%%d.%%d' %% sys.version_info[:2], D._fp(mkn('RC-')))" % ROOT
def launch(py, n=2, env_path=None):
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}; env["PYTHONPATH"] = ROOT
    if env_path is not None: env["PATH"] = env_path
    runs = []
    for i in range(n):
        try: p = subprocess.run([py, "-B", "-c", SRC], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120); rc, out = p.returncode, p.stdout.strip()
        except Exception as e: rc, out = "EXC:" + type(e).__name__, ""
        parts = out.split(); runs.append(dict(py=py, run=i, rc=rc, version=parts[0] if len(parts) == 2 else None, digest=parts[1] if len(parts) == 2 else None, raw=out))
    return runs
def candidates():
    names = [x for x in ("python3.12", "python3.13") if shutil.which(x)]; return names + [sys.executable]
def judge(runs, expect_named=True):
    """problems (a list of strings); empty = every launched child exited 0, printed 'MAJOR.MINOR <64 hex>', the version matches a pythonX.Y name, runs of one interpreter VERSION agree, and (with two versions) the cross-version digests DIFFER"""
    bad = []; by = {}
    if not runs: return ["NO_RUNS"]
    for r in runs:
        if r["rc"] != 0: bad.append("EXIT:%s:%s:%s" % (r["py"], r["run"], r["rc"])); continue
        if r["version"] is None or not re.fullmatch(r"\d+\.\d+", r["version"]) or r["digest"] is None or not re.fullmatch(r"[0-9a-f]{64}", r["digest"]): bad.append("OUTPUT_SHAPE:%s:%s" % (r["py"], r["run"])); continue
        m = re.search(r"python(\d+\.\d+)$", os.path.basename(r["py"]))
        if expect_named and m and m.group(1) != r["version"]: bad.append("VERSION_NAME_MISMATCH:%s:%s!=%s" % (r["py"], m.group(1), r["version"]))
        by.setdefault(r["version"], []).append(r["digest"])
    for v, ds in by.items():
        if len(set(ds)) != 1: bad.append("UNSTABLE_WITHIN_VERSION:%s:%d_distinct_in_%d_runs" % (v, len(set(ds)), len(ds)))
        if len(ds) < 2: bad.append("TOO_FEW_RUNS:%s" % v)
    if len(by) >= 2 and len({ds[0] for ds in by.values()}) != len(by): bad.append("CROSS_VERSION_CONTROL_FAILED:digests_equal_across_versions")
    return bad
def collect():
    runs = []
    for py in candidates(): runs += launch(py)
    return runs
