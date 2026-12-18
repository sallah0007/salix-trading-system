"""R99 item 14 (regenerated: the connected path now includes numeric_leg -> sim_numeric.check, stored-value derive, journal verify and the fenced effect guard): REAL runtime trace of (a) the connected strict integrated path (`sim_composite.Composite.run`: FW leg via the Feed, then the augmented consume through `sim_integrated.StrictIntegrated`) and (b) the ML-only standalone route (`sim_ml_standalone`), as first-seen caller->callee edges with the first returned type name, restricted to the consumer and final-effect modules. CODER_AUTHORED_EXECUTION; SIM.
`python -B tools/r99_connected_trace.py connected|standalone > tools/evidence/r99_<name>_trace.tsv`"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
KEEP = ("candidate_s3a.sim_feed", "candidate_s3a.sim_ml_composition", "candidate_s3a.sim_ml_standalone", "candidate_s3a.sim_integrated", "candidate_s3a.sim_composite", "candidate_s3a.sim_provider", "candidate_s3a.sim_ancestry", "candidate_s3a.sim_numeric", "candidate_s3a.sim_stored_values", "candidate_s3a.sim_journal_verify", "ml.consumer_path", "ml.receiver", "gateway.", "tracker.composition", "fw.")
def scenario(kind):
    if kind == "standalone":
        from stage_a.candidate_s3a import sim_ml_standalone as S
        from trk_stage_a.test_r93_standalone import anc
        return lambda: S.SimMlStandalone.new().consume(ancestry=anc())
    from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN
    from trk_stage_a.r91_world import world
    from trk_stage_a.test_r92_provider import ledger_for
    from trk_stage_a.test_r98_ancestry import expected
    def run():
        f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); K.Composite(f, c, L, ver, AN.AuthoritativeSource(g, p).get).run()
    return run
def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "connected"; fn = scenario(kind)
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
    try: fn()
    finally: sys.setprofile(None)
    print("caller\tcallee\treturn_type_first_seen")
    for a, b in order:
        if a.split(":")[0].startswith(KEEP) or b.split(":")[0].startswith(KEEP): print("%s\t%s\t%s" % (a, b, edges[(a, b)]))
if __name__ == "__main__": main()
