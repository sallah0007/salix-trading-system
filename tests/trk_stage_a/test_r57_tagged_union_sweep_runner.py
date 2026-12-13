"""R57 evidence-runner controls for `mutation_sweep_r57_tagged_union.py` (CODER_AUTHORED_EXECUTION). A controlled temporary project + test fixture drives the REAL runner functions; every classifier outcome has a positive and a
negative control, the baseline is proven to gate the mutants, and the old console-line heuristic is reproduced to show why it was replaced."""
import os, shutil, sys, tempfile, subprocess
import pytest
from tests.trk_stage_a import mutation_sweep_r57_tagged_union as S

CALC = "N = 2\ndef f(x):\n    if not isinstance(x, int): raise ValueError('bad')   # GUARD\n    return int.__add__(x, 1) if isinstance(x, int) else x\ndef k():\n    return 1\n"
TESTS = '''import pytest, calc
def test_assert_kill():
    try: calc.f("a"); assert False, "guard missing"
    except ValueError: pass
def test_dnr_kill():
    with pytest.raises(ValueError): calc.f("a")
def test_value(): assert calc.f(1) == 2
def test_k(): assert calc.k() == 1
'''
@pytest.fixture
def work():
    d = tempfile.mkdtemp(prefix="sweepfix_")
    open(os.path.join(d, "calc.py"), "w").write(CALC); open(os.path.join(d, "test_calc.py"), "w").write(TESTS)
    yield d
    shutil.rmtree(d, ignore_errors=True)
def mut(name, new, old="    if not isinstance(x, int): raise ValueError('bad')   # GUARD\n"): return (name, "calc.py", old, new)
F = ["test_calc.py"]
def one(work, m, files=F, timeout=60): ok, base, res = S.run_sweep(work, files, [m], timeout=timeout); return ok, base, res[0]

def test_baseline_passes_and_assertion_and_did_not_raise_kills_are_assertion_class(work):
    ok, base, r = one(work, mut("guard removed", ""))
    assert ok and base["ok"] and base["summary"]["tests"] == 4
    assert r["status"] == S.ASSERTION and r["summary"]["assertion_failures"] >= 1
    assert "Failed" in r["summary"]["classes"]                                    # the pytest.raises 'DID NOT RAISE' is counted as assertion-class

def test_survivor_is_reported_and_blocks_overall_success(work):
    ok, base, r = one(work, mut("harmless", "    pass\n    if not isinstance(x, int): raise ValueError('bad')   # GUARD\n", "    if not isinstance(x, int): raise ValueError('bad')   # GUARD\n"))
    assert r["status"] == "SURVIVED" and not S.overall_ok(ok, [r])

def test_old_heuristic_mislabels_a_TypeError_but_the_new_classifier_does_not(work):
    only_exc = {"test_calc.py": "import calc\ndef test_x():\n    try: calc.f('a')\n    except ValueError: pass\ndef test_y(): assert calc.f(1) == 2\n"}
    open(os.path.join(work, "test_calc.py"), "w").write(only_exc["test_calc.py"])
    # the mutation makes the guarded call raise TypeError (not ValueError) INSIDE the test
    m = mut("guard replaced by TypeError-raising code", "    x + 1 if not isinstance(x, int) else None\n")
    old_src = open(os.path.join(work, "calc.py")).read(); open(os.path.join(work, "calc.py"), "w").write(old_src.replace(m[2], m[3]))
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "test_calc.py"], cwd=work, capture_output=True, text=True); out = p.stdout
    old_label = "SURVIVED" if p.returncode == 0 else ("KILLED_ASSERTION" if (" failed" in out and "error" not in out.split("\n")[-2]) else "KILLED_OTHER/ERROR")      # the REPLACED expression, verbatim
    open(os.path.join(work, "calc.py"), "w").write(old_src)
    assert old_label == "KILLED_ASSERTION"                                                        # reproduced: runtime exception labelled as assertion evidence
    ok, base, r = one(work, m)
    assert r["status"] == S.EXCEPTION and "TypeError" in r["summary"]["classes"] and not S.overall_ok(ok, [r])

