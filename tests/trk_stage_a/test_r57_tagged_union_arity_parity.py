"""R57 tagged-union branch-shape parity (Manager D4 finding at 7e6c1e4). A discriminated union selects EXACTLY ONE branch: ENUM = (tag, set, symbol), REF = (tag, ref), STEP = (tag, n), INTERVAL = (tag, start, end).
The producer encoders (`schema.objects._effective`, `schema.encoding.tagged_enum_or_ref`) used to hash an EXTRA tail field as if it were absent, so a malformed object repeated the valid producer hash while the independent reference
(`schema.independent`) and the consumer boundary (`gateway.binding.verify_delivered`) refused it. These tests pin: valid bytes unchanged, missing/extra/unknown shapes refused typed on BOTH implementations, and the delivery path."""
import dataclasses
import pytest
from stage_a.errors import Refusal
from stage_a.schema import encoding as E, objects as O, independent as X
from stage_a.gateway import binding as B
from stage_a.schema.encoding import CodeTables, Ref

T = CodeTables(enums={"CHAIN_STATUS": {"PUBLISHABLE": 1, "WITHDRAWN": 2}, "DATA_VINTAGE_MODE": {"ORIGINAL_AS_OBSERVED": 1}, "REASON": {"NONE": 1, "OTHER": 2}},
               ref_types={"RULE": 2, "ROW": 3})
I = bytes(range(16)); H = bytes(range(32))
def R(n): return Ref("RULE", n.encode(), b"v1", None)
def _xr(r): return (T.ref_types[r.ref_type], r.target_id, r.target_version, r.target_hash)

def status(**kw):
    base = dict(status_event_id=I, feature_version="f1", instrument_id=I, timeframe_id=I, materialization_version="m1", mv_status_sequence=1, status_event_type="PUBLISHABLE",
                effective_from=("STEP", 3), reason_code=("ENUM", "REASON", "NONE"), predecessor_or_successor_mv_ref=None, available_asof=9, evidence_ref=R("e"),
                sifp_fencing_epoch=1, correction_marked=False)
    base.update(kw); return O.StatusEvent(**base)

def indep_status(s):
    d = {f: getattr(s, f) for f in s.__dataclass_fields__}
    d["evidence_ref"] = _xr(s.evidence_ref); d["status_event_type"] = T.enums["CHAIN_STATUS"][s.status_event_type]
    rc = s.reason_code
    if type(rc) is tuple and len(rc) == 2 and type(rc[1]) is Ref: d["reason_code"] = ("REF", _xr(rc[1]))
    elif type(rc) is tuple and len(rc) == 3 and rc[0] == "ENUM": d["reason_code"] = ("ENUM", rc[1], T.enums[rc[1]][rc[2]])      # the reference takes the CODE the supplied table assigns
    return d

def ihash(s): return X.status_event_hash(indep_status(s), T.enums)

# ---- valid controls: bytes unchanged -------------------------------------------------------------------------------
VALID_STEP = ("STEP", 3); VALID_INT = ("INTERVAL", 2, 9)
def test_valid_controls_agree_and_are_pinned():
    for eff in (VALID_STEP, VALID_INT):
        for rc in (("ENUM", "REASON", "NONE"), ("REF", R("r"))):
            s = status(effective_from=eff, reason_code=rc)
            assert O.status_event_hash(T, s) == ihash(s)
    assert O._effective(VALID_STEP) == b"\x01" + E.u64(3)
    assert O._effective(VALID_INT) == b"\x02" + E.u64(2) + E.u64(9)
    assert E.tagged_enum_or_ref(T, ("ENUM", "REASON", "NONE")) == b"\x01" + E.enum(T, "REASON", "NONE")
    assert E.tagged_enum_or_ref(T, ("REF", R("r"))) == b"\x02" + E.ref(T, R("r"))

BAD_EFF = [("STEP",), ("STEP", 3, 999), ("INTERVAL",), ("INTERVAL", 2), ("INTERVAL", 2, 9, 999), ("OTHER", 1), ("OTHER", 1, 2), (), "STEP", None, ["STEP", 3]]
@pytest.mark.parametrize("eff", BAD_EFF, ids=repr)
def test_effective_from_wrong_shape_refused_by_both(eff):
    with pytest.raises(Refusal) as e: O.status_event_bytes(T, status(effective_from=eff))
    assert e.value.code == "BAD_TAGGED_UNION"
    with pytest.raises((ValueError, TypeError)): ihash(status(effective_from=eff))

