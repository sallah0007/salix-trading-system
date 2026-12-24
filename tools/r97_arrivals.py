"""R97: runs the spawned-process 3-writer barrier scenarios and the before/after/lost-ack single-cut matrix summary through `tests/trk_stage_a/r93_proc.py` and WRITES the actual per-child arrivals (gate key, barrier outcome, calls, effective, cut hit) to
tools/evidence/r97_process_arrivals.json. CODER_AUTHORED_EXECUTION; SIM; flock-serialised Linux TEST file adapter: no fsync, no exactly-once or durability claim. Usage: python tools/r97_arrivals.py > tools/evidence/r97_process_arrivals.json"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.trk_stage_a import r93_proc as P
GATES = {"decision": ("sim-recording/decision/",), "audit": ("sim-recording/audit/",)}
def d(): return tempfile.mkdtemp(prefix="r97-")
def main():
    out = {"scenario": "three-writer barrier: A cut after write n, then B (own ids) and C (A's exact ids) gated at one key", "runs": [], "single_cut": []}
    for gate in ("decision", "audit"):
        for n in ((1, 2) if gate == "decision" else (1, 2, 3)):
            for first in ("B", "C"):
                p = d(); a = P.run2(p, "A", cuts={"A": (n, "after")}, order="A"); x = P.run2(p, "BC", order=first, gate_at=GATES[gate], who={"C": "A"}, timeout=90)
                out["runs"].append({"gate": gate, "cut_after_write": n, "first": first, "A_exit": a["exit"], "arrived": sorted(j for j, e in x["events"].items() if "gate_key" in e), "barrier": {j: e.get("barrier") for j, e in x["events"].items() if "gate_key" in e}, "results": x["results"], "exit": x["exit"]})
    for n in (1, 5, 12):
        for mode in ("before", "after", "lost"):
            p = d(); x = P.run2(p, "A", cuts={"A": (n, mode)}, order="A"); e = x["events"]["A"]
            out["single_cut"].append({"n": n, "mode": mode, "calls": e.get("calls"), "effective": e.get("effective"), "cut_hit": e.get("cut_hit"), "durable": e.get("durable"), "last_returned": e.get("last_returned"), "exit": x["exit"]["A"]})
    print(json.dumps(out, indent=1, sort_keys=True, default=repr))
if __name__ == "__main__": main()
