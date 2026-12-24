"""R93 S2: a CROSS-PROCESS harness for the SIM recording writer. Every child is a multiprocessing SPAWN process over ONE shared `FileObjectStore` directory (a flock-serialised Linux TEST adapter; no fsync, no durability claim). Children never share memory: the audit and derived stores are shared files, the raw Core stays local.
The schedule is deterministic and sleep-free: a two-party Barrier at the child's first `sim-recording/reserve/` insert (both children have read the empty derived key), then the CHOSEN child runs on while the other waits on an Event the chosen child sets in `finally`. A cut (`cut=k`) kills the child with `os._exit` right AFTER its k-th SUCCESSFUL insert (a False duplicate put is not counted) and before the writer can act on the acknowledgement."""
import json as _json, multiprocessing as mp, os, struct, time
from dataclasses import replace

GATE_TIMEOUT = 30
RESERVE = "sim-recording/reserve/"
GATE = ("sim-recording/reserve/", "sim-recording/decision/")


def _ev(path, j, **kw):
    """R96: a per-child EVENT LOG (one JSON file per child, beside the store, never inside it): the actual gate arrival, the barrier / done-event outcome (never swallowed), the counted writes, the exact cut hit and the durability outcome"""
    d = str(path) + ".ev"; os.makedirs(d, exist_ok=True); f = os.path.join(d, j + ".json")
    cur = _json.load(open(f)) if os.path.exists(f) else {}
    cur.update(kw); open(f + ".tmp", "w").write(_json.dumps(cur, sort_keys=True)); os.replace(f + ".tmp", f)
def _gate(path, j, k, bar, order, done, state):
    """the child reached the gate key `k`: the arrival is RECORDED, the barrier outcome is RECORDED (BrokenBarrierError / timeout are data, not swallowed) and so is the wait for the chosen first writer"""
    rec = {"gate_key": k, "arrived_at": time.time(), "barrier": "NA", "done_wait": "NA"}
    if bar is not None:
        try: bar.wait(timeout=GATE_TIMEOUT); rec["barrier"] = "OK"
        except Exception as e: rec["barrier"] = type(e).__name__      # e.g. BrokenBarrierError: the OTHER writer never reached the gate (it was refused earlier, or exited)
    if order[0] != j[0]:
        rec["done_wait"] = "OK" if done.wait(timeout=GATE_TIMEOUT) else "TIMEOUT"
    _ev(path, j, **rec)
def child(path, j, value, order, bar, done, q, cut, t=20, ids=None, kind="SD", gate_at=GATE, mut=None):
    import tests.trk_stage_a.conftest  # noqa: F401  (the package's fixture scope, as in the in-process tests)
    from tests.trk_stage_a import test_r89_approvals as A
    from stage_a.errors import Refusal
    from stage_a.storage.authority_class import SimulationStore, approve_test_adapter
    from stage_a.storage.file_object_store import FileObjectStore
    approve_test_adapter(FileObjectStore)
    st = SimulationStore(FileObjectStore(path)); who = ids or j[0]      # R95: `ids` lets a THIRD writer present another writer's exact approval ids (an exact retry of that operation)
    if mut == "NO_DECISION":      # a deliberate removal: the output-key decision is skipped (the R92 behaviour)
        from stage_a.candidate_s3a.sim_recording import SimRecorder as _SR
        _og = _SR._group_claim; _SR._group_claim = lambda self, pairs, shared=(), kind="RAW", gate=None, use=None: _og(self, pairs, shared, kind, None, use)      # no decision, no recheck, no fence
    w = A.W(st, st, pol=replace(A.POL, paused=(15, 20)))
    orig = st.put_if_absent; state = {"n": 0, "gated": bar is None}

    def put(k, b):
        if not state["gated"] and k.startswith(gate_at):
            state["gated"] = True; _gate(path, j, k, bar, order, done, state)
        r = orig(k, b)
        if not r: state["fr"] = state.get("fr", 0) + 1; _ev(path, j, false_returns=state["fr"])      # an insert that returned False (a legitimate prior refusal / repeat), counted, not hidden
        if r:
            state["n"] += 1
            if cut is not None and state["n"] == cut: os._exit(7)
        return r
    st.put_if_absent = put
    if isinstance(cut, tuple):      # R95: (n, mode) over EVERY write, insert AND compare-and-set, counted in one sequence: "before" = exit before the n-th write, "after" = exit right after it is durable, "lost" = it IS durable but the caller gets UnknownCommit (acknowledgement lost)
        from stage_a.errors import UnknownCommit
        n_cut, mode = cut; cnt = {"n": 0}; o_cas = st.put_if_match; st.put_if_absent = orig      # the gated wrapper above is re-installed below around the counted one
        def counted(fn):
            def w2(*a):
                cnt["n"] += 1; hit = cnt["n"] == n_cut; _ev(path, j, calls=cnt["n"])
                if hit and mode == "before": _ev(path, j, cut_hit=[n_cut, mode], durable=False); os._exit(7)
                r = fn(*a)
                if r: cnt["eff"] = cnt.get("eff", 0) + 1      # EFFECTIVE writes: the adapter reported it stored something (a repeated insert returns False and is not counted)
                _ev(path, j, effective=cnt.get("eff", 0), last_returned=bool(r))
                if hit and mode == "after": _ev(path, j, cut_hit=[n_cut, mode], durable=bool(r)); os._exit(7)
                if hit and mode == "lost": _ev(path, j, cut_hit=[n_cut, mode], durable=bool(r)); raise UnknownCommit("ack lost (test)")
                return r
            return w2
        cputc = counted(orig); cas_c = counted(o_cas)
        def put2(k, b):
            if not state["gated"] and k.startswith(gate_at):
                state["gated"] = True; _gate(path, j, k, bar, order, done, state)
            return cputc(k, b)
        st.put_if_absent, st.put_if_match = put2, cas_c
    try:
        try:
            if kind == "SD":
                appr = (A.dap("CALCULATE", t, "C" + who), A.dap("PERSIST_DERIVED", t, "P" + who), A.ap("PAUSE_OVERRIDE", t, "O" + who)); res = w.sd(t, appr, value)
            elif kind == "CROSS":      # the same two ids in crossed roles
                x, y = ("X", "Y") if who == "A" else ("Y", "X"); res = w.rec("bar" + who, 15, approvals=(A.ap("ON_DEMAND", 15, x), A.ap("PAUSE_OVERRIDE", 15, y)))
            elif kind == "BACKFILL":      # ONE backfill approval id used for two different bars
                res = w.r.backfill("POLICY-SIM-1", 1, "XAUUSD", "H1", "bar" + who, 15, 15, A.ap("BACKFILL", 15, "BF1", "bar" + who))
            else: raise ValueError(kind)
        except Refusal as e: res = e.code
        q.put((j, repr(res)))
    finally:
        if order[0] == j[0]: done.set()


