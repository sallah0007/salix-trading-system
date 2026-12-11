"""R57 tagged-union EXACT-TYPE family battery (Manager batch 10:07; CODER_AUTHORED_EXECUTION - Coder fixtures and runs, not Manager validation). One contract at every boundary: a tagged union is an EXACT `tuple` whose tag is an
EXACT `str` (no tuple subclass, no str subclass, no object whose equality impersonates a tag), selected BEFORE any normalization, then the exact branch arity. Covers ENUM/REF and STEP/INTERVAL at: producer helpers
(`encoding.tagged_enum_or_ref`, `objects._effective`, status/delivered hashes), the structurally independent reference (`independent._tagged`, `status_event_hash`), the consumer view (`binding.verify_delivered`), FW.receive /
receive_verified (actual stored outcome) and ML.build_row (stored outcome, eligibility reason, exclusion reason) plus the ML consume no-effects world."""
import dataclasses
import pytest
from stage_a.errors import Refusal
from stage_a.fw import receiver as FW
from stage_a.ml import receiver as ML
from stage_a.schema import encoding as E, objects as O, independent as X
from stage_a.gateway import binding as B
from tests.trk_stage_a.test_boundaries import _bound, _entry, T as BT, I, R as BR
from tests.trk_stage_a.test_r24_core import NONE_
from tests.trk_stage_a.test_r57_tagged_union_arity_parity import status, indep_status, entry, _xr, T, R      # parity fixtures (T/R: producer + reference + verify_delivered); BT/BR: the Gateway/FW/ML world

class EqAlias(str):                      # the Manager's witness: equality says "I am a valid tag"
    def __eq__(self, o): return o in ("ENUM", "REF", "STEP", "INTERVAL")
    __hash__ = str.__hash__
class PlainSub(str): pass                # a str subclass with NO forged equality: still not the exact str contract
class ObjEq:                             # a non-str object impersonating by equality
    def __eq__(self, o): return o in ("ENUM", "REF", "STEP", "INTERVAL")
    __hash__ = object.__hash__
class TupAlter(tuple):                   # a tuple subclass that alters length/indexing
    def __len__(self): return 3
    def __getitem__(self, i): return ("ENUM", "REASON", "NONE")[i]
class TupPlain(tuple): pass

def tags(): return [("EqAlias", EqAlias("INVALID")), ("PlainSub", None), ("ObjEq", ObjEq())]
IMP = [EqAlias("INVALID"), ObjEq(), 7, None, b"ENUM"]

def enum_with(tag): return (tag, "REASON", "NONE")
def ref_with(tag): return (tag, R("o"))
def enum_variants():
    return [enum_with(t) for t in IMP] + [PlainSub("ENUM"), "ENUM"][:1] and [enum_with(t) for t in IMP] + [(PlainSub("ENUM"), "REASON", "NONE"), TupPlain(("ENUM", "REASON", "NONE")), TupAlter(("ENUM", "REASON")), TupAlter(("X",))]
def ref_variants():
    return [ref_with(t) for t in IMP] + [(PlainSub("REF"), R("o")), TupPlain(("REF", R("o")))]
BAD_TAGGED = enum_variants() + ref_variants()
PAYLOAD_IMPOSTORS = [("ENUM", EqAlias("REASON"), "NONE"), ("ENUM", "REASON", EqAlias("NONE")), ("ENUM", PlainSub("REASON"), "NONE"), ("ENUM", "REASON", PlainSub("NONE"))]
BAD_EFF = [(t, 3) for t in IMP] + [(t, 2, 9) for t in IMP] + [(PlainSub("STEP"), 3), (PlainSub("INTERVAL"), 2, 9), TupPlain(("STEP", 3)), TupPlain(("INTERVAL", 2, 9)), TupAlter(("STEP", 3))]
def ids(v): return type(v).__name__ + ":" + repr(tuple.__getitem__(v, 0) if type(v) is not str and isinstance(v, tuple) and tuple.__len__(v) else v)[:30]

# ---- producer -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("v", BAD_TAGGED + PAYLOAD_IMPOSTORS, ids=ids)
def test_producer_tagged_enum_or_ref_refuses(v):
    with pytest.raises(Refusal) as e: E.tagged_enum_or_ref(T, v)
    assert e.value.code == "BAD_TAGGED_UNION"
    with pytest.raises(Refusal) as e: O.status_event_bytes(T, status(reason_code=v))
    assert e.value.code == "BAD_TAGGED_UNION"
    with pytest.raises(Refusal) as e: O.delivered_hash(T, entry((v,)))
    assert e.value.code == "BAD_TAGGED_UNION"

