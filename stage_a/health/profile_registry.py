"""R56 D17/D18: GENERIC owning admission + readback for a Health PROFILE record, keyed by the envelope's own fields HEALTH_PROFILE_ID / HEALTH_PROFILE_VERSION (Master Health V3 B0; D17 recommendation: a versioned domain profile referenced by the common Health registry). The record BODY is opaque canonical JSON (no floats, no key defined here):
no threshold, flap limit, critical set, reason code or profile instance is defined or defaulted. Admission is EXACT same-type equality against a record returned by a SUPPLIED authority lookup (the real authority is a source-owned input; every decision stays qualified=False). An admitted record is persisted content-addressed with put_if_absent and re-read; a different record under the same (id, version)
is refused, never overwritten. `resolve_for_envelope` HOLDS (refuses) an envelope whose profile does not resolve: it does NOT evaluate any threshold and emits nothing to Health. Candidate/SIM, single-process stores; clears no gate."""
import copy
from dataclasses import dataclass
from ..errors import Refusal
from ..storage.byte_primitives import canonical_bytes, domain_hash
from ..binding.producer_admission import _same
ID, VER = "HEALTH_PROFILE_ID", "HEALTH_PROFILE_VERSION"
DOMAIN = "SALIX_HEALTH_PROFILE_RECORD_CANDIDATE_V1"
@dataclass(frozen=True)
class ProfileAdmission:
    status: str; reason: str; record_hash: str = ""; authority_source_ref: str = ""; qualified: bool = False
def _key(i, v): return "health-profile/%s/%s" % (i.encode().hex(), v.encode().hex())
def _shape(rec):
    if not (type(rec) is dict and type(rec.get(ID)) is str and rec[ID].strip() and type(rec.get(VER)) is str and rec[VER].strip()): raise Refusal("record", code="HEALTH_PROFILE_RECORD_SHAPE")      # R56 Stage 2: exact types only; a str subclass's own encode() would otherwise choose the store key the record is admitted under
    try: return canonical_bytes(rec)
    except ValueError: raise Refusal("record", code="HEALTH_PROFILE_RECORD_NOT_CANONICAL_JSON")        # floats / non-str keys / foreign types are never silently coerced
class HealthProfileRegistry:
    def __init__(self, store, authority, authority_source_ref):
        if store is None or not callable(authority) or not (type(authority_source_ref) is str and authority_source_ref.strip()): raise Refusal("ports", code="HEALTH_PROFILE_REGISTRY_PORT_MISSING")
        self._st, self._auth, self._ref = store, authority, authority_source_ref
        self._pin = {}                                                           # (id, version) -> hash THIS instance admitted against the supplied authority
    def admit(self, rec) -> ProfileAdmission:
        try: raw = _shape(rec)
        except Refusal as e: return ProfileAdmission("UNSATISFIED", e.code, authority_source_ref=self._ref)
        orig = copy.deepcopy(rec)
        try: a = self._auth(orig[ID], orig[VER])
        except Exception: return ProfileAdmission("UNSATISFIED", "AUTHORITY_LOOKUP_RAISED", authority_source_ref=self._ref)
        if a is None: return ProfileAdmission("UNSATISFIED", "NO_AUTHORITY_RECORD", authority_source_ref=self._ref)
        try: a = copy.deepcopy(a); _shape(a)
        except Exception: return ProfileAdmission("UNSATISFIED", "AUTHORITY_RECORD_MALFORMED", authority_source_ref=self._ref)
        if not _same(orig, a): return ProfileAdmission("UNSATISFIED", "RECORD_DIFFERS_FROM_AUTHORITY", authority_source_ref=self._ref)
        k = _key(orig[ID], orig[VER]); h = domain_hash(DOMAIN, raw)
        if not self._st.put_if_absent(k, raw):
            got = self._st.get(k)
            if got is None or got[0] != raw: return ProfileAdmission("UNSATISFIED", "DIFFERENT_RECORD_ALREADY_UNDER_THIS_ID_VERSION", authority_source_ref=self._ref)
        got = self._st.get(k)
        if got is None or got[0] != raw: return ProfileAdmission("UNSATISFIED", "READBACK_DIFFERS", authority_source_ref=self._ref)
        self._pin[(orig[ID], orig[VER])] = h
        return ProfileAdmission("ADMITTED_AGAINST_SUPPLIED_AUTHORITY", "", h, self._ref)
    def resolve(self, profile_id, profile_version, expected_hash=None):
        """Readback is PINNED: `expected_hash` (SUPPLIED) or the hash this instance admitted for exactly this (id, version) must exist, else HELD (a version identity must never become a different unadmitted body merely because a hash is recomputed from whatever bytes are read). A supplied pin that differs from this instance's own admitted hash is refused."""
        if not (type(profile_id) is str and profile_id and type(profile_version) is str and profile_version): raise Refusal("key", code="HEALTH_PROFILE_KEY_MALFORMED")
        own = self._pin.get((profile_id, profile_version))
        if expected_hash is not None and not (type(expected_hash) is str and len(expected_hash) == 64): raise Refusal("pin", code="HEALTH_PROFILE_PIN_MALFORMED")
        if expected_hash is not None and own is not None and expected_hash != own: raise Refusal(profile_id, code="HEALTH_PROFILE_HASH_MISMATCH")
        pin = expected_hash if expected_hash is not None else own
        if pin is None: raise Refusal(profile_id, code="HEALTH_PROFILE_PIN_REQUIRED_HELD")
        got = self._st.get(_key(profile_id, profile_version))
        if got is None: raise Refusal(profile_id, code="HEALTH_PROFILE_NOT_ADMITTED_HELD")
        raw = bytes(got[0])
        if domain_hash(DOMAIN, raw) != pin: raise Refusal(profile_id, code="HEALTH_PROFILE_HASH_MISMATCH")
        import json
        try: rec = json.loads(raw)
        except ValueError: raise Refusal(profile_id, code="HEALTH_PROFILE_STORED_RECORD_CORRUPT")
        try: again = _shape(rec)                                                    # revalidate the stored shape and that it is the canonical form of exactly these bytes
        except Refusal: raise Refusal(profile_id, code="HEALTH_PROFILE_STORED_RECORD_CORRUPT")
        if again != raw or rec.get(ID) != profile_id or rec.get(VER) != profile_version: raise Refusal(profile_id, code="HEALTH_PROFILE_STORED_RECORD_CORRUPT")
        return rec, pin
    def resolve_for_envelope(self, e, expected_hash=None): return self.resolve(e.get(ID), e.get(VER), expected_hash)
