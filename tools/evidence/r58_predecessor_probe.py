import sys; sys.path.insert(0,'.')
from tests.trk_stage_a.test_r56_step1_rev1_five_decisions import *
from stage_a.gateway.h1_record import TypedH1
for c in ("FW","ML"):
    for orig, alias in ((1,True),(1,1.0),(0.0,-0.0)):
        w = W(c, vint="ORIGINAL_AS_OBSERVED"); w.h1["CREATED_TS"]=orig; w.at(F-1); cc(w.call); b=w.at(T).call(); w.h1["CREATED_TS"]=alias
        try: r = type(w.call()).__name__
        except Refusal as e: r = "refused:"+e.code
        print("PRED", c, repr(orig), "->", repr(alias), "replay:", r, "readback:", w.g.context_readback(w.rid,w.w,w.h1,w.h2), "restart-readback:", w.restart().context_readback(w.rid,w.w,w.h1,w.h2))
from tests.trk_stage_a.test_r55_consumer_context_path import fwh1
a=TypedH1(dict(fwh1(), ZZ=1)); b=TypedH1(dict(fwh1(), ZZ=True)); print("PRED TypedH1 1==True:", a==b, "hash equal:", hash(a)==hash(b))
