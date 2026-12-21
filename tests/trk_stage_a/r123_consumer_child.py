"""R123: a FRESH interpreter replays an exported bound ledger against the recipient's durable store (read-only) and prints the independently verified count. `python -B -m tests.trk_stage_a.r123_consumer_child <store.db> <rid> <side> <request_id> <value> <bound.pickle>`"""
import json, pickle, sys
import tests.trk_stage_a.conftest  # noqa: F401
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from tests.trk_stage_a.test_r122_consumer_evidence import legit
def main(a):
    path, rid, side, rq, value, bf = a[1], a[2], a[3], a[4], float(a[5]), a[6]
    b = pickle.load(open(bf, "rb")); pkg = legit(value, (side,))
    try: L = CE.cold_replay(pkg, b, path, rid); print(json.dumps({"ok": True, "n": L._counts(rq)["INDEPENDENTLY_VERIFIED"], "registry_in_module": hasattr(CE, "_REG")}))
    except Refusal as e: print(json.dumps({"ok": False, "code": e.code, "registry_in_module": hasattr(CE, "_REG")}))
if __name__ == "__main__": main(sys.argv)
