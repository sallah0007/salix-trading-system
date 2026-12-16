"""R104 (SIM; CODER_AUTHORED; imports nothing from fw/ml/tests; appoints NO authority; invents NO source).
WHY. R103's strict joint mode was reachable only when a caller set `joint_strict` and supplied `joint_expected`; omitting either silently left the object LEGACY_ABSENT and `current_eligible` accepted that as eligible (Manager R104 item 2).
WHAT. `JointSources` is the SOURCE INTERFACE for the four independently expected identities (APPROVAL, AUTHORITY, HEALTH, PREREQUISITE: each (identity, scope)). `UnappointedSources` is the default and FAILS CLOSED (`SIM_JOINT_SOURCES_UNAPPOINTED_HELD`): no joint source is appointed anywhere in this repository. `SimFixtureSources` is an explicitly LABELLED independent SIM fixture for tests only (`SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE`; an unlabelled one is refused). `connect(consume, sources, boundary)` is the ONE connected entry: it validates the expectation (typed, from the sources, never from the boundary), locks the strict joint mode on the object (`PQ.ConnectedMixin`) and, for a FW/ML object, requires its Feed to be a CONNECTED world with a current strict recovery basis.
EXISTING SOURCES. The durable AUTHORITY (`DurableAuthority.effect_state`) and the Health decision are ALREADY re-read directly at every effect instant by the consume objects (R97-R101) and stay so; the joint inputs here are the ADDITIONAL versioned prerequisites. The SOURCES of APPROVAL and PREREQUISITE identities are UNAPPOINTED (governing reference: the Owner's appointment of joint-approval sources, owner Sallah with the storage/publisher owners; impact: the connected publication and current use stay HELD in production-like use; fixtures prove the mechanism only)."""
import types
from ..errors import Refusal
from . import sim_prerequisites as PQ
LABEL = "SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE"
class JointSources:
    def expectation(self): raise NotImplementedError
class UnappointedSources(JointSources):
    def expectation(self): raise Refusal("sources", code="SIM_JOINT_SOURCES_UNAPPOINTED_HELD")
class SimFixtureSources(JointSources):
    def __init__(self, expected, label=None):
        if label != LABEL: raise Refusal("sources", code="SIM_JOINT_FIXTURE_MUST_BE_LABELLED_NOT_AN_APPOINTED_SOURCE_HELD")
        self._e = {n: tuple(v) for n, v in dict(expected).items()}; self.label = label
    def expectation(self): return dict(self._e)
def expectation_of(sources):
    if not isinstance(sources, JointSources) or type(sources).expectation is JointSources.expectation: raise Refusal("sources", code="SIM_JOINT_SOURCES_NOT_A_SOURCE_HELD")
    try: e = sources.expectation()
    except Refusal: raise
    except Exception as ex: raise Refusal("sources", code="SIM_JOINT_SOURCES_FAILED_CLOSED_HELD") from ex
    if type(e) is not dict or set(e) != set(PQ.JOINT_NAMES): raise Refusal("sources", code="SIM_JOINT_EXPECTATION_NOT_THE_EXACT_TYPED_SET_HELD")
    return e
def connect(consume, sources, boundary):
    """-> the consume object, connected. Held (nothing changed) when the sources are unappointed or malformed, the boundary is not the typed boundary, or a FW/ML object's Feed is not a connected world on a current strict recovery basis"""
    if not isinstance(consume, PQ.ConnectedMixin): raise Refusal("consume", code="SIM_CONNECTED_OBJECT_NOT_SUPPORTED_HELD")
    exp = expectation_of(sources); PQ.joint_freeze(boundary, exp)
    f = getattr(consume, "f", None)
    if f is not None and getattr(f, "current_recovery", lambda: "HELD")() != "ELIGIBLE": raise Refusal("feed", code="SIM_CONNECTED_NEEDS_A_CONNECTED_FEED_WITH_A_CURRENT_STRICT_BASIS_HELD")
    consume.prereq = boundary; consume.joint_expected = types.MappingProxyType(dict(exp)); consume.joint_strict = True; consume.connected = True; consume._lock_connected()
    return consume
