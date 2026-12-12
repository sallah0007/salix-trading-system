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

@pytest.mark.parametrize("msg,kind", [("assert 1 == 2", "assertion"), ("assert False", "assertion"), ("AssertionError: m\nassert False", "assertion"), ("Failed: DID NOT RAISE ValueError", "assertion"),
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
