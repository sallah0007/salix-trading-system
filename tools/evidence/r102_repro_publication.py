import sys, contextlib; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r101_publication as T
P=T.P; K=T.K
class R1(T.Reader):
    def publication(self): return contextlib.nullcontext()
class R2(R1):
    def put_phase(self): return contextlib.nullcontext()
def case(name, mk_get):
    f,c,L,v,s,e=P.mk(); k=K.Composite(f,c,L,v,mk_get(s))
    undo=T.sync_wrap(c.st, lambda key: key.endswith('/commit'), s.drop)
    try: got=T.code(k.run)
    finally: undo()
    print(name, 'aug', got, c.effects())
    u=P.Standalone(); c2,g,p,s2=u.new()
    undo=T.sync_wrap(c2.st, lambda key: True, s2.drop)
    try: got2=T.code(c2.consume, ancestry=mk_get(s2))
    finally: undo()
    print(name, 'solo', got2, c2._writes, c2.read()['status'])
case('reader_only', lambda s: T.Reader(s).get)
case('reader_publication', lambda s: R1(s).get)
case('reader_publication_putphase', lambda s: R2(s).get)
case('native', lambda s: s.get)
