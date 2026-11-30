"""SIM row profile that ADDS the typed-manifest check port (TEST ONLY; the mapping file and every piece are UNADMITTED test values; the typed tables are PROVISIONAL)."""
import json, os
from tests.trk_stage_a import row_profile_sim as S
from tests.trk_stage_a import test_schema_annex as SA
from stage_a.ops.separated_handlers import _store
from stage_a.tracker.typed_profile import typed_manifest_check_port
def profile():
    p = S.profile(); cfg = json.load(open(os.path.join(os.environ["SALIX_SEP_ROOT"], "typed_profile.json"))) if os.path.exists(os.path.join(os.environ["SALIX_SEP_ROOT"], "typed_profile.json")) else {}
    m = cfg.get("map")                                                                                 # None = mapping port UNBOUND (HELD)
    p["typed_manifest_check"] = typed_manifest_check_port(obj_store=_store(), tables=SA.T, mapping=None if m is None else m.get, expression_hash_of=lambda row: cfg.get("expr"))
    return p
