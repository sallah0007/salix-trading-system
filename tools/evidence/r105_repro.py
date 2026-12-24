"""R105 reproduction of the Manager's counterexamples (CODER_AUTHORED_EXECUTION). Run in a worktree at the R104 head (`4412002a`) for the BEFORE file and at the R105 head for the AFTER file: `PYTHONPATH=<tree> python -B tools/evidence/r105_repro.py`. Each line: CASE<TAB>RESULT. Uses only APIs that exist on both heads (the positive case reports NO_REQUIREMENT_API where `require_positive` does not exist)."""
import os, sys, copy, sqlite3, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import tests.trk_stage_a.conftest      # noqa: F401
from stage_a.errors import Refusal, UnknownCommit
def p(case, result): print("%s\t%s" % (case, result)); sys.stdout.flush()
def code(fn):
    try: fn(); return None
    except Refusal as e: return e.code
    except UnknownCommit: return "UNKNOWN_COMMIT"
    except Exception as e: return "EXC:" + type(e).__name__
def c1():
    from tests.trk_stage_a.test_r103_joint import full
    from tests.trk_stage_a.test_r104_joint import solo_connected
    b, ins = full(); got, w, c = solo_connected(b); ins["APPROVAL"].withdraw(); real = c.health_current; st = {"n": 0}
    def hc():
        st["n"] += 1
        if st["n"] == 1: v = real(); ins["APPROVAL"].set(True); return v
        return "HELD:HEALTH_HOLD"
    c.health_current = hc; p("1 standalone Manager sequence current_eligible", c.current_eligible()[0])
def _cw(prereq):
    from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_recording as REC, sim_composite as K, sim_ancestry as AN, sim_sources as SRC
    from tests.trk_stage_a import r91_world as RW
    from tests.trk_stage_a.test_r92_provider import ledger_for
    from tests.trk_stage_a.test_r98_ancestry import expected
    from tests.trk_stage_a.test_r104_joint import fx
    f0 = F.Feed.new_connected(F.STEPS, {"fw_ml": "ML_FW_AUGMENTED", "learned": list(RW.LEARNED)}); f0.run()
    w = REC.HistoricalWitness.capture("W-R105", f0.rec._astore, include_current=True); src = REC.WitnessSource().pin(w)
    g = F.Feed.compose_connected(copy.deepcopy(f0.images()), f0.anchors, historical=w, witness_source=src, expect_strict_loss=True)
    c = M.SimFwMlConsume(g); SRC.connect(c, fx(), prereq); L, ver = ledger_for(c, available_at=9); g_, pn = expected(c, "direct"); s_ = AN.AuthoritativeSource(g_, pn)
    return g, c, K.Composite(g, c, L, ver, s_.get), w, src
def _run(k, hooks=None):
    from stage_a.candidate_s3a import sim_ml_composition as M
    from tests.trk_stage_a import test_r102_effect as E
    from tests.trk_stage_a.test_r103_joint import T
    st = {"on": False, "kind": "direct"}; M.HS = E.E.factory(M, st)
    for n, h in (hooks or {}).items(): M.HOOKS[n] = h
    try: return T.code(k.run)
    finally:
        M.HS = E.E.ORIG["M"]
        for n in (hooks or {}): M.HOOKS.pop(n, None)
def c2():
    from tests.trk_stage_a.test_r103_joint import full
    out = {}
    for name in ("before_run", "after_consume"):
        b, ins = full(); g, c, k, w, src = _cw(b)
        if name == "before_run": src.revoke(w.source_id); got = _run(k)
        else: got = _run(k, {"after_consume": lambda: src.revoke(w.source_id)})
        out[name] = (str(got)[:60], c.effects(), len(k.evidence._d) if hasattr(k.evidence, "_d") else None)
    p("2 witness revoked: (result, effects, seals) per point", out)
