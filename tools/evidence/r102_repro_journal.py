import sys, json, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_journal_verify as JV
from tests.trk_stage_a import test_r100_journal as J, test_r101_journal as T, r91_world as R
def st(z,a): return z.read(a)['status'], [p for p in z.read(a)['problems'] if 'reopen' in p][:2]
k,a,s=J.done(); g,z=T.cold_composite(k,a,s); print('one cold reopen', st(z,a))
# second reopen of the reopened world
g2,c2=R.cold(z.f); z2=K.Composite(g2,c2,k.ledger,k.ver,s.get,evidence=k.evidence,pin=a); print('second cold reopen', st(z2,a))
# journal chain of the core namespace: kinds and count
ims=g2.images()['core']; ch,pb=JV.verify(ims,'rv'); print('chain', [(q,json.loads(ims[JV.JOURNAL+'rv/%020d/%s'%(q,h)].decode())['kind']) for q,h,_ in ch][-4:], pb)
