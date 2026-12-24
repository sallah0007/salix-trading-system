"""R95 S0: a REAL caller/return trace of the ML-only Feed run (CODER_AUTHORED_EXECUTION). `python -B tools/r95_trace.py > tools/evidence/r95_ml_feed_trace.tsv` runs `MlFeed.new().run(...)` with a profile hook and writes the first-seen CALLER -> CALLEE edges between `stage_a` functions with the returned type name (a SIM trace: nothing here is an operational connection). Deterministic order = first occurrence."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
def main():
    from stage_a.candidate_s3a import sim_ml_feed as M
    from trk_stage_a.test_r93_standalone import anc
    edges = {}; order = []; stack = []
    def name(fr):
        f = fr.f_code.co_filename
        if "/stage_a/" not in f: return None
        rel = f.split("/stage_a/", 1)[1][:-3].replace("/", "."); return "%s:%s" % (rel, fr.f_code.co_name)
    def prof(frame, event, arg):
        if event == "call":
            n = name(frame); stack.append(n)
            if n is not None:
                cal = next((s for s in reversed(stack[:-1]) if s is not None), None)
                if cal is not None and (cal, n) not in edges: edges[(cal, n)] = None; order.append((cal, n))
        elif event == "return":
            n = stack.pop() if stack else None
            if n is not None:
                cal = next((s for s in reversed(stack) if s is not None), None)
                if cal is not None and (cal, n) in edges and edges[(cal, n)] is None: edges[(cal, n)] = type(arg).__name__
    f = M.MlFeed.new(); sys.setprofile(prof)
    try: f.run(ancestry=anc())
    finally: sys.setprofile(None)
    print("caller\tcallee\treturn_type_first_seen")
    for e in order:
        if e[0].split(":")[0].startswith(("candidate_s3a.sim_ml_feed", "candidate_s3a.sim_ml_standalone", "ml.consumer_path", "tracker.composition", "candidate_s3a.sim_route", "gateway.contracts", "candidate_s3a.sim_recording")) or e[1].split(":")[0].startswith("candidate_s3a.sim_ml_standalone"): print("%s\t%s\t%s" % (e[0], e[1], edges[e] or ""))
if __name__ == "__main__": main()