def c3():
    from tests.trk_stage_a.test_r104_joint import solo_connected
    from tests.trk_stage_a.test_r103_joint import full
    b, ins = full(); got, w, c = solo_connected(b)
    def mut(): c.joint_expected["APPROVAL"] = ("NEW-ID", "SCOPE-ML")
    p("3a joint_expected mutable in place", code(mut) is None)
    def d():
        del c.connected; c.joint_strict = False; c.prereq = None
    r = code(d); p("3b del connected then reset joint_strict/prereq", "ALLOWED" if r is None else r)
def c4():
    from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
    ds = DurableObjectStore(tempfile.mkdtemp() + "/s.db"); ds.declare_input("X", "ID", "S", True)
    p("4a identity integer 1 on update", code(lambda: ds.set_input("X", True, identity=1)) or "ACCEPTED"); p("4b identity True on update", code(lambda: ds.set_input("X", True, identity=True)) or "ACCEPTED"); p("4c scope integer 1 on update", code(lambda: ds.set_input("X", True, scope=1)) or "ACCEPTED")
def c5():
    from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
    d = tempfile.mkdtemp(); db = d + "/s.db"
    try: ds = DurableObjectStore(db, busy_ms=30)
    except TypeError: ds = DurableObjectStore(db)
    ds.declare_input("APPROVAL", "ID", "S", True); rd = sqlite3.connect(db, isolation_level=None); rd.execute("BEGIN"); rd.execute("SELECT * FROM kv").fetchall()
    first = code(lambda: ds.insert_conditional("k1", b"v1", lambda: None)); st = (ds._tx, ds._c.in_transaction); rd.execute("ROLLBACK")
    nxt = ds.insert_conditional("k2", b"v2", lambda: None); w = code(lambda: ds.set_input("APPROVAL", None)); ds.close(); r = DurableObjectStore(db)
    p("5 blocked COMMIT: (first call, _tx/in_transaction after, next insert, withdrawal, k1/k2 after reopen)", (first, st, nxt, w, r.get("k1") is not None, r.get("k2") is not None))
def c6():
    from stage_a.tracker import reverify_scheduler as S, reverification as RV
    from stage_a.composer.expression.manifest import Manifest
    from tests.trk_stage_a.fixtures import momentum_manifest
    from tests.trk_stage_a.test_r24_composed import core, declared, SIMS
    m = Manifest.from_dict(momentum_manifest()); st = SIMS(); b = {"XAUUSD/H4/mom3/1": (m, declared(m), st)}
    req = getattr(RV, "require_positive", None)
    if req is None: p("6 EMPTY series, positive omitted", [i.outcome for i in S.run_reverification_pass(core(), b, ["XAUUSD/H4/mom3/1"], now=10, max_age=50)]); p("6b a caller gate returning None over an EMPTY series", [i.outcome for i in S.run_reverification_pass(core(), b, ["XAUUSD/H4/mom3/1"], now=10, max_age=50, positive=lambda *a: None)]); p("6c require_positive", "NO_REQUIREMENT_API"); return
    from stage_a.candidate_s3a import sim_numeric as N
    g = N.RequiredGate(lambda s: {"close": [None] * 40}); g.admit("XAUUSD/H4/mom3/1", m, {"close": [None] * 40}, "SIM"); req(st, g)
    p("6 EMPTY series, positive omitted (required gate bound)", [i.outcome for i in S.run_reverification_pass(core(), b, ["XAUUSD/H4/mom3/1"], now=10, max_age=50)]); p("6b a caller gate returning None over an EMPTY series (required gate bound)", [i.outcome for i in S.run_reverification_pass(core(), b, ["XAUUSD/H4/mom3/1"], now=10, max_age=50, positive=lambda *a: None)])
for f in (c1, c2, c3, c4, c5, c6):
    try: f()
    except Exception as e: p(f.__name__, "SCRIPT_EXC:" + type(e).__name__ + ":" + str(e)[:120])
