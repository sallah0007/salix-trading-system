"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r28_h3.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.gateway import outcome_series as H
def pkg(**k):
    d = dict(consumer_binding_id="B1", series_id="S", series_version_or_hash="v1", observation_time_origin="O", horizon_id="H", horizon_version="1", dependency_interval_start=10, dependency_interval_end=20,
             authorized_segment_set_or_stage="SEG1", consumer_stage="TRAIN", outcome_package_hash="h", available_asof=5, delivery_decision_ts=30); d.update(k); return H.OutcomeSeriesPackage(**d)
def ctx(**k):
    d = dict(authorized_segments=((0, 25),), sealed_holdout_intervals=(), valid_unseal_event_refs=frozenset(), stage_advance_applies=False, research_exposure_material=False, family_state_evaluated=False, purge_embargo_required=False); d.update(k); return H.DeliveryContext(**d)
