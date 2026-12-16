"""R104 spawned-process worker (SIM; CODER_AUTHORED; test aid, not a service). Each invocation is a SEPARATE interpreter sharing ONLY the durable sqlite file.
  publish DB [--kind solo|aug] [--wait F] [--ready F] [--tag T]   build the deterministic ML world over the shared durable store and consume once; prints one JSON line
  revoke DB NAME | restore DB NAME | identity DB NAME ID | inspect DB   shared-input mutation / inspection
Environment R104_CRASH_AT (before_begin|after_check|after_insert|after_commit) hard-exits the process at that point of the store transaction (exit code 97).
`--wait F`: at the effect's before_write hook the process creates `--ready F` and blocks until F exists (deterministic interleaving without sleeps in the assertion)."""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tests.trk_stage_a.conftest      # noqa: F401  (the test path bootstrap used by every script here)
from stage_a.errors import Refusal, UnknownCommit
from stage_a.candidate_s3a import sim_prerequisites as PQ, sim_durable_store as D
NAMES = ("AUTHORITY", "APPROVAL", "HEALTH", "PREREQUISITE")
def boundary(st):
    b = PQ.DurableBoundary(st)
    for n in NAMES: b.declare(n, "ID-" + n, "SCOPE-ML", True)      # idempotent: never resets a revocation made by another process
    return b
def out(**k): print(json.dumps(k, sort_keys=True)); sys.stdout.flush()
def publish(db, argv):
    from stage_a.candidate_s3a import sim_ml_standalone as S, sim_ancestry as AN
    from tests.trk_stage_a import test_r93_standalone as ST
    st = D.DurableObjectStore(db); b = boundary(st)
    u = S.SimMlStandalone.new(store=st); u.strict_integrated = True; u.prereq = b
    g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); src = AN.AuthoritativeSource(g, p)
    flags = [x for x in argv if x in ("--lose-ack", "--joint")]; argv = [x for x in argv if x not in flags]; opt = dict(zip(argv[::2], argv[1::2]))
    if "--lose-ack" in flags: st.lose_ack_on_next_write = True
    if "--joint" in flags: u.joint_strict = True; u.joint_expected = {n: ("ID-" + n, "SCOPE-ML") for n in NAMES}
    if "--wait" in opt:
        w, rd = opt["--wait"], opt.get("--ready")
        def hold():
            if rd: open(rd, "w").write("ready")
            t0 = time.time()
            while not os.path.exists(w):
                if time.time() - t0 > 90: raise Refusal("barrier", code="R104_WORKER_BARRIER_TIMEOUT")
                time.sleep(0.02)
        S.HOOKS["before_write"] = hold
    try: z = u.consume(ancestry=src.get); res = {"code": None, "writes": z["writes"]}
    except Refusal as e: res = {"code": e.code, "writes": u._writes}
    except UnknownCommit as e: res = {"code": "UNKNOWN_COMMIT", "writes": u._writes}
    keys = [k for k in st._d if k.startswith("SIMULATION/mlsa/effect/")]
    out(tag=opt.get("--tag", ""), status=u.read()["status"], effects=len(keys), pid=os.getpid(), **res)
def publish_aug(db, argv):
    """FW+ML augmented consume over the SHARED durable issuer role (each process rebuilds the same deterministic world; only the issuer role is shared)"""
    from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M
    from tests.trk_stage_a import r91_world as RW, test_r98_integrated as I98, test_r102_effect as E
    st = D.DurableObjectStore(db); b = boundary(st)
    flags = [x for x in argv if x in ("--lose-ack", "--joint")]; argv = [x for x in argv if x not in flags]; opt = dict(zip(argv[::2], argv[1::2]))
    f = F.Feed.new(F.STEPS, {"fw_ml": "ML_FW_AUGMENTED", "learned": list(RW.LEARNED)}, issuer_store=st); f.run(); c = M.SimFwMlConsume(f); c.prereq = b
    if "--lose-ack" in flags: st.lose_ack_on_next_write = True
    if "--joint" in flags: c.joint_strict = True; c.joint_expected = {n: ("ID-" + n, "SCOPE-ML") for n in NAMES}
    if "--wait" in opt:
        w, rd = opt["--wait"], opt.get("--ready")
        def hold():
            if rd: open(rd, "w").write("ready")
            t0 = time.time()
            while not os.path.exists(w):
                if time.time() - t0 > 90: raise Refusal("barrier", code="R104_WORKER_BARRIER_TIMEOUT")
                time.sleep(0.02)
        M.HOOKS["before_consume"] = hold
    try: z = RW.go(c); res = {"code": None, "writes": c._writes}
    except Refusal as e: res = {"code": e.code, "writes": c._writes}
    except UnknownCommit: res = {"code": "UNKNOWN_COMMIT", "writes": c._writes}
    out(tag=opt.get("--tag", ""), status=c.read()["status"], effects=len([k for k in st._d if k.startswith("SIMULATION/fwml/effect/")]), records=len(list(st._d)), pid=os.getpid(), **res)
def main(a):
    if a[0] == "publish": return publish(a[1], a[2:])
    if a[0] == "publish-aug": return publish_aug(a[1], a[2:])
    a = list(a); busy = 60000
    if "--busy-ms" in a: i = a.index("--busy-ms"); busy = int(a[i + 1]); del a[i:i + 2]      # R105: a BOUNDED busy timeout for the entry-exclusion discrimination test
    try:
        st = D.DurableObjectStore(a[1], busy_ms=busy)
        if busy == 60000 and a[0] != "inspect": b = boundary(st)      # declarations are idempotent; a bounded-busy probe never declares (it must reach the withdrawal itself)
    except Refusal as e: return out(ok=False, code=e.code)
    try:
        if a[0] == "revoke": st.set_input(a[2], None); return out(ok=True)
        if a[0] == "restore": st.set_input(a[2], True); return out(ok=True)
        if a[0] == "identity": st.set_input(a[2], True, identity=a[3]); return out(ok=True)
    except Refusal as e: return out(ok=False, code=e.code)
    except UnknownCommit: return out(ok=False, code="UNKNOWN_COMMIT")
    if a[0] == "inspect": out(keys=sorted(st._d), inputs={n: [t[1], t[2], t[3], t[4]] for n, t in st.current_inputs().items()})
    else: raise SystemExit("unknown mode " + a[0])
if __name__ == "__main__": main(sys.argv[1:])
