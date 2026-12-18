import sys, copy; STRICT = len(sys.argv) > 1; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r99_new_effect as W
def attempt(state, kind, loss):
    w, src = W.states()[state]; f = W.F.Feed.compose(copy.deepcopy(W.IMG), historical=w, witness_source=src)
    f.rec.strict_loss = STRICT
    if loss == "decision": del f.rec._astore._d[W.dkey(W.IMG)]
    else: f.audit_store._d.clear() if hasattr(f, "audit_store") else None
    b = copy.deepcopy(f.images()); ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f)
    ids = {"replay": None, "op": ("C-OTHER", "P-OTHER")}[kind]
    try: res = f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, val, approvals=W.appr(f, formula, fver, sv, ids), formula_version=fver, source_view=sv); out = "OK"
    except Refusal as e: out = "HELD " + e.code[-50:]
    a = f.images(); added = sum(len(set(a[k]) - set(b[k])) for k in a); d = f.rec._astore.get(W.dkey(W.IMG)); fmt = None if d is None else ('fmt2' if b'"fmt"' in (d[0] if isinstance(d[0], bytes) else d[0].encode()) else 'legacy')
    return out, added, fmt
if __name__ == "__main__":
    for loss in ("decision", "audit"):
        for st in W.states():
            for kind in ("replay", "op"): print(loss, st, kind, attempt(st, kind, loss))