def test_mixed_assertion_and_exception_failures_still_count_as_assertion_kill(work):
    both = ("guard removed AND k() broken", "calc.py", "    if not isinstance(x, int): raise ValueError('bad')   # GUARD\n    return int.__add__(x, 1) if isinstance(x, int) else x\ndef k():\n    return 1\n",
            "    return x\ndef k():\n    return 1 + 'a'\n")
    ok, base, r = one(work, both)
    assert r["summary"]["assertion_failures"] >= 1 and r["summary"]["exception_failures"] >= 1 and r["status"] == S.ASSERTION

def test_collection_error_is_error_not_a_kill(work):
    ok, base, r = one(work, mut("syntax error", "    def (:\n"))
    assert r["status"] == "ERROR" and not S.overall_ok(ok, [r])

def test_test_count_change_is_error(work):
    open(os.path.join(work, "test_calc.py"), "a").write("import calc\n@pytest.mark.parametrize('i', range(calc.N))\ndef test_p(i): assert True\n")
    m = ("changes parametrization", "calc.py", "N = 2\n", "N = 3\n")
    ok, base, r = one(work, m); assert ok and r["status"] == "ERROR"

def test_timeout_is_timeout_and_the_mutated_file_is_restored(work):
    m = mut("hang", "    while True: pass\n")
    ok, base, r = one(work, m, timeout=3)
    assert r["status"] == "TIMEOUT" and open(os.path.join(work, "calc.py")).read() == CALC

def test_pattern_missing_is_not_executed(work):
    ok, base, r = one(work, mut("absent", "x", old="NOT PRESENT"))
    assert r["status"] == "PATTERN_MISSING" and not S.overall_ok(ok, [r])

def test_failing_baseline_blocks_every_mutant_and_success(work):
    open(os.path.join(work, "test_calc.py"), "a").write("def test_broken_baseline(): assert 1 == 2\n")
    ok, base, res = S.run_sweep(work, F, [mut("guard removed", "")])
    assert not ok and not base["ok"] and res[0]["status"] == "NOT_EXECUTED_BASELINE_NOT_PASSING" and not S.overall_ok(ok, res)
    assert open(os.path.join(work, "calc.py")).read() == CALC                                     # nothing was mutated

def test_baseline_with_no_tests_or_collection_error_is_not_ok(work):
    ok, base, res = S.run_sweep(work, ["no_such_test_file.py"], [mut("guard removed", "")]); assert not ok and not base["ok"]
    open(os.path.join(work, "test_calc.py"), "w").write("import nonexistent_module_xyz\n")
    ok, base, res = S.run_sweep(work, F, [mut("guard removed", "")]); assert not ok and res[0]["status"].startswith("NOT_EXECUTED")

def test_empty_results_are_never_success(): assert not S.overall_ok(True, []) and not S.overall_ok(False, [dict(status=S.ASSERTION)])

@pytest.mark.parametrize("msg,kind", [("AssertionErrorLike: x", "exception"), ("AssertionErrorSub: x", "exception"), ("AssertionError", "assertion"), ("Failed: DID NOT RAISE <class 'V'>", "assertion"), ("Failedx: DID NOT RAISE", "exception"), ("assert 1 == 2", "assertion"), ("assert False", "assertion"), ("AssertionError: m\nassert False", "assertion"), ("Failed: DID NOT RAISE ValueError", "assertion"),
                                      ("TypeError: x", "exception"), ("Failed: x", "exception"), ("KeyError: 'a'", "exception"), ("", "exception"), (None, "exception"), ("Refusal: BAD", "exception")])
def test_failure_class_table(msg, kind): assert S.failure_class(msg)[0] == kind

def test_main_removes_its_temp_copy_on_every_exit_path(monkeypatch):
    seen = []; real = tempfile.mkdtemp
    monkeypatch.setattr(S.tempfile, "mkdtemp", lambda **k: seen.append(real(**k)) or seen[-1])
    monkeypatch.setattr(S, "run_sweep", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError): S.main()
    assert seen and not os.path.exists(seen[0])
    monkeypatch.setattr(S, "run_sweep", lambda *a, **k: (False, dict(ok=False, rc=1, summary=None), [dict(name="x", status="NOT_EXECUTED_BASELINE_NOT_PASSING")]))
    assert S.main() == 1 and not os.path.exists(seen[-1])


