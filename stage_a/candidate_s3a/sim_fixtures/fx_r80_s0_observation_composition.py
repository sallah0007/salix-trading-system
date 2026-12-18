"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r80_s0_observation_composition.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.core import time_family as TF
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.core.tracker_core import TrackerCore
from stage_a.tracker.observation_snapshot import ObservationSnapshotAdapter as A
from .fx_r24_core import facts
from .fx_r44_snapshot_carrier import HI
def core():
    st = SimulationStore(InMemoryObjectStore()); j = ObjectStoreJournal(st, "r80s0", "w"); j.acquire_epoch()
    return TrackerCore(j, simulation=True, timeframes=TF.TimeframeRegistry([("H4", "H1"), ("H1", "M15"), ("M15", None)]))
def put(c, tf, bar, av, vint="ORIGINAL_AS_OBSERVED", payload=None, **fo):
    f = facts(timeframe=tf, bar_identity=bar, **fo); r = c.admit_observation(f, payload or ("p-" + bar).encode(), av, vint); return r, c.obs_key(f)
def adapter(c, wm=None, pc=lambda k, f: True): return A(c, parent_complete=pc, watermark_source=(wm or {"H4": 9, "H1": 10, "M15": 10}).get)
def resolve(a, tf="H1", q=10, fence=10, inst="XAUUSD", **kw): return a.resolve(instrument=inst, query_asof=q, fence=fence, timeframe=tf, held_inputs=HI, **kw)
