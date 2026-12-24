import sys, json, hashlib; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_stored_values as SV
from tests.trk_stage_a.r91_world import world
from tests.trk_stage_a.test_r92_provider import ledger_for
from tests.trk_stage_a.test_r98_ancestry import expected
from tests.trk_stage_a.test_r100_causal import blob
def run(**cfg):
    f, c = world(True, **cfg); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p); k = K.Composite(f, c, L, ver, src.get); k.run(); a = k.seal(); im = f.images()
    d = [json.loads(blob(v)) for v in im["derived"].values()]; sv = SV.digest(SV.derive(im, None)[0])
    ids = tuple(hashlib.sha256(blob(v)).hexdigest()[:8] for x, v in sorted(im["outcomes"].items()) if "/id/" in x)
    pre = json.loads(blob(im["issuer"][next(x for x in im["issuer"] if x.endswith("/prepared"))])); com = json.loads(blob(im["issuer"][next(x for x in im["issuer"] if x.endswith("/commit"))]))
    return dict(saved=d[0]["bits"], dv=d[0]["content"][7] if len(d[0]["content"])>7 else None, ids=ids, commit=com["prepared_sha"][:12], rb=pre["request"]["readback_digest"][:16], sv=sv[:16], st=k.read(a)["status"])
for name, cfg in (("p4 x=1", dict(p4=[1.,1.,5,"H4"])), ("p4 x=2", dict(p4=[2.,1.,5,"H4"])), ("p4 absent", dict(p4=None)), ("p4 x=1 again", dict(p4=[1.,1.,5,"H4"]))):
    try: print(name, run(**cfg))
    except Refusal as e: print(name, "HELD", e.code)
from tests.trk_stage_a.test_r100_causal import steps
for x in (990., 991., 990.): print("P2", x, run(steps=steps(p2=x))["saved"])
print("---- edges")
from tests.trk_stage_a.r91_world import F
def t(name, **kw):
    try: print(name, run(**kw))
    except Refusal as e: print(name, "HELD", e.code)
    except Exception as e: print(name, "RAISED", type(e).__name__, str(e)[:100])
t("order swapped", steps=(("P2", 990., 3., 10, 21), ("P1", 110., 3., 8, 20)))
t("fence equal", steps=(("P1", 110., 3., 8, 20), ("P2", 990., 3., 10, 20)))
t("av>=fence", steps=(("P1", 110., 3., 20, 20), ("P2", 990., 3., 10, 21)))
t("single", steps=(("P1", 110., 3., 8, 20),))
t("later session p2 av", steps=(("P1", 110., 3., 8, 20), ("P2", 990., 3., 15, 25)))
t("extras orig", extras=[(1,"P3",5.,1.,6,"ORIGINAL_AS_OBSERVED")])
t("extras corr", extras=[(1,"P3",5.,1.,6,"CORRECTED")])
t("extras k0", extras=[(0,"P3",5.,1.,6,"ORIGINAL_AS_OBSERVED")])