@pytest.mark.parametrize("v", BAD_EFF, ids=ids)
def test_producer_effective_refuses(v):
    with pytest.raises(Refusal) as e: O._effective(v)
    assert e.value.code == "BAD_TAGGED_UNION"
    with pytest.raises(Refusal) as e: O.status_event_bytes(T, status(effective_from=v))
    assert e.value.code == "BAD_TAGGED_UNION"

# ---- structurally independent reference -----------------------------------------------------------------------------
def _to_ref_form(v):                      # same impostor, reference-side payload form (code int / external ref tuple)
    if type(v) is tuple or isinstance(v, tuple):
        try: n = tuple.__len__(v)
        except Exception: return v
        mk = (lambda t: t) if type(v) is tuple else (lambda t, c=type(v): c(t))             # keep a tuple SUBCLASS a subclass
        if n == 3: return mk((tuple.__getitem__(v, 0), tuple.__getitem__(v, 1), 1))
        if n == 2 and isinstance(tuple.__getitem__(v, 1), E.Ref): return mk((tuple.__getitem__(v, 0), _xr(tuple.__getitem__(v, 1))))
    return v

@pytest.mark.parametrize("v", BAD_TAGGED + [PAYLOAD_IMPOSTORS[0], PAYLOAD_IMPOSTORS[2]], ids=ids)       # symbol impostors have no reference-side form: the reference takes the numeric CODE
def test_reference_tagged_refuses(v):
    with pytest.raises((ValueError, TypeError, KeyError)): X._tagged(T.enums, _to_ref_form(v))

@pytest.mark.parametrize("v", BAD_EFF, ids=ids)
def test_reference_status_effective_refuses(v):
    s = indep_status(status())
    with pytest.raises((ValueError, TypeError)): X.status_event_hash(dict(s, effective_from=v), T.enums)

def test_reference_status_reason_impostor_refuses():
    s = indep_status(status())
    for bad in (_to_ref_form(enum_with(EqAlias("INVALID"))), _to_ref_form(ref_with(EqAlias("INVALID")))):
        with pytest.raises((ValueError, TypeError)): X.status_event_hash(dict(s, reason_code=bad), T.enums)

# ---- valid controls (unchanged valid bytes; producer == reference) ---------------------------------------------------
def test_valid_status_and_delivered_controls_producer_equals_reference():
    for eff in (("STEP", 3), ("INTERVAL", 2, 9)):
        for rc in (("ENUM", "REASON", "NONE"), ("REF", R("r"))):
            s = status(effective_from=eff, reason_code=rc)
            assert O.status_event_hash(T, s) == X.status_event_hash(indep_status(s), T.enums)
    assert O._effective(("STEP", 3)) == b"\x01" + E.u64(3) and O._effective(("INTERVAL", 2, 9)) == b"\x02" + E.u64(2) + E.u64(9)
    assert X._tagged(T.enums, ("ENUM", "REASON", 1)) == E.tagged_enum_or_ref(T, ("ENUM", "REASON", "NONE"))
    assert X._tagged(T.enums, ("REF", _xr(R("o")))) == E.tagged_enum_or_ref(T, ("REF", R("o")))

# ---- consumer boundary: verify_delivered (claimed hash = the VALID entry's producer hash) ------------------------------
VALID = {"ENUM": ("ENUM", "REASON", "NONE"), "REF": ("REF", R("o"))}
@pytest.mark.parametrize("kind", ["ENUM", "REF"])
def test_verify_delivered_valid_controls(kind):
    e = entry((VALID[kind],)); B.verify_delivered(T, e, O.delivered_hash(T, e))

def _bad_cases():
    out = [(k, v) for k, mk in (("ENUM", enum_variants), ("REF", ref_variants)) for v in mk()]
    return out + [("ENUM", v) for v in PAYLOAD_IMPOSTORS]
@pytest.mark.parametrize("kind,bad", _bad_cases(), ids=lambda x: x if isinstance(x, str) else ids(x))
def test_verify_delivered_refuses_impostors_even_with_the_valid_hash(kind, bad):
    h = O.delivered_hash(T, entry((VALID[kind],)))
    with pytest.raises(Refusal) as e: B.verify_delivered(T, entry((bad,)), h)
    assert e.value.code in ("OMISSION_MALFORMED", "DELIVERED_ENTRY_NOT_INDEPENDENTLY_COMPOSABLE")

