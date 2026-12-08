"""R57 step 2C (#408, Manager disposition 22:09): Master Health Extension V3 B0 first-use items run against the REAL envelope validators (candidate review tests, simulation scope, no gate cleared). Most B0 items already have sufficient
tests in test_health_envelope / test_r40_health_expectation (reused, not duplicated). Added here: the integrity-binding gate does not advance the anti-replay sequence, a replayed/stale HEALTHY cannot displace a newer UNHEALTHY
packet's sequence, per-subject sequence isolation, and the connector-local vs carried-upstream attribution. ABSENT and pinned (source-pending, NOT defaulted): the News/Context Health profile home (NEWS_CONTEXT_HEALTH_PROFILE_HOME =
REQUIRED BEFORE FIRST FW/ML EXECUTION) has no profile, no code and no producer here; first FW/ML execution must therefore NOT be claimed ready on the Health side."""
import pytest
from stage_a.errors import Refusal
from stage_a.health import envelope as HV
from .test_health_envelope import env
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
def test_a_failed_integrity_binding_refuses_before_use_and_does_not_consume_the_sequence():
    a = HV.AntiReplay(); assert code(a.admit, env(PRODUCER_SEQUENCE=7), False) == "HEALTH_INTEGRITY_BINDING_FAILED"
    a.admit(env(PRODUCER_SEQUENCE=7), True)                                     # the SAME sequence is still admissible: the forged packet burned nothing
def test_a_replayed_or_older_healthy_packet_is_refused_after_a_newer_one_and_changes_nothing():
    a = HV.AntiReplay(); a.admit(env(PRODUCER_SEQUENCE=9, PRODUCER_REPORTED_LOCAL_STATE="UNHEALTHY"), True)
    for s in (9, 8, 1): assert code(a.admit, env(PRODUCER_SEQUENCE=s, PRODUCER_REPORTED_LOCAL_STATE="HEALTHY"), True) == "HEALTH_REPLAY_OR_STALE", s
    a.admit(env(PRODUCER_SEQUENCE=10, PRODUCER_REPORTED_LOCAL_STATE="HEALTHY"), True)
def test_sequences_are_per_producer_and_per_subject_so_one_stream_cannot_burn_or_replay_another():
    a = HV.AntiReplay(); a.admit(env(PRODUCER_SEQUENCE=5), True)
    a.admit(env(PRODUCER_SEQUENCE=5, SUBJECT_IDENTITY={"AUTHORITY_STATE": "LIVE", "INSTRUMENT_ID": "XAUUSD"}), True); a.admit(env(PRODUCER_SEQUENCE=5, PRODUCER_ID="other"), True)
    assert code(a.admit, env(PRODUCER_SEQUENCE=5), True) == "HEALTH_REPLAY_OR_STALE"
def test_silence_is_never_healthy_and_expectation_unknown_is_not_not_expected():
    assert HV.derive_silence(10, 20, "EXPECTED") is None and HV.derive_silence(21, 20, "EXPECTED") == "STALE_NO_PRODUCER"
    assert HV.derive_silence(21, 20, "EXPECTATION_UNKNOWN") != HV.derive_silence(21, 20, "NOT_EXPECTED") and HV.derive_silence(21, 20, "EXPECTATION_UNKNOWN") != "HEALTHY"
def test_connector_local_and_carried_upstream_causes_are_kept_distinct_and_never_merged():
    assert HV.attribute_failure(False, True) == ("BLOCKED_BY_UPSTREAM",) and HV.attribute_failure(True, True) == ("LOCAL_FAILURE", "BLOCKED_BY_UPSTREAM") and HV.attribute_failure(False, False) == ("NO_FAILURE_ATTRIBUTED",)
def test_pinned_absent_news_context_health_profile_home_is_source_pending_and_not_defaulted():
    import pathlib; root = pathlib.Path(__file__).resolve().parents[2] / "stage_a"
    assert not [p for p in root.rglob("*.py") if "NEWS_CONTEXT_HEALTH_PROFILE" in p.read_text()]      # fails the day someone adds a profile without the source-owned home/values
