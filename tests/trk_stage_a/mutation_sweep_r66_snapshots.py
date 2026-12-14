"""R66 scoped mutation sweep (run ALONE, serially, in an isolated clean clone; mutates source in place and restores byte for byte). SIMULATION; synthetic fixtures.
Each mutant removes one R66 protection: the single detached snapshot, sidecar prevalidation, raw-bytes hash check, exact-type guards, the exact single-answer binding of the Health profile check, the packet lane-token checks."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r66_typed_manifest_snapshot.py", "tests/trk_stage_a/test_r66_row_store_snapshot.py", "tests/trk_stage_a/test_r66_b0_profile_single_read.py", "tests/trk_stage_a/test_r63_decision_packet.py", "tests/trk_stage_a/test_r55_typed_manifest_port.py"]
TM = "stage_a/tracker/typed_manifest_store.py"; RW = "stage_a/tracker/materialization/row_store.py"; BP = "stage_a/health/b0_producer.py"; PK = "tools/r63_decision_packet.py"
M = [
    (TM, "        s = snapshot_manifest(m)\n", "        s = m\n"),
    (TM, "        side = _to_json(s)\n", "        side = _to_json(m)\n"),
    (TM, "        if not ok: raise Refusal(h.hex(), code=\"TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES\")\n        k = key(h.hex())", "        k = key(h.hex())"),
    (TM, "or O.sha256(raw) != h: raise Refusal(\"manifest\", code=\"TYPED_MANIFEST_BYTES_HASH_MISMATCH\")", "or False: raise Refusal(\"manifest\", code=\"TYPED_MANIFEST_BYTES_HASH_MISMATCH\")"),
    (TM, "    _plain(type(v) in (tuple, list), name); out = []", "    out = []"),
    (TM, "if not (type(h) is str and len(h) == 64", "if not (isinstance(h, str) and len(h) == 64"),
    (TM, "if type(got) is not tuple or not got or type(got[0]) is not bytes: raise", "if False: raise"),
    (TM, "        _plain(type(c) is O.ProgramCapability and type(c.capability_class) is str and type(c.opcode_set_used) in (tuple, list) and all(type(x) is int for x in c.opcode_set_used), \"program_capability_declarations\")", "        pass"),
    (RW, "        row = snapshot_row(row)  ", "        pass  "),
    (RW, "        if not ok: raise IntegrityFailure(\"row field document for %s does not re-encode to the row bytes\" % h)\n", "        pass\n"),
    (RW, "    v = row.input_refs_and_hashes; _rp(type(v) in (tuple, list), \"input_refs_and_hashes\"); out = []", "    v = row.input_refs_and_hashes; out = []"),
    (RW, "    for k in (\"step_index\", \"event_time\"): _rp(type(getattr(row, k)) is int, k); kw[k] = getattr(row, k)", "    for k in (\"step_index\", \"event_time\"): kw[k] = getattr(row, k)"),
    (BP, "        ok = type(ans) is tuple and len(ans) == 2 and type(ans[0]) is dict and type(ans[1]) is str", "        ok = isinstance(ans, tuple) and len(ans) == 2 and isinstance(ans[0], dict) and isinstance(ans[1], str)"),
    (BP, " and EN.exact_json(body)): raise Refusal(i, code=\"B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE\")", "): raise Refusal(i, code=\"B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE\")"),
    (BP, "        if not (type(bi) is str and type(bv) is str and bi == i and bv == v): raise", "        if not (bi == i and bv == v): raise"),
    (BP, "        if type(cand) is not str or cand != dig: raise", "        if False: raise"),
    (PK, "        if \"NO_HOLD_RECORDED\" in t and len(t) != 1: bad.append(", "        if False: bad.append("),
    (PK, "        if len(set(t)) != len(t): bad.append(", "        if False: bad.append("),
    (PK, "Either would supply the input for B06, B07, D3 and TR-01; each row still needs its own binding, caller, tests and regenerated map evidence before it can be closed.", "Either closes four rows."),
]
def main(): return SH.sweep(M, T, label="r66-snapshots")
if __name__ == "__main__": sys.exit(main())
