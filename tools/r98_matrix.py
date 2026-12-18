"""R98 item 9: INSTRUMENTS the R95 12-call matrix (`tests/trk_stage_a/test_r95_recording_processes.py::Matrix`): for BOTH first-writer orders x calls 1..12 x before/after/lost-ack it runs the SAME sequence (first writer cut at call n; the other writer; the first writer again; the other again; all SEQUENTIAL spawned processes) and WRITES the actual per-child event (calls, effective, cut hit, durable, last returned, exit), each step's typed result and the resulting claims / values / decision state. SEQUENTIAL BY CONSTRUCTION: no simultaneity is claimed anywhere in this file.
CODER_AUTHORED_EXECUTION; SIM; flock-serialised Linux TEST file adapter (no fsync, no exactly-once or durability claim). Usage: python tools/r98_matrix.py > tools/evidence/r98_recording_matrix.json"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.trk_stage_a import r93_proc as P
def main():
    out = {"scenario": "SEQUENTIAL: first writer cut at call n (mode), then the other writer, the first again, the other again; no step overlaps another", "simultaneity_claimed": False, "cases": []}
    for first in ("A", "B"):
        other = "B" if first == "A" else "A"
        for n in range(1, 13):
            for mode in ("before", "after", "lost"):
                p = tempfile.mkdtemp(prefix="r98-"); x1 = P.run2(p, first, cuts={first: (n, mode)}, order=first); r2 = P.run(p, other, order=other); mid = P.snapshot(p); r3 = P.run(p, first, order=first); r4 = P.run(p, other, order=other); fin = P.snapshot(p); e = x1["events"][first]
                out["cases"].append({"first": first, "n": n, "mode": mode, "cut_hit": e.get("cut_hit"), "calls": e.get("calls"), "effective": e.get("effective"), "durable": e.get("durable"), "last_returned": e.get("last_returned"), "first_exit": x1["exit"][first], "step_results": [x1["results"][first], r2.get(other), r3.get(first), r4.get(other)], "after_step2": mid, "final": fin})
    print(json.dumps(out, indent=1, sort_keys=True, default=repr))
if __name__ == "__main__": main()
