"""R64 scoped mutation sweep (run ALONE, serially, in an isolated clean clone; mutates source in place and restores byte for byte). SIMULATION; synthetic fixtures.
Each mutant restores one R64 protection: exact-type hash equality, malformed callback result handling, detached bindings/expected output, decoder role distinctness, requested-map refusal."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r64_hash_equality.py", "tests/trk_stage_a/test_r36_status_decoder.py", "tests/trk_stage_a/test_r37_sim_publication_path.py"]
SI = "stage_a/tracker/source_inputs.py"; SV = "stage_a/tracker/stored_values.py"; SD = "stage_a/tracker/status_decoder.py"
M = [
    (SI, "return type(got) is str and type(want) is str and _H.match(got) is not None and _H.match(want) is not None and str.__eq__(got, want) is True", "return got == want"),
    (SI, "return type(got) is str and type(want) is str and _H.match(got) is not None and _H.match(want) is not None and str.__eq__(got, want) is True", "return type(got) is str and got == want"),
    (SI, "        if type(hh) is not str: out[n] = \"UNRESOLVED\"; continue", "        pass"),
    (SI, "out[n] = \"UNRESOLVED\" if r is None or type(r) is not str else", "out[n] = \"UNRESOLVED\" if r is None else"),
    (SI, "        try: r = resolver(b[\"ref\"])\n        except Exception: out[n] = \"UNRESOLVED\"; continue", "        r = resolver(b[\"ref\"])"),
    (SI, "    bindings = snap_bindings(bindings)          # R64: ONE detached plain copy BEFORE any resolver call", "    pass          # R64 mutant: no snapshot before resolver"),
    (SI, "d[k] = x if type(x) is str else None", "d[k] = x"),
    (SI, "out[n] = {k: (x if type(x) is str else None) for k, x in v.items()}", "out[n] = dict(v)"),
    (SI, "    bindings = snap_bindings(bindings); ok, expected_output = snap_expected(expected_output)", "    bindings = snap_bindings(bindings); ok, _ee = snap_expected(expected_output)"),
    (SI, "    if type(e) is not list or not e or not all(", "    if not all("),
    (SV, "        if type(hh) is not str: raise Refusal(n, code=\"STORED_VALUES_SERIES_UNUSABLE\")", "        pass"),
    (SV, "        if not SI.hash_equal(hh, bindings[n][\"hash\"]): raise Refusal", "        if hh != bindings[n][\"hash\"]: raise Refusal"),
    (SV, "return type(b) is dict and bool(b) and all(type(n) is str and SI._shape_ok(v) for n, v in b.items())", "return isinstance(b, dict) and b and all(isinstance(n, str) and SI._shape_ok(v) for n, v in b.items())"),
    (SV, "        if requested is None or not _check_bindings(requested): raise Refusal(\"bindings\", code=\"STORED_VALUES_INPUTS_INVALID\")", "        pass"),
    (SD, "    if len(set(roles)) != len(roles) or set(roles) & set(mv): raise Refusal(\"spec\", code=\"STATUS_MAPPING_ROLE_ALIASED\")", "    pass"),
    (SD, "    if len(set(roles)) != len(roles) or set(roles) & set(mv): raise", "    if len(set(roles)) != len(roles): raise"),
]
def main(): return SH.sweep(M, T, label="r64-hash-equality")
if __name__ == "__main__": sys.exit(main())
