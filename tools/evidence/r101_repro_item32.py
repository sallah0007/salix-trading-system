import sys, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_ml_composition as M, sim_ml_standalone as S
from tests.trk_stage_a import test_r100_publication as P
class Reader:
    def __init__(self, s): self._s = s
    def get(self): return self._s.get()
    def token(self): return self._s.token()
def sync_wrap(store, match, act):
    real = store.put_if_absent
    def put(key, raw):
        if match(key): act()
        return real(key, raw)
    store.put_if_absent = put; return lambda: setattr(store, "put_if_absent", real)
def aug_reader(how):
    f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, Reader(s).get); tl = P.Timeline()
    P.trip(c.st, lambda key: key.endswith('/commit'), s, how, tl)
    try:
        try: k.run(); out = 'RAN'
        except Refusal as x: out = x.code[:70]
    finally: P.finish(c.st)
    return ("AUG reader", how, out, c.effects(), k.read()['status'] if hasattr(k, 'read') else '?', tl.ev)
def solo_reader(how):
    c, g, p, s = P.Standalone().new() if False else (None, None, None, None)
    u = P.Standalone(); c, g, p, s = u.new(); tl = P.Timeline(); P.trip(c.st, lambda key: True, s, how, tl)
    try:
        try: z = c.consume(ancestry=Reader(s).get); out = 'RAN'
        except Refusal as x: out = x.code[:70]
    finally: P.finish(c.st)
    return ("SOLO reader", how, out, c._writes, c.read()['status'], tl.ev)
for how in ("drop", "aba"):
    for fn in (aug_reader, solo_reader):
        try: print(fn(how))
        except Exception as ex: print(fn.__name__, how, 'RAISED', type(ex).__name__, str(ex)[:100])
# synchronous wrapper immediately before real put (native fenced source)
def aug_sync(how, keyf):
    f, c, L, v, s, e = P.mk(); k = K.Composite(f, c, L, v, s.get); act = (lambda: s.drop()) if how == 'drop' else (lambda: P.aba(s)); undo = sync_wrap(c.st, keyf, act)
    try:
        try: k.run(); out = 'RAN'
        except Refusal as x: out = x.code[:70]
    finally: undo()
    return ("AUG sync", how, out, c.effects())
def solo_sync(how):
    u = P.Standalone(); c, g, p, s = u.new(); act = (lambda: s.drop()) if how == 'drop' else (lambda: P.aba(s)); undo = sync_wrap(c.st, lambda k: True, act)
    try:
        try: c.consume(ancestry=s.get); out = 'RAN'
        except Refusal as x: out = x.code[:70]
    finally: undo()
    return ("SOLO sync", how, out, c._writes, c.read()['status'])
for how in ("drop", "aba"):
    for fn in (lambda h: aug_sync(h, lambda k: k.endswith('/commit')), solo_sync):
        try: print(fn(how))
        except Exception as ex: print('sync', how, 'RAISED', type(ex).__name__, str(ex)[:100])
