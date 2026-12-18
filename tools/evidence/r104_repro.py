"""R104 repro, runs unchanged on the R103 tip (9f71c8a) and on the R104 tree (CODER_AUTHORED_EXECUTION). Prints the ACTUAL persisted bytes (length, sha256) of the decision record before damage and after the normal recovery, for the legacy default path and (where the API exists) the connected path; plus the maintenance-path positive-comparison gate presence. Usage: PYTHONPATH=. python -B tools/evidence/r104_repro.py"""
import copy, hashlib, inspect, tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r102_recording as R, test_r99_new_effect as W
from stage_a.candidate_s3a import sim_feed as F, sim_open as O, sim_recording as REC
def sha(b): return None if b is None else hashlib.sha256(b).hexdigest()[:16]
w0, s0 = W.states()["valid"]; img = copy.deepcopy(W.IMG)
cw = F.R.capture({n: F.R.inmemory_reader(F._mk(copy.deepcopy(i))) for n, i in img.items()}, witness_id="W-cold", namespace=F.NS, expected_roles=F.ROLES, transitions=F.TRANS)
k = W.dkey(W.IMG)
g = O.open_replay(copy.deepcopy(img), cw, trusted_hash=cw.witness_hash, latest_hash=cw.witness_hash, expect_namespace=F.NS, compose=lambda st: F.Feed.compose(st, historical=w0, witness_source=s0), readers_of=lambda x: x.readers(), expected_roles=F.ROLES).world
if True:  # legacy default path
    good = R.raw(g.rec, k); del g.rec._astore._d[k]; s0.revoke(w0.source_id); got = R.call(g); b = R.raw(g.rec, k)
    print("legacy_default_cold_recovery", got, "original_len=%s sha=%s" % (len(good), sha(good)), "recovered_len=%s sha=%s" % (None if b is None else len(b), sha(b)), "same_as_original=" + str(b == good), g.read()["status"])
if hasattr(F.Feed, "new_connected"):
    from tests.trk_stage_a import test_r104_recovery as RR
    for kind in RR.KINDS:
        f, cls, w, src = RR.build(kind); kk = RR.dk(f); good = RR.raw(f, kk); g = RR.reopen(cls, f, w, src); del g.rec._astore._d[kk]
        res, err = RR.save(g); b = RR.raw(g, kk)
        print("connected_cold_recovery", kind, err, "original_len=%d sha=%s" % (len(good), sha(good)), "recovered_len=%s sha=%s" % (None if b is None else len(b), sha(b)), "same_as_original=" + str(b == good), g.read()["status"])
        f, cls, w, src = RR.build(kind); kk = RR.dk(f); g = RR.reopen(cls, f, w, src); del g.rec._astore._d[kk]; src.revoke(w.source_id); b0 = copy.deepcopy(g.images()); res, err = RR.save(g)
        print("connected_witness_revoked", kind, err, "bytes_written=" + str(g.images() != b0))
else: print("connected_cold_recovery NOT_AVAILABLE (no Feed.new_connected on this tree)")
from stage_a.tracker import reverification as RV
print("maintenance_positive_gate_param", "positive" in inspect.signature(RV.reverify_pinned).parameters)
