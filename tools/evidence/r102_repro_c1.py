import sys; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r101_c1_model as C
r=C.mk(); p=r.v.prove(r.view,'K')
def hook():
    x=r.v._issued; saved=dict(x)
    x |= {key:None for key in saved}
    x |= saved
print('c1_ior', r.use(proof=p,hooks={'before_promote':hook}))