# ======================= integrity-contract additions (Manager 11:33): cached bytecode, skip population, token boundary ==========================
import hashlib, py_compile
def _seed_stale(d, old="VALUE = 1\n", new="VALUE = 2\n"):
    """calc.py holds NEW source but a pyc compiled from OLD same-size source with the SAME recorded mtime sits in __pycache__ (what -B alone would happily load)."""
    p = os.path.join(d, "calc.py"); open(p, "w").write(old); os.utime(p, (1700000000, 1700000000)); py_compile.compile(p)
    open(p, "w").write(new); os.utime(p, (1700000000, 1700000000))

def test_negative_control_B_alone_loads_the_stale_pyc(work):
    _seed_stale(work); r = subprocess.run([sys.executable, "-B", "-c", "import calc;print(calc.VALUE)"], cwd=work, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert r.stdout.strip() == "1"                                                                 # the reviewer's witness reproduced: -B stops writes, not reads

def test_run_pytest_executes_current_source_not_a_cache_seeded_stale_pyc(work):
    _seed_stale(work); open(os.path.join(work, "test_v.py"), "w").write("import calc\ndef test_v(): assert calc.VALUE == 2\n")
    rc, to, tail = S.run_pytest(work, ["test_v.py"], 60, os.path.join(work, "j.xml")); assert rc == 0 and not to and S.summarize_junit(os.path.join(work, "j.xml"))["executed"] == 1
    r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_v.py"], cwd=work, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert r.returncode == 1                                                                       # the same seed FAILS the test under -B alone: the control can fail

def test_run_sweep_baseline_and_mutants_use_current_source_with_a_seeded_cache(work):
    shutil.rmtree(work); os.makedirs(work); _seed_stale(work); open(os.path.join(work, "test_v.py"), "w").write("import calc\ndef test_v(): assert calc.VALUE == 2\n")
    ok, base, res = S.run_sweep(work, ["test_v.py"], [("value changed", "calc.py", "VALUE = 2\n", "VALUE = 3\n")])
    assert ok and base["ok"] and res[0]["status"] == S.ASSERTION                                  # baseline saw 2 (not the stale 1) and the same-size mutant was seen as 3

def test_copy_tree_excludes_caches_and_leaves_the_caller_tree_untouched(tmp_path):
    root = tmp_path / "root"; (root / "stage_a").mkdir(parents=True); _seed_stale(str(root / "stage_a"))
    pyc = [os.path.join(dp, f) for dp, _, fs in os.walk(root) for f in fs if f.endswith(".pyc")]; assert pyc
    before = [(p, hashlib.sha256(open(p, "rb").read()).hexdigest(), os.stat(p).st_mtime_ns) for p in pyc]
    tmp = tmp_path / "tmp"; tmp.mkdir(); S.copy_tree(str(root), str(tmp))
    assert os.path.isfile(tmp / "stage_a" / "calc.py") and not [f for _, _, fs in os.walk(tmp) for f in fs if f.endswith(".pyc")] and not [d for _, ds, _ in os.walk(tmp) for d in ds if d == "__pycache__"]
    assert before == [(p, hashlib.sha256(open(p, "rb").read()).hexdigest(), os.stat(p).st_mtime_ns) for p in pyc]       # caller caches unchanged

def test_all_skipped_baseline_is_not_a_baseline_and_no_mutant_runs(work):
    open(os.path.join(work, "test_calc.py"), "w").write("import pytest\n@pytest.mark.skip\ndef test_a(): assert False\n")
    ok, base, res = S.run_sweep(work, F, [mut("guard removed", "")])
    assert base["summary"]["tests"] == 1 and base["summary"]["skipped"] == 1 and base["summary"]["executed"] == 0 and rc_ok(base)
    assert not ok and not base["ok"] and res[0]["status"] == "NOT_EXECUTED_BASELINE_NOT_PASSING" and open(os.path.join(work, "calc.py")).read() == CALC
def rc_ok(base): return base["rc"] == 0                                                              # pytest exits 0 for an all-skipped run: rc alone is not sufficient

def test_legitimate_baseline_skips_are_allowed_and_reported(work):
    open(os.path.join(work, "test_calc.py"), "a").write("import pytest\n@pytest.mark.skip\ndef test_skipped(): assert False\n")
    ok, base, r = one(work, mut("guard removed", ""))
    assert ok and base["summary"]["skipped"] == 1 and base["summary"]["executed"] == 4 and r["status"] == S.ASSERTION and r["summary"]["skipped"] == 1 and r["summary"]["executed"] == 4

def test_a_mutant_that_skips_previously_executed_tests_is_error_not_a_clean_result(work):
    open(os.path.join(work, "test_calc.py"), "a").write("import pytest\n@pytest.mark.skipif(calc.k() == 2, reason='mutant switch')\ndef test_switch(): assert calc.k() == 1\n")
    m = ("k() switches the test to skipped", "calc.py", "def k():\n    return 1\n", "def k():\n    return 2\n")
    ok, base, r = one(work, m)
    assert ok and base["summary"]["skipped"] == 0 and r["status"] == "ERROR" and r["summary"]["skipped"] >= 1 and not S.overall_ok(ok, [r])

def test_setup_error_is_error_not_a_kill(work):
    open(os.path.join(work, "test_calc.py"), "a").write("import pytest\n@pytest.fixture\ndef boom():\n    import calc\n    if calc.k() == 2: raise RuntimeError('setup')\n    return 1\ndef test_uses_fixture(boom): assert True\n")
    r = one(work, ("k() breaks a fixture", "calc.py", "def k():\n    return 1\n", "def k():\n    return 2\n"))[2]
    assert r["status"] == "ERROR" and r["summary"]["errors"] >= 1

def test_exception_merely_named_AssertionError_is_not_assertion_evidence_with_real_pytest(work):
    open(os.path.join(work, "test_calc.py"), "w").write("import calc\nclass AssertionErrorLike(Exception): pass\nAssertionErrorLike.__module__ = 'builtins'\nclass AssertionErrorSub(AssertionError): pass\nAssertionErrorSub.__module__ = 'builtins'\n"
        "def test_like():\n    if calc.k() != 1: raise AssertionErrorLike('runtime fault')\ndef test_sub():\n    if calc.k() != 1: raise AssertionErrorSub('subclass')\n")
    ok, base, r = one(work, ("k() changed", "calc.py", "def k():\n    return 1\n", "def k():\n    return 2\n"))
    assert r["status"] == S.EXCEPTION and r["summary"]["assertion_failures"] == 0 and r["summary"]["exception_failures"] == 2 and not S.overall_ok(ok, [r])

def test_mixed_result_exposes_both_counts(work):
    r = one(work, ("guard removed AND k() broken", "calc.py", "    if not isinstance(x, int): raise ValueError('bad')   # GUARD\n    return int.__add__(x, 1) if isinstance(x, int) else x\ndef k():\n    return 1\n", "    return x\ndef k():\n    return 1 + 'a'\n"))[2]
    assert r["status"] == S.ASSERTION and r["summary"]["assertion_failures"] >= 1 and r["summary"]["exception_failures"] >= 1 and "TypeError" in r["summary"]["classes"]

# ======================= stable-population IDENTITY controls (Manager 12:27): equal totals must not hide a changed testcase set ==================
POP_CALC = "FLAG = False\nNAMES = ['a', 'b']\nVAL = 1\n"
def _pop_fixture(work, tests):
    open(os.path.join(work, "calc.py"), "w").write(POP_CALC.replace("\\\n", "\n")); open(os.path.join(work, "test_pop.py"), "w").write(tests)
    return ["test_pop.py"]
FLIP = ("FLAG flipped", "calc.py", "FLAG = False\n", "FLAG = True\n")

def test_unchanged_population_with_a_mutating_assertion_on_the_same_executed_test_is_a_kill(work):
    fl = _pop_fixture(work, "import pytest, calc\n@pytest.mark.skipif(calc.FLAG, reason='x')\ndef test_a(): assert calc.VAL == 1\n@pytest.mark.skipif(True, reason='always')\ndef test_s(): assert False\n")
    ok, base, res = S.run_sweep(work, fl, [("VAL changed", "calc.py", "VAL = 1\n", "VAL = 2\n")])
    r = res[0]; assert ok and base["summary"]["ids_ok"] and base["summary"]["skipped"] == 1 and base["summary"]["executed"] == 1
    assert r["status"] == S.ASSERTION and r["summary"]["collected_ids"] == base["summary"]["collected_ids"] and r["summary"]["skipped_ids"] == base["summary"]["skipped_ids"]

def test_unchanged_population_survivor_is_still_a_survivor(work):
    fl = _pop_fixture(work, "import calc\ndef test_a(): assert calc.VAL == 1\n")
    ok, base, res = S.run_sweep(work, fl, [("irrelevant", "calc.py", "NAMES = ['a', 'b']\n", "NAMES = ['a', 'b']  # same\n")]); assert res[0]["status"] == "SURVIVED"

def test_equal_count_skip_swap_is_error_even_though_the_mutant_asserts(work):
    """Manager's gap with REAL pytest: baseline test_a executes + test_b skips; the mutant skips test_a and newly executes test_b, which asserts. Totals are identical (2 tests, 1 executed, 1 skipped)."""
    fl = _pop_fixture(work, "import pytest, calc\n@pytest.mark.skipif(calc.FLAG, reason='a off')\ndef test_a(): assert True\n@pytest.mark.skipif(not calc.FLAG, reason='b off')\ndef test_b(): assert False, 'newly exercised'\n")
    ok, base, res = S.run_sweep(work, fl, [FLIP]); r = res[0]
    assert ok and (base["summary"]["tests"], base["summary"]["executed"], base["summary"]["skipped"]) == (2, 1, 1)
    assert (r["summary"]["tests"], r["summary"]["executed"], r["summary"]["skipped"]) == (2, 1, 1) and r["summary"]["assertion_failures"] == 1       # identical totals, an assertion exists ...
    assert r["status"] == "ERROR" and not S.overall_ok(ok, [r])                                                                                     # ... but the population changed: not evidence

def test_equal_count_collection_substitution_is_error(work):
    fl = _pop_fixture(work, "import pytest, calc\n@pytest.mark.parametrize('n', calc.NAMES)\ndef test_p(n): assert n != 'c'\n")
    ok, base, res = S.run_sweep(work, fl, [("NAMES substituted", "calc.py", "NAMES = ['a', 'b']\n", "NAMES = ['a', 'c']\n")]); r = res[0]
    assert ok and base["summary"]["tests"] == r["summary"]["tests"] == 2 and r["summary"]["skipped"] == 0 and r["summary"]["assertion_failures"] == 1
    assert r["status"] == "ERROR" and not S.overall_ok(ok, [r])

def test_identity_policy_is_fail_closed_for_missing_or_duplicated_identities(tmp_path, monkeypatch):
    xml = lambda body: '<?xml version="1.0"?><testsuites><testsuite>%s</testsuite></testsuites>' % body
    good = tmp_path / "g.xml"; good.write_text(xml('<testcase classname="m" name="t1"/><testcase classname="m" name="t2"><skipped/></testcase>'))
    sg = S.summarize_junit(str(good)); assert sg["ids_ok"] and sg["collected_ids"] == (("m", "t1"), ("m", "t2")) and sg["skipped_ids"] == (("m", "t2"),) and sg["executed"] == 1
    for label, body in (("duplicate", '<testcase classname="m" name="t1"/><testcase classname="m" name="t1"/>'), ("missing name", '<testcase classname="m"/>'), ("empty name", '<testcase classname="m" name=" "/>')):
        p = tmp_path / (label.replace(" ", "_") + ".xml"); p.write_text(xml(body)); assert S.summarize_junit(str(p))["ids_ok"] is False, label
    # an ambiguous BASELINE is not a baseline (synthetic junit through a stand-in run_pytest; real-pytest controls are the tests above)
    amb = tmp_path / "amb.xml"; amb.write_text(xml('<testcase classname="m" name="t1"/><testcase classname="m" name="t1"/>'))
    def fake(cwd, files, timeout, junit): shutil.copy(str(amb), junit); return 0, False, ""
    monkeypatch.setattr(S, "run_pytest", fake)
    ok, base, res = S.run_sweep(str(tmp_path), ["x"], [("m", "g.xml", "a", "b")]); assert not ok and not base["ok"] and res[0]["status"].startswith("NOT_EXECUTED")
    # an ambiguous MUTANT run is ERROR even with the baseline's totals
    calls = []
    def fake2(cwd, files, timeout, junit): calls.append(1); shutil.copy(str(good if len(calls) == 1 else amb), junit); return (0 if len(calls) == 1 else 1), False, ""
    monkeypatch.setattr(S, "run_pytest", fake2); (tmp_path / "t.txt").write_text("a")
    ok, base, res = S.run_sweep(str(tmp_path), ["x"], [("m", "t.txt", "a", "b")]); assert ok and res[0]["status"] == "ERROR"

def test_population_summary_is_reported_in_the_runner_output_fields(work):
    ok, base, r = one(work, mut("guard removed", "")); sm = r["summary"]
    assert sm["collected_ids"] == base["summary"]["collected_ids"] and len(sm["collected_ids"]) == sm["tests"] and sm["ids_ok"]

# ======================= malformed-evidence boundary (Manager 13:06): lossless identity, outcome-node integrity, credit only for executed tests ==============
def _xml(body): return '<?xml version="1.0"?><testsuites><testsuite>%s</testsuite></testsuites>' % body
def TC(cn, nm, *outcome): return '<testcase classname="%s" name="%s">%s</testcase>' % (cn, nm, "".join(outcome)) if cn is not None else '<testcase name="%s">%s</testcase>' % (nm, "".join(outcome))
SKIP = "<skipped/>"; FAILA = '<failure message="AssertionError: test"/>'; FAILT = '<failure message="TypeError: x"/>'; ERR = '<error message="boom"/>'
def _w(tmp_path, name, text): p = tmp_path / (name + ".xml"); p.write_text(text); return str(p)
def _sweep_with_reports(tmp_path, monkeypatch, base_body, mut_body):
    (tmp_path / "t.txt").write_text("a"); calls = []
    def fake(cwd, files, timeout, junit):
        calls.append(1); open(junit, "w").write(_xml(base_body if len(calls) == 1 else mut_body)); return (0 if len(calls) == 1 else 1), False, ""
    monkeypatch.setattr(S, "run_pytest", fake)
    return S.run_sweep(str(tmp_path), ["x"], [("m", "t.txt", "a", "b")])

def test_managers_witness_skipped_and_failure_on_the_same_testcase_is_error_not_a_kill(tmp_path, monkeypatch):
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, TC("suite", "test_a") + TC("suite", "test_b", SKIP), TC("suite", "test_a") + TC("suite", "test_b", SKIP, FAILA))
    assert ok and res[0]["status"] == "ERROR" and not S.overall_ok(ok, res)