def run(path, plan, **kw): return run2(path, plan, **kw)["results"]
def run2(path, plan, values=None, cuts=None, order="AB", timeout=60, gate_at=GATE, kind="SD", mut=None, ts=None, who=None):
    """plan: children in launch order, e.g. 'AB'; order[0] is the chosen first writer. Returns {"results": {child: result-or-'EXIT'-or-'TIMEOUT'}, "events": {child: event log}, "exit": {child: exitcode}}. R96: no `ctx.Manager()` (a socket the sandbox may refuse), and NO `queue.empty()` assumption: exactly the results the exit codes say must exist are read with an explicit timeout, and a missing one is a typed 'NO_RESULT'"""
    ctx = mp.get_context("spawn"); bar = ctx.Barrier(len(plan)) if len(plan) > 1 else None; done = ctx.Event(); q = ctx.Queue()
    values = values or {"A": 113.0, "B": 993.0, "A2": 113.0, "C": 113.0}; ts = ts or {}; cuts = cuts or {}; ps = {}
    import shutil; shutil.rmtree(str(path) + ".ev", ignore_errors=True)
    for j in plan:
        ps[j] = ctx.Process(target=child, args=(str(path), j, values[j], order, bar, done, q, cuts.get(j), ts.get(j, 20), (who or {}).get(j), kind, gate_at, mut))
        ps[j].start()
    out, ex = {}, {}
    for j, p in ps.items():
        p.join(timeout)
        if p.is_alive(): p.terminate(); p.join(5); out[j] = "TIMEOUT"
        ex[j] = p.exitcode
    want = [j for j in ps if out.get(j) != "TIMEOUT" and ex[j] == 0]      # a child that ran to the end owes exactly one result; exit code 7 is the deliberate cut; anything else is accounted below
    for _ in want:
        try: j, r = q.get(timeout=10); out[j] = r
        except Exception: break
    for j in ps:
        if j in out: continue
        out[j] = "EXIT" if ex[j] == 7 else ("NO_RESULT:exit=%s" % ex[j])
    ev = {}; d = str(path) + ".ev"
    for j in ps:
        f = os.path.join(d, j + ".json"); ev[j] = _json.load(open(f)) if os.path.exists(f) else {}
    return {"results": out, "events": ev, "exit": ex}


def snapshot(path):
    from stage_a.storage.authority_class import SimulationStore, approve_test_adapter
    from stage_a.storage.file_object_store import FileObjectStore
    import json
    approve_test_adapter(FileObjectStore); st = SimulationStore(FileObjectStore(path))
    claims = st.list_prefix("sim-recording/audit/"); res = {}; dec = [json.loads(st.get(k)[0])["st"] for k in st.list_prefix("sim-recording/decision/")]
    for k in st.list_prefix(RESERVE):
        d = json.loads(st.get(k)[0]); res[k] = (d.get("kind"), d["st"])
    der = [json.loads(st.get(k)[0]) for k in st.list_prefix("sim-recording/derived/")]
    vals = sorted(struct.unpack(">d", bytes.fromhex(d["bits"]))[0] for d in der)
    return {"claims": len(claims), "res": sorted(v[1] for v in res.values()), "kinds": sorted(v[0] for v in res.values()), "values": vals, "dec": sorted(dec)}
