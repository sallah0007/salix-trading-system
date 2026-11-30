"""Seven-field producer binding record shape (C25 register, Drive 1GuI4R58P3G8x9mo5NY9fGurA_Cq-lNjG, 'exact_required_producer_binding_fields'):
scope, interface_id, version, content_hash, source_authority, acceptance_record, validity/supersession. 'Missing is UNSATISFIED'.

THIS IS A SHAPE CHECK ONLY. It cannot establish that the content_hash matches the source bytes, that the acceptance record exists, or that the
source_authority is current: those need the governed Drive record (read-only for the Coder). A record passing here is NOT admitted evidence."""
import re
from ..errors import Refusal

SEVEN_FIELDS = ("scope", "interface_id", "version", "content_hash", "source_authority", "acceptance_record", "validity/supersession")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")

def _present(v, d=0):
    """A field value as the register actually records it: non-blank text, or a non-empty JSON object/list of present JSON values (no key/member grammar is invented). None/blank => absent; a top-level bool/number is not a field value."""
    if d > 16: return False
    if type(v) is str: return bool(v.strip())
    if d and type(v) in (bool, int, float): return True                # nested scalars the register uses (e.g. bytes, runtime_namespace_minted:false); a bare number/bool is not a whole field
    if type(v) is dict: return bool(v) and all(type(k) is str and _present(x, d + 1) for k, x in v.items())
    if type(v) is list: return bool(v) and all(_present(x, d + 1) for x in v)
    return False

def check_shape(rec) -> dict:
    if not isinstance(rec, dict):
        raise Refusal(type(rec).__name__, code="BINDING_NOT_A_RECORD")
    extra = set(rec) - set(SEVEN_FIELDS)
    if extra:
        raise Refusal(",".join(sorted(map(str, extra))), code="BINDING_UNKNOWN_FIELD")
    missing = [f for f in SEVEN_FIELDS if f not in rec]
    if missing:
        raise Refusal(",".join(missing), code="BINDING_UNSATISFIED_MISSING_FIELD")
    for f in SEVEN_FIELDS:
        if not _present(rec[f]):
            raise Refusal(f, code="BINDING_FIELD_EMPTY_OR_NOT_TEXT")
    h = rec["content_hash"]
    h = h.get("sha256") if isinstance(h, dict) else h                  # register instances (C25 Drive 1GuI4R58P3G8x9mo5NY9fGurA_Cq-lNjG, A12/A17/A19/A20) carry content_hash as an object whose `sha256` member is the digest; a bare text digest is also accepted
    if type(h) is not str or not _HEX64.match(h):
        raise Refusal("content_hash", code="BINDING_HASH_NOT_SHA256_HEX")
    return rec