def test_separator_collision_pairs_are_different_identities(tmp_path, monkeypatch):
    a = TC("suite", "test_a::param"); b = TC("suite::test_a", "param")
    sa, sb = [S.summarize_junit(_w(tmp_path, n, _xml(x))) for n, x in (("a", a), ("b", b))]
    assert sa["collected_ids"] != sb["collected_ids"] and S.population_digest(sa) != S.population_digest(sb) and sa["ids_ok"] and sb["ids_ok"]
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, a, b); assert ok and res[0]["status"] == "ERROR"            # a changed identity is never credited

@pytest.mark.parametrize("body", [TC(None, "test_a"), TC("", "test_a"), TC(" ", "test_a"), TC("suite", ""), TC("suite", "  ")], ids=["no-classname", "empty-classname", "blank-classname", "empty-name", "blank-name"])
def test_blank_or_missing_class_or_name_makes_the_baseline_invalid_and_the_mutant_error(tmp_path, monkeypatch, body):
    assert S.summarize_junit(_w(tmp_path, "x", _xml(body)))["ids_ok"] is False
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, body + TC("suite", "test_ok"), body + TC("suite", "test_ok")); assert not ok and res[0]["status"].startswith("NOT_EXECUTED")
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, TC("suite", "test_a"), body); assert ok and res[0]["status"] == "ERROR"

