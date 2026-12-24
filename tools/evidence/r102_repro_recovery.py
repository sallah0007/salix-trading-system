import sys, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r99_new_effect as W, test_r101_recording as T
def build(state='valid', loss=True):
    w,src=W.states()[state]; f=W.F.Feed.compose(copy.deepcopy(W.IMG),historical=w,witness_source=src); r=f.rec; r.strict_loss=True; key=W.dkey(W.IMG)
    if loss: del r._astore._d[key]
    return f,r,w,src,key
def call(f):
    ref,ver,inst,tf,formula,ot,wall,val,fver,sv=W.args(f)
    try: out=f.rec.save_derived(ref,ver,inst,tf,formula,ot,wall,val,approvals=W.appr(f,formula,fver,sv,None),formula_version=fver,source_view=sv); return 'OK'+repr(out)
    except Refusal as e: return 'HELD:'+e.code[:90]
def fmt(f,key):
    d=f.rec._astore.get(key); return None if d is None else ('fmt2' if b'"fmt"' in (d[0] if isinstance(d[0],bytes) else d[0].encode()) else 'legacy' if d[0]!=b'{}' else '{}')
# A: conditional put returns False without storing
f,r,w,src,key=build(); real=r._astore.put_if_absent
r._astore.put_if_absent=lambda k,d: False if k==key else real(k,d)
print('A false_no_store', call(f), fmt(f,key), f.read()['status'])
# B: insert {} via original then return False
f,r,w,src,key=build(); real=r._astore.put_if_absent
def pb(k,d):
    if k==key: real(k,b'{}'); return False
    return real(k,d)
r._astore.put_if_absent=pb
print('B insert_empty_false', call(f), fmt(f,key), f.read()['status'])
# C: revoke just before the original put
try: from stage_a.candidate_s3a import sim_prerequisites as PQ      # absent on the R101 tip
except ImportError: PQ = None
f,r,w,src,key=build(); PQ and PQ.install(r._astore); real=r._astore.put_if_absent      # a wrapper in FRONT of the condition layer: the revocation lands just before the store call
def pc(k,d):
    if k==key: src.revoke(w.source_id)
    return real(k,d)
r._astore.put_if_absent=pc
print('C revoke_before_put', call(f), fmt(f,key), f.read()['status'])
# D: intact original; delete decision right after the real _finish
f,r,w,src,key=build(loss=False); realf=r._finish
def fd(held,op):
    x=realf(held,op); r._astore._d.pop(key,None); return x
r._finish=fd
print('D delete_after_finish', call(f), fmt(f,key), f.read()['status'])
# E: controls
f,r,w,src,key=build('revoked'); print('E pre_revoked', call(f), fmt(f,key))
f,r,w,src,key=build(); print('E clean_valid', call(f), fmt(f,key), f.read()['status'])
