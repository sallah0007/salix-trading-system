import sys, copy, json; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r99_new_effect as W
from stage_a.errors import Refusal
def mutate(f, how):
    d = f.rec._astore._d; key = W.dkey(W.IMG); raw, t = d[key]
    if how == 'intact': return
    if how == 'delete': del d[key]; return
    if how == 'brace': d[key] = (b'{', t); return
    if how == 'null': d[key] = (b'null', t); return
    o = json.loads(raw)
    if how == 'fmt_none': o['fmt'] = None
    elif how == 'fmt_xyz': o['fmt'] = 'XYZ'
    elif how == 'cd0': o['cd'] = '0' * 64
    elif how == 'op0': o['op'] = '0' * 64
    d[key] = (json.dumps(o, sort_keys=True, separators=(',', ':')).encode(), t)
def go(state, how, kind):
    w, src = W.states()[state]; f = W.F.Feed.compose(copy.deepcopy(W.IMG), historical=w, witness_source=src); mutate(f, how); b = copy.deepcopy(f.images())
    ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f); ids = None if kind == 'same' else ('C-OTHER', 'P-OTHER')
    try: res = f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, val, approvals=W.appr(f, formula, fver, sv, ids), formula_version=fver, source_view=sv); out = 'OK%s' % (res,)
    except Refusal as e: out = 'HELD ' + e.code[:70]
    except Exception as e: out = 'RAISED %s' % type(e).__name__
    a = f.images(); n = sum(len(set(a[k]) - set(b[k])) + sum(1 for x in a[k] if x in b[k] and a[k][x] != b[k][x]) for k in a)
    try: rd = f.rec.read_decision(inst, tf, formula, ot)[0]
    except Exception as e: rd = 'RAISED'
    return out, n, rd
for how in ('intact','delete','brace','null','fmt_none','fmt_xyz','cd0','op0'):
    for kind in ('same','op'):
        print('%-9s %-5s' % (how, kind), {st: go(st, how, kind) for st in ('valid',)} if '--valid-only' in sys.argv else [ (st,)+go(st, how, kind) for st in W.states()][:6])
