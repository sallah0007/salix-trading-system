import sys, json, traceback
sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r98_c1_model as B, test_r98_numeric as N, test_r98_integrated as I, test_r98_composite as T
import stage_a.candidate_s3a.sim_composite as K
def run(name, fn):
    try: print(name, '->', fn())
    except BaseException as e: print(name, 'RAISED', type(e).__name__, str(e)[:120])
# item 8
def a():
    r=B.Rig3(); B.raw3(r); return r.use()
run('8a exempt inconsistent grant', a)
def b():
    r=B.Rig3(); r.exempt(('ROWS',),'X',5)
    return r.use(hooks={'before_promote':lambda:setattr(r.anchor,'down',True)})
run('8b anchor down before_promote', b)
def c():
    r=B.Rig3(kinds=('SEGMENTS',)); return r.use()
run('8c SEGMENTS kinds', c)
# item 9
run('9a sqrt None', lambda: N.N.check(N.SQRT(),{'close':[None]}))
run('9b sqrt None,-1', lambda: N.N.check(N.SQRT(),{'close':[None,-1.]}))
run('9c sqrt 0', lambda: N.N.check(N.SQRT(),{'close':[0.]}))
run('9d sqrt -1', lambda: N.N.check(N.SQRT(),{'close':[-1.]}))
def e():
    with N.Inject(N.EV): return N.N.check(N.SQRT(),{'close':[2.]})
run('9e inject EV [2.]', e)
print('paths=() ->', N.N.check(N.SQRT(),{'close':[2.]},paths=())['status'])
print('paths dup ->', N.N.check(N.SQRT(),{'close':[2.]},paths=('batch','batch','lazy','incremental'))['status'])
print('paths 3 ->', N.N.check(N.SQRT(),{'close':[2.]},paths=('batch','lazy','incremental'))['status'])
print('mixed None,4 ->', N.N.check(N.SQRT(),{'close':[None,4.]})['status'])
