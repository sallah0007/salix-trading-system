import sys, struct; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.candidate_s3a import sim_numeric as N, sim_stored_values as SV, sim_composite as K
from tests.trk_stage_a import test_r98_integrated as I
# Manager integer oracle: q[t]=400+2t +/- int(t>=j), j=1..29, close=q/4
def mf(op, w):
    from tests.trk_stage_a import test_r98_numeric as TN
    return None
src = SV.default_source(); print('default close series:', src[0]['close'][:8], 'n=', len(src[0]['close']), 'uniform?', len(set(src[0]['close'])) == 1)
f, c, L, v, s, e = I.mk(); k = K.Composite(f, c, L, v, s.get)
real = N.EV._window_value
def mutant(node, op, t, get):
    if op == 'rolling_mean': return get(node['args'][0], t)
    return real(node, op, t, get)
N.EV._window_value = mutant
try:
    try: k.run(); print('connected with rolling_mean mutant: effects', c.effects())
    except Exception as ex: print('connected with mutant HELD', getattr(ex, 'code', type(ex).__name__)[:80], c.effects())
finally: N.EV._window_value = real
