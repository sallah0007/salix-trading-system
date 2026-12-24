"""R97 item 11: REAL runtime trace of the connected synthetic path (FW leg via Feed.run, then the augmented consume): first-seen caller->callee edges with the returned type name, restricted to the consumer and final-effect modules. `python -B tools/r97_connected_trace.py > tools/evidence/r97_connected_trace.tsv`. CODER_AUTHORED_EXECUTION; SIM."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
def main():
    from trk_stage_a.r97_connected import Connected
    edges = {}; order = []; stack = []
    def name(fr):
        f = fr.f_code.co_filename
        if "/stage_a/" not in f: return None
        return "%s:%s" % (f.split("/stage_a/", 1)[1][:-3].replace("/", "."), fr.f_code.co_name)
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
    sys.setprofile(prof)
    try: x = Connected(); x.run()
    finally: sys.setprofile(None)
    print("caller\tcallee\treturn_type_first_seen")
    keep = ("candidate_s3a.sim_feed", "candidate_s3a.sim_ml_composition", "candidate_s3a.sim_provider", "candidate_s3a.sim_ancestry", "ml.consumer_path", "ml.receiver", "gateway.", "tracker.composition", "fw.")
    for a, b in order:
        if a.split(":")[0].startswith(keep) or b.split(":")[0].startswith(keep): print("%s\t%s\t%s" % (a, b, edges[(a, b)]))
if __name__ == "__main__": main()
