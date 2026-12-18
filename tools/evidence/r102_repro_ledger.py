import sys, json, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_stored_values as SV
from stage_a.storage.byte_primitives import canonical_bytes
from tests.trk_stage_a import test_r100_stored_values as B
def case(name, mk):
    f,c,k,d,ak,mh,rec,sk=B.setup(); key=SV.OBS+mh+'.json'; b,etag=d[key]; X=json.loads(b)['keys'][0]
    d[key]=(mk(b,X),etag)
    from stage_a.tracker import stored_scope
    try: sc=stored_scope.read_ledger(f.w.a.rig.store,mh); scs=getattr(sc,'status',sc)
    except Exception as e: scs='RAISES:'+type(e).__name__
    pl,probs=SV.derive(f.images()); probs=[x[:40] for x in probs]
    try: k.run(); eff=c.effects(); a=k.seal(); cold=K.verify_cold(K.carry(f,k.evidence,a)); res=('SEALED',eff,cold['status'] if isinstance(cold,dict) else cold, k.current_use()['eligible'])
    except Refusal as e: res=('HELD',e.code, c.effects())
    print(name,'read_ledger=',scs,'derive_problems=',probs,res)
cases={'keys_false':lambda b,X:canonical_bytes({'keys':{X:False}}),'keys_prefix':lambda b,X:b'{"keys":[],'+b[1:],'other_key':lambda b,X:canonical_bytes({'keys':[X],'other':1}),'trailing_lf':lambda b,X:b+b'\n','utf16':lambda b,X:b.decode().encode('utf-16')}
for n,m in cases.items(): case(n,m)

# late changes at the effect seams (valid ledger first, then the replacement inserted in the hook)
from stage_a.candidate_s3a import sim_ml_composition as M
for seam in ('before_adopt','after_consume'):
    for n,m in cases.items():
        f,c,k,d,ak,mh,rec,sk=B.setup(); key=SV.OBS+mh+'.json'; b,etag=d[key]; X=json.loads(b)['keys'][0]
        def h(): d[key]=(m(b,X),etag)
        M.HOOKS[seam]=h
        try:
            try: k.run(); res=('SEALED',c.effects())
            except Refusal as e: res=('HELD',e.code[:70],c.effects())
        finally: M.HOOKS.clear()
        print('late',seam,n,res)
