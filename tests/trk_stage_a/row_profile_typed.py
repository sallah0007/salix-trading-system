"""SIM row profile that ADDS the typed-manifest check port (TEST ONLY; the mapping file and every piece are UNADMITTED test values; the typed tables are PROVISIONAL)."""
import json, os
from tests.trk_stage_a import row_profile_sim as S
from tests.trk_stage_a import test_schema_annex as SA
from stage_a.ops.separated_handlers import _store
from stage_a.tracker.typed_profile import typed_manifest_check_port
INV_HASH = b"\x11" * 32
def invariant_resolver(mode="PASS"):
    """TEST-ONLY stand-in for the supplied invariant relation/evaluator/identity port (no grammar/opcode invented): resolves ANY requested ref to a well-shaped 32-byte identity, echoes the requested ref, and the rule's verdict is the mode (PASS true / FAIL false). mode None = no resolver supplied."""
    if mode is None: return None
    return lambda ref: (INV_HASH, (lambda st, prior, inputs: mode == "PASS"), ref)
def profile():
    p = S.profile(); cfg = json.load(open(os.path.join(os.environ["SALIX_SEP_ROOT"], "typed_profile.json"))) if os.path.exists(os.path.join(os.environ["SALIX_SEP_ROOT"], "typed_profile.json")) else {}
    m = cfg.get("map")                                                                                 # None = mapping port UNBOUND (HELD)
    p["typed_manifest_check"] = typed_manifest_check_port(obj_store=_store(), tables=SA.T, mapping=None if m is None else m.get, expression_hash_of=lambda row: cfg.get("expr"))
    p["invariant_resolver"] = invariant_resolver(cfg.get("inv", "PASS"))
    return p
