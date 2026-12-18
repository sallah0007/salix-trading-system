"""R115 item 6 (CODER_AUTHORED_EXECUTION; INDEPENDENTLY_DERIVED from the git file list, the closure-map CSV and a text scan of tests; REPRODUCIBLE_BY_MANAGER = YES): reconcile ALL 62 inventory rows ONE BY ONE against the tree at HEAD. For each row it re-derives (1) whether every code path and test path the closure map names is a tracked file, (2) for a row that names NO test, the tracked tests that import / name its code paths (a text scan), (3) for a row that names NO code, the reason read from the row itself (its hold letters and path kind), and (4) every named-but-unresolved symbol file with a tracked-file search for its stem. It decides NOTHING: a row with no code or no test is reported as such, never as covered. Run: python tools/r115_row_reconcile.py [--md] [--csv PATH]"""
import csv, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP = ROOT / "docs" / "closeout" / "TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv"
def tracked(root=ROOT): return set(subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")) - {""}
def stem(p): return pathlib.PurePosixPath(p).stem
def reconcile(rows, files, read):
    """pure over (rows, tracked file set, reader): the unit under test"""
    out = []; tests = sorted(f for f in files if f.startswith("tests/") and f.endswith(".py"))
    for r in rows:
        code = [x for x in r["code_paths_at_head"].split(";") if x]; tst = [x for x in r["test_files_at_head"].split(";") if x]; unres = [x for x in r["unresolved_symbol_files"].split(";") if x]
        miss_c = [x for x in code if x not in files]; miss_t = [x for x in tst if x not in files]
        imp = []
        if code and not tst:
            for c in code:
                mod = stem(c); imp += [t for t in tests if re.search(r"\b" + re.escape(mod) + r"\b", read(t))]
        imp = sorted(set(imp))
        holds = "".join(k for k, col in (("S", "hold_source_decision"), ("O", "hold_operational_qualification"), ("M", "hold_manager_act"), ("W", "hold_owner_appointment")) if r[col])
        unres_found = {u: sorted(f for f in files if stem(f) == stem(u) and f.endswith(".py")) for u in unres}
        if miss_c or miss_t: disp = "BROKEN_POINTER"
        elif not code and not tst: disp = "NO_CODE_NO_TEST"
        elif not code: disp = "NO_CODE_TESTS_ONLY"
        elif not tst: disp = "CODE_WITH_TEXT_SCAN_TESTS" if imp else "CODE_NO_TEST_FOUND"
        else: disp = "CODE_AND_TESTS"
        out.append(dict(row=r["row"], disposition=disp, code=len(code), tests=len(tst), missing_code=";".join(miss_c), missing_tests=";".join(miss_t), scanned_tests=len(imp), scanned_examples=";".join(imp[:3]), holds=holds or "-", unresolved=";".join(u + "=>" + (",".join(v) or "NO_TRACKED_FILE") for u, v in unres_found.items()) or "-", finish_trace=r["finish_trace_disposition"], candidate=r["implemented_candidate_subparts_present"]))
    return out
def main(argv):
    rows = list(csv.DictReader(open(MAP))); files = tracked(); rd = lambda p: (ROOT / p).read_text(errors="replace")
    res = reconcile(rows, files, rd)
    if "--md" in argv:
        print("| row | disposition | code | tests | scanned tests (text scan) | holds | unresolved symbol files | finish-trace | candidate subparts |\n|---|---|---|---|---|---|---|---|---|")
        for x in res: print("| %(row)s | %(disposition)s | %(code)d | %(tests)d | %(scanned_tests)d | %(holds)s | %(unresolved)s | %(finish_trace)s | %(candidate)s |" % x)
    elif "--csv" in argv:
        with open(argv[argv.index("--csv") + 1], "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
    else:
        import collections; c = collections.Counter(x["disposition"] for x in res); print(len(res), dict(sorted(c.items())))
        for x in res:
            if x["disposition"] != "CODE_AND_TESTS" or x["unresolved"] != "-": print("%(row)s %(disposition)s code=%(code)d tests=%(tests)d scanned=%(scanned_tests)d holds=%(holds)s unresolved=%(unresolved)s" % x)
if __name__ == "__main__": main(sys.argv[1:])
