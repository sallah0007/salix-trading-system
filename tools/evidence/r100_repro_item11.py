import sys, json, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r98_integrated as I
from stage_a.candidate_s3a import sim_composite as K, sim_stored_values as SV
from stage_a.errors import Refusal
def setup():
    f,c,L,v,s,e = I.mk(); k = K.Composite(f,c,L,v,s.get); d = f.stores()['rows']._d
    ak = next(j for j in d if j.startswith(SV.ACC)); mh = ak[len(SV.ACC):]; rec = json.loads(d[ak][0]); sk = next(j for j in d if j.startswith(SV.SV+mh))
    return f,c,k,d,ak,mh,rec,sk
def enc(o): return json.dumps(o, sort_keys=True, separators=(',',':')).encode()
def go(name, mut):
    f,c,k,d,ak,mh,rec,sk = setup()
    try:
        mut(f,c,k,d,ak,mh,rec,sk); eff0 = None
        k.run(); a = k.seal(); r = k.read(a); cold = K.verify_cold(K.carry(k.f,k.evidence,a)); cu = k.current_use()
        print(name, '-> sealed; warm', r['status'], 'cold', cold['status'], 'eligible', cu.get('eligible'))
    except Refusal as e: print(name, '-> HELD', e.code[:90])
    except BaseException as e: print(name, '-> RAISED', type(e).__name__, str(e)[:80])
def delall(f,c,k,d,ak,mh,rec,sk):
    for j in (ak, sk, SV.OBS+mh+'.json', SV.ART+rec['manifest_hash']): d.pop(j, None)
go('11a delete ak,sk,obs,art together', delall)
def setk(key, val):
    def m(f,c,k,d,ak,mh,rec,sk):
        r = json.loads(d[ak][0]); r[key] = val; d[ak] = (enc(r), d[ak][1])
    return m
go('11b graph_hash 0*64 in ak', setk('graph_hash','0'*64))
go('11c probe_batch [] in ak', setk('probe_batch',[]))
def fv(f,c,k,d,ak,mh,rec,sk):
    r = json.loads(d[ak][0]); r['feature_version']='9'; d[ak]=(enc(r), d[ak][1]); s2 = json.loads(d[sk][0]); s2['feature_version']='9'; d[sk]=(enc(s2), d[sk][1])
go('11d feature_version 9 in ak and sk', fv)
def hook(which):
    def m(f,c,k,d,ak,mh,rec,sk):
        import stage_a.candidate_s3a.sim_ml_composition as M
        M.HOOKS[which] = lambda *a, **kw: (d.pop(sk, None), M.HOOKS.pop(which, None))
    return m
for h in ('before_consume','after_consume'):
    f,c,k,d,ak,mh,rec,sk = setup()
    import stage_a.candidate_s3a.sim_ml_composition as M
    M.HOOKS[h] = lambda *a, **kw: (d.pop(sk, None), M.HOOKS.pop(h, None))
    try:
        z = k.run(); a = k.seal(); print('11e hook', h, 'sealed', k.read(a)['status'])
    except Refusal as e: print('11e hook', h, 'HELD', e.code[:90])
    except BaseException as e: print('11e hook', h, 'RAISED', type(e).__name__)
    finally: M.HOOKS.pop(h, None)