@pytest.mark.parametrize("outcomes", [(SKIP, FAILA), (SKIP, ERR), (FAILA, ERR), (FAILA, FAILA), (SKIP, SKIP), (ERR, ERR), (FAILT, FAILA)], ids=lambda o: "+".join(x[1:6] for x in o))
def test_repeated_or_contradictory_outcome_nodes_are_ambiguous_on_either_side(tmp_path, monkeypatch, outcomes):
    bad = TC("suite", "test_a", *outcomes); good = TC("suite", "test_a")
    assert S.summarize_junit(_w(tmp_path, "x", _xml(bad)))["ids_ok"] is False
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, bad, bad); assert not ok and res[0]["status"].startswith("NOT_EXECUTED")                       # malformed BASELINE
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, good, bad); assert ok and res[0]["status"] == "ERROR" and not S.overall_ok(ok, res)           # malformed MUTANT, identities equal

def test_assertion_credit_requires_an_executed_matched_testcase(tmp_path, monkeypatch):
    b = TC("suite", "test_a") + TC("suite", "test_b", SKIP)
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, b, TC("suite", "test_a", FAILA) + TC("suite", "test_b", SKIP)); assert res[0]["status"] == S.ASSERTION and res[0]["summary"]["assertion_failures"] == 1       # executed in the baseline: credited
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, b, TC("suite", "test_a") + TC("suite", "test_b", FAILA)); assert res[0]["status"] == "ERROR"                                                         # baseline-skipped test now asserting: not credited
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, b, TC("suite", "test_a") + TC("suite", "test_c", FAILA)); assert res[0]["status"] == "ERROR"                                                         # unmatched identity: not credited