def test_interval_ordering_and_range_rules_preserved():
    for eff in (("INTERVAL", 4, 4), ("INTERVAL", 5, 4)):
        with pytest.raises(Refusal) as e: O.status_event_bytes(T, status(effective_from=eff))
        assert e.value.code == "BAD_INTERVAL"
        with pytest.raises(ValueError): ihash(status(effective_from=eff))
    with pytest.raises(Refusal): O.status_event_bytes(T, status(effective_from=("STEP", -1)))
    with pytest.raises(Refusal): O.status_event_bytes(T, status(effective_from=("STEP", 2 ** 64)))

BAD_TAG = [("ENUM",), ("ENUM", "REASON"), ("ENUM", "REASON", "NONE", "X"), ("REF",), ("REF", R("r"), "X"), ("REF", R("r"), R("s")), ("NOPE",), ("NOPE", "REASON", "NONE"), (), "ENUM", None, ["ENUM", "REASON", "NONE"]]
@pytest.mark.parametrize("v", BAD_TAG, ids=repr)
def test_tagged_enum_or_ref_wrong_shape_refused_before_hashing(v):
    with pytest.raises(Refusal) as e: E.tagged_enum_or_ref(T, v)
    assert e.value.code == "BAD_TAGGED_UNION"

@pytest.mark.parametrize("v", BAD_TAG, ids=repr)
def test_status_reason_path_refuses(v):
    with pytest.raises(Refusal) as e: O.status_event_bytes(T, status(reason_code=v))
    assert e.value.code == "BAD_TAGGED_UNION"

@pytest.mark.parametrize("v", [b for b in BAD_TAG if b not in ((), "ENUM", None)], ids=repr)
def test_independent_tagged_refuses_same_shapes(v):
    assert X._tagged(T.enums, ("ENUM", "REASON", 1)) == E.tagged_enum_or_ref(T, ("ENUM", "REASON", "NONE"))
    assert X._tagged(T.enums, ("REF", _xr(R("r")))) == E.tagged_enum_or_ref(T, ("REF", R("r")))
    iv = ("REF", _xr(v[1])) + v[2:] if v[:1] == ("REF",) and len(v) > 2 else v
    with pytest.raises((ValueError, TypeError, KeyError)): X._tagged(T.enums, iv)

# ---- actual delivery verification path ------------------------------------------------------------------------------
def entry(om=()):
    return O.DeliveredFeatureEntry(feature_id=I, feature_version="f1", quant_manifest_hash=H, instrument_id=I, timeframe_id=I, materialization_version="m1", step_index=0, event_time=1,
        logical_encoding_version="l1", published_projection_name="p1", published_projection_bits=b"\0" * 8, published_projection_hash=H, fit_generation_ref=None,
        data_vintage_mode="ORIGINAL_AS_OBSERVED", available_asof=2, chain_status_at_bind="PUBLISHABLE", source_or_causal_policy_ref=R("p"), bound_health_resolution_ref=R("h"),
        bound_health_resolved_at=2, canonical_transition_ref=R("t"), omissions_exclusions_reason_codes=tuple(om))

def test_delivery_valid_omissions_producer_hash_verifies():
    for om in ((), (("ENUM", "REASON", "NONE"),), (("REF", R("o")),), (("ENUM", "REASON", "OTHER"), ("REF", R("o")))):
        e = entry(om); B.verify_delivered(T, e, O.delivered_hash(T, e))

EXTRA_OM = [("ENUM", "REASON", "NONE", "X"), ("REF", R("o"), "X"), ("ENUM", "REASON"), ("REF",), ("NOPE", 1)]
@pytest.mark.parametrize("bad", EXTRA_OM, ids=repr)
def test_delivery_malformed_omission_has_no_producer_hash_and_consumer_refuses(bad):
    e = entry((bad,))
    with pytest.raises(Refusal) as pe: O.delivered_hash(T, e)                       # the producer no longer yields a hash for it
    assert pe.value.code == "BAD_TAGGED_UNION"
    valid_hash = O.delivered_hash(T, entry((("ENUM", "REASON", "NONE"),)))
    with pytest.raises(Refusal) as ce: B.verify_delivered(T, e, valid_hash)         # the consumer boundary still refuses (not relaxed)
    assert ce.value.code in ("OMISSION_MALFORMED", "DELIVERED_ENTRY_NOT_INDEPENDENTLY_COMPOSABLE")

def test_extra_tail_never_repeats_valid_hash():
    good = O.delivered_hash(T, entry((("ENUM", "REASON", "NONE"),)))
    for bad in (("ENUM", "REASON", "NONE", "X"),):
        with pytest.raises(Refusal): O.delivered_hash(T, entry((bad,)))
    gs = O.status_event_hash(T, status())
    for eff in (("STEP", 3, 999),):
        with pytest.raises(Refusal): O.status_event_hash(T, status(effective_from=eff))
    assert good and gs
