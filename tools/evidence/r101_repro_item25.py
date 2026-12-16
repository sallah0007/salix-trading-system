import sys, copy, math; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_ml_composition as M, sim_feed as F, sim_ml_feed as MF
from tests.trk_stage_a.r91_world import feed
from tests.trk_stage_a import test_r95_mlfeed as RF
from tests.trk_stage_a.test_r92_provider import ledger_for
from tests.trk_stage_a.test_r98_ancestry import expected
nan, inf = float('nan'), float('inf')
CASES = {"p4_nan": dict(p4=[nan, 1., 5, 'H4']), "p4_inf": dict(p4=[1., -inf, 5, 'H4']), "required_p4_nan": dict(p4=[nan, 1., 5, 'H4'], required=['H4']), "extras_inf": dict(extras=[(1, 'Px', inf, 1., 5, 'ORIGINAL_AS_OBSERVED')]),
         "p4_overflow": dict(p4=[1e308 * 10, 1., 5, 'H4']), "required_missing": dict(required=['H4'])}
for name, case in CASES.items():
    try:
        cfg = {"fw_ml": "ML_FW_AUGMENTED", "learned": list(RF.F.__dict__.get('LEARNED', [])) if False else None}
        from tests.trk_stage_a.r91_world import LEARNED
        cfg = {"fw_ml": "ML_FW_AUGMENTED", "learned": list(LEARNED)}; cfg.update(case)
        f = F.Feed.new(F.STEPS, cfg); f.run(); c = M.SimFwMlConsume(f)
        L, v = ledger_for(c, available_at=9); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p); k = K.Composite(f, c, L, v, src.get)
        try: k.run(); r = k.seal() if hasattr(k, 'seal') else None; print("AUG", name, "effects", c.effects())
        except Refusal as e: print("AUG", name, "HELD", e.code[:70], c.effects())
    except Refusal as e: print("AUG", name, "REFUSED AT CONFIG/RUN", e.code[:80])
    except Exception as e: print("AUG", name, "RAISED", type(e).__name__, str(e)[:80])
    try:
        sc = dict(case); m = MF.MlFeed.new(config=sc); m.run(ancestry=RF.anc()); print("SOLO", name, "ran, status", m.read()['status'] if hasattr(m,'read') else '?')
    except Refusal as e: print("SOLO", name, "HELD", e.code[:80])
    except Exception as e: print("SOLO", name, "RAISED", type(e).__name__, str(e)[:80])
