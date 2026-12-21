"""R122 S1: the REAL OS-process side of the atomic row acceptance over ONE SQLite file (SIM; CODER_AUTHORED_EXECUTION). `python -B -m tests.trk_stage_a.r122_proc accept <db> <wrap 0|1> <row_hash> <recover 0|1>` accepts one row through the shipped `RowAcceptor` with an `AtomicAttemptTime` bound to the journal store and prints one JSON line. Faults are the shipped R104 environment points (`R104_PAUSE_AT`, `R104_CRASH_AT`, `R104_NTH`) plus `R122_LOSE_ACK=1` (the next commit lands and its acknowledgement is lost)."""
import json, os, sys
from stage_a.storage.authority_class import SimulationStore
from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
from stage_a.candidate_s3a import sim_attempt_time as ATM
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from stage_a.tracker.registry import FeatureJournalSet
from stage_a.tracker import row_acceptance as RA
from stage_a.coordination.object_store_journal import ObjectStoreJournal as OSJ
from tests.trk_stage_a import test_r53_row_acceptance as W

def open_store(db, wrap):
    if not os.path.isabs(db): raise ValueError("R123: a worker database path must be ABSOLUTE (a relative name such as `accept` once left a tracked SQLite file in the repository root)")
    st = DurableObjectStore(db); return SimulationStore(st) if wrap else st
def build(db, wrap=False):
    """the three committed rows of the R53 rig over the SQLite file; returns their hashes (no acceptance yet)"""
    s = open_store(db, wrap); b = StateRowBuilder(W.SCHEMA, W.T, W.enc, W.dec, W.FX); rows = RS.PendingRowStore(s, W.T); ch = RS.CommittedRowChain(b, rows); out, ph = [], None
    for i, x in enumerate([1.0, 2.0, 4.0]):
        r, rc = ch.step(W.step_fn, ph, {"x": x}, **W.kw(i, origin=ph is None)); out.append(rc.row_hash); ph = rc.row_hash
    return out
def acceptor(db, wrap, recover, who="acceptor-1", floor=None):
    s = open_store(db, wrap); rows = RS.PendingRowStore(s, W.T); js = FeatureJournalSet(s, who)
    return RA.RowAcceptor(js, rows, W.T, ATM.AtomicAttemptTime(start=20, fence=60, recover=recover, floor=floor), W.CP()), s
def records(db, wrap, row_hashes):
    s = open_store(db, wrap); rows = RS.PendingRowStore(s, W.T); out = []
    for h in row_hashes:
        j = OSJ(s, RA.row_namespace(rows.load(h)), "reader"); out.append([(r.seq, json.loads(r.body_json)["canonical_accepted_at"], r.record_hash) for r in j.read_from(1)])
    return out
def main(argv):
    db, wrap, h, recover = argv[2], argv[3] == "1", argv[4], argv[5] == "1"
    try: a, s = acceptor(db, wrap, recover)
    except Exception as e: print(json.dumps({"ok": False, "exc": type(e).__name__, "code": getattr(e, "code", None), "at": "open"})); return      # a source that cannot be proven is HELD at the open, before any effect
    if os.environ.get("R122_LOSE_ACK") == "1":      # the acknowledgement of the FIRST atomic commit (not of any earlier single-key write) is lost: the commit lands, the caller hears UnknownCommit
        inner = getattr(s, "_i", s); real = inner.txn
        def lossy(checks, writes, real=real, inner=inner): inner.lose_ack_on_next_write = True; return real(checks, writes)
        inner.txn = lossy
    try: r = W.acc(a, h); print(json.dumps({"ok": True, "seq": r.seq, "time": json.loads(r.body_json)["canonical_accepted_at"], "record_hash": r.record_hash}))
    except Exception as e: print(json.dumps({"ok": False, "exc": type(e).__name__, "code": getattr(e, "code", None)}))
if __name__ == "__main__":
    import tests.trk_stage_a.conftest  # noqa: F401
    main(sys.argv)
