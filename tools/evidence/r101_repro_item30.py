import sys, copy, json; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r89_pre_seal as U
from tests.trk_stage_a.test_r88_cross_store import open_mixed, F, O
f = U.cut('before_progress_recorded'); im = f.images()
w0 = F.R.capture({n: F.R.inmemory_reader(F._mk(copy.deepcopy(img))) for n, img in im.items()}, witness_id="W-pre", namespace=F.NS, expected_roles=F.ROLES, transitions=F.TRANS)
dm = copy.deepcopy(im); dm["audit"].clear()
pk = next(k for k in dm["ledger"] if k.startswith("sim-feed/plan/")); pl = json.loads(dm["ledger"][pk]); pl["config"]["approval_ids"] = ["C-OTHER", "P-OTHER"]; dm["ledger"][pk] = json.dumps(pl, sort_keys=True).encode()
def real(imgs, w):
    try:
        g = O.open_replay(copy.deepcopy(imgs), w, trusted_hash=w.witness_hash, latest_hash=w.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES).world
        return "OPENED", g.read()["status"]
    except Refusal as e: return "HELD", e.code[:90]
    except Exception as e: return "RAISED", type(e).__name__, str(e)[:80]
print("pre-damage witness, undamaged:", real(im, w0))
print("pre-damage witness, damaged  :", real(dm, w0))
try:
    g = open_mixed(dm); print("helper open_mixed damaged     : opened", g.read()["status"])
    try: g.resume(g.w.auth.evidence()); print("   resume -> OK", g.read()["status"], "approval_ids", g.cfg["approval_ids"], "audit keys", len(g.images()["audit"]))
    except Refusal as e: print("   resume HELD", e.code[:90])
except Refusal as e: print("helper HELD", e.code[:90])
