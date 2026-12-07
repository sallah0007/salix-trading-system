"""Generator (NOT a test) for r56_batch96_writer.json: bytes written by the ACTUAL ResponseIssuer of commit 425932819062e651fbdc7a45d93db5f51b072273 (Batch 96; it wrote no governed marker). Run inside a checkout of that commit with the current tests/trk_stage_a/test_r56_step1_package_policy.py copied in:
    python tests/trk_stage_a/fixtures/gen_r56_batch96_writer.py > r56_batch96_writer.json
SYNTHETIC fixtures only (test registry, test time port, test hasher)."""
import json, sys
sys.path.insert(0, ".")
from tests.trk_stage_a import test_r56_step1_package_policy as P
from tests.trk_stage_a.test_r56_durable_issue import Mem
from tests.trk_stage_a.test_r56_issue_full_source import Src
from stage_a.storage.object_store import InMemoryObjectStore
import dataclasses
def one(governed, rp, full=False):
    raw, st = InMemoryObjectStore(), Mem()
    g, reg, outs = P.rig("FW", raw=raw, governed=governed, full=full)
    class S(Src):
        def __init__(s): super().__init__(); s.pol = {"p": "HASH-P", "rp": "HASH-RP", P.GOV: "HASH-GOV", "tracker.gateway.resolver": "HASH-GOV"}
    kw = dict(full_source=S()) if full else {}
    iss = P.issuer(g, reg, rp=rp, durable=st, **kw); p = iss.issue("rq1", P.subs(False), query_asof=15)
    return {"final_store": {k: v[0].hex() for k, v in raw._d.items()}, "issue_store": {k: v[0].decode() for k, v in st.d.items()}, "package": dataclasses.asdict(p)}
print(json.dumps({"generated_at_commit": "425932819062e651fbdc7a45d93db5f51b072273",
  "governed_matching": one(True, P.GOV), "governed_conflicting": one(True, "some.other.policy"), "ungoverned": one(False, "rp"), "governed_matching_full": one(True, P.GOV, full=True)}, sort_keys=True, indent=1))
