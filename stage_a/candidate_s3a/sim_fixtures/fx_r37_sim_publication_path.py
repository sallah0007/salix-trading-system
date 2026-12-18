"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r37_sim_publication_path.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.tracker import chain_status as C
from stage_a.tracker import sim_publication_path as SP
from .fx_boundaries import I, H, BITS, R
F = bytes(range(16, 32)); J = bytes(range(32, 48))
SPEC = dict(record_kind=SP.STATUS_KIND, mv=("fid", "fver", "instr", "tf", "mver"), bytes_fields={"fid": 16, "instr": 16, "tf": 16}, status_field="st", status_map={"SIM_CUR": C.CURRENT, "SIM_OUT": C.SUPERSEDED}, sequence_field="seq", available_asof_field="asof", correction_field="corr")
def supplied(**o):
    d = dict(feature_id=F, instrument_id=I, timeframe_id=I, materialization_version="m1", step_index=3, event_time=10, logical_encoding_version="l", published_projection_name="p", published_projection_bits=BITS, published_projection_hash=H, fit_generation_ref=R("fit"), data_vintage_mode="ORIGINAL_AS_OBSERVED", available_asof=4, visible_at=4, source_or_causal_policy_ref=R("pol"), canonical_transition_ref=R("ct")); d.update(o); return SP.SuppliedRowInputs(**d)
