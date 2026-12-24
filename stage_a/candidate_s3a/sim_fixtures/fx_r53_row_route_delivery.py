"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r53_row_route_delivery.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.gateway.contracts import SimulatedGateway
from stage_a.gateway import durable_final_store as D
from .fx_boundaries import T as GT, I
from .fx_r53_row_acceptance import T
from stage_a.schema.encoding import CodeTables
GTAB = CodeTables(enums=dict(GT.enums, **{k: v for k, v in T.enums.items()}), ref_types=dict(T.ref_types, R=max(T.ref_types.values()) + 1), admitted_source=None)   # SIM merge: candidate row tables + the Gateway's test enums; code values UNADMITTED
REQUEST_REGISTRY = None      # R106 OPT-IN SIM hook (default None = unchanged): a callable returning a gateway.consumer_request.ManifestRegistry installed on every gateway built here, so the real Gateway request checks run on the connected feed
def _gw(proj, c, raw):
    g = SimulatedGateway(GTAB, proj, watermark=100, health_source=c, allow_shape_only_health=False, allow_simulation_status=True); g.final_store = D.DurableFinalResolutionStore(raw)
    if REQUEST_REGISTRY is not None: g.request_manifests = REQUEST_REGISTRY()
    return g
