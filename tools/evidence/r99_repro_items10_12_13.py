import sys, json, traceback, copy
sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r98_integrated as I, test_r98_composite as T
import stage_a.candidate_s3a.sim_composite as K
def run(name, fn):
    try: print(name, '->', fn())
    except BaseException as e: print(name, 'RAISED', type(e).__name__, str(e)[:160])
def r10(mut):
    f,c,L,v,s,e=I.mk();k=K.Composite(f,c,L,v,s.get);d=f.stores()['rows']._d
    keys=[j for j in d if j.startswith('SIMULATION/candidate/stored-values/')]
    mut(d,keys)
    k.run(); eff=c.effects(); a=k.seal()
    return eff, str(k.read(a))[:100] , str(K.verify_cold(K.carry(f,k.evidence,a)))[:100]
def m1(d,keys):
    key=keys[0]; old=d[key]; b=old[0]; i=b.index(b'3fe0000000000000',b.index(b'"values"'))+15
    d[key]=(b[:i]+b'1'+b[i+1:],old[1])
run('10a one byte altered pre-seal', lambda: r10(m1))
def m2(d,keys): del d[keys[0]]
run('10b delete stored value key', lambda: r10(m2))
def m3(d,keys):
    d[keys[0]]=(b'{',d[keys[0]][1])
run('10c malformed', lambda: r10(m3))
# 12
def r12():
    k,a,s=T.done(); g,p=s.get(); p.digest='0'*64; s.replace(g,p)
    return k.read(a)['current_use']
run('12a current_use after pin digest corrupted', r12)
def r12b():
    f,c,L,v,s,e=I.mk();k=K.Composite(f,c,L,v,s.get)
    from tests.trk_stage_a.r97_connected import Connected
    Connected(f,c,L,v).run(); a=k.seal()
    return str(k.read(a))[:120], str(K.verify_cold(K.carry(f,k.evidence,a)))[:120]
run('12b old partial escalation', r12b)
# 13
def r13():
    k,a,s=T.done(); d=k.f.stores()['rows']._d; key='SIMULATION/head/claims'; old=d[key]
    h=json.loads(old[0]); h['seq']+=1; h['hash']='1'*64
    tail='SIMULATION/journal/claims/%020d/'%h['seq']+h['hash']
    d[key]=(json.dumps(h).encode(),old[1]); d[tail]=(b'not-a-journal',old[1])
    return str(k.read(a))[:100], str(K.verify_cold(K.carry(k.f,k.evidence,a)))[:100]
run('13a forged journal tail', r13)
def r13b():
    k,a,s=T.done(); c=K.carry(k.f,k.evidence,a)
    return c
def r13c():
    k,a,s=T.done(); return K.verify_cold(K.carry(k.f,k.evidence,'{'))
run('13c anchor {', r13c)
def r13d():
    k,a,s=T.done(); return K.verify_cold(K.carry(k.f,None,a))
run('13d evidence None', r13d)
