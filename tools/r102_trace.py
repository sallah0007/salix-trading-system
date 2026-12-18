"""R102 item 36 (regenerates the five R100 traces over the R102 runtime; adds the Health re-decision and the Feed prerequisite to the observed ORDER; SIM; CODER_AUTHORED_EXECUTION; NOT production): REAL runtime evidence of the STRICT routes, regenerated from the runtime (nothing here is hand-written).
`python -B tools/r102_trace.py connected|standalone`            -> the call EDGES (caller, callee, first return type) of the strict connected composite run (`Composite.run`: preflight -> journals -> recorded prefix -> stored-value binding -> strict entry -> consume -> publication windows -> seal) / of the strict STANDALONE consume over a fenced source.
`python -B tools/r102_trace.py order-connected|order-standalone` -> the observed call ORDER of the effect-relevant functions with the store identity of every durable put (logical store name, key kind, the put's byte digest) and the receipt identity, plus the invariant lines (`GUARD_BEFORE_PUT`, `PUT_INSIDE_WINDOW`).
A claim `strict` in the order trace is made only by the lines the runtime printed; the tests (`tests/trk_stage_a/test_r102_trace.py`) regenerate it byte for byte and each removal control must change it."""
import hashlib, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
EFFECT = ("recheck", "_feed_prerequisite", "_health_at_effect", "_preflight", "journal_problems", "_recorded_check", "_binding_check", "_effect_guard", "_take_fence", "publication", "_put", "put_if_absent", "seal", "_gate", "_final_read", "consume", "run")
def scenario(kind):
    from stage_a.candidate_s3a import sim_ancestry as AN
    if kind == "standalone-cold":      # self-contained (no test import): runs in a process in which the WHOLE stage_a.fw package is blocked
        from stage_a.candidate_s3a import sim_ml_standalone as S
        F = "303132333435363738393a3b3c3d3e3f"
        def run():
            g = AN.Graph(F, {F: ("FEATURE", "1"), "GEN": ("GENERATION", "GEN-STANDALONE-SYN"), "MODEL": ("MODEL", "m1"), "DS": ("DATASET", "D-a")}, [("GEN", F, "LEARNED_DERIVED_MODEL_EDGE", True), ("MODEL", "GEN", "MODEL_GENERATION_INPUT_EDGE", True), ("DS", "MODEL", "DATASET_SOURCE_EDGE", True)], declared="ML_STANDALONE", issuances=[("MODEL", "GEN")], versions={F: "1", "GEN": "GEN-STANDALONE-SYN", "MODEL": "m1"}, model_generation=("MODEL", "GEN"))
            u = S.SimMlStandalone.new(); u.strict_integrated = True; p = AN.Pin(g.digest(), F, g.versions, origin="CARRIED"); src = AN.AuthoritativeSource(g, p)
            return {"standalone": u.st}, lambda: u.consume(ancestry=src.get)
        return run
    if kind == "standalone":
        from stage_a.candidate_s3a import sim_ml_standalone as S
        from trk_stage_a.test_r93_standalone import anc
        def run():
            u = S.SimMlStandalone.new(); u.strict_integrated = True; g, _ = anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); src = AN.AuthoritativeSource(g, p)
            return {"standalone": u.st}, lambda: u.consume(ancestry=src.get)
        return run
    from stage_a.candidate_s3a import sim_composite as K
    from trk_stage_a.r91_world import world
    from trk_stage_a.test_r92_provider import ledger_for
    from trk_stage_a.test_r98_ancestry import expected
    def run():
        f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); k = K.Composite(f, c, L, ver, AN.AuthoritativeSource(g, p).get)
        st = {"augmented": c.st}
        for n, v in f.stores().items():
            if all(v is not w for w in st.values()): st[n] = v
        st["evidence"] = k.evidence
        return st, k.run
    return run
