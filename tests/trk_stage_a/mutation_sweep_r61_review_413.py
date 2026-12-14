"""R61 scoped mutation sweep (run ALONE, serially, in an isolated clean copy; mutates source files in place and restores them byte for byte). SIMULATION; synthetic fixtures.
Each mutant puts back ONE unsnapshotted / unlocked read of the ownership scan; the R61 race controls must kill it by an exact assertion."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r61_review_of_413.py"]
CRQ, RI = "stage_a/gateway/consumer_request.py", "stage_a/gateway/response_issue.py"
M = [
    (RI, "        for pid, st in self._issued.copy().items(): add(pid, st[3].values())", "        for pid, st in self._issued.items(): add(pid, st[3].values())"),
    (RI, "        found = {pid for pid, st in tuple(self._issued.items()) if sub_id in st[3].values()}\n        allp =", "        found = {pid for pid, st in self._issued.items() if sub_id in st[3].values()}\n        allp ="),
    # the role lock around the registry reads in `_owners` is NOT a mutant here: those reads are single dictionary lookups (atomic), so removing it is not observable by any test (equivalent), not a kill.
]
def main(): return SH.sweep(M, T, label="r61-review-413")
if __name__ == "__main__": sys.exit(main())
