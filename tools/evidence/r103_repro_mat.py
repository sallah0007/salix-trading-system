import tests.trk_stage_a.conftest
from tests.trk_stage_a import fixtures as F
from stage_a.tracker.verification.stateful_verifier import *
import json
def run(mut):
    rig = F.Rig(); pkg = F.package(); rig.issue(pkg)
    real = rig.pipe._mat.materialize
    def wrapped(m, p):
        rec = dict(real(m, p)); mut(rec); return rec
    rig.pipe._mat.materialize = wrapped
    try: o = rig.pipe.run(pkg)
    except Exception as e: return ("EXC", type(e).__name__, str(e)[:60], rig.claims.claim("CLAIM:"+pkg.request_id)["state"] if rig.claims.claim("CLAIM:"+pkg.request_id) else None)
    return (o.status if hasattr(o,"status") else None, getattr(o,"stage",None), getattr(o,"reasons",None) and list(o.reasons)[:2], rig.claims.claim("CLAIM:"+pkg.request_id)["state"])
for name, mut in [("feature_version_int", lambda r: r.update(feature_version=1)), ("feature_key_short", lambda r: r.update(feature_key="mom3")), ("feature_key_none", lambda r: r.update(feature_key=None)), ("manifest_hash_none", lambda r: r.update(manifest_hash=None))]:
    print(name, run(mut))
