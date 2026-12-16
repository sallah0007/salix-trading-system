import tests.trk_stage_a.conftest
from tests.trk_stage_a import fixtures as F
HANDOFF = False
def late(where):
    rig = F.Rig(); pkg = F.package(); rig.issue(pkg)
    real = rig.pipe._mat.materialize; keep = {}
    def wrapped(m, p): r = real(m, p); keep["r"] = r; return r
    rig.pipe._mat.materialize = wrapped
    if where == "accept":
        oa = rig.pipe._accept
        def a(*x, **k):
            keep["r"]["feature_version"] = 9
            if HANDOFF: x[3]["feature_version"] = 9
            return oa(*x, **k)
        rig.pipe._accept = a
    else:
        oc = rig.claims.consume
        def c(*x, **k): r = oc(*x, **k); keep["r"]["feature_version"] = 9; keep["r"]["manifest_hash"] = None; return r
        rig.claims.consume = c
    try: o = rig.pipe.run(pkg); res = (o.stage, o.classification, o.materialization["feature_version"])
    except Exception as e: res = ("EXC", type(e).__name__, str(e)[:70])
    cl = rig.claims.claim("CLAIM:"+pkg.request_id); return where, res, cl["state"]
print(late("accept")); print(late("consume"))

HANDOFF = True; print("handoff", late("accept"))
