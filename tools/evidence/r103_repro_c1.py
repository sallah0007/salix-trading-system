import sys; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r102_c1_model as C
r=C.mk(); p=r.v.prove(r.view,'K'); d=r.v._issued; saved=dict(d)
def h(*a,**k):
    d.__init__(dict.fromkeys(saved)); d.__init__(saved)
try:
    out=r.use(proof=p,hooks={'before_promote':h})
except Exception as e: out=('RAISED',type(e).__name__,str(e)[:80])
print('init_reinit', out)
# R103 model (absent on the R102 tip): the same bound `__init__` re-initialisation against the R103 tracked dict
try:
    from tests.trk_stage_a import test_r103_c1_model as C8
except ImportError:
    print('r103_model', 'ABSENT_ON_THIS_CHECKOUT')
else:
    r = C8.mk(); p = r.v.prove(r.view, 'K'); g = r.v._issued.gen
    try: out = r.use(proof=p, hooks={'before_promote': C8.reinit(r)})
    except Exception as e: out = ('RAISED', type(e).__name__, str(e)[:80])
    print('r103_model_init_reinit', out)
