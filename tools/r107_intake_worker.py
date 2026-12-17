import sys, json
from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from tracker_component.claims import ClaimService
from tests.trk_stage_a.fixtures import ANCHOR
from tests.trk_stage_a.test_r29_intake_order import issue
from tests.trk_stage_a.test_r106_intake import side_rec
path, writer, mode = sys.argv[1:4]
st = DurableObjectStore(path); j = ObjectStoreJournal(st, "claims", writer)
try: j.acquire_epoch(); c = ClaimService(j, ANCHOR)
except Exception as e: print("FENCE_OR_ACQUIRE", type(e).__name__); sys.exit(0)
r = issue(c, side_rec("FORWARD_WALK", REQUESTER_ID=mode)) if mode != "read" else None
print("OK", None if r is None else r["status"], c.commit_authorship())
