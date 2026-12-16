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
