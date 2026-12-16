import sys; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r99_c1_model as C
def run(n, f):
    try: print(n, '->', f())
    except BaseException as e: print(n, 'RAISED', type(e).__name__, str(e)[:100])
def a():
    r = C.Rig4(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',)); first = r.use()
    def hook(): r.view.mandatory = frozenset({'ROWS','SEGMENTS'})
    r2 = C.Rig4(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',)); i = r2.use(hooks={'before_promote': hook}); n = r2.use(); return first, i, n
run('8a mandatory widened at before_promote (initial, same-call, next)', a)
def b():
    r = C.Rig4(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',))
    def hook(): r.view.mandatory = frozenset({'ROWS','SEGMENTS'})
    return r.use(hooks={'after_base': hook})
run('8b mandatory widened at after_base', b)
def c():
    r = C.Rig4(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',))
    def hook(): r.v._issued.clear()
    return r.use(hooks={'before_promote': hook})
run('8c verifier withdrawn at before_promote', c)
def d():
    r = C.Rig4(covers=(), kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',)); C.raw4(r, kinds=('ROWS','SEGMENTS'))
    def hook(): r.reg.exemptions['K']['expires'] = 0
    return r.use(hooks={'before_promote': hook})
run('8d exemption row changed at before_promote', d)
def e():
    r = C.Rig4(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',))
    def hook(): r.reg.rows['K']['app'] = ('ROWS',)
    return r.use(hooks={'before_promote': hook})
run('8e applicable set changed at before_promote', e)
def f():
    r = C.Rig4(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',)); o = [r.use()]
    def hook(): r.view.mandatory = frozenset({'ROWS','SEGMENTS'})
    o.append(r.use(hooks={'before_promote': hook})); o.append(r.use()); return o
run('8f brief sequence (same r: initial, hooked, next)', f)
