"""GENERATOR (not a test). Run inside a checkout of e06782ace492bc9298c122f57295c62bf4c76fc0 (the writer BEFORE `health_evidence_class` existed) with the current
`test_r56_step1_health_pair_and_provider_outage.py` helpers copied in, as: PYTHONPATH=. python gen_r56_batch100_writer.py > r56_batch100_writer.json.
Writes REAL durable final-store bytes of Health-informed decisions made by that earlier writer: a journal-confirmed (Core) reading and a shape-only reading, for FW and ML. SYNTHETIC fixtures; none is a provider, clock or admitted instance."""
import json
from stage_a.storage.object_store import InMemoryObjectStore
from tests.trk_stage_a.test_r56_step1_governed_completion_refs_and_policy_retention import held, reg_ok
from tests.trk_stage_a.test_r56_step1_adopted_policy_and_creation_time import Tick
from stage_a.core.tracker_core import CoreHealthSnapshot
from stage_a.gateway import contracts as G
from tests.trk_stage_a.test_boundaries import _entry, R, I
class Src:
    def confirm_snapshot(s, h): return True
    def snapshot_current_at_use(s, h, f): return True
def core():
    e = _entry(); return CoreHealthSnapshot(R("hl"), 4, False, binding=G.HealthBinding(e.feature_id, e.feature_version, I, I))
out = {}
for consumer in ("FW", "ML"):
    for name, kw in (("confirmed", dict(hs=(core(), Src()))), ("shape_only", dict(ok=False)), ("not_health", dict())):
        raw = InMemoryObjectStore(); g, raw, w, nd = held(consumer, reg_ok(), Tick(), raw=raw, **kw)
        out[consumer + "/" + name] = {"reason": nd.reason, "raw": {k: [v[0].hex(), v[1]] for k, v in raw._d.items()}, "request_id": nd.request_id}
print(json.dumps(out, sort_keys=True))
