"""R103 S3 (per-effect PAIRING: every effect put records attempt, outcome and readback; the guard, Health re-decision and Feed prerequisite are paired to THAT put with no carry-over; a zero-put run is vacuous and fails). Derived from R102 item 36 (regenerates the five R100 traces over the R102 runtime; adds the Health re-decision and the Feed prerequisite to the observed ORDER; SIM; CODER_AUTHORED_EXECUTION; NOT production): REAL runtime evidence of the STRICT routes, regenerated from the runtime (nothing here is hand-written).
`python -B tools/r103_trace.py connected|standalone`            -> the call EDGES (caller, callee, first return type) of the strict connected composite run (`Composite.run`: preflight -> journals -> recorded prefix -> stored-value binding -> strict entry -> consume -> publication windows -> seal) / of the strict STANDALONE consume over a fenced source.
`python -B tools/r103_trace.py order-connected|order-standalone` -> the observed call ORDER of the effect-relevant functions with the store identity of every durable put (logical store name, key kind, the put's byte digest) and the receipt identity, plus the invariant lines (`GUARD_BEFORE_PUT`, `PUT_INSIDE_WINDOW`).
A claim `strict` in the order trace is made only by the lines the runtime printed; the tests (`tests/trk_stage_a/test_r103_trace.py`) regenerate it byte for byte and each removal control must change it."""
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
def pairing(rows):
    out = []; ok_window = True
    for i, (k, a, b, c, w) in enumerate(rows): out.append("%03d\t%s\t%s\t%s\t%s\twindow_depth=%d" % (i, k, a, b, c, w))
    # R103 per-effect pairing: each effect PUT (attempt) is paired with ITS result and ITS readback; the checks are counted in the open interval between the PREVIOUS effect's result and this attempt (before) and between this attempt and its result (inside, i.e. the insertion condition). Nothing carries over from an earlier effect.
    is_eff = lambda r: r[0] == "PUT" and r[1] in ("augmented", "standalone"); prev = -1; pairs = 0; all_ok = True; guard_names = ("_effect_guard", "_gate")
    for i, r in enumerate(rows):
        if not is_eff(r): continue
        j = next((x for x in range(i + 1, len(rows)) if rows[x][0] == "PUT_RESULT" and rows[x][1] == r[1] and rows[x][2] == r[2]), None); rb = next((x for x in range(i + 1, len(rows)) if rows[x][0] == "PUT_READBACK" and rows[x][1] == r[1] and rows[x][2] == r[2]), None)
        wo = max((x for x in range(i) if rows[x][0] == "WINDOW_OPEN"), default=-1); before = rows[prev + 1:i]; inside = rows[i + 1:j] if j is not None else []      # the guard is the WINDOW's (one per publication window, R99 item 11): it is counted from the last WINDOW_OPEN, never carried over from an earlier window; the insertion condition is per put
        cnt = lambda seg, names: sum(1 for q in seg if q[0] == "CALL" and q[1].endswith(names))
        gb, rb_, ri, fb, fi = cnt(rows[wo + 1:i], guard_names), cnt(before, ("recheck",)), cnt(inside, ("recheck",)), cnt(before, ("_feed_prerequisite",)), cnt(inside, ("_feed_prerequisite",))
        need_feed = r[1] == "augmented"
        ok = wo >= 0 and gb >= 1 and ri >= 1 and (not need_feed or fi >= 1) and j is not None and rows[j][3] in ("CREATED",) and rb is not None and rows[rb][3] == "EQUAL" and rows[i][4] >= 1
        pairs += 1; all_ok &= ok; ok_window &= rows[i][4] >= 1; out.append("PAIR\t%d\t%s\t%s\tguard_in_window=%d\trecheck_between=%d\trecheck_inside=%d\tfeed_between=%d\tfeed_inside=%d\tresult=%s\treadback=%s\tok=%s" % (pairs, r[1], r[2], gb, rb_, ri, fb, fi, rows[j][3] if j is not None else "NONE", rows[rb][3] if rb is not None else "NONE", ok))
        prev = j if j is not None else i
    out.append("EFFECT_PUTS_GUARDED_BEFORE\t%s\tputs=%d" % (all_ok and pairs > 0, pairs)); out.append("EFFECT_PAIRING_ALL_OK\t%s" % (all_ok and pairs > 0)); out.append("EFFECT_PUTS_NONZERO\t%s" % (pairs > 0)); out.append("EFFECT_PUTS_INSIDE_A_PUBLICATION_WINDOW\t%s" % (ok_window and pairs > 0))
    return out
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
        def put(key, raw, _n=st_name, _r=real_put, _st=st):
            nk = re.sub(r"[0-9a-f]{16,}", "H", key); log("PUT", _n, nk, (hashlib.sha256(bytes(raw)).hexdigest()[:12] if _n != "evidence" else "len=%d" % len(raw)))      # ATTEMPT (before delegation): never evidence of a commit
            try: res = _r(key, raw)
            except BaseException as e: log("PUT_RESULT", _n, nk, "REFUSED:" + str(getattr(e, "code", type(e).__name__))); raise
            log("PUT_RESULT", _n, nk, "CREATED" if res is True else "NOT_CREATED:" + repr(res))
            try: got = _st.get(key); log("PUT_READBACK", _n, nk, "ABSENT" if got is None else ("EQUAL" if bytes(got[0] if isinstance(got[0], (bytes, bytearray)) else str(got[0]).encode("ascii")) == bytes(raw) else "DIFFERS"))
            except Exception as e: log("PUT_READBACK", _n, nk, "UNREADABLE:" + type(e).__name__)
            return res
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
    out = pairing(rows)
    out.append("FW_MODULES_LOADED\t%d" % len([m for m in sys.modules if m == "stage_a.fw" or m.startswith("stage_a.fw.")]))
    print("\n".join(out))
def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "connected"
    if kind.startswith("order-"): order_main(kind[6:])
    else: edges_main(kind)
if __name__ == "__main__": main()
