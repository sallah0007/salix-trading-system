import sys, json, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r98_integrated as I
from stage_a.candidate_s3a import sim_composite as K, sim_stored_values as SV
from stage_a.errors import Refusal
def run(name, fn):
    try: print(name, '->', fn())
    except Refusal as e: print(name, '-> HELD', e.code[:80])
    except BaseException as e: print(name, '-> RAISED', type(e).__name__, str(e)[:60])
def stale():
    f,c,L,v,s,e = I.mk(); series,h = SV.default_source(); series['close'][1]+=0.25
    plan, issues = SV.derive(f.images(), (series,h)); d = f.stores()['rows']._d
    for mh,p in plan.items():
        for k,b in p['stored'].items(): d[k] = (b, d[k][1])
    k = K.Composite(f,c,L,v,s.get, source=(series,h)); k.run(); a = k.seal()
    return k.read(a)['status'], K.verify_cold(K.carry(k.f,k.evidence,a), source=(series,h))['status'], K.verify_cold(K.carry(k.f,k.evidence,a))['status']
run('12a stale hash (series changed, hash not)', stale)
def empty():
    f,c,L,v,s,e = I.mk(); k = K.Composite(f,c,L,v,s.get, source=()); k.run(); return 'sealed'
run('12b source=()', empty)
