"""R103 repro (R102 tip API only): (1) strict recovery with NO PQ preinstalled and a put wrapper revoking at the key; (2) the Manager cold repro: open_replay with a pre-damage witness, decision deleted, witness revoked, default (legacy) mode."""
import copy, tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r102_recording as R, test_r99_new_effect as W
f, r, w, src, key = R.build(); real = r._astore.put_if_absent
def p(k, d):
    if k == key: src.revoke(w.source_id)
    return real(k, d)
r._astore.put_if_absent = p; got = R.call(f); b = R.raw(r, key); print("revoked_at_put_no_layer", got, None if b is None else len(b), f.read()["status"])
from stage_a.candidate_s3a import sim_feed as F, sim_open as O
w0, s0 = W.states()["valid"]; img = copy.deepcopy(W.IMG)
cw = F.R.capture({n: F.R.inmemory_reader(F._mk(copy.deepcopy(i))) for n, i in img.items()}, witness_id="W-cold", namespace=F.NS, expected_roles=F.ROLES, transitions=F.TRANS)
g = O.open_replay(copy.deepcopy(img), cw, trusted_hash=cw.witness_hash, latest_hash=cw.witness_hash, expect_namespace=F.NS, compose=lambda st: F.Feed.compose(st, historical=w0, witness_source=s0), readers_of=lambda x: x.readers(), expected_roles=F.ROLES).world
k = W.dkey(W.IMG); good = R.raw(g.rec, k); del g.rec._astore._d[k]; s0.revoke(w0.source_id); got = R.call(g); b = R.raw(g.rec, k)
print("cold_default_after_revoke", got, None if b is None else len(b), "same_as_original=" + str(b == good), g.read()["status"])
