"""R115 item 10: CROSS-PROCESS harness for the per-row acceptance + durable SIM attempt-time source (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Every child is a multiprocessing SPAWN process over ONE shared `FileObjectStore` directory and ONE `FileBackend` time file (flock-serialised Linux TEST adapters; no durability claim beyond fsync of the counter). Each child builds its OWN `FeatureJournalSet` (a distinct writer id), its OWN acceptor and its OWN time-source instance, and tries to accept the SAME committed row. A start Event releases all children together; no sleeps."""
import hashlib, json, multiprocessing as mp, os, sys

def build(root):
    """the parent: the three committed rows of the R53 rig, over the shared file store (no acceptance yet); returns the row hashes"""
    from stage_a.storage.authority_class import approve_test_adapter
    from stage_a.storage.file_object_store import FileObjectStore
    from stage_a.tracker.materialization import row_store as RS
    from stage_a.tracker.materialization.state_rows import StateRowBuilder
    from tests.trk_stage_a import test_r53_row_acceptance as W
    approve_test_adapter(FileObjectStore); s = FileObjectStore(os.path.join(root, "store"))
    b = StateRowBuilder(W.SCHEMA, W.T, W.enc, W.dec, W.FX); rows = RS.PendingRowStore(s, W.T); ch = RS.CommittedRowChain(b, rows); out, ph = [], None
    for i, x in enumerate([1.0, 2.0, 4.0]):
        r, rc = ch.step(W.step_fn, ph, {"x": x}, **W.kw(i, origin=ph is None)); out.append(rc.row_hash); ph = rc.row_hash
    return out

def _acceptor(root, who, time_src):
    from stage_a.storage.authority_class import approve_test_adapter
    from stage_a.storage.file_object_store import FileObjectStore
    from stage_a.tracker.materialization import row_store as RS
    from stage_a.tracker.registry import FeatureJournalSet
    from stage_a.tracker import row_acceptance as RA
    from tests.trk_stage_a import test_r53_row_acceptance as W
    approve_test_adapter(FileObjectStore); s = FileObjectStore(os.path.join(root, "store")); rows = RS.PendingRowStore(s, W.T); js = FeatureJournalSet(s, who)
    return RA.RowAcceptor(js, rows, W.T, time_src, W.CP()), js, rows

def child(root, who, row_hash, go, q, fence, mode, bar=None):
    import tests.trk_stage_a.conftest  # noqa: F401
    from stage_a.candidate_s3a import sim_attempt_time as ATM
    from tests.trk_stage_a import test_r53_row_acceptance as W
    from stage_a.errors import Refusal, StaleFence
    ts = ATM.DurableAttemptTime(ATM.FileBackend(os.path.join(root, "time.json")), start=100, fence=fence, witness=ATM.FileWitness(os.path.join(root, "witness")))
    minted = []; om = ts.mint
    def mint(): v = om(); minted.append(v); return v
    ts.mint = mint
    st = {"n": 0}
    if bar is not None:      # every child has READ the same head and MINTED before ANY child appends: a real compare-and-set race (the barrier outcome is recorded, never swallowed)
        from stage_a.coordination import object_store_journal as OJ
        oa = OJ.ObjectStoreJournal.append
        def app(self, basis, kind, body, *a, **k):
            if st["n"] == 0:
                st["n"] = 1
                try: bar.wait(60)
                except Exception as e: st["bar"] = type(e).__name__
            return oa(self, basis, kind, body, *a, **k)
        OJ.ObjectStoreJournal.append = app
    a, js, rows = _acceptor(root, who, ts); go.wait(30); out = {"who": who, "minted": minted}
    if bar is not None: out["rendezvous"] = st      # R117: the child REPORTS its rendezvous (n = reached, bar = the exception name if the wait failed); the parent verifies it, nothing is swallowed
    try:
        r = W.acc(a, row_hash); out.update(ok=True, seq=r.seq, record_hash=r.record_hash, time=json.loads(r.body_json)["canonical_accepted_at"], epoch=json.loads(r.body_json)["sifp_fencing_epoch"])
    except Exception as e: out.update(ok=False, exc=type(e).__name__, code=getattr(e, "code", None))
    out["minted"] = list(minted); q.put(out)

def verify_rendezvous(res, codes, strict=False):
    """R117: the parent verifies EVERY rendezvous and exit. strict=True: every child reached the same barrier and the wait did not break. strict=False (a real compare-and-set race): a child that lost the epoch race may be refused with a typed code BEFORE it reaches the append; then (and only then) its partner's barrier wait may time out. A child that neither rendezvoused nor was refused, a wait that broke with no early refusal to explain it, and any non-zero exit are all reported (previously the BrokenBarrierError was swallowed into a local variable)"""
    st = lambda r: r.get("rendezvous") or {}
    early = [r["who"] for r in res if st(r).get("n") == 0 and not r["ok"] and r.get("code")]
    bad = []
    for r in res:
        n, br = st(r).get("n"), "bar" in st(r)
        if strict: ok = n == 1 and not br
        else: ok = (n == 1 and not br) or (n == 1 and br and bool(early)) or r["who"] in early
        if not ok: bad.append((r["who"], st(r)))
    return bad + [("exit", c) for c in codes if c != 0]
def run(root, row_hash, whos, fence=1000, mode=None, race=False, abort_barrier=False):
    ctx = mp.get_context("spawn"); go, q = ctx.Event(), ctx.Queue(); bar = ctx.Barrier(len(whos)) if race else None
    ps = [ctx.Process(target=child, args=(root, w, row_hash, go, q, fence, mode, bar)) for w in whos]
    if abort_barrier and bar is not None: bar.abort()
    for p in ps: p.start()
    go.set(); res = [q.get(timeout=120) for _ in ps]
    for p in ps: p.join(60)
    return sorted(res, key=lambda r: r["who"]), [p.exitcode for p in ps]
