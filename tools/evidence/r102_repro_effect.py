import sys, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r101_effect_boundary as E, test_r101_publication as T
M, S, P, K = E.M, E.S, T.P, T.K
def aug(kind):
    st={'on':False,'kind':kind}; M.HS=E.factory(M,st)
    try:
        f,c,ledger,v,s,e=P.mk(); k=K.Composite(f,c,ledger,v,s.get)
        undo=T.sync_wrap(c.st, lambda key: key.endswith('/commit'), lambda: st.update(on=True))
        try: got=T.code(k.run)
        finally: undo()
        print('aug', kind, got, c.effects(), k.current_use()['eligible'] if hasattr(k,'current_use') else None)
    finally: M.HS=E.ORIG['M']
def solo(kind):
    st={'on':False,'kind':kind}; S.HS=E.factory(S,st)
    try:
        c,g,p,s=P.Standalone().new()
        undo=T.sync_wrap(c.st, lambda key: True, lambda: st.update(on=True))
        try: got=T.code(c.consume, ancestry=s.get)
        finally: undo()
        print('solo', kind, got, c._writes, c.read()['status'], c.health_current())
    finally: S.HS=E.ORIG['S']
for k in ('direct','indirect','unreadable','unrelated'): aug(k); solo(k)
# audit-key loss at the same commit seam
f,c,ledger,v,s,e=P.mk(); k=K.Composite(f,c,ledger,v,s.get)
def rm():
    d=f.stores()['audit']._d
    key=next(x for x in list(d) if '/audit/' in x); del d[key]
undo=T.sync_wrap(c.st, lambda key: key.endswith('/commit'), rm)
try: got=T.code(k.run)
finally: undo()
try: seal=T.code(k.seal)
except Exception as x: seal=type(x).__name__
print('audit_loss', got, c.effects(), c.read()['status'] if hasattr(c,'read') else None, seal)