def edges_main(kind):
    stores, fn = scenario(kind)(); edges = {}; order = []; stack = []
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
        if "candidate_s3a" in a or "candidate_s3a" in b: print("%s\t%s\t%s" % (a, b, edges[(a, b)]))
def order_main(kind):
    import contextlib, functools
    from stage_a.candidate_s3a import sim_ancestry as AN, sim_composite as K, sim_ml_composition as M, sim_ml_standalone as S
    stores, fn = scenario(kind)(); rows = []; depth = [0]; undo = []
    def log(kind_, a="", b="", c=""): rows.append((kind_, a, b, c, depth[0]))
    def patch(obj, attr, make):
        real = getattr(obj, attr); setattr(obj, attr, make(real)); undo.append((obj, attr, real))
    def call_logger(label):
        def make(real):
            @functools.wraps(real)
            def w(*a, **k): log("CALL", label if real.__name__ == label.split(":")[1] else label + "[REPLACED:" + real.__name__ + "]"); return real(*a, **k)
            return w
        return make
    for st_name, st in stores.items():
        real_put = st.put_if_absent
        def put(key, raw, _n=st_name, _r=real_put):
            log("PUT", _n, re.sub(r"[0-9a-f]{16,}", "H", key), (hashlib.sha256(bytes(raw)).hexdigest()[:12] if _n != "evidence" else "len=%d" % len(raw))); return _r(key, raw)      # the composite record embeds Gateway final-resolution digests that are not stable across processes: only its length is printed
        st.put_if_absent = put; undo.append((st, "put_if_absent", real_put))
    def make_pub(real):
        @contextlib.contextmanager
        def pub(self):
            with real(self):
                depth[0] += 1; log("WINDOW_OPEN", "sim_ancestry")
                try: yield
                finally: log("WINDOW_CLOSE", "sim_ancestry"); depth[0] -= 1
        return pub
    patch(AN.AuthoritativeSource, "publication", make_pub)
    patch(M.SimFwMlConsume, "_effect_guard", call_logger("sim_ml_composition:_effect_guard")); patch(S.SimMlStandalone, "_gate", call_logger("sim_ml_standalone:_gate"))
    for attr in ("_preflight", "_recorded_check", "_binding_check", "seal"): patch(K.Composite, attr, call_logger("sim_composite:" + attr))
    patch(K, "journal_problems", call_logger("sim_composite:journal_problems"))
    from stage_a.candidate_s3a import sim_health_watch as HW
    patch(HW.HealthWatch, "recheck", call_logger("sim_health_watch:recheck")); patch(M.SimFwMlConsume, "_feed_prerequisite", call_logger("sim_ml_composition:_feed_prerequisite"))
    try: res = fn()
    finally:
        for obj, attr, real in reversed(undo):
            if obj in stores.values(): obj.__dict__.pop(attr, None)
            else: setattr(obj, attr, real)
    out = []; guard_seen = False; ok_guard = True; ok_window = True; puts = 0
    for i, (k, a, b, c, w) in enumerate(rows):
        out.append("%03d\t%s\t%s\t%s\t%s\twindow_depth=%d" % (i, k, a, b, c, w))
        if k == "CALL" and a.endswith(("_effect_guard", "_gate")): guard_seen = True      # a REPLACED guard has a longer label and is never counted
        if k == "PUT" and a in ("augmented", "standalone"): puts += 1; ok_guard &= guard_seen; ok_window &= w >= 1
    out.append("EFFECT_PUTS_GUARDED_BEFORE\t%s\tputs=%d" % (ok_guard, puts)); out.append("EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\t%s" % ok_window)
    out.append("FW_MODULES_LOADED\t%d" % len([m for m in sys.modules if m == "stage_a.fw" or m.startswith("stage_a.fw.")]))
    print("\n".join(out))
def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "connected"
    if kind.startswith("order-"): order_main(kind[6:])
    else: edges_main(kind)
if __name__ == "__main__": main()
