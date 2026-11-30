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
    if not (isinstance(rec, dict) and isinstance(rec.get(ID), str) and rec[ID].strip() and isinstance(rec.get(VER), str) and rec[VER].strip()): raise Refusal("record", code="HEALTH_PROFILE_RECORD_SHAPE")
    try: return canonical_bytes(rec)
    except ValueError: raise Refusal("record", code="HEALTH_PROFILE_RECORD_NOT_CANONICAL_JSON")        # floats / non-str keys / foreign types are never silently coerced
class HealthProfileRegistry:
    def __init__(self, store, authority, authority_source_ref):
        if store is None or not callable(authority) or not (isinstance(authority_source_ref, str) and authority_source_ref.strip()): raise Refusal("ports", code="HEALTH_PROFILE_REGISTRY_PORT_MISSING")
        self._st, self._auth, self._ref = store, authority, authority_source_ref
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
        return ProfileAdmission("ADMITTED_AGAINST_SUPPLIED_AUTHORITY", "", h, self._ref)
    def resolve(self, profile_id, profile_version, expected_hash=None):
        if not (isinstance(profile_id, str) and profile_id and isinstance(profile_version, str) and profile_version): raise Refusal("key", code="HEALTH_PROFILE_KEY_MALFORMED")
        got = self._st.get(_key(profile_id, profile_version))
        if got is None: raise Refusal(profile_id, code="HEALTH_PROFILE_NOT_ADMITTED_HELD")
        h = domain_hash(DOMAIN, got[0])
        if expected_hash is not None and expected_hash != h: raise Refusal(profile_id, code="HEALTH_PROFILE_HASH_MISMATCH")
        import json
        try: rec = json.loads(got[0])
        except ValueError: raise Refusal(profile_id, code="HEALTH_PROFILE_STORED_RECORD_CORRUPT")
        if rec.get(ID) != profile_id or rec.get(VER) != profile_version: raise Refusal(profile_id, code="HEALTH_PROFILE_STORED_RECORD_CORRUPT")
        return rec, h
    def resolve_for_envelope(self, e, expected_hash=None): return self.resolve(e.get(ID), e.get(VER), expected_hash)
