import sys, json; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import r91_world as R, test_r95_mlfeed as L
F=R.F
def feed(cfg=None, steps=None):
    try: x=F.Feed.new(steps or F.STEPS,cfg); x.run(); return x.read()['status']
    except Refusal as e: return 'HELD:'+e.code
    except Exception as e: return 'RAW:'+type(e).__name__
def mlf(cfg=None, steps=None):
    try: x=L.M.MlFeed.new(config=cfg) if steps is None else L.M.MlFeed.new(steps,config=cfg); x.run(ancestry=L.anc()); return x.read()['status']
    except Refusal as e: return 'HELD:'+e.code
    except Exception as e: return 'RAW:'+type(e).__name__
n=2**62
for name,n_ in (('2**62',n),('1e5000',10**5000)):
    ex={'extras':[(1,'Px',1.,1.,n_,'ORIGINAL_AS_OBSERVED')]}
    print(name,'extras_n  feed',feed(ex),'ml',mlf(ex))
    print(name,'p4        feed',feed({'p4':[1.,1.,n_,'H4']}),'ml',mlf({'p4':[1.,1.,n_,'H4']}))
    st=(('P1',110.,3.,8,20),('P2',990.,3.,n_,n_+1))
    print(name,'steps     feed',feed(None,st),'ml',mlf(None,st))
