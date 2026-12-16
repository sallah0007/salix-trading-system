import sys, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ml_composition as M
from tests.trk_stage_a import test_r98_integrated as I
def lose(f):
    d = f.stores()['audit']._d; k = next(x for x in d if '/audit/' in x); saved = (k, d.pop(k)); return saved
def restore(f, saved): f.stores()['audit']._d[saved[0]] = saved[1]
def case(when):
    f, c, L, v, s, e = I.mk(); k = K.Composite(f, c, L, v, s.get); saved = None; out = {}
    if when == 'before_run': saved = lose(f)
    else:
        def h():
            nonlocal saved; saved = lose(f)
        M.HOOKS[when] = h
    try:
        try: k.run(); out['run'] = 'OK'
        except Refusal as x: out['run'] = x.code[:70]
    finally: M.HOOKS.clear()
    res = dict(when=when, run=out['run'], effects=c.effects(), feed=f.read()['status'], eligible=k.current_use()['eligible'])
    try: k.seal(); res['seal'] = 'SEALED'
    except Refusal as x: res['seal'] = x.code[:60]
    if saved is not None:
        restore(f, saved)
        try: k.run(); res['retry_after_restore'] = 'OK'; res['effects_after'] = c.effects()
        except Refusal as x: res['retry_after_restore'] = x.code[:70]
    return res
for w in ('before_run', 'before_adopt', 'after_consume'): print(case(w))
