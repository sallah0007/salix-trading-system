import sys; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r100_c1_model as C
def run(n,f):
    try: print(n,'->',f())
    except BaseException as e: print(n,'RAISED',type(e).__name__,str(e)[:100])
def a():
    r=C.mk(); p=r.v.prove(r.view,'K'); return r.use(proof=p,hooks={'before_promote':C.widen(r)})
run('19a widen alone',a)
def b():
    r=C.mk(); p=r.v.prove(r.view,'K'); return r.use(proof=p,hooks={'before_promote':lambda:r.v._issued.clear()})
run('19b clear issuance alone',b)
def c():
    r=C.mk(); p=r.v.prove(r.view,'K'); w=C.widen(r)
    def h(): w(); r.view.mandatory=None
    return r.use(proof=p,hooks={'before_promote':h})
run('19c widen then mandatory=None',c)
def d():
    r=C.mk(); p=r.v.prove(r.view,'K')
    def h(): s=dict(r.v._issued); r.v._issued.clear(); r.v._issued.update(s)
    return r.use(proof=p,hooks={'before_promote':h})
run('19d clear then restore identical issuance',d)
def e():
    r=C.mk(); p=r.v.prove(r.view,'K'); w=C.widen(r)
    def h():
        w(); s=dict(r.v._issued); r.v._issued.clear(); r.v._issued.update(s); r.view.mandatory=None
    return r.use(proof=p,hooks={'before_promote':h})
run('19e widen+clear/restore+None',e)
