"""R103 repro: both Feeds with a wrapped StatefulMaterializer.materialize that returns a short feature_key (R102 left an IndexError)."""
import tests.trk_stage_a.conftest
from stage_a.tracker.materialization import stateful_materializer as SM
from tests.trk_stage_a import test_r102_effect as E
real = SM.StatefulMaterializer.materialize
def bad(self, m, p, *a, **k):
    r = dict(real(self, m, p, *a, **k)); r["feature_key"] = "mom3"; return r
SM.StatefulMaterializer.materialize = bad
for name, mk in (("feed", lambda: E.P.mk()), ("ml_feed", lambda: E.P.Standalone().new())):
    try: out = mk(); print(name, "BUILT", type(out).__name__)
    except Exception as e: print(name, "EXC", type(e).__name__, str(e)[:80])
