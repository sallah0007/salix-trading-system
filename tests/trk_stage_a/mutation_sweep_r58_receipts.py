"""R58 scoped mutation sweep for the receipt validator and the closure-map screen (run ALONE, serially, in an isolated clean copy; mutates files in place and restores them byte for byte). SIMULATION; synthetic reports; no acceptance.
Each mutant removes ONE rejection or typing rule; the receipt-integrity controls and the caller-screen tests must kill it."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_row_receipts_integrity.py", "tests/trk_stage_a/test_r57_closure_map_caller_screen.py"]
R, C = "tools/r57_row_receipts.py", "tools/r57_closure_map.py"
M = [
    (R, '        if not name or not cls: raise Invalid("TESTCASE_WITHOUT_NAME_OR_CLASSNAME")', '        pass'),
    (R, '        if (cls, name) in seen: raise Invalid("DUPLICATE_TESTCASE:%s::%s" % (cls, name))', '        pass'),
    (R, '    raise Invalid("FOREIGN_CLASSNAME:" + classname)', '    return classname'),
    (R, '    if total == 0: raise Invalid("NO_TESTCASE")', '    pass'),
    (R, " or got[\"tests\"] > want[\"tests\"]: raise Invalid", ": raise Invalid"),
    (R, '    if {k: v for k, v in got.items() if k != "tests"} != {k: v for k, v in want.items() if k != "tests"}', '    if False'),
    (R, '    if not suites: raise Invalid("NO_TESTSUITE")', '    pass'),
    (R, 'if hashlib.sha256(pathlib.Path(xml_path).read_bytes()).hexdigest() != rc.get("junit_sha256"): bad.append("JUNIT_SHA256_DIFFERS")', 'pass'),
    (R, 'if hashlib.sha256(pathlib.Path(collect_path).read_bytes()).hexdigest() != rc.get("collect_sha256"): bad.append("COLLECT_SHA256_DIFFERS")', 'pass'),
    (R, '            if not (cand.startswith("tests/") and pathlib.PurePosixPath(cand).name.startswith("test_")): raise Invalid("NOT_A_TEST_FILE:" + cand)', '            pass'),
    (R, '        if eset - cset: raise Invalid("EXECUTED_NOT_COLLECTED:%s" % sorted(eset - cset)[:3])', '        pass'),
    (R, '        if cset - eset: raise Invalid("COLLECTED_NOT_EXECUTED:%s" % sorted(cset - eset)[:3])', '        pass'),
    (R, '    if len(set(ids)) != len(ids): raise Invalid("DUPLICATE_COLLECTED")', '    pass'),
    (R, '            if not (ln.startswith("tests/") and ".py::" in ln): raise Invalid("FOREIGN_COLLECT_LINE:" + ln)', '            pass'),
    (R, '    if summary != len(ids): raise Invalid("COLLECT_SUMMARY_DISAGREES', '    if False: raise Invalid("COLLECT_SUMMARY_DISAGREES'),
    (R, '    if summary is None: raise Invalid("COLLECT_SUMMARY_MISSING")', '    pass'),
    (R, '    if files.unlisted_subtests and not (_subtests_supported(pytest_version) and _subtest_source(root, list(files))): raise Invalid(', '    if False: raise Invalid('),
    (R, '    if files.unlisted_subtests and not (_subtests_supported(rc["pytest"]) and _subtest_source(root, list(files))): bad.append("SURPLUS_WITHOUT_SUBTEST_SUPPORT_OR_SOURCE")', '    pass'),
    (R, '    if rc["argv"] != expected_argv(list(rc["files"]), rc["junit_path"]) or rc["command"] != " ".join(rc["argv"]): bad.append("COMMAND_DIFFERS_FROM_THE_CANONICAL_ONE")', '    pass'),
    (R, '    if rc["collect_argv"] != expected_collect_argv(list(rc["files"])): bad.append("COLLECT_COMMAND_DIFFERS_FROM_THE_CANONICAL_ONE")', '    pass'),
    (R, '    if rc.get("collected") != len(parse_collected(collect_path)): bad.append("COLLECTED_COUNT_DIFFERS")', '    pass'),
    (R, '                if _git_blob(root, rc["runtime_head"], f) != r["blob"]: bad.append("BLOB_AT_RUNTIME_HEAD_DIFFERS:" + f)', '                pass'),
    (R, '            if code_digest_at(rc["runtime_head"], root) != rc["code_digest"]: bad.append("CODE_DIGEST_AT_RUNTIME_HEAD_DIFFERS")', '            pass'),
    (R, '        except Invalid as e: bad.append("RUNTIME_HEAD_NOT_VERIFIABLE:%s" % e)', '        except Invalid as e: pass'),
    (R, '        if k not in rc: return ["RECEIPT_FIELD_MISSING:" + k]', '        pass'),
    (R, '        if r["ids_sha256"] != hashlib.sha256("\\n".join(ids).encode()).hexdigest(): bad.append("IDENTITIES_DIFFER:" + f)', '        pass'),
    (R, '        elif blob_id(p) != r["blob"]: why.append("FILE_CHANGED:" + f)', '        else: pass'),
    (R, '    if code_digest(root) != rc.get("code_digest"): why.append("CODE_DIGEST_DIFFERS")', '    pass'),
    (R, '    if rc.get("unlisted_passed_subtests") != files.unlisted_subtests: bad.append("SUBTEST_SURPLUS_DIFFERS")', '    pass'),
    (C, '    if not st: reach = "NO_GRAPH_MODULE"', '    if False: reach = "NO_GRAPH_MODULE"'),
    (C, '        elif "REFERENCED_NOT_CALLED" in mk: cls = "REFERENCED_NOT_CALLED_NOT_PROVEN_DISCONNECTED"', '        elif "REFERENCED_NOT_CALLED" in mk: cls = "CALLED_ONLY_FROM_UNREACHED_MODULES"'),
    (C, 'if named and all(not t["nontest_caller_files"] and not t["same_file_call"] for t in named): cls13', 'if False: cls13'),
]
def main(): return SH.sweep(M, T, label="r58-receipts")
if __name__ == "__main__": sys.exit(main())