FWVALID = {"ENUM": ("ENUM", "REASON", "NONE"), "REF": ("REF", BR("o"))}
def fw_bad_cases():
    return [(k, v) for k, v in _bad_cases()]
# ---- FW / ML receiving boundaries on an ACTUAL stored Gateway outcome ------------------------------------------------
def _stored(om):
    gw, b = _bound(); good = dataclasses.replace(b.entry, omissions_exclusions_reason_codes=(om,))
    nb = dataclasses.replace(b, entry=good, delivered_feature_hash=O.delivered_hash(BT, good)); gw._outcomes[nb.request_id] = nb
    return gw, nb
def _stored_bad(kind, bad):
    gw, b = _bound(); h = O.delivered_hash(BT, dataclasses.replace(b.entry, omissions_exclusions_reason_codes=(FWVALID[kind],)))
    nb = dataclasses.replace(b, entry=dataclasses.replace(b.entry, omissions_exclusions_reason_codes=(bad,)), delivered_feature_hash=h); gw._outcomes[nb.request_id] = nb
    return gw, nb

@pytest.mark.parametrize("kind", ["ENUM", "REF"])
def test_fw_and_ml_valid_enum_and_ref_controls_on_stored_outcome(kind):
    gw, nb = _stored(FWVALID[kind])
    assert FW.receive_verified(nb, _entry(), I, I, BT, gw) is nb and FW.receive(nb, _entry(), I, I, BT) is nb
    row = ML.build_row("r", BR("gen"), [_entry()], [nb], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=BT)
    assert row.included and row.bindings == (nb,) and row.bindings[0] is nb                     # immutable outcome preserved by identity

@pytest.mark.parametrize("kind,bad", _bad_cases(), ids=lambda x: x if isinstance(x, str) else ids(x))
def test_fw_and_ml_refuse_impostors_on_stored_outcome(kind, bad):
    gw, nb = _stored_bad(kind, bad)
    for call in (lambda: FW.receive_verified(nb, _entry(), I, I, BT, gw), lambda: FW.receive(nb, _entry(), I, I, BT),
                 lambda: ML.build_row("r", BR("gen"), [_entry()], [nb], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=BT)):
        with pytest.raises(Refusal) as e: call()
        assert e.value.code in ("OMISSION_MALFORMED", "DELIVERED_ENTRY_NOT_INDEPENDENTLY_COMPOSABLE")

def test_manager_witness_exact():
    gw, nb = _stored_bad("ENUM", (EqAlias("INVALID"), "REASON", "NONE"))
    with pytest.raises(Refusal) as e: FW.receive_verified(nb, _entry(), I, I, BT, gw)
    assert e.value.code == "OMISSION_MALFORMED"

# ---- ML row reasons (eligibility + REQUIRED exclusion) ---------------------------------------------------------------
@pytest.mark.parametrize("bad", [enum_with(EqAlias("INVALID")), ref_with(EqAlias("INVALID")), (PlainSub("ENUM"), "REASON", "NONE"), TupPlain(("ENUM", "REASON", "NONE")), TupAlter(("ENUM",)), ("ENUM", EqAlias("REASON"), "NONE")], ids=ids)
def test_ml_eligibility_reason_refuses_before_any_row(bad):
    gw, b = _bound()
    with pytest.raises(Refusal) as e: ML.build_row("r", BR("gen"), [_entry()], [b], gw, "ORIGINAL_AS_OBSERVED", bad, lambda o: NONE_, tables=BT)
    assert e.value.code == "ROW_ELIGIBILITY_REASON_INVALID"

def test_ml_exclusion_reason_impostor_refused_on_window_path():
    from stage_a.gateway.v038 import FinalResolutionIdentity as FI
    from . import test_r36_composed_window_path as W
    c, key, F2, b1, b2, raw, gw, hs = W.WindowPath().build(); e1 = _entry(ver="1")
    nd = gw.resolve_window("ml-nd", FI("ML", "DS-B1", "XAUUSD", "WIN-1"), e1, I, I, 3, 20, hs(key, b1))
    for bad in (enum_with(EqAlias("INVALID")), ref_with(EqAlias("INVALID")), TupPlain(("ENUM", "REASON", "X"))):
        with pytest.raises(Refusal) as e: ML.build_row("r-nd", BR("gen"), [e1], [nd], gw, "ORIGINAL_AS_OBSERVED", NONE_, lambda o, b=bad: b, tables=gw.t)
        assert e.value.code == "EXCLUSION_REASON_REQUIRED_FOR_REQUIRED_NON_DELIVERY"

