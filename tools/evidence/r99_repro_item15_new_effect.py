import tests.trk_stage_a.conftest, copy, json, struct
from tests.trk_stage_a.test_r97_witness import W, pinned, IMG
from tests.trk_stage_a.test_r96_decision import dkey
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC
from stage_a.candidate_s3a.sim_fixtures import fx_r83_recording_policy as RP
from stage_a.errors import Refusal
def args(f):
    dk = next(iter(f.derived_store._d)); rec = json.loads(f.derived_store._d[dk][0]); c = rec["content"]
    _, ref, ver, inst, tf, formula, fver, sv, ot, wall, hexv = c
    val = struct.unpack(">d", bytes.fromhex(hexv))[0]; return ref, ver, inst, tf, formula, ot, wall, val, fver, sv
def appr(f, formula, fver, sv, ids=None):
    ids = ids or f.cfg["approval_ids"]; t = f.cfg["approval_t"]
    return (RP.ap("CALCULATE", t, ids[0], formula, source_view=sv, formula_version=fver), RP.ap("PERSIST_DERIVED", t, ids[1], formula, source_view=sv, formula_version=fver))
def diff(a, b): return {k: sorted(set(a[k]) ^ set(b[k])) + sorted(x for x in a[k] if x in b[k] and a[k][x] != b[k][x]) for k in a if a[k] != b[k]}
def attempt(label, w, src, kind):
    f = F.Feed.compose(copy.deepcopy(IMG), historical=w, witness_source=src); b = copy.deepcopy(f.images())
    ref, ver, inst, tf, formula, ot, wall, val, fver, sv = args(f)
    ids = None; v = val
    if kind == "value": v = val + 1.0
    if kind == "op": ids = ("C-OTHER", "P-OTHER")
    try:
        r = f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, v, approvals=appr(f, formula, fver, sv, ids), formula_version=fver, source_view=sv); out = "ok:" + str(r)[:40]
    except Refusal as e: out = "REFUSAL " + e.code[:90]
    except Exception as e: out = "RAISED %s %s" % (type(e).__name__, str(e)[:90])
    d = diff(b, f.images()); print("%-10s %-22s -> %-70s | changed %s" % (kind, label, out, {k: [x[-16:] for x in v2] for k, v2 in d.items()}))
w = W(); k = dkey(IMG)
for kind in ("replay", "value", "op"):
    s_rev = pinned(w); s_rev.revoke(w.source_id); s_rep = pinned(w); s_rep.revoke(w.source_id); s_rep.pin(w); s_stale = pinned(w); s_stale.pin(W(ent={k: ("R94", "0" * 64)}))
    for label, ww, ss in (("no witness", None, None), ("unbound source", w, REC.WitnessSource()), ("valid pin", w, pinned(w)), ("revoked", w, s_rev), ("repin after revoke", w, s_rep), ("stale pin", w, s_stale)):
        attempt(label, ww, ss, kind)
print('---- detail for op / no witness')
f = F.Feed.compose(copy.deepcopy(IMG)); b = copy.deepcopy(f.images()); ref, ver, inst, tf, formula, ot, wall, val, fver, sv = args(f)
f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, val, approvals=appr(f, formula, fver, sv, ("C-OTHER", "P-OTHER")), formula_version=fver, source_view=sv)
a = f.images()
for k in sorted(set(a['audit']) | set(b['audit'])):
    if k not in b['audit']: print('ADDED  ', k[-30:], a['audit'][k][:160])
    elif a['audit'][k] != b['audit'][k]: print('CHANGED', k[-30:], '\n   before', b['audit'][k][:200], '\n   after ', a['audit'][k][:200])
print('read after:', f.read()['status'], f.read()['problems'][:3])
