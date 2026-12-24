import sys; sys.path[:0]=['.','tests']
from trk_stage_a.test_r97_sqrt import *
from trk_stage_a.test_r11_arithmetic import SQRT
def run(inj, mk):
    rig = Rig(); pkg = package(mk(), request_id="R98-%d"%inj, attempt_id="A98-%d"%inj, order_id="O98-%d"%inj); rig.issue(pkg)
    if inj == 0: r = rig.pipe.run(pkg)
    elif inj == 1:
        with Inject(EV): r = rig.pipe.run(pkg)
    else:
        with Inject(EV, IT): r = rig.pipe.run(pkg)
    return r
for name, mk in (("SQRT_plain", SQRT), ("SQ_abs_sqrt", SQ)):
    for inj in (0,1,2):
        r = run(inj, mk); print(name, "inj", inj, "accepted_ok", r.accepted_ok, getattr(r,"stage",None), getattr(r,"outcome",None))
mf = SQRT(); xs=[2.0,3.0,5.0,7.0,-1.0,4.0]
with Inject(EV): 
    try: print(EV.evaluate(Manifest.from_dict(mf), {"close": xs}))
    except Exception as e: print("producer raised", type(e).__name__, e)
