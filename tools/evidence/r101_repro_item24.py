import sys, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import r91_world as R
def one(label, change, pre=False):
    cfg = dict(fw_ml='ML_FW_AUGMENTED', learned=list(R.LEARNED), issued=list(R.LEARNED), approval_ids=['C-R86', 'P-R86'])
    f = R.F.Feed.new(R.F.STEPS, cfg)
    if pre: cfg['issued'][0] = 'CHANGED'
    try:
        if not pre: f.run(lambda lab: (change(cfg) if lab == label else None))
        else: f.run()
        d = f.cfg.get('issued'); 
        try: cs = R.cold(f); rd = cs[0].read() if False else cs[0].read()
        except Exception as e: rd = ('RAISED', type(e).__name__, str(e)[:60])
        print(label, 'plan=', f._plan_obj() if hasattr(f,'_plan_obj') else None, 'warm', f.read()['status'] if hasattr(f,'read') else None, 'cold', (rd if isinstance(rd, tuple) else (rd['status'], rd.get('reason', ''))))
    except Refusal as e: print(label, 'HELD', e.code[:90])
    except Exception as e: print(label, 'RAISED', type(e).__name__, str(e)[:90])
chg = lambda cfg: cfg['issued'].__setitem__(0, 'CHANGED')
for lab in ('planned', 'admitted0', 'legFW_done', 'legML_done'): one(lab, chg)
one('pre', chg, pre=True)
cfg = dict(fw_ml='ML_FW_AUGMENTED', learned=list(R.LEARNED), issued=list(R.LEARNED), approval_ids=['C-R86', 'P-R86'])
f = R.F.Feed.new(R.F.STEPS, cfg)
print('alias learned', f.cfg['learned'] is cfg['learned'], 'issued', f.cfg['issued'] is cfg['issued'], 'approval_ids', f.cfg.get('approval_ids') is cfg['approval_ids'])