def test_ml_consume_world_refuses_impostor_reasons_with_snapshots_unchanged():
    from .test_r56_consume_reason_no_effects import ConsumeReasonNoEffects as C
    t = C("test_malformed_reasons_are_refused_with_exact_registry_snapshots_unchanged_and_restoration_works"); t.setUp()
    go, snap = t._world(); before = snap()
    from .test_r43_ml_integration import code
    for bad in (enum_with(EqAlias("INVALID")), ref_with(EqAlias("INVALID")), TupPlain(("ENUM", "REASON", "NONE"))):
        assert code(go, bad) == "ROW_ELIGIBILITY_REASON_INVALID" and snap() == before
    r = go(NONE_); assert r.row.included and snap() != before                                    # the legitimate reason in the SAME world still writes

# ---- omissions CONTAINER: verified items must be the items the consumer later reads ---------------------------------------
class IterAlter(tuple):
    """valid-looking omissions tuple whose iteration differs from its stored items"""
    def __iter__(self): return iter((("ENUM", "REASON", "NONE"),))
@pytest.mark.parametrize("cont", [IterAlter((("ENUM", "REASON", "NONE", "X"),)), [("ENUM", "REASON", "NONE")], TupPlain((("ENUM", "REASON", "NONE"),))], ids=lambda c: type(c).__name__)
def test_omissions_container_must_be_exact_tuple_at_the_consumer_view(cont):
    h = O.delivered_hash(T, entry((("ENUM", "REASON", "NONE"),)))
    e = dataclasses.replace(entry(()), omissions_exclusions_reason_codes=cont)
    with pytest.raises(Refusal) as x: B.verify_delivered(T, e, h)
    assert x.value.code == "OMISSION_MALFORMED"

# ---- producer/consumer parity on the omissions CONTAINER of the typed DeliveredFeatureEntry --------------------------------
VALID_OMS = {"empty": (), "ENUM": (("ENUM", "REASON", "NONE"),), "REF": (("REF", R("o")),), "mixed": (("ENUM", "REASON", "NONE"), ("REF", R("o")))}
@pytest.mark.parametrize("name", list(VALID_OMS))
def test_container_valid_tuple_controls_hash_and_verify(name):
    e = entry(VALID_OMS[name]); h = O.delivered_hash(T, e)
    B.verify_delivered(T, e, h)
    assert h == O.delivered_hash(T, entry(VALID_OMS[name]))
    ref = X.delivered_hash(B.independent_view(T, e), T.enums); assert ref == h                      # independent plain-data list inside the view is NOT rejected

class _Gen:
    def __init__(self, items): self.items = items
    def __iter__(self): return iter(self.items)
@pytest.mark.parametrize("name", list(VALID_OMS))
@pytest.mark.parametrize("mk", [list, TupPlain, IterAlter, _Gen, iter], ids=lambda m: getattr(m, "__name__", str(m)))
def test_container_non_tuple_forms_refused_by_producer_and_consumer(name, mk):
    items = VALID_OMS[name]
    cont = mk(items) if mk is not iter else iter(items)
    e = dataclasses.replace(entry(()), omissions_exclusions_reason_codes=cont)
    with pytest.raises(Refusal) as p: O.delivered_hash(T, e)
    assert p.value.code == "OMISSION_MALFORMED"
    with pytest.raises(Refusal) as p: O.delivered_bytes(T, e)
    assert p.value.code == "OMISSION_MALFORMED"
    with pytest.raises(Refusal) as c: B.verify_delivered(T, e, O.delivered_hash(T, entry(items)))
    assert c.value.code == "OMISSION_MALFORMED"

def test_container_iteration_altering_subclass_refused_before_iteration():
    class Boom(tuple):
        def __iter__(self): raise AssertionError("iterated")
    with pytest.raises(Refusal) as p: O.delivered_hash(T, dataclasses.replace(entry(()), omissions_exclusions_reason_codes=Boom()))
    assert p.value.code == "OMISSION_MALFORMED"

def test_gateway_normalization_unchanged():
    from stage_a.gateway.binding import build_delivered_entry
    gw, b = _bound()
    for om in ([], [("ENUM", "REASON", "NONE")], iter(())):
        assert type(build_delivered_entry(b.entry, "CURRENT", b.entry.bound_health_resolution_ref, 1, om).omissions_exclusions_reason_codes) is tuple