def test_order_of_testcases_does_not_change_the_population(tmp_path, monkeypatch):
    b = TC("suite", "test_a") + TC("suite", "test_b", SKIP) + TC("suite", "test_c")
    r = TC("suite", "test_c", FAILA) + TC("suite", "test_a") + TC("suite", "test_b", SKIP)
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, b, r); assert res[0]["status"] == S.ASSERTION
    assert S.population_digest(S.summarize_junit(_w(tmp_path, "p", _xml(b)))) == S.population_digest(S.summarize_junit(_w(tmp_path, "q", _xml(TC("suite", "test_b", SKIP) + TC("suite", "test_c") + TC("suite", "test_a")))))

def test_digest_is_unambiguous_and_status_sensitive(tmp_path):
    n = [0]
    def d(body): n[0] += 1; return S.population_digest(S.summarize_junit(_w(tmp_path, "d%d" % n[0], _xml(body))))
    assert d(TC("a", "b|c")) != d(TC("a|b", "c")) and d(TC("a", "b")) != d(TC("a", "b", SKIP)) and d(TC("a", "b") + TC("c", "d")) == d(TC("c", "d") + TC("a", "b"))
    assert d(TC("a&quot;", "b")) != d(TC("a", "&quot;b"))

def test_real_pytest_parametrized_names_with_separators_and_brackets_are_valid_and_stable(work):
    open(os.path.join(work, "test_calc.py"), "w").write("import pytest, calc\n@pytest.mark.parametrize('n', ['a::b', 'x[1]', 'p|q', 'sp ace'])\ndef test_p(n): assert calc.k() == 1\ndef test_plain(): assert calc.f(1) == 2\n")
    ok, base, r = one(work, ("k changed", "calc.py", "def k():\n    return 1\n", "def k():\n    return 2\n"))
    sm = base["summary"]; assert ok and sm["ids_ok"] and sm["tests"] == 5 and len({n for _, n in sm["collected_ids"]}) == 5 and all(cn.strip() for cn, _ in sm["collected_ids"])
    assert r["status"] == S.ASSERTION and r["summary"]["assertion_failures"] == 4 and r["summary"]["collected_ids"] == sm["collected_ids"]
    ok, base, r = one(work, ("harmless", "calc.py", "N = 2\n", "N = 2  # same\n")); assert r["status"] == "SURVIVED" and S.population_digest(r["summary"]) == S.population_digest(base["summary"])

