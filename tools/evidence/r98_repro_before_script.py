import sys, copy; sys.path[:0]=['.','tests']
from trk_stage_a.r97_connected import Connected
from trk_stage_a import test_r92_ancestry as A
from stage_a.candidate_s3a import sim_ml_composition as M, sim_ancestry as AN
from stage_a.errors import Refusal
def tryit(f):
    try: return f()
    except Exception as e: return type(e).__name__+":"+str(e)[:90]
print("== item10 provider=False")
c=Connected(); r=tryit(lambda: c.run(provider=False)); print("run", r if isinstance(r,str) else "ok", c.c.effects(), c.read()["status"], c.read()["problems"])
print("restore same instance:", tryit(lambda: c.run()))
print("== item11 prepared retry")
u=Connected(); M.HOOKS['after_consume']=lambda: (_ for _ in ()).throw(RuntimeError("x"))
print(tryit(lambda: u.run()))
M.HOOKS.clear(); g,p=u.graph()
M.HOOKS['before_adopt']=lambda: g.edges.clear()
try: z=tryit(lambda: u.run(ancestry=(g,p))); print("retry", z if isinstance(z,str) else "ok", u.c.effects(), u.read()["status"], len(g.edges))
finally: M.HOOKS.clear()
print("== item12 indirect")
h=Connected(); gg=A.bind(h.c, A.base(declared='ML_FW_AUGMENTED', **copy.deepcopy(A.CASES['indirect_through_learned_parents'][0])))
z=tryit(lambda: h.run(ancestry=(gg, AN.Pin.of(gg)))); print(z if isinstance(z,str) else "ok", h.c.effects(), h.read()["status"], "mg", gg.mg, "versions", {k:v for k,v in gg.versions.items()} if hasattr(gg,'versions') else None)
print("== item13 cross-world")
x=Connected(); y=Connected(); x.run(); z=Connected(y.f,x.c,x.L,x.ver); print("z.read(x.record)", z.read(x.record)["status"])
print("z.run", tryit(lambda: z.run()) if True else None); print("z.read", z.read()["status"], "y", y.c.effects(), "x", x.c.effects()); print("reopen", tryit(lambda: z.reopen().read()["status"]))
u=Connected(); v=Connected(); mix=Connected(u.f,v.c,v.L,v.ver); print("mix.run", tryit(lambda: mix.run())); print("mix.read", mix.read()["status"], "u", u.c.effects(), "v", v.c.effects())
print("== item14 key loss")
x=Connected(); x.run(); d=x.f.stores()['rows']._d
for k in list(d):
    if "accepted-materialization" in k or "/artifact/" in k or k.endswith("head/rv") or True:
        sv=d.pop(k)
        try: w=tryit(lambda: x.read()["status"]); cold=tryit(lambda: x.reopen().read()["status"])
        finally: d[k]=sv
        print(k[:70], "warm", w, "cold", cold)