def test_real_pytest_skip_swap_still_errors_with_the_lossless_keys(work):
    fl = _pop_fixture(work, "import pytest, calc\n@pytest.mark.skipif(calc.FLAG, reason='a off')\ndef test_a(): assert True\n@pytest.mark.skipif(not calc.FLAG, reason='b off')\ndef test_b(): assert False\n")
    ok, base, res = S.run_sweep(work, fl, [FLIP]); assert res[0]["status"] == "ERROR" and res[0]["summary"]["assertion_failures"] == 1

def test_malformed_outcome_testcase_cannot_hide_behind_a_genuine_failure_elsewhere(tmp_path, monkeypatch):
    """Identities and skip sets equal, rc 1 and a REAL assertion failure on test_c - but test_a carries repeated outcome nodes. The report is ambiguous, so the mutant is ERROR (this is what makes the explicit mutant-side ids_ok guard load-bearing)."""
    ok, base, res = _sweep_with_reports(tmp_path, monkeypatch, TC("suite", "test_a") + TC("suite", "test_c"), TC("suite", "test_a", FAILA, FAILA) + TC("suite", "test_c", FAILA))
    assert ok and res[0]["status"] == "ERROR" and res[0]["summary"]["assertion_failures"] == 1 and not S.overall_ok(ok, res)
